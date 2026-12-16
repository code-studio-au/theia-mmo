//! Bounded offline authored-world navigation publication; existing format/runtime.
use std::{fs, io::Read, path::Path, time::Instant};
use theia_core::{
    content::ContentId,
    coordinates::{ChunkId, GlobalPosition},
};
use theia_network::navigation::authored_checks::{Grounding, clearance};
use theia_network::{
    Result,
    authored_world::Store,
    navigation::{self as nav, Agent, Manifest, Route, TileRecord},
    procedural,
};

pub(super) fn bake(source: &Path, output: &Path, route: &Path) -> Result<()> {
    let (request, endpoints) = request(route)?;
    let centre = procedural::owner(endpoints[0]).ok_or("Route outside prediction domain")?;
    bake_region(
        source,
        output,
        procedural::neighbours(centre, 1),
        Some((request, endpoints)),
    )
}

/// Passive populations need static navigation, not a fabricated patrol route.
pub(super) fn bake_area(source: &Path, output: &Path, centres: &[ChunkId]) -> Result<()> {
    if centres.is_empty() || centres.iter().any(|id| !procedural::contains(*id)) {
        return Err("Authored navigation centre outside supported world".into());
    }
    let tiles = centres
        .iter()
        .flat_map(|&centre| procedural::neighbours(centre, 1))
        .collect();
    bake_region(source, output, tiles, None)
}

/// Bake an exact sparse set. The editor has already expanded encounter
/// boundaries by their full pursuit radius and included escort coverage.
pub(super) fn bake_tiles(source: &Path, output: &Path, ids: &[ChunkId]) -> Result<()> {
    if ids.is_empty()
        || ids.len() > nav::MAX_TILES
        || ids.iter().any(|id| !procedural::contains(*id))
    {
        return Err("Invalid sparse navigation tile set".into());
    }
    bake_region(source, output, ids.iter().copied().collect(), None)
}

