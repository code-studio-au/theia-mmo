//! Repeated static placements from the digest-checked GLB. Every primitive has
//! an ordinary, permanently loaded scene instance for GPU readiness. Nearby
//! copies share its mesh and material, leaving collision in the world profile.
mod index;
use super::AuthoredMesh;
use crate::fantasy_ui::graphics::ViewDistance;
use bevy::{
    camera::primitives::Aabb,
    gltf::GltfMesh,
    light::{NotShadowCaster, NotShadowReceiver},
    prelude::*,
};
use serde::Deserialize;
use std::collections::{BTreeMap, HashMap};
use theia_core::coordinates::LocalPosition;

const CELL: f32 = 64.;
const RANGES: [f32; 4] = [192., 320., 512., 768.];
const MAX_INSTANCES: usize = 640_000;
const MAX_RESIDENT_MESHES: usize = 65_536;

// Retain modular walls alongside their towers across the harbour. Small street
// props keep the short range so distant detail cannot consume the mesh budget.
fn ranges(view: ViewDistance, continental: bool) -> [f32; 4] {
    match (view, continental) {
        (ViewDistance::Far, true) => [192., 576., 768., 960.],
        (ViewDistance::Maximum, true) => [192., 704., 1024., 1280.],
        _ => RANGES,
    }
}

// [glTF mesh index, local x, y, z, yaw around +Y in degrees, uniform scale].
#[derive(Clone, Copy, Deserialize)]
struct Instance(usize, f32, f32, f32, f32, f32);

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Manifest {
    schema: u8,
    #[serde(default)]
    daylight: bool,
    instances: Vec<Instance>,
    /// Local x, y, z, luminous power in lumens and range in metres.
    #[serde(default)]
    lights: Vec<[f32; 5]>,
}

#[derive(Clone)]
struct Primitive {
    mesh: Mesh3d,
    material: MeshMaterial3d<StandardMaterial>,
    bounds: Aabb,
    no_cast: bool,
    no_receive: bool,
}
struct Prototype {
    parts: Vec<Primitive>,
    span: f32,
}

#[derive(Clone, Copy, Ord, PartialOrd, Eq, PartialEq)]
struct Cell(i32, i32, usize);

impl Cell {
    fn new(x: f32, z: f32, span: f32) -> Self {
        let tier = [3., 7., 22.].partition_point(|&cut| cut <= span);
        Self((x / CELL).floor() as i32, (z / CELL).floor() as i32, tier)
    }

    fn in_range(self, focus: Vec2, horizon: f32, ranges: [f32; 4], resident: bool) -> bool {
        let centre = (Vec2::new(self.0 as f32, self.1 as f32) + 0.5) * CELL;
        // Keep the outer cells another half-cell to avoid churn along seams.
        let radius = ranges[self.2].min(horizon - CELL) + if resident { CELL } else { CELL * 0.5 };
        centre.distance_squared(focus) <= radius * radius
    }
}

#[derive(Default)]
struct Batch {
    placements: Vec<Instance>,
    meshes: usize,
    lights: Vec<[f32; 5]>,
}

impl Batch {
    fn spawn(
        &self,
        world: &mut World,
        root: Entity,
        prototypes: &BTreeMap<usize, Prototype>,
    ) -> Entity {
        let group = world
            .spawn((ChildOf(root), Transform::default(), Visibility::Inherited))
            .id();
        for &Instance(index, x, y, z, yaw, scale) in &self.placements {
            let pose = Transform::from_xyz(x, y, z)
                .with_rotation(Quat::from_rotation_y(yaw.to_radians()))
                .with_scale(Vec3::splat(scale));
            for part in &prototypes[&index].parts {
                let mut entity = world.spawn((
                    ChildOf(group),
                    part.mesh.clone(),
                    part.material.clone(),
                    part.bounds,
                    pose,
                    crate::terrain_scene::CameraScenery,
                    bevy::picking::mesh_picking::ray_cast::RayCastBackfaces,
                ));
                if part.no_cast {
                    entity.insert(NotShadowCaster);
                }
                if part.no_receive {
                    entity.insert(NotShadowReceiver);
                }
            }
        }
        for &[x, y, z, intensity, range] in &self.lights {
            world.spawn((
                ChildOf(group),
                Transform::from_xyz(x, y, z),
                PointLight {
                    color: Color::srgb(1., 0.72, 0.44),
                    intensity,
                    range,
                    radius: 0.14,
                    shadow_maps_enabled: false,
                    contact_shadows_enabled: false,
                    ..default()
                },
            ));
        }
        group
    }
}

