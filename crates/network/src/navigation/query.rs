//! Reviewed static Landmass adapter shared by the offline baker and path worker.
//! Query construction and searches must stay outside the fixed simulation step.
use super::{MAX_ROUTE_POINTS, MAX_TILES, Tile};
use crate::Result;
use landmass::{
    Archipelago, ArchipelagoOptions, FromAgentRadius, HeightNavigationMesh, HeightPolygon, Island,
    NavigationMesh, PathStep, PermittedAnimationLinks, PointSampleDistance3d, Transform, Vec3, XYZ,
};
use std::{collections::HashMap, sync::Arc};
use theia_core::coordinates::{ChunkId, GlobalPosition, LocalFrame, LocalPosition};

/// The same undirected edge gets one dense slot, in canonical vertex order.
fn edge_slots(polygons: &[Vec<u16>]) -> Result<Vec<u16>> {
    let mut edges = Vec::new();
    for poly in polygons {
        for (&a, &b) in poly.iter().zip(poly.iter().cycle().skip(1)) {
            edges.push((a.min(b), a.max(b)));
        }
    }
    let mut unique = edges.clone();
    unique.sort_unstable();
    unique.dedup();
    edges
        .iter()
        .map(|e| {
            let slot = unique.binary_search(e).map_err(|_| "Missing mesh edge")?;
            Ok(u16::try_from(slot)?)
        })
        .collect()
}