fn bake_region(
    source: &Path,
    output: &Path,
    ids: std::collections::BTreeSet<ChunkId>,
    route: Option<(Route, Vec<GlobalPosition>)>,
) -> Result<()> {
    let started = Instant::now();
    if ids.len() > nav::MAX_TILES {
        return Err(format!(
            "Authored navigation exceeds the {}-tile budget",
            nav::MAX_TILES
        )
        .into());
    }
    if output.exists() {
        return Err("Navigation output exists; choose a new directory".into());
    }
    let store = Store::open(source)?;
    let agent = Agent::development();
    let mut tiles = Vec::new();
    let mut inputs = Vec::new();
    let mut empty_tiles = Vec::new();
    let allow_empty = route.is_none();
    // Independent tile rasterizations are CPU-bound. Give each worker its
    // own geometry, collect in stable tile order, then publish serially.
    let ids = ids.into_iter().collect::<Vec<_>>();
    let workers = std::thread::available_parallelism()
        .map_or(1, usize::from)
        .min(8)
        .min(ids.len().max(1));
    let cache_root = std::env::var_os("THEIA_NAV_TILE_CACHE").map(std::path::PathBuf::from);
    if let Some(path) = &cache_root {
        fs::create_dir_all(path)?;
    }
    let hits = std::sync::atomic::AtomicUsize::new(0);
    let rasterize = |&id: &ChunkId| -> Result<_> {
        let patch = store.patch(id)?;
        let geometry = if allow_empty {
            let Some(geometry) =
                theia_nav_bake::authored::geometry_if_present(&patch.scene.colliders)?
            else {
                return Ok((id, None, None));
            };
            geometry
        } else {
            theia_nav_bake::authored::geometry(&patch.scene.colliders)?
        };
        let input = serde_json::json!({"tile":[id.x,id.z],"vertices":geometry.positions.len(),"triangles":geometry.triangles.len()});
        let cache = cache_root
            .as_ref()
            .map(|root| crate::raster_cache::Cache::for_tile(root, id, agent, &geometry));
        if let Some(tile) = cache.as_ref().and_then(|c| c.restore(store.identity()))
            && tile.id == [id.x, id.z]
            && tile.agent == agent
        {
            hits.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
            return Ok((id, Some(input), Some(tile)));
        }
        let tile = theia_nav_bake::bake_if_walkable(id, store.identity(), agent, geometry)
            .map_err(|error| format!("Authored navigation tile [{},{}]: {error}", id.x, id.z))?;
        if let (Some(c), Some(t)) = (&cache, &tile) {
            c.save(t);
        }
        Ok((id, Some(input), tile))
    };
    let results = std::thread::scope(|scope| -> Result<Vec<_>> {
        let threads = ids
            .chunks(ids.len().div_ceil(workers).max(1))
            .map(|batch| scope.spawn(|| batch.iter().map(rasterize).collect::<Vec<_>>()))
            .collect::<Vec<_>>();
        let mut results = Vec::with_capacity(ids.len());
        for worker in threads {
            results.extend(
                worker
                    .join()
                    .map_err(|_| "Navigation tile worker panicked")?,
            );
        }
        Ok(results)
    })?;
    let mut failures = Vec::new();
    for result in results {
        let (id, input, tile) = match result {
            Ok(row) => row,
            Err(e) => {
                failures.push(e.to_string());
                continue;
            }
        };
        if let Some(input) = input {
            inputs.push(input);
        }
        if let Some(tile) = tile {
            tiles.push(tile);
        } else if allow_empty {
            empty_tiles.push([id.x, id.z]);
        } else {
            return Err(format!(
                "Authored navigation tile [{},{}] has no walkable polygons",
                id.x, id.z
            )
            .into());
        }
    }
    if !failures.is_empty() {
        let count = failures.len();
        failures.truncate(24);
        return Err(format!("{count} navigation errors: {}", failures.join("\n")).into());
    }
    if tiles.is_empty() {
        return Err("Authored navigation area has no walkable tiles".into());
    }
    let routes = if let Some((request, endpoints)) = route {
        let query = theia_nav_bake::Query::new(&tiles)?;
        vec![Route {
            id: request.id,
            points: routed_points(&store, &query, &endpoints)?,
        }]
    } else {
        vec![]
    };
    let encoded = tiles
        .iter()
        .map(nav::Tile::encode)
        .collect::<Result<Vec<_>>>()?;
    let manifest = Manifest {
        schema: 1,
        source: store.identity(),
        agent,
        tiles: tiles
            .iter()
            .zip(&encoded)
            .map(|(t, b)| TileRecord {
                id: t.id,
                sha256: theia_network::terrain::sha256(b),
            })
            .collect(),
        routes,
    };
    let bytes = manifest.encode()?;
    if let Some(parent) = output.parent().filter(|p| !p.as_os_str().is_empty()) {
        fs::create_dir_all(parent)?;
    }
    fs::create_dir(output)?;
    let result = (|| -> Result<()> {
        for (tile, bytes) in tiles.iter().zip(encoded) {
            super::write_new(&output.join(nav::tile_name(tile.id)), &bytes)?;
        }
        let partial = output.join("navigation.manifest.partial");
        super::write_new(&partial, &bytes)?;
        fs::rename(&partial, output.join(nav::MANIFEST))?;
        verify(source, output)?;
        Ok(())
    })();
    if result.is_err() {
        let _ = fs::remove_dir_all(output);
    }
    result?;
    println!(
        "{}",
        serde_json::json!({"authored_navigation_bake":{"passed":true,"source":store.identity(),"tiles":tiles.len(),"reused_tiles":hits.into_inner(),"empty_tiles":empty_tiles,"inputs":inputs,"route_points":manifest.routes.iter().map(|r| r.points.len()).sum::<usize>(),"elapsed_ms":started.elapsed().as_millis(),"scope":"Offline navigation from admitted authored collision; no creature runtime or exhaustive containment acceptance"}})
    );
    Ok(())
}
// Read-only queries reuse the same route limits, strict layer sampling and
// collision checks as published patrols. They never modify a package or actor.
fn request(route: &Path) -> Result<(Route, Vec<GlobalPosition>)> {
    let mut bytes = Vec::new();
    fs::File::open(route)?
        .take(32 * 1024 + 1)
        .read_to_end(&mut bytes)?;
    if bytes.len() > 32 * 1024 {
        return Err("Authored route file exceeds budget".into());
    }
    let request: Route = serde_json::from_slice(&bytes)?;
    if ContentId::new(&request.id).is_none()
        || !(2..=nav::MAX_ROUTE_POINTS).contains(&request.points.len())
    {
        return Err("Authored route requires a logical ID and 2..256 global waypoints".into());
    }
    let endpoints = request
        .points
        .iter()
        .map(|&p| GlobalPosition::new(p).ok_or("Invalid route waypoint".into()))
        .collect::<Result<Vec<_>>>()?;
    Ok((request, endpoints))
}
fn routed_points(
    store: &Store,
    query: &theia_nav_bake::Query,
    endpoints: &[GlobalPosition],
) -> Result<Vec<[f64; 3]>> {
    let mut grounding = Grounding::new(store);
    let mut points = Vec::new();
    for pair in endpoints.windows(2) {
        for point in query.route(pair[0], pair[1]).map_err(|error| {
            format!(
                "Route {:?} -> {:?}: {error}",
                pair[0].metres(),
                pair[1].metres()
            )
        })? {
            let point = grounding.at(point)?.metres();
            if points.last() != Some(&point) {
                points.push(point);
            }
            if points.len() > nav::MAX_ROUTE_POINTS {
                return Err("Authored patrol route exceeds point budget".into());
            }
        }
    }
    Ok(points)
}
pub(super) fn route(source: &Path, navigation: &Path, request_path: &Path) -> Result<()> {
    let store = Store::open(source)?;
    let nav = nav::Store::open(navigation, store.identity())?;
    nav.verify()?;
    let (request, _) = request(request_path)?;
    let tiles = nav
        .manifest()
        .tiles
        .iter()
        .map(|t| nav.tile(t.id))
        .collect::<Result<Vec<_>>>()?;
    let query = theia_nav_bake::Query::new(&tiles)?;
    let points: Vec<_> = nav::authored_checks::grounded_route(&store, &nav, &request.points)
        .map_err(|error| format!("Route preparation: {error}"))?
        .into_iter()
        .map(|p| p.metres())
        .collect();
    let mut grounding = Grounding::new(&store);
    let mut samples = 0;
    clearance(&query, &mut grounding, &points, &mut samples)?;
    println!(
        "{}",
        serde_json::json!({"authored_navigation_route": {
            "passed": true, "source": store.identity(),
            "route": Route { id: request.id, points }, "clearance_samples": samples,
            "scope": "Read-only offline route with 0.2 m sampled capsule clearance; no actor movement or continuous sweep proof"
        }})
    );
    Ok(())
}
pub(super) fn verify(source: &Path, output: &Path) -> Result<()> {
    let store = Store::open(source)?;
    let nav = nav::Store::open(output, store.identity())?;
    nav.verify()?;
    let tiles = nav
        .manifest()
        .tiles
        .iter()
        .map(|t| nav.tile(t.id))
        .collect::<Result<Vec<_>>>()?;
    let query = theia_nav_bake::Query::new(&tiles)?;
    let mut points = 0;
    let mut samples = 0usize;
    let mut grounding = Grounding::new(&store);
    for route in &nav.manifest().routes {
        for p in &route.points {
            let p = GlobalPosition::new(*p).ok_or("Invalid route point")?;
            query.sample(p)?;
            grounding.at(p)?;
            points += 1;
        }
        clearance(&query, &mut grounding, &route.points, &mut samples)?;
    }
    println!(
        "{}",
        serde_json::json!({"authored_navigation_verify":{"passed":true,"tiles":tiles.len(),"route_points":points,"clearance_samples":samples,"source":store.identity(),"scope":"Package, navigation and 0.2 m sampled route capsule clearance; native creature acceptance remains separate"}})
    );
    Ok(())
}
