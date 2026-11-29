//! Bounded support combat for a committed escort at the meeting point.
//! The friendly guard and participants can defeat the assigned wolves.
use super::{Journey, Plan, World, distance, step_toward};
use crate::dialogue::{ContactAction, ContactCue};
use bevy::math::Vec3;
use std::time::Duration;
use theia_core::{coordinates::GlobalPosition, facing::Facing, identity::EntityKey};

const SWORD_RANGE: f64 = 2.2;
const SPELL_RANGE: f64 = 9.;
const SWORD_WINDUP_MS: u64 = 350;
const SPELL_CAST_MS: u64 = 550;
const SWORD_RECOVERY_MS: u64 = 1800;
const SPELL_COOLDOWN_MS: u64 = 4800;

#[derive(Clone, Copy)]
struct Windup {
    target: usize,
    cue: ContactCue,
    hit_at: u64,
    ends_at: u64,
    resolved: bool,
}

#[derive(Clone, Copy, Default)]
pub(super) struct Fight {
    lives: [Option<EntityKey>; 3],
    threat: [u32; 3],
    engaged: bool,
    complete: bool,
    windup: Option<Windup>,
    swing_after: u64,
    spell_after: u64,
    last_slot: usize,
}

impl Fight {
    pub(super) fn cue(self, tick: u64) -> Option<ContactCue> {
        let windup = self.windup?;
        (tick < windup.ends_at).then_some(windup.cue)
    }

    pub(super) fn threat(self, wolf: EntityKey) -> Option<u32> {
        let slot = self.lives.iter().position(|key| *key == Some(wolf))?;
        let damage = self.threat[slot];
        (self.engaged && !self.complete && damage > 0).then_some(damage)
    }

    pub(super) fn finished(self) -> bool {
        self.complete
    }
}

fn visible(plan: &Plan, from: GlobalPosition, to: GlobalPosition) -> bool {
    crate::procedural::owner(from)
        .and_then(|id| plan.patches.get(&id))
        .is_some_and(|(patch, _)| {
            if !patch.covers(to, None) {
                return false;
            }
            patch
                .frame
                .to_local(from)
                .zip(patch.frame.to_local(to))
                .is_some_and(|(a, b)| {
                    patch
                        .scene
                        .line_clear(Vec3::from_array(a.metres()), Vec3::from_array(b.metres()))
                })
        })
}

fn live_position(world: &World, life: Option<EntityKey>) -> Option<GlobalPosition> {
    let key = life?;
    let target = world
        .targets
        .get(&key.entity.value())
        .filter(|target| target.key == key)?;
    Some(target.position)
}

