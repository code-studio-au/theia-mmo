//! Startup-only adapter for saved editor populations. No filesystem work or
//! navigation search belongs in the fixed simulation step.
use super::Binding;
use crate::{
    Result, authored_world,
    navigation::{self, spawn_candidates::Request, spawn_preparation},
    simulation::creatures::Definition,
};
use theia_zone::{Zone, spawn_groups::SpawnGroup};

#[cfg(test)]
mod patrol_tests;

fn group(zone: &Zone, id: u64) -> Result<&SpawnGroup> {
    zone.validate()?;
    let group = zone
        .spawn_groups
        .iter()
        .find(|g| g.id == id)
        .ok_or("Unknown saved spawn group ID")?;
    if !group.enabled {
        return Err("Selected spawn group is disabled".into());
    }
    Ok(group)
}

/// Placement-only request; creature/model/lifecycle admission is separate.
pub fn request(zone: &Zone, id: u64, spacing: f64, access: [f64; 3]) -> Result<Request> {
    let group = group(zone, id)?;
    let request = Request {
        schema: 1,
        id: format!("theia.zone.spawn.{}", group.id),
        volume: group.volume.clone(),
        count: usize::from(group.target_alive),
        seed: group.seed,
        minimum_spacing_metres: spacing,
        access_from: access,
    };
    request.validate()?;
    Ok(request)
}

/// Use a ground anchor beside the local spawn candidates for separated sites.
/// The first authored vertex provides a stable access point even for concave volumes.
pub fn local_access(zone: &Zone, group: &SpawnGroup) -> Result<[f64; 3]> {
    let [x, z] = group.volume.polygon()[0];
    let terrain = zone
        .imported_terrain
        .as_ref()
        .ok_or("Separated population sites require imported terrain")?;
    Ok([x, f64::from(terrain.height([x, z])?), z])
}

/// Explicit road guide from the actual player access pose into this population.
/// These are requests only; the loader must ground and clearance-check the route.
pub fn access_waypoints(
    zone: &Zone,
    group_id: u64,
    path_id: u64,
    access: [f64; 3],
) -> Result<Vec<[f64; 3]>> {
    let group = group(zone, group_id)?;
    let path = zone
        .paths
        .iter()
        .find(|p| p.id == path_id)
        .ok_or("Unknown population access path ID")?;
    if path.kind != theia_zone::paths::PathKind::Road {
        return Err("Population access path must be a road guide".into());
    }
    let access = theia_core::coordinates::GlobalPosition::new(access)
        .ok_or("Invalid population access pose")?;
    let start = path.points[0];
    let distance = start
        .into_iter()
        .zip(access.metres())
        .map(|(a, b)| (a - b).powi(2))
        .sum::<f64>()
        .sqrt();
    if distance > 0.5 {
        return Err("Population access path must start within 0.5 metres of player access".into());
    }
    let end = theia_core::coordinates::GlobalPosition::new(*path.points.last().unwrap())
        .ok_or("Invalid population access endpoint")?;
    if !group.volume.contains(end) {
        return Err("Population access path must end inside the spawn volume".into());
    }
    let mut points = path.points.clone();
    points[0] = access.metres();
    Ok(points)
}

/// Resolve the saved group's creature and lifecycle before expensive placement.
/// Explicit model bindings must wait for the presentation catalog adapter.
pub fn binding(zone: &Zone, id: u64, definition: Definition) -> Result<Binding> {
    let group = group(zone, id)?;
    if usize::from(group.target_alive) > crate::targeting::MAX_TARGETS {
        return Err("Saved population exceeds the runtime 16-target limit".into());
    }
    if group.model.is_some() {
        return Err("Saved population model binding is not connected".into());
    }
    if group.patrol_path.is_some() && definition.aggro().is_none() {
        return Err(
            "Patrol travel currently requires the ordinary pursuing creature definition".into(),
        );
    }
    let creature = theia_core::content::ContentId::new(&group.creature)
        .ok_or("Invalid population creature reference")?;
    Binding::new(&creature, definition, group.respawn_seconds)
}

