//! Offline-only Recast bake/query adapter. No backend dependency enters the server.
//! Pipeline uses the published Rerecast 0.5 API, reviewed against its C++ comparison
//! test. World-facing geometry remains Y-up; Landmass's internal frame is Z-up.
pub mod authored;
mod contour_holes;

use nav_glam::{UVec3, Vec3A};
use rerecast::{AreaType, ConfigBuilder, DetailNavmesh, HeightfieldBuilder, TriMesh};
use theia_core::coordinates::ChunkId;
use theia_network::{
    Result,
    navigation::{Agent, Tile},
    procedural::Geometry,
};
// A dressed village on exact 2m imported ground needs more clipped input than
// the old 4m valley. Keep bounded offline admission (64K vertices/128K triangles).
// These offline input caps do not change the runtime polygon/tile budgets.
pub(crate) const MAX_INPUT_VERTICES: usize = 65_536;
pub(crate) const MAX_INPUT_TRIANGLES: usize = 131_072;

pub fn bake(id: ChunkId, source: [u8; 32], agent: Agent, geometry: Geometry) -> Result<Tile> {
    bake_if_walkable(id, source, agent, geometry)?
        .ok_or("Navigation tile has no walkable polygons".into())
}

/// An area bake may omit a valid tile with no walkable polygons after filtering.
/// Input, budget and pipeline failures remain errors.
pub fn bake_if_walkable(
    id: ChunkId,
    source: [u8; 32],
    agent: Agent,
    geometry: Geometry,
) -> Result<Option<Tile>> {
    if !agent.valid()
        || !theia_network::procedural::contains(id)
        || geometry.positions.is_empty()
        || geometry.positions.len() > MAX_INPUT_VERTICES
        || geometry.triangles.is_empty()
        || geometry.triangles.len() > MAX_INPUT_TRIANGLES
    {
        return Err("Navigation bake input exceeds supported profile/geometry bounds".into());
    }
    if geometry.positions.iter().any(|p| {
        !p.iter().all(|v| v.is_finite())
            || p[0].abs() > 256.
            || p[2].abs() > 256.
            || p[1].abs() > theia_network::navigation::MAX_ELEVATION
    }) || geometry
        .triangles
        .iter()
        .flatten()
        .any(|i| *i as usize >= geometry.positions.len())
    {
        return Err("Invalid navigation bake geometry".into());
    }
    let mut mesh = TriMesh {
        vertices: geometry.positions.into_iter().map(Vec3A::from).collect(),
        indices: geometry.triangles.iter().map(|p| UVec3::from(*p)).collect(),
        area_types: vec![AreaType::NOT_WALKABLE; geometry.triangles.len()],
    };
    let mut aabb = mesh.compute_aabb().ok_or("Empty navigation source")?;
    // Elevation can vary across the realm, but a single voxel field retains
    // its previous vertical extent budget.
    if aabb.max.y - aabb.min.y > 256. {
        return Err("Navigation tile exceeds 256 m of relief".into());
    }
    aabb.min.y -= 1.;
    aabb.max.y += agent.height;
    let mut config = ConfigBuilder {
        aabb,
        agent_radius: agent.radius,
        agent_height: agent.height,
        walkable_climb: agent.step,
        walkable_slope_angle: agent.slope_radians,
        cell_size_fraction: agent.radius / agent.cell_size,
        cell_height_fraction: agent.radius / agent.cell_height,
        min_region_size: 1,
        merge_region_size: 8,
        ..Default::default()
    }
    .build();
    let padding = f32::from(config.border_size) * config.cell_size;
    aabb.min.x = -padding;
    aabb.min.z = -padding;
    aabb.max.x = 128. + padding;
    aabb.max.z = 128. + padding;
    config.aabb = aabb;
    mesh.mark_walkable_triangles(config.walkable_slope_angle);
    let mut field = HeightfieldBuilder {
        aabb,
        cell_size: config.cell_size,
        cell_height: config.cell_height,
    }
    .build()?;
    field.rasterize_triangles(&mesh, config.walkable_climb)?;
    field.filter_low_hanging_walkable_obstacles(config.walkable_climb);
    field.filter_ledge_spans(config.walkable_height, config.walkable_climb);
    field.filter_walkable_low_height_spans(config.walkable_height);
    let mut compact = field.into_compact(config.walkable_height, config.walkable_climb)?;
    compact.erode_walkable_area(config.walkable_radius);
    compact.build_distance_field();
    compact.build_regions(
        config.border_size,
        config.min_region_area,
        config.merge_region_area,
    )?;
    let mut contours = compact.build_contours(
        config.max_simplification_error,
        config.max_edge_len,
        config.contour_flags,
    );
    contour_holes::join(&mut contours)?;
    let mesh = contours.into_polygon_mesh(config.max_vertices_per_polygon)?;
    if mesh.polygons().next().is_none() {
        return Ok(None);
    }
    let detail = DetailNavmesh::new(
        &mesh,
        &compact,
        config.detail_sample_dist,
        config.detail_sample_max_error,
    )?;
    if detail
        .vertices
        .iter()
        .any(|v| !(-0.001..=128.001).contains(&v.x) || !(-0.001..=128.001).contains(&v.z))
    {
        return Err("Detail height mesh escaped clipped tile boundary".into());
    }
    let mut vertices = Vec::with_capacity(mesh.vertices.len());
    for v in &mesh.vertices {
        let mut p = [
            mesh.aabb.min.x + f32::from(v.x) * mesh.cell_size,
            mesh.aabb.min.y + f32::from(v.y) * mesh.cell_height,
            mesh.aabb.min.z + f32::from(v.z) * mesh.cell_size,
        ];
        for axis in [0, 2] {
            if !(-0.001..=128.001).contains(&p[axis]) {
                return Err("Baked polygon escaped clipped tile boundary".into());
            }
            p[axis] = p[axis].clamp(0., 128.);
        }
        vertices.push(p);
    }
    let mut tile = Tile {
        schema: 1,
        id: [id.x, id.z],
        source,
        agent,
        vertices,
        polygons: mesh.polygons().map(Iterator::collect).collect(),
        detail: theia_network::navigation::Detail {
            vertices: detail
                .vertices
                .iter()
                .map(|v| [v.x.clamp(0., 128.), v.y, v.z.clamp(0., 128.)])
                .collect(),
            triangles: detail.triangles,
            polygons: detail
                .meshes
                .iter()
                .map(|p| {
                    [
                        p.base_vertex_index,
                        p.vertex_count,
                        p.base_triangle_index,
                        p.triangle_count,
                    ]
                })
                .collect(),
        },
    };
    discard_zero_area(&mut tile);
    if tile.polygons.is_empty() {
        return Ok(None);
    }
    tile.validate()?;
    Ok(Some(tile))
}

