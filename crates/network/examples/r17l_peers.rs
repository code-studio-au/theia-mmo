//! P3-16 local encrypted movement load for the authored terrain profile.
//! Deliberately separate from account admission and full population timing.
use std::{net::SocketAddr, path::Path, time::Duration};
use theia_network::{
    Result,
    authored_world::Store,
    client::State,
    renet_runtime,
    wire::{Intent, MAX_PLAYERS},
};
use tokio::{
    sync::watch,
    time::{Instant, sleep},
};

#[tokio::main(flavor = "current_thread")]
async fn main() -> Result<()> {
    let a: Vec<_> = std::env::args().collect();
    if a.len() != 6 {
        return Err("expected WORLD ADDRESS TICKETS PEERS SECONDS".into());
    }
    let addr: SocketAddr = a[2].parse()?;
    let n: usize = a[4].parse()?;
    let seconds: u64 = a[5].parse()?;
    if !addr.ip().is_loopback() || !(1..=MAX_PLAYERS).contains(&n) || !(5..=1800).contains(&seconds)
    {
        return Err("invalid loopback run".into());
    }
    let world = Store::open(Path::new(&a[1]))?.identity();
    let (stop, rx) = watch::channel(false);
    let mut jobs = vec![];
    for id in 1..=n {
        let ticket = std::fs::read(Path::new(&a[3]).join(format!("client-{id}.token")))?;
        let (input, cmd) = watch::channel(Intent::default());
        let (tx, view) = watch::channel(State::default());
        let quit = rx.clone();
        let job = tokio::spawn(async move {
            renet_runtime::run_client(addr, &ticket, cmd, tx, quit, world).await
        });
        jobs.push((job, input, view));
    }
    let start = Instant::now();
    let mut sample = 30;
    let mut previous = vec![0; n];
    let mut stalled = false;
    while start.elapsed().as_secs() < seconds {
        for (i, (job, input, _)) in jobs.iter().enumerate() {
            if job.is_finished() {
                break;
            }
            let dir = if (start.elapsed().as_secs() + i as u64).is_multiple_of(2) {
                1000
            } else {
                -1000
            };
            input.send_replace(Intent {
                axes: [dir, 0],
                ..Intent::default()
            });
        }
        if jobs.iter().any(|(job, _, _)| job.is_finished()) {
            break;
        }
        if start.elapsed().as_secs() >= sample {
            let mut minimum = u64::MAX;
            let mut rx = 0.;
            let mut complete = 0;
            for ((_, _, view), last) in jobs.iter().zip(&mut previous) {
                let state = view.borrow();
                if let Some(stats) = &state.transport {
                    rx += stats.bytes_received_per_second;
                }
                if state
                    .player_identity
                    .as_ref()
                    .is_some_and(|v| v.actors.len() == n)
                {
                    complete += 1;
                }
                let seq = state
                    .snapshot
                    .as_ref()
                    .filter(|snap| snap.players.len() == n)
                    .and_then(|snap| snap.players.iter().map(|p| p.applied_sequence).min())
                    .unwrap_or(0);
                stalled |= seq <= *last;
                *last = seq;
                minimum = minimum.min(seq);
            }
            println!(
                "sample_s={sample} peers={n} min_sequence={minimum} mean_rx_Bps={:.1} identities_complete={complete}",
                rx / n as f64
            );
            stalled |= complete != n;
            sample += 30;
        }
        sleep(Duration::from_millis(50)).await;
    }
    let early = start.elapsed().as_secs() < seconds;
    stop.send_replace(true);
    for (job, _, view) in jobs {
        job.await??;
        let state = view.borrow();
        let snap = state.snapshot.as_ref().ok_or("missing snapshot")?;
        println!(
            "peers={} tick={} min_sequence={}",
            snap.players.len(),
            snap.tick,
            snap.players
                .iter()
                .map(|p| p.applied_sequence)
                .min()
                .unwrap_or(0)
        );
        if snap.players.len() != n
            || snap
                .players
                .iter()
                .any(|p| p.applied_sequence < seconds * 5)
        {
            return Err("incomplete peer movement".into());
        }
    }
    if early || stalled {
        return Err("interrupted session or stalled peer".into());
    }
    Ok(())
}
