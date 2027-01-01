//! Offline command timing after world preparation and before account startup.
use theia_network::{Result, simulation::World};
pub fn run(world: &mut World) -> Result<()> {
    use std::time::{Duration, Instant};
    use theia_network::{commands::Command, prediction_wire::Commands, wire::Intent};
    let mut ids = vec![];
    world.require_client_chunks()?;
    world.step();
    let stages =
        std::env::var("R17L_STAGES").unwrap_or_else(|_| "0,8,12,16,24,32,48,64,96,128".into());
    for stage in stages.split(',') {
        let n = stage.parse::<usize>()?;
        assert!(n <= theia_network::wire::MAX_PLAYERS && ids.len() <= n);
        while ids.len() < n {
            let id = world
                .join()
                .ok_or_else(|| format!("join refused after {}", ids.len()))?;
            let p = world.global_position(id).unwrap();
            for _ in 0..600 {
                world.poll_terrain_keeping(&[p])?;
                if world.terrain_prepared_for(p) {
                    break;
                }
                std::thread::sleep(Duration::from_millis(20));
            }
            let chunks = world
                .procedural()
                .unwrap()
                .patch(p)
                .ok_or("no patch")?
                .ids
                .iter()
                .map(|c| [c.x, c.z])
                .collect();
            let msg = theia_network::wire::ChunkReady {
                version: theia_network::wire::VERSION,
                epoch: world.epoch(),
                sequence: world.correction(id).unwrap().state.ready_sequence + 1,
                chunks,
            };
            assert!(world.client_ready(id, &msg));
            ids.push(id);
        }
        let mut times = vec![];
        let mut moved = vec![0usize; n];
        let mut queued = 0;
        let mut blocked_dead = 0;
        let mut missed = 0;
        let hz = world.tick_rate().hz() as f64;
        let start = Instant::now();
        for t in 0..960 {
            let due = start + Duration::from_secs_f64(t as f64 / hz);
            std::thread::sleep(due.saturating_duration_since(Instant::now()));
            let now = Instant::now();
            world.poll_terrain();
            let mut positions = vec![];
            for (i, &id) in ids.iter().enumerate() {
                let s = world.correction(id).unwrap().state;
                positions.push(s.pose.feet);
                let sign = if (t / 24 + i) % 2 == 0 { 1000 } else { -1000 };
                let accepted = world.command(
                    id,
                    &Commands {
                        epoch: world.epoch(),
                        stream_epoch: s.input.stream_epoch,
                        ready_sequence: s.ready_sequence,
                        commands: vec![Command {
                            sequence: s.input.applied_sequence + 1,
                            tick: s.input.tick + 1,
                            intent: Intent {
                                axes: if (t / 48 + i) % 2 == 0 {
                                    [sign, 0]
                                } else {
                                    [0, sign]
                                },
                                sprint: true,
                                facing: Some(theia_core::facing::Facing::from_units(0)),
                                ..Default::default()
                            },
                        }],
                    },
                );
                queued += accepted;
                if accepted == 0 && !world.player_alive(id) {
                    blocked_dead += 1;
                }
            }
            world.step();
            for (i, &id) in ids.iter().enumerate() {
                let a = world.correction(id).unwrap().state.pose.feet.metres();
                let b = positions[i].metres();
                if (a[0] - b[0]).abs() + (a[2] - b[2]).abs() > 0.00001 {
                    moved[i] += 1;
                }
            }
            let us = now.elapsed().as_micros();
            if t >= 60 {
                times.push(us);
                if due.elapsed() >= world.tick_rate().period() {
                    missed += 1;
                }
            }
        }
        times.sort();
        println!(
            "R17L_SIM hz={hz} players={n} steps=900 p50_us={} p95_us={} p99_us={} max_us={} missed={missed} queued={queued} blocked_dead={blocked_dead} moved={moved:?}",
            times[449], times[854], times[890], times[899]
        );
        // A dead character cannot submit movement. Count those rejected
        // attempts separately and fail on every unexplained rejection.
        if moved.contains(&0)
            || queued + blocked_dead != 960 * n
            || world.player_life_error().is_some()
        {
            return Err("incomplete movement".into());
        }
        if times[449] as f64 > 1e6 / hz || times[854] as f64 > 1.5e6 / hz {
            println!("SUSTAINED_OVERLOAD players={n}");
            if std::env::var_os("R17L_FORCE").is_none() {
                break;
            }
        }
    }
    Ok(())
}
