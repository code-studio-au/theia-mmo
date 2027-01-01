//! Opt-in qualification of the published regional package. Real World, static
//! collision, path worker, profiles and replication codecs. No account or GPU.
use super::*;
use crate::{
    authored_world, combat_wire, procedural,
    simulation::combat::{self, autoattack},
    targeting_wire,
    wire::{ChunkReady, VERSION},
};
use std::{path::PathBuf, sync::Arc, time::Instant};

#[test]
fn quest_group_follows_exact_camp_lives_and_excludes_field_template_copies() {
    let mut world = World::with_procedural([8000., 8000.], 1.).unwrap();
    world.enable_prediction().unwrap();
    world.enable_classic().unwrap();
    let origin = GlobalPosition::new([8000., 0., 8000.]).unwrap();
    let patch = world.procedural().unwrap().patch(origin).unwrap().clone();
    let mut points = Vec::new();
    for (i, (group, model)) in [
        (93030, "theia.foe.pirate_captain.20.boss"),
        (93031, "theia.foe.pirate_captain.20.boss"),
        (93032, "theia.foe.pirate.16"),
        (93032, "theia.foe.pirate.16"),
        (93033, "theia.foe.pirate.16"),
    ]
    .into_iter()
    .enumerate()
    {
        let kind = Kind::Enemy {
            enemy: crate::targeting::Enemy::from_model(model).unwrap(),
            group,
            neutral: false,
        };
        let feet = GlobalPosition::new([8000. + (i as f64) * 2., 0., 8000.]).unwrap();
        let key = world.spawn_prepared_target(feet).unwrap();
        let position = world.targets[&key.entity.value()].position;
        points.push(position);
        world.population_slots.insert(key.entity.value(), i);
        world.population_motion.push(
            motion::Actor::new(key, position, patch.clone(), vec![])
                .unwrap()
                .with_kind(kind),
        );
    }
    world.field = Some(Field::new(3, &points));
    for (i, expected) in [Some(93030), Some(93031), Some(93032), None, None]
        .into_iter()
        .enumerate()
    {
        let key = world.population_motion[i].key;
        assert_eq!(
            world.quest_kill_group(key).map(|group| group.get()),
            expected
        );
    }
    let installed =
        |id| world.has_quest_creature(&ContentId::new(&format!("theia.foe.group.{id}")).unwrap());
    assert!(installed(93030) && installed(93032));
    assert!(!installed(93033) && !installed(99999));
    let previous = world.population_motion[0].key;
    let next = EntityKey {
        entity: EntityId::new(99999).unwrap(),
        ..previous
    };
    world.population_respawn(previous, next).unwrap();
    assert_eq!(world.quest_kill_group(previous), None);
    assert_eq!(world.quest_kill_group(next).unwrap().get(), 93030);
}

/// Compare the indexed read side against an exhaustive scan without advancing
/// simulation, including health for defeated creatures that remain visible.
fn check_field_view(world: &mut World, actor: u64) {
    let Some(field) = world.field.take() else {
        return;
    };
    let targets = world.targeting_snapshot(actor).unwrap();
    let health = world.combat_snapshot(actor).unwrap();
    world.field = Some(field);
    let combat = world.combat.take().unwrap();
    world.wake_population(&combat);
    world.combat = Some(combat);
    if crate::optimise::enabled(crate::optimise::WINDOW) {
        let field = world.field.as_ref().unwrap();
        // Nearby observers may share a window. Distant observers need distinct ones.
        let expected: std::collections::BTreeSet<_> = world
            .players
            .keys()
            .map(|&id| Field::bounds(world.global_position(id).unwrap()))
            .collect();
        assert!(field.windows.keys().copied().eq(expected.iter().copied()));
        for key in expected {
            assert_eq!(
                field.windows[&key].slots,
                field.scan(key).collect::<Vec<_>>()
            );
        }
    }
    world.prepare_views();
    if crate::optimise::enabled(crate::optimise::VIEW) {
        assert!(world.frame_views.contains_key(&actor));
    }
    let indexed = world.targeting_snapshot(actor).unwrap();
    assert_eq!(indexed.selected, targets.selected);
    assert_eq!(indexed.selected_member, targets.selected_member);
    assert_eq!(indexed.targets, targets.targets);
    assert_eq!(world.combat_snapshot(actor).unwrap(), health);
    world.clear_views();
    assert!(world.frame_views.is_empty());
}

