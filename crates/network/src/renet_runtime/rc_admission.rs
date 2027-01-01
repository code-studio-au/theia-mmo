//! Private, loopback-only account admission probe. The parent supplies freshly
//! issued tickets over stdin. Never persist bearer data in the test report.
use super::*;
use std::{collections::BTreeSet, io::Read, net::SocketAddr};

#[test]
#[ignore = "requires eight freshly admitted loopback accounts and a running RC server"]
fn eight_accounts() -> Result<()> {
    let mut input = Vec::new();
    std::io::stdin().take(131072).read_to_end(&mut input)?;
    type Admissions = ([u8; 32], Vec<(SocketAddr, Vec<u8>)>);
    let (world, tickets): Admissions = serde_json::from_slice(&input)?;
    assert_eq!(tickets.len(), 8);
    let mut peers = Vec::new();
    for (addr, ticket) in tickets {
        assert!(addr.ip().is_loopback());
        let token = read_ticket(&ticket, addr)?;
        let transport = secure_client(UdpSocket::bind("127.0.0.1:0")?, now()?, token)?;
        peers.push((
            RenetClient::new(client_connection_config(true)),
            transport,
            false,
            None,
            crate::wire::packed::Receiver::default(),
            0u64,
            0u64,
        ));
    }
    let mut last = Instant::now();
    let start = last;
    while start.elapsed() < Duration::from_secs(90) {
        let current = Instant::now();
        let delta = current - last;
        last = current;
        for (client, transport, confirmed, id, motion, frames, tick) in &mut peers {
            client.update(delta);
            transport.update(delta, client)?;
            confirm_connection(client, confirmed)?;
            while let Some(bytes) = client.receive_message(EVENT_CHANNEL) {
                if id.is_none() {
                    *id = Some(Welcome::decode(&bytes, world)?.id);
                }
            }
            for channel in [IDENTITY_CHANNEL, CRITICAL_PRESENTATION_CHANNEL] {
                while client.receive_message(channel).is_some() {}
            }
            while let Some(bytes) = client.receive_message(MOVEMENT_CHANNEL) {
                // Prediction corrections share this channel with packed snapshots.
                if bytes.starts_with(crate::classic_wire::CORRECTION_TAG) {
                    let correction = crate::classic_wire::decode_correction(&bytes)?;
                    assert_eq!(correction.state.world, world);
                    continue;
                }
                if let Some(owner) = *id
                    && let Some((s, ack)) = motion.decode(&bytes, owner)?
                {
                    assert_eq!(s.tick_hz, 20);
                    assert!(s.tick > *tick);
                    *tick = s.tick;
                    *frames += 1;
                    if let Some(ack) = ack {
                        client.send_message(MOVEMENT_CHANNEL, ack);
                    }
                }
            }
            transport.send_packets(client)?;
            assert!(!client.is_disconnected());
        }
        std::thread::sleep(Duration::from_millis(5));
    }
    let mut ids = BTreeSet::new();
    for (client, mut transport, confirmed, id, _, frames, _) in peers {
        assert!(client.is_connected() && confirmed && frames > 900);
        assert!(ids.insert(id.ok_or("missing admission")?));
        transport.disconnect();
        println!("admitted_frames={frames}");
    }
    Ok(())
}
