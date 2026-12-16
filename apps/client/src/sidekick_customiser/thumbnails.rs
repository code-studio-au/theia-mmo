//! Render visible wardrobe parts into UI textures using the Sidekick palette.
use crate::sidekick_lab::{
    Lab, Palette,
    model::{Catalogue, morph_weight},
};
use bevy::{
    camera::{
        ClearColorConfig, RenderTarget, ScalingMode, primitives::MeshAabb, visibility::RenderLayers,
    },
    gltf::GltfMesh,
    image::TRANSPARENT_IMAGE_HANDLE,
    mesh::morph::MeshMorphWeights,
    prelude::*,
    render::render_resource::TextureFormat,
    ui::{CalculatedClip, UiSystems},
};
use std::{collections::BTreeMap, time::Instant};

const LAYER: usize = 22;

#[derive(Component)]
pub(super) struct PartImage {
    index: usize,
    id: String,
    failed: bool,
}

impl PartImage {
    pub(super) fn new(index: usize, id: &str) -> Self {
        Self {
            index,
            id: id.into(),
            failed: false,
        }
    }
}

#[derive(Default)]
struct Queue {
    job: Option<Job>,
    colours: BTreeMap<u32, [u8; 3]>,
    body: [f32; 3],
    face: [f32; 3],
}

struct Job {
    tile: Entity,
    mesh: Handle<GltfMesh>,
    started: Instant,
    render: Option<Capture>,
}

struct Capture {
    root: Entity,
    target: Handle<Image>,
    frames: u8,
}

pub(super) fn install(app: &mut App) {
    app.add_systems(Startup, lighting)
        .add_systems(PostUpdate, update.after(UiSystems::PostLayout));
}

fn lighting(mut commands: Commands) {
    for (position, lux) in [
        (Vec3::new(3., 6., 5.), 8_500.),
        (Vec3::new(-3., 3., -2.), 3_500.),
    ] {
        commands.spawn((
            DirectionalLight {
                illuminance: lux,
                ..default()
            },
            Transform::from_translation(position).looking_at(Vec3::ZERO, Vec3::Y),
            RenderLayers::layer(LAYER),
        ));
    }
}

type TileQuery<'w, 's> = Query<
    'w,
    's,
    (
        Entity,
        &'static mut PartImage,
        &'static mut ImageNode,
        &'static ComputedNode,
        &'static UiGlobalTransform,
        &'static CalculatedClip,
    ),
>;

#[allow(clippy::too_many_arguments)]
fn update(
    mut commands: Commands,
    mut queue: Local<Queue>,
    game: Option<Res<super::player::Game>>,
    mut tiles: TileQuery,
    lab: Res<Lab>,
    cat: Res<Catalogue>,
    palette: Res<Palette>,
    server: Res<AssetServer>,
    gltf_meshes: Res<Assets<GltfMesh>>,
    mut meshes: ResMut<Assets<Mesh>>,
    mut images: ResMut<Assets<Image>>,
) {
    if queue.colours != lab.look.colours
        || queue.body != lab.look.body
        || queue.face != lab.look.face
    {
        queue.colours.clone_from(&lab.look.colours);
        queue.body = lab.look.body;
        queue.face = lab.look.face;
        for (_, _, mut image, ..) in &mut tiles {
            if image.image != TRANSPARENT_IMAGE_HANDLE {
                image.image = TRANSPARENT_IMAGE_HANDLE;
            }
        }
        if let Some(render) = queue.job.take().and_then(|job| job.render) {
            commands.entity(render.root).despawn();
        }
    }

    if let Some(mut job) = queue.job.take() {
        if let Ok((_, mut tile, mut image, node, transform, clip)) = tiles.get_mut(job.tile)
            && node.size().min_element() > 0.
            && clip.contains_point(transform.translation)
        {
            if let Some(render) = &mut job.render {
                render.frames += 1;
                // Allow the render target, pipelines and meshes to reach the render world.
                if render.frames < 8 {
                    queue.job = Some(job);
                } else {
                    image.image = render.target.clone();
                    commands.entity(render.root).despawn();
                }
            } else if server.is_loaded_with_dependencies(job.mesh.id()) {
                let part = &cat.parts[&tile.id];
                job.render = gltf_meshes.get(&job.mesh).and_then(|mesh| {
                    capture(
                        &mut commands,
                        &mut images,
                        &mut meshes,
                        mesh,
                        part.slot,
                        palette.material(tile.id.starts_with("POLYGON/")),
                        &lab,
                        cat.muscle_weight(&lab.look),
                        node.size().max_element(),
                    )
                });
                if job.render.is_some() {
                    queue.job = Some(job);
                } else {
                    tile.failed = true;
                }
            } else if server.load_state(job.mesh.id()).is_failed()
                || job.started.elapsed().as_secs() >= 10
            {
                tile.failed = true;
            } else {
                queue.job = Some(job);
            }
        } else if let Some(render) = job.render {
            commands.entity(render.root).despawn();
        }
    }

    if queue.job.is_none()
        && let Some((entity, tile, ..)) = tiles
            .iter()
            .filter(|(_, tile, image, node, transform, clip)| {
                !tile.failed
                    && image.image == TRANSPARENT_IMAGE_HANDLE
                    && node.size().min_element() > 0.
                    && clip.contains_point(transform.translation)
            })
            .min_by_key(|(_, tile, ..)| tile.index)
    {
        queue.job = Some(Job {
            tile: entity,
            mesh: server.load(format!(
                "{}{}#Mesh0",
                if game.is_some() { "sidekick://" } else { "" },
                cat.parts[&tile.id].glb
            )),
            started: Instant::now(),
            render: None,
        });
    }
}

