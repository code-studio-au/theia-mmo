//! Independent nonblocking creature bodies using the ordinary checked controller.
use super::super::{
    World,
    creatures::{PursuitMotion, motion},
};
use crate::{
    Result, chunks::Coverage, kinematic, procedural::Patch, targeting::Kind, wire::Intent,
};
use std::sync::Arc;
use theia_core::{coordinates::GlobalPosition, facing::Facing, identity::EntityKey, pursuit::Mode};

pub(in crate::simulation) struct Actor {
    pub key: EntityKey,
    pub kind: Kind,
    pub blocked: bool,
    pub facing: Facing,
    home: GlobalPosition,
    position: GlobalPosition,
    body: kinematic::Motion,
    patch: Arc<Patch>,
    coverage: Coverage,
    roaming: Vec<Vec<GlobalPosition>>,
    excursion: usize,
    waypoint: usize,
    wander_after: u64,
    next_plan: u64,
    patrol_goal: Option<GlobalPosition>,
    wander_cycle: u64,
    flee_trail: Vec<GlobalPosition>,
    flee_limit: f64,
}
impl Actor {
    pub fn new(
        key: EntityKey,
        position: GlobalPosition,
        patch: Arc<Patch>,
        roaming: Vec<Vec<GlobalPosition>>,
    ) -> Result<Self> {
        let coverage = Coverage::procedural_cells(patch.frame, patch.ids.iter().copied())?;
        let [x, _, z] = position.metres();
        let flee_limit = roaming
            .iter()
            .flatten()
            .fold(26_f64, |radius, point| {
                let [a, _, b] = point.metres();
                radius.max((a - x).hypot(b - z) + 6.)
            })
            .min(48.);
        Ok(Self {
            key,
            kind: Kind::Creature,
            blocked: false,
            facing: Facing::default(),
            home: position,
            position,
            body: kinematic::Motion::default(),
            patch,
            coverage,
            roaming,
            excursion: 0,
            waypoint: 0,
            wander_after: 0,
            next_plan: 0,
            patrol_goal: None,
            wander_cycle: 0,
            flee_trail: Vec::new(),
            flee_limit,
        })
    }
    pub fn with_kind(mut self, kind: Kind) -> Self {
        self.kind = kind;
        self
    }
    pub fn respawn(&mut self, key: EntityKey) -> GlobalPosition {
        self.next_plan = 0;
        self.patrol_goal = None;
        self.key = key;
        self.position = self.home;
        self.facing = Facing::default();
        self.body = kinematic::Motion::default();
        self.blocked = false;
        self.waypoint = 0;
        self.wander_after = 0;
        self.flee_trail.clear();
        if self.kind.wildlife_id().is_some() {
            self.excursion = key.entity.value() as usize % self.roaming.len().max(1);
        }
        self.home
    }
    pub(in crate::simulation) fn position(&self) -> GlobalPosition {
        self.position
    }
    pub fn advance(
        &mut self,
        world: &mut World,
        mut directive: PursuitMotion,
        neighbours: &[(EntityKey, GlobalPosition)],
    ) {
        if self.blocked || directive.mode != Mode::Patrol {
            self.next_plan = 0;
            self.patrol_goal = None;
        }
        if directive.mode != Mode::Patrol {
            // Pursuit returns to the captured interruption anchor, which may
            // lie midway along this segment. Preserve the next checked waypoint
            // instead of cutting diagonally home; respawn resets it separately.
            self.wander_after = 0;
        }
        if !world.targets.contains_key(&self.key.entity.value()) || directive.mode == Mode::Dead {
            self.body = kinematic::Motion::default();
            return;
        }
        if directive.mode == Mode::Blocked {
            self.blocked = true;
            return;
        }
        self.blocked = false;
        if directive.mode == Mode::Patrol && !self.roaming.is_empty() {
            // Cache route decisions only. Threats, physics and attack interrupts run every tick.
            let graduated = crate::optimise::enabled(crate::optimise::AI) && world.rate.hz() >= 20;
            if graduated && world.tick < self.next_plan {
                if let Some(goal) = self.patrol_goal {
                    directive.goal = Some(goal);
                    directive.speed = if self.kind.wildlife_id().is_some() {
                        1.2
                    } else {
                        1.5
                    };
                }
            } else {
                let pause = if self.kind.wildlife_id().is_some() {
                    (12, 13)
                } else {
                    (2, 5)
                };
                if self.wander_after == 0 {
                    let hz = u64::from(world.rate.hz());
                    let delay = if self.kind.enemy_group().is_some()
                        && world
                            .population_slots
                            .get(&self.key.entity.value())
                            .is_some_and(|slot| *slot >= world.field_start())
                    {
                        // Newly visible wild enemies often wake on the same tick.
                        // Spread departures across the next six seconds without
                        // changing the start of a resumed, interrupted segment.
                        let seed = crate::navigation::field_routes::home_seed(self.home);
                        hz / 5 + seed.rotate_left(17) % (6 * hz - 2 * (hz / 5))
                    } else {
                        let pause = if self.kind.wildlife_id().is_some() && self.flee_limit > 26. {
                            (1, 8)
                        } else {
                            pause
                        };
                        hz * (pause.0 + self.key.entity.value() % pause.1)
                    };
                    self.wander_after = world.tick.saturating_add(delay);
                }
                if world.tick >= self.wander_after {
                    let route = &self.roaming[self.excursion];
                    while self.waypoint < route.len() {
                        let mut point = route[self.waypoint].metres();
                        point[1] += f64::from(crate::world::PAWN_Y);
                        let p = self.position.metres();
                        if (p[0] - point[0]).hypot(p[2] - point[2]) > 0.1 {
                            directive.goal = GlobalPosition::new(point);
                            directive.speed = if self.kind.wildlife_id().is_some() {
                                1.2
                            } else {
                                1.5
                            };
                            break;
                        }
                        self.waypoint += 1;
                    }
                    if self.waypoint == route.len() {
                        self.wander_cycle = self.wander_cycle.wrapping_add(1);
                        let random = self
                            .key
                            .entity
                            .value()
                            .wrapping_mul(6364136223846793005)
                            .wrapping_add(self.wander_cycle.wrapping_mul(1442695040888963407));
                        self.excursion = (random as usize) % self.roaming.len();
                        self.waypoint = 0;
                        self.wander_after = world.tick.saturating_add(
                            u64::from(world.rate.hz()) * (pause.0 + random % pause.1),
                        );
                    }
                }
                if graduated {
                    let hz = u64::from(world.rate.hz());
                    self.patrol_goal = directive.goal;
                    self.next_plan = if let Some(goal) = directive.goal {
                        let [x, _, z] = self.position.metres();
                        let [gx, _, gz] = goal.metres();
                        let near = world.players.values().any(|p| {
                            let [a, _, b] = p.position.metres();
                            (a - x).powi(2) + (b - z).powi(2) <= 1600.
                        });
                        let step = hz.div_ceil(if near { 10 } else { 5 });
                        let remaining = (gx - x).hypot(gz - z);
                        let interval = if remaining > 0.1 + step as f64 * 5. / hz as f64 {
                            step
                        } else {
                            1
                        };
                        world.tick.saturating_add(interval)
                    } else {
                        self.wander_after.min(world.tick.saturating_add(hz))
                    };
                }
            }
        }
        let mut intent = Intent::default();
        let mut distance = 0.;
        if let Some(goal) = directive.goal {
            let a = self.position.metres();
            let b = goal.metres();
            let dx = b[0] - a[0];
            let dz = b[2] - a[2];
            distance = dx.hypot(dz);
            let seconds = f64::from(world.rate.seconds());
            let scale = distance.min(f64::from(directive.speed) * seconds) / (5. * seconds);
            if distance > 0.000001 {
                intent.axes = [
                    (dx / distance * scale * 1000.).round() as i16,
                    (dz / distance * scale * 1000.).round() as i16,
                ];
            }
        }
        // Soft steering, never actor collision or displacement of another body.
        // Only steer an established chase route or an attacking creature; return
        // paths, dead actors and unavailable navigation keep their old behavior.
        if directive.mode == Mode::Attack
            || (directive.mode == Mode::Chase && directive.goal.is_some())
        {
            let push = separation(self.key, self.position, neighbours);
            let base = intent.axes.map(|v| f64::from(v) / 200.);
            let velocity = [base[0] + push[0], base[1] + push[1]];
            let speed = velocity[0].hypot(velocity[1]);
            let limit = if directive.mode == Mode::Attack {
                1.0
            } else {
                f64::from(directive.speed)
            };
            let scale = if speed > limit { limit / speed } else { 1. };
            intent.axes = velocity.map(|v| (v * scale * 200.).round() as i16);
        }
        // The patch is immutable, and other bodies cannot push a standing
        // actor. Preserve the last checked support while paused. Airborne
        // actors and every moving step still go through normal collision.
        if self.body.grounded() && intent.axes == [0, 0] && directive.goal.is_none() {
            if let Some(facing) = directive
                .look_at
                .and_then(|target| Facing::towards(self.position, target))
            {
                self.facing = facing;
            }
            return;
        }
        let before = self.body;
        let Ok(position) = motion::step(
            &self.patch,
            &self.coverage,
            &mut self.body,
            self.position,
            intent,
            world.rate,
        ) else {
            self.blocked = true;
            return;
        };
        let a = self.position.metres();
        let b = position.metres();
        if directive.goal.is_some() && distance > 0.01 && (b[0] - a[0]).hypot(b[2] - a[2]) < 0.00001
        {
            self.body = before;
            self.blocked = true;
            return;
        }
        if !world.move_creature_target(self.key, position) {
            self.body = before;
            return;
        }
        if let Some(facing) = directive
            .look_at
            .and_then(|target| Facing::towards(position, target))
            .or_else(|| {
                directive
                    .goal
                    .and_then(|_| Facing::towards(self.position, position))
            })
        {
            self.facing = facing;
        }
        self.position = position;
    }

