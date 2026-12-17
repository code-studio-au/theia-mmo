//! Offline walk-through of a published Covenant package using the Classic
//! player controller, patch transitions and actual authored collision. Only
//! the Stoneford regression varies developer speed. No network or renderer.
mod support;
use std::{collections::VecDeque, path::PathBuf};
use theia_core::{coordinates::GlobalPosition, facing::Facing, time::TickRate};
use theia_network::{
    authored_world::Store, classic, dialogue, kinematic::MotionState, navigation, prediction::Pose,
    procedural, wire::Intent,
};
use theia_zone::{markers::MarkerKind, paths::PathKind};

fn distance(a: [f64; 3], b: [f64; 3]) -> f64 {
    (a[0] - b[0]).hypot(a[2] - b[2])
}

struct Walk<'a> {
    world: &'a Store,
    patches: VecDeque<procedural::Patch>,
    ticks: usize,
    roads: Vec<GlobalPosition>,
}

impl Walk<'_> {
    fn patch(&mut self, p: GlobalPosition) -> &procedural::Patch {
        let id = procedural::owner(p).unwrap();
        if !self.patches.iter().any(|patch| patch.owner == id) {
            if self.patches.len() == 4 {
                self.patches.pop_front();
            }
            self.patches.push_back(self.world.patch(id).unwrap());
        }
        self.patches.iter().find(|patch| patch.owner == id).unwrap()
    }

    fn start(&mut self, at: GlobalPosition) -> Result<Pose, String> {
        let feet = self
            .patch(at)
            .try_spawn_near(at)
            .ok_or_else(|| format!("No support near {:.2?}", at.metres()))?;
        Ok(Pose {
            feet,
            facing: Some(Facing::default()),
            motion: MotionState {
                grounded: true,
                vertical_speed: 0.,
                jump_held: false,
            },
            dodge: None,
        })
    }

    fn leg(
        &mut self,
        mut pose: Pose,
        target: [f64; 3],
        stop: f64,
        road: bool,
    ) -> Result<Pose, String> {
        let goal = GlobalPosition::new(target).unwrap();
        let from = pose.feet.metres();
        let length = distance(from, target);
        let mut airborne = 0;
        let mut stalled = 0;
        let mut remaining = length;
        let stride = f64::from(classic::ground_speeds().walk_metres_per_second)
            / f64::from(TickRate::Hz30.hz());
        let deadline = self.ticks + (2. * length / stride).ceil() as usize + 12;
        while remaining > stop {
            let facing = Facing::towards(pose.feet, goal).unwrap();
            let intent = Intent {
                facing: Some(facing),
                axes: facing.world_axes([0, -1000]).unwrap(),
                ..Default::default()
            };
            let patch = self.patch(pose.feet);
            let next = classic::terrain_step(patch, &patch.ids, pose, intent, TickRate::Hz30)
                .map_err(|e| format!("{e} at {:.2?}", pose.feet.metres()))?
                .ok_or_else(|| format!("Lost patch coverage at {:.2?}", pose.feet.metres()))?;
            self.ticks += 1;
            let p = next.feet.metres();
            let left = distance(p, target);
            stalled = if remaining - left < 0.005 {
                stalled + 1
            } else {
                0
            };
            airborne = if next.motion.grounded {
                0
            } else {
                airborne + 1
            };
            let cross =
                (p[0] - from[0]) * (target[2] - from[2]) - (p[2] - from[2]) * (target[0] - from[0]);
            // Stay within half a metre of the centreline, without falling off
            // a ledge or letting the solver slide around a blocked passage.
            if stalled > 5 || airborne > 6 || cross.abs() > length * 0.5 || self.ticks > deadline {
                return Err(format!(
                    "Blocked at {p:.2?} toward {target:.2?} (stalled {stalled}, airborne {airborne}, offset {:.2})",
                    cross.abs() / length
                ));
            }
            if road
                && next.motion.grounded
                && self
                    .roads
                    .last()
                    .is_none_or(|r| distance(r.metres(), p) >= 1.)
            {
                self.roads.push(next.feet);
            }
            pose = next;
            remaining = left;
        }
        Ok(pose)
    }

    fn route(&mut self, points: &[[f64; 3]], road: bool) -> Result<(), String> {
        let [dx, dz] = support::offset(self.world);
        let mut pose = self.start(GlobalPosition::new(points[0]).unwrap())?;
        for &target in &points[1..] {
            pose = self.leg(pose, target, 0.055, road)?;
            let feet = pose.feet.metres();
            // The Stoneford guide follows the river bed beneath the bridge.
            if (target[0] - dx - 3440.).abs() < 0.1 && (target[2] - dz - 4668.).abs() < 0.1 {
                if feet[1] < 47.5 {
                    return Err(format!("Missed the Stoneford deck at {feet:.2?}"));
                }
            } else if (target[1] - feet[1]).abs() > 0.8 {
                return Err(format!(
                    "Wrong support layer at {feet:.2?}, expected {target:.2?}"
                ));
            }
        }
        Ok(())
    }

    fn approach(&mut self, target: [f64; 3]) -> Result<(), String> {
        let actor = GlobalPosition::new(target).unwrap();
        let mut candidates: Vec<_> = self
            .roads
            .iter()
            .copied()
            .filter(|p| distance(p.metres(), target) < 50.)
            .collect();
        candidates
            .sort_by(|a, b| distance(a.metres(), target).total_cmp(&distance(b.metres(), target)));
        for from in candidates {
            let pose = self.start(from)?;
            let Ok(arrived) = self.leg(pose, target, 1.6, false) else {
                continue;
            };
            let patch = self.patch(arrived.feet);
            let eye = |p| {
                let mut local = patch.frame.to_local(p).unwrap().metres();
                local[1] += 1.4;
                local.into()
            };
            if arrived.motion.grounded
                && dialogue::in_range(arrived.feet, actor)
                && patch.scene.line_clear(eye(arrived.feet), eye(actor))
            {
                return Ok(());
            }
        }
        Err(format!("No clear approach from a road to {target:.2?}"))
    }
}

