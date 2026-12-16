//! Isolated, offline Sidekick import/customisation lab. See docs/assets/SIDEKICK_LAB.md.
#[path = "sidekick_lab/combat.rs"]
mod combat;
#[path = "sidekick_lab/library.rs"]
mod library;
#[path = "sidekick_lab/model.rs"]
pub(crate) mod model;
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
pub(crate) struct Config {
    pub(crate) assets: PathBuf,
    pub(crate) save: PathBuf,
    pub(crate) evidence: PathBuf,
    pub(crate) customiser: bool,
}
#[derive(Resource)]
pub(crate) struct Lab {
    pub(crate) look: Look,
    pub(crate) preview_parts: Option<BTreeMap<u8, String>>,
    original: Option<Look>,
    pub(crate) slot: u8,
    property: usize,
    all_packs: bool,
    pub(crate) status: String,
    pub(crate) revision: u64,
    captures: u32,
}
impl Lab {
    #[allow(dead_code)]
    pub(crate) fn player(look: Look) -> Self {
        Self {
            look,
            preview_parts: None,
            original: None,
            slot: 38,
            property: 0,
            all_packs: false,
            status: String::new(),
            revision: 1,
            captures: 0,
        }
    }
}

#[derive(Resource)]
pub(crate) struct Palette {
    image: Handle<Image>,
    material: Handle<StandardMaterial>,
    revision: u64,
    polygon: Option<PolygonPalette>,
}
impl Palette {
    #[allow(dead_code)]
    pub(crate) fn player(image: Handle<Image>, material: Handle<StandardMaterial>) -> Self {
        Self {
            image,
            material,
            revision: 0,
            polygon: None,
        }
    }

    pub(crate) fn material(&self, polygon: bool) -> Handle<StandardMaterial> {
        if polygon && let Some(palette) = &self.polygon {
            return palette.material.clone();
        }
        self.material.clone()
    }
}
struct PolygonPalette {
    image: Handle<Image>,
    material: Handle<StandardMaterial>,
    base: Vec<u8>,
    mask: Vec<u8>,
    colours: [Option<[u8; 3]>; 12],
}
impl PolygonPalette {
    fn pixels(&self) -> Vec<u8> {
        let mut pixels = self.base.clone();
        for (pixel, &channel) in pixels.as_chunks_mut::<4>().0.iter_mut().zip(&self.mask) {
            if let Some(rgb) = self.colours[usize::from(channel)] {
                pixel[..3].copy_from_slice(&rgb);
            }
        }
        pixels
    }
}
#[derive(Component)]
struct Character;
#[derive(Component)]
struct OrbitCamera;
#[derive(Component)]
struct CharacterMesh;
#[derive(Component)]
struct ModularAnimationSource;
#[derive(Component)]
struct CustomiserIdle {
    model: Handle<Gltf>,
    bind_arms: Option<[(Entity, Quat); 2]>,
}
#[derive(Resource, Default)]
pub(crate) struct Stage {
    requested: BTreeMap<u8, String>,
    requested_combat: bool,
    active: Option<Entity>,
    candidate: Option<Candidate>,
    pub(crate) ready: bool,
    meshes: usize,
}
struct Candidate {
    root: Entity,
    scenes: Vec<(Entity, Handle<WorldAsset>)>,
    started: Instant,
}
#[derive(Resource)]
pub(crate) struct Orbit {
    pub(crate) yaw: f32,
    pub(crate) pitch: f32,
    pub(crate) distance: f32,
    pub(crate) target: Vec3,
}

#[allow(dead_code)]
fn main() {
    run(std::env::args().skip(1), None);
}