#[allow(clippy::too_many_arguments)]
fn capture(
    commands: &mut Commands,
    images: &mut Assets<Image>,
    meshes: &mut Assets<Mesh>,
    mesh: &GltfMesh,
    slot: u8,
    material: Handle<StandardMaterial>,
    lab: &Lab,
    muscle: f32,
    tile_pixels: f32,
) -> Option<Capture> {
    let mut min = Vec3::splat(f32::INFINITY);
    let mut max = Vec3::splat(f32::NEG_INFINITY);
    for primitive in &mesh.primitives {
        let aabb = meshes.get(&primitive.mesh)?.get_aabb()?;
        min = min.min(aabb.min().into());
        max = max.max(aabb.max().into());
    }
    let size = max - min;
    if !size.is_finite() || size.max_element() < f32::EPSILON {
        return None;
    }
    let centre = (min + max) * 0.5;
    let camera =
        Transform::from_translation(angle(slot).normalize() * 3.).looking_at(Vec3::ZERO, Vec3::Y);
    let view_width = size.dot((camera.rotation * Vec3::X).abs());
    let view_height = size.dot((camera.rotation * Vec3::Y).abs());
    let scale = (view_width.max(view_height).max(size.max_element() * 0.35) * 1.14).recip();
    // Render above the tile's physical size so the UI downsamples the silhouette.
    let resolution = (tile_pixels * 2.).ceil().clamp(256., 768.) as u32;
    let target = images.add(Image::new_target_texture(
        resolution,
        resolution,
        TextureFormat::Rgba8UnormSrgb,
        None,
    ));
    let root = commands
        .spawn((Transform::default(), Visibility::default()))
        .with_children(|preview| {
            preview.spawn((
                crate::frontend::PreviewCamera,
                Camera3d::default(),
                Msaa::Sample4,
                Camera {
                    order: -10,
                    clear_color: ClearColorConfig::Custom(Color::srgb(0.047, 0.076, 0.103)),
                    ..default()
                },
                RenderTarget::Image(target.clone().into()),
                Projection::Orthographic(OrthographicProjection {
                    scaling_mode: ScalingMode::FixedVertical {
                        viewport_height: 1.,
                    },
                    ..OrthographicProjection::default_3d()
                }),
                bevy::core_pipeline::tonemapping::Tonemapping::ReinhardLuminance,
                RenderLayers::layer(LAYER),
                camera,
            ));
            for primitive in &mesh.primitives {
                // Preview the model-space mesh without an animated skeleton.
                let mut mesh = meshes.get(&primitive.mesh).unwrap().clone();
                mesh.remove_attribute(Mesh::ATTRIBUTE_JOINT_INDEX);
                mesh.remove_attribute(Mesh::ATTRIBUTE_JOINT_WEIGHT);
                let weights = mesh
                    .morph_target_names()
                    .map(|names| MeshMorphWeights::Value {
                        weights: names
                            .iter()
                            .map(|name| morph_weight(name, &lab.look, muscle))
                            .collect(),
                    });
                let mut entity = preview.spawn((
                    Mesh3d(meshes.add(mesh)),
                    MeshMaterial3d(material.clone()),
                    Transform::from_translation(-centre * scale).with_scale(Vec3::splat(scale)),
                    RenderLayers::layer(LAYER),
                ));
                if let Some(weights) = weights {
                    entity.insert(weights);
                }
            }
        })
        .id();
    Some(Capture {
        root,
        target,
        frames: 0,
    })
}

fn angle(slot: u8) -> Vec3 {
    match slot {
        7 | 11 | 13 | 15 | 27 | 29 => Vec3::new(1.1, 0.25, 1.),
        8 | 12 | 14 | 16 | 28 | 30 => Vec3::new(-1.1, 0.25, 1.),
        24 | 26 | 31 | 32 => Vec3::new(0.32, 0.2, -1.),
        _ => Vec3::new(0.38, 0.22, 1.),
    }
}
