//! Opt-in authority observation; transport and Bevy adoption are separate slices.
use crate::{
    Result,
    creature_attack_wire::{Observation, Profile, Windup},
    simulation::World,
};
use std::sync::Arc;
impl World {
    pub fn enable_public_creature_attacks(&mut self) -> Result<()> {
        if self.tick != 0 || !self.players.is_empty() || !self.classic {
            return Err("Public creature attacks require pre-admission classic World".into());
        }
        let combat = self
            .combat
            .as_ref()
            .ok_or("Public creature attacks require combat")?;
        if combat.public_attack.is_some()
            || combat.public_population_attack.is_some()
            || !combat.ordinary_target_ready()
        {
            return Err(
                "Public creature attacks require ready pursuit/life and no prior adoption".into(),
            );
        }
        let profile = Arc::new(Profile::new(combat.pve.as_ref().unwrap().profile.clone()));
        self.combat.as_mut().unwrap().public_attack = Some(profile);
        Ok(())
    }
    pub fn public_creature_attack_profile(&self) -> Option<&Arc<Profile>> {
        self.combat.as_ref()?.public_attack.as_ref()
    }
    pub fn public_creature_attack_snapshot(&self) -> Result<Option<Observation>> {
        let Some(combat) = self.combat.as_ref() else {
            return Ok(None);
        };
        let Some(profile) = &combat.public_attack else {
            return Ok(None);
        };
        let pve = combat
            .pve
            .as_ref()
            .ok_or("Public creature attacks lost life authority")?;
        self.check_public_attack_authority()?;
        self.creature_attack_observation(combat, pve, profile)
            .map(Some)
    }
    fn check_public_attack_authority(&self) -> Result<()> {
        if self.creature_threat_error().is_some() || self.creature_reset_error().is_some() {
            return Err("Public creature attack authority unavailable".into());
        }
        Ok(())
    }
    fn creature_attack_observation(
        &self,
        combat: &super::Combat,
        pve: &super::Authority,
        profile: &Profile,
    ) -> Result<Observation> {
        if pve.error.is_some() || pve.profile.hash() != profile.life().hash() {
            return Err("Public creature attack authority unavailable".into());
        }
        let creature = combat.creature_at(self, pve.npc);
        let alive = creature.is_some_and(|c| c.current > 0);
        let can_attack = pve
            .pursuit
            .as_ref()
            .is_some_and(|p| p.directive().can_attack);
        let target = pve.policy.target().filter(|key| {
            self.targets
                .get(&key.actor.entity.value())
                .is_some_and(|target| {
                    target.key == key.actor && target.kind.wildlife_id().is_some()
                })
                || (self.entity_key(key.actor.entity.value()) == Some(key.actor)
                    && combat
                        .actors
                        .get(&key.actor.entity.value())
                        .and_then(|a| a.life.as_ref())
                        .is_some_and(|p| p.state.alive() && p.state.key() == *key))
        });
        let escort = combat.escort_victim(self, pve.npc);
        let windup = if let Some(guide) = escort {
            let duration = profile
                .windup_ticks(self.rate)
                .ok_or("Escort wolf clock exhausted")?;
            let cycle = duration + u64::from(self.rate.hz());
            let phase = self.tick % cycle;
            creature.and_then(|wolf| {
                let distance = wolf
                    .position
                    .metres()
                    .into_iter()
                    .zip(guide.position.metres())
                    .map(|(a, b)| (a - b).powi(2))
                    .sum::<f64>();
                (phase < duration && distance <= pve.profile.retaliation().reach_metres().powi(2))
                    .then_some(Windup {
                        target: guide.key,
                        starts: self.tick - phase,
                        completes: self.tick - phase + duration,
                    })
            })
        } else if alive && can_attack {
            match target.zip(pve.policy.windup_until()) {
                Some((target, completes)) => {
                    let duration = profile
                        .windup_ticks(self.rate)
                        .ok_or("Public creature attack clock exhausted")?;
                    let starts = completes
                        .checked_sub(duration)
                        .ok_or("Invalid public creature attack start")?;
                    Some(Windup {
                        target: target.actor,
                        starts,
                        completes,
                    })
                }
                None => None,
            }
        } else {
            None
        };
        let value = Observation {
            profile: profile.hash(),
            creature: pve.npc,
            tick: self.tick,
            windup,
        };
        if !crate::creature_attack_wire::valid(profile, self.rate, &value) {
            return Err("Invalid public creature authority observation".into());
        }
        Ok(value)
    }
    /// Authority-only opt-in. Normal launch remains gated until priority
    /// transport and multi-NPC presentation are connected and qualified.
    pub fn enable_public_population_attacks(&mut self) -> Result<()> {
        if self.tick != 0 || !self.players.is_empty() || !self.classic || self.population.is_none()
        {
            return Err("Public population attacks require inactive classic population".into());
        }
        let combat = self
            .combat
            .as_ref()
            .ok_or("Public population attacks require combat")?;
        combat.checked_reset_encounters()?;
        if combat.pve.is_some()
            || combat.retaliators.is_empty()
            || combat.public_attack.is_some()
            || combat.public_population_attack.is_some()
            || combat.lives.as_ref().is_none_or(|l| !l.ready())
        {
            return Err(
                "Public population attacks require matching pursuit/life authorities".into(),
            );
        }
        let profile = Arc::new(
            crate::creature_attack_wire::population::PopulationProfile::new(Arc::new(
                Profile::new(combat.retaliators[0].profile.clone()),
            )),
        );
        self.combat.as_mut().unwrap().public_population_attack = Some(profile);
        Ok(())
    }
    pub fn public_population_attack_profile(
        &self,
    ) -> Option<&Arc<crate::creature_attack_wire::population::PopulationProfile>> {
        self.combat.as_ref()?.public_population_attack.as_ref()
    }
    /// Single-view diagnostic. Larger realms require a player neighbourhood.
    pub fn public_population_attack_snapshot(
        &self,
    ) -> Result<Option<crate::creature_attack_wire::population::Frame>> {
        let regional = self.combat.as_ref().is_some_and(|combat| {
            combat.retaliators.len() > crate::creature_attack_wire::population::MAX_ACTORS
        });
        if regional && let Some(&actor) = self.players.keys().next() {
            return self.public_population_attack_snapshot_for(actor);
        }
        self.attack_frame(None)
    }
    pub fn public_population_attack_snapshot_for(
        &self,
        actor: u64,
    ) -> Result<Option<crate::creature_attack_wire::population::Frame>> {
        let observer = self
            .players
            .get(&actor)
            .ok_or("Missing population attack observer")?;
        self.attack_frame(Some(&self.visible_targets(observer)))
    }
    fn attack_frame(
        &self,
        view: Option<&[crate::targeting::Target]>,
    ) -> Result<Option<crate::creature_attack_wire::population::Frame>> {
        let Some(combat) = &self.combat else {
            return Ok(None);
        };
        let Some(profile) = &combat.public_population_attack else {
            return Ok(None);
        };
        if combat.retaliators.len() + combat.wildlife_count != combat.creatures.len()
            || combat.retaliators.len() != combat.retaliator_slots.len()
        {
            return Err("Public population attack identities unavailable".into());
        }
        // Validate shared state once per observer, outside the visible list.
        self.check_public_attack_authority()?;
        let observe = |pve| self.creature_attack_observation(combat, pve, profile.source());
        let mut actors = if let Some(targets) = view {
            targets
                .iter()
                .filter(|target| target.kind.wildlife_id().is_none())
                .map(|target| {
                    let pve = combat
                        .retaliator(target.key)
                        .ok_or("Population attack lost exact visible creature")?;
                    observe(pve)
                })
                .collect::<Result<Vec<_>>>()?
        } else if combat.retaliators.len() <= crate::creature_attack_wire::population::MAX_ACTORS {
            combat
                .retaliators
                .iter()
                .map(observe)
                .collect::<Result<Vec<_>>>()?
        } else {
            Vec::new()
        };
        actors.sort_by_key(|v| v.creature.entity);
        let frame = crate::creature_attack_wire::population::Frame {
            epoch: self.epoch,
            tick: self.tick,
            actors,
        };
        crate::creature_attack_wire::population::encode(profile, self.rate, &frame)?;
        Ok(Some(frame))
    }
}
