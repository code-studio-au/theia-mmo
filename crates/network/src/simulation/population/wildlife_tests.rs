use super::*;
use crate::{
    authored_world, procedural,
    simulation::combat,
    wire::{ChunkReady, VERSION},
};
use std::{path::Path, sync::Arc, time::Duration};

const STATS: &[u8] =
    include_bytes!("../../../../../content/gameplay/development-character-stats.json");
const ABILITIES: &[u8] =
    include_bytes!("../../../../../content/gameplay/development-classic-abilities.json");
const RETALIATION: &[u8] =
    include_bytes!("../../../../../content/gameplay/development-creature-retaliation.json");
const PLAYER_RESPAWN: &[u8] =
    include_bytes!("../../../../../content/gameplay/development-player-respawn.json");
const STATUSES: &[u8] = include_bytes!("../../../../../content/gameplay/development-statuses.json");
const ITEMS: &[u8] =
    include_bytes!("../../../../../content/gameplay/development-equipment-items.json");

fn fixture(package: &Path) -> World {
    fixture_with_stats(package, STATS)
}

fn fixture_with_stats(package: &Path, stats: &[u8]) -> World {
    let store = Arc::new(authored_world::Store::open(&package.join("world")).unwrap());
    let [x, _, z] = store.spawn(0).unwrap().metres();
    let source = procedural::Source::Authored(store);
    let loaded = configuration::Loaded::open(&package.join("population.json"), &source).unwrap();
    assert!(loaded.wildlife_spawns().count() > 1);
    let mut world = World::with_terrain_source([x, z], 1., source).unwrap();
    world.enable_prediction().unwrap();
    world.enable_classic().unwrap();
    let life = crate::player_life_wire::Profile::from_json(
        stats,
        loaded.creature_bytes(),
        RETALIATION,
        PLAYER_RESPAWN,
    )
    .unwrap();
    let respawn = loaded.respawn_ms();
    let worker = loaded.pursuit_worker().unwrap().unwrap();
    let (prepared, binding) = loaded.into_parts();
    world
        .enable_navigating_population(prepared, binding, worker)
        .unwrap();
    world
        .enable_status_combat(ABILITIES, 100, respawn, stats, STATUSES)
        .unwrap();
    world.enable_population_player_life(Arc::new(life)).unwrap();
    world.enable_public_population_attacks().unwrap();
    world
}

#[test]
#[ignore = "requires THEIA_COVENANT_PACKAGE with the authored Covenant export"]
fn covenant_rank_controls_passive_aggro_and_uses_committed_player_level() {
    let root = std::path::PathBuf::from(std::env::var_os("THEIA_COVENANT_PACKAGE").unwrap());
    let stats = std::fs::read(root.join("world/gameplay/stats.json")).unwrap();
    let stats_profile = theia_core::resources::Profile::from_json(&stats).unwrap();
    let mut world = fixture_with_stats(&root, &stats);
    for (kind, expected_aggro) in [(Kind::NeutralWolf, false), (Kind::DangerousWolf, true)] {
        let target = world
            .targets
            .values()
            .find(|target| target.kind == kind)
            .copied()
            .unwrap();
        let [x, _, z] = target.position.metres();
        let patch = world.procedural().unwrap().patch(target.position).unwrap();
        let mut spawn = patch.try_spawn(x, z + 2.).unwrap().metres();
        spawn[1] += f64::from(crate::world::PAWN_Y);
        let chunks = patch.ids.iter().map(|id| [id.x, id.z]).collect();
        let id = world
            .join_restored(GlobalPosition::new(spawn).unwrap())
            .unwrap();
        assert!(world.client_ready(
            id,
            &ChunkReady {
                version: VERSION,
                epoch: world.epoch(),
                sequence: 1,
                chunks
            }
        ));
        let level = kind.authored_level().unwrap();
        world.observe_combat_level(id, level);
        let vitals = world.combat_vitals(id).unwrap();
        assert_eq!(
            vitals.maximum_health(),
            stats_profile.maximum_health() + 22 * u32::from(level - 1)
        );
        assert!(vitals.maximum_health() > kind.maximum_health().unwrap());
        let owner = world.entity_key(id).unwrap();
        let mut attacked = false;
        for _ in 0..150 {
            world.poll_terrain();
            world.step();
            let frame = world.public_population_attack_snapshot().unwrap().unwrap();
            if frame.actors.iter().any(|actor| {
                actor.creature == target.key
                    && actor.windup.is_some_and(|swing| swing.target == owner)
            }) {
                attacked = true;
                break;
            }
            if expected_aggro {
                std::thread::sleep(Duration::from_millis(8));
            }
        }
        assert_eq!(attacked, expected_aggro, "{kind:?}");
        if !expected_aggro {
            assert_eq!(
                world.combat_vitals(id).unwrap().health(),
                vitals.maximum_health()
            );
        }
        world.leave(id);
    }
}