#[test]
fn field_interest_retains_selection_and_respawns_in_place_after_observer_leaves() {
    let mut world = World::with_procedural([8000., 8000.], 1.).unwrap();
    world.enable_prediction().unwrap();
    world.enable_classic().unwrap();
    let origin = GlobalPosition::new([8000., 0., 8000.]).unwrap();
    let patch = world.procedural().unwrap().patch(origin).unwrap().clone();
    let mut points = Vec::new();
    // Three established homes, a crowded field, a lone distant selection.
    for slot in 0..25 {
        let x = if slot == 24 {
            8800.
        } else {
            8000. + f64::from(slot)
        };
        let feet = GlobalPosition::new([x, 0., 8000.]).unwrap();
        let key = world.spawn_prepared_target(feet).unwrap();
        let position = world.targets[&key.entity.value()].position;
        world
            .population_slots
            .insert(key.entity.value(), points.len());
        points.push(position);
        world
            .population_motion
            .push(motion::Actor::new(key, position, patch.clone(), vec![]).unwrap());
    }
    world.field = Some(Field::new(3, &points));
    world
        .enable_combat(
            include_bytes!("../../../../../content/gameplay/development-abilities.json"),
            100,
            1000,
        )
        .unwrap();
    let actor = world.join().unwrap();
    let local = world.global_position(actor).unwrap();
    let distant = world.population_motion[24].key;
    assert!(!world.select_target(actor, Some(distant)));
    world.players.get_mut(&actor).unwrap().position = points[24];
    assert!(world.select_target(actor, Some(distant)));
    world.players.get_mut(&actor).unwrap().position = local;
    check_field_view(&mut world, actor);
    let view = world.targeting_snapshot(actor).unwrap();
    assert_eq!(view.targets.len(), crate::targeting::MAX_TARGETS);
    assert_eq!(view.targets.last().unwrap().key, distant);
    assert_eq!(world.escort_hit(distant, 100), 100);
    assert_eq!(world.targeting_snapshot(actor).unwrap().selected, None);
    check_field_view(&mut world, actor);
    world.players.get_mut(&actor).unwrap().position = points[24];
    check_field_view(&mut world, actor);
    assert_eq!(world.combat_snapshot(actor).unwrap().targets[0].current, 0);
    world.leave(actor);
    for _ in 0..world.rate.hz() {
        world.step();
    }
    let next = world.population_motion[24].key;
    assert_ne!(distant, next);
    assert!(world.combat_creature_position(distant).is_none());
    assert_eq!(world.combat_creature_position(next), Some(points[24]));
    assert_eq!(world.escort_hit(distant, 100), 0);
}