fn package() -> (PathBuf, Store, theia_zone::Zone) {
    let package = PathBuf::from(std::env::var_os("THEIA_COVENANT_PACKAGE").unwrap());
    let world = Store::open(&package.join("world")).unwrap();
    let zone = theia_zone::Zone::load_with_ground(
        &package.join("zone.json"),
        world.imported().map(|s| &***s),
    )
    .unwrap();
    (package, world, zone)
}

fn walker(world: &Store) -> Walk<'_> {
    Walk {
        world,
        patches: VecDeque::new(),
        ticks: 0,
        roads: vec![],
    }
}

#[test]
#[ignore = "requires THEIA_COVENANT_PACKAGE with world and zone.json"]
fn stoneford_bridge_is_walkable_from_each_bank() {
    let (_, world, zone) = package();
    let mut walk = walker(&world);
    let mut bridge = zone
        .paths
        .into_iter()
        .find(|road| road.name == "Stoneford crossing and warehouse road")
        .unwrap();
    let east = walk.route(&bridge.points, true);
    bridge.points.reverse();
    let west = walk.route(&bridge.points, true);
    assert!(east.is_ok() && west.is_ok(), "east {east:?}, west {west:?}");
}

#[test]
#[ignore = "requires THEIA_COVENANT_PACKAGE with the Old Mine"]
fn third_person_eye_clears_the_old_mine_braces() {
    let (_, world, zone) = package();
    let entry = zone
        .paths
        .iter()
        .find(|road| road.name == "Orndal forecourt")
        .unwrap()
        .points[1];
    let mut walk = walker(&world);
    // Default Classic camera boom at the entrance and inside the working.
    for z in [1917., 1910., 1902., 1894.] {
        let point =
            GlobalPosition::new([entry[0], entry[1] + 0.908, z + support::offset(&world)[1]])
                .unwrap();
        let patch = walk.patch(point);
        let [x, y, z] = patch.frame.to_local(point).unwrap().metres();
        let f = patch.scene.camera_fraction([x, y, z], [x, y + 7., z + 12.]);
        assert!(
            (0.23..0.37).contains(&f),
            "Camera at {point:?} with fraction {f}"
        );
    }
}

