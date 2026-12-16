//! Per-creature pursuit policy. Searches/polling stay on the owner pump and
//! dedicated worker; fixed ticks consume only bounded immutable replies.
use crate::{
    Result,
    navigation::{
        scheduler::Scheduler,
        worker::{Reply, Request, Tag},
    },
    simulation::creatures::PursuitMotion,
};
use std::time::Duration;
use theia_core::{
    coordinates::GlobalPosition, identity::EntityKey, pursuit as policy, time::TickRate,
};

#[derive(Clone, Copy, Debug, Default, serde::Serialize)]
pub struct Metrics {
    pub acquisitions: u64,
    pub chase_ticks: u64,
    pub attack_ticks: u64,
    pub returns: u64,
    pub arrivals: u64,
    pub blocked: u64,
    pub requests: u64,
    pub published: u64,
    pub rejected: u64,
    pub failed: u64,
    pub last_anchor: Option<[f64; 3]>,
}
struct Path {
    points: Vec<GlobalPosition>,
    index: usize,
    expires: u64,
    mode: policy::Mode,
    target: Option<theia_core::player_life::LifeKey>,
}
pub(in crate::simulation::combat) struct ThreatTransfer {
    npc: EntityKey,
    state: policy::State,
    policy: theia_core::retaliation::State,
    revision: u64,
    cancelled: bool,
}
pub(super) struct Runtime {
    settings: policy::Settings,
    state: policy::State,
    rate: TickRate,
    navigation: [u8; 32],
    reply: Option<Reply>,
    path: Option<Path>,
    tag: Option<Tag>,
    revision: u64,
    next_request: u64,
    requested_goal: Option<GlobalPosition>,
    failed_route: bool,
    next_scan: u64,
    metrics: Metrics,
}
fn distance(a: GlobalPosition, b: GlobalPosition) -> f64 {
    a.metres()
        .into_iter()
        .zip(b.metres())
        .map(|(a, b)| (a - b).powi(2))
        .sum::<f64>()
        .sqrt()
}
// Match prepared route support tolerance. Collision owns actual grounding;
// a baked detail-height approximation must not stall a reached XZ waypoint.
fn waypoint_reached(goal: GlobalPosition, position: GlobalPosition) -> bool {
    let a = goal.metres();
    let b = position.metres();
    (a[0] - b[0]).hypot(a[2] - b[2]) <= 0.1 && (a[1] - b[1]).abs() <= 0.25
}
fn feet(p: GlobalPosition) -> Result<GlobalPosition> {
    let mut p = p.metres();
    p[1] -= f64::from(crate::world::PAWN_Y);
    GlobalPosition::new(p).ok_or_else(|| "Invalid pursuit feet".into())
}
fn centre(p: GlobalPosition) -> Result<GlobalPosition> {
    let mut p = p.metres();
    p[1] += f64::from(crate::world::PAWN_Y);
    GlobalPosition::new(p).ok_or_else(|| "Invalid pursuit centre".into())
}
impl Runtime {
    pub(super) fn new(
        settings: policy::Settings,
        npc: EntityKey,
        rate: TickRate,
        navigation: [u8; 32],
    ) -> Result<Self> {
        let state =
            policy::State::new(settings, npc, rate).map_err(|_| "Invalid pursuit settings")?;
        Ok(Self {
            settings,
            state,
            rate,
            navigation,
            reply: None,
            path: None,
            tag: None,
            revision: 1,
            next_request: 0,
            requested_goal: None,
            failed_route: false,
            next_scan: 0,
            metrics: Metrics::default(),
        })
    }
    pub(super) fn reset(&mut self, npc: EntityKey) -> Result<()> {
        self.state = policy::State::new(self.settings, npc, self.rate)
            .map_err(|_| "Invalid pursuit reset")?;
        self.invalidate()?;
        Ok(())
    }
    fn invalidate(&mut self) -> Result<()> {
        self.revision = self
            .revision
            .checked_add(1)
            .ok_or("Pursuit revision exhausted")?;
        self.path = None;
        self.reply = None;
        self.tag = None;
        self.requested_goal = None;
        self.failed_route = false;
        self.next_scan = 0;
        Ok(())
    }
    pub(super) fn settings(&self) -> policy::Settings {
        self.settings
    }
    pub(super) fn directive(&self) -> policy::Directive {
        self.state.directive()
    }
    pub(super) fn metrics(&self) -> Metrics {
        self.metrics
    }
    pub(super) fn scan_due(&mut self, now: u64) -> Result<bool> {
        if now < self.next_scan {
            return Ok(false);
        }
        self.next_scan = now
            .checked_add(self.rate.ticks_for(Duration::from_millis(100)).unwrap())
            .ok_or("Perception clock exhausted")?;
        Ok(true)
    }
    pub(super) fn advance(
        &mut self,
        now: u64,
        npc: EntityKey,
        navigation: &mut Scheduler,
        mut observation: policy::Observation<'_>,
    ) -> Result<PursuitMotion> {
        if navigation.navigation() != self.navigation {
            return Err("Pursuit navigation identity changed".into());
        }
        if !observation.alive {
            navigation.retire(npc);
        }
        observation.blocked |= self.failed_route;
        self.failed_route = false;
        let previous = self.state.directive().mode;
        let directive = self
            .state
            .advance(now, observation)
            .map_err(|e| format!("Pursuit policy failed: {e:?}"))?;
        if previous != directive.mode {
            // Chase/Attack share a target, but a phase change must not retain
            // movement from the preceding phase or an old return request.
            self.invalidate()?;
            // A finished or blocked return will submit no further path until
            // the next engagement. Reclaim its mailbox as players cross zones.
            if matches!(directive.mode, policy::Mode::Patrol | policy::Mode::Blocked) {
                navigation.retire(npc);
            }
            if previous == policy::Mode::Patrol
                && matches!(directive.mode, policy::Mode::Chase | policy::Mode::Attack)
            {
                self.metrics.acquisitions += 1;
                self.metrics.last_anchor = directive.anchor.map(|p| p.metres());
            }
            if directive.mode == policy::Mode::Return {
                self.metrics.returns += 1;
            }
            if previous == policy::Mode::Return && directive.mode == policy::Mode::Patrol {
                self.metrics.arrivals += 1;
            }
            if directive.mode == policy::Mode::Blocked {
                self.metrics.blocked += 1;
            }
        }
        self.metrics.chase_ticks += u64::from(directive.mode == policy::Mode::Chase);
        self.metrics.attack_ticks += u64::from(directive.mode == policy::Mode::Attack);
        let look_at = (directive.mode == policy::Mode::Attack)
            .then(|| {
                observation
                    .target
                    .into_iter()
                    .chain(observation.provoked)
                    .chain(observation.candidates.iter().copied())
                    .find(|target| {
                        Some(target.key) == directive.target && target.alive && target.visible
                    })
                    .map(|target| target.position)
            })
            .flatten();
        let Some(goal) = directive.goal else {
            return Ok(PursuitMotion {
                mode: directive.mode,
                goal: None,
                speed: directive.speed,
                look_at,
            });
        };
        if distance(goal, observation.position) <= 0.1 {
            self.path = None;
            return Ok(PursuitMotion {
                mode: directive.mode,
                goal: None,
                speed: directive.speed,
                look_at,
            });
        }
        if observation.blocked {
            self.path = None;
            self.requested_goal = None;
        }
        if let Some(reply) = self.reply.take() {
            let points = self
                .tag
                .and_then(|tag| reply.current(self.navigation, tag, now));
            if let Some(points) = points.filter(|_| {
                centre(reply.request.start).is_ok_and(|p| distance(p, observation.position) <= 1.)
                    && centre(reply.request.end).is_ok_and(|p| distance(p, goal) <= 2.)
            }) {
                let points = points
                    .iter()
                    .copied()
                    .map(centre)
                    .collect::<Result<Vec<_>>>()?;
                self.path = Some(Path {
                    points,
                    index: 1,
                    expires: reply.request.expires,
                    mode: directive.mode,
                    target: directive.target,
                });
                self.metrics.published += 1;
            } else {
                self.metrics.rejected += 1;
                let current = self.tag.is_some_and(|tag| reply.request.tag == tag)
                    && reply.navigation == self.navigation
                    && (reply.request.submitted..=reply.request.expires).contains(&now);
                // A missing/disconnected route never produces movement. The
                // next tick feeds confirmed failure back to the policy.
                if current && reply.route.is_err() {
                    self.metrics.failed += 1;
                    self.failed_route = true;
                    self.path = None;
                    self.requested_goal = None;
                }
            }
        }
        if self.path.as_ref().is_some_and(|p| {
            now > p.expires || p.mode != directive.mode || p.target != directive.target
        }) {
            self.path = None;
        }
        if let Some(path) = &mut self.path {
            while path.index < path.points.len()
                && waypoint_reached(path.points[path.index], observation.position)
            {
                path.index += 1;
            }
        }
        let refresh = self.requested_goal.is_none_or(|p| distance(p, goal) > 0.5)
            || self.path.as_ref().is_none_or(|p| {
                p.index >= p.points.len()
                    || p.expires.saturating_sub(now) <= u64::from(self.rate.hz()) / 4
            });
        if refresh
            && now >= self.next_request
            && navigation
                .pending(npc)
                .is_none_or(|request| Some(request.tag) != self.tag)
        {
            let revision = self
                .revision
                .checked_add(1)
                .ok_or("Pursuit revision exhausted")?;
            let tag = Tag {
                creature: npc,
                target: directive.target,
                revision,
            };
            let expires = now
                .checked_add(u64::from(self.rate.hz()))
                .ok_or("Pursuit clock exhausted")?;
            let request = Request {
                tag,
                start: feet(observation.position)?,
                end: feet(goal)?,
                submitted: now,
                expires,
            };
            navigation
                .submit(request)
                .map_err(|e| format!("Pursuit request refused: {e:?}"))?;
            self.revision = revision;
            self.tag = Some(tag);
            self.requested_goal = Some(goal);
            self.next_request = now
                .checked_add(self.rate.ticks_for(Duration::from_millis(250)).unwrap())
                .ok_or("Pursuit clock exhausted")?;
            self.metrics.requests += 1;
        }
        let waypoint = self
            .path
            .as_ref()
            .and_then(|p| p.points.get(p.index))
            .copied();
        Ok(PursuitMotion {
            mode: directive.mode,
            goal: waypoint,
            speed: directive.speed,
            look_at,
        })
    }
}

