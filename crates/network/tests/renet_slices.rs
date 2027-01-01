//! In-memory Renet transport test, with no sockets, accounts or netcode.
use renet::{RenetClient, RenetServer};
use std::time::Duration;
use theia_network::renet_transport::{
    EVENT_CHANNEL, MOVEMENT_CHANNEL, connection_config_with_public_presentation as config,
};

#[test]
fn lost_first_slice_preserves_reliable_but_not_unreliable_message() {
    for channel in [EVENT_CHANNEL, MOVEMENT_CHANNEL] {
        let mut server = RenetServer::new(config());
        let mut client = RenetClient::new(config());
        client.set_connected();
        server.add_connection(1);
        let size = if channel == EVENT_CHANNEL {
            53 + 37 * 126
        } else {
            1300
        };
        let body = vec![7u8; size];
        server.send_message(1, channel, body.clone());
        let mut lost = false;
        let mut delivered = vec![];
        for i in 0..60 {
            let d = Duration::from_secs_f64(1. / 30.);
            server.update(d);
            client.update(d);
            if i == 10 {
                server.send_message(1, channel, vec![99u8]);
            }
            for packet in server.get_packets_to_send(1).unwrap() {
                if !lost {
                    lost = true;
                    continue;
                }
                client.process_packet(&packet);
            }
            for packet in client.get_packets_to_send() {
                server.process_packet_from(&packet, 1).unwrap();
            }
            while let Some(m) = client.receive_message(channel) {
                delivered.push((i, m.to_vec()));
            }
        }
        assert!(lost);
        println!(
            "channel={channel} original_bytes={size} received_tick_and_bytes={:?}",
            delivered
                .iter()
                .map(|(t, m)| (*t, m.len()))
                .collect::<Vec<_>>()
        );
        let messages: Vec<_> = delivered.into_iter().map(|(_, m)| m).collect();
        if channel == EVENT_CHANNEL {
            assert_eq!(messages, vec![body, vec![99u8]]);
        } else {
            assert_eq!(messages, vec![vec![99u8]]);
        }
    }
}

#[test]
fn lost_identity_page_does_not_block_quest_or_pose() {
    use theia_network::renet_transport::IDENTITY_CHANNEL;
    let mut server = RenetServer::new(config());
    let mut client = RenetClient::new(config());
    client.set_connected();
    server.add_connection(1);
    server.send_message(1, IDENTITY_CHANNEL, vec![7; 1190]);
    let dropped = server.get_packets_to_send(1).unwrap();
    assert_eq!(dropped.len(), 1);
    server.send_message(1, EVENT_CHANNEL, vec![1; 32]);
    server.send_message(1, MOVEMENT_CHANNEL, vec![2; 1198]);
    let gameplay = server.get_packets_to_send(1).unwrap();
    assert_eq!(gameplay.len(), 2);
    for packet in gameplay {
        client.process_packet(&packet);
    }
    assert_eq!(client.receive_message(EVENT_CHANNEL).unwrap().len(), 32);
    assert_eq!(
        client.receive_message(MOVEMENT_CHANNEL).unwrap().len(),
        1198
    );
    assert!(client.receive_message(IDENTITY_CHANNEL).is_none());
    for _ in 0..10 {
        server.update(Duration::from_millis(33));
        client.update(Duration::from_millis(33));
        for packet in server.get_packets_to_send(1).unwrap() {
            client.process_packet(&packet);
        }
        for packet in client.get_packets_to_send() {
            server.process_packet_from(&packet, 1).unwrap();
        }
    }
    assert_eq!(
        client.receive_message(IDENTITY_CHANNEL).unwrap().len(),
        1190
    );
    assert!(client.receive_message(IDENTITY_CHANNEL).is_none());
}