#[test]
#[ignore = "requires THEIA_COVENANT_PACKAGE with the six shared public yards"]
fn shared_yards_connect_to_the_carriageway() {
    let (package, world, zone) = package();
    let mut walk = walker(&world);
    type Routes = Vec<(String, Vec<Vec<f64>>)>;
    let routes: Routes = serde_json::from_slice(
        &std::fs::read(package.parent().unwrap().join("walks.json")).unwrap(),
    )
    .unwrap();
    let mut failures = Vec::new();
    let mut count = 0;
    for (name, route) in routes
        .iter()
        .filter(|(name, _)| name.starts_with("Yard · "))
    {
        let mut points: Vec<_> = route
            .iter()
            .map(|p| zone.surface_position([p[0], p[1]]).unwrap())
            .collect();
        let [x, _, z] = points[0];
        // A valid isolated floor inside a yard does not establish access.
        // The first step must lie on an actual road tested in both directions.
        let connected = zone
            .paths
            .iter()
            .filter(|p| p.kind == PathKind::Road)
            .flat_map(|p| p.points.windows(2))
            .any(|pair| {
                let [a, _, b] = pair[0];
                let (u, v) = (pair[1][0] - a, pair[1][2] - b);
                let t = (((x - a) * u + (z - b) * v) / (u * u + v * v)).clamp(0., 1.);
                (x - a - t * u).hypot(z - b - t * v) < 0.1
            });
        assert!(connected, "Disconnected yard entrance {name}");
        for forward in [true, false] {
            if let Err(error) = walk.route(&points, forward) {
                failures.push(format!("{name} (forward {forward}) {error}"));
            }
            points.reverse();
        }
        count += 1;
    }
    assert_eq!(count, 6);
    assert!(failures.is_empty(), "{failures:#?}");
}

#[test]
#[ignore = "requires THEIA_COVENANT_PACKAGE with world, navigation and zone.json"]
fn seven_roads_have_walkable_surfaces_and_accessible_contacts() {
    let (package, world, zone) = package();
    let navigation =
        navigation::Store::open(&package.join("navigation"), world.identity()).unwrap();
    let mut walk = walker(&world);
    let mut failures = Vec::new();
    let mut check = |label: &str, result: Result<(), String>| {
        if let Err(e) = result {
            eprintln!("{label} — {e}");
            failures.push(label.to_string());
        }
    };
    let mut count = 0;
    let mut segments = 0;
    let mut metres = 0.;
    let [dx, dz] = support::offset(&world);
    let mut tunnel = false;
    for road in zone.paths.iter().filter(|p| p.kind == PathKind::Road) {
        check(&road.name, walk.route(&road.points, true));
        let reverse: Vec<_> = road.points.iter().rev().copied().collect();
        check(
            &format!("{} (return)", road.name),
            walk.route(&reverse, false),
        );
        count += 1;
        for pair in road.points.windows(2) {
            segments += 1;
            metres += distance(pair[0], pair[1]);
            if distance(pair[0], [1968. + dx, 0., 1932. + dz]) < 0.1
                && distance(pair[1], [1968. + dx, 0., 1892. + dz]) < 0.1
            {
                tunnel = true;
            }
        }
    }
    println!(
        "{count} roads, {segments} segments, {metres:.1} m each way, {} Classic walking ticks",
        walk.ticks
    );
    assert!(tunnel && count >= 72 && metres > 22_000.);
    if dx != 0. {
        // Elevated crossings name their support layer explicitly. At the
        // same XZ, the freight road must still work underneath.
        type Routes = Vec<(String, Vec<Vec<f64>>)>;
        let routes: Routes = serde_json::from_slice(
            &std::fs::read(package.parent().unwrap().join("walks.json")).unwrap(),
        )
        .unwrap();
        assert!(routes.len() >= 35 && count >= 200 && world.contacts().count() > 350);
        for (name, route) in &routes {
            let points: Vec<_> = route
                .iter()
                .map(|p| match *p.as_slice() {
                    [x, y, z] => [x, y, z],
                    // The breakwaters and wharves are static shapes above the bed.
                    [x, z] if x >= 13144. && (z - 8512.).abs() <= 340. => [x, 1.2, z],
                    [x, z] => zone.surface_position([x, z]).unwrap(),
                    _ => panic!("Bad walk point in {name}"),
                })
                .collect();
            check(name, walk.route(&points, true));
            check(
                &format!("{name} return"),
                walk.route(&points.into_iter().rev().collect::<Vec<_>>(), false),
            );
        }
        println!("{} interior, garden, yard and harbour routes", routes.len());
    }
    // Include peaceful guides as well as guides with an assisted fight.
    let catalogue = theia_core::quests::catalog::Catalog::from_json(
        &std::fs::read(package.join("world/gameplay/quest.json")).unwrap(),
    )
    .unwrap();
    let mut guides = std::collections::BTreeMap::new();
    for quest in catalogue.quests() {
        for objective in quest.stages().flat_map(|stage| stage.objectives()) {
            if let (theia_core::quests::catalog::EventKey::FollowNpc(npc), Some(policy)) =
                (objective.event(), objective.follow())
            {
                assert!(guides.insert(npc.as_str(), policy.destination).is_none());
            }
        }
    }
    let mut escorts = 0;
    for c in world.contacts() {
        check(&c.npc, walk.approach(c.feet));
        if let Some(id) = guides.remove(c.npc.as_str()) {
            let goal = zone
                .markers
                .iter()
                .find(|m| m.id == id && m.kind == MarkerKind::Quest)
                .unwrap();
            let points = navigation::authored_checks::grounded_route(
                &world,
                &navigation,
                &[c.feet, goal.position],
            )
            .unwrap();
            let path: Vec<_> = points.into_iter().map(|p| p.metres()).collect();
            check(&goal.name, walk.route(&path, false));
            escorts += 1;
        }
    }
    assert!(guides.is_empty(), "Missing guides {guides:?}");
    let mut quests = 0;
    for marker in zone.markers.iter().filter(|m| m.kind == MarkerKind::Quest) {
        check(&marker.name, walk.approach(marker.position));
        quests += 1;
    }
    println!(
        "{} contact approaches, {quests} quest markers and {escorts} grounded escort routes",
        world.contacts().count()
    );
    assert!(world.contacts().count() >= 32 && escorts > 0);
    assert!(failures.is_empty(), "Failed travel checks {failures:?}");
}

