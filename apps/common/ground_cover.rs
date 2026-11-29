//! Nearby visual grass uses one shared model, anchored to the streamed heightfield.
use bevy::{
    gltf::{GltfMaterial, GltfMesh},
    light::NotShadowCaster,
    prelude::*,
};
use std::{collections::BTreeMap, sync::Arc};
use theia_core::coordinates::ChunkId;

const METRES: f64 = 16.;
const SECTIONS_PER_TILE: i64 = 8;
type Cell = (i64, i64);

#[derive(
    Resource, Clone, Copy, Debug, Default, PartialEq, Eq, serde::Serialize, serde::Deserialize,
)]
#[serde(rename_all = "snake_case")]
pub(crate) enum Quality {
    Off,
    Low,
    #[default]
    Medium,
    High,
}

impl Quality {
    #[allow(dead_code)] // The editor previews the default while the client exposes all choices.
    pub const ALL: [Self; 4] = [Self::Off, Self::Low, Self::Medium, Self::High];
    #[allow(dead_code)]
    pub fn label(self) -> &'static str {
        match self {
            Self::Off => "Off",
            Self::Low => "Low",
            Self::Medium => "Medium",
            Self::High => "High",
        }
    }
    fn divisions(self) -> u32 {
        match self {
            Self::Off => 0,
            Self::Low => 4,
            Self::Medium => 8,
            Self::High => 12,
        }
    }
}

#[derive(Resource, Default)]
pub(crate) struct Focus {
    pub centre: Option<[f64; 2]>,
    pub quality: Quality,
    pub asset: Option<String>,
}

#[derive(Component)]
pub(crate) struct Field {
    pub id: ChunkId,
    offset: Vec3,
    heights: Arc<[f32]>,
    weights: Vec<u8>,
}
impl Field {
    pub fn new(id: ChunkId, offset: Vec3, heights: Arc<[f32]>, mask: &[u8]) -> Self {
        let weights = mask
            .as_chunks::<4>()
            .0
            .iter()
            .take(heights.len())
            .map(|rgba| rgba[0])
            .collect();
        Self {
            id,
            offset,
            heights,
            weights,
        }
    }

    fn sample(&self, x: f32, z: f32) -> (f32, f32) {
        let axis = self.heights.len().isqrt();
        let cells = axis - 1;
        let gx = x * cells as f32 / 128.;
        let gz = z * cells as f32 / 128.;
        let (ix, iz) = ((gx as usize).min(cells - 1), (gz as usize).min(cells - 1));
        let (u, v) = (gx - ix as f32, gz - iz as f32);
        let a = iz * axis + ix;
        let corners = [a, a + 1, a + axis, a + axis + 1];
        let [a, b, c, d] = corners.map(|i| self.heights[i]);
        let height = if u + v <= 1. {
            a + u * (b - a) + v * (c - a)
        } else {
            d + (1. - u) * (c - d) + (1. - v) * (b - d)
        };
        let [a, b, c, d] = corners.map(|i| f32::from(self.weights[i]) / 255.);
        (height, a.lerp(b, u).lerp(c.lerp(d, u), v))
    }
}

struct Section {
    root: Entity,
    tile: Entity,
    count: usize,
}
#[derive(Resource, Default)]
pub(crate) struct Scene {
    model: Option<(String, Handle<Gltf>)>,
    material: Option<Handle<StandardMaterial>>,
    sections: BTreeMap<Cell, Section>,
    quality: Quality,
}
impl Scene {
    #[allow(dead_code)] // Queried by the client playtest.
    pub fn instances(&self) -> usize {
        self.sections.values().map(|s| s.count).sum()
    }
}

pub(crate) fn plugin(app: &mut App) {
    app.init_resource::<Focus>()
        .init_resource::<Scene>()
        .add_systems(
            PostUpdate,
            sync.before(bevy::transform::TransformSystems::Propagate),
        );
}

fn random(seed: u64, channel: u64) -> f32 {
    let mut n = seed.wrapping_add(channel.wrapping_mul(0x9e37_79b9_7f4a_7c15));
    n = (n ^ n >> 30).wrapping_mul(0xbf58_476d_1ce4_e5b9);
    n = (n ^ n >> 27).wrapping_mul(0x94d0_49bb_1331_11eb);
    ((n ^ n >> 31) >> 40) as f32 / 16777216.
}