/// Check one explicitly selected group against the supplied immutable world/nav
/// pair. This does not prove that the draft's other geometry was exported.
pub fn prepare(
    zone: &Zone,
    id: u64,
    definition: Definition,
    store: &authored_world::Store,
    navigation: &navigation::Store,
    spacing: f64,
    access: [f64; 3],
) -> Result<(spawn_preparation::Prepared, Binding)> {
    let mut binding = binding(zone, id, definition)?;
    let request = request(zone, id, spacing, access)?;
    let prepared =
        spawn_preparation::check_authored(store, navigation, &request)?.into_prepared()?;
    let group = group(zone, id)?;
    let rank = match group.rank {
        theia_zone::spawn_groups::Rank::Standard => None,
        theia_zone::spawn_groups::Rank::Neutral => Some(crate::targeting::Kind::NeutralWolf),
        theia_zone::spawn_groups::Rank::Dangerous => Some(crate::targeting::Kind::DangerousWolf),
        theia_zone::spawn_groups::Rank::VeteranNeutral => {
            Some(crate::targeting::Kind::VeteranNeutralWolf)
        }
        theia_zone::spawn_groups::Rank::VeteranDangerous => {
            Some(crate::targeting::Kind::VeteranDangerousWolf)
        }
    };
    if let Some(rank) = rank {
        if binding.definition().aggro().is_none() {
            return Err("Ranked wolves require a pursuing creature definition".into());
        }
        binding
            .ranks
            .extend((0..request.count).map(|slot| (slot, rank)));
    }
    if let Some(path_id) = group.patrol_path {
        let path = zone
            .paths
            .iter()
            .find(|p| p.id == path_id)
            .expect("Validated patrol reference");
        for (index, home) in prepared.points().iter().enumerate() {
            let within_home = |point: [f64; 3]| {
                point
                    .into_iter()
                    .zip(home.metres())
                    .map(|(a, b)| (a - b).powi(2))
                    .sum::<f64>()
                    <= 64. * 64.
            };
            if !path.points.iter().copied().all(within_home) {
                return Err(format!(
                    "Patrol '{}' for enemy {} exceeds 64 m from home",
                    path.name,
                    index + 1
                )
                .into());
            }
            let waypoints: Vec<_> = std::iter::once(home.metres())
                .chain(path.points.iter().copied())
                .collect();
            let mut route =
                navigation::authored_checks::grounded_route(store, navigation, &waypoints)
                    .map_err(|e| format!("Patrol '{}' for enemy {}: {e}", path.name, index + 1))?;
            // Keep idle routes well inside each actor's preloaded 3x3 collision
            // patch, even when the home is adjacent to a chunk boundary.
            if route.len() > 128 || route.iter().any(|p| !within_home(p.metres())) {
                return Err(format!("Patrol '{}' for enemy {} exceeds 64 m from home or 128 outward steering points", path.name, index + 1).into());
            }
            let reverse: Vec<_> = route.iter().rev().skip(1).copied().collect();
            route.extend(reverse);
            binding.roaming.push(vec![route]);
        }
    } else if group.roam_radius_metres > 0. {
        if binding.definition().aggro().is_none()
            && crate::targeting::Kind::wildlife(binding.definition().id().as_str()).is_none()
        {
            return Err(
                "Roaming currently requires the ordinary pursuing creature definition".into(),
            );
        }
        for (index, home) in prepared.points().iter().enumerate() {
            let mut routes = Vec::new();
            for attempt in 0..16 {
                let angle = (attempt as f64 * 2.399963 + (group.seed % 360) as f64 + index as f64)
                    .rem_euclid(std::f64::consts::TAU);
                let radius = group.roam_radius_metres * if attempt < 8 { 0.85 } else { 0.4 };
                let [x, y, z] = home.metres();
                let goal = [x + angle.cos() * radius, y, z + angle.sin() * radius];
                let Some(goal_position) = theia_core::coordinates::GlobalPosition::new(goal) else {
                    continue;
                };
                if !group.volume.contains(goal_position) {
                    continue;
                }
                let Ok(mut route) = navigation::authored_checks::grounded_route(
                    store,
                    navigation,
                    &[home.metres(), goal],
                ) else {
                    continue;
                };
                if route.len() > 128
                    || route.iter().any(|p| {
                        let p = p.metres();
                        (p[0] - x).hypot(p[2] - z) > group.roam_radius_metres
                            || !group
                                .volume
                                .contains(theia_core::coordinates::GlobalPosition::new(p).unwrap())
                    })
                {
                    continue;
                }
                // Closed excursions keep subsequent random choices at the exact
                // checked home; no path search or filesystem work in a tick.
                let reverse: Vec<_> = route.iter().rev().skip(1).copied().collect();
                route.extend(reverse);
                routes.push(route);
                if routes.len() == 4 {
                    break;
                }
            }
            if routes.is_empty() {
                return Err(format!("No safe roaming route for enemy {}; reduce its roaming radius or adjust the boundary", index + 1).into());
            }
            binding.roaming.push(routes);
        }
    }
    Ok((prepared, binding))
}

