//! Read-only copies in the editor viewport. Reuse the mesh and material of
//! an ordinary loaded scene, never its authoring ID, handles or collision.
use super::*;
use std::{collections::BTreeSet, sync::Arc};

const CELL: f32 = 48.;
const RANGES: [f32; 3] = [160., 288., 448.];
const MAX_MESHES: usize = 16_384;
const MAX_TRIANGLES: u64 = 8_000_000;

#[derive(Clone, Copy, Ord, PartialOrd, Eq, PartialEq)]
struct Cell(i32, i32, usize);

impl Cell {
    fn new(position: Vec3, span: f32) -> Self {
        let tier = [3., 9.].partition_point(|&limit| span >= limit);
        Self(
            (position.x / CELL).floor() as i32,
            (position.z / CELL).floor() as i32,
            tier,
        )
    }

    fn distance(self, focus: Vec2) -> f32 {
        let centre = (Vec2::new(self.0 as f32, self.1 as f32) + 0.5) * CELL;
        centre.distance_squared(focus)
    }
}

struct Part {
    mesh: Mesh3d,
    material: MeshMaterial3d<StandardMaterial>,
    local: Transform,
}

#[derive(Default)]
struct Batch {
    poses: Vec<(usize, Transform)>,
    triangles: u64,
}

#[derive(Default)]
pub(crate) struct Preview {
    source: Option<Arc<regional_layer::Layer>>,
    roots: Vec<Entity>,
    parts: Vec<Vec<Part>>,
    cells: BTreeMap<Cell, Batch>,
    resident: BTreeMap<Cell, Entity>,
    last: Option<Vec2>,
}

impl Preview {
    fn clear(&mut self, commands: &mut Commands) {
        for (_, entity) in std::mem::take(&mut self.resident) {
            commands.entity(entity).despawn();
        }
        self.last = None;
    }

    fn index(
        &mut self,
        commands: &mut Commands,
        layer: &Arc<regional_layer::Layer>,
        zone: &Zone,
        library: &scenery_library::Library,
        scene: &Scene,
    ) {
        // The editor may replace or delete the scene used as a prototype.
        // Ordinary drag/paint edits leave these bindings unchanged.
        let mut prototypes = BTreeMap::new();
        let mut roots = Vec::new();
        for placement in &zone.scenery {
            if let Some(asset) = library.assets.get(&placement.asset)
                && let Some(&(entity, _)) = scene.roots.get(&placement.id)
                && let std::collections::btree_map::Entry::Vacant(slot) =
                    prototypes.entry(placement.asset.as_str())
            {
                slot.insert((roots.len(), &asset.entry));
                roots.push(entity);
            }
        }
        if self.source.as_ref().is_some_and(|s| Arc::ptr_eq(s, layer)) && self.roots == roots {
            return;
        }
        self.clear(commands);
        self.source = Some(layer.clone());
        self.parts = (0..roots.len()).map(|_| Vec::new()).collect();
        self.roots = roots;
        self.cells.clear();
        if let Err(reason) = layer.visit(zone, &prototypes, |index, entry, pose, _| {
            let [lo, hi] = entry.bounds.map(|p| Vec3::from_array(p.map(|v| v as f32)));
            let key = Cell::new(pose.translation, (hi - lo).max_element() * pose.scale.x);
            let batch = self.cells.entry(key).or_default();
            batch.triangles += entry.triangles as u64;
            batch.poses.push((index, pose));
        }) {
            self.cells.clear();
            warn!("Regional scenery unavailable in viewport: {reason}");
        }
    }

    fn present(&mut self, commands: &mut Commands, focus: Vec2) {
        if self
            .last
            .is_some_and(|old| old.distance_squared(focus) < 12. * 12.)
        {
            return;
        }
        self.last = Some(focus);
        let mut nearby = Vec::new();
        for key in self.cells.keys() {
            let distance = key.distance(focus);
            let margin = if self.resident.contains_key(key) {
                CELL
            } else {
                CELL * 0.5
            };
            if distance <= (RANGES[key.2] + margin).powi(2) {
                nearby.push((distance, *key));
            }
        }
        nearby.sort_by(|a, b| a.0.total_cmp(&b.0));
        let (mut meshes, mut triangles) = (0, 0);
        let mut selected = BTreeSet::new();
        for (_, key) in nearby {
            let batch = &self.cells[&key];
            if triangles + batch.triangles > MAX_TRIANGLES
                || batch
                    .poses
                    .iter()
                    .any(|(slot, _)| self.parts[*slot].is_empty())
            {
                continue;
            }
            let count = batch
                .poses
                .iter()
                .map(|(slot, _)| self.parts[*slot].len())
                .sum::<usize>();
            if meshes + count <= MAX_MESHES {
                meshes += count;
                triangles += batch.triangles;
                selected.insert(key);
            }
        }
        self.resident.retain(|key, root| {
            if selected.contains(key) {
                return true;
            }
            commands.entity(*root).despawn();
            false
        });
        for key in selected {
            if self.resident.contains_key(&key) {
                continue;
            }
            let root = commands
                .spawn((Transform::IDENTITY, Visibility::Inherited))
                .id();
            for (slot, pose) in &self.cells[&key].poses {
                for part in &self.parts[*slot] {
                    commands.spawn((
                        ChildOf(root),
                        part.mesh.clone(),
                        part.material.clone(),
                        pose.mul_transform(part.local),
                        Pickable::IGNORE,
                    ));
                }
            }
            self.resident.insert(key, root);
        }
    }
}

