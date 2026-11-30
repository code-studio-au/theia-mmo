//! Isolated, offline Sidekick import/customisation lab. See docs/assets/SIDEKICK_LAB.md.
#[path = "sidekick_lab/combat.rs"]
mod combat;
#[path = "sidekick_lab/library.rs"]
mod library;
#[path = "sidekick_lab/model.rs"]
mod model;
#[path = "sidekick_lab/recovery.rs"]
mod recovery;
#[path = "sidekick_lab/ui.rs"]
mod ui;

use bevy::{
    asset::RenderAssetUsages,
    camera::visibility::NoFrustumCulling,
    core_pipeline::tonemapping::Tonemapping,
    image::ImageSampler,
    input::mouse::{AccumulatedMouseMotion, AccumulatedMouseScroll},
    mesh::morph::MorphWeights,
    prelude::*,
    render::{
        render_resource::{Extent3d, TextureDimension, TextureFormat},
        renderer::RenderAdapterInfo,
    },
    world_serialization::{WorldAsset, WorldAssetRoot, WorldInstance, WorldInstanceSpawner},
};
use model::{Catalogue, Look, morph_weight};
use std::{collections::BTreeMap, path::PathBuf, time::Instant};

#[derive(Resource)]
struct Config {
    assets: PathBuf,
    save: PathBuf,
    evidence: PathBuf,
}
#[derive(Resource)]
struct Lab {
    look: Look,
    original: Option<Look>,
    slot: u8,
    property: usize,
    all_packs: bool,
    status: String,
    revision: u64,
    captures: u32,
}
#[derive(Resource)]
struct Palette {
    image: Handle<Image>,
    material: Handle<StandardMaterial>,
    revision: u64,
}
#[derive(Component)]
struct Character;
#[derive(Resource, Default)]
struct Stage {
    requested: BTreeMap<u8, String>,
    requested_combat: bool,
    active: Option<Entity>,
    candidate: Option<Candidate>,
    ready: bool,
    meshes: usize,
}
struct Candidate {
    root: Entity,
    scenes: Vec<(Entity, Handle<WorldAsset>)>,
    started: Instant,
}
#[derive(Resource)]
struct Orbit {
    yaw: f32,
    pitch: f32,
    distance: f32,
    target: Vec3,
}

fn main() {
    let mut config = Config {
        assets: "build/sidekick-lab/art".into(),
        save: "build/sidekick-lab/look.json".into(),
        evidence: "build/sidekick-lab/native".into(),
    };
    let mut args = std::env::args().skip(1);
    let mut start_combat = false;
    while let Some(arg) = args.next() {
        if arg == "--combat" {
            start_combat = true;
            continue;
        }
        let destination = match arg.as_str() {
            "--assets" => &mut config.assets,
            "--save" => &mut config.save,
            "--evidence" => &mut config.evidence,
            _ => panic!(
                "Usage: sidekick_lab [--assets DIR] [--save FILE] [--evidence DIR] [--combat]"
            ),
        };
        *destination = args.next().expect("Missing option value").into();
    }
    config.assets = config
        .assets
        .canonicalize()
        .expect("Prepare the Sidekick catalogue first");
    std::fs::create_dir_all(&config.evidence).unwrap();
    let cat: Catalogue =
        serde_json::from_slice(&std::fs::read(config.assets.join("catalogue.json")).unwrap())
            .unwrap();
    assert_eq!(cat.base_palette.len(), 4096);
    assert!(cat.properties.iter().all(|p| p.u < 16 && p.v < 16));
    assert!(!cat.packs.is_empty() && !cat.presets.is_empty());
    let starter = cat.look(cat.default_preset(0));
    let look = if start_combat {
        let knight = cat
            .presets
            .iter()
            .position(|preset| preset.id == combat::PRESET)
            .expect("Prepare the Fantasy Knight preset");
        cat.look(knight)
    } else {
        starter.clone()
    };
    cat.validate(&look).unwrap();
    let asset_path = config.assets.to_string_lossy().into_owned();
    App::new()
        .insert_resource(config)
        .insert_resource(cat)
        .insert_resource(Lab {
            look,
            original: start_combat.then_some(starter),
            slot: 1,
            property: 0,
            all_packs: false,
            status: "Loading source preset...".into(),
            revision: 1,
            captures: 0,
        })
        .init_resource::<Stage>()
        .init_resource::<combat::Combat>()
        .init_resource::<library::Browser>()
        .insert_resource(Orbit {
            yaw: 0.12,
            pitch: 0.08,
            distance: 4.4,
            target: Vec3::new(0., 1., 0.),
        })
        .insert_resource(ClearColor(Color::srgb(0.055, 0.075, 0.10)))
        .add_plugins(
            DefaultPlugins
                .set(AssetPlugin {
                    file_path: asset_path,
                    ..default()
                })
                .set(WindowPlugin {
                    primary_window: Some(Window {
                        title: "Theia — Sidekick Character Lab".into(),
                        resolution: (1600, 1000).into(),
                        ..default()
                    }),
                    ..default()
                }),
        )
        .add_systems(Startup, (setup, ui::setup))
        .add_observer(ui::interact)
        .add_systems(
            Update,
            (
                ui::button_colours,
                stage_character,
                finish_stage,
                combat::update,
                library::update,
                apply_palette,
                apply_meshes,
                apply_morphs,
                orbit,
                ui::labels,
                ui::animation_label,
            )
                .chain(),
        )
        .add_systems(
            PostUpdate,
            combat::preserve_preview_position
                .after(bevy::app::AnimationSystems)
                .before(bevy::transform::TransformSystems::Propagate),
        )
        .add_systems(
            PostUpdate,
            combat::sword_visibility
                .after(bevy::transform::TransformSystems::Propagate)
                .before(bevy::camera::visibility::VisibilitySystems::VisibilityPropagate),
        )
        .add_systems(
            PostUpdate,
            ui::evidence
                .after(bevy::transform::TransformSystems::Propagate)
                .after(bevy::camera::visibility::VisibilitySystems::VisibilityPropagate),
        )
        .run();
}