// Preserve the offline tool API while sharing the reviewed query implementation.
pub use theia_network::navigation::query::Query;

// Collinear triangles can be emitted where a clipped contour runs along
// a voxel boundary. Remove only zero-area surfaces, never reverse winding
// or widen the walkable footprint. Keep detail indices local to the ring.
fn discard_zero_area(tile: &mut Tile) {
    let flat = |ring: &Vec<u16>| {
        let point = |i: u16| {
            let p = tile.vertices[usize::from(i)];
            [0, 2].map(|k| (p[k] / tile.agent.cell_size).round() as i64)
        };
        ring.iter()
            .zip(ring.iter().cycle().skip(1))
            .map(|(&a, &b)| {
                let [x, z] = point(a);
                let [u, v] = point(b);
                x * v - z * u
            })
            .sum::<i64>()
            == 0
    };
    if !tile.polygons.iter().any(flat) {
        return;
    }
    let old = std::mem::take(&mut tile.polygons);
    let detail = std::mem::replace(
        &mut tile.detail,
        theia_network::navigation::Detail {
            vertices: vec![],
            triangles: vec![],
            polygons: vec![],
        },
    );
    for (ring, [base, count, start, len]) in old.into_iter().zip(detail.polygons) {
        if flat(&ring) {
            continue;
        }
        tile.polygons.push(ring);
        tile.detail.polygons.push([
            tile.detail.vertices.len() as u32,
            count,
            tile.detail.triangles.len() as u32,
            len,
        ]);
        tile.detail
            .vertices
            .extend_from_slice(&detail.vertices[base as usize..(base + count) as usize]);
        tile.detail
            .triangles
            .extend_from_slice(&detail.triangles[start as usize..(start + len) as usize]);
    }
}

#[test]
fn remove_collinear_boundary_without_moving_other_detail_faces() {
    use theia_network::navigation::Detail;
    let vertices = vec![
        [0., 0., 0.],
        [0., 0., 2.],
        [2., 0., 0.],
        [2., 0., 2.],
        [1., 0., 0.],
    ];
    let polygons = vec![vec![0, 1, 2], vec![0, 4, 2], vec![2, 1, 3]];
    let detail = Detail {
        vertices: polygons
            .iter()
            .flatten()
            .map(|&id| vertices[usize::from(id)])
            .collect(),
        triangles: vec![[0, 1, 2]; 3],
        polygons: vec![[0, 3, 0, 1], [3, 3, 1, 1], [6, 3, 2, 1]],
    };
    let mut tile = Tile {
        schema: 1,
        id: [9, 26],
        source: [5; 32],
        agent: Agent::development(),
        vertices,
        polygons,
        detail,
    };
    assert!(tile.validate().is_err());
    discard_zero_area(&mut tile);
    assert_eq!(tile.polygons, [vec![0, 1, 2], vec![2, 1, 3]]);
    assert_eq!(tile.detail.polygons, [[0, 3, 0, 1], [3, 3, 1, 1]]);
    assert_eq!(tile.detail.vertices.len(), 6);
    assert_eq!(tile.detail.triangles.len(), 2);
    tile.validate().unwrap();
    // Reversed walkable faces must still fail validation.
    tile.polygons[0].reverse();
    discard_zero_area(&mut tile);
    assert_eq!(tile.polygons.len(), 2);
    assert!(tile.validate().is_err());
}