pub(crate) fn run(mut args: impl Iterator<Item = String>, install: Option<fn(&mut App)>) {
    let customiser = install.is_some();
    let root = if customiser {
        "build/sidekick-customiser"
    } else {
        "build/sidekick-lab"
    };
    let mut config = Config {
        assets: PathBuf::from(root).join("art"),
        save: PathBuf::from(root).join("look.json"),
        evidence: PathBuf::from(root).join("native"),
        customiser,
    };
    let mut start_combat = false;
    while let Some(arg) = args.next() {
        if arg == "--combat" && !customiser {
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
    assert!(cat.properties.iter().all(|p| {
        p.polygon
            .as_ref()
            .is_none_or(|colour| (1..=9).contains(&colour.channel))
    }));
    assert!(!cat.packs.is_empty() && !cat.presets.is_empty());
    if customiser {
        for faction in model::Faction::ALL {
            assert_eq!(
                cat.races
                    .iter()
                    .filter(|race| race.faction == faction)
                    .count(),
                4,
                "Prepare the Sidekick catalogue with four {} races first",
                faction.label()
            );
        }
        assert!(cat.races.iter().all(|race| {
            !race.id.is_empty()
                && !race.name.is_empty()
                && race.height.is_finite()
                && race.height > 0.
                && cat.presets.iter().any(|preset| preset.id == race.preset)
        }));
    }
    let starter = cat.look(cat.editor_preset_index());
    let look = if start_combat && !starter.uses_polygon_parts() {
        let preset = cat
            .combat_preset_index()
            .expect("Prepare the animated preview preset");
        cat.look(preset)
    } else {
        starter.clone()
    };
    cat.validate(&look).unwrap();
    let property = look
        .parts
        .get(&1)
        .and_then(|part| cat.parts[part].colour_ids.first())
        .and_then(|id| {
            cat.properties
                .iter()
                .position(|property| property.id == *id)
        })
        .unwrap_or_default();
    let asset_path = config.assets.to_string_lossy().into_owned();
    let mut app = App::new();
    app.insert_resource(config)
        .insert_resource(cat)
        .insert_resource(Lab {
            look,
            preview_parts: None,
            original: start_combat.then_some(starter),
            slot: if customiser { 38 } else { 1 },
            property,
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
            pitch: if customiser { 0. } else { 0.08 },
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
                        title: if customiser {
                            "Theia — Sidekick Character Customisation"
                        } else {
                            "Theia — Sidekick Character Lab"
                        }
                        .into(),
                        resolution: (1600, 1000).into(),
                        ..default()
                    }),
                    ..default()
                }),
        )
        .add_systems(Startup, setup)
        .add_observer(ui::interact)
        .add_systems(
            Update,
            (
                ui::button_colours,
                stage_character,
                finish_stage,
                start_customiser_idle,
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
            (combat::preserve_preview_position, combat::copy_modular_pose)
                .chain()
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
        );
    if let Some(install) = install {
        install(&mut app);
    } else {
        app.add_systems(Startup, ui::setup);
    }
    app.run();
}

