use super::{
    packed::{Receiver, Sender},
    *,
};

fn frame(n: usize, tick: u64) -> Snapshot {
    Snapshot {
        version: VERSION,
        epoch: 1,
        tick,
        tick_hz: 30,
        origin: [0.; 3],
        players: (1..=n as u64)
            .map(|id| Player {
                id,
                xz: [-1.1234, 2.0002],
                y: 3.1234,
                applied_sequence: tick,
                facing: Some(theia_core::facing::Facing::from_units(65535)),
            })
            .collect(),
    }
}

#[test]
fn visibility_hysteresis_and_explicit_target() {
    let mut tx = Sender::default();
    let mut rx = Receiver::default();
    for (i, (x, selected, visible)) in [
        (270., false, false),
        (256., false, true),
        (288., false, true),
        (289., false, false),
        (500., true, true),
        (500., false, false),
    ]
    .into_iter()
    .enumerate()
    {
        let mut s = frame(2, i as u64 + 1);
        s.players[0].xz[0] = 0.;
        s.players[1].xz[0] = x;
        let b = tx.encode(s, 1, selected.then_some(2), &[]).unwrap();
        assert_eq!(tx.visible(2), visible);
        assert_eq!(
            rx.decode(&b, 1).unwrap().unwrap().0.players.len(),
            1 + usize::from(visible)
        );
    }
}

#[test]
fn absolute_delta_loss_reorder_and_origin_reset() {
    let mut tx = Sender::default();
    let mut rx = Receiver::default();
    let s = frame(2, 1);
    let key = tx.encode(s.clone(), 1, None, &[]).unwrap();
    let (a, ack) = rx.decode(&key, 1).unwrap().unwrap();
    assert_eq!(a.players[0], s.players[0]);
    for (v, w) in a.players[1].xz.iter().zip(s.players[1].xz) {
        assert!((v - w).abs() < 0.00051);
    }
    assert!(!tx.acknowledge(b"TMA2"));
    let full = tx.encode(frame(2, 2), 1, None, &[]).unwrap();
    assert_eq!(full.len(), key.len());
    assert!(tx.acknowledge(&ack.unwrap()));
    let lost = tx.encode(frame(2, 3), 1, None, &[]).unwrap();
    let delta = tx.encode(frame(2, 4), 1, None, &[]).unwrap();
    assert!(delta.len() < key.len());
    assert!(Receiver::default().decode(&delta, 1).unwrap().is_none());
    assert_eq!(
        rx.decode(&delta, 1).unwrap().unwrap().0.players[1].applied_sequence,
        4
    );
    assert!(rx.decode(&lost, 1).unwrap().is_none());
    let mut shifted = frame(2, 5);
    shifted.origin[0] = 60.;
    let key = tx.encode(shifted, 1, None, &[]).unwrap();
    assert!(rx.decode(&key, 1).unwrap().unwrap().1.is_some());
    let refresh = tx.encode(frame(2, 40), 1, None, &[]).unwrap();
    assert!(
        Receiver::default()
            .decode(&refresh, 1)
            .unwrap()
            .unwrap()
            .1
            .is_some()
    );
}
#[test]
fn malformed_frames() {
    let bytes = Sender::default().encode(frame(2, 1), 1, None, &[]).unwrap();
    for n in 0..bytes.len() {
        assert!(Receiver::default().decode(&bytes[..n], 1).is_err());
    }
    for i in [0, 4, 60, 61, 65] {
        let mut bad = bytes.clone();
        bad[i] ^= 255;
        assert!(Receiver::default().decode(&bad, 1).is_err());
    }
    let mut bad = bytes.clone();
    bad[66..70].copy_from_slice(&f32::NAN.to_le_bytes());
    assert!(Receiver::default().decode(&bad, 1).is_err());
    let mut extra = bytes;
    extra.push(0);
    assert!(Receiver::default().decode(&extra, 1).is_err());
}
#[test]
fn dense_and_sparse_rosters_are_bounded_and_fair() {
    const VIEW: usize = packed::LOCAL_LIMIT;
    for stride in [1, u64::MAX / VIEW as u64] {
        let mut tx = Sender::default();
        let mut rx = Receiver::default();
        let mut latest = [0; VIEW];
        let mut largest = 0;
        for tick in 1..=128 {
            let mut s = frame(VIEW, tick);
            for (i, p) in s.players.iter_mut().enumerate() {
                p.id *= stride;
                p.xz[0] = if i % 2 == 0 { 0. } else { 120. };
                p.y = tick as f32;
            }
            let b = tx.encode(s, stride, Some(stride * 2), &[]).unwrap();
            assert!(b.len() <= MAX_BYTES - 2);
            largest = largest.max(b.len());
            let (s, ack) = rx.decode(&b, stride).unwrap().unwrap();
            if let Some(a) = ack {
                assert!(tx.acknowledge(&a));
            }
            for p in &s.players {
                latest[(p.id / stride - 1) as usize] = p.applied_sequence;
            }
            assert_eq!(&latest[..2], &[tick, tick]);
            assert!(tick - latest.iter().min().unwrap() <= 8 + (VIEW as u64).div_ceil(2));
        }
        println!(
            "actors={VIEW} stride={stride} max_bytes={largest} oldest_ticks={}",
            128 - latest.iter().min().unwrap()
        );
        assert!(!latest.contains(&0));
        let gone = tx.encode(frame(1, 129), 1, None, &[]).unwrap();
        assert_eq!(rx.decode(&gone, 1).unwrap().unwrap().0.players.len(), 1);
    }
}