    /// React against a bounded, authoritative snapshot. Once the threat leaves,
    /// retrace the accepted controller path before resuming the checked patrol.
    pub(super) fn wildlife_directive(&mut self, threats: &[GlobalPosition]) -> PursuitMotion {
        let [x, y, z] = self.position.metres();
        let planar_distance = |p: GlobalPosition| {
            let [px, _, pz] = p.metres();
            (px - x).hypot(pz - z)
        };
        let threat = threats
            .iter()
            .copied()
            .filter(|&p| {
                planar_distance(p) <= 8. && (p.metres()[1] - y).abs() < 3. && self.clear(p)
            })
            .min_by(|&a, &b| planar_distance(a).total_cmp(&planar_distance(b)));
        if let Some(threat) = threat {
            if self.flee_trail.len() < 64
                && self
                    .flee_trail
                    .last()
                    .is_none_or(|&p| planar_distance(p) >= 1.25)
            {
                self.flee_trail.push(self.position);
            }
            let [tx, _, tz] = threat.metres();
            let [hx, _, hz] = self.home.metres();
            let away = (z - tz).atan2(x - tx);
            // Try wider turns after a blocked step to get around small obstacles.
            let bearings = if self.blocked {
                [1.05, -1.05, 1.9, -1.9, 0.]
            } else {
                [0., 0.6, -0.6, 1.9, -1.9]
            };
            let goal = bearings
                .into_iter()
                .filter_map(|offset| {
                    let angle = away + offset;
                    let next = [x + angle.cos() * 2., y, z + angle.sin() * 2.];
                    if (next[0] - hx).hypot(next[2] - hz) > self.flee_limit {
                        return None;
                    }
                    GlobalPosition::new(next).filter(|&p| self.clear(p))
                })
                .next();
            return PursuitMotion {
                mode: Mode::Return,
                goal,
                speed: if self.kind == Kind::Rabbit { 3.3 } else { 3.7 },
                look_at: None,
            };
        }
        while let Some(&point) = self.flee_trail.last() {
            if planar_distance(point) <= 0.1 {
                self.flee_trail.pop();
                continue;
            }
            return PursuitMotion {
                mode: Mode::Return,
                goal: Some(point),
                speed: 1.2,
                look_at: None,
            };
        }
        PursuitMotion {
            mode: Mode::Patrol,
            goal: None,
            speed: 0.,
            look_at: None,
        }
    }

