//! Reuses the existing remote-pawn interpolation math for moving target visuals.
//! Lifecycle/selection/hits stay authoritative; fresh keys start a fresh track.
use super::Assets;
use crate::{
    floating_origin::Frame,
    network::{Network, RemotePawn},
};
use bevy::{ecs::system::SystemParam, prelude::*};
use theia_core::{coordinates::GlobalPosition, identity::EntityKey};
#[derive(Resource, Default, serde::Serialize)]
pub(crate) struct Metrics {
    pub enabled: bool,
    pub catch_up_speed_mps: f32,
    pub samples: u64,
    pub moving_frames: u64,
    pub blended_frames: u64,
    pub authority_updates: u64,
    pub max_authority_lag_m: f64,
    pub max_frame_displacement_m: f64,
    pub max_presented_speed_mps: f64,
}
#[derive(SystemParam)]
pub(super) struct Presentation<'w> {
    pub network: Res<'w, Network>,
    pub frame: Res<'w, Frame>,
    pub assets: Res<'w, Assets>,
    pub time: Res<'w, Time>,
    pub metrics: ResMut<'w, Metrics>,
    pub creatures: Option<Res<'w, crate::creature_visual::Pending>>,
}
#[derive(Component)]
pub(crate) struct TargetMotion {
    track: RemotePawn,
    // One tick of playout headroom absorbs uneven delivery. Only the active
    // segment consumes render time. Queued poses are local to this incarnation.
    remaining: f32,
    pending: std::collections::VecDeque<(GlobalPosition, f32)>,
    tick: u64,
    previous: GlobalPosition,
}
impl TargetMotion {
    pub(super) fn new(key: EntityKey, position: GlobalPosition, tick: u64) -> Self {
        Self {
            track: RemotePawn::stationary(key.entity.value(), position),
            tick,
            previous: position,
            remaining: 0.,
            pending: Default::default(),
        }
    }
    pub(crate) fn global(&self) -> GlobalPosition {
        self.track.global_sample()
    }
    pub(super) fn observe(
        &mut self,
        position: GlobalPosition,
        tick: u64,
        hz: u32,
        seconds: f32,
        metrics: &mut Metrics,
    ) -> GlobalPosition {
        if tick > self.tick {
            let period = 1. / hz.max(1) as f32;
            if self.track.segment_distance(position).is_none() {
                self.pending.clear();
                self.remaining = 0.;
                self.track.retarget(position, period);
            } else {
                // A view can be silent for hours when nothing moves.
                let mut span = (tick - self.tick).min(3) as f32 * period;
                if self.pending.len() >= 3 {
                    // Skip obsolete poses after a delivery burst.
                    self.pending.clear();
                    self.remaining = 0.;
                } else if self.remaining == 0. && self.pending.is_empty() {
                    // Start immediately and build one tick of headroom.
                    span += period;
                }
                if self.remaining > 0. || !self.pending.is_empty() || position != self.global() {
                    self.pending.push_back((position, span));
                }
            }
            self.tick = tick;
            metrics.authority_updates += 1;
        }
        let mut budget = seconds.clamp(0., 0.25);
        while budget > 0. {
            if self.remaining == 0. {
                let Some((next, span)) = self.pending.pop_front() else {
                    break;
                };
                let a = self.global().metres();
                let b = next.metres();
                let catch_up = ((a[0] - b[0]).hypot(a[2] - b[2])
                    / f64::from(metrics.catch_up_speed_mps.max(0.1)))
                    as f32;
                self.remaining = span.max(catch_up).clamp(1. / 120., 0.25);
                self.track.retarget(next, self.remaining);
            }
            let step = budget.min(self.remaining);
            self.track.advance_presentation(step);
            self.remaining -= step;
            budget -= step;
        }
        let global = self.global();
        let a = global.metres();
        let b = position.metres();
        let p = self.previous.metres();
        let displacement = (a[0] - p[0]).hypot(a[2] - p[2]);
        metrics.samples += 1;
        if displacement > 0.00001 {
            metrics.moving_frames += 1;
            metrics.blended_frames += u64::from((a[0] - b[0]).hypot(a[2] - b[2]) > 0.00001);
        }
        metrics.max_authority_lag_m = metrics
            .max_authority_lag_m
            .max((a[0] - b[0]).hypot(a[2] - b[2]));
        metrics.max_frame_displacement_m = metrics.max_frame_displacement_m.max(displacement);
        if seconds > 0.0001 {
            metrics.max_presented_speed_mps = metrics
                .max_presented_speed_mps
                .max(displacement / f64::from(seconds));
        }
        self.previous = global;
        global
    }
}
pub(super) fn install(app: &mut App, speed: Option<f32>) {
    app.insert_resource(Metrics {
        enabled: speed.is_some(),
        catch_up_speed_mps: speed.map_or(0., |v| (v * 2.).max(1.)),
        ..default()
    });
}

