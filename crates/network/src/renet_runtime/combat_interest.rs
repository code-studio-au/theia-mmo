//! Public cosmetics follow either end of a fight. Never use this filter
//! for simulation, durable rewards, or authorization.
use crate::simulation::{World, combat::Event};
use theia_core::{coordinates::GlobalPosition, identity::EntityKey};

pub(super) struct Audience {
    source: Option<EntityKey>,
    target: Option<EntityKey>,
    origin: Option<GlobalPosition>,
    impact: Option<GlobalPosition>,
    private: Option<EntityKey>,
}

impl Audience {
    pub(super) fn new(world: &World, event: &Event) -> Self {
        use Event::*;
        let (source, target, impact) = match event {
            ProjectileLaunched {
                actor,
                target,
                target_position,
                ..
            } => (Some(*actor), Some(*target), Some(*target_position)),
            ProjectileEnded {
                actor,
                target,
                position,
                ..
            }
            | Avoided {
                actor,
                target,
                position,
                ..
            }
            | MeleeDamage {
                actor,
                target,
                position,
                ..
            }
            | Damage {
                actor,
                target,
                position,
                ..
            } => (Some(*actor), Some(*target), Some(*position)),
            Started {
                actor,
                cast,
                position,
            } => (Some(*actor), Some(cast.target), Some(*position)),
            Queued { actor, queued } => (Some(*actor), Some(queued.request.target), None),
            Cancelled { actor, .. } => (Some(*actor), None, None),
            PhysicalDamage(f) => (Some(f.actor), Some(f.target), Some(f.position)),
            WhiteMelee(f) => (Some(f.actor), Some(f.target), Some(f.position)),
            AbilityDamage(f) => (Some(f.actor), Some(f.target), Some(f.position)),
            Died {
                target, position, ..
            } => (None, Some(*target), Some(*position)),
            Respawned {
                previous,
                target,
                position,
            } => (Some(*previous), Some(*target), Some(*position)),
        };
        let origin = source.and_then(|k| world.global_position(k.entity.value()));
        Self {
            source,
            target,
            origin,
            impact,
            private: event.private_player_victim(),
        }
    }
    pub(super) fn includes(
        &self,
        observer: EntityKey,
        selected: Option<u64>,
        members: &[EntityKey],
        at: GlobalPosition,
    ) -> bool {
        if let Some(victim) = self.private {
            return victim == observer;
        }
        if [self.source, self.target]
            .into_iter()
            .flatten()
            .any(|k| k == observer || selected == Some(k.entity.value()) || members.contains(&k))
        {
            return true;
        }
        let [x, _, z] = at.metres();
        [self.origin, self.impact].into_iter().flatten().any(|p| {
            let [a, _, b] = p.metres();
            (x - a).powi(2) + (z - b).powi(2) <= f64::from(crate::wire::packed::EXIT).powi(2)
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn visibility_includes_either_end_party_and_selection_but_never_leaks_private_hits() {
        let mut w = World::default();
        let point = |x| GlobalPosition::new([x, 0., 0.]).unwrap();
        let mut join = |_x: f64| {
            let id = w.join().unwrap();
            w.entity_key(id).unwrap()
        };
        let a = join(0.);
        let b = join(10.);
        let c = join(12.);
        let mut view = Audience {
            source: Some(a),
            target: Some(b),
            origin: Some(point(0.)),
            impact: Some(point(30.)),
            private: None,
        };
        assert!(view.includes(c, None, &[], point(-288.)));
        assert!(view.includes(c, None, &[], point(318.)));
        assert!(!view.includes(c, None, &[], point(319.)));
        assert!(view.includes(c, Some(a.entity.value()), &[], point(800.)));
        assert!(view.includes(c, None, &[b], point(800.)));
        assert!(view.includes(a, None, &[], point(800.)));
        assert!(view.includes(b, None, &[], point(800.)));
        view.private = Some(b);
        assert!(!view.includes(a, Some(b.entity.value()), &[b], point(0.)));
        assert!(view.includes(b, None, &[], point(800.)));
    }
}

// One sender per session. Keep the channel bounded and fail closed for a
// stalled renderer. A short burst should not tear down a healthy session.
pub(super) fn can_read<T>(
    events: &tokio::sync::mpsc::Sender<T>,
    since: &mut Option<tokio::time::Instant>,
    now: tokio::time::Instant,
) -> crate::Result<bool> {
    if events.capacity() > 0 || events.is_closed() {
        *since = None;
        return Ok(true);
    }
    let start = *since.get_or_insert(now);
    if now.saturating_duration_since(start) >= std::time::Duration::from_millis(250) {
        return Err("Combat presentation queue full for 250 ms".into());
    }
    Ok(false)
}
#[test]
fn transient_pressure_recovers_and_stalled_consumer_fails() {
    let (tx, mut rx) = tokio::sync::mpsc::channel(1);
    let mut start = None;
    let t = tokio::time::Instant::now();
    tx.try_send(1).unwrap();
    assert!(!can_read(&tx, &mut start, t).unwrap());
    assert_eq!(rx.try_recv(), Ok(1));
    assert!(can_read(&tx, &mut start, t).unwrap());
    tx.try_send(2).unwrap();
    assert!(!can_read(&tx, &mut start, t).unwrap());
    assert!(can_read(&tx, &mut start, t + std::time::Duration::from_millis(250)).is_err());
}

/// A single replaceable entry per chunk keeps memory independent of peer count.
/// Event indices alone are insufficient because peers have independent sequences.
#[derive(Clone, Default)]
pub(super) struct Encoded {
    sequence: u64,
    indices: Vec<usize>,
    payload: renet::Bytes,
}

impl Encoded {
    pub(super) fn get_or_encode(
        &mut self,
        sequence: u64,
        indices: &[usize],
        encode: impl FnOnce() -> crate::Result<Vec<u8>>,
    ) -> crate::Result<renet::Bytes> {
        if self.sequence != sequence || self.indices != indices {
            self.payload = encode()?.into();
            self.sequence = sequence;
            self.indices.clear();
            self.indices.extend_from_slice(indices);
        }
        Ok(self.payload.clone())
    }
}

#[test]
fn shared_payload_requires_same_ordered_audience_slice_and_sequence() {
    let mut slot = Encoded::default();
    let first = slot.get_or_encode(1, &[0, 2], || Ok(vec![7])).unwrap();
    let same = slot.get_or_encode(1, &[0, 2], || panic!()).unwrap();
    assert_eq!(same.as_ptr(), first.as_ptr());
    for (seq, idx, value) in [(1, [0, 1], 8), (2, [0, 1], 9), (2, [1, 0], 10)] {
        let msg = slot.get_or_encode(seq, &idx, || Ok(vec![value])).unwrap();
        assert_eq!(&msg[..], &[value]);
    }
    assert!(
        slot.get_or_encode(3, &[1], || Err("invalid".into()))
            .is_err()
    );
    assert_eq!(
        &slot.get_or_encode(2, &[1, 0], || panic!()).unwrap()[..],
        &[10]
    );
    assert_eq!(&first[..], &[7]);
}
