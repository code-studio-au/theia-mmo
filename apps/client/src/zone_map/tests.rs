use super::*;

#[test]
fn expedition_labels_follow_the_viewer_and_clear_a_stale_selection() {
    let (mut data, _) = decode_map(MAP_JSON, MAP_PNG).unwrap();
    let public = data.landmarks.len();
    let mut restricted = data.landmarks[0].clone();
    restricted.alliance = Some(Alliance::Dominion);
    data.landmarks.push(restricted);
    data.regions = serde_json::from_str(
        r#"[{"id":1,"name":"Public coast"},{"id":21,"name":"Ashen Reach","alliance":"dominion"}]"#,
    )
    .unwrap();
    assert!(data.valid());
    assert_eq!(data.selection(public, Some(Alliance::Dominion)), public);
    assert!(data.region(21, Some(Alliance::Dominion)).is_some());
    for audience in [None, Some(Alliance::Covenant)] {
        assert_eq!(data.selection(public, audience), 0);
        assert!(data.region(21, audience).is_none());
        assert!(data.region(1, audience).is_some());
    }
    data.regions[1].alliance = Some(Alliance::Covenant);
    assert!(data.region(21, Some(Alliance::Covenant)).is_some());
    assert!(data.region(21, Some(Alliance::Dominion)).is_none());
    data.landmarks[0].alliance = Some(Alliance::Dominion);
    assert!(!data.valid());
}

#[test]
fn optional_entry_pitch_preserves_the_orbit_about_the_same_focus() {
    use crate::camera::Orbit;
    let prepared = |metadata: &[u8]| {
        let (data, image) = decode_map(metadata, MAP_PNG).unwrap();
        Prepared {
            data,
            image,
            mask: None,
            detail: None,
        }
    };
    let mut original = App::new();
    install(&mut original, prepared(MAP_JSON));
    original.init_resource::<Orbit>();
    assert_eq!(
        original.world().resource::<Orbit>().angles(),
        Orbit::default().angles()
    );

    let mut metadata: serde_json::Value = serde_json::from_slice(MAP_JSON).unwrap();
    metadata["entry_pitch_degrees"] = serde_json::json!(12);
    for preset in [false, true] {
        let mut app = App::new();
        let mut before = Orbit::default();
        if preset {
            before.adjust(Vec2::new(180., 60.), 2.);
        }
        let yaw = before.angles().x;
        let travel = before.world_direction(Vec2::NEG_Y);
        let distance = before.distance();
        if preset {
            app.insert_resource(before);
        }
        install(&mut app, prepared(metadata.to_string().as_bytes()));
        app.init_resource::<Orbit>();
        let orbit = app.world().resource::<Orbit>();
        assert_eq!(orbit.angles(), Vec2::new(yaw, 12_f32.to_radians()));
        assert_eq!(orbit.world_direction(Vec2::NEG_Y), travel);
        assert_eq!(orbit.distance(), distance);
        let focus = Vec3::new(-12., 7., 18.);
        let offset = orbit.unobstructed_eye(focus) - focus;
        assert!((offset.length() - distance).abs() < 1e-5);
        assert!((offset.y / distance - 12_f32.to_radians().sin()).abs() < 1e-5);
    }
}

#[test]
fn entry_pitch_rejects_unsafe_or_nonfinite_elevations() {
    let mut data: Data = serde_json::from_slice(MAP_JSON).unwrap();
    assert!(data.entry_pitch_degrees.is_none());
    for pitch in [0., 12.5, 60.] {
        data.entry_pitch_degrees = Some(pitch);
        assert!(data.valid());
    }
    for pitch in [-0.1, 60.1, 90., f32::NAN, f32::INFINITY] {
        data.entry_pitch_degrees = Some(pitch);
        assert!(!data.valid());
    }
}

#[test]
fn whole_zone_and_local_map_project_facing_and_right_side_consistently() {
    let d: Data = serde_json::from_slice(MAP_JSON).unwrap();
    let centre = [2048., 1810.];
    let size = Vec2::new(1024., 768.);
    for yaw in [
        0.,
        0.4,
        std::f32::consts::FRAC_PI_2,
        std::f32::consts::PI,
        4.7,
    ] {
        let rotation = Quat::from_rotation_y(yaw);
        let forward = rotation * Vec3::NEG_Z;
        let right = rotation * Vec3::X;
        let project = |v: Vec3| {
            ((d.project([
                centre[0] + f64::from(v.x) * 20.,
                centre[1] + f64::from(v.z) * 20.,
            ])
            .unwrap()
                - d.project(centre).unwrap())
                * size)
                .normalize()
        };
        let arrow = crate::minimap::heading_rotation(yaw, d.north_positive_z) * Vec2::NEG_Y;
        assert!(project(forward).distance(arrow) < 0.00002);
        assert!(
            project(right).distance(Rot2::radians(std::f32::consts::FRAC_PI_2) * arrow) < 0.00002
        );
    }
    // Geographic farm labels follow the game compass, without moving source sites.
    assert!(d.landmarks[4].name.starts_with("Southeast"));
    assert!(d.project(d.landmarks[4].xz).unwrap().x > 0.5);
    assert!(d.landmarks[5].name.starts_with("Southwest"));
    assert!(d.project(d.landmarks[5].xz).unwrap().x < 0.5);
}

