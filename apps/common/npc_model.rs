//! Shared modular NPC scene for the editor and the game. Movement is supplied
//! by the caller, in its normal editor or authoritative render frame.
use bevy::{asset::LoadState, prelude::*, world_serialization::WorldAssetRoot};
use theia_core::appearance::Appearance;
use theia_network::dialogue::{ContactAction, ContactCue};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Gait {
    Idle,
    Walk,
    Run,
}

#[derive(Resource)]
struct Library {
    source: &'static str,
    model: Option<Handle<Gltf>>,
    rig: Option<Rig>,
    failed: bool,
}

#[derive(Clone)]
struct Rig {
    scene: Handle<bevy::world_serialization::WorldAsset>,
    graph: Handle<AnimationGraph>,
    nodes: [AnimationNodeIndex; 5],
}

#[derive(Component)]
pub struct Model {
    pub appearance: Appearance,
    pub gait: Gait,
    pub ready: bool,
    pub armed: bool,
    pub action: Option<ContactCue>,
    root: Option<Entity>,
    player: Option<Entity>,
    pub(crate) offset: Transform,
    gait_playing: Option<Gait>,
    action_playing: Option<ContactCue>,
    attachments: Option<(Entity, Entity)>,
    pub(crate) failed: bool,
}

impl Model {
    pub fn new(appearance: Appearance, offset: Transform) -> Self {
        Self {
            appearance,
            gait: Gait::Idle,
            ready: false,
            armed: false,
            action: None,
            root: None,
            player: None,
            offset,
            gait_playing: None,
            action_playing: None,
            attachments: None,
            failed: false,
        }
    }
}

pub fn install(app: &mut App, source: &'static str) {
    app.insert_resource(Library {
        source,
        model: None,
        rig: None,
        failed: false,
    });
}

pub fn available(world: &World) -> bool {
    world.contains_resource::<Library>()
}

fn rig(world: &mut World, lib: &mut Library) -> Result<Option<Rig>, &'static str> {
    if let Some(rig) = &lib.rig {
        return Ok(Some(rig.clone()));
    }
    let server = world.resource::<AssetServer>();
    let handle = lib
        .model
        .get_or_insert_with(|| server.load(format!("{}://character-variants.glb", lib.source)));
    if matches!(server.load_state(handle.id()), LoadState::Failed(_)) {
        return Err("Modular NPC asset failed to load");
    }
    if !server.is_loaded_with_dependencies(handle.id()) {
        return Ok(None);
    }
    let gltf = world
        .resource::<Assets<Gltf>>()
        .get(handle)
        .ok_or("Missing NPC model")?;
    let scene = gltf.default_scene.clone().ok_or("Missing NPC scene")?;
    let clips = ["Idle", "Walk", "Run", "SwordIdle", "SwordAttack"].map(|name| {
        gltf.named_animations
            .get(name)
            .cloned()
            .ok_or("Missing NPC animation")
    });
    let [idle, walk, run, hold, strike] = clips;
    let (graph, nodes) = AnimationGraph::from_clips([idle?, walk?, run?, hold?, strike?]);
    let rig = Rig {
        scene,
        graph: world.resource_mut::<Assets<AnimationGraph>>().add(graph),
        nodes: std::array::from_fn(|i| nodes[i]),
    };
    lib.rig = Some(rig.clone());
    Ok(Some(rig))
}

pub fn sync(world: &mut World) {
    if !available(world) {
        return;
    }
    let actors: Vec<_> = world
        .query::<(Entity, &Model, &Visibility)>()
        .iter(world)
        .filter(|(_, model, visible)| {
            !model.failed
                && **visible != Visibility::Hidden
                && model.appearance.sidekick().is_none()
                && (!model.ready
                    || model.gait_playing != Some(model.gait)
                    || model.action_playing != model.action
                    || model.armed != model.attachments.is_some()
                    || model
                        .root
                        .and_then(|root| crate::modular_hero::applied(world, root))
                        != Some(model.appearance))
        })
        .map(|(entity, _, _)| entity)
        .collect();
    if actors.is_empty() {
        return;
    }
    let Some((rig, source)) = world.resource_scope(|world, mut lib: Mut<Library>| {
        if lib.failed {
            return None;
        }
        match rig(world, &mut lib) {
            Ok(rig) => rig.map(|rig| (rig, lib.source)),
            Err(error) => {
                warn!("{error}");
                lib.failed = true;
                None
            }
        }
    }) else {
        return;
    };
    for owner in actors {
        let mut model = world.entity_mut(owner).take::<Model>().unwrap();
        let root = *model.root.get_or_insert_with(|| {
            world
                .spawn((
                    WorldAssetRoot(rig.scene.clone()),
                    model.offset,
                    Visibility::Hidden,
                    ChildOf(owner),
                ))
                .id()
        });
        match crate::modular_hero::apply(world, root, model.appearance, source) {
            Ok(true) => {
                if model.player.is_none() {
                    let mut pending = vec![root];
                    while let Some(entity) = pending.pop() {
                        if world.get::<AnimationPlayer>(entity).is_some() {
                            world
                                .entity_mut(entity)
                                .insert(AnimationGraphHandle(rig.graph.clone()));
                            model.player = Some(entity);
                            break;
                        }
                        if let Some(children) = world.get::<Children>(entity) {
                            pending.extend(children.iter());
                        }
                    }
                }
                if let Some(entity) = model.player {
                    if model.armed != model.attachments.is_some()
                        || model.gait_playing != Some(model.gait)
                        || model.action_playing != model.action
                    {
                        if model.armed && model.attachments.is_none() {
                            model.attachments = mount(world, root);
                            // Malformed art must not retry or prevent appearance.
                            model.armed = model.attachments.is_some();
                        } else if !model.armed
                            && let Some((sword, spark)) = model.attachments.take()
                        {
                            world.despawn(sword);
                            world.despawn(spark);
                        }
                        let action = model.action.map(|cue| cue.action);
                        let clip = match (action, model.gait) {
                            (Some(ContactAction::Sword), _) => 4,
                            (Some(ContactAction::Cast), _) => 3,
                            (_, Gait::Idle) => {
                                if model.armed {
                                    3
                                } else {
                                    0
                                }
                            }
                            (_, Gait::Walk) => 1,
                            (_, Gait::Run) => 2,
                        };
                        let mut player = world.get_mut::<AnimationPlayer>(entity).unwrap();
                        let playback = player.stop_all().start(rig.nodes[clip]);
                        if clip != 4 {
                            playback.repeat();
                        }
                        if let Some((_, spark)) = model.attachments {
                            world.entity_mut(spark).insert(
                                if action == Some(ContactAction::Cast) {
                                    Visibility::Inherited
                                } else {
                                    Visibility::Hidden
                                },
                            );
                        }
                        model.gait_playing = Some(model.gait);
                        model.action_playing = model.action;
                    }
                    if !model.ready {
                        world.entity_mut(root).insert(Visibility::Inherited);
                        model.ready = true;
                    }
                }
            }
            Ok(false) => {}
            Err(error) => {
                warn!("Cannot render modular NPC: {error}");
                model.failed = true;
            }
        }
        world.entity_mut(owner).insert(model);
    }
}