pub(super) fn advance(
    world: &mut World,
    plan: &Plan,
    journey: &mut Journey,
    players: &[GlobalPosition],
) {
    let Some(pack) = &plan.pack else {
        return;
    };
    let meeting = *plan.route.last().unwrap();
    let range = f64::from(pack.assist.range_metres);
    let nearby = |position| {
        players
            .iter()
            .any(|&player| distance(player, position) <= f64::from(plan.policy.max_distance_metres))
    };
    journey.fight.engaged =
        nearby(journey.position) && distance(meeting, journey.position) <= range;
    if !journey.fight.engaged || journey.fight.complete {
        journey.fight.windup = None;
        return;
    }
    let allowed = |position| nearby(position) && distance(meeting, position) <= range;
    if journey.fight.lives[0].is_none() {
        let mut lives = [None; 3];
        for (i, slot) in pack.slots.clone().enumerate() {
            let life = world.escort_wolf(slot);
            if live_position(world, life).is_none() {
                return;
            }
            lives[i] = life;
        }
        journey.fight.lives = lives;
    }
    let tick = world.tick;
    let rate = world.rate;
    let ticks = |ms| rate.ticks_for(Duration::from_millis(ms)).unwrap_or(1);
    if let Some(mut windup) = journey.fight.windup.take() {
        if !windup.resolved && tick >= windup.hit_at {
            let (reach, damage) = match windup.cue.action {
                ContactAction::Sword => (SWORD_RANGE, 9),
                ContactAction::Cast => (SPELL_RANGE, 13),
            };
            if let Some(key) = journey.fight.lives[windup.target]
                && let Some(target) = live_position(world, Some(key))
                && distance(journey.position, target) <= reach
                && visible(plan, journey.position, target)
            {
                let applied = world.escort_hit(key, damage);
                journey.fight.threat[windup.target] =
                    journey.fight.threat[windup.target].saturating_add(applied);
            }
            windup.resolved = true;
        }
        if tick < windup.ends_at {
            journey.fight.windup = Some(windup);
            return;
        }
    }

    let live: Vec<_> = journey
        .fight
        .lives
        .iter()
        .enumerate()
        .filter_map(|(slot, key)| live_position(world, *key).map(|position| (slot, position)))
        .collect();
    if live.is_empty() {
        if distance(journey.position, meeting) < 0.25 {
            journey.fight.complete = true;
        } else {
            approach(
                plan,
                journey,
                meeting,
                world.rate,
                allowed,
                &pack.approaches[journey.fight.last_slot],
                true,
            );
        }
        return;
    }
    let Some((slot, position)) = live
        .into_iter()
        .filter(|(_, p)| distance(meeting, *p) <= range)
        .min_by(|(_, a), (_, b)| {
            distance(journey.position, *a).total_cmp(&distance(journey.position, *b))
        })
    else {
        return;
    };
    journey.fight.last_slot = slot;
    let reach = distance(journey.position, position);
    let can_see = visible(plan, journey.position, position);
    let action = if pack.assist.cast_spells
        && tick >= journey.fight.spell_after
        && reach <= SPELL_RANGE
        && can_see
    {
        journey.fight.spell_after = tick.saturating_add(ticks(SPELL_COOLDOWN_MS));
        Some((ContactAction::Cast, SPELL_CAST_MS, 720))
    } else if tick >= journey.fight.swing_after && reach <= SWORD_RANGE && can_see {
        journey.fight.swing_after = tick.saturating_add(ticks(SWORD_RECOVERY_MS));
        Some((ContactAction::Sword, SWORD_WINDUP_MS, 780))
    } else {
        None
    };
    if let Some((action, start, duration)) = action {
        let facing = Facing::towards(journey.position, position)
            .unwrap_or_default()
            .units();
        journey.fight.windup = Some(Windup {
            target: slot,
            cue: ContactCue {
                action,
                starts: tick,
                facing,
            },
            hit_at: tick.saturating_add(ticks(start)),
            ends_at: tick.saturating_add(ticks(duration)),
            resolved: false,
        });
    } else if reach > SWORD_RANGE || !can_see {
        approach(
            plan,
            journey,
            position,
            world.rate,
            allowed,
            &pack.approaches[slot],
            false,
        );
    }
}

fn approach(
    plan: &Plan,
    journey: &mut Journey,
    target: GlobalPosition,
    rate: theia_core::time::TickRate,
    allowed: impl Fn(GlobalPosition) -> bool,
    route: &[GlobalPosition],
    returning: bool,
) {
    let before = journey.position;
    if visible(plan, before, target) {
        step_toward(plan, journey, target, rate, &allowed);
        if before != journey.position {
            return;
        }
    }
    let Some((index, _)) = route
        .iter()
        .enumerate()
        .min_by(|(_, a), (_, b)| distance(before, **a).total_cmp(&distance(before, **b)))
    else {
        return;
    };
    let next = if returning {
        index.saturating_sub(1)
    } else {
        (index + 1).min(route.len() - 1)
    };
    step_toward(plan, journey, route[next], rate, allowed);
}

#[cfg(test)]
mod tests {
    use super::super::EventKey;
    use super::*;
    use crate::simulation::{
        combat::Event,
        population::{EscortPack, motion::Actor},
    };
    use theia_core::{npc::Assist, quests::journal::Journal, time::TickRate};