    fn clear(&self, to: GlobalPosition) -> bool {
        let (Some(from), Some(to)) = (
            self.patch.frame.to_local(self.position),
            self.patch.frame.to_local(to),
        ) else {
            return false;
        };
        self.patch.scene.line_clear(
            bevy::math::Vec3::from_array(from.metres()),
            bevy::math::Vec3::from_array(to.metres()),
        )
    }
}

// Theia crowd-readability policy: 1.6 m preferred spacing, at most 1 m/s
// avoidance. Snapshot neighbours ensure deterministic, order-independent intent.
fn separation(
    key: EntityKey,
    position: GlobalPosition,
    neighbours: &[(EntityKey, GlobalPosition)],
) -> [f64; 2] {
    let p = position.metres();
    let mut force = [0.; 2];
    for (other, position) in neighbours {
        if *other == key {
            continue;
        }
        let q = position.metres();
        if (p[1] - q[1]).abs() > 1.5 {
            continue;
        }
        let mut delta = [p[0] - q[0], p[2] - q[2]];
        let distance = delta[0].hypot(delta[1]);
        if distance >= 1.6 {
            continue;
        }
        if distance < 0.0001 {
            let low = key.entity.value().min(other.entity.value());
            let high = key.entity.value().max(other.entity.value());
            let angle = ((low.wrapping_mul(31) ^ high.wrapping_mul(17)) % 360) as f64
                * std::f64::consts::PI
                / 180.;
            let sign = if key.entity.value() < other.entity.value() {
                1.
            } else {
                -1.
            };
            delta = [angle.cos() * sign, angle.sin() * sign];
        } else {
            delta = delta.map(|v| v / distance);
        }
        let weight = (1.6 - distance) / 1.6;
        for i in 0..2 {
            force[i] += delta[i] * weight;
        }
    }
    let length = force[0].hypot(force[1]);
    if length > 1. {
        force = force.map(|v| v / length);
    }
    force
}

