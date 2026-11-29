//! Client presentation for authority-owned wildlife lives.
use super::{Locomotion, Pending, prepare};
use bevy::{
    asset::{
        AssetApp, LoadState,
        io::{
            AssetSourceBuilder,
            memory::{Dir, MemoryAssetReader, Value},
        },
    },
    prelude::*,
};
use std::{
    collections::BTreeMap,
    path::{Path, PathBuf},
    sync::Arc,
    time::Instant,
};
use theia_core::coordinates::GlobalPosition;
use theia_network::targeting::Kind;

#[derive(Resource)]
struct Loading {
    models: BTreeMap<Kind, Handle<Gltf>>,
    started: Instant,
}

struct Model {
    scene: Handle<WorldAsset>,
    graph: Handle<AnimationGraph>,
    nodes: Vec<AnimationNodeIndex>,
}

#[derive(Resource)]
struct Models {
    catalog: BTreeMap<Kind, Model>,
    ring: Handle<Mesh>,
}

#[derive(Component)]
struct Attached;

#[derive(Component)]
struct Animal {
    owner: Entity,
    kind: Kind,
    player: Option<Entity>,
    previous: GlobalPosition,
    locomotion: Locomotion,
    gait: Option<u8>,
}

#[derive(Component)]
struct Ring;

pub(crate) fn install(app: &mut App, paths: Vec<(Kind, PathBuf)>) -> Result<(), String> {
    if paths.is_empty() {
        return Ok(());
    }
    let root = Dir::default();
    let mut names = Vec::new();
    for (kind, path) in paths {
        let name = kind.wildlife_file().ok_or("Unknown wildlife model")?;
        let bytes = crate::creature_asset::read_with_clips(
            &path,
            crate::creature_asset::wildlife_clips(kind),
        )?;
        root.insert_asset(Path::new(name), Value::Vec(Arc::new(bytes)));
        names.push((kind, name));
    }
    app.register_asset_source(
        "wildlife",
        AssetSourceBuilder::new(move || Box::new(MemoryAssetReader { root: root.clone() })),
    );
    if !app.world().contains_resource::<Pending>() {
        app.init_resource::<Pending>().add_systems(
            Update,
            prepare
                .after(crate::combat::Presentation)
                .before(crate::targeting::Presentation),
        );
    }
    app.add_systems(
        Startup,
        move |mut commands: Commands, server: Res<AssetServer>| {
            commands.insert_resource(Loading {
                models: names
                    .iter()
                    .map(|(kind, name)| (*kind, server.load(format!("wildlife://{name}"))))
                    .collect(),
                started: Instant::now(),
            });
        },
    )
    .add_systems(Update, update.after(crate::targeting::Presentation));
    Ok(())
}

pub(super) fn ready(world: &World) -> bool {
    !world.contains_resource::<Loading>() || world.contains_resource::<Models>()
}

fn load(world: &mut World) -> Result<bool, String> {
    if world.contains_resource::<Models>() {
        return Ok(true);
    }
    let Some(loading) = world.get_resource::<Loading>() else {
        return Ok(false);
    };
    let server = world.resource::<AssetServer>();
    if loading.started.elapsed().as_secs() > 60
        || loading
            .models
            .values()
            .any(|h| matches!(server.load_state(h.id()), LoadState::Failed(_)))
    {
        return Err("Wildlife assets failed to load".into());
    }
    if !loading
        .models
        .values()
        .all(|h| server.is_loaded_with_dependencies(h.id()))
    {
        return Ok(false);
    }
    let mut catalog = BTreeMap::new();
    for (kind, handle) in loading.models.clone() {
        let gltf = world
            .resource::<Assets<Gltf>>()
            .get(&handle)
            .ok_or("Missing wildlife GLB")?;
        let scene = gltf.default_scene.clone().ok_or("Missing wildlife scene")?;
        let clips = crate::creature_asset::wildlife_clips(kind)
            .iter()
            .map(|name| {
                gltf.named_animations
                    .get(*name)
                    .cloned()
                    .ok_or("Missing wildlife animation")
            })
            .collect::<Result<Vec<_>, _>>()?;
        let (graph, nodes) = AnimationGraph::from_clips(clips);
        let graph = world.resource_mut::<Assets<AnimationGraph>>().add(graph);
        catalog.insert(
            kind,
            Model {
                scene,
                graph,
                nodes,
            },
        );
    }
    let ring = world
        .resource_mut::<Assets<Mesh>>()
        .add(Annulus::new(0.36, 0.41));
    world.insert_resource(Models { catalog, ring });
    Ok(true)
}