fn setup(
    mut commands: Commands,
    mut meshes: ResMut<Assets<Mesh>>,
    mut materials: ResMut<Assets<StandardMaterial>>,
    mut images: ResMut<Assets<Image>>,
    config: Res<Config>,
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
    let polygon = cat.polygon_palette.as_ref().map(|size| {
        let base = std::fs::read(config.assets.join("polygon-palette.rgba"))
            .expect("Read the POLYGON palette");
        let mask = std::fs::read(config.assets.join("polygon-palette.mask"))
            .expect("Read the POLYGON colour mask");
        assert_eq!(mask.len(), size.width as usize * size.height as usize);
        assert_eq!(base.len(), mask.len() * 4);
        assert!(mask.iter().all(|&channel| channel < 12));
        let mut texture = Image::new(
            Extent3d {
                width: size.width,
                height: size.height,
                depth_or_array_layers: 1,
            },
            TextureDimension::D2,
            base.clone(),
            TextureFormat::Rgba8UnormSrgb,
            RenderAssetUsages::default(),
        );
        texture.sampler = ImageSampler::nearest();
        let image = images.add(texture);
        let material = materials.add(StandardMaterial {
            base_color_texture: Some(image.clone()),
            perceptual_roughness: 0.8,
            cull_mode: None,
            ..default()
        });
        let palette = PolygonPalette {
            image,
            material,
            base,
            mask,
            colours: cat.polygon_colours(&lab.look),
        };
        images.get_mut(&palette.image).unwrap().data = Some(palette.pixels());
        palette
    });
    commands.insert_resource(Palette {
        image,
        material,
        revision: lab.revision,
        polygon,
    });
    commands.spawn((
        Camera3d::default(),
        OrbitCamera,
        Camera {
            clear_color: if config.customiser {
                bevy::camera::ClearColorConfig::None
            } else {
                bevy::camera::ClearColorConfig::Default
            },
            ..default()
        },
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
    if !config.customiser {
        commands.spawn((
            Mesh3d(meshes.add(Cylinder::new(1.35, 0.06))),
            MeshMaterial3d(materials.add(Color::srgb(0.10, 0.14, 0.18))),
            Transform::from_xyz(0., -0.035, 0.),
        ));
    }
}

fn stage_character(
    mut commands: Commands,
    cat: Res<Catalogue>,
    lab: Res<Lab>,
    server: Res<AssetServer>,
    config: Res<Config>,
    mut stage: ResMut<Stage>,
) {
    let in_combat = lab.original.is_some();
    let parts = lab.preview_parts.as_ref().unwrap_or(&lab.look.parts);
    if stage.requested_combat == in_combat && &stage.requested == parts {
        return;
    }
    let preview = lab.preview_parts.as_ref().map(|parts| Look {
        parts: parts.clone(),
        ..lab.look.clone()
    });
    let look = preview.as_ref().unwrap_or(&lab.look);
    if let Some(candidate) = stage.candidate.take() {
        commands.entity(candidate.root).despawn();
    }
    let root = commands
        .spawn((Character, Transform::default(), Visibility::Hidden))
        .id();
    let mut scenes = Vec::new();
    let modular = look.uses_polygon_parts();
    let paths: Vec<_> = if in_combat && !modular {
        vec![combat::MODEL]
    } else {
        look.parts
            .iter()
            .filter(|(slot, _)| cat.slot_is_visible(look, **slot))
            .map(|(_, id)| cat.part_mesh(look, id))
            .collect()
    };
    for path in paths
        .into_iter()
        .chain((in_combat && modular).then_some(combat::MODEL))
    {
        let scene: Handle<WorldAsset> = server.load(format!("{path}#Scene0"));

        let entity = commands
            .spawn((WorldAssetRoot(scene.clone()), ChildOf(root)))
            .id();
        if in_combat && modular && path == combat::MODEL {
            commands.entity(entity).insert(ModularAnimationSource);
        }
        scenes.push((entity, scene));
    }
    if config.customiser
        && let Some(race) = cat.races.iter().find(|race| race.preset == lab.look.preset)
    {
        let scene: Handle<WorldAsset> = server.load(format!("{}#Scene0", race.idle));
        let model: Handle<Gltf> = server.load(&race.idle);
        let entity = commands
            .spawn((
                WorldAssetRoot(scene.clone()),
                ChildOf(root),
                ModularAnimationSource,
                CustomiserIdle {
                    model,
                    bind_arms: None,
                },
            ))
            .id();
        scenes.push((entity, scene));
    }
    stage.requested.clone_from(parts);
    stage.requested_combat = in_combat;
    stage.ready = false;
    stage.candidate = Some(Candidate {
        root,
        scenes,
        started: Instant::now(),
    });
}

fn start_customiser_idle(
    mut commands: Commands,
    mut graphs: ResMut<Assets<AnimationGraph>>,
    models: Res<Assets<Gltf>>,
    children: Query<&Children>,
    mut sources: Query<(Entity, &mut CustomiserIdle)>,
    joints: Query<(&Name, &Transform)>,
    mut players: Query<&mut AnimationPlayer, Without<AnimationGraphHandle>>,
) {
    for (source, mut idle) in &mut sources {
        if idle.bind_arms.is_some() {
            continue;
        }
        let Some(clip) = models
            .get(&idle.model)
            .and_then(|gltf| gltf.named_animations.get("Idle"))
        else {
            continue;
        };
        let [Some(left), Some(right)] = ["upperarm_l", "upperarm_r"].map(|arm| {
            children.iter_descendants(source).find_map(|entity| {
                let (name, transform) = joints.get(entity).ok()?;
                (name.as_str() == arm).then_some((entity, transform.rotation))
            })
        }) else {
            continue;
        };
        let Some(entity) = children
            .iter_descendants(source)
            .find(|e| players.contains(*e))
        else {
            continue;
        };
        idle.bind_arms = Some([left, right]);
        let (graph, node) = AnimationGraph::from_clip(clip.clone());
        players.get_mut(entity).unwrap().play(node).repeat();
        commands
            .entity(entity)
            .insert(AnimationGraphHandle(graphs.add(graph)));
    }
}

fn finish_stage(
    mut commands: Commands,
    mut stage: ResMut<Stage>,
    mut lab: ResMut<Lab>,
    instances: Query<(&WorldInstance, Option<&CustomiserIdle>)>,
    spawner: Res<WorldInstanceSpawner>,
    server: Res<AssetServer>,
    transforms: Query<&Transform>,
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
        instances.get(*entity).is_ok_and(|(instance, idle)| {
            spawner.instance_is_ready(**instance)
                    // Scene readiness can precede the first sampled animation frame.
                    && idle.is_none_or(|idle| {
                        idle.bind_arms.is_some_and(|arms| {
                            arms.iter().all(|(entity, bind)| {
                                transforms.get(*entity).is_ok_and(|transform| {
                                    transform.rotation.angle_between(*bind) > 0.01
                                })
                            })
                        })
                    })
        })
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

pub(crate) fn apply_palette(
    cat: Res<Catalogue>,
    lab: Res<Lab>,
    mut palette: ResMut<Palette>,
    mut images: ResMut<Assets<Image>>,
) {
    if palette.revision != lab.revision {
        if let Some(mut image) = images.get_mut(&palette.image) {
            image.data = Some(cat.palette(&lab.look));
        }
        if let Some(polygon) = &mut palette.polygon {
            let colours = cat.polygon_colours(&lab.look);
            if polygon.colours != colours
                && let Some(mut image) = images.get_mut(&polygon.image)
            {
                polygon.colours = colours;
                image.data = Some(polygon.pixels());
            }
        }
        palette.revision = lab.revision;
    }
}
fn apply_meshes(
    mut commands: Commands,
    meshes: Query<Entity, Added<Mesh3d>>,
    parents: Query<&ChildOf>,
    characters: Query<(), With<Character>>,
    sources: Query<(), With<ModularAnimationSource>>,
    palette: Res<Palette>,
    names: Query<&Name>,
) {
    for entity in &meshes {
        let mut ancestor = entity;
        while let Ok(parent) = parents.get(ancestor) {
            if names
                .get(ancestor)
                .is_ok_and(|name| name.as_str() == "PolygonConvertedPart")
            {
                let mut mesh = commands.entity(entity);
                mesh.insert((CharacterMesh, NoFrustumCulling));
                if let Some(polygon) = &palette.polygon {
                    mesh.insert(MeshMaterial3d(polygon.material.clone()));
                }
                break;
            }
            if names.get(ancestor).is_ok_and(|n| {
                matches!(
                    n.as_str(),
                    "SidekickDemoSword"
                        | "SidekickPreviewWeapon"
                        | "PolygonHeadwearFit"
                        | "PolygonTorsoFit"
                )
            }) {
                break;
            }
            ancestor = parent.parent();
            if sources.contains(ancestor) {
                commands.entity(entity).insert(Visibility::Hidden);
                break;
            }
            if characters.contains(ancestor) {
                commands.entity(entity).insert((
                    MeshMaterial3d(palette.material(false)),
                    NoFrustumCulling,
                    CharacterMesh,
                ));
                break;
            }
        }
    }
}
fn apply_morphs(
    lab: Res<Lab>,
    catalogue: Res<Catalogue>,
    meshes: Res<Assets<Mesh>>,
    mut weights: Query<&mut MorphWeights>,
) {
    let muscle = catalogue.muscle_weight(&lab.look);
    for mut weights in &mut weights {
        let Some(names) = weights
            .first_mesh()
            .and_then(|h| meshes.get(h))
            .and_then(Mesh::morph_target_names)
        else {
            continue;
        };
        for (value, name) in weights.weights_mut().iter_mut().zip(names) {
            *value = morph_weight(name, &lab.look, muscle);
        }
    }
}
fn orbit(
    mut orbit: ResMut<Orbit>,
    config: Res<Config>,
    windows: Query<&Window>,
    buttons: Res<ButtonInput<MouseButton>>,
    motion: Res<AccumulatedMouseMotion>,
    scroll: Res<AccumulatedMouseScroll>,
    mut camera: Query<&mut Transform, With<OrbitCamera>>,
) {
    let over_preview = !config.customiser
        || windows.single().is_ok_and(|window| {
            window.cursor_position().is_some_and(|p| {
                p.x > window.width() * 0.25
                    && p.x < window.width() * 0.73
                    && p.y > 80.
                    && p.y < window.height() - 84.
            })
        });
    if over_preview && buttons.pressed(MouseButton::Right) {
        orbit.yaw -= motion.delta.x * 0.006;
        if !config.customiser {
            orbit.pitch = (orbit.pitch + motion.delta.y * 0.005).clamp(-0.6, 0.9);
        }
    }
    if over_preview {
        orbit.distance = (orbit.distance * (-scroll.delta.y * 0.08).exp()).clamp(1.2, 10.);
    }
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