#[test]
#[ignore = "requires THEIA_COVENANT_PACKAGE with region-scale enemy groups and bosses"]
fn covenant_population_observers_bind_local_combat_and_named_bosses() {
    let package = PathBuf::from(std::env::var_os("THEIA_COVENANT_PACKAGE").unwrap());
    let started = Instant::now();
    let store = Arc::new(authored_world::Store::open(&package.join("world")).unwrap());
    let [x, _, z] = store.spawn(0).unwrap().metres();
    let source = procedural::Source::Authored(store);
    let loaded = configuration::Loaded::open(&package.join("population.json"), &source).unwrap();
    let names = loaded.enemy_names();
    let bosses = names.keys().filter(|kind| kind.boss()).count();
    let enemies = loaded.enemy_spawns().count();
    assert!(bosses >= 7 && enemies >= 2100);
    assert_eq!(loaded.enemy_models().unwrap().len(), names.len());
    let wildlife: std::collections::BTreeSet<_> =
        loaded.wildlife_spawns().map(|(kind, _)| kind).collect();
    assert_eq!(loaded.wildlife_models().unwrap().len(), wildlife.len());
    eprintln!(
        "Checked {} neutral animals from {wildlife:?}",
        loaded.wildlife_spawns().count()
    );
    let total = loaded.count();
    let seconds = started.elapsed().as_secs_f64();
    eprintln!(
        "Checked {total} actors, {enemies} enemies including {bosses} named bosses in {seconds:.2}s"
    );
    if package.join("population-export.json").exists() {
        let preview = Instant::now();
        let presentation =
            configuration::Presentation::open(&package.join("population.json"), &source).unwrap();
        assert_eq!(presentation.enemy_names(), loaded.enemy_names());
        assert_eq!(presentation.count(), loaded.count());
        assert_eq!(
            presentation.identity(),
            loaded.profile_identity(crate::targeting::profile_identity(source.identity()))
        );
        eprintln!("Verified client presentation in {:?}", preview.elapsed());
    }
    let mut world = World::with_terrain_source([x, z], 1., source).unwrap();
    world.enable_prediction().unwrap();
    world.enable_classic().unwrap();
    let read = |name: &str| {
        std::fs::read(package.join("world/gameplay").join(format!("{name}.json"))).unwrap()
    };
    let life = crate::player_life_wire::Profile::from_json(
        &read("stats"),
        loaded.creature_bytes(),
        &read("creature_retaliation"),
        &read("player_respawn"),
    )
    .unwrap();
    let respawn = loaded.respawn_ms();
    let worker = loaded.pursuit_worker().unwrap().unwrap();
    let expected = loaded.profile_identity(crate::targeting::profile_identity(
        world.procedural().unwrap().source.identity(),
    ));
    let (prepared, binding) = loaded.into_parts();
    world
        .enable_navigating_population(prepared, binding, worker)
        .unwrap();
    assert_eq!(world.population_identity, Some(expected));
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
    let xp = Arc::new(crate::progression_wire::Profile::from_json(&read("progression")).unwrap());
    world.enable_progression(xp.clone()).unwrap();

    let boss = *world
        .targets
        .values()
        .find(|t| t.kind.boss() && !t.kind.neutral())
        .unwrap();
    let enemy = *world
        .targets
        .values()
        .filter(|t| {
            t.kind.enemy_id() == Some(crate::targeting::ORDINARY_ID)
                && !t.kind.neutral()
                && !nearby(t.position, boss.position)
        })
        .min_by_key(|t| t.kind.authored_level())
        .unwrap();
    assert_eq!(
        world.kill_definition(boss.key).unwrap().as_str(),
        crate::targeting::BOSS_ID
    );
    assert_eq!(
        world.kill_definition(enemy.key).unwrap().as_str(),
        crate::targeting::ORDINARY_ID
    );
    let boss_xp = xp
        .profile()
        .kill_experience(&world.kill_definition(boss.key).unwrap())
        .unwrap();
    let ordinary_xp = xp
        .profile()
        .kill_experience(&world.kill_definition(enemy.key).unwrap())
        .unwrap();
    assert!(boss_xp > ordinary_xp && ordinary_xp > 0);
    // Optional high-density run. Place the remaining observers near the most
    // crowded non-overlapping hostile sites to exercise truncation and wakeup.
    let observer_count =
        std::env::var("THEIA_COVENANT_OBSERVERS").map_or(2, |v| v.parse::<usize>().unwrap());
    assert!((2..=crate::wire::MAX_PLAYERS).contains(&observer_count));
    let mut sites = vec![boss, enemy];
    if observer_count > 2 {
        // Count neighbours with a grid independent of the authority's own
        // index. Sampling one site per 64 m cell bounds qualification cost.
        let grid = Field::new(
            0,
            &world
                .population_motion
                .iter()
                .map(motion::Actor::position)
                .collect::<Vec<_>>(),
        );
        let mut sampled = std::collections::BTreeSet::new();
        let mut crowded: Vec<_> = world
            .targets
            .values()
            .filter(|t| t.kind.enemy_group().is_some() && !t.kind.neutral())
            .filter(|t| {
                let [x, _, z] = t.position.metres();
                sampled.insert((Field::cell(x), Field::cell(z)))
            })
            .map(|t| {
                let count = grid
                    .near(t.position)
                    .filter(|&slot| nearby(t.position, world.population_motion[slot].position()))
                    .count();
                (std::cmp::Reverse(count), *t)
            })
            .collect();
        crowded.sort_by_key(|entry| entry.0);
        for (_, target) in crowded {
            if sites
                .iter()
                .all(|other| !nearby(other.position, target.position))
            {
                sites.push(target);
                if sites.len() == observer_count {
                    break;
                }
            }
        }
        assert_eq!(sites.len(), observer_count);
    }
    let quiet = *world
        .targets
        .values()
        .find(|t| {
            t.kind.enemy_group().is_some()
                && sites.iter().all(|site| !nearby(t.position, site.position))
        })
        .unwrap();
    let mut clients = Vec::new();
    for target in sites {
        let [x, _, z] = target.position.metres();
        let patch = world.procedural().unwrap().patch(target.position).unwrap();
        let mut spawn = patch
            .try_spawn(x, z + 1.5)
            .or_else(|| patch.try_spawn(x, z))
            .unwrap()
            .metres();
        spawn[1] += f64::from(crate::world::PAWN_Y);
        let chunks = patch.ids.iter().map(|id| [id.x, id.z]).collect();
        let actor = world
            .join_restored(GlobalPosition::new(spawn).unwrap())
            .unwrap();
        assert!(world.client_ready(
            actor,
            &ChunkReady {
                version: VERSION,
                epoch: world.epoch(),
                sequence: 1,
                chunks,
            }
        ));
        world.observe_combat_level(actor, 20);
        world.observe_combat_equipment(
            world.entity_key(actor).unwrap(),
            Some((
                crate::terrain::sha256(&items),
                1,
                Some(ContentId::new("theia.dev.training-sword").unwrap()),
            )),
        );
        assert!(world.select_target(actor, Some(target.key)));
        check_field_view(&mut world, actor);
        let combat = world.combat_snapshot(actor).unwrap();
        let life = combat.targets.iter().find(|c| c.key == target.key).unwrap();
        assert_eq!(Some(life.maximum), target.kind.maximum_health());
        assert_eq!(life.current, life.maximum);
        eprintln!(
            "Actor {actor} nearby {} level {} HP {}",
            names[&target.kind],
            target.kind.authored_level().unwrap(),
            life.maximum
        );
        clients.push((actor, target));
    }
    let (attacker, _) = clients[1];
    let reply = world.request_autoattack(
        attacker,
        autoattack::Request {
            epoch: world.epoch(),
            stream_epoch: world.correction(attacker).unwrap().state.input.stream_epoch,
            sequence: 1,
            target: Some(enemy.key),
        },
    );
    assert_eq!(reply.outcome, autoattack::Outcome::Engaged);
    let mut swings = false;
    let attacker_key = world.entity_key(attacker).unwrap();
    let mut remaining = enemy.kind.maximum_health().unwrap();
    let mut samples = Vec::new();
    let mut peak_visible = 0;
    let mut awards = Vec::new();
    let enemy_slot = world.population_slots[&enemy.key.entity.value()];
    for _ in 0..240 {
        let begin = Instant::now();
        world.poll_terrain();
        world.step();
        // A level 20 attacker can kill a level 1 target on the first swing.
        // The old life then retires before a wounded snapshot can be sent.
        // Account for actual health lost, excluding overkill, on this life.
        for event in world.combat_events() {
            if let combat::Event::WhiteMelee(hit) = event
                && hit.actor == attacker_key
                && hit.target == enemy.key
            {
                assert_ne!(remaining, 0, "A retired life took another swing");
                remaining = remaining.checked_sub(hit.result.health_lost).unwrap();
                assert_eq!(hit.remaining, remaining);
            }
        }
        awards.extend(
            world
                .experience_opportunities(world.combat_events())
                .unwrap(),
        );
        for &(actor, target) in &clients {
            let view = world.targeting_snapshot(actor).unwrap();
            peak_visible = peak_visible.max(view.targets.len());
            assert!(view.targets.len() <= crate::targeting::MAX_TARGETS);
            assert!(!view.targets.iter().any(|t| t.key == quiet.key));
            if world.targets.contains_key(&target.key.entity.value()) {
                assert_eq!(view.selected, Some(target.key));
                assert!(
                    view.targets
                        .iter()
                        .any(|t| t.key == target.key && t.kind == target.kind)
                );
            }
            let frame = world
                .public_population_attack_snapshot_for(actor)
                .unwrap()
                .unwrap();
            for timing in &frame.actors {
                assert!(view.targets.iter().any(|t| t.key == timing.creature));
                swings |= timing.creature == boss.key && timing.windup.is_some();
            }
            let state = targeting_wire::State::new(world.epoch(), frame.tick, 0, false, view);
            assert_eq!(
                targeting_wire::State::decode(&state.encode().unwrap()).unwrap(),
                state
            );
            let combat = world.combat_snapshot(actor).unwrap();
            if actor == attacker {
                let observed = combat.targets.iter().find(|t| t.key == enemy.key);
                assert_eq!(observed.map_or(0, |t| t.current), remaining);
            }
            let catalog = world.combat_catalog().unwrap();
            let health = combat_wire::State::new(world.epoch(), combat, catalog).unwrap();
            health.encode(catalog).unwrap();
            assert!(world.player_life_snapshot(actor).is_some());
        }
        samples.push(begin.elapsed());
    }
    samples.sort_unstable();
    eprintln!(
        "240 fixed steps and {observer_count} observer snapshots each, peak visible {peak_visible}, median {:?}, p95 {:?}, maximum {:?}",
        samples[120], samples[228], samples[239]
    );
    if observer_count > 2 {
        assert_eq!(peak_visible, crate::targeting::MAX_TARGETS);
    }
    assert_eq!(world.targets[&quiet.key.entity.value()], quiet);
    assert!(swings, "Boss did not start an attack");
    assert_eq!(remaining, 0, "Ordinary melee must defeat the target");
    assert_eq!(awards.len(), 1, "One fatal-life XP opportunity is expected");
    assert_eq!(awards[0].actor, world.entity_key(attacker).unwrap());
    assert_eq!(
        awards[0].event.creature.as_str(),
        crate::targeting::ORDINARY_ID
    );
    // The original life must remain retired. An off-screen respawn restores
    // the same authored group, appearance, level and home under a fresh key.
    assert!(!world.targets.contains_key(&enemy.key.entity.value()));
    for (actor, _) in clients {
        check_field_view(&mut world, actor);
        world.leave(actor);
    }
    let ticks = world
        .rate
        .ticks_for(std::time::Duration::from_millis(u64::from(respawn)))
        .unwrap();
    for _ in 0..=ticks {
        world.poll_terrain();
        world.step();
        if world.population_motion[enemy_slot].key != enemy.key {
            break;
        }
    }
    let new_key = world.population_motion[enemy_slot].key;
    assert_ne!(new_key, enemy.key);
    assert_eq!(world.targets[&new_key.entity.value()].kind, enemy.kind);
    assert_eq!(
        world.targets[&new_key.entity.value()].position,
        enemy.position
    );
    assert!(world.kill_definition(enemy.key).is_none());
    assert_eq!(
        world.kill_definition(new_key).unwrap(),
        awards[0].event.creature
    );
    eprintln!(
        "One {ordinary_xp} XP opportunity, boss rate {boss_xp} XP. Verified fresh life and home after {respawn}ms respawn"
    );
    for error in [
        world.player_life_error(),
        world.creature_threat_error(),
        world.creature_credit_error(),
        world.creature_reset_error(),
        world.combat_membership_error(),
        world.white_melee_error(),
        world.physical_damage_error(),
        world.ability_damage_error(),
    ] {
        assert!(error.is_none(), "Authority error {error:?}");
    }
}