impl super::Combat {
    #[cfg(test)]
    pub(in crate::simulation::combat) fn threat_policy_target(
        &self,
    ) -> Option<theia_core::player_life::LifeKey> {
        self.threat_policy_target_for(self.pve.as_ref()?.npc)
    }
    pub(in crate::simulation::combat) fn threat_policy_target_for(
        &self,
        npc: EntityKey,
    ) -> Option<theia_core::player_life::LifeKey> {
        self.retaliator(npc)?.policy.target()
    }
    pub(in crate::simulation::combat) fn threat_current_victim_for(
        &self,
        npc: EntityKey,
    ) -> Option<theia_core::player_life::LifeKey> {
        let actor = self.retaliator(npc)?;
        actor
            .pursuit
            .as_ref()
            .and_then(|r| r.directive().target)
            .or_else(|| actor.policy.target())
    }
    #[cfg(test)]
    pub(in crate::simulation::combat) fn threat_candidate(
        &self,
        world: &crate::simulation::World,
        life: theia_core::player_life::LifeKey,
    ) -> Option<policy::Target> {
        self.threat_candidate_for(world, self.pve.as_ref()?.npc, life)
    }
    pub(in crate::simulation::combat) fn threat_candidate_for(
        &self,
        world: &crate::simulation::World,
        npc: EntityKey,
        life: theia_core::player_life::LifeKey,
    ) -> Option<policy::Target> {
        let pve = self.retaliator(npc)?;
        let runtime = pve.pursuit.as_ref()?;
        let directive = runtime.directive();
        let target = self.pursuit_target(
            world,
            pve.npc,
            life.actor.entity.value(),
            runtime.settings.leash_metres,
            pve.profile.retaliation().reach_metres(),
        )?;
        let anchor = directive.anchor?;
        let position = self.creature_at(world, pve.npc)?.position;
        (target.key == life
            && target.alive
            && (target.visible || directive.target == Some(life))
            && distance(anchor, target.position) <= runtime.settings.leash_metres
            && distance(anchor, position) <= runtime.settings.leash_metres)
            .then_some(target)
    }
    #[cfg(test)]
    pub(in crate::simulation::combat) fn prepare_threat_transfer(
        &self,
        world: &crate::simulation::World,
        target: policy::Target,
    ) -> Result<ThreatTransfer> {
        self.prepare_threat_transfer_for(
            world,
            self.pve.as_ref().ok_or("Threat lost player life")?.npc,
            target,
        )
    }
    pub(in crate::simulation::combat) fn prepare_threat_transfer_for(
        &self,
        world: &crate::simulation::World,
        npc: EntityKey,
        target: policy::Target,
    ) -> Result<ThreatTransfer> {
        let pve = self
            .retaliator(npc)
            .ok_or("Threat lost exact creature life")?;
        if pve.error.is_some() {
            return Err("Threat pursuit authority unavailable".into());
        }
        let runtime = pve.pursuit.as_ref().ok_or("Threat lost pursuit")?;
        let position = self
            .creature_at(world, pve.npc)
            .filter(|c| c.current > 0)
            .ok_or("Threat lost living NPC")?
            .position;
        let changed = runtime.directive().target != Some(target.key);
        let mut state = runtime.state.clone();
        state
            .transfer(world.tick, position, target)
            .map_err(|e| format!("Threat pursuit transfer refused: {e:?}"))?;
        let revision = if changed {
            runtime
                .revision
                .checked_add(1)
                .ok_or("Threat path revision exhausted")?
        } else {
            runtime.revision
        };
        let mut policy = pve.policy.clone();
        let cancelled = if policy.target().is_some() {
            matches!(
                policy
                    .transfer(world.tick, target.key)
                    .map_err(|e| format!("Threat retaliation transfer refused: {e:?}"))?,
                theia_core::retaliation::Event::Cancelled { .. }
            )
        } else {
            policy
                .record_hit(world.tick, target.key)
                .map_err(|e| format!("Threat retaliation acquisition refused: {e:?}"))?;
            false
        };
        Ok(ThreatTransfer {
            npc,
            state,
            policy,
            revision,
            cancelled,
        })
    }
    pub(in crate::simulation::combat) fn commit_threat_transfer(
        &mut self,
        transfer: ThreatTransfer,
    ) {
        let pve = self
            .retaliator_mut(transfer.npc)
            .expect("Prepared exact threat life authority");
        let runtime = pve.pursuit.as_mut().expect("Prepared threat pursuit");
        if transfer.revision != runtime.revision {
            runtime.path = None;
            runtime.reply = None;
            runtime.tag = None;
            runtime.requested_goal = None;
            runtime.failed_route = false;
            runtime.next_scan = 0;
        }
        runtime.state = transfer.state;
        runtime.revision = transfer.revision;
        pve.policy = transfer.policy;
        pve.metrics.cancelled = pve
            .metrics
            .cancelled
            .saturating_add(u64::from(transfer.cancelled));
    }
    pub(in crate::simulation) fn poll_pursuit(&mut self, now: u64) {
        let Some(navigation) = &mut self.pursuit_navigation else {
            return;
        };
        let failure = navigation.pump(now).err();
        let mut poll = |pve: &mut super::Authority| {
            if let Some(runtime) = &mut pve.pursuit {
                if let Some(error) = failure {
                    pve.error = Some(format!("Pursuit navigation failed: {error:?}"));
                } else if runtime.tag.is_some()
                    && let Some(reply) = navigation.take_reply(pve.npc, now)
                {
                    runtime.reply = Some(reply);
                }
            }
        };
        self.pve.iter_mut().for_each(&mut poll);
        if self.field_retaliator_start == usize::MAX {
            self.retaliators.iter_mut().for_each(poll);
        } else {
            for &slot in &self.awake_slots {
                poll(&mut self.retaliators[slot]);
            }
        }
    }
    fn pursuit_target(
        &self,
        world: &crate::simulation::World,
        npc: EntityKey,
        id: u64,
        vision: f64,
        reach: f64,
    ) -> Option<policy::Target> {
        let player = self.actors.get(&id)?.life.as_ref()?;
        let key = player.state.key();
        if world.entity_key(id) != Some(key.actor) {
            return None;
        }
        let position = world.global_position(id)?;
        let creature = self.creature_at(world, npc)?;
        let visible = self.reachable(world, npc, key, vision);
        Some(policy::Target {
            key,
            position,
            alive: player.state.alive(),
            visible,
            in_melee: visible && distance(position, creature.position) <= reach,
        })
    }