#[test]
fn distant_pose_cadence_preserves_target_and_incoming() {
    let mut tx = Sender::default();
    let mut rx = Receiver::default();
    for tick in 1..=9 {
        let mut s = frame(6, tick);
        for (p, x) in s
            .players
            .iter_mut()
            .skip(1)
            .zip([20., 70., 170., 350., 360.])
        {
            p.xz[0] = x;
        }
        let bytes = tx.encode(s, 1, Some(5), &[6]).unwrap();
        let (snapshot, ack) = rx.decode(&bytes, 1).unwrap().unwrap();
        if let Some(a) = ack {
            assert!(tx.acknowledge(&a));
        }
        let sequences: Vec<_> = snapshot
            .players
            .iter()
            .map(|p| p.applied_sequence)
            .collect();
        assert_eq!(
            sequences,
            [
                tick,
                tick,
                tick - (tick - 1) % 2,
                tick - (tick - 1) % 4,
                tick,
                tick
            ]
        );
    }
}

#[test]
fn compact_axes_sequence_boundaries_and_key_roster() {
    for (delta, sequence) in [(-32.768, 255), (0.001, 256), (32.767, 65535), (45., 65536)] {
        let mut tx = Sender::default();
        let mut rx = Receiver::default();
        let key = tx.encode(frame(3, 1), 1, None, &[]).unwrap();
        let ack = rx.decode(&key, 1).unwrap().unwrap().1.unwrap();
        assert!(tx.acknowledge(&ack));
        let mut s = frame(3, 2);
        s.players[1].xz[0] += delta;
        s.players[1].y -= 0.75;
        s.players[1].applied_sequence += sequence;
        s.players[2].applied_sequence = 0;
        let bytes = tx.encode(s.clone(), 1, None, &[]).unwrap();
        assert_eq!(bytes[61], 4);
        for len in 62..bytes.len() {
            assert!(rx.decode(&bytes[..len], 1).is_err());
        }
        let mut bad = bytes.clone();
        bad[60] = 2;
        assert!(rx.decode(&bad, 1).is_err());
        bad = bytes.clone();
        bad[63] |= 8; // owner must remain full precision
        assert!(rx.decode(&bad, 1).is_err());
        let decoded = rx.decode(&bytes, 1).unwrap().unwrap().0;
        assert_eq!(decoded.players[0], s.players[0]);
        for (a, b) in s.players.iter().zip(&decoded.players) {
            assert_eq!(a.applied_sequence, b.applied_sequence);
            assert!((a.xz[0] - b.xz[0]).abs() < 0.00051);
            assert!((a.y - b.y).abs() < 0.00051);
        }
    }
}

#[cfg(feature = "r17l-stress")]
#[test]
fn eighty_spread_players_reduce_remote_bandwidth() {
    fn measure(spread: bool) -> usize {
        let mut tx = Sender::default();
        let mut rx = Receiver::default();
        let mut total = 0;
        for tick in 1..=100 {
            let mut s = frame(80, tick);
            s.tick_hz = 20;
            for (i, p) in s.players.iter_mut().enumerate() {
                p.facing = None;
                p.xz = [
                    if spread { (i * 3) as f32 } else { 1.0 },
                    tick as f32 * 0.05,
                ];
            }
            let bytes = tx.encode(s, 1, Some(80), &[79]).unwrap();
            total += bytes.len();
            let (decoded, ack) = rx.decode(&bytes, 1).unwrap().unwrap();
            if let Some(a) = ack {
                assert!(tx.acknowledge(&a));
            }
            assert_eq!(decoded.players.len(), 80);
            for p in decoded.players {
                assert!(tick - p.applied_sequence <= 3);
                if matches!(p.id, 1 | 79 | 80) {
                    assert_eq!(p.applied_sequence, tick);
                }
            }
        }
        total
    }
    let dense = measure(false);
    let spread = measure(true);
    println!("movement_bytes dense={dense} spread={spread}");
    assert!(spread * 4 < dense * 3);
}

#[cfg(feature = "r17l-stress")]
#[test]
fn crowded_view_filters_before_limiting_and_preserves_combatants() {
    let mut tx = Sender::default();
    let mut rx = Receiver::default();
    for tick in 1..=4 {
        let mut s = frame(160, tick);
        for p in &mut s.players {
            p.xz[0] = if p.id >= 158 {
                0.
            } else if tick == 1 {
                400.
            } else {
                p.id as f32
            };
        }
        let selected = if tick < 3 { 157 } else { 156 };
        let bytes = tx.encode(s, 160, Some(selected), &[155]).unwrap();
        assert!(bytes.len() <= MAX_BYTES - 2);
        let (view, ack) = rx.decode(&bytes, 160).unwrap().unwrap();
        if let Some(key) = ack {
            assert!(tx.acknowledge(&key));
        }
        // A new roster may require more than one datagram to deliver all poses.
        assert_eq!(bytes[60], if tick == 1 { 5 } else { 128 });
        assert!(view.players.len() <= 128);
        for id in [160, selected, 155] {
            assert!(view.players.iter().any(|p| p.id == id));
        }
        assert!(view.players.windows(2).all(|p| p[0].id < p[1].id));
    }
}