#[derive(Default, Clone, Copy, serde::Serialize)]
pub(super) struct Statistics {
    pub(super) total: usize,
    pub(super) instances: usize,
    pub(super) meshes: usize,
    pub(super) cells: usize,
    pub(super) lights: usize,
}

#[derive(Default)]
pub(super) struct Layer {
    pub(super) continental: bool,
    pending: Option<Manifest>,
    index: Option<index::Index>,
    prototypes: BTreeMap<usize, Prototype>,
    batches: BTreeMap<Cell, Batch>,
    resident: BTreeMap<Cell, Entity>,
    statistics: Statistics,
    root: Option<Entity>,
    last: Option<(Vec2, ViewDistance)>,
}

impl Layer {
    pub(super) fn statistics(&self) -> Statistics {
        self.statistics
    }

    pub(super) fn is_empty(&self) -> bool {
        self.statistics.total == 0
    }

    pub(super) fn read(glb: &[u8]) -> Result<Self, String> {
        // Bevy has loaded these same bytes successfully. Read only the JSON
        // chunk, borrowing extras to avoid a second copy of the binary blob.
        #[derive(Deserialize)]
        struct Header<'a> {
            #[serde(borrow)]
            extras: Option<&'a serde_json::value::RawValue>,
        }
        #[derive(Deserialize)]
        struct Extras {
            theia_dressing: Option<Manifest>,
        }
        let header = glb.get(..20).ok_or("Missing GLB header")?;
        if &header[..4] != b"glTF" || &header[16..] != b"JSON" {
            return Err("Expected a GLB JSON chunk".into());
        }
        let len = u32::from_le_bytes(header[12..16].try_into().unwrap()) as usize;
        let bytes = glb[20..].get(..len).ok_or("Truncated GLB JSON")?;
        let header: Header = serde_json::from_slice(bytes).map_err(|e| e.to_string())?;
        let Some(raw) = header.extras.filter(|s| s.get().starts_with('{')) else {
            return Ok(default());
        };
        let extras: Extras = serde_json::from_str(raw.get())
            .map_err(|e| format!("Invalid GLB dressing manifest: {e}"))?;
        let Some(manifest) = extras.theia_dressing else {
            return Ok(default());
        };
        let total = manifest.instances.len();
        if manifest.schema != 1 || !(1..=MAX_INSTANCES).contains(&total) {
            return Err("Unsupported dressing schema or instance count".into());
        }
        if manifest.lights.len() > 512
            || manifest.lights.iter().any(|&[x, y, z, power, range]| {
                LocalPosition::new([x, y, z]).is_none()
                    || !(1.0..=500_000.).contains(&power)
                    || !(0.5..=32.).contains(&range)
            })
        {
            return Err("Invalid regional light count, position or output".into());
        }
        for &Instance(_, x, y, z, yaw, scale) in &manifest.instances {
            if LocalPosition::new([x, y, z]).is_none()
                || !yaw.is_finite()
                || yaw.abs() > 360_000.
                || !(0.01..=64.).contains(&scale)
            {
                return Err("Invalid dressing pose".into());
            }
        }
        Ok(Self {
            pending: Some(manifest),
            index: index::Index::from_source(bytes),
            statistics: Statistics { total, ..default() },
            ..default()
        })
    }

    fn bind(
        &mut self,
        world: &mut World,
        asset: &Handle<Gltf>,
        manifest: Manifest,
    ) -> Result<(), String> {
        let mut prototypes = HashMap::new();
        let mut query = world.query_filtered::<
            (Entity, &Mesh3d, &MeshMaterial3d<StandardMaterial>, &Aabb),
            With<AuthoredMesh>,
        >();
        for (entity, mesh, material, bounds) in query.iter(world) {
            prototypes.insert(
                mesh.id(),
                Primitive {
                    mesh: mesh.clone(),
                    material: material.clone(),
                    bounds: *bounds,
                    no_cast: world.get::<NotShadowCaster>(entity).is_some(),
                    no_receive: world.get::<NotShadowReceiver>(entity).is_some(),
                },
            );
        }
        let gltf = world
            .resource::<Assets<Gltf>>()
            .get(asset)
            .ok_or("Missing dressing GLB")?;
        let meshes = world.resource::<Assets<GltfMesh>>();
        let mut cells = Vec::with_capacity(manifest.instances.len());
        for &Instance(index, x, _, z, _, scale) in &manifest.instances {
            if let std::collections::btree_map::Entry::Vacant(entry) = self.prototypes.entry(index)
            {
                let mesh = gltf
                    .meshes
                    .get(index)
                    .and_then(|id| meshes.get(id))
                    .ok_or_else(|| format!("Missing dressing mesh {index}"))?;
                let mut parts = Vec::new();
                let mut min = Vec3::splat(f32::INFINITY);
                let mut max = Vec3::splat(f32::NEG_INFINITY);
                for primitive in &mesh.primitives {
                    let part = prototypes.get(&primitive.mesh.id()).ok_or_else(|| {
                        format!("Dressing mesh {index} needs a visible scene prototype")
                    })?;
                    min = min.min(part.bounds.min().into());
                    max = max.max(part.bounds.max().into());
                    parts.push(part.clone());
                }
                let span = (max - min).max_element();
                if !span.is_finite() || span <= 0. {
                    return Err(format!("Invalid bounds on dressing mesh {index}"));
                }
                entry.insert(Prototype { parts, span });
            }
            let model = &self.prototypes[&index];
            cells.push(Cell::new(x, z, model.span * scale));
        }
        if let Some(index) = self.index.take() {
            let order = index.order(&cells);
            for rows in order.chunk_by(|&a, &b| cells[a] == cells[b]) {
                let batch = self.batches.entry(cells[rows[0]]).or_default();
                batch.placements.reserve(rows.len());
                for &i in rows {
                    let row = manifest.instances[i];
                    batch.placements.push(row);
                    batch.meshes += self.prototypes[&row.0].parts.len();
                }
            }
        } else {
            for (cell, row) in cells.into_iter().zip(manifest.instances) {
                let batch = self.batches.entry(cell).or_default();
                batch.placements.push(row);
                batch.meshes += self.prototypes[&row.0].parts.len();
            }
        }
        for row @ [x, _, z, _, _] in manifest.lights {
            self.batches
                .entry(Cell::new(x, z, 0.))
                .or_default()
                .lights
                .push(row);
        }
        self.continental &= manifest.daylight;
        if manifest.daylight {
            super::daylight::install(world);
        }
        info!(
            "Authored dressing indexed {} instances in {} cells from {} prototypes",
            self.statistics.total,
            self.batches.len(),
            self.prototypes.len()
        );
        Ok(())
    }

    pub(super) fn hide(&self, world: &mut World) {
        if let Some(root) = self.root {
            world.entity_mut(root).insert(Visibility::Hidden);
        }
    }

    pub(super) fn sync(
        &mut self,
        world: &mut World,
        asset: &Handle<Gltf>,
        translation: Vec3,
        focus: Vec2,
    ) -> Result<(), String> {
        if let Some(manifest) = self.pending.take() {
            self.bind(world, asset, manifest)?;
        }
        // A sibling root keeps copies out of the retained GLB's per-frame
        // readiness and material walks. Only this transform changes on rebases.
        let root = *self.root.get_or_insert_with(|| {
            world
                .spawn((Transform::default(), Visibility::Inherited))
                .id()
        });
        world
            .get_mut::<Transform>(root)
            .ok_or("Missing regional scenery root")?
            .set_if_neq(Transform::from_translation(translation));
        world
            .get_mut::<Visibility>(root)
            .ok_or("Missing regional scenery root")?
            .set_if_neq(Visibility::Inherited);

        let view = world
            .get_resource::<ViewDistance>()
            .copied()
            .unwrap_or_default();
        if self.continental && self.last.is_none_or(|(_, old)| old != view) {
            super::daylight::continental_fog(world, view);
        }
        if self
            .last
            .is_some_and(|(point, old)| old == view && point.distance_squared(focus) < 64.)
        {
            return Ok(());
        }
        self.last = Some((focus, view));
        let horizon = (view.radius() * 128) as f32;
        let ranges = ranges(view, self.continental);
        self.resident.retain(|cell, root| {
            if cell.in_range(focus, horizon, ranges, true) {
                return true;
            }
            world.despawn(*root);
            let batch = &self.batches[cell];
            self.statistics.instances -= batch.placements.len();
            self.statistics.meshes -= batch.meshes;
            self.statistics.lights -= batch.lights.len();
            false
        });
        let [cx, cz] = (focus / CELL).floor().as_ivec2().to_array();
        for (tier, range) in ranges.into_iter().enumerate() {
            let extent = (range.min(horizon) / CELL).ceil() as i32 + 1;
            for x in cx - extent..=cx + extent {
                for z in cz - extent..=cz + extent {
                    let cell = Cell(x, z, tier);
                    if !cell.in_range(focus, horizon, ranges, false)
                        || self.resident.contains_key(&cell)
                    {
                        continue;
                    }
                    let Some(batch) = self.batches.get(&cell) else {
                        continue;
                    };
                    if batch.meshes > MAX_RESIDENT_MESHES - self.statistics.meshes {
                        return Err("Dressing exceeds the local mesh budget".into());
                    }
                    let group = batch.spawn(world, root, &self.prototypes);
                    self.statistics.instances += batch.placements.len();
                    self.statistics.meshes += batch.meshes;
                    self.statistics.lights += batch.lights.len();
                    self.resident.insert(cell, group);
                }
            }
        }
        self.statistics.cells = self.resident.len();
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::{Value, json};

    fn glb(document: Value) -> Vec<u8> {
        let mut bytes = serde_json::to_vec(&document).unwrap();
        bytes.resize(bytes.len().next_multiple_of(4), b' ');
        let mut glb = b"glTF".to_vec();
        glb.extend(2_u32.to_le_bytes());
        glb.extend((20 + bytes.len() as u32).to_le_bytes());
        glb.extend((bytes.len() as u32).to_le_bytes());
        glb.extend(b"JSON");
        glb.extend(bytes);
        glb
    }

    #[test]
    fn optional_dressing_checks_schema_pose_and_instance_shape() {
        for document in [
            json!({}),
            json!({"extras":["unrelated"]}),
            json!({"extras":{"vendor":7}}),
        ] {
            assert!(Layer::read(&glb(document)).unwrap().is_empty());
        }
        let document = |schema, row: Value| {
            glb(json!({
                "extras":{"theia_dressing":{"schema":schema,"instances":[row],"daylight":true}}
            }))
        };
        let row = json!([4, -4096, 1.5, 4096, -135, 0.35]);
        let mut valid = document(1, row.clone());
        assert_eq!(Layer::read(&valid).unwrap().statistics().total, 1);
        valid.pop();
        assert!(Layer::read(&valid).is_err());
        assert!(Layer::read(&document(2, row)).is_err());
        for bad in [
            json!([0, 8193, 0, 0, 90, 1]),
            json!([0, 1, 0, 0, 90, 0]),
            json!([-1, 0, 0, 0, 90, 1]),
            json!([0, 1, 2, 3]),
        ] {
            assert!(Layer::read(&document(1, bad)).is_err());
        }
        let lights = |rows: Vec<[f32; 5]>| {
            glb(json!({"extras":{"theia_dressing":{
                "schema":1,"instances":[[1,0,1,0,0,1]],"lights":rows
            }}}))
        };
        let lamp = [1., 2., 3., 24_000., 5.];
        assert!(Layer::read(&lights(vec![lamp; 512])).is_ok());
        assert!(Layer::read(&lights(vec![lamp; 513])).is_err());
        for row in [
            [8200., 0., 0., 1., 2.],
            [1., 2., 3., 0., 1.],
            [1., 2., 3., 120., 33.],
        ] {
            assert!(Layer::read(&lights(vec![row])).is_err());
        }
    }

    #[test]
    fn range_uses_negative_cells_scale_terrain_horizon_and_hysteresis() {
        assert_eq!(Cell::new(-0.1, 0., 2.).0, -1);
        let small = Cell::new(230., 5., 0.5);
        let eye = Vec2::new(-15., 32.);
        assert!(!small.in_range(eye, 512., RANGES, false));
        assert!(small.in_range(eye, 512., RANGES, true));
        assert!(Cell::new(230., 5., 10.).in_range(eye, 512., RANGES, false));
        let tower = Cell::new(700., 5., 35.);
        assert!(!tower.in_range(eye, 512., RANGES, false));
        assert!(tower.in_range(eye, 1024., RANGES, false));
        let wall = Cell::new(660., 5., 6.);
        assert!(!wall.in_range(eye, 1920., ranges(ViewDistance::Maximum, false), false));
        assert!(!wall.in_range(eye, 1024., ranges(ViewDistance::Far, true), false));
        assert!(wall.in_range(eye, 1920., ranges(ViewDistance::Maximum, true), false));
    }

    #[test]
    fn regional_instances_reuse_assets_and_follow_rebases_without_duplicating_children() {
        let mut layer = Layer::default();
        let mut world = World::new();
        let asset = Handle::default();
        let part = Primitive {
            mesh: default(),
            material: default(),
            bounds: default(),
            no_cast: true,
            no_receive: false,
        };
        layer.prototypes.insert(
            0,
            Prototype {
                parts: vec![part.clone(), part],
                span: 6.,
            },
        );
        for x in [-1200., 1100.] {
            layer.batches.insert(
                Cell::new(x, 20., 6.),
                Batch {
                    placements: vec![Instance(0, x, 12., 20., 90., 1.)],
                    meshes: 2,
                    lights: vec![[x, 14., 20., 40_000., 6.]],
                },
            );
        }
        let focus = Vec2::new(-1200., 20.);
        layer.sync(&mut world, &asset, Vec3::ZERO, focus).unwrap();
        let mut meshes = world.query_filtered::<(Entity, &Transform), (
            With<crate::terrain_scene::CameraScenery>,
            With<NotShadowCaster>,
            Without<AuthoredMesh>,
        )>();
        let originals: Vec<_> = meshes.iter(&world).map(|(id, t)| (id, *t)).collect();
        let mut lights = world.query::<(&PointLight, &Transform)>();
        let (light, _) = lights.single(&world).unwrap();
        assert_eq!(light.intensity, 40_000.);
        assert!(!light.shadow_maps_enabled && !light.contact_shadows_enabled);
        assert_eq!(originals.len(), 2);
        assert!((originals[0].1.rotation * Vec3::Z).abs_diff_eq(Vec3::X, 1e-6));
        let offset = Vec3::new(128., 0., -128.);
        layer.hide(&mut world);
        layer.sync(&mut world, &asset, offset, focus).unwrap();
        let root = layer.root.unwrap();
        assert_eq!(world.get::<Transform>(root).unwrap().translation, offset);
        assert_eq!(world.get::<Visibility>(root), Some(&Visibility::Inherited));
        assert_eq!(
            meshes
                .iter(&world)
                .map(|(id, t)| (id, *t))
                .collect::<Vec<_>>(),
            originals
        );
        layer
            .sync(&mut world, &asset, offset, Vec2::new(1100., 20.))
            .unwrap();
        assert_eq!(layer.statistics().meshes, 2);
        assert_eq!(layer.statistics().instances, 1);
        assert_eq!(layer.statistics().cells, 1);
        assert_eq!(layer.statistics().lights, 1);
        assert_eq!(lights.single(&world).unwrap().1.translation.x, 1100.);
        assert!(originals.iter().all(|(e, _)| world.get_entity(*e).is_err()));
        assert!(meshes.iter(&world).all(|(_, t)| t.translation.x == 1100.));
        layer.sync(&mut world, &asset, offset, Vec2::ZERO).unwrap();
        assert_eq!(meshes.iter(&world).count(), 0);
        assert_eq!(layer.statistics().meshes, 0);
        assert_eq!(layer.statistics().lights, 0);
        assert_eq!(lights.iter(&world).count(), 0);
    }
}
