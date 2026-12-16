//! Indexed tree collision for imported terrain. Each occupied cell is one
//! immutable Avian compound. Patches borrow its shared shapes, and the offline
//! navigation baker sees the same convex surfaces as movement and camera casts.
use crate::{
    Result,
    physics::{CAMERA, PlacedCollider, SOLID},
};
use avian3d::prelude::{Collider, SimpleCollider};
use bevy::prelude::{Quat, Vec3};
use std::collections::BTreeMap;

const CELL: f32 = 64.;
const MAX_RADIUS: f32 = 4.;
const MAX_TRUNKS: usize = 350_000;
const MAX_PER_CELL: usize = 256;
const MAX_SHAPES: usize = 16_384;

fn cell(x: f32) -> i32 {
    (x / CELL).floor() as i32
}

// The nav baker supports convex polyhedra. An upright octagon preserves
// rounded corners for movement while keeping the bake to 28 triangles.
fn prism(radius: f32, height: f32) -> Result<Collider> {
    use std::f32::consts::FRAC_1_SQRT_2 as D;
    let ring = [
        (1., 0.),
        (D, D),
        (0., 1.),
        (-D, D),
        (-1., 0.),
        (-D, -D),
        (0., -1.),
        (D, -D),
    ];
    let points: [Vec3; 16] = std::array::from_fn(|i| {
        let (x, z) = ring[i % 8];
        Vec3::new(x * radius, if i < 8 { 0. } else { height }, z * radius)
    });
    Collider::convex_hull(&points).ok_or_else(|| "Invalid trunk prism".into())
}

pub(crate) struct Index {
    cells: BTreeMap<[i32; 2], PlacedCollider>,
}

impl Index {
    pub(super) fn compile(
        rows: Vec<[f32; 5]>,
        regional: bool,
        bounds: [[f32; 2]; 2],
    ) -> Result<Self> {
        if rows.len() > MAX_TRUNKS || (!regional && !rows.is_empty()) {
            return Err("Trunks require a bounded regional profile".into());
        }
        let mut bins = BTreeMap::<_, Vec<_>>::new();
        for row @ [x, y, z, radius, height] in rows {
            if !row.iter().all(|n| n.is_finite())
                || !(0.05..=MAX_RADIUS).contains(&radius)
                || !(0.1..=96.).contains(&height)
                || y < -4095.
                || y + height > 4095.
                || x - radius < bounds[0][0]
                || z - radius < bounds[0][1]
                || x + radius > bounds[1][0]
                || z + radius > bounds[1][1]
            {
                return Err(format!("Invalid regional trunk {row:?}").into());
            }
            let key = [cell(x), cell(z)];
            let bin = bins.entry(key).or_default();
            if bin.len() >= MAX_PER_CELL {
                return Err(format!("Too many trunks in regional cell {key:?}").into());
            }
            bin.push(row);
        }

        let mut cells = BTreeMap::new();
        let mut shapes = BTreeMap::new();
        for (key, rows) in bins {
            let center = Vec3::new(key[0] as f32 * CELL, 0., key[1] as f32 * CELL);
            let mut parts = Vec::with_capacity(rows.len());
            for [x, y, z, radius, height] in rows {
                let size = [radius.to_bits(), height.to_bits()];
                if let std::collections::btree_map::Entry::Vacant(slot) = shapes.entry(size) {
                    slot.insert(prism(radius, height)?);
                    if shapes.len() > MAX_SHAPES {
                        return Err("Too many distinct regional trunk dimensions".into());
                    }
                }
                parts.push((
                    Vec3::new(x, y, z) - center,
                    Quat::IDENTITY,
                    shapes[&size].clone(),
                ));
            }
            cells.insert(
                key,
                PlacedCollider {
                    center,
                    shape: Collider::compound(parts),
                    layer: SOLID | CAMERA,
                },
            );
        }
        Ok(Self { cells })
    }

    pub(crate) fn append(&self, offset: Vec3, colliders: &mut Vec<PlacedCollider>) {
        if self.cells.is_empty() {
            return;
        }
        // One owner plus its eight neighbours. Include roots just beyond a
        // seam if their radius reaches into a resident patch (at most 8x8 bins).
        let range = |shift| cell(-128. - MAX_RADIUS - shift)..=cell(256. + MAX_RADIUS - shift);
        for x in range(offset.x) {
            for z in range(offset.z) {
                let Some(group) = self.cells.get(&[x, z]) else {
                    continue;
                };
                let center = group.center + offset;
                let bounds = group.shape.aabb(center, Quat::IDENTITY, 0.);
                if bounds.max.x >= -128.
                    && bounds.min.x <= 256.
                    && bounds.max.z >= -128.
                    && bounds.min.z <= 256.
                {
                    colliders.push(PlacedCollider {
                        center,
                        ..group.clone()
                    });
                }
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::physics::{StaticScene, character_shape};

    const BOUNDS: [[f32; 2]; 2] = [[-4094.; 2], [4094.; 2]];

    #[test]
    fn checks_region_bounds_and_density_before_cooking() {
        let valid = [14., 0., 3., 0.3, 4.];
        assert!(Index::compile(vec![valid], false, BOUNDS).is_err());
        assert!(Index::compile(vec![valid; MAX_PER_CELL + 1], true, BOUNDS).is_err());
        for invalid in [
            [4094., 0., 0., 1., 2.],
            [0., -4100., 0., 1., 2.],
            [0., 4094., 0., 1., 2.],
            [0., 0., f32::INFINITY, 1., 2.],
            [0., 0., 0., 0., 2.],
            [0., 0., 0., 1., f32::NAN],
            [0., 0., 0., 1., 97.],
        ] {
            assert!(Index::compile(vec![invalid], true, BOUNDS).is_err());
        }
        let index = Index::compile(
            vec![[-3., 0., -4., 0.05, 96.], [10., 0., -4., 4., 0.1]],
            true,
            BOUNDS,
        )
        .unwrap();
        assert_eq!(index.cells.len(), 2);
    }

    #[test]
    fn crossing_a_patch_seam_keeps_shared_shapes_local_and_blocks_camera_and_pawn() {
        let index = Index::compile(
            vec![
                [-0.25, -1., 3., 0.5, 6.],
                [-60., -1., 9., 0.3, 6.],
                [1850., -1., 4., 0.5, 6.],
            ],
            true,
            BOUNDS,
        )
        .unwrap();
        assert_eq!(index.cells.len(), 2);
        for offset in [-128., 0., 128.] {
            let mut colliders = Vec::new();
            index.append(Vec3::X * offset, &mut colliders);
            assert_eq!(colliders.len(), 1);
            let scene = StaticScene::new(colliders);
            let centre = Vec3::new(-0.25 + offset, 1., 3.);
            let start = centre - Vec3::X * 2.;
            let delta = Vec3::X * 4.;
            assert!(!scene.line_clear(start, start + delta));
            assert!(scene.line_clear(start + Vec3::Z, start + Vec3::Z + delta));
            assert!(scene.ground([centre.x, centre.z], 10.).is_none());
            let shape = character_shape(0.);
            assert!(scene.overlaps(&shape, centre, SOLID));
            assert!(scene.cast(&shape, start, delta, CAMERA) < 0.5);
            let hit = scene.sweep(&shape, start, delta, SOLID, 0.001).unwrap();
            assert!((1.0..1.5).contains(&hit.distance));
        }
        let mut distant = Vec::new();
        index.append(Vec3::X * 1024., &mut distant);
        assert!(distant.is_empty());
    }
}