#[cfg(test)]
mod tests {
    use super::*;
    fn definition() -> Definition {
        crate::simulation::creatures::Profile::from_json(include_bytes!(
            "../../../../../content/gameplay/development-creature-patrol.json"
        ))
        .unwrap()
        .definition()
        .clone()
    }
    fn zone() -> Zone {
        let mut zone = Zone {
            schema: 14,
            ..Default::default()
        };
        zone.spawn_groups.push(SpawnGroup {
            id: 1,
            name: "Grove".into(),
            enabled: true,
            creature: definition().id().as_str().into(),
            model: None,
            volume: theia_core::spawn_volume::PolygonVolume::new(
                vec![[0., 0.], [8., 0.], [8., 8.], [0., 8.]],
                -2.,
                8.,
            )
            .unwrap(),
            target_alive: 5,
            respawn_seconds: 61,
            rank: theia_zone::spawn_groups::Rank::Standard,
            roam_radius_metres: 0.,
            patrol_path: None,
            seed: 17,
        });
        zone
    }
    #[test]
    fn access_road_requires_connected_start_and_endpoint_in_its_group() {
        let mut zone = zone();
        zone.paths.push(theia_zone::paths::GuidePath {
            id: 2,
            name: "Access road".into(),
            kind: theia_zone::paths::PathKind::Road,
            width_metres: 1.,
            points: vec![[0., 0., 0.], [4., 0., 4.]],
        });
        let original = zone.clone();
        let points = access_waypoints(&zone, 1, 2, [0., 0.1, 0.]).unwrap();
        assert_eq!(points, vec![[0., 0.1, 0.], [4., 0., 4.]]);
        assert_eq!(zone, original);
        assert!(access_waypoints(&zone, 1, 99, zone.spawn).is_err());
        assert!(access_waypoints(&zone, 1, 2, [1., 0., 0.]).is_err());
        assert!(access_waypoints(&zone, 1, 2, [f64::NAN, 0., 0.]).is_err());
        zone.paths[0].points[1] = [20., 0., 20.];
        assert!(access_waypoints(&zone, 1, 2, zone.spawn).is_err());
        zone = original;
        for kind in [
            theia_zone::paths::PathKind::Stream,
            theia_zone::paths::PathKind::Patrol,
        ] {
            zone.paths[0].kind = kind;
            assert!(access_waypoints(&zone, 1, 2, zone.spawn).is_err());
        }
    }

    #[test]
    fn saved_lifecycle_and_creature_are_resolved_exactly() {
        let mut zone = zone();
        let resolved = binding(&zone, 1, definition()).unwrap();
        assert_eq!(resolved.respawn_ms(), 61_000);
        assert_eq!(resolved.definition(), &definition());
        let request = request(&zone, 1, 3., zone.spawn).unwrap();
        assert_eq!(request.seed, 17);
        assert_eq!(request.count, 5);
        assert_eq!(request.volume, zone.spawn_groups[0].volume);
        zone.spawn_groups[0].respawn_seconds = 86400;
        let other = binding(&zone, 1, definition()).unwrap();
        assert_eq!(other.respawn_ms(), 86_400_000);
        assert_ne!(
            resolved.profile_identity([0; 32]),
            other.profile_identity([0; 32])
        );
    }
    #[test]
    fn unsupported_runtime_features_are_not_silently_discarded() {
        let mut zone = zone();
        assert!(binding(&zone, 99, definition()).is_err());
        zone.spawn_groups[0].model = Some("theia.model.wolf".into());
        assert!(
            binding(&zone, 1, definition())
                .err()
                .unwrap()
                .to_string()
                .contains("model")
        );
        // Placement-only checking may still inspect a model-bearing draft.
        assert!(request(&zone, 1, 3., zone.spawn).is_ok());
        zone.spawn_groups[0].model = None;
        zone.spawn_groups[0].target_alive = 17;
        assert!(
            binding(&zone, 1, definition())
                .err()
                .unwrap()
                .to_string()
                .contains("16-target")
        );
        zone.spawn_groups[0].target_alive = 5;
        zone.spawn_groups[0].creature = "theia.creature.unknown".into();
        assert!(binding(&zone, 1, definition()).is_err());
        zone.spawn_groups[0].creature = definition().id().as_str().into();
        zone.spawn_groups[0].enabled = false;
        assert!(binding(&zone, 1, definition()).is_err());
        assert!(request(&zone, 1, 3., zone.spawn).is_err());
        zone.spawn_groups[0].enabled = true;
        zone.schema = 15;
        zone.paths.push(theia_zone::paths::GuidePath {
            id: 2,
            name: "Meadow patrol".into(),
            kind: theia_zone::paths::PathKind::Patrol,
            width_metres: 1.,
            points: vec![[1., 0., 1.], [6., 0., 1.]],
        });
        zone.spawn_groups[0].patrol_path = Some(2);
        assert!(
            binding(&zone, 1, definition())
                .err()
                .unwrap()
                .to_string()
                .contains("pursuing creature")
        );
        let pursuing = Definition::from_json(include_bytes!(
            "../../../../../content/gameplay/development-creature-deflect-pursuit.json"
        ))
        .unwrap();
        zone.spawn_groups[0].creature = pursuing.id().as_str().into();
        assert!(binding(&zone, 1, pursuing).is_ok());
    }
}