fn planar(a: GlobalPosition, b: GlobalPosition) -> f64 {
    let [x, _, z] = a.metres();
    let [u, _, v] = b.metres();
    (x - u).hypot(z - v)
}

// Observe from roads or just beyond the boss. Leave room for a full patrol
// toward the observer without ever entering perception range. Select the
// subjects from their homes alone, before seeing their routes or motion.
fn patrol_view(
    world: &World,
    zone: &theia_zone::Zone,
    region: u64,
    camp: bool,
    sight: f64,
) -> (GlobalPosition, Vec<Target>) {
    let base = 60_000 + region * 1000;
    let start = world.field_start();
    let candidates: Vec<_> = if camp {
        let boss = world
            .targets
            .values()
            .find(|t| t.kind.enemy_group() == Some(base))
            .unwrap();
        let [x, y, z] = boss.position.metres();
        (0..32)
            .map(|i| {
                let (dz, dx) = (std::f64::consts::TAU * f64::from(i) / 32.).sin_cos();
                [x + dx * (sight + 2.), y, z + dz * (sight + 2.)]
            })
            .collect()
    } else {
        zone.paths
            .iter()
            .filter(|p| p.kind == theia_zone::paths::PathKind::Road)
            .flat_map(|p| p.points.iter().copied())
            .collect()
    };
    let mut best = None;
    let mut fewest = usize::MAX;
    for p in candidates {
        let point = GlobalPosition::new(p).unwrap();
        let mut subjects = Vec::new();
        let mut visitors = 0;
        let unsafe_view = world.nearby_field_slots(point).chain(0..start).any(|slot| {
            let body = &world.population_motion[slot];
            let distance = planar(point, body.position());
            if distance > 46. {
                return false;
            }
            if !body.kind.neutral() && distance < sight + if body.kind.boss() { 1. } else { 5.5 } {
                return true;
            }
            let subject = body.kind.enemy_group().is_some_and(|id| {
                if camp {
                    (base..=base + 4).contains(&id)
                } else {
                    slot >= start && id / 1000 == 100 + region && distance <= 30.
                }
            });
            if subject {
                subjects.push(world.targets[&body.key.entity.value()]);
            } else {
                visitors += 1;
            }
            false
        });
        if unsafe_view || visitors >= fewest || subjects.len() < if camp { 11 } else { 2 } {
            continue;
        }
        let Some(feet) = world
            .procedural()
            .unwrap()
            .patch(point)
            .and_then(|patch| patch.try_spawn(p[0], p[2]))
        else {
            continue;
        };
        let mut spawn = feet.metres();
        spawn[1] += f64::from(crate::world::PAWN_Y);
        let spawn = GlobalPosition::new(spawn).unwrap();
        if world.validate_restored_player(spawn).is_err() {
            continue;
        }
        if !camp {
            subjects
                .sort_by(|a, b| planar(point, a.position).total_cmp(&planar(point, b.position)));
            subjects.truncate(2);
            return (spawn, subjects);
        }
        // Keep all four guard posts and the stationary boss in the natural
        // nearest-16 frame, including at the outward ends of their routes.
        fewest = visitors;
        best = Some((spawn, subjects));
    }
    best.unwrap_or_else(|| panic!("No passive observer for region {region}, camp {camp}"))
}