    #[test]
    fn ranger_draws_threat_per_wolf_and_can_finish_both_pack_sizes() {
        for count in [2, 3] {
            let mut world = World::with_procedural([8060., 8000.], 1.).unwrap();
            let rate = TickRate::Hz30;
            world.set_tick_rate(rate);
            let wolves: Vec<_> = [[8062., 8017.], [8061., 8019.], [8063., 8018.]]
                .into_iter()
                .take(count)
                .map(|point| world.spawn_development_target(point).unwrap())
                .collect();
            world
                .enable_combat(
                    include_bytes!("../../../../../content/gameplay/development-abilities.json"),
                    35,
                    2000,
                )
                .unwrap();
            let (mut world, profile, quest, npc) = super::super::tests::setup_in(world);
            let actor = world.join().unwrap();
            let plan = &world.follow.plans[&npc];
            let meeting = *plan.route.last().unwrap();
            let destination = plan.route.len();
            let patch = world
                .procedural
                .as_ref()
                .unwrap()
                .patch(meeting)
                .unwrap()
                .clone();
            let approaches = wolves
                .iter()
                .map(|&key| {
                    let position = live_position(&world, Some(key)).unwrap();
                    world
                        .population_motion
                        .push(Actor::new(key, position, patch.clone(), vec![]).unwrap());
                    vec![meeting, position]
                })
                .collect();
            world.follow.plans.get_mut(&npc).unwrap().pack = Some(EscortPack {
                assist: Assist {
                    wolves: count as u8,
                    ..Assist::default()
                },
                slots: 0..count,
                approaches,
            });
            let active = Journal::default()
                .propose_accept(profile.catalog(), &quest, &npc)
                .unwrap()
                .journal;
            world.sync_follow_journal(actor, &active).unwrap();
            world.players.get_mut(&actor).unwrap().position = meeting;
            let journey = world
                .follow
                .actors
                .get_mut(&actor)
                .unwrap()
                .get_mut(&npc)
                .unwrap();
            journey.position = meeting;
            journey.waypoint = destination;
            assert!(world.finished_follow_events(actor).is_empty());

            let mut casts = std::collections::BTreeSet::new();
            let mut swings = std::collections::BTreeSet::new();
            let mut deaths = Vec::new();
            let mut respawns = Vec::new();
            let mut saw_one_wolf_engaged = false;
            for _ in 0..rate.hz() * 32 {
                world.step();
                if let Some(cue) = world.follow.actors[&actor][&npc].fight.cue(world.tick) {
                    match cue.action {
                        ContactAction::Cast => {
                            casts.insert(cue.starts);
                        }
                        ContactAction::Sword => {
                            swings.insert(cue.starts);
                        }
                    }
                }
                for event in world.combat_events() {
                    match event {
                        Event::Died { target, .. } => {
                            assert_eq!(world.kill_recipient(event).unwrap(), None);
                            assert!(live_position(&world, Some(*target)).is_none());
                            deaths.push(*target);
                        }
                        Event::Respawned {
                            previous, target, ..
                        } => {
                            assert_ne!(target, previous);
                            assert!(live_position(&world, Some(*target)).is_some());
                            respawns.push(*previous);
                        }
                        _ => {}
                    }
                }
                let mut ranger_targets = 0;
                for target in world.combat_snapshot(actor).unwrap().targets {
                    if wolves.contains(&target.key) && target.current > 0 {
                        let actual_damage = target.maximum - target.current;
                        let threat = world.follow.wolf_target(target.key).map(|(_, score)| score);
                        assert_eq!(threat, (actual_damage > 0).then_some(actual_damage));
                        ranger_targets += usize::from(threat.is_some());
                    }
                }
                saw_one_wolf_engaged |= ranger_targets == 1 && deaths.is_empty();
                if deaths.len() < count {
                    assert!(world.finished_follow_events(actor).is_empty());
                }
            }
            assert!(casts.len() > 1 && swings.len() > 1);
            assert!(saw_one_wolf_engaged);
            assert_eq!(deaths.len(), count);
            assert_eq!(respawns, deaths);
            assert!(wolves.iter().all(|wolf| deaths.contains(wolf)));
            assert_eq!(
                world.finished_follow_events(actor),
                [EventKey::FollowNpc(npc.clone())]
            );
            assert!(distance(world.follow.actors[&actor][&npc].position, meeting) < 0.25);
        }
    }
}
