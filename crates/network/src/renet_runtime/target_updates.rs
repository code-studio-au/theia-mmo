//! Target views supersede one another. Leave room on the shared reliable
//! channel for a burst of gameplay events while a patrol is moving.
use super::{EVENT_CHANNEL, MAX_BYTES, RenetServer, Result, ServerStats};
use crate::targeting_wire::State;

const EVENT_RESERVE: usize = 3 * MAX_BYTES;

fn positions_only(old: &State, new: &State) -> bool {
    old.epoch == new.epoch
        && old.request_sequence == new.request_sequence
        && old.accepted == new.accepted
        && old.selected == new.selected
        && old.selected_member == new.selected_member
        && old.targets.len() == new.targets.len()
        && old
            .targets
            .iter()
            .zip(&new.targets)
            .all(|(a, b)| a.key == b.key && a.kind == b.kind)
}

fn coalesce(old: &State, new: &State) -> bool {
    new.tick == old.tick.saturating_add(1)
        && positions_only(old, new)
        && old.targets.iter().zip(&new.targets).all(|(a, b)| {
            a.position == b.position
                || (Some(a.key.entity) != new.selected
                    && a.position
                        .metres()
                        .into_iter()
                        .zip(b.position.metres())
                        .all(|(x, y)| (x - y).abs() < 1.))
        })
}
pub(super) fn publish(
    server: &mut RenetServer,
    id: u64,
    sent: &mut Option<State>,
    view: State,
    stats: &mut ServerStats,
) -> Result<()> {
    if sent.as_ref().is_some_and(|old| old.same_view(&view)) {
        return Ok(());
    }
    // Keep acknowledgements, target changes and large corrections immediate.
    if crate::optimise::enabled(crate::optimise::TARGET)
        && sent.as_ref().is_some_and(|old| coalesce(old, &view))
    {
        return Ok(());
    }
    let bytes = view.encode()?;
    let reserve = if sent.as_ref().is_some_and(|old| positions_only(old, &view)) {
        EVENT_RESERVE
    } else {
        0
    };
    if !server.can_send_message(id, EVENT_CHANNEL, bytes.len() + reserve) {
        // Leave the last sent view intact. Retry from current authority next
        // tick, even when the creature has since stopped moving.
        stats.target_states_deferred += 1;
        return Ok(());
    }
    server.send_message(id, EVENT_CHANNEL, bytes);
    *sent = Some(view);
    stats.target_states_sent += 1;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{
        renet_transport::connection_config,
        targeting::{Kind, MAX_TARGETS, Target},
    };
    use theia_core::{
        coordinates::GlobalPosition,
        identity::{EntityId, EntityKey, WorldEpoch},
    };

    fn patrol(tick: u64) -> State {
        State {
            epoch: 1,
            tick,
            request_sequence: 0,
            accepted: false,
            selected: None,
            selected_member: None,
            targets: (1..=MAX_TARGETS)
                .map(|i| Target {
                    key: EntityKey {
                        epoch: WorldEpoch::new(1).unwrap(),
                        entity: EntityId::new(i as u64).unwrap(),
                    },
                    kind: Kind::DangerousWolf,
                    position: GlobalPosition::new([i as f64, 1., tick as f64 * 0.05]).unwrap(),
                })
                .collect(),
        }
    }

    #[test]
    fn delay_only_one_tick_for_unselected_patrol() {
        let mut a = patrol(1);
        let mut b = patrol(2);
        assert!(coalesce(&a, &b));
        assert!(!coalesce(&a, &patrol(3)));
        b.request_sequence = 1;
        assert!(!coalesce(&a, &b));
        b.request_sequence = 0;
        a.selected = Some(a.targets[0].key.entity);
        b.selected = a.selected;
        assert!(!coalesce(&a, &b));
    }
    #[test]
    fn unacknowledged_patrol_leaves_room_for_events_and_resumes_with_latest_view() {
        let mut server = RenetServer::new(connection_config());
        let mut client = server.new_local_client(1);
        let mut stats = ServerStats::default();
        let mut sent = None;
        for tick in 1..=30 {
            publish(&mut server, 1, &mut sent, patrol(tick), &mut stats).unwrap();
        }
        assert!(stats.target_states_deferred > 0);
        assert!(sent.as_ref().unwrap().tick < 30);
        for _ in 0..3 {
            assert!(server.can_send_message(1, EVENT_CHANNEL, MAX_BYTES));
            server.send_message(1, EVENT_CHANNEL, vec![0; MAX_BYTES]);
        }
        for _ in 0..10 {
            server.process_local_client(1, &mut client).unwrap();
            while client.receive_message(EVENT_CHANNEL).is_some() {}
        }
        publish(&mut server, 1, &mut sent, patrol(30), &mut stats).unwrap();
        assert_eq!(sent, Some(patrol(30)));
        server.process_local_client(1, &mut client).unwrap();
        let bytes = client.receive_message(EVENT_CHANNEL).unwrap();
        assert_eq!(State::decode(&bytes).unwrap(), patrol(30));
        assert!(server.is_connected(1));
    }

    #[test]
    fn selection_and_lifecycle_changes_are_not_motion() {
        let old = patrol(1);
        let mut new = patrol(2);
        assert!(positions_only(&old, &new));
        new.request_sequence += 1;
        assert!(!positions_only(&old, &new));
        new = patrol(2);
        new.selected = Some(new.targets[0].key.entity);
        assert!(!positions_only(&old, &new));
        new = patrol(2);
        new.targets.pop();
        assert!(!positions_only(&old, &new));
    }
}