/// Check every camp, including the ones outside the live observers' views.
fn check_camp_posts(zone: &theia_zone::Zone, binding: &Binding) {
    let mut guards = 0;
    let mut leaders = 0;
    let mut posts = std::collections::BTreeSet::new();
    for (&slot, kind) in binding.ranks.range(..binding.field_start.unwrap()) {
        let Some(id @ 60_000..80_000) = kind.enemy_group() else {
            continue;
        };
        let group = zone.spawn_groups.iter().find(|g| g.id == id).unwrap();
        let routes = &binding.roaming[slot];
        if kind.boss() {
            assert!(routes.is_empty(), "Moving boss at {id}");
            leaders += 1;
            continue;
        }
        assert!(!routes.is_empty(), "Stationary guard at {id}");
        for route in routes {
            let home = route[0];
            assert_eq!(route.last(), Some(&home));
            assert!(route.iter().any(|&p| planar(home, p) > 1.));
            for &point in route {
                assert!(group.volume.contains(point), "Outside guard post {id}");
                assert!(planar(home, point) <= group.roam_radius_metres);
            }
        }
        guards += 1;
        posts.insert(id);
    }
    assert_eq!((leaders, posts.len(), guards), (21, 84, 210));
    eprintln!(
        "Verified closed patrol routes for all {guards} guards at {} posts",
        posts.len()
    );
}