/// Static query adapter for loaders and the dedicated path worker only.
/// Landmass has no expansion limit: never call this from a simulation step.
pub struct Query {
    nav: Archipelago<XYZ>,
    frame: LocalFrame,
}
impl Query {
    pub fn new(tiles: &[Tile]) -> Result<Self> {
        if tiles.is_empty() || tiles.len() > MAX_TILES {
            return Err(format!("Navigation query requires 1..{MAX_TILES} tiles").into());
        }
        let agent = tiles[0].agent;
        let source = tiles[0].source;
        let mut ids = std::collections::BTreeSet::new();
        // A sparse map can exceed 4096 m from its first tile. Centre the
        // frame on the full footprint, including the far tile edges.
        let (mut lo, mut hi) = (tiles[0].id, tiles[0].id);
        for tile in tiles {
            tile.validate()?;
            if tile.agent != agent || tile.source != source || !ids.insert(tile.id) {
                return Err("Navigation query has mismatched or duplicate tiles".into());
            }
            for axis in [0, 1] {
                lo[axis] = lo[axis].min(tile.id[axis]);
                hi[axis] = hi[axis].max(tile.id[axis]);
            }
        }
        let midpoint = |axis: usize| (lo[axis] + hi[axis] + 1) as f64 * 64.;
        let frame = LocalFrame::new(
            GlobalPosition::new([midpoint(0), 0., midpoint(1)]).ok_or("Invalid query frame")?,
        );
        let mut options = ArchipelagoOptions::from_agent_radius(agent.radius);
        // Independent tile rasterization/simplification can differ by a height
        // cell at a shared edge. Landmass's default 1cm tolerance disconnects
        // these continuous floors. Bound joins below the admitted step and 10cm;
        // strict layer sampling and route/capsule clearance still apply.
        options.edge_link_distance = (2. * agent.cell_height).min(0.1).min(agent.step).max(0.01);
        let mut nav = Archipelago::<XYZ>::new(options);
        for tile in tiles {
            let origin = ChunkId {
                x: tile.id[0],
                z: tile.id[1],
            }
            .origin(128)
            .ok_or("Invalid tile origin")?;
            let local = frame
                .to_local(origin)
                .ok_or("Tile outside bounded query frame")?
                .metres();
            let vertices = tile
                .vertices
                .iter()
                .map(|p| Vec3::new(p[0], -p[2], p[1]))
                .collect();
            let mesh = NavigationMesh::<XYZ> {
                vertices,
                polygons: tile
                    .polygons
                    .iter()
                    .map(|p| p.iter().copied().map(usize::from).collect())
                    .collect(),
                polygon_type_indices: vec![0; tile.polygons.len()],
                height_mesh: Some(HeightNavigationMesh {
                    vertices: tile
                        .detail
                        .vertices
                        .iter()
                        .map(|p| Vec3::new(p[0], -p[2], p[1]))
                        .collect(),
                    triangles: tile.detail.triangles.clone(),
                    polygons: tile
                        .detail
                        .polygons
                        .iter()
                        .map(|&[base, count, first, triangles]| HeightPolygon {
                            base_vertex_index: base,
                            vertex_count: count,
                            base_triangle_index: first,
                            triangle_count: triangles,
                        })
                        .collect(),
                }),
            };
            let slots = if theia_core::preparation::active() {
                let key = ("edges-1", &tile.polygons);
                Some(theia_core::preparation::cached("navigation", key, || {
                    edge_slots(&tile.polygons)
                })?)
            } else {
                None
            };
            nav.add_island(Island::new(
                Transform {
                    translation: Vec3::new(local[0], -local[2], local[1]),
                    rotation: 0.,
                },
                Arc::new(mesh.validate_with_edge_slots(slots.as_deref())?),
            ));
        }
        // Builds static island connections; there are no agents/crowd obstacles.
        nav.update(0.);
        Ok(Self { nav, frame })
    }
    pub fn sample(&self, point: GlobalPosition) -> Result<GlobalPosition> {
        let p = self
            .frame
            .to_local(point)
            .ok_or("Point outside navigation frame")?
            .metres();
        let distance = PointSampleDistance3d {
            horizontal_distance: 0.25,
            distance_above: 0.2,
            distance_below: 0.2,
            ..PointSampleDistance3d::from_agent_radius(0.355)
        };
        let p = self
            .nav
            .sample_point(Vec3::new(p[0], -p[2], p[1]), &distance)?
            .point();
        self.frame
            .to_global(LocalPosition::new([p.x, p.z, -p.y]).ok_or("Invalid sampled point")?)
            .ok_or_else(|| "Invalid global sampled point".into())
    }
    pub fn route(&self, start: GlobalPosition, end: GlobalPosition) -> Result<Vec<GlobalPosition>> {
        let local = |p| -> Result<Vec3> {
            let p = self
                .frame
                .to_local(p)
                .ok_or("Route outside query frame")?
                .metres();
            Ok(Vec3::new(p[0], -p[2], p[1]))
        };
        // Refined height triangles permit strict layer sampling instead of
        // snapping an unreachable floor endpoint onto a roof.
        let distance = PointSampleDistance3d {
            horizontal_distance: 0.25,
            distance_above: 0.2,
            distance_below: 0.2,
            ..PointSampleDistance3d::from_agent_radius(0.355)
        };
        let start = self.nav.sample_point(local(start)?, &distance)?;
        let end = self.nav.sample_point(local(end)?, &distance)?;
        let path = self.nav.find_path(
            &start,
            &end,
            &HashMap::new(),
            PermittedAnimationLinks::default(),
        )?;
        if !(2..=MAX_ROUTE_POINTS).contains(&path.len()) {
            return Err("Navigation path point count exceeds budget".into());
        }
        path.into_iter()
            .map(|step| {
                let PathStep::Waypoint(p) = step else {
                    return Err("Animation links are outside this navigation slice".into());
                };
                let p = LocalPosition::new([p.x, p.z, -p.y]).ok_or("Nonfinite local path point")?;
                self.frame
                    .to_global(p)
                    .ok_or_else(|| "Invalid global path point".into())
            })
            .collect()
    }
}

#[cfg(test)]
mod prepared_tests {
    #[test]
    fn common_edge_has_one_slot_in_both_directions() {
        let slots = super::edge_slots(&[vec![0, 1, 2], vec![2, 1, 3]]).unwrap();
        assert_eq!(slots, [0, 2, 1, 2, 3, 4]);
    }
}