fn setup(
    mut commands: Commands,
    mut meshes: ResMut<Assets<Mesh>>,
    mut materials: ResMut<Assets<StandardMaterial>>,
    mut images: ResMut<Assets<Image>>,
    cat: Res<Catalogue>,
    lab: Res<Lab>,
) {
    let mut image = Image::new(
        Extent3d {
            width: 32,
            height: 32,
            depth_or_array_layers: 1,
        },
        TextureDimension::D2,
        cat.palette(&lab.look),
        TextureFormat::Rgba8UnormSrgb,
        RenderAssetUsages::default(),
    );
    image.sampler = ImageSampler::nearest();
    let image = images.add(image);
    let material = materials.add(StandardMaterial {
        base_color_texture: Some(image.clone()),
        perceptual_roughness: 0.75,
        cull_mode: None,
        ..default()
    });
    commands.insert_resource(Palette {
        image,
        material,
        revision: lab.revision,
    });
    commands.spawn((
        Camera3d::default(),
        Tonemapping::ReinhardLuminance,
        Transform::from_xyz(0., 1.4, 4.4).looking_at(Vec3::Y, Vec3::Y),
    ));
    commands.spawn((
        DirectionalLight {
            illuminance: 8500.,
            shadow_maps_enabled: true,
            ..default()
        },
        Transform::from_xyz(3., 6., 5.).looking_at(Vec3::Y, Vec3::Y),
    ));
    commands.spawn((
        DirectionalLight {
            illuminance: 3500.,
            ..default()
        },
        Transform::from_xyz(-3., 3., -2.).looking_at(Vec3::Y, Vec3::Y),
    ));
    commands.spawn((
        Mesh3d(meshes.add(Cylinder::new(1.35, 0.06))),
        MeshMaterial3d(materials.add(Color::srgb(0.10, 0.14, 0.18))),
        Transform::from_xyz(0., -0.035, 0.),
    ));
}

fn stage_character(
    mut commands: Commands,
    cat: Res<Catalogue>,
    lab: Res<Lab>,
    server: Res<AssetServer>,
    mut stage: ResMut<Stage>,
) {
    let in_combat = lab.original.is_some();
    if stage.requested_combat == in_combat && stage.requested == lab.look.parts {
        return;
    }
    if let Some(candidate) = stage.candidate.take() {
        commands.entity(candidate.root).despawn();
    }
    let root = commands
        .spawn((Character, Transform::default(), Visibility::Hidden))
        .id();
    let mut scenes = Vec::new();
    let paths: Vec<_> = if in_combat {
        vec![combat::MODEL]
    } else {
        lab.look
            .parts
            .values()
            .map(|id| cat.parts[id].glb.as_str())
            .collect()
    };
    for path in paths {
        let scene: Handle<WorldAsset> = server.load(format!("{path}#Scene0"));

        let entity = commands
            .spawn((WorldAssetRoot(scene.clone()), ChildOf(root)))
            .id();
        scenes.push((entity, scene));
    }
    stage.requested = lab.look.parts.clone();
    stage.requested_combat = in_combat;
    stage.ready = false;
    stage.candidate = Some(Candidate {
        root,
        scenes,
        started: Instant::now(),
    });
}