#[derive(Resource)]
struct Arsenal {
    sword: [(Handle<Mesh>, Handle<StandardMaterial>, f32); 3],
    spark_mesh: Handle<Mesh>,
    spark_material: Handle<StandardMaterial>,
}

fn mount(world: &mut World, root: Entity) -> Option<(Entity, Entity)> {
    let mut right = None;
    let mut left = None;
    let mut pending = vec![root];
    while let Some(entity) = pending.pop() {
        match world.get::<Name>(entity).map(Name::as_str) {
            Some("Prop_R") => right = Some(entity),
            Some("Hand_L") => left = Some(entity),
            _ => {}
        }
        if right.is_some() && left.is_some() {
            break;
        }
        if let Some(children) = world.get::<Children>(entity) {
            pending.extend(children.iter());
        }
    }
    let (right, left) = right.zip(left)?;
    let parts = arsenal(world).sword.clone();
    // The authored grip is in centimetres, as in player equipment.
    let socket_scale = Vec3::splat(100.);
    let sword = world
        .spawn((
            Name::new("NPC sword"),
            Transform::from_scale(socket_scale),
            Visibility::Inherited,
            ChildOf(right),
        ))
        .id();
    for (mesh, material, y) in parts {
        world.spawn((
            Mesh3d(mesh),
            MeshMaterial3d(material),
            Transform::from_xyz(0., y, 0.),
            ChildOf(sword),
        ));
    }
    let spark = spell_spark(
        world,
        left,
        Transform::from_xyz(0., 11., 0.).with_scale(socket_scale),
    );
    Some((sword, spark))
}

fn arsenal(world: &mut World) -> &Arsenal {
    if !world.contains_resource::<Arsenal>() {
        let mut meshes = world.resource_mut::<Assets<Mesh>>();
        let shapes = [
            (0.055, 0.60, 0.025, 0.38),
            (0.18, 0.03, 0.04, 0.08),
            (0.035, 0.14, 0.035, 0.),
        ];
        let blade = shapes.map(|(x, y, z, offset)| (meshes.add(Cuboid::new(x, y, z)), offset));
        let spark_mesh = meshes.add(Sphere::new(0.12));
        let mut materials = world.resource_mut::<Assets<StandardMaterial>>();
        let colours = [
            Color::srgb(0.5, 0.82, 0.95),
            Color::srgb(0.85, 0.45, 0.08),
            Color::srgb(0.16, 0.065, 0.025),
        ];
        let sword = std::array::from_fn(|i| {
            (
                blade[i].0.clone(),
                materials.add(StandardMaterial {
                    base_color: colours[i],
                    metallic: if i == 2 { 0. } else { 0.8 },
                    ..default()
                }),
                blade[i].1,
            )
        });
        let spark_material = materials.add(StandardMaterial {
            base_color: Color::srgb(0.30, 0.87, 1.),
            emissive: LinearRgba::new(0.7, 2., 3., 1.),
            ..default()
        });
        world.insert_resource(Arsenal {
            sword,
            spark_mesh,
            spark_material,
        });
    }
    world.resource::<Arsenal>()
}

pub(crate) fn spell_spark(world: &mut World, left: Entity, transform: Transform) -> Entity {
    let arsenal = arsenal(world);
    let spark_parts = (arsenal.spark_mesh.clone(), arsenal.spark_material.clone());
    world
        .spawn((
            Name::new("NPC spell"),
            Mesh3d(spark_parts.0),
            MeshMaterial3d(spark_parts.1),
            transform,
            Visibility::Hidden,
            bevy::picking::Pickable::IGNORE,
            bevy::light::NotShadowCaster,
            ChildOf(left),
        ))
        .id()
}
