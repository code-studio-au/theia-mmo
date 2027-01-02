//! Offline Seven Roads quest qualification. See tools/qualify_covenant_quests.py.
//! Uses a disposable character, the simulation, server journal router and
//! PostgreSQL store. Development travel skips the distances between tasks.
//! Verify continuous travel, the HUD and network transport separately.
use net::{
    authored_world, dialogue as talk, procedural,
    renet_runtime::progression as pg,
    simulation::{World, combat, population::configuration},
};
use serde_json::{Value as V, json};
use std::{num::NonZeroU128, path::PathBuf, sync::Arc};
use theia_core::{
    content::ContentId,
    identity::EntityKey,
    inventory::{Bag, Stack},
    quests::journal::{Action, Command, Journal, Status},
};
use theia_network as net;
use theia_persistence as db;
use tokio::sync::{mpsc, watch};
type Result<T> = std::result::Result<T, Box<dyn std::error::Error + Send + Sync>>;
#[path = "covenant_quests/combat.rs"]
mod combat_driver;
#[path = "covenant_quests/expedition.rs"]
mod expedition;
#[path = "covenant_quests/quest.rs"]
mod quest;
#[path = "covenant_quests/session.rs"]
mod session;
fn id(s: &str) -> ContentId {
    ContentId::new(s).unwrap()
}
fn s(v: &V) -> &str {
    v.as_str().unwrap()
}
fn arr(v: &V) -> &[V] {
    v.as_array().unwrap()
}
fn point(v: &V) -> [f64; 2] {
    [v[0].as_f64().unwrap(), v[2].as_f64().unwrap()]
}
#[path = "../src/development.rs"]
#[allow(dead_code)]
mod development;
fn main() -> Result<()> {
    tokio::runtime::Builder::new_multi_thread()
        .worker_threads(2)
        .enable_all()
        .build()?
        .block_on(run())
}
async fn run() -> Result<()> {
    let package =
        PathBuf::from(std::env::var_os("THEIA_QA_PACKAGE").ok_or("missing local QA package")?);
    let out =
        PathBuf::from(std::env::var_os("THEIA_QA_REPORT").ok_or("missing local QA directory")?);
    let cache =
        PathBuf::from(std::env::var_os("THEIA_QA_ROUTES").ok_or("missing local QA routes")?);
    let store = Arc::new(authored_world::Store::open(&package.join("world"))?);
    let spawn = store.spawn(0).unwrap();
    let [x, _, z] = spawn.metres();
    let source = procedural::Source::Authored(store);
    // Account admission persists the authored terrain identity across gameplay revisions.
    let w = source.identity();
    let config = package.join("population.json");
    // The first pass writes verified routes into the runner's private
    // temporary directory. Reuse only that file for subsequent processes.
    let loaded = if cache.exists() {
        let hash = ring::digest::digest(&ring::digest::SHA256, &std::fs::read(&cache)?);
        configuration::Loaded::open_with_field_cache(
            &config,
            &source,
            &cache,
            hash.as_ref().try_into().unwrap(),
        )?
    } else {
        use std::io::Write;
        let population = configuration::Loaded::open(&config, &source)?;
        std::fs::File::create_new(&cache)?.write_all(&population.field_cache_bytes()?)?;
        population
    };
    let nav = loaded.navigation().clone();
    let dest = loaded.destinations().to_vec();
    println!("Population {} ready", loaded.count());
    let mut world = World::with_terrain_source([x, z], 1., source).unwrap();
    world.enable_prediction().unwrap();
    world.enable_classic().unwrap();
    let read = |name: &str| {
        std::fs::read(package.join("world/gameplay").join(format!("{name}.json"))).unwrap()
    };
    let life = net::player_life_wire::Profile::from_json(
        &read("stats"),
        loaded.creature_bytes(),
        &read("creature_retaliation"),
        &read("player_respawn"),
    )
    .unwrap();
    let respawn = loaded.respawn_ms();
    let worker = loaded.pursuit_worker().unwrap().unwrap();
    let (prepared, binding) = loaded.into_parts();
    world
        .enable_navigating_population(prepared, binding, worker)
        .unwrap();
    let items = read("items");
    let abilities = read("abilities");
    world
        .enable_status_combat(
            &abilities,
            combat::DEVELOPMENT_HEALTH,
            respawn,
            &read("stats"),
            &read("statuses"),
        )
        .unwrap();
    world.enable_population_player_life(Arc::new(life)).unwrap();
    world
        .enable_autoattack(&read("melee_weapons"), &items)
        .unwrap();
    world
        .enable_physical_damage(
            &read("physical_definitions"),
            &read("physical_stats"),
            &items,
        )
        .unwrap();
    world.enable_white_melee(&read("white_melee")).unwrap();
    world
        .enable_ability_damage(
            &read("ability_starting"),
            &read("ability_damage"),
            &abilities,
        )
        .unwrap();
    world
        .enable_combat_membership(&read("combat_membership"))
        .unwrap();
    world
        .enable_creature_credit(&read("creature_credit"))
        .unwrap();
    world
        .enable_creature_reset(&read("creature_reset"))
        .unwrap();
    world
        .enable_creature_threat(&read("creature_threat"))
        .unwrap();
    world.enable_public_population_attacks().unwrap();
    world.enable_public_avatar_life().unwrap();
    world.require_client_chunks().unwrap();
    let xp = Arc::new(net::progression_wire::Profile::from_json(&read("progression")).unwrap());
    let dialogue = Arc::new(talk::Profile::from_content(&read("dialogue"))?);
    let placements = dialogue.placements("authored", &world.procedural().unwrap().source)?;
    let contacts = development::prepare_contacts(&mut world, dialogue, placements).await?;
    println!("Prepared {} contacts", contacts.len());
    let inventory = db::InventoryCatalog::from_json(&items)?;
    let progression = db::ProgressionCatalog::from_json(&read("progression"))?;
    let documents = db::DocumentCatalog::from_json(&read("documents"), &inventory)?;
    let journal = db::QuestJournalCatalog::from_json_with_documents(
        &read("quest"),
        Some(&read("quest_areas")),
        &progression,
        &documents,
    )?
    .with_item_rewards(&read("quest_item_rewards"), &inventory)?;
    let rewards =
        db::RewardCatalog::from_json_with_quest_journal(&read("rewards"), &inventory, &journal)?;
    let wi = net::renet_runtime::inventory::Profile::from_json(&items)?
        .with_documents(&read("documents"))?;
    let wire = net::quest_journal::Profile::from_json_with_documents(
        &read("quest"),
        Some(&read("quest_areas")),
        &xp,
        wi.documents().unwrap(),
    )?
    .with_item_rewards(&read("quest_item_rewards"), &wi)?;
    assert_eq!(wire.hash(), journal.hash());
    world.prepare_follow_quests(wire.catalog(), &nav, &dest)?;
    world.enable_item_reward_quest_journal(Arc::new(wire), xp.clone(), &wi)?;
    let reward_wire = Arc::new(net::reward_wire::Profile::from_json_with_quest_journal(
        &read("rewards"),
        &wi,
        world.quest_journal_profile().unwrap(),
    )?);
    assert_eq!(reward_wire.hash(), rewards.hash());
    world.enable_quest_loot(reward_wire)?;
    let mut db = db::Store::connect_loopback(
        &std::env::var("THEIA_TEST_DATABASE_URL")?,
        db::RealmId::parse("6974656d-7265-4761-8000-000000000001").unwrap(),
    )
    .await?;
    let owner = db
        .resolve_owner("https://playthrough.theia.test", "Questprobe")
        .await?;
    println!(
        "Quest file {:02x?}",
        ring::digest::digest(&ring::digest::SHA256, &read("quest")).as_ref()
    );
    let load = |name: &str| serde_json::from_slice::<V>(&read(name)).unwrap();
    let mut data = json!({"quests":load("quest")["quests"],"dialogue":load("dialogue"),"areas":load("quest_areas")["areas"],"loot":load("rewards"),"fixed":load("quest_item_rewards")});
    let mut zone: V = serde_json::from_slice(&std::fs::read(package.join("zone.json"))?)?;
    data["groups"] = zone["spawn_groups"].take();
    let homeland = std::env::args().find_map(|a| a.strip_prefix("--homeland=").map(String::from));
    let mandatory = std::env::args().any(|a| a == "--mandatory-only");
    if mandatory && homeland.is_none() {
        return Err("--mandatory-only requires --homeland".into());
    }
    let mut appearance = theia_core::appearance::Appearance::default();
    let bindings = || -> Result<V> {
        Ok(serde_json::from_slice(&std::fs::read(
            package.parent().unwrap().join("campaign-bindings.json"),
        )?)?)
    };
    let expedition =
        std::env::args().find_map(|a| a.strip_prefix("--expedition=").map(String::from));
    if let Some(race) = &expedition {
        let plan = bindings()?;
        data["roads"] = zone["paths"].take();
        let route = &plan["expeditions"][race];
        appearance = serde_json::from_value(route["appearance"].clone())?;
        let preset = appearance
            .sidekick()
            .ok_or("Missing expedition appearance")?;
        assert_eq!(
            theia_core::appearance::sidekick::races()[preset.race()].id,
            *race
        );
        let ordered = route["order"].as_array().ok_or("Missing expedition")?;
        assert_eq!(ordered.len(), 2);
        let jobs = ordered
            .iter()
            .map(|id| {
                arr(&data["quests"])
                    .iter()
                    .find(|q| q["id"] == *id && q["alliance"] == "dominion")
                    .expect("Missing Dominion quest")
                    .clone()
            })
            .collect();
        data["quests"] = V::Array(jobs);
    } else if let Some(race) = &homeland {
        let plan = bindings()?;
        let route = &plan["homelands"][race];
        let (total, required) = match race.as_str() {
            "human" => (34, 19),
            "dwarf" | "korrath" => (40, 24),
            "aelari" => (34, 18),
            _ => return Err("Unknown player race".into()),
        };
        let (field, expected) = if mandatory {
            ("main", required)
        } else {
            ("order", total)
        };
        let ordered = route[field]
            .as_array()
            .ok_or("Missing homeland itinerary")?;
        assert_eq!(ordered.len(), expected);
        appearance = serde_json::from_value(route["appearance"].clone())?;
        let preset = appearance.sidekick().ok_or("Missing Sidekick appearance")?;
        assert_eq!(
            theia_core::appearance::sidekick::races()[preset.race()].id,
            *race
        );
        let shared = route["shared"].as_array().map_or(&[][..], Vec::as_slice);
        if journal.catalog().schema() >= 6 {
            assert_eq!(
                shared,
                &[
                    plan["campaign"]["Q035"]["id"].clone(),
                    plan["campaign"]["Q036"]["id"].clone()
                ]
            );
        }
        let expected = expected + shared.len();
        let jobs: Vec<_> = ordered
            .iter()
            .chain(shared)
            .map(|key| {
                arr(&data["quests"])
                    .iter()
                    .find(|q| q["id"] == *key)
                    .expect("Homeland quest missing from compiled catalogue")
                    .clone()
            })
            .collect();
        assert_eq!(
            jobs.iter()
                .map(|q| s(&q["id"]))
                .collect::<std::collections::BTreeSet<_>>()
                .len(),
            expected
        );
        data["quests"] = V::Array(jobs);
        println!("Homeland {race} with {expected} quests (mandatory only: {mandatory})");
    } else {
        let main = std::env::args().any(|a| a == "--main");
        // The two complete-catalogue runs also pass through Q035. Use an
        // actual saved race for these characters, just like the Human main run.
        let plan = if main || journal.catalog().schema() >= 6 {
            bindings()?
        } else {
            V::Null
        };
        if journal.catalog().schema() >= 6 {
            appearance = serde_json::from_value(plan["homelands"]["human"]["appearance"].clone())?;
        }
        if main {
            data["quests"] = V::Array(
                arr(&plan["main"])
                    .iter()
                    .map(|r| {
                        arr(&data["quests"])
                            .iter()
                            .find(|q| q["id"] == plan["campaign"][s(r)]["id"])
                            .unwrap()
                            .clone()
                    })
                    .collect(),
            );
        }
    }
    if expedition.is_none() {
        // The all-quests baseline uses a Human, including its Q035 route.
        data["quests"]
            .as_array_mut()
            .unwrap()
            .retain(|q| q["alliance"] != "dominion");
    }
    let reload = match std::env::args().nth(1).as_deref() {
        Some("play") => false,
        Some("reload") => true,
        _ => return Err("expected play or reload".into()),
    };
    if reload {
        let characters = db.list_characters(owner, w).await?;
        assert_eq!(characters.len(), 1);
        assert_eq!(characters[0].appearance, appearance);
        let b = db::Binding {
            owner,
            character: characters[0].id,
        };
        let xp = db.load_progression(b, w, &progression).await?;
        let state = db.load_quest_journal(b, w, &journal).await?;
        let bag = db.load_inventory(b, w, &inventory).await?;
        let saved = std::fs::read(out.join("snapshot.json"))?;
        if snap(&state.journal, &journal, &bag, xp.total(), state.revision)
            != serde_json::from_slice::<V>(&saved)?
        {
            return Err("durable state mismatch".into());
        }
        for q in arr(&data["quests"]) {
            assert_eq!(
                state.journal.progress(&id(s(&q["id"]))).unwrap().status(),
                Status::Completed
            )
        }
        println!(
            "Database restart verified {} completed {} XP, bag revision {}, journal revision {}",
            state
                .journal
                .quests()
                .filter(|(_, p)| p.status() == Status::Completed)
                .count(),
            xp.total(),
            bag.revision(),
            state.revision
        );
        return db.close().await.map_err(Into::into);
    }
    let mut slots = std::array::from_fn(|_| None);
    for (n, item, count) in [
        (0, "stone", 13),
        (1, "stone", 15),
        (2, "token", 99),
        (3, "sword", 1),
        (4, "wand", 1),
    ] {
        let x = id(&format!("theia.dev.training-{item}"));
        let limit = inventory.catalog().definition(&x).unwrap().maximum_stack();
        slots[n] = Stack::new(inventory.catalog(), x, count.min(limit));
    }
    let seed = Bag::from_parts_with_copper(
        inventory.catalog(),
        0,
        slots,
        None,
        inventory.catalog().starting_copper(),
    )
    .unwrap();
    let actor = world.join().ok_or("join")?;
    let key = world.entity_key(actor).unwrap();
    let b = db
        .create_character_with_appearance(
            owner,
            w,
            db::CharacterName::parse("Questprobe").unwrap(),
            world.development_player_spawn(1).unwrap(),
            appearance,
        )
        .await?
        .saved
        .binding;
    let bag = db.ensure_inventory(b, w, &inventory, &seed).await?;
    let progress = db.ensure_progression(b, w, &progression).await?;
    let state = db.ensure_quest_journal(b, w, &journal).await?;
    let router = world.quest_journal_router(key)?;
    let (input, rx) = mpsc::channel(pg::CAPACITY);
    let (obs, state_rx) = watch::channel(pg::Observation::default());
    let port = pg::Port {
        journal: Some(journal.hash()),
        lifecycle: None,
        quest: None,
        profile: xp,
        input,
        state: state_rx,
    };
    let mut game = Game {
        world,
        db,
        b,
        w,
        actor,
        key,
        rewards,
        documents,
        inventory,
        progression,
        journal,
        contacts,
        data,
        router,
        port,
        rx,
        obs,
        bag,
        progress,
        j: state.journal,
        head: state.revision,
        talk: 0,
        seq: 0,
        report: vec![],
        kills: 0,
        swings: 0,
        casts: 0,
        deaths: 0,
    };
    game.publish(None);
    if expedition.is_some() {
        game.expeditions().await?;
    } else {
        game.play().await?;
    }
    let expected = arr(&game.data["quests"]);
    let complete = game
        .j
        .quests()
        .filter(|(_, p)| p.status() == Status::Completed)
        .count();
    let ok = complete == expected.len()
        && game.report.len() == expected.len()
        && expected.iter().all(|q| {
            game.report
                .iter()
                .filter(|r| r["id"] == q["id"] && r["status"] == "Completed")
                .count()
                == 1
        });
    let state = snap(
        &game.j,
        &game.journal,
        &game.bag,
        game.progress.total(),
        game.head,
    );
    std::fs::write(out.join("snapshot.json"), serde_json::to_vec(&state)?)?;
    std::fs::write(
        out.join("results.json"),
        serde_json::to_vec_pretty(&game.report)?,
    )?;
    game.db.close().await?;
    if homeland.is_some() {
        let thresholds = load("progression");
        let level = arr(&thresholds["level_thresholds"])
            .iter()
            .take_while(|xp| xp.as_u64().unwrap() <= u64::from(game.progress.total()))
            .count();
        assert_eq!(level, 20, "Homeland progression fell short");
        println!("Verified level {level}");
    }
    if !ok {
        return Err("catalogue incomplete, see results.json".into());
    }
    Ok(())
}
fn snap(j: &Journal, journal: &db::QuestJournalCatalog, bag: &Bag, xp: u32, head: u64) -> V {
    json!({"journal":j.snapshot(journal.catalog()).unwrap(),"bag":serde_json::from_slice::<V>(&bag.to_json()).unwrap(),"xp":xp,"revision":head})
}
struct Game {
    world: World,
    db: db::Store,
    b: db::Binding,
    w: [u8; 32],
    actor: u64,
    key: EntityKey,
    rewards: db::RewardCatalog,
    documents: db::DocumentCatalog,
    inventory: db::InventoryCatalog,
    progression: db::ProgressionCatalog,
    journal: db::QuestJournalCatalog,
    contacts: Vec<talk::ContactPresence>,
    data: V,
    router: net::quest_journal::Router,
    port: pg::Port,
    rx: mpsc::Receiver<pg::Input>,
    obs: watch::Sender<pg::Observation>,
    bag: Bag,
    progress: theia_core::progression::State,
    j: Journal,
    head: u64,
    talk: u64,
    seq: u64,
    report: Vec<V>,
    kills: u64,
    swings: u64,
    casts: u64,
    deaths: u64,
}