#[cfg(test)]
mod tests {
    use super::*;
    use theia_core::identity::{EntityId, WorldEpoch};
    fn key(id: u64) -> EntityKey {
        EntityKey {
            epoch: WorldEpoch::new(7).unwrap(),
            entity: EntityId::new(id).unwrap(),
        }
    }
    fn position(x: f64) -> GlobalPosition {
        GlobalPosition::new([15000. + x, 1., 15000.]).unwrap()
    }
    #[test]
    fn walking_snapshots_blend_without_run_speed_spikes_and_settle_at_all_rates() {
        for hz in [20, 30, 60] {
            for fps in [20, 30, 60, 120, 144] {
                let mut motion = TargetMotion::new(key(1), position(0.), 0);
                let mut metrics = Metrics {
                    enabled: true,
                    catch_up_speed_mps: 10.,
                    ..default()
                };
                let mut previous = position(0.);
                for frame in 1..=fps * 4 {
                    let tick = u64::from(frame * hz / fps);
                    let authority = position(tick as f64 / f64::from(hz) * 1.5);
                    let presented =
                        motion.observe(authority, tick, hz, 1. / fps as f32, &mut metrics);
                    assert!(presented.metres()[0] >= previous.metres()[0]);
                    assert!(presented.metres()[0] <= authority.metres()[0]);
                    assert!(authority.metres()[0] - presented.metres()[0] < 0.2);
                    let speed = (presented.metres()[0] - previous.metres()[0]) * f64::from(fps);
                    assert!(speed <= 3., "hz={hz} fps={fps} frame={frame} speed={speed}");
                    previous = presented;
                }
                if fps > hz {
                    assert!(metrics.blended_frames > 0, "hz={hz} fps={fps}");
                }
                for frame in 1..=fps {
                    motion.observe(
                        position(6.),
                        u64::from(4 * hz + frame * hz / fps),
                        hz,
                        1. / fps as f32,
                        &mut metrics,
                    );
                }
                assert!((motion.global().metres()[0] - position(6.).metres()[0]).abs() < 1e-7);
            }
        }
    }
    #[test]
    fn uneven_delivery_keeps_patrol_moving_for_a_stationary_observer() {
        for fps in [59_u64, 60, 120] {
            let mut motion = TargetMotion::new(key(1), position(0.), 0);
            let mut metrics = Metrics {
                enabled: true,
                catch_up_speed_mps: 10.,
                ..default()
            };
            for frame in 1..=fps * 10 {
                // Delay every odd 30 Hz update by half a tick.
                let half_ticks = frame * 60 / fps;
                let tick = half_ticks / 2 - u64::from(half_ticks % 4 == 2);
                let before = motion.global().metres()[0];
                let presented = motion.observe(
                    position(tick as f64 * 0.05),
                    tick,
                    30,
                    1. / fps as f32,
                    &mut metrics,
                );
                if frame > fps {
                    let speed = (presented.metres()[0] - before) * fps as f64;
                    assert!(
                        (speed - 1.5).abs() < 0.01,
                        "fps={fps} frame={frame} speed={speed}"
                    );
                }
            }
            assert!(metrics.max_authority_lag_m < 0.2);
        }
    }
    #[test]
    fn teleport_discards_queued_poses_and_stale_ticks_cannot_restore_them() {
        let mut motion = TargetMotion::new(key(1), position(0.), 0);
        let mut metrics = Metrics {
            enabled: true,
            catch_up_speed_mps: 4.,
            ..default()
        };
        for tick in 1..=3 {
            motion.observe(position(tick as f64 / 10.), tick, 30, 0.01, &mut metrics);
        }
        assert!(!motion.pending.is_empty());
        motion.observe(position(100.), 4, 30, 0., &mut metrics);
        assert_eq!(motion.global(), position(100.));
        motion.observe(position(0.), 3, 30, 0.25, &mut metrics);
        assert_eq!(motion.global(), position(100.));
        assert!(motion.pending.is_empty());
    }
    #[test]
    fn delayed_burst_catch_up_does_not_lurch_during_the_measured_sub_metre_window() {
        let mut motion = TargetMotion::new(key(1), position(0.), 0);
        let mut metrics = Metrics {
            enabled: true,
            catch_up_speed_mps: 4.,
            ..default()
        };
        for tick in 10..=16 {
            motion.observe(
                position(0.5 + (tick - 10) as f64 / 30. * 2.),
                tick,
                30,
                1. / 144.,
                &mut metrics,
            );
        }
        for _ in 0..60 {
            motion.observe(position(0.9), 16, 30, 1. / 144., &mut metrics);
        }
        assert!(
            metrics.max_presented_speed_mps <= 4.001,
            "{}",
            metrics.max_presented_speed_mps
        );
        assert!((motion.global().metres()[0] - 15000.9).abs() < 0.00001);
    }
    #[test]
    fn a_fresh_life_starts_at_home_without_interpolating_the_dead_life() {
        let mut metrics = Metrics {
            enabled: true,
            catch_up_speed_mps: 4.,
            ..default()
        };
        let mut old = TargetMotion::new(key(1), position(20.), 20);
        old.observe(position(20.1), 21, 30, 0.01, &mut metrics);
        let fresh = TargetMotion::new(key(2), position(0.), 22);
        assert_eq!(fresh.global(), position(0.));
        assert!(old.global().metres()[0] > 15020.);
    }
}
