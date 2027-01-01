//! Private loopback-only full population qualification. Owned PostgreSQL fixture only.
mod bots;
mod relay;
use std::io::{Read, Write};
use std::os::unix::net::UnixStream;
fn number(stream: &mut UnixStream) -> Result<u64> {
    let mut buf = [0; 8];
    stream.read_exact(&mut buf)?;
    Ok(u64::from_le_bytes(buf))
}
fn configure(stream: &UnixStream) -> Result<()> {
    stream.set_read_timeout(Some(Duration::from_secs(45)))?;
    stream.set_write_timeout(Some(Duration::from_secs(45)))?;
    Ok(())
}
#[path = "../../../../crates/persistence/tests/support/mod.rs"]
mod support;
use std::{
    net::UdpSocket,
    path::Path,
    sync::Arc,
    time::{Duration, Instant},
};
use theia_core::{abilities::Catalog, coordinates::GlobalPosition, time::TickRate};
use theia_network::{
    Result, authored_world,
    client::State,
    procedural, renet_runtime as net,
    simulation::{World, combat::Event, population::configuration::Loaded},
    targeting::Choice,
    wire::{Intent, MAX_PLAYERS},
};
use theia_persistence::{Binding, CharacterId, OwnerId, RealmId, Store, Worker};
use tokio::sync::{mpsc, watch};