#[test]
fn overview_releases_mouse_capture_and_prevents_orbit_and_zoom() {
    use bevy::{
        input::mouse::{AccumulatedMouseMotion, AccumulatedMouseScroll},
        window::{CursorGrabMode, CursorOptions},
    };
    let mut app = App::new();
    app.init_resource::<Ui>()
        .init_resource::<crate::camera::Orbit>()
        .init_resource::<ButtonInput<KeyCode>>()
        .init_resource::<ButtonInput<MouseButton>>()
        .init_resource::<AccumulatedMouseMotion>()
        .init_resource::<AccumulatedMouseScroll>()
        .add_systems(Update, crate::camera::controls);
    let window = app
        .world_mut()
        .spawn((
            Window {
                focused: true,
                ..default()
            },
            CursorOptions {
                grab_mode: CursorGrabMode::Locked,
                visible: false,
                ..default()
            },
        ))
        .id();
    app.world_mut().resource_mut::<Ui>().open = true;
    app.world_mut()
        .resource_mut::<ButtonInput<MouseButton>>()
        .press(MouseButton::Right);
    app.world_mut()
        .resource_mut::<AccumulatedMouseMotion>()
        .delta = Vec2::splat(30.);
    app.world_mut()
        .resource_mut::<AccumulatedMouseScroll>()
        .delta = Vec2::new(0., 4.);
    let before = app.world().resource::<crate::camera::Orbit>().angles();
    let distance = app.world().resource::<crate::camera::Orbit>().distance();
    app.update();
    assert_eq!(
        before,
        app.world().resource::<crate::camera::Orbit>().angles()
    );
    assert_eq!(
        distance,
        app.world().resource::<crate::camera::Orbit>().distance()
    );
    let cursor = app.world().get::<CursorOptions>(window).unwrap();
    assert!(cursor.visible);
    assert_eq!(cursor.grab_mode, CursorGrabMode::None);
    app.world_mut().resource_mut::<Ui>().open = false;
    app.update();
    assert_ne!(
        before,
        app.world().resource::<crate::camera::Orbit>().angles()
    );
}

#[test]
fn landmark_controls_require_open_focused_map_and_validate_the_index() {
    let mut app = App::new();
    app.init_resource::<Ui>()
        .insert_resource(serde_json::from_slice::<Data>(MAP_JSON).unwrap())
        .add_observer(activate);
    let window = app
        .world_mut()
        .spawn(Window {
            focused: true,
            ..default()
        })
        .id();
    let button = app.world_mut().spawn(Control::Landmark(6)).id();
    app.world_mut().trigger(Activate { entity: button });
    assert_eq!(app.world().resource::<Ui>().selected, 0);
    app.world_mut().resource_mut::<Ui>().open = true;
    app.world_mut().trigger(Activate { entity: button });
    assert_eq!(app.world().resource::<Ui>().selected, 6);
    app.world_mut().get_mut::<Window>(window).unwrap().focused = false;
    app.world_mut()
        .entity_mut(button)
        .insert(Control::Landmark(0));
    app.world_mut().trigger(Activate { entity: button });
    assert_eq!(app.world().resource::<Ui>().selected, 6);
    app.world_mut().get_mut::<Window>(window).unwrap().focused = true;
    app.world_mut()
        .entity_mut(button)
        .insert(Control::Landmark(99));
    app.world_mut().trigger(Activate { entity: button });
    assert_eq!(app.world().resource::<Ui>().selected, 6);
}