#[test]
#[ignore = "requires THEIA_COVENANT_PACKAGE pointing to an R9 playtest with field enemy patrols"]
fn covenant_r9_field_enemies_patrol_in_observer_snapshots() {
    use theia_core::pursuit::Mode;
    let package = PathBuf::from(std::env::var_os("THEIA_COVENANT_PACKAGE").unwrap());
    let store = Arc::new(authored_world::Store::open(&package.join("world")).unwrap());
    let zone = theia_zone::Zone::load_with_ground(
        &package.join("zone.json"),
        store.imported().map(|ground| &***ground),
    )
    .unwrap();
    let [x, _, z] = store.spawn(0).unwrap().metres();
    let source = procedural::Source::Authored(store);
    let loaded = configuration::Loaded::open(&package.join("population.json"), &source).unwrap();
    let sight = loaded.definition().aggro().unwrap().perception_metres;
    let read = |name: &str| {
        std::fs::read(package.join("world/gameplay").join(format!("{name}.json"))).unwrap()
    };
    let stats = read("stats");
    let life = crate::player_life_wire::Profile::from_json(
        &stats,
        loaded.creature_bytes(),
        &read("creature_retaliation"),
        &read("player_respawn"),
    )
    .unwrap();
    let worker = loaded.pursuit_worker().unwrap().unwrap();
    let respawn = loaded.respawn_ms();
    let (prepared, binding) = loaded.into_parts();
    check_camp_posts(&zone, &binding);
    let mut world = World::with_terrain_source([x, z], 1., source).unwrap();
    world.enable_prediction().unwrap();
    world.enable_classic().unwrap();
    world
        .enable_navigating_population(prepared, binding, worker)
        .unwrap();
    world
        .enable_status_combat(
            &read("abilities"),
            combat::DEVELOPMENT_HEALTH,
            respawn,
            &stats,
            &read("statuses"),
        )
        .unwrap();
    world.enable_population_player_life(Arc::new(life)).unwrap();
    world.require_client_chunks().unwrap();

    let mut observers = Vec::new();
    let mut peaks = BTreeMap::new();
    let mut returned = std::collections::BTreeSet::new();
    // Five pairs of supplemental enemies and three complete camps across
    // seven regions. No forced selection, damage, waypoints or time jumps.
    for (region, camp) in [
        (1, false),
        (3, false),
        (4, false),
        (11, false),
        (14, false),
        (1, true),
        (2, true),
        (10, true),
    ] {
        let (spawn, subjects) = patrol_view(&world, &zone, region, camp, sight);
        let patch = world.procedural().unwrap().patch(spawn).unwrap();
        let chunks = patch.ids.iter().map(|id| [id.x, id.z]).collect();
        let actor = world.join_restored(spawn).unwrap();
        assert!(world.client_ready(
            actor,
            &ChunkReady {
                version: VERSION,
                epoch: world.epoch(),
                sequence: 1,
                chunks
            }
        ));
        observers.push((actor, subjects, camp));
    }
    let mut spacing = f64::INFINITY;
    for _ in 0..world.rate.hz() * 18 {
        world.poll_terrain();
        world.step();
        for (actor, subjects, camp) in &observers {
            let view = world.targeting_snapshot(*actor).unwrap();
            let state = targeting_wire::State::new(world.epoch(), world.tick, 0, false, view);
            let frame = targeting_wire::State::decode(&state.encode().unwrap()).unwrap();
            let mut individuals = Vec::new();
            for target in &frame.targets {
                if target.kind.enemy_group().is_some()
                    && world.population_slots[&target.key.entity.value()] >= world.field_start()
                {
                    for &other in &individuals {
                        spacing = spacing.min(planar(other, target.position));
                    }
                    individuals.push(target.position);
                }
            }
            for home in subjects {
                let target = frame
                    .targets
                    .iter()
                    .find(|t| t.key == home.key)
                    .unwrap_or_else(|| {
                        panic!(
                            "Missing observer {actor} patrol target {home:?} at tick {}",
                            world.tick
                        )
                    });
                let policy = world.creature_pursuit_directive_for(target.key).unwrap();
                assert_eq!(policy.mode, Mode::Patrol, "{target:?}");
                assert!(policy.target.is_none());
                let distance = planar(home.position, target.position);
                if home.kind.boss() {
                    assert!(distance < 0.05);
                    continue;
                }
                if *camp {
                    let id = home.kind.enemy_group().unwrap();
                    let group = zone.spawn_groups.iter().find(|g| g.id == id).unwrap();
                    assert!(distance <= group.roam_radius_metres + 0.25);
                    // Check the authored polygon, allowing a quarter metre
                    // around projected edges. Target positions are centres.
                    let [x, y, z] = target.position.metres();
                    let y = y - f64::from(crate::world::PAWN_Y);
                    assert!(
                        group
                            .volume
                            .contains(GlobalPosition::new([x, y, z]).unwrap())
                            || (0..8).any(|i| {
                                let (dz, dx) =
                                    (std::f64::consts::FRAC_PI_4 * f64::from(i)).sin_cos();
                                group.volume.contains(
                                    GlobalPosition::new([x + 0.25 * dx, y, z + 0.25 * dz]).unwrap(),
                                )
                            }),
                        "Guard left post {id} at {target:?}"
                    );
                } else {
                    assert!(
                        distance <= 5.25,
                        "Field enemy left its patrol at {target:?}"
                    );
                }
                let peak = peaks.entry(home.key.entity).or_insert(0_f64);
                *peak = (*peak).max(distance);
                if *peak >= if *camp { 1. } else { 2.5 } && distance < 0.15 {
                    returned.insert(home.key.entity);
                }
            }
        }
    }
    assert!(
        spacing.is_finite() && spacing >= 7.5,
        "Closest passive field pair {spacing} m"
    );
    assert_eq!(peaks.len(), 40);
    for (id, peak) in peaks {
        assert!(
            returned.contains(&id),
            "No round trip for enemy {id:?}, peak {peak:.2} m"
        );
    }
    assert!(world.player_life_error().is_none());
    eprintln!(
        "10 solitary enemies and 30 camp guards returned, 3 stationary bosses, closest field pair {spacing:.2} m"
    );
}

