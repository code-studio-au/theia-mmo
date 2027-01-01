//! Low-priority bounded public labels for the same player view as movement.
use super::*;

// The reliable ordered channel preserves page boundaries and isolates
// appearance retransmits from inventory/quest traffic. Publish atomically.
// Reserve the reliable message ID (up to 8 bytes) and length (2)
// in addition to the page prefix, even in a long-running session.
const PAYLOAD: usize = crate::wire::MAX_BYTES - 8 - 2 - 4;
pub(super) struct Pending {
    view: crate::player_identity_wire::State,
    bytes: Vec<u8>,
    offset: usize,
}
#[derive(Default)]
pub(super) struct Pages(Vec<u8>, usize);
impl Pages {
    pub(super) fn push(&mut self, page: &[u8]) -> Result<Option<Vec<u8>>> {
        let (header, body) = page
            .split_first_chunk::<4>()
            .ok_or("missing identity page header")?;
        let total = usize::from(u16::from_le_bytes([header[0], header[1]]));
        let offset = usize::from(u16::from_le_bytes([header[2], header[3]]));
        if (offset != 0 && self.1 != total)
            || total > crate::player_identity_wire::MAX_BYTES
            || offset != self.0.len()
            || offset >= total
            || body.len() != PAYLOAD.min(total - offset)
        {
            return Err("invalid identity page".into());
        }
        self.1 = total;
        self.0.extend(body);
        Ok((self.0.len() == total).then(|| std::mem::take(&mut self.0)))
    }
}

fn flush(server: &mut RenetServer, id: u64, peer: &mut Peer, stats: &mut ServerStats) {
    let Some(p) = &mut peer.identity_pending else {
        return;
    };
    let end = (p.offset + PAYLOAD).min(p.bytes.len());
    let size = end - p.offset + 4;
    if !server.can_send_message(id, IDENTITY_CHANNEL, size) {
        stats.player_identity_deferred += 1;
        return;
    }
    let mut bytes = Vec::with_capacity(size);
    bytes.extend((p.bytes.len() as u16).to_le_bytes());
    bytes.extend((p.offset as u16).to_le_bytes());
    bytes.extend(&p.bytes[p.offset..end]);
    server.send_message(id, IDENTITY_CHANNEL, bytes);
    p.offset = end;
    if end == p.bytes.len() {
        peer.identity_sent = peer.identity_pending.take().map(|p| p.view);
        stats.player_identity_states_sent += 1;
    }
}