#[test]
fn cartography_contract_and_positions_match_the_zone_and_source_north() {
    let mut d: Data = serde_json::from_slice(MAP_JSON).unwrap();
    assert!(d.valid());
    assert_eq!(d.project([4096., 3072.]), Some(Vec2::ZERO));
    assert_eq!(d.project([0., 0.]), Some(Vec2::ONE));
    assert_eq!(d.project([2048., 1536.]), Some(Vec2::splat(0.5)));
    assert!(d.project([f64::NAN, 0.]).is_none());
    assert!(d.project([4096.1, 0.]).is_none());
    let village = d.project(d.landmarks[0].xz).unwrap();
    let caves = d.project(d.landmarks[6].xz).unwrap();
    assert!(caves.y < village.y && caves.x < village.x);
    let offset = 1e11;
    for bound in &mut d.bounds {
        for v in bound {
            *v += offset;
        }
    }
    assert_eq!(
        d.project([offset + 2048., offset + 1536.]),
        Some(Vec2::splat(0.5))
    );
    let image = Image::from_buffer(
        MAP_PNG,
        bevy::image::ImageType::Extension("png"),
        bevy::image::CompressedImageFormats::NONE,
        true,
        bevy::image::ImageSampler::default(),
        bevy::asset::RenderAssetUsages::default(),
    )
    .unwrap();
    assert_eq!((image.width(), image.height()), (1024, 768));
}

#[test]
fn map_fits_small_and_wide_windows_without_stretching_terrain() {
    for size in [
        Vec2::new(640., 480.),
        Vec2::new(1280., 720.),
        Vec2::new(1720., 700.),
        Vec2::new(3440., 1400.),
    ] {
        let (map, panel) = layout(size, 4. / 3.);
        assert!(panel.cmple(size).all(), "{size:?}: {panel:?}");
        assert!((map.x / map.y - 4. / 3.).abs() < 0.0001);
    }
}

#[test]
fn capital_chart_names_stay_inside_the_chart_and_clear_of_neighbours() {
    // The two southern pins and the east coast as seen at 1280 x 800.
    let pins = [
        (4, [246., 463.], 81.),
        (5, [311., 473.], 77.),
        (150, [401., 459.], 88.),
        (126, [440., 252.], 65.),
        (144, [504., 230.], 113.),
        (148, [534., 259.], 122.),
    ];
    assert_eq!(pin_width(98), 22.);
    assert!(pin_width(99) > 22.);
    for scale in [1., 1.5] {
        let map = Vec2::splat(648. * scale);
        let markers = pins.map(|(index, point, _)| {
            Rect::from_center_size(Vec2::from(point) * scale, Vec2::new(pin_width(index), 22.))
        });
        let mut occupied = markers.to_vec();
        for (marker, (_, _, width)) in markers.into_iter().zip(pins) {
            let size = Vec2::new(width, 21.);
            let at = place_name(map, marker, size, &mut occupied).unwrap();
            assert!(at.cmpge(Vec2::ZERO).all() && (at + size).cmple(map).all());
            let name = Rect::from_corners(at, at + size);
            for other in &occupied[..occupied.len() - 1] {
                assert!(name.intersect(*other).is_empty());
            }
        }
        let count = occupied.len();
        assert_eq!(place_name(map, markers[0], map, &mut occupied), None);
        assert_eq!(occupied.len(), count);
    }
}

#[test]
fn focused_map_keys_toggle_and_consume_only_the_owned_escape() {
    let mut app = App::new();
    app.init_resource::<Ui>()
        .init_resource::<ButtonInput<KeyCode>>()
        .add_systems(Update, keyboard);
    let window = app
        .world_mut()
        .spawn(Window {
            focused: true,
            ..default()
        })
        .id();
    app.world_mut()
        .resource_mut::<ButtonInput<KeyCode>>()
        .press(KeyCode::KeyM);
    app.update();
    assert!(app.world().resource::<Ui>().open);
    app.world_mut()
        .resource_mut::<ButtonInput<KeyCode>>()
        .reset_all();
    app.world_mut()
        .resource_mut::<ButtonInput<KeyCode>>()
        .press(KeyCode::Escape);
    app.update();
    assert!(!app.world().resource::<Ui>().open);
    assert!(app.world().resource::<Ui>().closed_this_frame);
    assert!(
        !app.world()
            .resource::<ButtonInput<KeyCode>>()
            .just_pressed(KeyCode::Escape)
    );
    app.world_mut()
        .resource_mut::<ButtonInput<KeyCode>>()
        .reset_all();
    app.world_mut().get_mut::<Window>(window).unwrap().focused = false;
    app.world_mut()
        .resource_mut::<ButtonInput<KeyCode>>()
        .press(KeyCode::KeyM);
    app.update();
    assert!(!app.world().resource::<Ui>().open);
    app.world_mut().get_mut::<Window>(window).unwrap().focused = true;
    app.world_mut()
        .resource_mut::<ButtonInput<KeyCode>>()
        .reset_all();
    app.world_mut()
        .resource_mut::<ButtonInput<KeyCode>>()
        .press(KeyCode::Escape);
    app.update();
    assert!(
        app.world()
            .resource::<ButtonInput<KeyCode>>()
            .just_pressed(KeyCode::Escape)
    );
}

