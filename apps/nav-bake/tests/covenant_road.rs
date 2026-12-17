//! Check the published freight road against the same collision patches as players.
mod support;
use std::collections::BTreeMap;
use std::path::PathBuf;
use theia_core::coordinates::{GlobalPosition, LocalPosition};
use theia_network::{authored_world::Store, kinematic, procedural};

#[test]
#[ignore = "requires THEIA_COVENANT_PACKAGE with the authored Covenant export"]
fn freight_route_has_continuous_capsule_support_and_walkable_approaches() {
    let package = PathBuf::from(std::env::var_os("THEIA_COVENANT_PACKAGE").unwrap());
    let world = Store::open(&package.join("world")).unwrap();
    let zone = theia_zone::Zone::load_with_ground(
        &package.join("zone.json"),
        world.imported().map(|source| &***source),
    )
    .unwrap();
    let routes: Vec<_> = zone
        .paths
        .iter()
        .filter(|p| {
            p.name.starts_with("Millhaven to Stoneford freight road")
                || p.name == "Stoneford crossing and warehouse road"
        })
        .collect();
    assert!(routes.len() > 1);
    let (measured, samples, bridge) = check(&world, routes);
    assert!(bridge && measured > 2600. && samples > 5000);
    for name in [
        "Greyfall Quarry work track",
        "Stoneford market court",
        "Eastern farm lane",
        "South farm lane",
    ] {
        let path = zone.paths.iter().find(|path| path.name == name).unwrap();
        check(&world, [path]);
        println!("Checked {name}");
    }
    println!(
        "{measured:.1} m freight road and {samples} capsule samples, including the bridge deck"
    );
}

fn check<'a>(
    world: &Store,
    routes: impl IntoIterator<Item = &'a theia_zone::paths::GuidePath>,
) -> (f64, usize, bool) {
    let [dx, dz] = support::offset(world);
    let mut patches = BTreeMap::new();
    let mut measured = 0.;
    let mut previous: Option<[f64; 3]> = None;
    let mut samples = 0;
    let mut bridge = false;
    for path in routes {
        for pair in path.points.windows(2) {
            let [a, b] = [pair[0], pair[1]];
            let horizontal = (b[0] - a[0]).hypot(b[2] - a[2]);
            let intervals = (horizontal / 0.50).ceil().max(1.) as usize;
            measured += horizontal;
            for i in 0..intervals {
                let fraction = i as f64 / intervals as f64;
                let point = GlobalPosition::new(std::array::from_fn(|axis| {
                    a[axis] + (b[axis] - a[axis]) * fraction
                }))
                .unwrap();
                let owner = procedural::owner(point).unwrap();
                let patch = patches
                    .entry(owner)
                    .or_insert_with(|| world.patch(owner).unwrap());
                let [x, y, z] = patch.frame.to_local(point).unwrap().metres();
                // At the bridge, the heightfield guide passes through the bed.
                // Search up to the deck. Elsewhere admit only the terrain layer.
                let [gx, _, gz] = point.metres();
                let limit = if (gx - dx - 3440.).abs() <= 14. && (gz - dz - 4668.).abs() <= 0.1 {
                    6.5
                } else {
                    0.8
                };
                let (height, walkable) = patch
                    .scene
                    .ground([x, z], y + limit)
                    .unwrap_or_else(|| panic!("No ground at {:?}", point.metres()));
                assert!(walkable, "Non-walkable road at {:?}", point.metres());
                let guess = LocalPosition::new([x, height, z]).unwrap();
                let feet = kinematic::spawn(&patch.scene, guess).unwrap_or_else(|error| {
                    panic!("Road capsule at {:?}: {error}", point.metres())
                });
                let next = patch.frame.to_global(feet).unwrap().metres();
                if let Some(last) = previous {
                    let span = (last[0] - next[0]).hypot(last[2] - next[2]);
                    assert!(span < 0.52, "Road gap at {next:?}");
                    assert!(
                        (last[1] - next[1]).abs() <= span * 0.84 + 0.27,
                        "Road height discontinuity {last:?} to {next:?}"
                    );
                }
                if (gx - dx - 3440.).abs() < 0.5 && (gz - dz - 4668.).abs() < 0.1 {
                    assert!(next[1] > 47.5, "Crossing used the river bed");
                    bridge = true;
                }
                previous = Some(next);
                samples += 1;
            }
        }
    }
    (measured, samples, bridge)
}