// Preserve every bit of the checkpoint through a separate process and PG restart.
type Expected = (String, String, [u8; 32], [u64; 3], u64);
fn phase_offset(i: usize) -> u64 {
    // Preserve the first 64 bot phases and wrap additional clients within one cycle.
    i as u64 * 61 % 4000
}
const ABILITY:&[u8]=br#"{"schema":1,"global_cooldown_ms":1500,"queue_window_ms":300,"abilities":[{"id":"theia.dev.arcane-bolt","target":"hostile_alive","range_metres":30.0,"cast_ms":1000,"cooldown_ms":2000,"effect":{"kind":"damage","amount":1}}]}"#;
#[tokio::main(worker_threads = 2)]
async fn main() -> Result<()> {
    let seconds: u64 = std::env::args().nth(1).ok_or("seconds required")?.parse()?;
    let n: usize = std::env::args()
        .nth(2)
        .unwrap_or_else(|| "80".into())
        .parse()?;
    if !(1..=MAX_PLAYERS).contains(&n) {
        return Err("players outside stress capacity".into());
    }
    println!("profile_players={n}");
    if std::env::var_os("R17L_BOT_CHILD").is_some() {
        return bots::run(n, seconds).await;
    }
    let (url, admin, driver) = support::owned().await;
    let realm = RealmId::parse("74686569-6100-0000-0000-000000000064").unwrap();
    let mut db = Store::connect_loopback(&url, realm).await?;
    let mut records = vec![];
    let marker = Path::new("../expected.json");
    if seconds == 0 {
        let saved: Vec<Expected> = serde_json::from_slice(&std::fs::read(marker)?)?;
        assert_eq!(saved.len(), n);
        for (c, o, w, p, s) in saved {
            let r = db
                .load(
                    Binding {
                        character: CharacterId::parse(&c).unwrap(),
                        owner: OwnerId::parse(&o).unwrap(),
                    },
                    w,
                )
                .await?
                .ok_or("missing character")?;
            assert_eq!((r.position.metres().map(f64::to_bits), r.sequence), (p, s));
        }
        println!("restart_verified={n}");
        db.close().await?;
        return Ok(());
    }
    assert!((10..=1800).contains(&seconds));

    let store = Arc::new(authored_world::Store::open(Path::new("world"))?);
    let [x, _, z] = store.spawn(0).unwrap().metres();
    let src = procedural::Source::Authored(store);
    let wid = src.identity();
    let mut world = World::with_terrain_source([x, z], 1., src)?;
    assert!(world.set_tick_rate(TickRate::Hz20));
    let loaded = Loaded::open(
        Path::new("population.json"),
        &world.procedural().unwrap().source,
    )?;
    println!(
        "actors={} field={}",
        loaded.count(),
        loaded.field_routes().len()
    );
    assert_eq!(loaded.count(), 67944);
    let pursuit = loaded.pursuit_worker()?.unwrap();
    let respawn = loaded.respawn_ms();
    let (prepared, binding) = loaded.into_parts();
    world.enable_navigating_population(prepared, binding, pursuit)?;
    world.enable_combat(ABILITY, 100, respawn)?;
    let identity = world.identity();
    let pos = GlobalPosition::new([10912., 53., 9964.]).unwrap();
    for _ in 0..1000 {
        world.poll_terrain_keeping(&[pos])?;
        if world.terrain_prepared_for(pos) {
            break;
        }
        tokio::time::sleep(Duration::from_millis(10)).await;
    }
    let patch = world
        .procedural()
        .unwrap()
        .patch(pos)
        .ok_or("patch missing")?;
    let chunks: Vec<_> = patch.ids.iter().copied().collect();
    let mut restored = [None; MAX_PLAYERS];
    for (i, slot) in restored.iter_mut().take(n).enumerate() {
        let mut p = patch
            .try_spawn(10908. + (i % 8) as f64, 9960. + (i / 8) as f64)
            .unwrap_or_else(|| patch.try_spawn(10912., 9964.).unwrap())
            .metres();
        p[1] += f64::from(theia_network::world::PAWN_Y);
        let p = GlobalPosition::new(p).unwrap();
        world.validate_restored_player(p)?;
        let owner = db
            .resolve_owner("http://127.0.0.1:40123/combined", &format!("peer-{i}"))
            .await?;
        let r = db
            .seed(
                Binding {
                    character: CharacterId::random(),
                    owner,
                },
                wid,
                p,
            )
            .await?;
        records.push(r);
        *slot = Some(p);
    }
    let (publisher, worker) = Worker::start(db);
    let (bridge, source) = net::CheckpointBridge::channel(restored);
    let socket = UdpSocket::bind("127.0.0.1:0")?;
    let udp = socket2::SockRef::from(&socket);
    let before = udp.recv_buffer_size()?;
    udp.set_recv_buffer_size(2 * 1024 * 1024)?;
    println!(
        "server_rcvbuf before={before} after={}",
        udp.recv_buffer_size()?
    );
    let addr = socket.local_addr()?;
    let tickets = Path::new("../tickets");
    // A socket pair avoids a public control port, port races and shared credentials.
    let (mut pipe, child) = UnixStream::pair()?;
    configure(&pipe)?;
    let exe = std::env::current_exe()?;
    let mut command = if let Ok(cpus) = std::env::var("R17L_BOT_CPUS") {
        let mut c = std::process::Command::new("taskset");
        c.arg("-c").arg(cpus).arg(exe);
        c
    } else {
        std::process::Command::new(exe)
    };
    let mut bots = command
        .arg(seconds.to_string())
        .arg(n.to_string())
        .env("R17L_BOT_CHILD", "1")
        .env_remove("THEIA_TEST_DATABASE_URL")
        .env_remove("THEIA_TEST_POSTGRES_DATA")
        .stdin(std::os::fd::OwnedFd::from(child))
        .spawn()?;
    drop(command);
    println!(
        "server_pid={} generator_pid={}",
        std::process::id(),
        bots.id()
    );
    pipe.write_all(&identity)?;
    pipe.write_all(&u64::from(addr.port()).to_le_bytes())?;
    pipe.write_all(&(chunks.len() as u64).to_le_bytes())?;
    for c in chunks {
        pipe.write_all(&c.x.to_le_bytes())?;
        pipe.write_all(&c.z.to_le_bytes())?;
    }
    let mut addresses = vec![];
    for _ in 0..n {
        let mut b = [0; 2];
        pipe.read_exact(&mut b)?;
        addresses.push(std::net::SocketAddr::from((
            [127, 0, 0, 1],
            u16::from_le_bytes(b),
        )));
    }
    let transport = net::issue_local_advertised(socket, tickets, addresses)?;
    let (stop, shutdown) = watch::channel(false);
    let simulation = net::run_server_with_checkpoints(transport, shutdown.clone(), world, bridge);
    // In a real deployment the server does not compete with client relay tasks
    // for a Tokio worker. Keep the same host CPU quota for the comparison.
    let mut server = if std::env::var("R17L_ISOLATE_SERVER").as_deref() == Ok("1") {
        println!("dedicated_runtime=true");
        let runtime = tokio::runtime::Builder::new_current_thread()
            .enable_all()
            .build()?;
        tokio::task::spawn_blocking(move || runtime.block_on(simulation))
    } else {
        tokio::spawn(simulation)
    };
    let mut moved = vec![0u64; n];
    let mut pending = None;
    let mut latencies = vec![];
    let mut seq = 0;
    pipe.write_all(&[1])?;
    loop {
        let mut op = [0];
        pipe.read_exact(&mut op)?;
        if op[0] == 2 {
            break;
        }
        if server.is_finished() {
            return Err(format!("server exited {:?}", (&mut server).await).into());
        }
        let checkpoint = *source.borrow();
        let mut response = Vec::with_capacity(24 + n * 8);
        response.extend(checkpoint.map_or(0, |c| c.tick).to_le_bytes());
        if op[0] != 3 {
            let status = worker.status();
            assert!(!status.failed && status.stale_records == 0);
            if let Some((g, then)) = pending
                && status.completed_generation >= g
            {
                let then: Instant = then;
                latencies.push(then.elapsed().as_millis());
                pending = None;
            }
            if op[0] == 1 {
                let c = checkpoint.ok_or("checkpoint missing")?;
                assert!(pending.is_none());
                seq += 1;
                for (i, r) in records.iter_mut().enumerate() {
                    let a = c.slots[i].unwrap();
                    if a.position != r.position {
                        moved[i] += 1;
                    }
                    r.position = a.position;
                    r.sequence = seq;
                }
                pending = Some((publisher.publish(&records)?, Instant::now()));
            }

            response.extend((moved.iter().filter(|x| **x > 0).count() as u64).to_le_bytes());
            response.extend(status.committed_records.to_le_bytes());
            for i in 0..n {
                response.extend(
                    checkpoint
                        .as_ref()
                        .and_then(|c| c.slots[i])
                        .map_or(0, |a| a.actor.entity.value())
                        .to_le_bytes(),
                );
            }
        }
        pipe.write_all(&response)?;
    }
    stop.send_replace(true);
    let stats = server.await??;
    let hits = number(&mut pipe)?;
    let min_hits = number(&mut pipe)?;
    if !bots.wait()?.success() {
        return Err("generator failed".into());
    }
    let done = worker.shutdown().await?;
    assert_eq!(done.committed_records, seq * n as u64);
    let out: Vec<_> = records
        .iter()
        .map(|r| {
            (
                r.binding.character.value().to_string(),
                r.binding.owner.value().to_string(),
                wid,
                r.position.metres().map(f64::to_bits),
                r.sequence,
            )
        })
        .collect();
    std::fs::write(marker, serde_json::to_vec(&out)?)?;
    println!(
        "done seq={seq} saved={} admitted={} damage={} min_hits={} save_max_ms={:?} timing={:?}",
        done.committed_records,
        stats.persistent_spawn_admissions,
        hits,
        min_hits,
        latencies.iter().max(),
        stats.simulation
    );
    println!(
        "net emitted_bytes={} frames={} skipped_intervals={} accepted={} rejected={} ignored={} combat_disconnects={}",
        stats.movement_bytes,
        stats.movement_frames,
        stats.skipped_intervals,
        stats.cast_requests_accepted,
        stats.cast_requests_rejected,
        stats.cast_requests_ignored,
        stats.combat_backpressure_disconnects
    );
    drop(admin);
    driver.await??;
    Ok(())
}

#[test]
fn staggered_casts_wrap_within_cycle() {
    assert_eq!(phase_offset(63), 3843);
    for i in 0..MAX_PLAYERS {
        assert!(phase_offset(i) < 4000);
        assert!((0..i).all(|j| phase_offset(j) != phase_offset(i)));
    }
}