/// Diagnose an unfinished export without admitting a partial population. Each
/// group is checked independently so a bad access point need not hide others.
#[test]
#[ignore = "requires THEIA_COVENANT_PACKAGE with a baked world and population inputs"]
fn covenant_group_diagnostics() {
    let package = PathBuf::from(std::env::var_os("THEIA_COVENANT_PACKAGE").unwrap());
    let started = Instant::now();
    let store = authored_world::Store::open(&package.join("world")).unwrap();
    let nav =
        crate::navigation::Store::open(&package.join("navigation"), store.identity()).unwrap();
    let zone = theia_zone::Zone::load_with_ground(
        &package.join("zone.json"),
        store.imported().map(|ground| &***ground),
    )
    .unwrap();
    let definition =
        Definition::from_json(&std::fs::read(package.join("creature.json")).unwrap()).unwrap();
    let checks = crate::navigation::spawn_preparation::Checks::new(&store, &nav).unwrap();
    let spacing = std::env::var("THEIA_GROUP_SPACING").map_or(3., |v| v.parse::<f64>().unwrap());
    let mut failed = Vec::new();
    let mut points = Vec::<(u64, [f64; 3])>::new();
    eprintln!(
        "Verified {} navigation tiles in {:?}",
        nav.manifest().tiles.len(),
        started.elapsed()
    );
    let requests: Vec<_> = zone
        .spawn_groups
        .iter()
        .filter(|g| g.enabled)
        .map(|group| {
            let definition = Kind::wildlife(&group.creature)
                .and_then(Definition::wildlife)
                .unwrap_or_else(|| definition.clone());
            authoring::GroupRequest {
                group,
                definition,
                access: None,
            }
        })
        .collect();
    let results = authoring::prepare_groups(&zone, &checks, spacing, &requests).unwrap();
    for (request, result) in requests.iter().zip(results) {
        let group = request.group;
        match result {
            Ok((pack, _)) => {
                for p in pack.points() {
                    let [x, _, z] = p.metres();
                    if let Some((id, _)) = points
                        .iter()
                        .find(|(id, pos)| *id != group.id && (pos[0] - x).hypot(pos[2] - z) < 2.5)
                    {
                        eprintln!("Rejected {} '{}' overlaps group {id}", group.id, group.name);
                        failed.push(group.id);
                    }
                    points.push((group.id, p.metres()));
                }
            }
            Err(error) => {
                eprintln!("Rejected {} '{}' {error}", group.id, group.name);
                failed.push(group.id);
            }
        }
    }
    eprintln!(
        "Validated {} points in {:?}",
        points.len(),
        started.elapsed()
    );
    assert!(failed.is_empty(), "Rejected {failed:?}");
}