    pub(super) fn prey_target(
        &self,
        world: &crate::simulation::World,
        wolf: EntityKey,
        prey: EntityKey,
        sight: f64,
        reach: f64,
    ) -> Option<policy::Target> {
        world.creature_kind(prey).wildlife_id()?;
        let from = self
            .creature_at(world, wolf)
            .filter(|c| c.current > 0)?
            .position;
        let victim = self.creature_at(world, prey)?;
        let spacing = distance(from, victim.position);
        if spacing > sight {
            return None;
        }
        let patch = world.procedural.as_ref()?.patch(from)?;
        let a = patch.frame.to_local(from)?;
        let b = patch.frame.to_local(victim.position)?;
        let visible = patch.covers(victim.position, None)
            && patch.scene.line_clear(
                bevy::math::Vec3::from_array(a.metres()),
                bevy::math::Vec3::from_array(b.metres()),
            );
        Some(policy::Target {
            // A wildlife respawn receives a fresh entity key, so generation one
            // is sufficient for the shared pursuit and strike clocks.
            key: theia_core::player_life::LifeKey {
                actor: prey,
                generation: std::num::NonZeroU64::MIN,
            },
            position: victim.position,
            alive: victim.current > 0,
            visible,
            in_melee: visible && spacing <= reach,
        })
    }
    pub(in crate::simulation) fn advance_pursuit(
        &mut self,
        world: &crate::simulation::World,
    ) -> Option<PursuitMotion> {
        let mut pve = self.pve.take()?;
        let blocked = world.patrol.as_ref().is_some_and(|p| p.motion_blocked);
        let motion = self.advance_creature_pursuit(world, &mut pve, blocked);
        self.pve = Some(pve);
        motion
    }
    pub(in crate::simulation) fn advance_population_pursuit(
        &mut self,
        world: &crate::simulation::World,
    ) -> Vec<(EntityKey, PursuitMotion)> {
        if self.field_retaliator_start != usize::MAX {
            self.awake_slots.truncate(self.field_retaliator_start);
            self.awake_slots
                .extend(world.awake_field_slots().filter_map(|slot| {
                    let actor = &world.population_motion[slot];
                    self.retaliator_slots
                        .get(&actor.key.entity.value())
                        .copied()
                }));
        }
        let active: Vec<_> = self.active_retaliators().collect();
        let mut actors = std::mem::take(&mut self.retaliators);
        let mut result = Vec::new();
        for slot in active {
            let pve = &mut actors[slot];
            let body = world.population_actor(pve.npc);
            if let Some(body) = body
                && pve.policy.target().is_none()
                && pve.pursuit.as_ref().is_some_and(|p| {
                    let mode = p.directive().mode;
                    mode == policy::Mode::Patrol
                        && world.targets.contains_key(&pve.npc.entity.value())
                        || mode == policy::Mode::Dead
                })
                && !world.awake_near(body.position())
                && world.follow.wolf_target(pve.npc).is_none()
            {
                continue;
            }
            if let Some(guide) = self.escort_victim(world, pve.npc)
                && let Some(wolf) = self.creature_at(world, pve.npc)
            {
                let [x, y, z] = wolf.position.metres();
                let [gx, gy, gz] = guide.position.metres();
                let biting = (x - gx).powi(2) + (y - gy).powi(2) + (z - gz).powi(2)
                    <= pve.profile.retaliation().reach_metres().powi(2);
                result.push((
                    pve.npc,
                    PursuitMotion {
                        mode: if biting {
                            policy::Mode::Attack
                        } else {
                            policy::Mode::Chase
                        },
                        goal: (!biting).then_some(guide.position),
                        speed: 4.,
                        look_at: Some(guide.position),
                    },
                ));
                continue;
            }
            let blocked = body.is_none_or(|p| p.blocked);
            if let Some(motion) = self.advance_creature_pursuit(world, pve, blocked) {
                result.push((pve.npc, motion));
            }
        }
        self.retaliators = actors;
        result
    }
    fn advance_creature_pursuit(
        &mut self,
        world: &crate::simulation::World,
        pve: &mut super::Authority,
        blocked: bool,
    ) -> Option<PursuitMotion> {
        let mut runtime = pve.pursuit.take()?;
        let result = (|| -> Result<PursuitMotion> {
            if pve.error.is_some() {
                return Err("Pursuit is halted after an authority error".into());
            }
            let (position, alive) = self
                .creature_at(world, pve.npc)
                .map(|c| (c.position, c.current > 0))
                // Explicit despawn ends engagement too. Position is unused by
                // the dead policy; it must not turn a valid retirement fatal.
                .unwrap_or((world.frame.origin(), false));
            let settings = runtime.settings();
            let directive = runtime.directive();
            let reach = pve.profile.retaliation().reach_metres();
            let target = directive.target.and_then(|key| {
                self.pursuit_target(
                    world,
                    pve.npc,
                    key.actor.entity.value(),
                    settings.leash_metres,
                    reach,
                )
                .or_else(|| {
                    self.prey_target(world, pve.npc, key.actor, settings.leash_metres, reach)
                })
            });
            let provoked = pve.policy.target().and_then(|key| {
                self.pursuit_target(
                    world,
                    pve.npc,
                    key.actor.entity.value(),
                    settings.leash_metres,
                    reach,
                )
                .filter(|t| t.key == key)
            });
            let candidates = if !world.creature_kind(pve.npc).neutral()
                && directive.mode == policy::Mode::Patrol
                && runtime.scan_due(world.tick)?
            {
                let mut candidates: Vec<_> = world
                    .players
                    .keys()
                    .filter_map(|id| {
                        self.pursuit_target(world, pve.npc, *id, settings.perception_metres, reach)
                    })
                    .collect();
                if self.wildlife_count != 0
                    && world.creature_kind(pve.npc).hunts_wildlife()
                    && !candidates
                        .iter()
                        .any(|target| target.alive && target.visible)
                {
                    candidates.extend(world.wildlife_keys().filter_map(|prey| {
                        self.prey_target(
                            world,
                            pve.npc,
                            prey,
                            settings.perception_metres.min(8.),
                            reach,
                        )
                    }));
                }
                candidates
            } else {
                Vec::new()
            };
            runtime.advance(
                world.tick,
                pve.npc,
                self.pursuit_navigation
                    .as_mut()
                    .ok_or("Pursuit navigation unavailable")?,
                policy::Observation {
                    position,
                    alive,
                    candidates: &candidates,
                    target,
                    provoked,
                    blocked,
                },
            )
        })();
        let mut motion = match result {
            Ok(motion) => motion,
            Err(error) => {
                pve.error = Some(error.to_string());
                PursuitMotion {
                    mode: policy::Mode::Blocked,
                    goal: None,
                    speed: 0.,
                    look_at: None,
                }
            }
        };
        if matches!(motion.mode, policy::Mode::Chase | policy::Mode::Attack) && pve.error.is_none()
        {
            if let Some(key) = runtime.directive().target
                && let Err(error) = pve.policy.record_hit(world.tick, key)
            {
                pve.error = Some(format!("Pursuit engagement failed: {error:?}"));
            }
        } else {
            pve.metrics.cancelled = pve
                .metrics
                .cancelled
                .saturating_add(u64::from(pve.policy.windup_until().is_some()));
            pve.policy =
                theia_core::retaliation::State::new(pve.profile.retaliation().clone(), world.rate);
        }
        // A fleeing animal keeps moving during the bite windup. Stay with it
        // inside melee reach while the ordinary attack clock runs.
        if motion.mode == policy::Mode::Attack
            && self.wildlife_count != 0
            && let Some(target) = runtime.directive().target
            && let Some(wolf) = self.creature_at(world, pve.npc)
            && let Some(prey) = self.prey_target(
                world,
                pve.npc,
                target.actor,
                pve.profile.retaliation().reach_metres(),
                pve.profile.retaliation().reach_metres(),
            )
            && prey.alive
            && prey.visible
        {
            let spacing = distance(wolf.position, prey.position);
            if spacing > 1.1 {
                let from = wolf.position.metres();
                let to = prey.position.metres();
                let fraction = (spacing - 1.1) / spacing;
                motion.goal = GlobalPosition::new(std::array::from_fn(|axis| {
                    from[axis] + (to[axis] - from[axis]) * fraction
                }));
                motion.mode = policy::Mode::Chase;
                motion.speed = runtime.settings().chase_speed;
            }
        }
        pve.pursuit = Some(runtime);
        Some(motion)
    }
}
impl crate::simulation::World {
    pub fn creature_pursuit_directive_for(&self, npc: EntityKey) -> Option<policy::Directive> {
        let combat = self.combat.as_ref()?;
        combat
            .retaliator(npc)?
            .pursuit
            .as_ref()
            .map(Runtime::directive)
    }
    /// Singleton metrics or sums across the bounded population. A population
    /// has independent anchors, so its aggregate last_anchor remains None.
    pub fn creature_pursuit_metrics(&self) -> Option<Metrics> {
        let combat = self.combat.as_ref()?;
        if let Some(runtime) = combat.pve.as_ref().and_then(|p| p.pursuit.as_ref()) {
            return Some(runtime.metrics());
        }
        let mut total = Metrics::default();
        let mut found = false;
        for runtime in combat.retaliators.iter().filter_map(|p| p.pursuit.as_ref()) {
            found = true;
            let m = runtime.metrics();
            total.acquisitions += m.acquisitions;
            total.chase_ticks += m.chase_ticks;
            total.attack_ticks += m.attack_ticks;
            total.returns += m.returns;
            total.arrivals += m.arrivals;
            total.blocked += m.blocked;
            total.requests += m.requests;
            total.published += m.published;
            total.rejected += m.rejected;
            total.failed += m.failed;
        }
        found.then_some(total)
    }
    pub fn creature_pursuit_directive(&self) -> Option<policy::Directive> {
        Some(
            self.combat
                .as_ref()?
                .pve
                .as_ref()?
                .pursuit
                .as_ref()?
                .directive(),
        )
    }
}

#[cfg(test)]
mod tests;