#[test]
fn regional_portrait_map_fits_and_preserves_aspect() {
    for size in [
        Vec2::new(640., 480.),
        Vec2::new(1280., 720.),
        Vec2::new(3440., 1440.),
    ] {
        let aspect = 7296. / 8192.;
        let (map, panel) = layout(size, aspect);
        assert!(panel.cmple(size).all());
        assert!((map.x / map.y - aspect).abs() < 0.0001);
    }
}
#[test]
fn invalid_external_map_is_rejected_and_cartography_samples_known_orientation() {
    assert!(decode_map(b"{}", MAP_PNG).is_err());
    assert!(decode_map(MAP_JSON, b"not a png").is_err());
    let (data, image) = decode_map(MAP_JSON, MAP_PNG).unwrap();
    let mut world = World::new();
    world.insert_resource(data);
    world.insert_resource(MapImage(image));
    let position = theia_core::coordinates::GlobalPosition::new([2048., 0., 1536.]).unwrap();
    assert!(cartography_pixel(&world, position).is_some());
    assert!(
        cartography_pixel(
            &world,
            theia_core::coordinates::GlobalPosition::new([5000., 0., 0.]).unwrap()
        )
        .is_none()
    );
}

#[test]
fn local_chart_is_optional_and_bound_to_its_map() {
    let temp = std::env::temp_dir().join(format!("theia-local-chart-{}", std::process::id()));
    std::fs::create_dir(&temp).unwrap();
    std::fs::write(temp.join("overview.json"), MAP_JSON).unwrap();
    std::fs::write(temp.join("overview.png"), MAP_PNG).unwrap();
    assert!(local_map(&temp).unwrap().2.is_none());
    let mut document: serde_json::Value = serde_json::from_slice(MAP_JSON).unwrap();
    document["local_chart_sha256"] = serde_json::json!(theia_network::terrain::sha256(MAP_PNG));
    std::fs::write(temp.join("overview.json"), document.to_string()).unwrap();
    std::fs::write(temp.join("local.png"), MAP_PNG).unwrap();
    assert!(local_map(&temp).unwrap().2.is_some());
    std::fs::write(temp.join("local.png"), &MAP_PNG[1..]).unwrap();
    assert!(local_map(&temp).is_err());
    std::fs::remove_dir_all(temp).unwrap();
}

#[test]
fn maximum_landmarks_scroll_only_the_list_and_leave_details_visible() {
    let mut data: Data = serde_json::from_slice(MAP_JSON).unwrap();
    let mut camp = data.landmarks[0].clone();
    camp.major = false;
    data.landmarks.resize(MAX_LANDMARKS, camp.clone());
    assert!(data.valid());
    data.landmarks.push(camp);
    assert!(!data.valid());
    data.landmarks.pop();

    let mut app = App::new();
    app.init_resource::<Ui>()
        .insert_resource(data)
        .add_observer(activate)
        .add_message::<MouseWheel>()
        .add_systems(Update, scroll_sidebar);
    let window = app
        .world_mut()
        .spawn(Window {
            focused: true,
            ..default()
        })
        .id();
    let scroll = |app: &mut App, unit, y| {
        app.world_mut().write_message(MouseWheel {
            unit,
            x: 0.,
            y,
            window,
            phase: bevy::input::touch::TouchPhase::Moved,
        });
        app.update();
    };
    let geometry = ComputedNode {
        size: Vec2::new(440., 320.),
        content_size: Vec2::new(440., 2640.),
        inverse_scale_factor: 0.5,
        ..default()
    };
    let list = app
        .world_mut()
        .spawn((LandmarkList, geometry, ScrollPosition::default()))
        .id();
    let frame = app
        .world_mut()
        .spawn((Sidebar, geometry, ScrollPosition::default()))
        .id();
    let last = app
        .world_mut()
        .spawn(Control::Landmark(MAX_LANDMARKS - 1))
        .id();
    let y = |app: &App, entity| app.world().get::<ScrollPosition>(entity).unwrap().y;
    scroll(&mut app, MouseScrollUnit::Line, -50.);
    assert_eq!(y(&app, list), 0.);
    app.world_mut().resource_mut::<Ui>().open = true;
    scroll(&mut app, MouseScrollUnit::Line, -50.);
    assert_eq!(y(&app, list), 1160.);
    assert_eq!(y(&app, frame), 0.);
    app.world_mut().trigger(Activate { entity: last });
    assert_eq!(app.world().resource::<Ui>().selected, MAX_LANDMARKS - 1);
    scroll(&mut app, MouseScrollUnit::Pixel, 1500.);
    assert_eq!(y(&app, list), 0.);
    assert_eq!(app.world().resource::<Ui>().selected, MAX_LANDMARKS - 1);
}
