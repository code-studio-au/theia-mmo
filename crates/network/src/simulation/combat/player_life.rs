//! Opt-in fixed-step development life/retaliation. Private transport/presentation
//! adoption remains separate. Collision loading stays in the existing owner pump.
use super::{Authority as Combat, Reason};
use crate::{Result, player_life_wire::Profile, simulation::World, wire::Intent};
use std::sync::Arc;
use theia_core::{
    coordinates::GlobalPosition,
    identity::EntityKey,
    player_life::{self as life, LifeKey},
    resources::Pool,
    retaliation,
};
mod public_attack;
mod public_avatar;
mod pursuit;
pub use pursuit::Metrics as PursuitMetrics;
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Windup {
    pub creature: EntityKey,
    pub target: LifeKey,
    pub completes: u64,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Observation {
    pub profile: [u8; 32],
    pub key: LifeKey,
    pub tick: u64,
    pub movement_stream: u64,
    pub health: u32,
    pub maximum_health: u32,
    pub respawn_at: Option<u64>,
    pub windup: Option<Windup>,
    pub combat: Option<theia_core::combat_membership::Summary>,
}
#[derive(Clone, Copy, Debug, Default, serde::Serialize)]
pub struct Metrics {
    pub windups: u64,
    pub cancelled: u64,
    pub strikes: u64,
    pub damage: u64,
    pub deaths: u64,
    pub respawns: u64,
    pub held_respawns: u64,
}
pub(super) struct Player {
    pub(super) state: life::State,
    home: GlobalPosition,
}
/// Shared player life ownership is independent of any one NPC engagement.
/// Installed through paired pursuit or explicitly checked passive-population admission.
pub(super) struct Lives {
    pub(super) profile: Arc<Profile>,
    respawns: u64,
    held_respawns: u64,
    error: Option<String>,
}
impl Lives {
    pub(super) fn ready(&self) -> bool {
        self.error.is_none()
    }
}
pub(super) struct Authority {
    pub(super) profile: Arc<Profile>,
    pub(super) npc: EntityKey,
    policy: retaliation::State,
    error: Option<String>,
    metrics: Metrics,
    pursuit: Option<pursuit::Runtime>,
}
pub(super) struct PreparedRetaliation {
    pub(super) npc: EntityKey,
    policy: retaliation::State,
}
pub(super) type Encounter = (EntityKey, theia_core::pursuit::Mode, Option<LifeKey>);
impl Authority {
    pub(super) fn retired_player(&mut self, id: u64, rate: theia_core::time::TickRate) {
        if self
            .policy
            .target()
            .is_some_and(|key| key.actor.entity.value() == id)
        {
            self.metrics.cancelled = self
                .metrics
                .cancelled
                .saturating_add(u64::from(self.policy.windup_until().is_some()));
            self.policy = retaliation::State::new(self.profile.retaliation().clone(), rate);
        }
    }
    pub(super) fn respawned_creature(
        &mut self,
        previous: EntityKey,
        next: EntityKey,
        rate: theia_core::time::TickRate,
    ) {
        if self.npc == previous {
            self.npc = next;
            self.policy = retaliation::State::new(self.profile.retaliation().clone(), rate);
            if let Some(runtime) = &mut self.pursuit
                && let Err(error) = runtime.reset(next)
            {
                self.error = Some(error.to_string());
            }
        }
    }
}
impl Combat {
    /// All authored retaliators plus nearby or engaged individual lives.
    /// Keep stable slot order even with overlapping player neighbourhoods.
    pub(super) fn active_retaliators(&self) -> impl Iterator<Item = usize> + '_ {
        (0..if self.field_retaliator_start == usize::MAX {
            self.retaliators.len()
        } else {
            0
        })
            .chain(self.awake_slots.iter().copied())
    }
    pub(in crate::simulation) fn engaged_field_lives(
        &self,
    ) -> impl Iterator<Item = EntityKey> + '_ {
        use theia_core::pursuit::Mode;
        self.awake_slots
            .iter()
            .copied()
            .skip_while(|&i| i < self.field_retaliator_start)
            .filter_map(|i| {
                let actor = &self.retaliators[i];
                let engaged = actor.error.is_some()
                    || actor.policy.target().is_some()
                    || actor.policy.windup_until().is_some()
                    || actor.pursuit.as_ref().is_some_and(|runtime| {
                        matches!(
                            runtime.directive().mode,
                            Mode::Attack | Mode::Chase | Mode::Return
                        )
                    })
                    || self
                        .population_threat
                        .get(i)
                        .is_some_and(|t| !t.ready() || !t.table.entries().is_empty());
                engaged.then_some(actor.npc)
            })
    }
    pub(super) fn threats_ready(&self) -> bool {
        self.population_threat.is_empty()
            || (self.population_threat.len() == self.retaliators.len()
                && self
                    .active_retaliators()
                    .all(|slot| self.population_threat[slot].ready()))
    }
    fn retaliator_mut(&mut self, npc: EntityKey) -> Option<&mut Authority> {
        if let Some(pve) = &mut self.pve {
            return (pve.npc == npc).then_some(pve);
        }
        let slot = *self.retaliator_slots.get(&npc.entity.value())?;
        self.retaliators.get_mut(slot).filter(|p| p.npc == npc)
    }
    fn retaliator(&self, npc: EntityKey) -> Option<&Authority> {
        self.pve
            .as_ref()
            .filter(|actor| actor.npc == npc)
            .or_else(|| {
                let slot = *self.retaliator_slots.get(&npc.entity.value())?;
                self.retaliators.get(slot).filter(|p| p.npc == npc)
            })
    }
    pub(in crate::simulation::combat) fn population_encounter(
        &self,
        npc: EntityKey,
    ) -> Option<(theia_core::pursuit::Mode, Option<LifeKey>)> {
        let slot = *self.retaliator_slots.get(&npc.entity.value())?;
        let actor = self.retaliators.get(slot).filter(|p| p.npc == npc)?;
        let directive = actor.pursuit.as_ref()?.directive();
        Some((
            if actor.error.is_some() {
                theia_core::pursuit::Mode::Blocked
            } else {
                directive.mode
            },
            directive.target,
        ))
    }
    pub(super) fn population_target_ready(&self, npc: EntityKey) -> bool {
        self.reset.as_ref().is_none_or(|reset| reset.ready())
            && self.threats_ready()
            && self.population_encounter(npc).is_none_or(|(mode, _)| {
                matches!(
                    mode,
                    theia_core::pursuit::Mode::Patrol
                        | theia_core::pursuit::Mode::Chase
                        | theia_core::pursuit::Mode::Attack
                )
            })
    }
    pub(in crate::simulation::combat) fn membership_encounter(
        &self,
    ) -> Option<(EntityKey, theia_core::pursuit::Mode, Option<LifeKey>)> {
        let pve = self.pve.as_ref()?;
        let directive = pve.pursuit.as_ref()?.directive();
        let mode = if pve.error.is_some() {
            theia_core::pursuit::Mode::Blocked
        } else {
            directive.mode
        };
        Some((pve.npc, mode, directive.target))
    }
    pub(in crate::simulation::combat) fn checked_reset_encounters(&self) -> Result<Vec<Encounter>> {
        let actors = self.pve.iter().chain(&self.retaliators);
        let encounters = actors
            .map(|pve| {
                if pve.error.is_some() {
                    return Err("Reset pursuit authority failed".into());
                }
                let directive = pve
                    .pursuit
                    .as_ref()
                    .ok_or("Reset lost pursuit")?
                    .directive();
                Ok((pve.npc, directive.mode, directive.target))
            })
            .collect::<Result<Vec<_>>>()?;
        // Retaliators are installed in immutable creature slot order with
        // wildlife omitted. Respawning changes the exact key in the same
        // slot, so one forward scan validates membership and uniqueness.
        let mut creatures = self.creatures.iter();
        if encounters.is_empty()
            || encounters.len() + self.wildlife_count != self.creatures.len()
            || encounters.len() > crate::targeting::MAX_HOSTILES
            || encounters
                .iter()
                .any(|(npc, _, _)| !creatures.any(|c| c.key == *npc))
        {
            return Err("Reset requires exact bounded creature encounters".into());
        }
        Ok(encounters)
    }
    /// Full registry checks run at admission. Field slots are immutable, so
    /// subsequent checks only touch the currently simulated incarnations.
    pub(super) fn checked_awake_encounters(
        &self,
        world: &World,
    ) -> Result<Vec<(usize, Encounter)>> {
        if !world.has_field() {
            return Ok(self
                .checked_reset_encounters()?
                .into_iter()
                .enumerate()
                .collect());
        }
        if self.retaliators.len() + self.wildlife_count != self.creatures.len()
            || self.retaliators.len() != self.retaliator_slots.len()
            || self.awake_slots.is_empty()
        {
            return Err("Field creature registry is inconsistent".into());
        }
        self.awake_slots
            .iter()
            .map(|&slot| {
                let actor = self
                    .retaliators
                    .get(slot)
                    .ok_or("Missing active retaliator")?;
                if actor.error.is_some()
                    || self.retaliator_slots.get(&actor.npc.entity.value()) != Some(&slot)
                    || self.creature_at(world, actor.npc).is_none()
                {
                    return Err("Active field encounter lost authority".into());
                }
                let directive = actor
                    .pursuit
                    .as_ref()
                    .ok_or("Field lost pursuit")?
                    .directive();
                Ok((slot, (actor.npc, directive.mode, directive.target)))
            })
            .collect()
    }
    pub(in crate::simulation) fn player_alive(&self, id: u64) -> bool {
        self.lives.is_none()
            || self
                .actors
                .get(&id)
                .and_then(|a| a.life.as_ref())
                .is_some_and(|p| p.state.alive())
    }
    pub(super) fn register_life(&mut self, world: &World, id: u64) -> Result<()> {
        let Some(lives) = &self.lives else {
            return Ok(());
        };
        let position = world
            .global_position(id)
            .ok_or("Missing player life actor")?;
        let mut feet = position.metres();
        feet[1] -= f64::from(crate::world::PAWN_Y);
        let feet = GlobalPosition::new(feet).ok_or("Invalid player life feet")?;
        let patch = world
            .procedural
            .as_ref()
            .and_then(|r| r.patch(position))
            .ok_or("Player life collision is not prepared")?;
        let mut home = patch
            .try_landing_spawn(feet)
            .ok_or("Player life has no supported home")?
            .metres();
        home[1] += f64::from(crate::world::PAWN_Y);
        let home = GlobalPosition::new(home).ok_or("Invalid player life home")?;
        world.validate_restored_player(home)?;
        let state = life::State::new(
            lives.profile.life().clone(),
            world.rate,
            world.entity_key(id).ok_or("Missing player life identity")?,
        );
        self.actor(id).life = Some(Player { state, home });
        Ok(())
    }
    pub(in crate::simulation) fn respawn_demands(&self) -> Vec<GlobalPosition> {
        self.actors
            .values()
            .filter_map(|a| a.life.as_ref())
            .filter(|p| !p.state.alive())
            .map(|p| p.home)
            .collect()
    }
    pub(super) fn ordinary_target_ready(&self) -> bool {
        self.threat.as_ref().is_none_or(|runtime| runtime.ready())
            && self.reset.as_ref().is_none_or(|runtime| runtime.ready())
            && self.pve.as_ref().is_some_and(|p| {
                p.error.is_none()
                    && p.pursuit.as_ref().is_some_and(|r| {
                        matches!(
                            r.directive().mode,
                            theia_core::pursuit::Mode::Patrol
                                | theia_core::pursuit::Mode::Chase
                                | theia_core::pursuit::Mode::Attack
                        )
                    })
            })
    }
    pub(super) fn supports_white_melee(&self) -> bool {
        self.pve
            .as_ref()
            .is_some_and(|p| p.pursuit.is_some() && p.error.is_none())
    }
    pub(super) fn prepare_retaliation_attempt(
        &self,
        world: &World,
        attacker: EntityKey,
        victim: EntityKey,
        remaining: u32,
    ) -> Result<Option<PreparedRetaliation>> {
        if remaining == 0 || world.entity_key(attacker.entity.value()) != Some(attacker) {
            return Ok(None);
        }
        let Some(key) = self
            .actors
            .get(&attacker.entity.value())
            .and_then(|a| a.life.as_ref())
            .filter(|p| p.state.alive())
            .map(|p| p.state.key())
        else {
            return Ok(None);
        };
        let Some(pve) = self.retaliator(victim) else {
            return Ok(None);
        };
        if pve.error.is_some()
            || pve.pursuit.as_ref().is_some_and(|p| {
                matches!(
                    p.directive().mode,
                    theia_core::pursuit::Mode::Return
                        | theia_core::pursuit::Mode::Blocked
                        | theia_core::pursuit::Mode::Dead
                )
            })
        {
            return Ok(None);
        }
        let mut policy = pve.policy.clone();
        policy
            .record_hit(world.tick, key)
            .map_err(|_| "Retaliation clock refused an attack")?;
        Ok(Some(PreparedRetaliation {
            npc: victim,
            policy,
        }))
    }
    pub(super) fn commit_retaliation_attempt(&mut self, prepared: Option<PreparedRetaliation>) {
        if let Some(prepared) = prepared {
            self.retaliator_mut(prepared.npc)
                .expect("Prepared retaliation authority")
                .policy = prepared.policy;
        }
    }
    pub(super) fn note_retaliation_hit(
        &mut self,
        world: &World,
        attacker: EntityKey,
        victim: EntityKey,
        applied: u32,
        remaining: u32,
    ) {
        if applied == 0 {
            return;
        }
        match self.prepare_retaliation_attempt(world, attacker, victim, remaining) {
            Ok(policy) => self.commit_retaliation_attempt(policy),
            Err(error) => {
                if let Some(pve) = self.retaliator_mut(victim) {
                    pve.error = Some(error.to_string());
                }
            }
        }
    }
    fn reachable(&self, world: &World, npc: EntityKey, key: LifeKey, reach: f64) -> bool {
        let Some(player) = self
            .actors
            .get(&key.actor.entity.value())
            .and_then(|a| a.life.as_ref())
        else {
            return false;
        };
        if player.state.key() != key
            || !player.state.alive()
            || world.entity_key(key.actor.entity.value()) != Some(key.actor)
        {
            return false;
        }
        let Some(position) = world.global_position(key.actor.entity.value()) else {
            return false;
        };
        let Some(creature) = self.creature_at(world, npc).filter(|c| c.current > 0) else {
            return false;
        };
        let distance: f64 = position
            .metres()
            .into_iter()
            .zip(creature.position.metres())
            .map(|(a, b)| (a - b).powi(2))
            .sum();
        if !distance.is_finite() || distance > reach.powi(2) {
            return false;
        }
        let Some(patch) = world.procedural.as_ref().and_then(|r| r.patch(position)) else {
            return false;
        };
        if !patch.covers(creature.position, None) {
            return false;
        }
        let (Some(from), Some(to)) = (
            patch.frame.to_local(position),
            patch.frame.to_local(creature.position),
        ) else {
            return false;
        };
        patch.scene.line_clear(
            bevy::prelude::Vec3::from_array(from.metres()),
            bevy::prelude::Vec3::from_array(to.metres()),
        )
    }
    pub(in crate::simulation) fn holds_patrol(&self, world: &World) -> bool {
        self.pve.as_ref().is_some_and(|p| {
            p.policy.target().is_some_and(|key| {
                self.reachable(world, p.npc, key, p.profile.retaliation().reach_metres())
            })
        })
    }
    pub(super) fn damage_player(
        &mut self,
        world: &mut World,
        target: LifeKey,
        amount: u32,
    ) -> Result<Option<life::Damage>> {
        let id = target.actor.entity.value();
        let Some(player) = self.actors.get(&id).and_then(|a| a.life.as_ref()) else {
            return Ok(None);
        };
        if player.state.key() != target
            || !player.state.alive()
            || world.entity_key(id) != Some(target.actor)
        {
            return Ok(None);
        }
        let mut next = player.state.clone();
        let damage = next
            .damage(world.tick, target, amount)
            .map_err(|_| "Player life refused damage")?;
        if damage.died {
            world.reset_life_controls(id, None)?;
            if let Some(statuses) = &mut self.statuses {
                statuses.remove_target(target.actor);
            }
        }
        let actor = self.actors.get_mut(&id).unwrap();
        actor.life.as_mut().unwrap().state = next;
        if damage.died {
            let cast = actor.cast.take();
            let queued = actor.queued.take();
            actor.interrupted = false;
            if let Some(cast) = cast {
                self.cancel(target.actor, cast.sequence, Reason::Interrupted)
            }
            if let Some(queued) = queued {
                self.cancel(target.actor, queued.request.sequence, Reason::Interrupted)
            }
        }
        Ok(Some(damage))
    }
    pub(super) fn advance_retaliation(&mut self, world: &mut World) {
        if let Some(mut pve) = self.pve.take() {
            self.advance_retaliator(world, &mut pve);
            self.pve = Some(pve);
        }
        let active: Vec<_> = self.active_retaliators().collect();
        let mut population = std::mem::take(&mut self.retaliators);
        for slot in active {
            let pve = &mut population[slot];
            // Idle population members have no clocked action. Wake on the
            // same tick as acquisition or an incoming hit.
            if pve.policy.target().is_some() || pve.policy.windup_until().is_some() {
                self.advance_retaliator(world, pve);
            }
        }
        self.retaliators = population;
    }
    fn advance_retaliator(&mut self, world: &mut World, pve: &mut Authority) {
        let alive = self
            .creature_at(world, pve.npc)
            .is_some_and(|c| c.current > 0);
        let physical_ready = self
            .physical
            .as_ref()
            .is_none_or(|p| p.error.is_none() && self.events.len() + 3 <= self.step_event_budget());
        let physical_ready = physical_ready
            && self.white_melee.as_ref().is_none_or(|p| {
                p.error.is_none() && self.events.len() + 3 <= self.step_event_budget()
            });
        let target = pve
            .policy
            .target()
            .filter(|_| self.escort_victim(world, pve.npc).is_none())
            .and_then(|key| {
                if world.creature_kind(key.actor).wildlife_id().is_some() {
                    let reach = pve.profile.retaliation().reach_metres();
                    let prey = self.prey_target(world, pve.npc, key.actor, reach, reach)?;
                    return Some(retaliation::Target {
                        key: prey.key,
                        alive: prey.alive,
                        reachable: physical_ready && pve.error.is_none() && prey.in_melee,
                    });
                }
                self.actors
                    .get(&key.actor.entity.value())
                    .and_then(|a| a.life.as_ref())
                    .map(|p| retaliation::Target {
                        key: p.state.key(),
                        alive: p.state.alive(),
                        reachable: physical_ready
                            && pve.error.is_none()
                            && pve
                                .pursuit
                                .as_ref()
                                .is_none_or(|r| r.directive().can_attack)
                            && self.reachable(
                                world,
                                pve.npc,
                                key,
                                pve.profile.retaliation().reach_metres(),
                            ),
                    })
            });
        match pve.policy.advance(world.tick, alive, target) {
            Ok(retaliation::Event::Windup { .. }) => {
                pve.metrics.windups = pve.metrics.windups.saturating_add(1)
            }
            Ok(retaliation::Event::Cancelled { .. }) => {
                pve.metrics.cancelled = pve.metrics.cancelled.saturating_add(1)
            }
            Ok(retaliation::Event::Strike { target, amount }) => {
                if world.creature_kind(target.actor).wildlife_id().is_some() {
                    if let Some(applied) = self.npc_hit(world, target.actor, amount) {
                        pve.metrics.strikes = pve.metrics.strikes.saturating_add(1);
                        pve.metrics.damage = pve.metrics.damage.saturating_add(u64::from(applied));
                    }
                    return;
                }
                match if self.white_melee.is_some() {
                    self.apply_white_retaliation(world, pve.npc, target)
                } else {
                    self.apply_physical_retaliation(world, pve.npc, target, amount)
                } {
                    Ok(Some(hit)) => {
                        pve.metrics.strikes = pve.metrics.strikes.saturating_add(1);
                        pve.metrics.damage =
                            pve.metrics.damage.saturating_add(u64::from(hit.applied));
                        pve.metrics.deaths = pve.metrics.deaths.saturating_add(u64::from(hit.died));
                        if hit.died {
                            // The old player's engagement ends in this same step;
                            // another player can arm a new, full windup afterwards.
                            pve.policy = retaliation::State::new(
                                pve.profile.retaliation().clone(),
                                world.rate,
                            );
                        }
                    }
                    Ok(None) => {}
                    Err(error) => {
                        if let Some(runtime) = &mut self.white_melee {
                            runtime.error = Some(error.to_string());
                        }
                        pve.error = Some(error.to_string());
                    }
                }
            }
            Ok(retaliation::Event::None) => {}
            Err(error) => pve.error = Some(format!("Retaliation clock failed: {error:?}")),
        }
    }
    pub(in crate::simulation) fn advance_player_lives(&mut self, world: &mut World, now: u64) {
        if self.lives.is_none() {
            return;
        }
        let ids: Vec<_> = self
            .actors
            .iter()
            .filter_map(|(&id, a)| {
                a.life
                    .as_ref()
                    .filter(|p| p.state.respawn_at().is_some_and(|at| now >= at))
                    .map(|_| id)
            })
            .collect();
        for id in ids {
            let player = self.actors[&id].life.as_ref().unwrap();
            let home = player.home;
            if world.validate_restored_player(home).is_err() {
                let lives = self.lives.as_mut().unwrap();
                lives.held_respawns = lives.held_respawns.saturating_add(1);
                continue;
            }
            let mut next = player.state.clone();
            let result = next
                .advance(now)
                .map_err(|_| "Player respawn clock failed".into())
                .and_then(|due| {
                    if due {
                        world.reset_life_controls(id, Some(home))
                    } else {
                        Err("Respawn deadline changed".into())
                    }
                });
            if let Err(error) = result {
                self.lives.as_mut().unwrap().error = Some(error.to_string());
                // Preserve the paired adapter's existing fail-closed encounter
                // behavior while keeping the life failure independently owned.
                if let Some(pve) = &mut self.pve {
                    pve.error = Some(error.to_string());
                }
                continue;
            }
            let actor = self.actors.get_mut(&id).unwrap();
            actor.life.as_mut().unwrap().state = next;
            actor.mana = self.resources.as_ref().map(|p| {
                Pool::new(
                    if self.catalog.uses_momentum(actor.equipment.hand()) {
                        0
                    } else {
                        p.maximum_mana()
                    },
                    p.maximum_mana(),
                )
                .unwrap()
            });
            actor.cast = None;
            actor.queued = None;
            actor.interrupted = false;
            // Already applied effects may finish while dead, but never acquire
            // the new respawn generation. Existing logout has the same cleanup.
            if let Some(statuses) = &mut self.statuses {
                statuses.remove_source(id);
            }
            let lives = self.lives.as_mut().unwrap();
            lives.respawns = lives.respawns.saturating_add(1);
        }
    }
}
impl World {
    /// Shared player health/respawn in the checked passive pool. This installs
    /// no NPC retaliation, pursuit, membership, typed damage or credit policy.
    /// Normal population launch can bind these lives without installing NPC attacks.
    pub fn enable_passive_population_player_life(&mut self, profile: Arc<Profile>) -> Result<()> {
        let binding = self
            .population_binding
            .as_ref()
            .ok_or("Population player life requires a bound passive creature type")?;
        let combat = self
            .combat
            .as_ref()
            .ok_or("Population player life requires resource combat")?;
        if self.tick != 0
            || !self.players.is_empty()
            || !self.predicted
            || !self.classic
            || self.population.is_none()
            || self.patrol.is_some()
            || combat.lives.is_some()
            || combat.pve.is_some()
            || combat.resources_hash != Some(profile.stats_hash())
            || binding.definition().identity() != profile.creature_definition_identity()
            || combat.creatures.is_empty()
            || combat.creatures.len() > crate::targeting::MAX_POPULATION
        {
            return Err(
                "Population player life requires matching inactive type/stats and checked actors"
                    .into(),
            );
        }
        self.combat.as_mut().unwrap().lives = Some(Lives {
            profile,
            respawns: 0,
            held_respawns: 0,
            error: None,
        });
        Ok(())
    }
    /// Install shared per-creature retaliation, plus configured pursuit when
    /// prepared navigation and collision bodies were installed before combat.
    /// Threat transfer and public attack streams remain separate adapters.
    pub fn enable_population_player_life(&mut self, profile: Arc<Profile>) -> Result<()> {
        let settings = self
            .population_binding
            .as_ref()
            .and_then(|b| b.definition().aggro());
        if settings.is_some() && self.population_navigation.is_none() {
            return Err("Population pursuit navigation unavailable".into());
        }
        self.enable_passive_population_player_life(profile.clone())?;
        let field_start = self.has_field().then(|| self.field_start());
        let combat = self.combat.as_mut().unwrap();
        combat.retaliators = combat
            .creatures
            .iter()
            .filter(|c| {
                self.targets[&c.key.entity.value()]
                    .kind
                    .wildlife_id()
                    .is_none()
            })
            .map(|creature| Authority {
                npc: creature.key,
                policy: retaliation::State::new(profile.retaliation().clone(), self.rate),
                profile: profile.clone(),
                error: None,
                metrics: Metrics::default(),
                pursuit: None,
            })
            .collect();
        if let Some(start) = field_start {
            combat.field_retaliator_start = combat.creatures[..start]
                .iter()
                .filter(|c| {
                    self.targets[&c.key.entity.value()]
                        .kind
                        .wildlife_id()
                        .is_none()
                })
                .count();
            combat.awake_slots = (0..combat.field_retaliator_start).collect();
        }
        combat.retaliator_slots = combat
            .retaliators
            .iter()
            .enumerate()
            .map(|(slot, pve)| (pve.npc.entity.value(), slot))
            .collect();
        if let Some(settings) = settings {
            let worker = self.population_navigation.take().unwrap();
            for actor in &mut combat.retaliators {
                actor.pursuit = Some(pursuit::Runtime::new(
                    settings,
                    actor.npc,
                    self.rate,
                    worker.navigation(),
                )?);
            }
            combat.pursuit_navigation = Some(crate::navigation::scheduler::Scheduler::new(worker));
        }
        Ok(())
    }
    pub fn enable_player_life(&mut self, profile: Arc<Profile>) -> Result<()> {
        let combat = self
            .combat
            .as_mut()
            .ok_or("Player life requires resource combat")?;
        let patrol = self
            .patrol
            .as_mut()
            .ok_or("Retaliation requires a prepared patrol")?;
        if self.tick != 0
            || !self.players.is_empty()
            || !self.predicted
            || combat.pve.is_some()
            || combat.lives.is_some()
            || combat.creatures.len() != 1
            || combat.resources_hash != Some(profile.stats_hash())
            || patrol.profile_hash() != profile.creature_hash()
            || patrol.definition() != profile.creature()
            || !combat.creatures.iter().any(|c| c.key == patrol.key)
        {
            return Err(
                "Player life requires matching inactive prediction/stats/patrol profiles".into(),
            );
        }
        let pursuit = if let Some(settings) = patrol.aggro() {
            let worker = patrol
                .worker
                .take()
                .ok_or("Pursuit requires prepared navigation worker")?;
            let runtime =
                pursuit::Runtime::new(settings, patrol.key, self.rate, worker.navigation())?;
            combat.pursuit_navigation = Some(crate::navigation::scheduler::Scheduler::new(worker));
            Some(runtime)
        } else {
            None
        };
        combat.pve = Some(Authority {
            npc: patrol.key,
            policy: retaliation::State::new(profile.retaliation().clone(), self.rate),
            profile: profile.clone(),
            error: None,
            metrics: Metrics::default(),
            pursuit,
        });
        combat.lives = Some(Lives {
            profile,
            respawns: 0,
            held_respawns: 0,
            error: None,
        });
        Ok(())
    }
    pub fn player_life_profile(&self) -> Option<&Arc<Profile>> {
        self.combat.as_ref()?.lives.as_ref().map(|p| &p.profile)
    }
    pub fn player_alive(&self, id: u64) -> bool {
        self.players.contains_key(&id) && self.combat.as_ref().is_none_or(|c| c.player_alive(id))
    }
    pub fn player_life_error(&self) -> Option<&str> {
        let combat = self.combat.as_ref()?;
        combat.lives.as_ref()?.error.as_deref().or_else(|| {
            combat
                .pve
                .iter()
                .chain(combat.active_retaliators().map(|i| &combat.retaliators[i]))
                .find_map(|p| p.error.as_deref())
        })
    }
    pub fn player_life_metrics(&self) -> Option<Metrics> {
        let combat = self.combat.as_ref()?;
        let lives = combat.lives.as_ref()?;
        let mut metrics = combat
            .pve
            .as_ref()
            .map_or_else(Metrics::default, |p| p.metrics);
        for p in &combat.retaliators {
            metrics.windups = metrics.windups.saturating_add(p.metrics.windups);
            metrics.cancelled = metrics.cancelled.saturating_add(p.metrics.cancelled);
            metrics.strikes = metrics.strikes.saturating_add(p.metrics.strikes);
            metrics.damage = metrics.damage.saturating_add(p.metrics.damage);
            metrics.deaths = metrics.deaths.saturating_add(p.metrics.deaths);
        }
        metrics.respawns = lives.respawns;
        metrics.held_respawns = lives.held_respawns;
        Some(metrics)
    }
    pub fn player_life_snapshot(&self, id: u64) -> Option<Observation> {
        let combat = self.combat.as_ref()?;
        let lives = combat.lives.as_ref()?;
        let player = combat.actors.get(&id)?.life.as_ref()?;
        let key = player.state.key();
        Some(Observation {
            combat: if self.combat_membership_profile().is_some() {
                Some(if player.state.alive() {
                    self.combat_membership(id)?
                } else {
                    Default::default()
                })
            } else {
                None
            },
            profile: lives.profile.hash(),
            key,
            tick: self.tick,
            movement_stream: self
                .players
                .get(&id)?
                .commands
                .as_ref()?
                .state()
                .stream_epoch,
            health: player.state.health(),
            maximum_health: player.state.maximum_health(),
            respawn_at: player.state.respawn_at(),
            windup: combat
                .pve
                .iter()
                .chain(combat.active_retaliators().map(|i| &combat.retaliators[i]))
                // Another attacker can kill this player later in the same tick,
                // after an earlier controller has retained its pending windup.
                // Never publish that stale telegraph on a dead life.
                .filter(|pve| player.state.alive() && pve.policy.target() == Some(key))
                .filter_map(|pve| {
                    pve.policy.windup_until().map(|completes| Windup {
                        creature: pve.npc,
                        target: key,
                        completes,
                    })
                })
                .min_by_key(|windup| (windup.completes, windup.creature.entity.value())),
        })
    }
    pub(in crate::simulation) fn initialize_player_life(&mut self, id: u64) -> bool {
        let Some(mut combat) = self.combat.take() else {
            return true;
        };
        let result = combat.register_life(self, id).is_ok();
        self.combat = Some(combat);
        result
    }
    pub(in crate::simulation) fn advance_player_lives(&mut self, now: u64) {
        if let Some(mut combat) = self.combat.take() {
            combat.advance_player_lives(self, now);
            self.combat = Some(combat);
        }
    }
    pub(in crate::simulation) fn reset_life_controls(
        &mut self,
        id: u64,
        home: Option<GlobalPosition>,
    ) -> Result<()> {
        let actor = self
            .players
            .get_mut(&id)
            .ok_or("Missing life movement actor")?;
        let stream = actor
            .commands
            .as_ref()
            .ok_or("Player life requires predicted movement")?
            .state()
            .stream_epoch
            .checked_add(1)
            .ok_or("Life movement stream exhausted")?;
        let timeline = crate::commands::Timeline::new(stream, self.rate, self.tick)?;
        actor.commands = Some(timeline);
        actor.intent = Intent::default();
        actor.applied_sequence = 0;
        actor.input_tick = self.tick;
        actor.body.reset(true);
        if let Some(home) = home {
            actor.position = home;
        }
        // Keep the last validated chunk set: same-patch respawn needs no new
        // report, and a far home is held by the existing footprint readiness.
        Ok(())
    }
}

#[cfg(test)]
mod tests;