#[test]
#[ignore = "requires the exported wildlife packages in THEIA_WILDLIFE_PACKAGES"]
fn wildlife_player_hit_and_predator_attack_use_normal_death_and_respawn() {
    let paths = std::env::var_os("THEIA_WILDLIFE_PACKAGES").unwrap();
    for path in std::env::split_paths(&paths) {
        let mut world = fixture(&path);
        world
            .join()
            .expect("Qualified playtest spawn for an observer");
        let prey: BTreeMap<_, _> = world
            .targets
            .values()
            .filter(|t| t.kind.wildlife_id().is_some())
            .map(|t| (t.key.entity, (t.kind, t.position)))
            .collect();
        let mut windup = false;
        let mut dead = None;
        let mut respawned = false;
        for _ in 0..2400 {
            world.poll_terrain();
            world.step();
            windup |= world
                .public_population_attack_snapshot()
                .unwrap()
                .unwrap()
                .actors
                .iter()
                .any(|actor| {
                    actor
                        .windup
                        .is_some_and(|attack| prey.contains_key(&attack.target.entity))
                });
            for event in world.combat_events() {
                match *event {
                    combat::Event::Died {
                        target, respawn_at, ..
                    } if prey.contains_key(&target.entity) => {
                        dead.get_or_insert((target, respawn_at));
                    }
                    combat::Event::Respawned {
                        previous,
                        target,
                        position,
                    } if dead.is_some_and(|(before, _)| before == previous) => {
                        assert!(windup);
                        assert_ne!(previous, target);
                        assert_eq!(world.tick, dead.unwrap().1);
                        let (kind, home) = prey[&previous.entity];
                        assert_eq!(position, home);
                        assert_eq!(world.targets[&target.entity.value()].kind, kind);
                        respawned = true;
                    }
                    _ => {}
                }
            }
            if respawned {
                break;
            }
            // Give the real navigation worker time to produce queries before
            // artificially advancing the simulated path deadline.
            if dead.is_none() {
                std::thread::sleep(Duration::from_millis(12));
            }
        }
        assert!(
            windup && dead.is_some(),
            "Predator attack missing in {}: windup={windup}, death={dead:?}, pursuit={:?}",
            path.display(),
            world.creature_pursuit_metrics()
        );
        assert!(respawned, "Wildlife did not respawn in {}", path.display());
        check_player_cast(&path);
        println!(
            "Wolf hunt, original-home respawn and player hit passed in {}",
            path.display()
        );
    }
}

fn check_player_cast(package: &Path) {
    let mut world = fixture(package);
    world
        .enable_autoattack(
            include_bytes!("../../../../../content/gameplay/development-melee-weapons.json"),
            ITEMS,
        )
        .unwrap();
    world
        .enable_physical_damage(
            include_bytes!(
                "../../../../../content/gameplay/development-physical-damage-definitions.json"
            ),
            include_bytes!(
                "../../../../../content/gameplay/development-physical-damage-stats.json"
            ),
            ITEMS,
        )
        .unwrap();
    world
        .enable_white_melee(include_bytes!(
            "../../../../../content/gameplay/development-white-melee.json"
        ))
        .unwrap();
    let mut policy: serde_json::Value = serde_json::from_slice(include_bytes!(
        "../../../../../content/gameplay/development-ability-damage.json"
    ))
    .unwrap();
    policy["abilities"][0]["miss_bp"] = 0.into();
    policy["abilities"][0]["dodge_bp"] = 0.into();
    world
        .enable_ability_damage(
            include_bytes!("../../../../../content/gameplay/development-ability-starting.json"),
            &serde_json::to_vec(&policy).unwrap(),
            ABILITIES,
        )
        .unwrap();
    let target = world
        .targets
        .values()
        .find(|t| t.kind.wildlife_id().is_some())
        .copied()
        .unwrap();
    let [x, _, z] = target.position.metres();
    let patch = world.procedural().unwrap().patch(target.position).unwrap();
    let mut spawn = patch.try_spawn(x, z + 2.).unwrap().metres();
    spawn[1] += f64::from(crate::world::PAWN_Y);
    let ready = patch.ids.iter().map(|id| [id.x, id.z]).collect();
    let id = world
        .join_restored(GlobalPosition::new(spawn).unwrap())
        .unwrap();
    assert!(world.client_ready(
        id,
        &ChunkReady {
            version: VERSION,
            epoch: world.epoch(),
            sequence: 1,
            chunks: ready
        }
    ));
    let health = world
        .combat_snapshot(id)
        .unwrap()
        .targets
        .into_iter()
        .find(|h| h.key == target.key)
        .unwrap();
    assert_eq!(Some(health.current), target.kind.maximum_health());
    world.observe_combat_equipment(
        world.entity_key(id).unwrap(),
        Some((
            crate::terrain::sha256(ITEMS),
            1,
            ContentId::new("theia.dev.training-sword"),
        )),
    );
    let response = world.cast(
        id,
        combat::Request {
            epoch: world.epoch(),
            sequence: 1,
            ability: ContentId::new("theia.dev.sword-slash").unwrap(),
            target: target.key,
        },
    );
    assert!(
        matches!(response.reply.outcome, combat::Outcome::Started { .. }),
        "{:?}",
        response.reply
    );
    for _ in 0..150 {
        world.poll_terrain();
        world.step();
        if world
            .combat_events()
            .iter()
            .any(|e| matches!(e, combat::Event::Died { target: key, .. } if *key == target.key))
        {
            return;
        }
    }
    panic!("Player hit did not kill wildlife in {}", package.display());
}