pub(super) fn publish(
    server: &mut RenetServer,
    peers: &mut BTreeMap<u64, Peer>,
    world: &World,
    stats: &mut ServerStats,
) -> Result<()> {
    if world.completed_tick() == 0 || world.identity() == [0; 32] {
        return Ok(());
    }
    let names: BTreeMap<_, _> = peers
        .values()
        .map(|peer| (peer.actor, peer.display_name.clone()))
        .collect();
    let appearances: BTreeMap<_, _> = peers
        .values()
        .map(|peer| (peer.actor, peer.appearance))
        .collect();
    for (&id, peer) in peers.iter_mut() {
        if peer.identity_pending.is_some() {
            flush(server, id, peer, stats);
            continue;
        }
        // Reuse the exact AOI chosen by the movement sender. A departure
        // between step and publication must not leave an invalid actor key.
        let actors = names
            .keys()
            .copied()
            .filter(|&actor| actor == peer.actor || peer.motion.visible(actor))
            .map(|actor| {
                Ok(crate::player_identity_wire::Actor {
                    key: world.entity_key(actor).ok_or("Identity actor missing")?,
                    name: names.get(&actor).cloned().flatten(),
                    appearance: appearances.get(&actor).copied().unwrap_or_default(),
                })
            })
            .collect::<Result<Vec<_>>>()?;
        let view = crate::player_identity_wire::State {
            epoch: world.epoch(),
            tick: world.completed_tick(),
            world: world.identity(),
            actors,
        };
        if peer
            .identity_sent
            .as_ref()
            .is_some_and(|old| old.same_view(&view))
        {
            continue;
        }
        // Membership can change between transport polls without a simulation
        // step. Publish at most one roster per completed tick so reliable peers
        // never receive two conflicting views with the same authority tick.
        if peer
            .identity_sent
            .as_ref()
            .is_some_and(|old| old.tick >= view.tick)
        {
            stats.player_identity_deferred += 1;
            continue;
        }
        let bytes = view.encode()?;
        peer.identity_pending = Some(Pending {
            view,
            bytes,
            offset: 0,
        });
        flush(server, id, peer, stats);
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn roster_changes_wait_for_a_new_tick_and_queue_pressure_preserves_pending_metadata() {
        let mut world = World::with_procedural([8000., 8000.], 1.).unwrap();
        let mut server = RenetServer::new(connection_config());
        server.add_connection(1);
        let peer = admit_peer(&mut world, &mut server, 1, None, None, Instant::now())
            .unwrap()
            .unwrap();
        let mut peers = BTreeMap::from([(1, peer)]);
        let mut stats = ServerStats::default();
        world.step();
        publish(&mut server, &mut peers, &world, &mut stats).unwrap();
        assert_eq!(stats.player_identity_states_sent, 1);
        peers.get_mut(&1).unwrap().display_name =
            Some(theia_core::character_name::CharacterName::parse("Arden").unwrap());
        publish(&mut server, &mut peers, &world, &mut stats).unwrap();
        assert_eq!(stats.player_identity_states_sent, 1);
        assert!(
            peers[&1].identity_sent.as_ref().unwrap().actors[0]
                .name
                .is_none()
        );
        world.step();
        while server.can_send_message(1, IDENTITY_CHANNEL, 64) {
            server.send_message(1, IDENTITY_CHANNEL, vec![0; 64]);
        }
        publish(&mut server, &mut peers, &world, &mut stats).unwrap();
        assert_eq!(peers.len(), 1);
        assert_eq!(stats.player_identity_states_sent, 1);
        assert_eq!(stats.player_identity_deferred, 2);
        assert!(
            peers[&1].identity_sent.as_ref().unwrap().actors[0]
                .name
                .is_none()
        );
        // Synthetic drained-queue replacement; no authority or pose is reset.
        let mut recovered = RenetServer::new(connection_config());
        recovered.add_connection(1);
        publish(&mut recovered, &mut peers, &world, &mut stats).unwrap();
        assert_eq!(stats.player_identity_states_sent, 2);
        assert_eq!(
            peers[&1].identity_sent.as_ref().unwrap().actors[0]
                .name
                .as_ref()
                .unwrap()
                .as_str(),
            "Arden"
        );
        world.step();
        publish(&mut recovered, &mut peers, &world, &mut stats).unwrap();
        assert_eq!(stats.player_identity_states_sent, 2);
    }
}

#[test]
fn pages_validate_offsets_and_publish_atomically() {
    let mut pages = Pages::default();
    assert!(pages.push(&[0; 4]).is_err());
    assert!(pages.push(&[1, 0, 1, 0, 1]).is_err());
    #[cfg(feature = "r17l-stress")]
    {
        let mut start = vec![0; 4 + PAYLOAD];
        start[..2].copy_from_slice(&((PAYLOAD + 1) as u16).to_le_bytes());
        assert!(pages.push(&start).unwrap().is_none());
        assert!(pages.push(&start).is_err());
        let mut end = vec![0; 6];
        end[..2].copy_from_slice(&((PAYLOAD + 2) as u16).to_le_bytes());
        end[2..4].copy_from_slice(&(PAYLOAD as u16).to_le_bytes());
        assert!(pages.push(&end).is_err());
        end[..2].copy_from_slice(&start[..2]);
        assert_eq!(pages.push(&end[..5]).unwrap().unwrap().len(), PAYLOAD + 1);
    }
    assert_eq!(pages.push(&[1, 0, 0, 0, 7]).unwrap().unwrap(), vec![7]);
}