#[cfg(test)]
mod tests {
    use super::*;
    use theia_core::identity::{EntityId, WorldEpoch};
    #[test]
    fn wildlife_waits_then_roams_and_flees_below_player_running_speed() {
        use theia_core::time::TickRate;
        let rate = TickRate::Hz30;
        let (mut world, key) = crate::simulation::creatures::tests::fixture(rate);
        let home = world.targets[&key.entity.value()].position;
        let [x, y, z] = home.metres();
        let patch = world
            .procedural
            .as_ref()
            .unwrap()
            .patch(home)
            .unwrap()
            .clone();
        let route = vec![
            patch.try_spawn(x, z).unwrap(),
            patch.try_spawn(x + 6., z).unwrap(),
            patch.try_spawn(x, z).unwrap(),
        ];
        for kind in [
            Kind::Rabbit,
            Kind::Fox,
            Kind::Deer,
            Kind::Boar,
            Kind::Goat,
            Kind::Sheep,
            Kind::Squirrel,
            Kind::Hen,
            Kind::Reindeer,
        ] {
            let mut actor = Actor::new(key, home, patch.clone(), vec![route.clone()])
                .unwrap()
                .with_kind(kind);
            world.tick = 1;
            let idle = actor.wildlife_directive(&[]);
            actor.advance(&mut world, idle, &[]);
            let resume = actor.wander_after;
            assert!(resume - world.tick >= 12 * u64::from(rate.hz()));
            world.tick = resume - 1;
            actor.advance(&mut world, idle, &[]);
            assert!((actor.position.metres()[0] - x).abs() < 0.01);
            world.tick = resume;
            actor.advance(&mut world, idle, &[]);
            assert!(actor.position.metres()[0] > x + 0.01);

            let threat = GlobalPosition::new([x - 4., y, z]).unwrap();
            let before = actor.position.metres()[0];
            for _ in 0..rate.hz() {
                world.tick += 1;
                let fleeing = actor.wildlife_directive(&[threat]);
                actor.advance(&mut world, fleeing, &[]);
            }
            assert!((3.1..4.1).contains(&(actor.position.metres()[0] - before)));
            let next = EntityKey {
                epoch: key.epoch,
                entity: EntityId::new(99).unwrap(),
            };
            assert_eq!(actor.respawn(next), home);
            assert!(actor.flee_trail.is_empty());
            assert_eq!(actor.wander_after, 0);
        }
    }
    #[test]
    fn interrupted_roaming_resumes_from_captured_anchor_without_cutting_back_home() {
        use theia_core::{player_life::LifeKey, pursuit, time::TickRate};
        let settings = crate::simulation::creatures::Profile::from_json(include_bytes!(
            "../../../../../content/gameplay/development-creature-deflect-pursuit.json"
        ))
        .unwrap()
        .definition()
        .aggro()
        .unwrap();
        for rate in [TickRate::Hz20, TickRate::Hz30, TickRate::Hz60] {
            let (mut world, key) = crate::simulation::creatures::tests::fixture(rate);
            let home = world.targets[&key.entity.value()].position;
            let patch = world
                .procedural
                .as_ref()
                .unwrap()
                .patch(home)
                .unwrap()
                .clone();
            let [x, _, z] = home.metres();
            let feet = |x, z| patch.try_spawn(x, z).unwrap();
            let centre = |point: GlobalPosition| {
                let mut p = point.metres();
                p[1] += f64::from(crate::world::PAWN_Y);
                GlobalPosition::new(p).unwrap()
            };
            let route = vec![
                feet(x, z),
                feet(x + 10., z),
                feet(x + 10., z + 10.),
                feet(x + 10., z),
                feet(x, z),
            ];
            // Interrupt midway along the second, perpendicular segment.
            let anchor = centre(feet(x + 10., z + 4.));
            let mut actor = Actor::new(key, home, patch.clone(), vec![route]).unwrap();
            actor.position = anchor;
            actor.waypoint = 2;
            actor.wander_after = 1;
            assert!(world.move_creature_target(key, anchor));
            let target = pursuit::Target {
                key: LifeKey {
                    actor: EntityKey {
                        epoch: key.epoch,
                        entity: EntityId::new(999).unwrap(),
                    },
                    generation: std::num::NonZeroU64::MIN,
                },
                position: anchor,
                alive: true,
                visible: true,
                in_melee: true,
            };
            let mut policy = pursuit::State::new(settings, key, rate).unwrap();
            for tick in 1..=3 {
                world.tick = tick;
                let directive = policy
                    .advance(
                        tick,
                        pursuit::Observation {
                            position: actor.position,
                            alive: true,
                            candidates: &[],
                            target: (tick == 1).then_some(target),
                            provoked: (tick == 1).then_some(target),
                            blocked: false,
                        },
                    )
                    .unwrap();
                assert_eq!(
                    directive.mode,
                    [Mode::Attack, Mode::Return, Mode::Patrol][tick as usize - 1]
                );
                if tick == 2 {
                    assert_eq!(directive.goal, Some(anchor));
                }
                actor.advance(
                    &mut world,
                    PursuitMotion {
                        mode: directive.mode,
                        goal: directive.goal,
                        speed: directive.speed,
                        look_at: None,
                    },
                    &[],
                );
            }
            // Let the ordinary idle delay expire, then observe actual collision-
            // controlled motion. Resetting to waypoint zero moves diagonally home.
            for tick in 4..=u64::from(rate.hz()) * 7 {
                world.tick = tick;
                actor.advance(
                    &mut world,
                    PursuitMotion {
                        mode: Mode::Patrol,
                        goal: None,
                        speed: 0.,
                        look_at: None,
                    },
                    &[],
                );
                assert!(!actor.blocked);
            }
            let now = actor.position.metres();
            assert!(
                (now[0] - anchor.metres()[0]).abs() < 0.1,
                "{rate:?}: resumed toward home across the route corner: {now:?}"
            );
            assert!(now[2] > anchor.metres()[2] + 0.5);
            let next = EntityKey {
                epoch: key.epoch,
                entity: EntityId::new(1000).unwrap(),
            };
            assert_eq!(actor.respawn(next), home);
            assert_eq!(actor.waypoint, 0);
            assert_eq!(actor.wander_after, 0);
        }
    }

    #[test]
    fn overlap_separates_symmetrically_and_force_is_bounded() {
        let key = |id| EntityKey {
            epoch: WorldEpoch::new(1).unwrap(),
            entity: EntityId::new(id).unwrap(),
        };
        let at = GlobalPosition::new([1e9, 0.9, -1e9]).unwrap();
        let neighbours = vec![(key(1), at), (key(2), at)];
        let a = separation(key(1), at, &neighbours);
        let b = separation(key(2), at, &neighbours);
        assert!((a[0] + b[0]).abs() < 1e-9 && (a[1] + b[1]).abs() < 1e-9);
        assert!((a[0].hypot(a[1]) - 1.).abs() < 1e-9);
        let crowded: Vec<_> = (1..=16).map(|i| (key(i), at)).collect();
        let force = separation(key(1), at, &crowded);
        assert!(force[0].hypot(force[1]) <= 1.000001);
        let remote = GlobalPosition::new([1e9 + 2., 0.9, -1e9]).unwrap();
        assert_eq!(separation(key(1), at, &[(key(2), remote)]), [0.; 2]);
    }
}
