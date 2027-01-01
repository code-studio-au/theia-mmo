mod field_routes;
mod persistence;
#[cfg(feature = "r17l-stress")]
mod r17l_stress;
mod startup;
use std::{net::SocketAddr, path::PathBuf};
use theia_network::{Result, server, tls};

#[tokio::main]
async fn main() -> Result<()> {
    let started = std::time::Instant::now();
    let profile = std::env::var_os("THEIA_STARTUP_PROFILE").is_some();
    let milestone = |name: &str| {
        if profile {
            println!("startup_ms {name} {}", started.elapsed().as_millis());
        }
    };
    let mut arguments: Vec<_> = std::env::args().skip(1).collect();
    if let Some(command @ ("--prepare-field-routes" | "--prepare-field-routes-v2")) =
        arguments.first().map(String::as_str)
    {
        let [_, package] = arguments.as_slice() else {
            return Err(format!("Usage: theia-server {command} PACKAGE_DIRECTORY").into());
        };
        return field_routes::prepare(
            std::path::Path::new(package),
            command == "--prepare-field-routes-v2",
        );
    }
    let preparation = startup::configure(&mut arguments)?;
    println!("server_release={}", theia_server::SERVER_RELEASE);
    theia_network::simulation::population::configuration::validate_launch(&arguments)?;
    let mut args = arguments.into_iter();
    let bind: SocketAddr = args
        .next()
        .unwrap_or_else(|| "127.0.0.1:5000".into())
        .parse()?;
    let cert = PathBuf::from(
        args.next()
            .unwrap_or_else(|| "build/server-cert.der".into()),
    );
    let mut tickets = None;
    let mut test_players = None;
    let mut dev_relays: Option<Vec<SocketAddr>> = None;
    let mut chunk_stream = false;
    let mut world_selected = false;
    let mut graybox = false;
    let mut terrain_source = theia_network::procedural::Source::Procedural;
    let mut predicted = false;
    let mut classic = false;
    let mut parties = false;
    let mut chat_area = None;
    let mut melee_weapons = None;
    let mut physical_definitions = None;
    let mut physical_stats = None;
    let mut white_melee = None;
    let mut ability_starting = None;
    let mut ability_damage = None;
    let mut combat_membership = None;
    let mut creature_credit = None;
    let mut creature_reset = None;
    let mut creature_threat = None;
    let mut public_creature_attacks = false;
    let mut public_avatar_life = false;
    let mut combat_bytes = None;
    let mut targeted = false;
    let mut combat_catalog = None;
    let mut character_stats = None;
    let mut creature_retaliation = None;
    let mut player_respawn = None;
    let mut player_stats_bytes = None;
    let mut patrol_bytes = None;
    let mut population_bytes = None;
    let mut status_catalog = None;
    let mut patrol_profile = None;
    let mut population_config = None;
    let mut respawn_ms = theia_network::simulation::combat::DEVELOPMENT_RESPAWN_MS;
    let mut navigation = None;
    let mut follow_navigation = None;
    let mut follow_destinations = Vec::new();
    let mut item_catalog = None;
    let mut reward_catalog = None;
    let mut creature_loot = false;
    let mut quest_items = false;
    let mut quest_loot = false;
    let mut progression_catalog = None;
    let mut quest_catalog = None;
    let mut quest_areas = None;
    let mut document_catalog = None;
    let mut quest_item_rewards = None;
    let mut explicit_quest = false;
    let mut journal_mode = false;
    let mut quest_turn_in_xp = None;
    let mut dialogue_catalog = None;
    let mut vendor_catalog = None;
    let mut guide_position: Option<String> = None;
    let mut dev_persistence = false;
    let mut account_login = false;
    let mut dev_tour = false;
    let mut dev_speed = 1.;
    let mut dev_spawn = [8000., 8000.];
    let mut explicit_dev_spawn = false;
    let mut origin = None;
    let mut replication_span = None;
    let mut world = theia_network::simulation::World::default();
    // R17L hosted default. Explicit --tick-hz still overrides this.
    assert!(world.set_tick_rate(theia_core::time::TickRate::Hz20));
    while let Some(option) = args.next() {
        match option.as_str() {
            "--test-players" => {
                if test_players.is_some() { return Err("Choose one test player profile".into()); }
                test_players=Some(PathBuf::from(args.next().ok_or("Missing test player profile")?));
            }
            "--dev-relays" => dev_relays=Some(args.next().ok_or("Missing relay endpoints")?.split(',').map(str::parse).collect::<std::result::Result<_,_>>()?),
            "--prediction" => predicted=true,
            "--classic" => classic=true,
            "--chat-area" => {
                if chat_area.is_some() { return Err("Choose chat area once".into()); }
                let id = args.next().ok_or("Missing chat area")?.parse()?;
                chat_area = Some(theia_core::chat::Area::new(id).ok_or("Chat area must be nonzero")?);
            }
            "--parties" => {
                if std::mem::replace(&mut parties, true) { return Err("Choose party mode once".into()); }
            }
            "--ability-starting" => {
                if ability_starting.is_some(){return Err("Choose one ability starting profile".into());}
                ability_starting=Some(PathBuf::from(args.next().ok_or("Missing ability starting profile")?));
            }
            "--public-avatar-life" => {
                if std::mem::replace(&mut public_avatar_life,true){return Err("Choose public avatar life once".into());}
            }
            "--public-creature-attacks" => {
                if std::mem::replace(&mut public_creature_attacks, true) {return Err("Choose public creature attacks once".into());}
            }
            "--creature-threat" => {
                if creature_threat.is_some(){return Err("Choose one creature threat policy".into());}
                creature_threat=Some(PathBuf::from(args.next().ok_or("Missing creature threat policy")?));
            }
            "--creature-reset" => {
                if creature_reset.is_some(){return Err("Choose one creature reset policy".into());}
                creature_reset=Some(PathBuf::from(args.next().ok_or("Missing creature reset policy")?));
            }
            "--creature-credit" => {
                if creature_credit.is_some(){return Err("Choose one creature credit policy".into());}
                creature_credit=Some(PathBuf::from(args.next().ok_or("Missing creature credit policy")?));
            }
            "--combat-membership" => {
                if combat_membership.is_some(){return Err("Choose one combat membership policy".into());}
                combat_membership=Some(PathBuf::from(args.next().ok_or("Missing combat membership policy")?));
            }
            "--ability-damage" => {
                if ability_damage.is_some(){return Err("Choose one ability damage profile".into());}
                ability_damage=Some(PathBuf::from(args.next().ok_or("Missing ability damage profile")?));
            }
            "--white-melee" => {
                if white_melee.is_some() {return Err("Choose one ordinary-melee profile".into());}
                white_melee=Some(PathBuf::from(args.next().ok_or("Missing ordinary-melee profile")?));
            }
            "--physical-definitions" => {
                if physical_definitions.is_some() {return Err("Choose one physical definition profile".into());}
                physical_definitions=Some(PathBuf::from(args.next().ok_or("Missing physical definitions")?));
            }
            "--physical-stats" => {
                if physical_stats.is_some() {return Err("Choose one physical stats profile".into());}
                physical_stats=Some(PathBuf::from(args.next().ok_or("Missing physical stats")?));
            }
            "--melee-weapons" => {
                if melee_weapons.is_some() {return Err("Choose one melee weapon profile".into());}
                melee_weapons=Some(PathBuf::from(args.next().ok_or("Missing melee weapon profile")?));
            }
            "--creature-retaliation" => {
                if creature_retaliation.is_some() { return Err("Choose one retaliation profile".into()); }
                creature_retaliation=Some(PathBuf::from(args.next().ok_or("Missing retaliation profile")?));
            }
            "--player-respawn" => {
                if player_respawn.is_some() { return Err("Choose one player respawn profile".into()); }
                player_respawn=Some(PathBuf::from(args.next().ok_or("Missing player respawn profile")?));
            }
            "--dev-persistence" => dev_persistence=true,
            "--account-login" => account_login=true,
            "--vendor-catalog" => {
                if vendor_catalog.is_some() { return Err("Choose one vendor catalog".into()); }
                vendor_catalog = Some(PathBuf::from(args.next().ok_or("Missing vendor catalog")?));
            }
            "--dialogue-catalog" => {
                if dialogue_catalog.is_some() {return Err("Choose one dialogue catalog".into());}
                dialogue_catalog=Some(PathBuf::from(args.next().ok_or("Missing dialogue catalog")?));
            }
            "--guide-position" => {
                if guide_position.is_some() {return Err("Choose one guide position".into());}
                let value = args.next().ok_or("Missing guide position")?;
                if value != "authored" { theia_network::dialogue::Placement::parse(&value)?; }
                guide_position=Some(value);
            }
            "--quest-lifecycle" => explicit_quest=true,
            "--quest-journal" => journal_mode=true,
            "--quest-items" => quest_items=true,
            "--quest-loot" => quest_loot=true,
            "--quest-item-rewards" => {
                if quest_item_rewards.is_some() {return Err("Choose one fixed quest reward catalogue".into());}
                quest_item_rewards=Some(PathBuf::from(args.next().ok_or("Missing fixed quest reward catalogue")?));
            }
            "--document-catalog" => {
                if document_catalog.is_some() {return Err("Choose one document catalogue".into());}
                document_catalog=Some(PathBuf::from(args.next().ok_or("Missing document catalogue")?));
            }
            "--quest-turn-in-xp" => {
                if quest_turn_in_xp.is_some() {return Err("Choose one completion XP recipe".into());}
                quest_turn_in_xp=Some(PathBuf::from(args.next().ok_or("Missing completion XP recipe")?));
            }
            "--quest-areas" => {
                if quest_areas.is_some() {return Err("Choose one quest area catalogue".into());}
                quest_areas=Some(PathBuf::from(args.next().ok_or("Missing quest areas")?));
            }
            "--quest-catalog" => {
                if quest_catalog.is_some() {return Err("Choose one quest catalog".into());}
                quest_catalog=Some(PathBuf::from(args.next().ok_or("Missing quest catalog")?));
            }
            "--progression-catalog" => {
                if progression_catalog.is_some() {return Err("Choose one progression catalog".into());}
                progression_catalog=Some(PathBuf::from(args.next().ok_or("Missing progression catalog")?));
            }
            "--creature-loot" => {creature_loot=true;}
            "--reward-catalog" => {
                if reward_catalog.is_some() {return Err("Choose one reward catalog".into());}
                reward_catalog=Some(PathBuf::from(args.next().ok_or("Missing reward catalog")?));
            }
            "--item-catalog" => {
                if item_catalog.is_some() {return Err("Choose one item catalog".into());}
                item_catalog=Some(PathBuf::from(args.next().ok_or("Missing item catalog")?));
            }
            "--population-config" => {
                population_config=Some(PathBuf::from(args.next().ok_or("Missing population configuration")?));targeted=true;
            }
            "--creature-profile" => {
                if patrol_profile.is_some() {return Err("Choose one creature profile".into());}
                patrol_profile=Some(PathBuf::from(args.next().ok_or("Missing creature profile")?));targeted=true;
            }
            "--navigation" => {
                if navigation.is_some() {return Err("Choose one navigation package".into());}
                navigation=Some(PathBuf::from(args.next().ok_or("Missing navigation package")?));
            }
            "--targeting" => targeted=true,
            "--status-catalog" => {
                if status_catalog.is_some() {return Err("Choose one status catalog".into());}
                status_catalog=Some(PathBuf::from(args.next().ok_or("Missing status catalog")?));
            }
            "--character-stats" => {
                if character_stats.is_some() {return Err("Choose one character stats profile".into());}
                character_stats=Some(PathBuf::from(args.next().ok_or("Missing character stats profile")?));
            }
            "--combat-catalog" => {
                if combat_catalog.is_some() {return Err("Choose one combat catalog".into());}
                combat_catalog=Some(PathBuf::from(args.next().ok_or("Missing combat catalog")?));
                targeted=true;
            }
            "--dev-tour" => {dev_tour=true;}
            "--authored-world" => { if world_selected {return Err("Choose one world".into());} world_selected=true; graybox=true;
                milestone("terrain_start");
                terrain_source=theia_network::procedural::Source::Authored(std::sync::Arc::new(theia_network::authored_world::Store::open(&PathBuf::from(args.next().ok_or("Missing authored world directory")?))?));
                milestone("terrain_collision"); }
            "--saved-terrain" => { if world_selected {return Err("Choose one world".into());} world_selected=true; graybox=true;
                terrain_source=theia_network::procedural::Source::Saved(std::sync::Arc::new(theia_network::saved_terrain::Store::open(&PathBuf::from(args.next().ok_or("Missing saved terrain directory")?))?)); }
            "--graybox-world" => { if world_selected {return Err("Choose one world".into());} world_selected=true; graybox=true; }
            "--dev-speed" => {dev_speed=args.next().ok_or("Missing developer speed")?.parse()?;}
            "--dev-spawn" => {explicit_dev_spawn=true;let values:Vec<f64>=args.next().ok_or("Missing developer spawn")?.split(',').map(str::parse).collect::<std::result::Result<_,_>>()?;dev_spawn=values.try_into().map_err(|_|"Expected x,z")?;}
            "--chunk-stream"=>chunk_stream=true,
            "--world-origin" => {
                let xyz: Vec<f64> = args.next().ok_or("Missing world origin")?.split(',').map(str::parse).collect::<std::result::Result<_,_>>()?;
                let xyz: [f64;3] = xyz.try_into().map_err(|_|"World origin must be x,y,z")?;
                origin = Some(theia_core::coordinates::GlobalPosition::new(xyz).ok_or("Invalid global origin")?);
            }
            "--replication-span" => {replication_span = Some(args.next().ok_or("Missing replication span")?.parse()?);}

            "--renet-tickets" => {
                tickets = Some(PathBuf::from(
                    args.next().ok_or("Missing ticket directory")?,
                ));
            }
            "--tick-hz" => {
                let hz: u32 = args.next().ok_or("Missing tick rate")?.parse()?;
                let rate = theia_core::time::TickRate::from_hz(hz)
                    .ok_or("Tick rate must be 20, 30 or 60")?;
                if !world.set_tick_rate(rate) {
                    return Err("Cannot change active tick rate".into());
                }
            }
            "--chunk-world" => {
                if world_selected { return Err("Choose one world descriptor".into()); }
                world_selected = true;
                let rate = world.tick_rate();
                let directory = PathBuf::from(args.next().ok_or("Missing chunk directory")?);
                let config = theia_network::chunk_world::Config::load(&directory)?;
                world = theia_network::simulation::World::with_chunk_config(&config)?;
                assert!(world.set_tick_rate(rate));
                println!("chunk_world_startup resident={} spawns={}", config.initial().len(), config.spawns().len());
            }
            "--terrain-world" => {
                if world_selected { return Err("Choose one world descriptor".into()); }
                world_selected = true;
                let rate = world.tick_rate();
                let directory = PathBuf::from(args.next().ok_or("Missing terrain directory")?);
                let terrain =
                    theia_network::terrain::Terrain::load(&directory.join("terrain.json"))?;
                if !terrain.has_spawns() { return Err("World requires an explicit validated spawn; chunk-only packages cannot host sessions".into()); }
                world = theia_network::simulation::World::with_terrain(terrain);
                assert!(world.set_tick_rate(rate));
            }
            _ => return Err("Expected --terrain-world or --chunk-world <directory>, --tick-hz <20|30|60> or --renet-tickets <fresh-directory>".into()),
        }
    }
    // Cargo can unify features from another package. An expanded-capacity
    // binary must never serve account sessions or bind a public interface.
    if theia_network::wire::MAX_PLAYERS > 8
        && (!cfg!(feature = "r17l-stress")
            || !bind.ip().is_loopback()
            || dev_persistence
            || dev_relays.is_some()
            || if account_login {
                std::env::var_os("R17L_LOAD").is_none()
            } else {
                tickets.is_none()
            })
    {
        return Err("Stress builds require loopback tickets or offline simulation".into());
    }
    if test_players.is_some()
        && (tickets.is_none()
            || account_login
            || dev_persistence
            || chunk_stream
            || !bind.ip().is_loopback()
            || !graybox
            || !predicted
            || !classic
            || dev_tour
            || dev_speed != 1.)
    {
        return Err("Test players require local-ticket Classic prediction at normal speed, without accounts, persistence or streaming overrides".into());
    }
    if quest_item_rewards.is_some()
        && (!journal_mode || quest_catalog.is_none() || item_catalog.is_none())
    {
        return Err("Fixed quest rewards require journal, quest and item catalogues".into());
    }
    if preparation.is_some() && (!account_login || population_config.is_none()) {
        return Err("Offline preparation requires an account population".into());
    }
    if status_catalog.is_some() && (character_stats.is_none() || combat_catalog.is_none()) {
        return Err("Statuses require combat and character stats".into());
    }
    if creature_retaliation.is_some() != player_respawn.is_some() {
        return Err("Retaliation and player respawn profiles must be selected together".into());
    }
    if creature_retaliation.is_some()
        && (!predicted
            || (patrol_profile.is_none() && population_config.is_none())
            || character_stats.is_none()
            || combat_catalog.is_none())
    {
        return Err("Player life requires predicted creature combat and character stats".into());
    }
    if patrol_profile.is_some() != navigation.is_some() {
        return Err("Creature profile and navigation package must be selected together".into());
    }
    if patrol_profile.is_some() && (combat_catalog.is_none() || !predicted || !graybox) {
        return Err("Creature patrol requires predicted graybox combat".into());
    }
    if character_stats.is_some() && combat_catalog.is_none() {
        return Err("Character stats require combat".into());
    }
    if let theia_network::procedural::Source::Authored(store) = &terrain_source {
        if explicit_dev_spawn {
            return Err(
                "Authored worlds use the saved player spawn; edit the zone instead of --dev-spawn"
                    .into(),
            );
        }
        let [x, _, z] = store
            .spawn(0)
            .ok_or("Authored world has no player spawn")?
            .metres();
        dev_spawn = [x, z];
    }
    if graybox {
        if (tickets.is_none() && !account_login) || origin.is_some() || replication_span.is_some() {
            return Err("Graybox requires Renet and manages its own frames".into());
        }
        let rate = world.tick_rate();
        world = theia_network::simulation::World::with_terrain_source(
            dev_spawn,
            dev_speed,
            terrain_source,
        )?;
        world.set_tick_rate(rate);
        world.dev_tour = dev_tour;
    } else if dev_tour || dev_speed != 1. || dev_spawn != [8000., 8000.] {
        return Err("Developer travel requires --graybox-world".into());
    }
    milestone("world");
    if predicted {
        world.enable_prediction()?;
    }
    if classic {
        if tickets.is_none() && !account_login {
            return Err("Classic controls require secure Renet admission".into());
        }
        world.enable_classic()?;
    }
    if let Some(area) = chat_area {
        if !account_login || !classic {
            return Err("Chat requires Classic account admission".into());
        }
        world.enable_local_chat(area)?;
    }
    if parties {
        if !account_login || !classic {
            return Err("Parties require Classic account admission".into());
        }
        world.enable_parties()?;
    }
    if targeted {
        if !graybox || (tickets.is_none() && !account_login) {
            return Err("Targeting requires a graybox world and secure Renet".into());
        }
        if let Some(path) = population_config {
            let source = &world
                .procedural()
                .ok_or("Population requires authored terrain")?
                .source;
            milestone("population_start");
            let loaded = field_routes::load(&path, source)?;
            milestone("population_loaded");
            if loaded.definition().aggro().is_some()
                && (creature_retaliation.is_none() || player_respawn.is_none())
            {
                return Err(
                    "Aggressive population requires player-life and retaliation profiles".into(),
                );
            }
            follow_destinations = loaded.destinations().to_vec();
            follow_navigation = Some(loaded.navigation().clone());
            let pursuit_worker = loaded.pursuit_worker()?;
            respawn_ms = loaded.respawn_ms();
            population_bytes = Some(loaded.creature_bytes().to_vec());
            let (prepared, binding) = loaded.into_parts();
            let targets = if let Some(worker) = pursuit_worker {
                world.enable_navigating_population(prepared, binding, worker)?
            } else {
                world.enable_defined_population(prepared, binding)?
            };
            milestone("actors");
            println!(
                "development_population count={} respawn_ms={respawn_ms}",
                targets.len()
            );
        } else {
            let target = if let Some(path) = patrol_profile {
                use std::io::Read;
                use theia_network::simulation::creatures;
                let mut bytes = Vec::new();
                std::fs::File::open(path)?
                    .take(creatures::MAX_PROFILE_BYTES as u64 + 1)
                    .read_to_end(&mut bytes)?;
                let profile = creatures::Profile::from_json(&bytes)?;
                if profile.aggro().is_some() && creature_retaliation.is_none() {
                    return Err(
                        "Creature pursuit requires player life and retaliation profiles".into(),
                    );
                }
                let source = world
                    .procedural()
                    .ok_or("Creature patrol requires terrain")?
                    .source
                    .clone();
                let navigation = theia_network::navigation::Store::open(
                    &navigation.unwrap(),
                    source.identity(),
                )?;
                follow_navigation = Some(navigation.clone());
                println!("development_creature profile={}", profile.id().as_str());
                let target = world.enable_patrol(creatures::Prepared::load(
                    profile,
                    &navigation,
                    &source,
                )?)?;
                patrol_bytes = Some(bytes);
                target
            } else {
                let x = if dev_spawn[0] + 8. <= 15999. {
                    dev_spawn[0] + 8.
                } else {
                    dev_spawn[0] - 8.
                };
                world.spawn_development_target([x, dev_spawn[1]])?
            };
            println!("development_target id={}", target.entity.value());
        }
    }
    if let Some(path) = combat_catalog {
        use std::io::Read;
        use theia_network::simulation::combat::DEVELOPMENT_HEALTH;
        let mut bytes = Vec::new();
        std::fs::File::open(path)?
            .take(theia_core::abilities::MAX_CATALOG_BYTES as u64 + 1)
            .read_to_end(&mut bytes)?;
        combat_bytes = Some(bytes.clone());
        if let Some(path) = character_stats {
            let mut stats = Vec::new();
            std::fs::File::open(path)?
                .take(theia_core::resources::MAX_PROFILE_BYTES as u64 + 1)
                .read_to_end(&mut stats)?;
            if let Some(path) = status_catalog {
                let mut statuses = Vec::new();
                std::fs::File::open(path)?
                    .take(theia_core::statuses::MAX_CATALOG_BYTES as u64 + 1)
                    .read_to_end(&mut statuses)?;
                world.enable_status_combat(
                    &bytes,
                    DEVELOPMENT_HEALTH,
                    respawn_ms,
                    &stats,
                    &statuses,
                )?;
            } else {
                world.enable_resource_combat(&bytes, DEVELOPMENT_HEALTH, respawn_ms, &stats)?;
            }
            player_stats_bytes = Some(stats);
        } else {
            world.enable_combat(&bytes, DEVELOPMENT_HEALTH, respawn_ms)?;
        }
        println!(
            "development_combat abilities={}",
            world.combat_catalog().unwrap().abilities().len()
        );
    }
    if let (Some(policy_path), Some(respawn_path)) = (creature_retaliation, player_respawn) {
        use std::io::Read;
        let mut policy = Vec::new();
        std::fs::File::open(policy_path)?
            .take(theia_core::retaliation::MAX_PROFILE_BYTES as u64 + 1)
            .read_to_end(&mut policy)?;
        let mut respawn = Vec::new();
        std::fs::File::open(respawn_path)?
            .take(theia_core::player_life::MAX_PROFILE_BYTES as u64 + 1)
            .read_to_end(&mut respawn)?;
        let profile = std::sync::Arc::new(theia_network::player_life_wire::Profile::from_json(
            player_stats_bytes
                .as_deref()
                .ok_or("Missing player life stats")?,
            patrol_bytes
                .as_deref()
                .or(population_bytes.as_deref())
                .ok_or("Missing player life creature")?,
            &policy,
            &respawn,
        )?);
        if population_bytes.is_some() {
            world.enable_population_player_life(profile)?;
        } else {
            world.enable_player_life(profile)?;
        }
        println!("development_player_life enabled=true transient=true");
    }
    if let Some(path) = melee_weapons {
        use std::io::Read;
        if !classic || !account_login {
            return Err("Melee requires classic account-backed combat".into());
        }
        let mut weapons = Vec::new();
        std::fs::File::open(path)?
            .take(theia_core::melee::MAX_PROFILE_BYTES as u64 + 1)
            .read_to_end(&mut weapons)?;
        let mut items = Vec::new();
        std::fs::File::open(item_catalog.as_ref().ok_or("Melee requires items")?)?
            .take(theia_core::inventory::MAX_CATALOG_BYTES as u64 + 1)
            .read_to_end(&mut items)?;
        world.enable_autoattack(&weapons, &items)?;
        println!("development_melee enabled=true");
    }
    if physical_definitions.is_some() != physical_stats.is_some() {
        return Err("Physical definitions and stats must be selected together".into());
    }
    if let (Some(definitions_path), Some(stats_path)) = (physical_definitions, physical_stats) {
        use std::io::Read;
        if !classic || !account_login {
            return Err("Physical damage requires classic account-backed combat".into());
        }
        let mut definitions = Vec::new();
        std::fs::File::open(definitions_path)?
            .take(theia_core::damage::catalog::MAX_PROFILE_BYTES as u64 + 1)
            .read_to_end(&mut definitions)?;
        let mut stats = Vec::new();
        std::fs::File::open(stats_path)?
            .take(theia_core::damage::stats::MAX_PROFILE_BYTES as u64 + 1)
            .read_to_end(&mut stats)?;
        let mut items = Vec::new();
        std::fs::File::open(
            item_catalog
                .as_ref()
                .ok_or("Physical damage requires items")?,
        )?
        .take(theia_core::inventory::MAX_CATALOG_BYTES as u64 + 1)
        .read_to_end(&mut items)?;
        world.enable_physical_damage(&definitions, &stats, &items)?;
        println!("development_physical_damage enabled=true policy=normal_reference_v1");
    }
    if let Some(path) = white_melee {
        use std::io::Read;
        let mut bytes = Vec::new();
        std::fs::File::open(path)?
            .take(theia_network::simulation::combat::white_melee::MAX_PROFILE_BYTES as u64 + 1)
            .read_to_end(&mut bytes)?;
        world.enable_white_melee(&bytes)?;
        println!("development_white_melee enabled=true policy=white_physical_reference_v2");
    }
    if ability_starting.is_some() != ability_damage.is_some() {
        return Err("Ability starting and damage policy must be selected together".into());
    }
    if let (Some(starting), Some(policy)) = (ability_starting, ability_damage) {
        use std::io::Read;
        let mut starting_bytes = Vec::new();
        let mut policy_bytes = Vec::new();
        std::fs::File::open(starting)?
            .take(theia_core::damage::ability_starting::catalog::MAX_PROFILE_BYTES as u64 + 1)
            .read_to_end(&mut starting_bytes)?;
        std::fs::File::open(policy)?
            .take(theia_network::simulation::combat::ability_damage::MAX_PROFILE_BYTES as u64 + 1)
            .read_to_end(&mut policy_bytes)?;
        world.enable_ability_damage(
            &starting_bytes,
            &policy_bytes,
            combat_bytes
                .as_deref()
                .ok_or("Ability damage requires active abilities")?,
        )?;
        println!(
            "development_ability_damage enabled=true policy=ability_damage_reference_fixture_v2"
        );
    }
    if let Some(path) = combat_membership {
        use std::io::Read;
        let mut bytes = Vec::new();
        std::fs::File::open(path)?
            .take(theia_core::combat_membership::MAX_PROFILE_BYTES as u64 + 1)
            .read_to_end(&mut bytes)?;
        world.enable_combat_membership(&bytes)?;
        println!("development_combat_membership enabled=true policy=combat_membership_fixture_v1");
    }
    if let Some(path) = creature_credit {
        use std::io::Read;
        let mut bytes = Vec::new();
        std::fs::File::open(path)?
            .take(theia_core::creature_credit::MAX_PROFILE_BYTES as u64 + 1)
            .read_to_end(&mut bytes)?;
        let profile = theia_core::creature_credit::Profile::from_json(&bytes)?;
        if profile.recipient() != Some(theia_core::creature_credit::RecipientPolicy::SoloTagOwner) {
            return Err("Normal credit requires explicit solo tag-owner recipient policy".into());
        }
        world.enable_creature_credit(&bytes)?;
        println!("development_creature_credit enabled=true policy=solo_tag_credit_fixture_v1");
    }
    if let Some(path) = creature_reset {
        use std::io::Read;
        let mut bytes = Vec::new();
        std::fs::File::open(path)?
            .take(theia_network::simulation::combat::reset::MAX_PROFILE_BYTES as u64 + 1)
            .read_to_end(&mut bytes)?;
        world.enable_creature_reset(&bytes)?;
        println!("development_creature_reset enabled=true policy=creature_return_reset_fixture_v1");
    }
    if let Some(path) = creature_threat {
        use std::io::Read;
        let mut bytes = Vec::new();
        std::fs::File::open(path)?
            .take(theia_core::threat::MAX_PROFILE_BYTES as u64 + 1)
            .read_to_end(&mut bytes)?;
        world.enable_creature_threat(&bytes)?;
        println!(
            "development_creature_threat enabled=true policy=classic_damage_threat_empirical_v1"
        );
    }
    if public_creature_attacks {
        if population_bytes.is_some() {
            world.enable_public_population_attacks()?;
            println!("development_public_creature_attacks enabled=true contract=NP02");
        } else {
            world.enable_public_creature_attacks()?;
            println!("development_public_creature_attacks enabled=true contract=NA01");
        }
    }
    if public_avatar_life {
        world.enable_public_avatar_life()?;
        println!("development_public_avatar_life enabled=true contract=AV01");
    }
    if let Some(origin) = origin
        && !world.set_origin(origin)
    {
        return Err("Unsafe world origin".into());
    }
    if let Some(span) = replication_span
        && !world.set_replication_span(span)
    {
        return Err("Replication span must be finite, 1..1024 m".into());
    }
    if world.chunks().is_some() && tickets.is_none() {
        return Err("Chunk worlds require the Renet readiness transport".into());
    }
    if chunk_stream && (world.chunks().is_none() || tickets.is_none()) {
        return Err("--chunk-stream requires --chunk-world and Renet".into());
    }
    if dev_relays.is_some() && tickets.is_none() && !account_login {
        return Err("Loopback relay qualification requires Renet tickets".into());
    }
    if progression_catalog.is_some()
        && (!account_login
            || (world.patrol_snapshot().is_none() && population_bytes.is_none())
            || !world.combat_enabled())
    {
        return Err("Progression requires account login and authoritative creature combat".into());
    }
    if quest_loot && (!quest_items || !creature_loot || reward_catalog.is_none()) {
        return Err("Quest loot requires item journal, creature loot and rewards".into());
    }
    if quest_items && (!journal_mode || quest_catalog.is_none() || item_catalog.is_none()) {
        return Err("Quest items require journal mode, quest and item catalogues".into());
    }
    if document_catalog.is_some()
        && (!journal_mode || quest_catalog.is_none() || item_catalog.is_none())
    {
        return Err("Documents require journal, quest and item catalogues".into());
    }
    if quest_areas.is_some() && (!journal_mode || quest_catalog.is_none()) {
        return Err("Quest areas require expanded journal mode and a catalogue".into());
    }
    if journal_mode && (explicit_quest || quest_turn_in_xp.is_some()) {
        return Err(
            "Journal mode excludes legacy quest modes and external completion recipes".into(),
        );
    }
    if journal_mode
        && (quest_catalog.is_none() || dialogue_catalog.is_none() || !account_login || !predicted)
    {
        return Err("Journal requires catalog, dialogue and predicted account login".into());
    }
    if quest_catalog.is_some() && progression_catalog.is_none() {
        return Err("Quest objectives require progression".into());
    }
    if quest_turn_in_xp.is_some() && !explicit_quest {
        return Err("Completion XP requires explicit quest mode".into());
    }
    if explicit_quest
        && (quest_catalog.is_none() || dialogue_catalog.is_none() || !account_login || !predicted)
    {
        return Err(
            "Explicit quests require quest catalog, guide dialogue and predicted account login"
                .into(),
        );
    }
    // Validate world options before opening an endpoint.
    milestone("contacts_start");
    match (dialogue_catalog, guide_position) {
        (Some(path), Some(placement)) if graybox && (account_login || tickets.is_some()) => {
            use std::io::Read;
            let mut bytes = Vec::new();
            std::fs::File::open(path)?
                .take(theia_core::dialogue::catalog::MAX_CATALOG_BYTES as u64 + 1)
                .read_to_end(&mut bytes)?;
            let profile =
                std::sync::Arc::new(theia_network::dialogue::Profile::from_content(&bytes)?);
            let placements = profile.placements(
                &placement,
                &world
                    .procedural()
                    .ok_or("Guide requires prepared world")?
                    .source,
            )?;
            let contacts =
                theia_server::development::prepare_contacts(&mut world, profile, placements)
                    .await?;
            for contact in contacts {
                let guide = contact.guide;
                println!(
                    "guide_ready epoch={} entity={} position={:?}",
                    guide.key.epoch.value(),
                    guide.key.entity.value(),
                    guide.position.metres()
                );
            }
        }
        (None, None) => {}
        _ => {
            return Err(
                "Dialogue requires secure graybox, catalog and explicit guide position".into(),
            );
        }
    }
    milestone("contacts");
    let account_issuer = (account_login && preparation.is_none())
        .then(|| std::env::var("THEIA_OIDC_ISSUER"))
        .transpose()
        .map_err(|_| "Account login requires THEIA_OIDC_ISSUER")?;
    if !bind.ip().is_loopback()
        && !account_issuer
            .as_deref()
            .is_some_and(|issuer| issuer.starts_with("https://"))
    {
        return Err("Non-loopback game binding requires hosted account admission".into());
    }
    if creature_loot && reward_catalog.is_none() {
        return Err("Creature loot requires a reward catalog".into());
    }
    if reward_catalog.is_some()
        && (!account_login
            || item_catalog.is_none()
            || (world.patrol_snapshot().is_none() && population_bytes.is_none())
            || !world.combat_enabled())
    {
        return Err(
            "Rewards require account login, items and authoritative creature combat".into(),
        );
    }
    if item_catalog.is_some() && !account_login {
        return Err("Persistent inventory requires account login".into());
    }
    if !account_login && let Some(catalog) = world.combat_catalog() {
        catalog.validate_equipment(None)?;
    }
    if account_login {
        let mut wire_items = None;
        let inventory = if let Some(path) = item_catalog {
            use std::io::Read;
            let mut bytes = Vec::new();
            std::fs::File::open(path)?
                .take(theia_core::inventory::MAX_CATALOG_BYTES as u64 + 1)
                .read_to_end(&mut bytes)?;
            wire_items = Some(theia_network::renet_runtime::inventory::Profile::from_json(
                &bytes,
            )?);
            Some(theia_persistence::InventoryCatalog::from_json(&bytes)?)
        } else {
            None
        };
        let documents = if let Some(path) = document_catalog {
            use std::io::Read;
            let mut bytes = Vec::new();
            std::fs::File::open(path)?
                .take(theia_core::documents::MAX_CATALOG_BYTES as u64 + 1)
                .read_to_end(&mut bytes)?;
            wire_items = Some(
                wire_items
                    .take()
                    .ok_or("Documents require wire inventory")?
                    .with_documents(&bytes)?,
            );
            Some(theia_persistence::DocumentCatalog::from_json(
                &bytes,
                inventory.as_ref().ok_or("Documents require inventory")?,
            )?)
        } else {
            None
        };
        if let Some(catalog) = world.combat_catalog() {
            catalog.validate_equipment(wire_items.as_ref().map(|p| p.catalog()))?;
        }
        let vendor = if let Some(path) = vendor_catalog.take() {
            use std::io::Read;
            let mut bytes = Vec::new();
            std::fs::File::open(path)?
                .take(theia_core::vendors::MAX_CATALOG_BYTES as u64 + 1)
                .read_to_end(&mut bytes)?;
            let profile = theia_persistence::VendorCatalog::from_json(
                &bytes,
                inventory.as_ref().ok_or("Vendor requires items")?,
            )?;
            world.enable_vendor(std::sync::Arc::new(
                theia_network::vendor_wire::Profile::from_json(
                    &bytes,
                    wire_items.as_ref().ok_or("Vendor requires item profile")?,
                )?,
            ))?;
            Some(profile)
        } else {
            None
        };
        let mut quest_loot_bytes = None;
        let mut rewards = if let Some(path) = reward_catalog {
            use std::io::Read;
            let mut bytes = Vec::new();
            std::fs::File::open(path)?
                .take(theia_core::rewards::MAX_CATALOG_BYTES as u64 + 1)
                .read_to_end(&mut bytes)?;
            let inventory = inventory.as_ref().ok_or("Rewards require items")?;
            if quest_loot {
                quest_loot_bytes = Some(bytes);
                None
            } else {
                let profile = theia_persistence::RewardCatalog::from_json(&bytes, inventory)?;
                let wire = wire_items.as_ref().ok_or("Reward wire items missing")?;
                if creature_loot {
                    world.enable_creature_loot(std::sync::Arc::new(
                        theia_network::reward_wire::Profile::from_json_with_creature_loot(
                            &bytes, wire,
                        )?,
                    ))?;
                } else {
                    world.enable_rewards(std::sync::Arc::new(
                        theia_network::reward_wire::Profile::from_json(&bytes, wire)?,
                    ))?;
                }
                Some(profile)
            }
        } else {
            None
        };
        let mut journal_progression = None;
        let progression = if let Some(path) = progression_catalog {
            use std::io::Read;
            let mut bytes = Vec::new();
            std::fs::File::open(path)?
                .take(theia_core::progression::MAX_PROFILE_BYTES as u64 + 1)
                .read_to_end(&mut bytes)?;
            let profile = theia_persistence::ProgressionCatalog::from_json(&bytes)?;
            let wire =
                std::sync::Arc::new(theia_network::progression_wire::Profile::from_json(&bytes)?);
            if journal_mode {
                journal_progression = Some(wire);
            } else {
                world.enable_progression(wire)?;
            }
            Some(profile)
        } else {
            None
        };
        let (quest, quest_lifecycle, quest_journal) = if let Some(path) = quest_catalog {
            use std::io::Read;
            let mut bytes = Vec::new();
            std::fs::File::open(path)?
                .take(
                    if journal_mode {
                        theia_core::quests::catalog::MAX_CATALOG_BYTES
                    } else {
                        theia_core::quests::MAX_PROFILE_BYTES
                    } as u64
                        + 1,
                )
                .read_to_end(&mut bytes)?;
            if journal_mode {
                let xp = progression.as_ref().ok_or("Journal requires progression")?;
                let wire_xp = journal_progression
                    .take()
                    .ok_or("Journal requires world XP policy")?;
                let areas = if let Some(path) = &quest_areas {
                    let mut bytes = Vec::new();
                    std::fs::File::open(path)?
                        .take(theia_core::quests::areas::MAX_CATALOG_BYTES as u64 + 1)
                        .read_to_end(&mut bytes)?;
                    Some(bytes)
                } else {
                    None
                };
                let (mut profile, mut wire) = if let Some(documents) = &documents {
                    (
                        theia_persistence::QuestJournalCatalog::from_json_with_documents(
                            &bytes,
                            areas.as_deref(),
                            xp,
                            documents,
                        )?,
                        theia_network::quest_journal::Profile::from_json_with_documents(
                            &bytes,
                            areas.as_deref(),
                            &wire_xp,
                            wire_items
                                .as_ref()
                                .and_then(|i| i.documents())
                                .ok_or("Document wire profile missing")?,
                        )?,
                    )
                } else if let Some(areas) = &areas {
                    (
                        theia_persistence::QuestJournalCatalog::from_json_with_areas(
                            &bytes, areas, xp,
                        )?,
                        theia_network::quest_journal::Profile::from_json_with_areas(
                            &bytes, areas, &wire_xp,
                        )?,
                    )
                } else {
                    (
                        theia_persistence::QuestJournalCatalog::from_json(&bytes, xp)?,
                        theia_network::quest_journal::Profile::from_json(&bytes, &wire_xp)?,
                    )
                };
                if quest_items && documents.is_none() {
                    profile = profile.with_inventory(
                        inventory.as_ref().ok_or("Quest items require inventory")?,
                    )?;
                    wire = wire.with_inventory(
                        wire_items
                            .as_ref()
                            .ok_or("Quest items require wire inventory")?,
                    )?;
                }
                if let Some(path) = &quest_item_rewards {
                    let mut raw = Vec::new();
                    std::fs::File::open(path)?
                        .take(theia_core::quests::item_rewards::MAX_CATALOG_BYTES as u64 + 1)
                        .read_to_end(&mut raw)?;
                    profile = profile.with_item_rewards(
                        &raw,
                        inventory
                            .as_ref()
                            .ok_or("Fixed rewards require inventory")?,
                    )?;
                    wire = wire.with_item_rewards(
                        &raw,
                        wire_items
                            .as_ref()
                            .ok_or("Fixed rewards require wire inventory")?,
                    )?;
                }
                if wire.catalog().quests().any(|q| {
                    q.stages()
                        .any(|s| s.objectives().iter().any(|o| o.follow().is_some()))
                }) {
                    milestone("follow_start");
                    world.prepare_follow_quests(
                        wire.catalog(),
                        follow_navigation
                            .as_ref()
                            .ok_or("Follow quests require installed navigation")?,
                        &follow_destinations,
                    )?;
                    milestone("follow");
                }
                let wire = std::sync::Arc::new(wire);
                if profile.hash() != wire.hash() {
                    return Err("Journal authority/persistence identity mismatch".into());
                }
                if quest_item_rewards.is_some() {
                    world.enable_item_reward_quest_journal(
                        wire,
                        wire_xp,
                        wire_items
                            .as_ref()
                            .ok_or("Fixed rewards require wire inventory")?,
                    )?;
                } else if documents.is_some() {
                    world.enable_document_quest_journal(
                        wire,
                        wire_xp,
                        wire_items
                            .as_ref()
                            .ok_or("Documents require wire inventory")?,
                    )?;
                } else if quest_items {
                    world.enable_item_quest_journal(
                        wire,
                        wire_xp,
                        wire_items
                            .as_ref()
                            .ok_or("Quest items require wire inventory")?,
                    )?;
                } else {
                    world.enable_quest_journal(wire, wire_xp)?;
                }
                (None, None, Some(profile))
            } else if explicit_quest {
                let recipe = if let Some(path) = &quest_turn_in_xp {
                    let mut recipe = Vec::new();
                    std::fs::File::open(path)?
                        .take(theia_core::quests::turn_in_xp::MAX_PROFILE_BYTES as u64 + 1)
                        .read_to_end(&mut recipe)?;
                    Some(recipe)
                } else {
                    None
                };
                let (profile, wire) = if let Some(recipe) = recipe {
                    (
                        theia_persistence::QuestLifecycleCatalog::from_json_with_turn_in_xp(
                            &bytes,
                            &recipe,
                            progression
                                .as_ref()
                                .ok_or("Completion XP requires progression")?,
                        )?,
                        theia_network::quest_lifecycle_wire::Profile::from_json_with_turn_in_xp(
                            &bytes,
                            &recipe,
                            world
                                .progression_profile()
                                .ok_or("Completion XP requires world progression")?,
                        )?,
                    )
                } else {
                    (
                        theia_persistence::QuestLifecycleCatalog::from_json(&bytes)?,
                        theia_network::quest_lifecycle_wire::Profile::from_json(&bytes)?,
                    )
                };
                world.enable_quest_lifecycle(std::sync::Arc::new(wire))?;
                (None, Some(profile), None)
            } else {
                let profile = theia_persistence::QuestCatalog::from_json(&bytes)?;
                world.enable_quest(std::sync::Arc::new(
                    theia_network::quest_wire::Profile::from_json(&bytes)?,
                ))?;
                (Some(profile), None, None)
            }
        } else {
            (None, None, None)
        };
        if let Some(bytes) = quest_loot_bytes {
            let items = inventory.as_ref().ok_or("Quest loot requires items")?;
            let journal = quest_journal
                .as_ref()
                .ok_or("Quest loot requires bound journal")?;
            let profile = theia_persistence::RewardCatalog::from_json_with_quest_journal(
                &bytes, items, journal,
            )?;
            let wire = theia_network::reward_wire::Profile::from_json_with_quest_journal(
                &bytes,
                wire_items
                    .as_ref()
                    .ok_or("Quest loot requires wire items")?,
                world
                    .quest_journal_profile()
                    .ok_or("Quest loot requires installed journal")?,
            )?;
            if profile.hash() != wire.hash() {
                return Err("Quest loot authority/persistence mismatch".into());
            }
            world.enable_quest_loot(std::sync::Arc::new(wire))?;
            rewards = Some(profile);
        }
        if tickets.is_some() || dev_persistence || chunk_stream || !graybox || !predicted {
            return Err("Account login requires bound predicted terrain and excludes development ticket/persistence overrides".into());
        }
        milestone("registries");
        if std::env::var_os("THEIA_STARTUP_PINS").is_some() {
            let expected = std::env::var("THEIA_STARTUP_WORLD")?;
            if world.identity() != field_routes::parse_pin(&expected)? {
                return Err("Prepared world differs from release identity".into());
            }
        }
        if startup::finish(preparation)? {
            println!("startup_prepared world={:?}", world.identity());
            return Ok(());
        }
        #[cfg(feature = "r17l-stress")]
        if std::env::var_os("R17L_LOAD").is_some() {
            return r17l_stress::run(&mut world);
        }
        let realm = theia_persistence::RealmId::parse(
            &std::env::var("THEIA_DEV_REALM_ID")
                .unwrap_or_else(|_| "74686569-6100-0000-0000-000000000007".into()),
        )
        .ok_or("Invalid account realm UUID")?;
        let url = std::env::var("THEIA_DATABASE_URL")
            .map_err(|_| "Account login requires THEIA_DATABASE_URL")?;
        milestone("persistence_start");
        let store = theia_persistence::Store::connect_loopback(&url, realm).await?;
        milestone("persistence");
        let config = theia_server::accounts::Config {
            session_seconds: std::env::var("THEIA_ACCOUNT_SESSION_SECONDS")
                .ok()
                .map(|value| value.parse::<u64>())
                .transpose()
                .map_err(|_| "Invalid THEIA_ACCOUNT_SESSION_SECONDS")?
                .unwrap_or_else(theia_server::accounts::default_session_seconds),
            listen: std::env::var("THEIA_ACCOUNT_BIND")
                .unwrap_or_else(|_| "127.0.0.1:5050".into())
                .parse()?,
            issuer: account_issuer.ok_or("Account login requires THEIA_OIDC_ISSUER")?,
            client_id: std::env::var("THEIA_OIDC_CLIENT_ID")
                .map_err(|_| "Account login requires THEIA_OIDC_CLIENT_ID")?,
            website_client_id: std::env::var("THEIA_WEBSITE_COGNITO_CLIENT_ID").ok(),
        };
        let socket = std::net::UdpSocket::bind(bind)?;
        let addresses = if config.hosted() {
            if dev_relays.is_some() {
                return Err("Hosted account admission excludes development relays".into());
            }
            vec![
                std::env::var("THEIA_HOSTED_GAME_ADDRESS")
                    .map_err(|_| "Hosted account login requires THEIA_HOSTED_GAME_ADDRESS")?
                    .parse()?,
            ]
        } else {
            dev_relays.unwrap_or_else(|| vec![socket.local_addr().unwrap()])
        };
        let (stop, shutdown) = tokio::sync::watch::channel(false);
        tokio::spawn(async move {
            let _ = tokio::signal::ctrl_c().await;
            stop.send_replace(true);
        });
        return theia_server::authenticated::run_with_profiles(
            world,
            socket,
            addresses,
            store,
            config,
            shutdown,
            theia_server::authenticated::GameplayProfiles {
                developer_speed_file: std::env::var_os(theia_network::development::ENV)
                    .map(PathBuf::from),
                quest_journal,
                quest_lifecycle,
                inventory,
                rewards,
                progression,
                quest,
                vendor,
            },
        )
        .await;
    }
    if vendor_catalog.is_some() {
        return Err("Vendor requires account login".into());
    }
    let persistent = if dev_persistence {
        if tickets.is_none() || !graybox || !predicted || chunk_stream {
            return Err("Development persistence requires saved terrain, predicted Renet and no chunk-stream override".into());
        }
        Some(persistence::prepare(&mut world).await?)
    } else {
        None
    };
    let test_players = if let Some(path) = test_players {
        use std::io::Read;
        use theia_network::renet_runtime::test_players::{MAX_BYTES, Plan};
        let mut bytes = Vec::new();
        std::fs::File::open(path)?
            .take(MAX_BYTES as u64 + 1)
            .read_to_end(&mut bytes)?;
        let plan = Plan::from_json(&bytes, &world)?;
        let positions = plan.positions();
        tokio::time::timeout(std::time::Duration::from_secs(15), async {
            loop {
                world.poll_terrain_keeping(&positions)?;
                if positions.iter().all(|p| world.terrain_prepared_for(*p)) {
                    break;
                }
                tokio::time::sleep(std::time::Duration::from_millis(2)).await;
            }
            Ok::<_, Box<dyn std::error::Error + Send + Sync>>(())
        })
        .await
        .map_err(|_| "Test player collision preparation timed out")??;
        Some(plan.prepare(&world)?)
    } else {
        None
    };
    if let Some(directory) = tickets {
        let socket = std::net::UdpSocket::bind(bind)?;
        let address = socket.local_addr()?;
        let transport = if let Some(addresses) = dev_relays {
            theia_network::renet_runtime::issue_local_advertised(socket, &directory, addresses)?
        } else {
            theia_network::renet_runtime::issue_local(socket, &directory)?
        };
        println!("listening={address} local_tickets={}", directory.display());
        let (shutdown, stop) = tokio::sync::watch::channel(false);
        let signal = shutdown.clone();
        tokio::spawn(async move {
            let _ = tokio::signal::ctrl_c().await;
            let _ = signal.send(true);
        });
        if let Some(persistent) = persistent {
            let (bridge, manager) = persistent.into_parts(shutdown);
            let (game, saved) = tokio::join!(
                theia_network::renet_runtime::run_server_with_checkpoints(
                    transport, stop, world, bridge
                ),
                manager
            );
            game?;
            saved?;
            return Ok(());
        }
        if let Some(players) = test_players {
            return theia_network::renet_runtime::run_server_with_test_players(
                transport, stop, world, players,
            )
            .await
            .map(|_| ());
        }
        if let Some(path) = std::env::var_os(theia_network::development::ENV) {
            let path = PathBuf::from(path);
            if !address.ip().is_loopback() || !path.is_absolute() || chunk_stream {
                return Err("Developer speed control requires a local terrain server and absolute control path".into());
            }
            world.enable_development_speed()?;
            let (control, requests) = theia_network::renet_runtime::world_control();
            let watcher = tokio::spawn(theia_network::development::watch(
                path,
                control,
                stop.clone(),
            ));
            let result = theia_network::renet_runtime::run_server_with_world_control(
                transport, stop, world, requests,
            )
            .await;
            watcher.abort();
            let _ = watcher.await;
            return result.map(|_| ());
        }
        return if chunk_stream {
            theia_network::renet_runtime::run_server_streaming(transport, stop, world)
                .await
                .map(|_| ())
        } else {
            theia_network::renet_runtime::run_server(transport, stop, world).await
        };
    }
    let (endpoint, certificate) = tls::server(bind)?;
    if let Some(parent) = cert.parent().filter(|p| !p.as_os_str().is_empty()) {
        std::fs::create_dir_all(parent)?;
    }
    std::fs::write(&cert, certificate)?;
    println!(
        "listening={} public_certificate={}",
        endpoint.local_addr()?,
        cert.display()
    );
    let (shutdown, stop) = tokio::sync::watch::channel(false);
    tokio::spawn(async move {
        let _ = tokio::signal::ctrl_c().await;
        let _ = shutdown.send(true);
    });
    server::run_world(endpoint, stop, world).await
}
