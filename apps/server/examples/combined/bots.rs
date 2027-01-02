//! Separate generator process. The inherited private socket carries only
//! benchmark observations and save triggers. All gameplay goes through UDP.
use super::*;
use std::os::fd::AsFd;
pub(super) async fn run(n: usize, seconds: u64) -> Result<()> {
    let mut pipe = UnixStream::from(std::io::stdin().as_fd().try_clone_to_owned()?);
    configure(&pipe)?;
    let catalog = Arc::new(Catalog::from_json(ABILITY)?);
    let mut identity = [0; 32];
    pipe.read_exact(&mut identity)?;
    let addr = std::net::SocketAddr::from(([127, 0, 0, 1], u16::try_from(number(&mut pipe)?)?));
    let mut chunks = vec![];
    for _ in 0..number(&mut pipe)? {
        chunks.push(theia_core::coordinates::ChunkId {
            x: number(&mut pipe)? as i64,
            z: number(&mut pipe)? as i64,
        });
    }
    let tickets = Path::new("../tickets");
    let mut addresses = vec![];
    let mut relays = vec![];
    let (end, finish) = watch::channel(false);
    for i in 0..n {
        let endpoint = tokio::net::UdpSocket::bind("127.0.0.1:0").await?;
        addresses.push(endpoint.local_addr()?);
        relays.push(tokio::spawn(relay::relay(
            endpoint,
            addr,
            0xf3da923ae12 + i as u64,
            finish.clone(),
        )));
    }

    for a in &addresses {
        pipe.write_all(&a.port().to_le_bytes())?;
    }
    let mut ready = [0];
    pipe.read_exact(&mut ready)?;
    let (stop, shutdown) = watch::channel(false);
    let mut clients = vec![];
    for (i, addr) in addresses.into_iter().enumerate() {
        let ticket = std::fs::read(tickets.join(format!("client-{}.token", i + 1)))?;
        let (input, cmd) = watch::channel(Intent::default());
        let (ready, rx) = watch::channel(Some(chunks.clone()));
        let (choice, choices) = watch::channel(None);
        let (casts, requests) = mpsc::channel(8);
        let (events, ev) = mpsc::channel(16);
        let (tx, state) = watch::channel(State::default());
        let mode = net::CombatClient {
            targeting: net::TargetingClient {
                ready: rx,
                commands: None,
                choices,
            },
            catalog: catalog.clone(),
            casts: requests,
            events,
        };
        let quit = shutdown.clone();
        let job = tokio::spawn(async move {
            net::run_client_combat(addr, &ticket, cmd, tx, quit, identity, mode).await
        });
        clients.push((input, ready, choice, casts, ev, state, job));
        tokio::time::sleep(Duration::from_millis(35)).await;
    }
    let warm = Instant::now();
    let mut hits = vec![0u64; n];

    let mut last = vec![0u64; n];
    let mut start = None;

    let mut report = 0;
    let mut prior_hits = vec![0; n];
    let mut prior_tick = 0;
    let mut prior_inputs = 0;
    let mut prior_outputs = 0;
    let mut prior_time = 0;
    let mut next_save = 0;
    let mut casts_sent = 0;
    let mut ages = std::collections::BTreeMap::new();
    let mut run = vec![0u64; n];
    let mut longest = 0;
    let mut previous = vec![0; n];
    let mut polls = 0;
    // Skip the expired opening slot instead of casting immediately and
    // running into the cooldown on the next four-second boundary.
    let mut rounds: Vec<_> = (0..n).map(|i| u64::from(phase_offset(i) > 900)).collect();

    let mut interval = tokio::time::interval(Duration::from_millis(50));
    interval.set_missed_tick_behavior(tokio::time::MissedTickBehavior::Skip);
    // Independent of the 50 ms input cadence. Sweep all tick phases.
    let mut probe = tokio::time::interval(Duration::from_millis(7));
    probe.set_missed_tick_behavior(tokio::time::MissedTickBehavior::Skip);
    let mut sweep = std::collections::BTreeMap::new();
    let mut probes = 0u64;
    loop {
        tokio::select! {
            biased;
            _ = interval.tick()=>{},
            _ = probe.tick(), if start.is_some()=>{
                pipe.write_all(&[3])?;let tick=number(&mut pipe)?;
                for client in &clients {
                    let latest=client.5.borrow().snapshot.as_ref().unwrap().tick;
                    *sweep.entry(tick.saturating_sub(latest)).or_insert(0u64)+=1;
                }
                probes+=1;
                continue;
            }
        }
        let mut ready_count = 0;
        let t = start.map_or(0, |s: Instant| s.elapsed().as_millis() as u64);
        let save = start.is_some() && t >= next_save;
        if save {
            next_save += 5000;
        }
        pipe.write_all(&[u8::from(save)])?;
        let tick = number(&mut pipe)?;
        let moving = number(&mut pipe)?;
        let committed = number(&mut pipe)?;
        let mut slots = [0; MAX_PLAYERS];
        let mut buf = [0; MAX_PLAYERS * 8];
        pipe.read_exact(&mut buf[..n * 8])?;
        for (slot, b) in slots.iter_mut().zip(buf.as_chunks::<8>().0) {
            *slot = u64::from_le_bytes(*b);
        }
        if start.is_some() {
            polls += 1;
        }
        let mut minimum = u64::MAX;
        for (i, (input, _, choice, casts, events, state, job)) in clients.iter_mut().enumerate() {
            if job.is_finished() {
                println!("peer {i} exited {:?}", job.await);
                return Err("client terminated".into());
            }
            let s = state.borrow();
            while let Ok(batch) = events.try_recv() {
                for event in batch.events {
                    if let Event::Damage { actor, .. } = event
                        && slots[i] == actor.entity.value()
                    {
                        hits[i] += 1;
                    }
                }
            }
            let Some(snap) = &s.snapshot else { continue };
            minimum = minimum.min(snap.tick);
            if s.chunk_ack.is_none() || s.combat.is_none() || s.targeting.is_none() {
                continue;
            }
            ready_count += 1;
            if start.is_none() {
                continue;
            }
            let age = tick.saturating_sub(snap.tick);
            *ages.entry(age).or_insert(0u64) += 1;
            run[i] = if previous[i] == snap.tick {
                run[i] + 1
            } else {
                0
            };
            longest = longest.max(run[i]);
            previous[i] = snap.tick;
            let phase = t + phase_offset(i);
            let cycle = phase / 4000;
            let axis = if phase % 4000 < 440 {
                if cycle.is_multiple_of(2) { 1000 } else { -1000 }
            } else {
                0
            };
            input.send_replace(Intent {
                axes: [axis, 0],
                ..Intent::default()
            });
            if phase % 4000 >= 900 && rounds[i] <= cycle {
                rounds[i] = cycle + 1;
                let here = s.authority_focus().unwrap().metres();
                let targets = &s.targeting.as_ref().unwrap().targets;
                let live = &s.combat.as_ref().unwrap().targets;
                let candidates: Vec<_> = targets
                    .iter()
                    .filter(|target| {
                        let p = target.position.metres();
                        (p[0] - here[0]).hypot(p[2] - here[2]) < 27.
                            && live
                                .iter()
                                .any(|h| h.entity == target.key.entity && h.current > 0)
                    })
                    .collect();
                if !candidates.is_empty() {
                    let target = candidates[(i + cycle as usize) % candidates.len()]
                        .key
                        .entity;
                    choice.send_replace(Some(Choice {
                        target: Some(target),
                    }));
                    casts
                        .try_send(net::CastChoice {
                            ability: catalog.abilities()[0].id().clone(),
                            target,
                        })
                        .map_err(|_| "cast queue")?;
                    casts_sent += 1;
                }
            }
        }
        if start.is_none() {
            if ready_count == n && slots[..n].iter().all(|v| *v != 0) {
                start = Some(Instant::now());
                println!("admitted={n} tick={minimum}");
            } else if warm.elapsed().as_secs() > 30 {
                println!(
                    "ready={ready_count} peer0={:?}",
                    clients[0].5.borrow().error
                );
                return Err("join timeout".into());
            }
            continue;
        }

        if t >= report || t >= seconds * 1000 {
            let mut advanced = 0;
            for (i, client) in clients.iter().enumerate() {
                let tick = client.5.borrow().snapshot.as_ref().unwrap().tick;
                if tick > last[i] {
                    advanced += 1;
                }
                last[i] = tick;
            }
            println!(
                "sample ms={t} ready={ready_count} advanced={advanced} tick={} min_tick={minimum} casts={casts_sent} hits={} hitters={} moving={} committed={} targets={}",
                tick,
                hits.iter().sum::<u64>(),
                hits.iter().filter(|x| **x > 0).count(),
                moving,
                committed,
                clients[0]
                    .5
                    .borrow()
                    .targeting
                    .as_ref()
                    .unwrap()
                    .targets
                    .len()
            );
            println!(
                "window ms={} ticks={} sent={} damage={} attackers={}",
                t - prior_time,
                tick - prior_tick,
                casts_sent - prior_inputs,
                hits.iter().sum::<u64>() - prior_outputs,
                hits.iter()
                    .zip(prior_hits.iter().copied())
                    .filter(|(v, old)| **v > *old)
                    .count()
            );
            prior_time = t;
            prior_tick = tick;
            prior_inputs = casts_sent;
            prior_outputs = hits.iter().sum();
            prior_hits.clone_from(&hits);
            report += 30000;
        }
        if t >= seconds * 1000 {
            break;
        }
    }
    println!("sweep polls={probes} ticks={sweep:?}");
    println!("snapshot_age polls={polls} max_repeat_polls={longest} ticks={ages:?}");
    for c in &clients {
        c.0.send_replace(Intent::default());
    }
    for _ in 0..40 {
        interval.tick().await;
        for c in &mut clients {
            while c.4.try_recv().is_ok() {}
        }
    }
    stop.send_replace(true);
    pipe.write_all(&[2])?;
    for c in clients {
        c.6.await??;
    }
    end.send_replace(true);
    let mut totals = relay::Counts::default();
    for handle in relays {
        let r = handle.await??;
        for d in 0..2 {
            totals.bytes[d] += r.bytes[d];
            totals.small[d] += r.small[d];
            totals.seen[d] += r.seen[d];
            totals.lost[d] += r.lost[d];
            totals.forwarded[d] += r.forwarded[d];
        }
        totals.delay_us += r.delay_us;
    }
    println!(
        "relay up_down seen={:?} lost={:?} forwarded={:?} mean_delay_us={}",
        totals.seen,
        totals.lost,
        totals.forwarded,
        totals.delay_us / totals.forwarded.iter().sum::<u64>()
    );
    println!(
        "wire udp_bytes={:?} small_96={:?}",
        totals.bytes, totals.small
    );

    pipe.write_all(&hits.iter().sum::<u64>().to_le_bytes())?;
    pipe.write_all(&hits.iter().min().unwrap().to_le_bytes())?;
    Ok(())
}