fn scatter(field: &Field, (x, z): Cell, quality: Quality) -> Vec<Transform> {
    let spacing = METRES as f32 / quality.divisions() as f32;
    let base_x = x.rem_euclid(SECTIONS_PER_TILE) as f32 * METRES as f32;
    let base_z = z.rem_euclid(SECTIONS_PER_TILE) as f32 * METRES as f32;
    let seed = (x as u64).wrapping_mul(0x517c_c1b7_2722_0a95)
        ^ (z as u64).wrapping_mul(0x6eed_0e9d_a4d9_4a4f);
    let mut transforms = Vec::new();
    for j in 0..quality.divisions() {
        for i in 0..quality.divisions() {
            let seed = seed ^ (u64::from(j * 32 + i)).wrapping_mul(0x27d4_eb2f_1656_67c5);
            let x = base_x + (i as f32 + 0.15 + 0.7 * random(seed, 1)) * spacing;
            let z = base_z + (j as f32 + 0.15 + 0.7 * random(seed, 2)) * spacing;
            let (height, grass) = field.sample(x, z);
            let chance = ((grass - 0.5) / 0.43).clamp(0., 1.);
            if random(seed, 3) >= chance {
                continue;
            }
            transforms.push(
                Transform::from_translation(field.offset + Vec3::new(x, height, z))
                    .with_rotation(Quat::from_rotation_y(
                        random(seed, 4) * std::f32::consts::TAU,
                    ))
                    .with_scale(Vec3::splat(0.85 + 0.5 * random(seed, 5))),
            );
        }
    }
    transforms
}

fn sync(
    mut commands: Commands,
    focus: Res<Focus>,
    mut scene: ResMut<Scene>,
    server: Res<AssetServer>,
    (gltfs, meshes): (Res<Assets<Gltf>>, Res<Assets<GltfMesh>>),
    (gltf_materials, mut materials): (Res<Assets<GltfMaterial>>, ResMut<Assets<StandardMaterial>>),
    fields: Query<(Entity, Ref<Field>)>,
) {
    let model_changed = scene.model.as_ref().map(|(path, _)| path) != focus.asset.as_ref();
    if model_changed {
        scene.material = None;
        scene.model = focus
            .asset
            .as_ref()
            .map(|path| (path.clone(), server.load(path)));
    }
    let centre = focus
        .centre
        .filter(|_| focus.quality != Quality::Off)
        .map(|position| {
            let [x, z] = position.map(|metres| (metres / METRES).floor() as i64);
            (x, z)
        });
    let tiles: BTreeMap<_, _> = fields
        .iter()
        .map(|(e, field)| ((field.id.x, field.id.z), (e, field)))
        .collect();
    let tile = |(x, z): Cell| {
        (
            x.div_euclid(SECTIONS_PER_TILE),
            z.div_euclid(SECTIONS_PER_TILE),
        )
    };
    let quality = focus.quality;
    let rebuild = model_changed || scene.quality != quality;
    scene.quality = quality;
    scene.sections.retain(|&cell, section| {
        let keep = !rebuild
            && centre.is_some_and(|(x, z)| cell.0.abs_diff(x) <= 2 && cell.1.abs_diff(z) <= 2)
            && tiles
                .get(&tile(cell))
                .is_some_and(|(e, field)| *e == section.tile && !field.is_changed());
        if !keep && let Ok(mut entity) = commands.get_entity(section.root) {
            entity.try_despawn();
        }
        keep
    });
    let Some((x, z)) = centre else { return };
    let Some(primitive) = scene
        .model
        .as_ref()
        .and_then(|(_, h)| gltfs.get(h))
        .and_then(|gltf| gltf.meshes.first())
        .and_then(|h| meshes.get(h))
        .and_then(|mesh| mesh.primitives.first())
    else {
        return;
    };
    let mesh = primitive.mesh.clone();
    if scene.material.is_none() {
        let Some(source) = primitive
            .material
            .as_ref()
            .and_then(|asset| gltf_materials.get(asset))
        else {
            return;
        };
        scene.material = Some(materials.add(
            bevy::pbr::gltf::standard_material_from_gltf_material(source),
        ));
    }
    let material = scene.material.as_ref().unwrap().clone();
    for z in z - 2..=z + 2 {
        for x in x - 2..=x + 2 {
            let cell = (x, z);
            if scene.sections.contains_key(&cell) {
                continue;
            }
            let Some((tile, field)) = tiles.get(&tile(cell)) else {
                continue;
            };
            let placements = scatter(field, cell, quality);
            let count = placements.len();
            let root = commands
                .spawn((Transform::default(), Visibility::Inherited, ChildOf(*tile)))
                .with_children(|parent| {
                    for transform in placements {
                        parent.spawn((
                            Mesh3d(mesh.clone()),
                            MeshMaterial3d(material.clone()),
                            transform,
                            NotShadowCaster,
                            Pickable::IGNORE,
                        ));
                    }
                })
                .id();
            scene.sections.insert(
                cell,
                Section {
                    root,
                    tile: *tile,
                    count,
                },
            );
        }
    }
}