#[test]
#[ignore = "requires THEIA_COVENANT_PACKAGE with the Stoneford bridge and banks"]
fn stoneford_deck_and_river_banks_at_developer_speeds() {
    let (_, world, zone) = package();
    let mut walk = walker(&world);
    // The session crossed the deck before descending the bank about 40 m
    // south of the bridge. Include both directions and a reversal near the bed.
    let paths = [
        (3417., 4668., [1., 0.], None),
        (3456., 4668., [-1., 0.], None),
        (3424.1605, 4709.6922, [0.967, -0.255], Some(6.7)),
        (
            3424.1605,
            4717.,
            [0.9474255252865225, -0.31997636480771047],
            Some(11.8),
        ),
        (
            3458.,
            4702.75,
            [-0.8982118128427482, 0.4395628956926914],
            None,
        ),
        (
            3458.,
            4703.25,
            [-0.9994442950460724, -0.03333318316421956],
            None,
        ),
    ];
    for rate in [TickRate::Hz20, TickRate::Hz30, TickRate::Hz60] {
        for speed in [4., 8., 16.] {
            for (x, z, dir, reverse_at) in paths {
                let [dx, dz] = support::offset(&world);
                let (x, z) = (x + dx, z + dz);
                let start = GlobalPosition::new([x, 50., z]).unwrap();
                let feet = walk.patch(start).try_spawn(x, z).unwrap();
                let mut pose = walk.start(feet).unwrap();
                let mut sign = 1.;
                let mut deck = false;
                for _ in 0..rate.hz() * 2 {
                    let [u, _, v] = pose.feet.metres();
                    if (u - x).abs() > 42. || (v - z).abs() > 32. {
                        break;
                    }
                    if reverse_at.is_some_and(|limit| u - x >= limit) {
                        sign = -1.;
                    }
                    let goal =
                        GlobalPosition::new([u + dir[0] * sign, 0., v + dir[1] * sign]).unwrap();
                    let facing = Facing::towards(pose.feet, goal).unwrap();
                    let intent = Intent {
                        facing: Some(facing),
                        axes: facing.world_axes([0, -1000]).unwrap(),
                        sprint: true,
                        ..Intent::default()
                    };
                    let patch = walk.patch(pose.feet);
                    pose = classic::terrain_step_development(
                        patch, &patch.ids, pose, intent, rate, speed,
                    )
                    .unwrap()
                    .unwrap();
                    let [a, b, c] = pose.feet.metres();
                    let floor = zone.surface_position([a, c]).unwrap()[1];
                    assert!(
                        b >= floor - 0.001,
                        "{rate:?} at {speed}x from {x},{z} fell under {floor}: {pose:?}"
                    );
                    if z == 4668. + dz && (a - dx - 3440.).abs() < 3. {
                        assert!(b >= 47.5, "{rate:?} at {speed}x missed the deck: {pose:?}");
                        deck = true;
                    }
                }
                if z == 4668. + dz {
                    assert!(
                        deck,
                        "{rate:?} at {speed}x from {x} stalled before the deck: {pose:?}"
                    );
                }
            }
        }
    }
}
