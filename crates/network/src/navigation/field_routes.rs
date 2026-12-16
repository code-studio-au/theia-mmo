//! Terrain-checked excursions for individual animals and roaming enemies.
//! Resolve on package load. Movement needs no navigation I/O in the fixed step.
use super::{authored_checks::clearance, spawn_preparation::Checks};
use crate::targeting::Kind;
use theia_core::coordinates::GlobalPosition;
use theia_zone::Zone;

pub(crate) fn roam(
    checks: &Checks<'_>,
    zone: &Zone,
    home: GlobalPosition,
    kind: Kind,
    slot: usize,
) -> Vec<Vec<GlobalPosition>> {
    let Some(terrain) = zone.imported_terrain.as_ref() else {
        return Vec::new();
    };
    let [x, _, z] = home.metres();
    let query = checks.query();
    let mut ground = checks.grounding_shared();
    if kind.enemy_group().is_some() {
        return enemy_routes(
            home,
            |u, v| GlobalPosition::new([u, f64::from(terrain.height([u, v]).ok()?), v]),
            |points| clearance(&query, &mut ground, points, &mut 0).is_ok(),
        );
    }
    // Keep published animal routes byte-for-byte compatible with earlier maps.
    let seed = (slot as u64).wrapping_mul(0x9e3779b97f4a7c15);
    let heading = (seed >> 32) as f64 * std::f64::consts::TAU / 4294967296.;
    let radius = match kind {
        Kind::Rabbit | Kind::Hen | Kind::Squirrel => 19. + (seed % 11) as f64,
        _ => 30. + (seed % 12) as f64,
    };
    // Grazers have no required destination. Sweep a curved trail on the
    // imported floor and keep the longest clear prefix. At an obstacle try
    // another bearing rather than asking A* to find a route around a mountain.
    // Every segment still receives the same 20 cm nav and capsule clearance.
    let mut best = Vec::new();
    for i in 0..4 {
        let (dz, dx) = (heading + i as f64 * 2.399963229728653).sin_cos();
        let mut path = vec![home];
        let mut last = home.metres();
        let mut samples = 0;
        let steps = (radius / 2.).ceil() as usize;
        for step in 1..=steps {
            let t = step as f64 / steps as f64;
            let bend = (std::f64::consts::PI * t).sin() * radius * 0.1;
            let gx = x + radius * dx * t - bend * dz;
            let gz = z + radius * dz * t + bend * dx;
            let Ok(y) = terrain.height([gx, gz]) else {
                break;
            };
            let point = [gx, f64::from(y), gz];
            let Some(next) = GlobalPosition::new(point) else {
                break;
            };
            if clearance(&query, &mut ground, &[last, point], &mut samples).is_err() {
                break;
            }
            path.push(next);
            last = point;
        }
        if path.len() > best.len() {
            best = path;
        }
        if best.len() > steps {
            break;
        }
    }
    if best.len() < 2 {
        return Vec::new();
    }
    let reverse: Vec<_> = best.iter().rev().skip(1).copied().collect();
    best.extend(reverse);
    vec![best]
}

// Mix the horizontal position only. In particular, removing a failed proposal
// from an earlier tile must not reroll all later patrols.
pub(crate) fn home_seed(home: GlobalPosition) -> u64 {
    let [x, _, z] = home.metres();
    let mut n = x.to_bits().rotate_left(27) ^ z.to_bits();
    n = (n ^ (n >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
    n = (n ^ (n >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
    n ^ (n >> 31)
}

fn enemy_routes(
    home: GlobalPosition,
    mut floor: impl FnMut(f64, f64) -> Option<GlobalPosition>,
    mut clear: impl FnMut(&[[f64; 3]]) -> bool,
) -> Vec<Vec<GlobalPosition>> {
    let [x, _, z] = home.metres();
    let seed = home_seed(home);
    let heading = (seed >> 32) as f64 * std::f64::consts::TAU / 4294967296.;
    let mut routes = Vec::with_capacity(2);
    let mut first = None::<[f64; 2]>;
    // Two different loops via the home. A 4.5 m envelope around homes 17 m
    // apart leaves 8 m between passive enemies even on opposed excursions.
    // On cluttered floors try shorter paths in the remaining directions.
    for attempt in 0..12 {
        let (dz, dx) = (heading + attempt as f64 * 2.399963229728653).sin_cos();
        if first.is_some_and(|[u, v]| dx * u + dz * v > 0.5) {
            continue;
        }
        let radius = if attempt < 6 {
            3. + ((seed >> (attempt * 4)) & 15) as f64 * 0.1
        } else {
            3.
        };
        let offset = |value: f64| (value * radius * 1000.).round() / 1000.;
        let Some(mid) = floor(
            x + offset(dx * 0.5 - dz * 0.1),
            z + offset(dz * 0.5 + dx * 0.1),
        ) else {
            continue;
        };
        let Some(tip) = floor(x + offset(dx), z + offset(dz)) else {
            continue;
        };
        if clear(&[home.metres(), mid.metres(), tip.metres()]) {
            // Retrace the fully checked polyline. A direct return could cut
            // across a trunk even when both outward segments are clear.
            routes.push(vec![home, mid, tip, mid, home]);
            if routes.len() == 2 {
                break;
            }
            first = Some([dx, dz]);
        }
    }
    routes
}

#[cfg(test)]
mod tests {
    use super::*;

    fn floor(x: f64, z: f64) -> Option<GlobalPosition> {
        GlobalPosition::new([x, 0., z])
    }

    #[test]
    fn enemy_patrols_are_independent_of_order_and_stay_inside_the_home_envelope() {
        let mut radii = std::collections::BTreeSet::new();
        let mut bearings = std::collections::BTreeSet::new();
        for i in 1..=128 {
            let x = 17. * f64::from(i);
            let home = floor(x, 1800.).unwrap();
            let paths = enemy_routes(home, floor, |_| true);
            assert_eq!(paths.len(), 2);
            assert_eq!(paths, enemy_routes(home, floor, |_| true));
            assert_eq!(
                home_seed(home),
                home_seed(GlobalPosition::new([x, 3., 1800.]).unwrap())
            );
            for route in paths {
                assert_eq!(route, [home, route[1], route[2], route[1], home]);
                let [u, _, v] = route[2].metres();
                let radius = (u - x).hypot(v - 1800.);
                assert!((2.999..=4.501).contains(&radius));
                radii.insert((radius * 10.).round() as i32);
                bearings.insert((u - x).atan2(v - 1800.).to_degrees().round() as i32);
            }
        }
        assert!(radii.len() >= 10 && bearings.len() > 100);
    }

    #[test]
    fn enemy_patrols_try_other_bearings_but_never_cross_a_failed_segment() {
        let home = floor(1234., 2345.).unwrap();
        let mut attempts = 0;
        let paths = enemy_routes(home, floor, |points| {
            attempts += 1;
            assert_eq!(points.len(), 3);
            assert_eq!(points[0], home.metres());
            attempts == 12
        });
        assert_eq!(paths.len(), 1);
        assert_eq!(attempts, 12);
        assert!(enemy_routes(home, floor, |_| false).is_empty());
        assert!(enemy_routes(home, |_, _| None, |_| true).is_empty());
    }
}
