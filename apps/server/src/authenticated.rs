//! In-process account API, Renet authority and asynchronous checkpoint lifecycle.
//! The simulation never awaits identity-provider, HTTP or SQL operations.
#[path = "authenticated_lifecycle.rs"]
pub(crate) mod lifecycle;

use crate::{
    accounts::{AccountService, Config},
    admissions::GameAdmissions,
};
use std::{
    net::{SocketAddr, UdpSocket},
    path::PathBuf,
    sync::Arc,
    time::Duration,
};
use theia_network::{Result, procedural::Source, renet_runtime, simulation::World};
use theia_persistence::{Store, Worker};
use tokio::sync::watch;

pub async fn run(
    world: World,
    socket: UdpSocket,
    advertised: Vec<SocketAddr>,
    store: Store,
    config: Config,
    external: watch::Receiver<bool>,
) -> Result<()> {
    run_with_inventory(world, socket, advertised, store, config, external, None).await
}
pub async fn run_with_inventory(
    world: World,
    socket: UdpSocket,
    advertised: Vec<SocketAddr>,
    store: Store,
    config: Config,
    external: watch::Receiver<bool>,
    inventory: Option<theia_persistence::InventoryCatalog>,
) -> Result<()> {
    run_with_rewards(
        world,
        socket,
        advertised,
        store,
        config,
        external,
        (inventory, None),
    )
    .await
}
pub async fn run_with_rewards(
    world: World,
    socket: UdpSocket,
    advertised: Vec<SocketAddr>,
    store: Store,
    config: Config,
    external: watch::Receiver<bool>,
    items: (
        Option<theia_persistence::InventoryCatalog>,
        Option<theia_persistence::RewardCatalog>,
    ),
) -> Result<()> {
    run_with_progression(
        world, socket, advertised, store, config, external, items, None,
    )
    .await
}
#[allow(clippy::too_many_arguments)]
pub async fn run_with_progression(
    world: World,
    socket: UdpSocket,
    advertised: Vec<SocketAddr>,
    store: Store,
    config: Config,
    external: watch::Receiver<bool>,
    items: (
        Option<theia_persistence::InventoryCatalog>,
        Option<theia_persistence::RewardCatalog>,
    ),
    progression: Option<theia_persistence::ProgressionCatalog>,
) -> Result<()> {
    run_with_profiles(
        world,
        socket,
        advertised,
        store,
        config,
        external,
        GameplayProfiles {
            inventory: items.0,
            rewards: items.1,
            progression,
            quest: None,
            quest_journal: None,
            quest_lifecycle: None,
            vendor: None,
            developer_speed_file: None,
        },
    )
    .await
}
#[derive(Default)]
pub struct GameplayProfiles {
    pub developer_speed_file: Option<PathBuf>,
    pub quest_journal: Option<theia_persistence::QuestJournalCatalog>,
    pub quest_lifecycle: Option<theia_persistence::QuestLifecycleCatalog>,
    pub vendor: Option<theia_persistence::VendorCatalog>,
    pub inventory: Option<theia_persistence::InventoryCatalog>,
    pub rewards: Option<theia_persistence::RewardCatalog>,
    pub progression: Option<theia_persistence::ProgressionCatalog>,
    pub quest: Option<theia_persistence::QuestCatalog>,
}
pub async fn run_with_profiles(
    mut world: World,
    socket: UdpSocket,
    advertised: Vec<SocketAddr>,
    store: Store,
    config: Config,
    external: watch::Receiver<bool>,
    profiles: GameplayProfiles,
) -> Result<()> {
    let GameplayProfiles {
        quest_journal,
        inventory,
        rewards,
        progression,
        quest,
        quest_lifecycle,
        vendor,
        developer_speed_file,
    } = profiles;
    if let Some(path) = &developer_speed_file {
        if config.hosted()
            || !config.listen.ip().is_loopback()
            || !socket.local_addr()?.ip().is_loopback()
            || advertised.iter().any(|address| !address.ip().is_loopback())
            || !path.is_absolute()
        {
            return Err("Developer speed requires local account and game endpoints and an absolute control path".into());
        }
        world.enable_development_speed()?;
    }
    let vendor = match (world.vendor_profile(), vendor) {
        (None, None) => None,
        (Some(wire), Some(profile)) if wire.hash() == profile.hash() => {
            Some((profile, wire.clone()))
        }
        _ => return Err("Vendor authority/admission profile mismatch".into()),
    };
    let quest = match (world.quest_profile(), quest) {
        (None, None) => None,
        (Some(wire), Some(profile)) if wire.hash() == profile.hash() => {
            Some((profile, wire.clone()))
        }
        _ => return Err("Objective authority/admission profile mismatch".into()),
    };
    let quest_journal = match (world.quest_journal_profile(), quest_journal) {
        (None, None) => None,
        (Some(wire), Some(profile)) if wire.hash() == profile.hash() => Some(profile),
        _ => return Err("Journal authority/admission profile mismatch".into()),
    };
    let quest_lifecycle = match (world.quest_lifecycle_profile(), quest_lifecycle) {
        (None, None) => None,
        (Some(wire), Some(profile)) if wire.hash() == profile.hash() => {
            Some((profile, wire.clone()))
        }
        _ => return Err("Explicit quest authority/admission profile mismatch".into()),
    };
    let progression = match (world.progression_profile(), progression) {
        (None, None) => None,
        (Some(wire), Some(profile)) if wire.hash() == profile.hash() => {
            Some((profile, wire.clone()))
        }
        _ => return Err("XP authority/admission profile mismatch".into()),
    };
    let rewards = match (world.reward_profile(), rewards) {
        (None, None) => None,
        (Some(wire), Some(profile))
            if wire.hash() == profile.hash()
                && inventory
                    .as_ref()
                    .is_some_and(|i| i.hash() == profile.items().hash()) =>
        {
            Some((profile, wire.clone()))
        }
        _ => return Err("Reward authority/admission profile mismatch".into()),
    };
    let terrain = world
        .procedural()
        .ok_or("Account entry requires a bound saved or authored world")?;
    if !matches!(terrain.source, Source::Saved(_) | Source::Authored(_))
        || terrain.speed != 1.
        || world.dev_tour
        || !world.prediction_enabled()
    {
        return Err("Account entry requires normal predicted saved or authored terrain".into());
    }
    let identity = terrain.source.identity();
    let spawn = world
        .development_player_spawn(1)
        .ok_or("Account spawn lacks collision support")?;
    world.validate_restored_player(spawn)?;
    let starts = crate::accounts::starts::Starts::prepare(&terrain.source, spawn)?;
    let (transport, issuer) = if config.hosted() {
        renet_runtime::secure_hosted_issuer(socket, advertised)?
    } else {
        renet_runtime::secure_issuer(socket, advertised)?
    };
    let mut lifecycle = lifecycle::Lifecycle::from_environment(config.hosted())?;
    let (publisher, worker) = Worker::start(store);
    let status = worker.subscribe_status();
    let mut service =
        AccountService::prepare_starts(config, publisher.clone(), identity, starts).await?;
    let gate = service.enable_game_with_profiles(
        issuer,
        crate::accounts::GameProfiles {
            reward_journal: world
                .quest_journal_profile()
                .filter(|j| j.item_rewards().is_some())
                .cloned(),
            documents: world
                .quest_journal_profile()
                .and_then(|j| j.documents())
                .map(|d| Arc::new(d.clone())),
            quest_journal,
            inventory,
            rewards,
            progression,
            quest,
            vendor,
            quest_lifecycle,
        },
    )?;
    println!(
        "account_game_ready {}",
        serde_json::json!({
            "account_address":service.address(),
            "world":world.identity(),
            "server":crate::SERVER_RELEASE
        })
    );
    let (stop, shutdown) = watch::channel(false);
    let (finished, done) = watch::channel(false);
    let game = async {
        let (control, requests) = renet_runtime::world_control();
        let watcher = developer_speed_file.map(|path| {
            tokio::spawn(theia_network::development::watch(
                path,
                control,
                shutdown.clone(),
            ))
        });
        let result = renet_runtime::run_server_with_admissions_and_world_control(
            transport,
            shutdown.clone(),
            world,
            gate.clone(),
            requests,
        )
        .await;
        if let Some(watcher) = watcher {
            watcher.abort();
            let _ = watcher.await;
        }
        finished.send_replace(true);
        stop.send_replace(true);
        if let Ok(stats) = &result {
            println!("transport_summary {}", serde_json::json!(stats));
        }
        result
    };
    let api = async {
        let result = service.run(shutdown.clone(), status).await;
        stop.send_replace(true);
        if let Ok(stats) = &result {
            println!("account_summary {}", serde_json::json!(stats));
        }
        result
    };
    let saving = manage(
        gate.clone(),
        publisher,
        worker,
        external,
        done,
        stop.clone(),
        &mut lifecycle,
    );
    let (game, api, saved) = tokio::join!(game, api, saving);
    gate.fail_closed();
    game?;
    api?;
    saved?;
    if let Some(lifecycle) = lifecycle {
        lifecycle.flushed()?;
    }
    Ok(())
}
async fn manage(
    gate: Arc<GameAdmissions>,
    publisher: theia_persistence::Publisher,
    worker: Worker,
    mut external: watch::Receiver<bool>,
    mut done: watch::Receiver<bool>,
    stop: watch::Sender<bool>,
    lifecycle: &mut Option<lifecycle::Lifecycle>,
) -> Result<()> {
    let mut status = worker.subscribe_status();
    let mut cadence = tokio::time::interval(Duration::from_secs(1));
    cadence.set_missed_tick_behavior(tokio::time::MissedTickBehavior::Skip);
    let mut failure = false;
    let mut external_open = true;
    loop {
        if *external.borrow() {
            stop.send_replace(true);
        }
        if *done.borrow() {
            break;
        }
        tokio::select! {biased;
            _=done.changed()=>{},
            changed=status.changed()=>{
                if changed.is_err() || status.borrow().failed {
                    failure=true;gate.fail_closed();stop.send_replace(true);
                    break;
                }
            },
            _=external.changed(),if external_open=>{external_open=false;stop.send_replace(true);},
            _=cadence.tick()=>{
                if gate.flush(&publisher,&worker.status()).is_err() {failure=true;gate.fail_closed();stop.send_replace(true);break;}
                if let Some(lifecycle) = lifecycle {
                    match lifecycle.tick(&gate) {
                        Ok(true) => stop.send_replace(true),
                        Ok(false) => false,
                        Err(error) => {
                            eprintln!("Lifecycle coordination unavailable: {error}");
                            false
                        }
                    };
                }
            },
        }
    }
    if !*done.borrow() {
        let wait = async {
            while !*done.borrow() {
                done.changed()
                    .await
                    .map_err(|_| "Authority completion channel closed")?;
            }
            Ok::<_, &str>(())
        };
        if !matches!(
            tokio::time::timeout(Duration::from_secs(3), wait).await,
            Ok(Ok(()))
        ) {
            failure = true;
        }
    }
    if !failure {
        let flushed = tokio::time::timeout(Duration::from_secs(8), async {
            loop {
                if gate.flush(&publisher, &worker.status())? == 0 {
                    return Ok::<_, crate::admissions::Error>(());
                }
                tokio::time::sleep(Duration::from_millis(20)).await;
            }
        })
        .await;
        failure = !matches!(flushed, Ok(Ok(())));
    }
    let stored = worker.shutdown().await;
    println!(
        "account_persistence_summary {}",
        serde_json::json!({"worker":stored.as_ref().ok(),"failed":failure||stored.is_err()})
    );
    if failure {
        return Err("Account admission/checkpoint lifecycle failed".into());
    }
    stored?;
    Ok(())
}
