//! Reviewed static Landmass adapter shared by the offline baker and path worker.
//! Query construction and searches must stay outside the fixed simulation step.
use super::{MAX_ROUTE_POINTS, MAX_TILES, Tile};
use crate::Result;
use base64::{Engine, engine::general_purpose::STANDARD};
use landmass::{
    Archipelago, ArchipelagoOptions, FromAgentRadius, HeightNavigationMesh, HeightPolygon, Island,
    NavigationMesh, PathStep, PermittedAnimationLinks, PointSampleDistance3d, Transform, Vec3, XYZ,
};
use std::{collections::HashMap, sync::Arc};
use theia_core::coordinates::{ChunkId, GlobalPosition, LocalFrame, LocalPosition};
use theia_core::preparation::{self, Profile};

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

// Portable u16 slots in the existing independently pinned JSON product.
// Landmass checks the slot bounds, edge equality and ordering again.
fn pack(slots: &[u16]) -> String {
    let bytes: Vec<_> = slots.iter().flat_map(|v| v.to_le_bytes()).collect();
    STANDARD.encode(bytes)
}

fn unpack(data: &str, count: usize) -> Result<Vec<u16>> {
    if count > super::MAX_POLYGONS * 6 || data.len() != (2 * count).div_ceil(3) * 4 {
        return Err("Invalid edge table size".into());
    }
    let bytes = STANDARD.decode(data)?;
    if bytes.len() != 2 * count {
        return Err("Invalid edge table length".into());
    }
    Ok(bytes
        .as_chunks::<2>()
        .0
        .iter()
        .copied()
        .map(u16::from_le_bytes)
        .collect())
}

/// Static query adapter for loaders and the dedicated path worker only.
/// Landmass has no expansion limit: never call this from a simulation step.
pub struct Query {
    nav: Archipelago<XYZ>,
    frame: LocalFrame,
}
impl Query {
    pub fn new(tiles: &[Tile]) -> Result<Self> {
        Self::build(tiles, None, Profile::default())
    }

    pub(super) fn load(store: &super::Store) -> Result<(Vec<Tile>, Self)> {
        let mut profile = Profile::start();
        let records = &store.manifest().tiles;
        let tiles = preparation::ordered(records, |record| store.tile(record.id))?;
        profile.mark("navigation_tiles");
        let query = Self::build(&tiles, Some(records), profile)?;
        Ok((tiles, query))
    }

    fn build(
        tiles: &[Tile],
        records: Option<&[super::TileRecord]>,
        mut profile: Profile,
    ) -> Result<Self> {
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
            // Only load() can supply records, immediately after Store::tile
            // checked hashes, geometry, coordinates, profile and source.
            if records.is_none() {
                tile.validate()?;
            }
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
        let indices: Vec<_> = (0..tiles.len()).collect();
        let meshes = preparation::ordered(&indices, |&index| -> Result<_> {
            let tile = &tiles[index];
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
            let slots = if let Some(records) = records.filter(|_| preparation::active()) {
                let key = ("edges-le16-2", records[index].sha256);
                let packed = preparation::cached("navigation", key, || {
                    edge_slots(&tile.polygons).map(|slots| pack(&slots))
                })?;
                let count = tile.polygons.iter().map(Vec::len).sum();
                Some(unpack(&packed, count)?)
            } else {
                None
            };
            Ok(Arc::new(mesh.validate_with_edge_slots(slots.as_deref())?))
        })?;
        profile.mark("navigation_meshes");
        // Island IDs and cross-tile links depend on insertion order.
        for (tile, mesh) in tiles.iter().zip(meshes) {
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
            nav.add_island(Island::new(
                Transform {
                    translation: Vec3::new(local[0], -local[2], local[1]),
                    rotation: 0.,
                },
                mesh,
            ));
        }
        // Builds static island connections; there are no agents/crowd obstacles.
        nav.update(0.);
        profile.mark("navigation_links");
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
    fn packed_slots_have_a_bounded_exact_little_endian_layout() {
        let slots = [0, 1, 256, 24575];
        let packed = super::pack(&slots);
        assert_eq!(packed, "AAABAAAB/18=");
        assert_eq!(super::unpack(&packed, 4).unwrap(), slots);
        assert!(super::unpack(&packed, 3).is_err());
        assert!(super::unpack("AAAA", 1).is_err());
        assert!(super::unpack("!!!!", 1).is_err());
        assert!(super::unpack("", usize::MAX).is_err());
    }

    #[test]
    fn common_edge_has_one_slot_in_both_directions() {
        let slots = super::edge_slots(&[vec![0, 1, 2], vec![2, 1, 3]]).unwrap();
        assert_eq!(slots, [0, 2, 1, 2, 3, 4]);
    }
}