fn update(world: &mut World) {
    if crate::loading::failed(world) {
        return;
    }
    match load(world) {
        Ok(false) => return,
        Err(error) => {
            error!("Wildlife presentation: {error}");
            crate::loading::fail_or_exit(world, "Wildlife assets could not be prepared.");
            return;
        }
        Ok(true) => {}
    }
    let state = world.resource::<crate::network::Network>().state();
    let Some(view) = state.targeting.as_ref() else {
        return;
    };
    let owners: Vec<_> = world
        .query_filtered::<(Entity, &crate::targeting::TargetVisual), Without<Attached>>()
        .iter(world)
        .filter(|(_, target)| target.kind.wildlife_id().is_some())
        .map(|(owner, target)| (owner, target.key, target.kind))
        .collect();
    for (owner, key, kind) in owners {
        let Some(target) = view.targets.iter().find(|t| t.key == key) else {
            continue;
        };
        let models = world.resource::<Models>();
        let Some(model) = models.catalog.get(&kind) else {
            continue;
        };
        let scene = model.scene.clone();
        let ring = models.ring.clone();
        let material = world
            .get::<MeshMaterial3d<StandardMaterial>>(owner)
            .unwrap()
            .clone();
        world.entity_mut(owner).remove::<Mesh3d>().insert(Attached);
        world.spawn((
            WorldAssetRoot(scene),
            ChildOf(owner),
            pose(false),
            Animal {
                owner,
                kind,
                player: None,
                previous: target.position,
                locomotion: Locomotion::default(),
                gait: None,
            },
        ));
        world.spawn((
            Ring,
            ChildOf(owner),
            Mesh3d(ring),
            material,
            Visibility::Hidden,
            Transform::from_xyz(0., -theia_network::world::PAWN_Y + 0.015, 0.)
                .with_rotation(Quat::from_rotation_x(-std::f32::consts::FRAC_PI_2)),
        ));
    }
    let animals: Vec<_> = world
        .query_filtered::<Entity, With<Animal>>()
        .iter(world)
        .collect();
    let now = world.resource::<Pending>().now();
    for entity in animals {
        let animal = world.get::<Animal>(entity).unwrap();
        let owner = animal.owner;
        let kind = animal.kind;
        let previous = animal.previous.metres();
        let key = world
            .get::<crate::targeting::TargetVisual>(owner)
            .unwrap()
            .key;
        let Some(player) = animal.player.or_else(|| {
            crate::reference_scene::descendants(world, entity)
                .into_iter()
                .find(|e| world.get::<AnimationPlayer>(*e).is_some())
        }) else {
            continue;
        };
        if animal.player.is_none() {
            let graph = world.resource::<Models>().catalog[&kind].graph.clone();
            world.entity_mut(player).insert(AnimationGraphHandle(graph));
            world.get_mut::<Animal>(entity).unwrap().player = Some(player);
        }
        let target = view.targets.iter().find(|t| t.key == key);
        let dead = target.is_none() && world.resource::<Pending>().corpse(key).is_some();
        let gait = if let Some(target) = target {
            let position = world
                .get::<crate::targeting::motion::TargetMotion>(owner)
                .map_or(target.position, |m| m.global());
            let p = position.metres();
            let speed = world.get_mut::<Animal>(entity).unwrap().locomotion.sample(
                target.position,
                view.tick,
                state.snapshot.as_ref().map_or(30, |s| s.tick_hz),
                now,
            );
            let heading = Vec2::new((p[0] - previous[0]) as f32, (p[2] - previous[2]) as f32);
            if heading.length_squared() > 1e-8 {
                world.get_mut::<Transform>(owner).unwrap().rotation =
                    Quat::from_rotation_y((-heading.x).atan2(-heading.y));
            }
            world.get_mut::<Animal>(entity).unwrap().previous = position;
            if speed > 2.6 {
                2
            } else if speed > 0.08 {
                1
            } else {
                0
            }
        } else if dead {
            3
        } else {
            continue;
        };
        if world.get::<Animal>(entity).unwrap().gait == Some(gait) {
            continue;
        }
        let index = if kind == Kind::Rabbit || dead {
            0
        } else {
            usize::from(gait)
        };
        let node = world.resource::<Models>().catalog[&kind].nodes[index];
        let mut player = world.get_mut::<AnimationPlayer>(player).unwrap();
        let active = player.stop_all().play(node);
        if dead || (kind == Kind::Rabbit && gait == 0) {
            active.set_speed(0.);
        } else {
            active
                .repeat()
                .set_speed(if kind == Kind::Rabbit && gait == 2 {
                    1.6
                } else {
                    1.
                });
        }
        world.entity_mut(entity).insert(pose(dead));
        world.get_mut::<Animal>(entity).unwrap().gait = Some(gait);
    }
    let rings: Vec<_> = world
        .query_filtered::<(Entity, &ChildOf), With<Ring>>()
        .iter(world)
        .map(|(e, parent)| (e, parent.parent()))
        .collect();
    for (ring, owner) in rings {
        let target = world.get::<crate::targeting::TargetVisual>(owner).unwrap();
        let selected = view.selected == Some(target.key.entity)
            && view.targets.iter().any(|t| t.key == target.key);
        let material = world
            .get::<MeshMaterial3d<StandardMaterial>>(owner)
            .unwrap()
            .clone();
        world.entity_mut(ring).insert((
            material,
            if selected {
                Visibility::Inherited
            } else {
                Visibility::Hidden
            },
        ));
    }
}

fn pose(dead: bool) -> Transform {
    let standing = Quat::from_rotation_y(std::f32::consts::PI);
    Transform::from_xyz(0., -theia_network::world::PAWN_Y, 0.).with_rotation(if dead {
        Quat::from_rotation_z(std::f32::consts::FRAC_PI_2) * standing
    } else {
        standing
    })
}

pub(crate) fn qualification(world: &mut World) -> Vec<serde_json::Value> {
    let animals: Vec<_> = world
        .query::<&Animal>()
        .iter(world)
        .map(|animal| (animal.owner, animal.kind, animal.player, animal.gait))
        .collect();
    animals
        .into_iter()
        .filter_map(|(owner, kind, player, gait)| {
            let key = world.get::<crate::targeting::TargetVisual>(owner)?.key;
            Some(
                serde_json::json!({"entity":key.entity.value(),"species":kind.wildlife_name(),
            "animated":player.is_some(),"gait":gait}),
            )
        })
        .collect()
}