#[allow(clippy::too_many_arguments)]
pub(crate) fn sync(
    mut commands: Commands,
    session: Res<Session>,
    view: Res<View>,
    scene: Res<Scene>,
    library: Res<scenery_library::Library>,
    children: Query<&Children>,
    nodes: Query<(&ChildOf, &Transform)>,
    meshes: Query<(&Mesh3d, &MeshMaterial3d<StandardMaterial>)>,
    mut preview: Local<Preview>,
) {
    let zone = session.editor.zone();
    let Some(layer) = library
        .regional_layer
        .as_ref()
        .filter(|layer| layer.matches(zone))
    else {
        if preview.source.is_some() {
            preview.clear(&mut commands);
            *preview = Preview::default();
        }
        return;
    };
    if scene.is_changed() || library.is_changed() || preview.source.is_none() {
        preview.index(&mut commands, layer, zone, &library, &scene);
    }
    let focus = if let Some(play) = &session.play {
        Vec3::from_array(play.feet.metres())
    } else if view.distance > 768. {
        preview.clear(&mut commands);
        return;
    } else {
        view.target
    };
    // Bevy spawns the descendants of a loaded GLB together. Resolve each
    // prototype once, preserving local offsets and ignoring its editable pose.
    for slot in 0..preview.roots.len() {
        if !preview.parts[slot].is_empty() {
            continue;
        }
        let root = preview.roots[slot];
        for entity in children.iter_descendants(root) {
            let Ok((mesh, material)) = meshes.get(entity) else {
                continue;
            };
            let mut local = Transform::IDENTITY;
            let mut child = entity;
            while child != root {
                let Ok((parent, transform)) = nodes.get(child) else {
                    break;
                };
                local = transform.mul_transform(local);
                child = parent.parent();
            }
            if child == root {
                preview.parts[slot].push(Part {
                    mesh: mesh.clone(),
                    material: material.clone(),
                    local,
                });
                preview.last = None;
            }
        }
    }
    preview.present(&mut commands, focus.xz());
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn regional_copies_follow_focus_without_authoring_or_picking() {
        let mut world = World::new();
        let mut preview = Preview {
            parts: vec![vec![Part {
                mesh: Mesh3d(default()),
                material: MeshMaterial3d(default()),
                local: Transform::from_xyz(1., 0., 0.),
            }]],
            ..default()
        };
        // Include one cell which exceeds each budget independently.
        for (x, count, triangles) in [
            (12., 1, 250),
            (100., MAX_MESHES + 1, 1),
            (150., 1, MAX_TRIANGLES + 1),
            (900., 2, 200),
        ] {
            let pose = Transform::from_xyz(x, 0., 0.).with_scale(Vec3::splat(2.));
            preview.cells.insert(
                Cell::new(pose.translation, 1.),
                Batch {
                    poses: vec![(0, pose); count],
                    triangles,
                },
            );
        }
        preview.present(&mut world.commands(), Vec2::ZERO);
        world.flush();
        let mut query = world.query_filtered::<(&Transform, &Pickable), With<Mesh3d>>();
        let (pose, pickable) = query.single(&world).unwrap();
        assert_eq!(pose.translation, Vec3::X * 14.);
        assert!(!pickable.is_hoverable);
        assert!(world.query::<&SceneryRoot>().iter(&world).next().is_none());
        preview.present(&mut world.commands(), Vec2::X * 900.);
        world.flush();
        assert_eq!(query.iter(&world).count(), 2);
        preview.clear(&mut world.commands());
        world.flush();
        assert_eq!(query.iter(&world).count(), 0);
    }

    #[test]
    fn regional_index_uses_checked_local_poses_and_invalidates_on_prototype_removal() {
        let (session, library) = transform_target::tests::fixture([256., 0., 256.]);
        let mut zone = session.editor.zone().clone();
        zone.schema = 20;
        zone.imported_terrain = Some(
            serde_json::from_value(json!({
                "package":"ground","identity":vec![5_u8; 32],
                "bounds":[[0,0],[512,512]],"cells":64
            }))
            .unwrap(),
        );
        let layer: Arc<regional_layer::Layer> = Arc::new(
            serde_json::from_value(json!({
                "schema":1, "origin":[256,0,256], "terrain_identity":vec![5_u8;32],
                "assets":["theia.test.arch"],"instances":[[0,120,17,-3,88,1.25]],"objects":[]
            }))
            .unwrap(),
        );
        assert!(layer.matches(&zone));
        let mut world = World::new();
        let mut scene = Scene::default();
        scene
            .roots
            .insert(1, (world.spawn_empty().id(), "fixture".into()));
        let mut preview = Preview::default();
        preview.index(&mut world.commands(), &layer, &zone, &library, &scene);
        let pose = preview.cells.values().next().unwrap().poses[0].1;
        assert_eq!(pose.translation, Vec3::new(120., 17., -3.));
        assert_eq!(pose.scale, Vec3::splat(1.25));
        scene.roots.clear();
        preview.index(&mut world.commands(), &layer, &zone, &library, &scene);
        assert!(preview.cells.is_empty());
        zone.origin[0] += 10.;
        assert!(!layer.matches(&zone));
    }
}