fn finish_stage(
    mut commands: Commands,
    mut stage: ResMut<Stage>,
    mut lab: ResMut<Lab>,
    instances: Query<&WorldInstance>,
    spawner: Res<WorldInstanceSpawner>,
    server: Res<AssetServer>,
) {
    let Some(candidate) = &stage.candidate else {
        return;
    };
    let failed = candidate.scenes.iter().any(|(_, handle)| {
        server
            .get_load_state(handle.id())
            .is_some_and(|state| state.is_failed())
    });
    if failed || candidate.started.elapsed().as_secs() > 90 {
        let candidate = stage.candidate.take().unwrap();
        commands.entity(candidate.root).despawn();
        lab.status =
            "Import failed or timed out; see terminal. Previous character retained.".into();
        return;
    }
    if !candidate.scenes.iter().all(|(entity, _)| {
        instances
            .get(*entity)
            .is_ok_and(|instance| spawner.instance_is_ready(**instance))
    }) {
        return;
    }
    let candidate = stage.candidate.take().unwrap();
    commands
        .entity(candidate.root)
        .insert(Visibility::Inherited);
    if let Some(old) = stage.active.replace(candidate.root) {
        commands.entity(old).despawn();
    }
    stage.ready = true;
    lab.status = "Ready | right-drag to orbit | wheel to zoom".into();
}

fn apply_palette(
    cat: Res<Catalogue>,
    lab: Res<Lab>,
    mut palette: ResMut<Palette>,
    mut images: ResMut<Assets<Image>>,
) {
    if palette.revision != lab.revision {
        if let Some(mut image) = images.get_mut(&palette.image) {
            image.data = Some(cat.palette(&lab.look));
        }
        palette.revision = lab.revision;
    }
}
fn apply_meshes(
    mut commands: Commands,
    meshes: Query<Entity, Added<Mesh3d>>,
    parents: Query<&ChildOf>,
    characters: Query<(), With<Character>>,
    palette: Res<Palette>,
    names: Query<&Name>,
) {
    for entity in &meshes {
        let mut ancestor = entity;
        while let Ok(parent) = parents.get(ancestor) {
            if names
                .get(ancestor)
                .is_ok_and(|n| matches!(n.as_str(), "SidekickDemoSword" | "SidekickPreviewWeapon"))
            {
                break;
            }
            ancestor = parent.parent();
            if characters.contains(ancestor) {
                commands
                    .entity(entity)
                    .insert((MeshMaterial3d(palette.material.clone()), NoFrustumCulling));
                break;
            }
        }
    }
}
fn apply_morphs(lab: Res<Lab>, meshes: Res<Assets<Mesh>>, mut weights: Query<&mut MorphWeights>) {
    for mut weights in &mut weights {
        let Some(names) = weights
            .first_mesh()
            .and_then(|h| meshes.get(h))
            .and_then(Mesh::morph_target_names)
        else {
            continue;
        };
        for (value, name) in weights.weights_mut().iter_mut().zip(names) {
            *value = morph_weight(name, &lab.look);
        }
    }
}
fn orbit(
    mut orbit: ResMut<Orbit>,
    buttons: Res<ButtonInput<MouseButton>>,
    motion: Res<AccumulatedMouseMotion>,
    scroll: Res<AccumulatedMouseScroll>,
    mut camera: Query<&mut Transform, With<Camera3d>>,
) {
    if buttons.pressed(MouseButton::Right) {
        orbit.yaw -= motion.delta.x * 0.006;
        orbit.pitch = (orbit.pitch + motion.delta.y * 0.005).clamp(-0.6, 0.9);
    }
    orbit.distance = (orbit.distance * (-scroll.delta.y * 0.08).exp()).clamp(1.2, 10.);
    let position = orbit.target
        + Vec3::new(
            orbit.yaw.sin() * orbit.pitch.cos(),
            orbit.pitch.sin(),
            orbit.yaw.cos() * orbit.pitch.cos(),
        ) * orbit.distance;
    for mut transform in &mut camera {
        *transform = Transform::from_translation(position).looking_at(orbit.target, Vec3::Y);
    }
}
