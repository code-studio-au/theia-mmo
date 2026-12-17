//! Shared offscreen test fixture. The multi-view pass exercises player-world
//! lighting, materials and streamed scenery without requiring a display.
use super::*;
use crate::{fantasy_ui::graphics::ViewDistance, ground_cover, terrain_material};
use bevy::render::view::screenshot::{Screenshot, ScreenshotCaptured, save_to_disk};
use std::{path::PathBuf, time::Duration};
use theia_core::coordinates::GlobalPosition;
use theia_network::{procedural, terrain_surface};

#[derive(Resource)]
pub(super) struct Focus(pub(super) GlobalPosition);

pub(super) fn setup(
    store: Arc<Store>,
    surface: Option<&terrain_surface::Store>,
) -> (App, Entity, Handle<Image>, serde_json::Value) {
    let origin = store.origin();
    let mut app = App::new();
    if store.contacts().any(|c| {
        c.settings
            .and_then(|s| s.appearance)
            .is_some_and(|a| a.sidekick().is_some())
    }) {
        assert!(crate::sidekick_avatar::register(&mut app, &mut Vec::new()).unwrap());
        app.add_systems(Update, crate::dialogue::residents::sync);
    }
    install(&mut app, store);
    if let Some(grass) = surface.and_then(|s| s.grass().unwrap()) {
        let root = Dir::default();
        root.insert_asset(Path::new("grass.glb"), Value::Vec(Arc::new(grass)));
        app.register_asset_source(
            "ground-cover",
            AssetSourceBuilder::new(move || Box::new(MemoryAssetReader { root: root.clone() })),
        );
    }
    app.add_plugins(
        DefaultPlugins
            .set(WindowPlugin {
                primary_window: None,
                exit_condition: bevy::window::ExitCondition::DontExit,
                ..default()
            })
            .disable::<bevy::winit::WinitPlugin>()
            .disable::<bevy::audio::AudioPlugin>()
            .disable::<bevy::render::pipelined_rendering::PipelinedRenderingPlugin>(),
    )
    .add_plugins((
        ReadinessPlugin,
        crate::runtime_materials::RuntimeMaterialsPlugin,
        crate::capture_ready::CaptureReadyPlugin,
    ));
    if surface.is_some() {
        terrain_material::install(&mut app);
        ground_cover::plugin(&mut app);
    }
    let mut frame = crate::floating_origin::Frame::default();
    frame.render = theia_core::coordinates::LocalFrame::new(origin);
    app.insert_resource(frame);
    app.insert_resource(GlobalAmbientLight {
        brightness: 350.,
        ..default()
    });
    let image = app
        .world_mut()
        .resource_mut::<Assets<Image>>()
        .add(Image::new_target_texture(
            if surface.is_some() { 1280 } else { 1024 },
            if surface.is_some() { 800 } else { 768 },
            bevy::render::render_resource::TextureFormat::Rgba8UnormSrgb,
            None,
        ));
    let camera = app
        .world_mut()
        .spawn((
            Camera3d::default(),
            bevy::camera::ShadowLodOrigin,
            bevy::core_pipeline::tonemapping::Tonemapping::Reinhard,
            bevy::camera::RenderTarget::Image(image.clone().into()),
            Transform::from_xyz(45., 65., 80.).looking_at(Vec3::ZERO, Vec3::Y),
        ))
        .id();
    if surface.is_some() {
        app.world_mut().spawn((
            crate::floating_origin::Anchored::at(Vec3::new(8., 12., 6.)),
            DirectionalLight {
                illuminance: 8000.,
                shadow_maps_enabled: true,
                ..default()
            },
            Transform::from_xyz(8., 12., 6.).looking_at(Vec3::ZERO, Vec3::Y),
        ));
    } else {
        app.world_mut().spawn((
            DirectionalLight::default(),
            Transform::from_xyz(10., 20., 10.).looking_at(Vec3::ZERO, Vec3::Y),
        ));
    }
    while app.plugins_state() != bevy::app::PluginsState::Ready {
        std::thread::yield_now();
    }
    app.finish();
    app.cleanup();
    let info = app
        .sub_app(bevy::render::RenderApp)
        .world()
        .resource::<bevy::render::renderer::RenderAdapterInfo>();
    let adapter = serde_json::json!({"name":info.name,"backend":format!("{:?}",info.backend),"driver":info.driver,"driver_info":info.driver_info});

    (app, camera, image, adapter)
}

pub(super) fn capture(app: &mut App, image: Handle<Image>, path: PathBuf) {
    #[derive(Resource, Default)]
    struct Captured(bool);
    app.insert_resource(Captured::default());
    app.world_mut()
        .spawn(Screenshot::image(image))
        .observe(save_to_disk(path))
        .observe(
            |_: On<ScreenshotCaptured>, mut captured: ResMut<Captured>| {
                captured.0 = true;
            },
        );
    let start = Instant::now();
    while !app.world().resource::<Captured>().0 {
        app.update();
        assert!(
            start.elapsed().as_secs() < 30,
            "Offscreen capture timed out"
        );
        std::thread::sleep(Duration::from_millis(16));
    }
}

#[derive(serde::Deserialize)]
#[serde(deny_unknown_fields)]
struct View {
    name: String,
    #[serde(default)]
    distance: ViewDistance,
    eye: [f64; 3],
    target: [f64; 3],
}

// Use the exported contacts and the game's feet, scale, yaw and pose logic.
// The offscreen viewer has no connection, so select the nearest contacts
// locally up to the same limit as a server presence message.
fn residents(
    world: &mut World,
    store: &Store,
    eye: [f64; 3],
    owners: &mut std::collections::BTreeMap<String, Entity>,
) -> Vec<Entity> {
    for &id in owners.values() {
        world.entity_mut(id).insert(Visibility::Hidden);
    }
    let mut nearby = Vec::new();
    for c in store.contacts() {
        let distance =
            bevy::math::DVec3::from_array(eye).distance(bevy::math::DVec3::from_array(c.feet));
        if distance <= 50.
            && c.settings
                .and_then(|s| s.appearance)
                .is_some_and(|a| a.sidekick().is_some())
        {
            nearby.push((distance, c));
        }
    }
    nearby.sort_by(|a, b| a.0.total_cmp(&b.0));
    nearby
        .into_iter()
        .take(theia_network::dialogue_wire::MAX_VISIBLE_CONTACTS)
        .map(|(_, c)| {
            let (model, mut transform) = crate::dialogue::contact_model(&c.npc, Some(c));
            let feet = GlobalPosition::new(c.feet).unwrap();
            transform.translation = world
                .resource::<crate::floating_origin::Frame>()
                .project(feet)
                + Vec3::Y * theia_network::world::PAWN_Y;
            let &mut id = owners
                .entry(c.npc.clone())
                .or_insert_with(|| world.spawn((Name::new(c.npc.clone()), model)).id());
            world
                .entity_mut(id)
                .insert((transform, Visibility::Inherited));
            id
        })
        .collect()
}

fn load_ground(
    world: &mut World,
    source: &procedural::Source,
    surface: &terrain_surface::Store,
    point: GlobalPosition,
) -> Entity {
    let owner = procedural::owner(point).unwrap();
    let palette = world
        .resource_mut::<Assets<Image>>()
        .add(terrain_material::textures(
            surface.style(),
            surface.regional(),
        ));
    let parent = world
        .spawn((Transform::IDENTITY, Visibility::Inherited))
        .id();
    for id in source.neighbours(owner, world.resource::<ViewDistance>().radius()) {
        let near = (owner.x - id.x).abs().max((owner.z - id.z).abs()) <= 2;
        let cells = if near {
            source.cells()
        } else if source.cells() > 32 {
            32
        } else {
            8
        };
        let geometry = source.geometry(id, cells).unwrap();
        let pixels = surface.tile(id).unwrap();
        let grass = (near && surface.style().grass_cover).then(|| {
            ground_cover::Field::new(
                id,
                Vec3::ZERO,
                geometry.positions.iter().map(|p| p[1]).collect(),
                &pixels,
            )
        });
        let mut mesh = crate::graybox::mesh(geometry, cells);
        let continent = source
            .saved()
            .is_some_and(|g| terrain_material::continental(g.bounds()));
        terrain_material::coordinates(&mut mesh, [0.; 2], 0., continent);
        let geometry = world.resource_mut::<Assets<Mesh>>().add(mesh);
        let mask = world
            .resource_mut::<Assets<Image>>()
            .add(terrain_material::mask(pixels, surface.regional()));
        let material = world
            .resource_mut::<Assets<terrain_material::Material>>()
            .add(terrain_material::material(mask, palette.clone()));
        let tile = world
            .resource::<crate::floating_origin::Frame>()
            .project(id.origin(128).unwrap());
        let mut entity = world.spawn((
            ChildOf(parent),
            Transform::from_translation(tile),
            Mesh3d(geometry),
            MeshMaterial3d(material),
        ));
        if let Some(grass) = grass {
            entity.insert(grass);
        }
    }
    parent
}

#[test]
#[ignore = "requires THEIA_AUTHORED_WORLD and THEIA_AUTHORED_VIEWS with global eye/target positions"]
fn capture_authored_views() {
    let root = std::env::var_os("THEIA_AUTHORED_WORLD").unwrap();
    let path = PathBuf::from(std::env::var_os("THEIA_AUTHORED_VIEWS").unwrap());
    let views: Vec<View> = serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
    assert!(!views.is_empty());
    let store = Arc::new(Store::open(Path::new(&root)).unwrap());
    let surface = terrain_surface::Store::open(store.imported().unwrap())
        .unwrap()
        .unwrap();
    let (mut app, camera, image, adapter) = setup(store.clone(), Some(&surface));
    let source = procedural::Source::Authored(store.clone());
    println!("offscreen_adapter {adapter}");
    let mut owners = std::collections::BTreeMap::new();
    for view in views {
        assert!(
            !view.name.is_empty()
                && view
                    .name
                    .chars()
                    .all(|c| c.is_ascii_alphanumeric() || matches!(c, '-' | '_'))
        );
        let point = GlobalPosition::new(view.eye).unwrap();
        let target = GlobalPosition::new(view.target).unwrap();
        let world = app.world_mut();
        world.insert_resource(view.distance);
        // Use the connected client's render origin policy at every viewpoint,
        // including the transitions between distant settlement groups.
        world
            .resource_mut::<crate::floating_origin::Frame>()
            .focus_large(point);
        let frame = world.resource::<crate::floating_origin::Frame>();
        let pose = Transform::from_translation(frame.project(point))
            .looking_at(frame.project(target), Vec3::Y);
        *world.get_mut::<Transform>(camera).unwrap() = pose;
        world.insert_resource(Focus(point));
        let mut grass = world.resource_mut::<ground_cover::Focus>();
        grass.centre = Some([view.eye[0], view.eye[2]]);
        if surface.style().grass_cover {
            grass.asset = Some("ground-cover://grass.glb".into());
        }
        let ground = load_ground(world, &source, &surface, point);
        let actors = residents(world, &store, view.eye, &mut owners);
        world
            .resource_mut::<crate::capture_ready::CaptureReady>()
            .reset();
        // A jump across the map can replace thousands of visible meshes while
        // reusing already compiled pipelines. Allow the new cells' transforms,
        // visibility and GPU buffers to settle before asking for a screenshot.
        let mut settled = 0;
        let mut reported = false;
        let start = Instant::now();
        loop {
            app.update();
            let pipelines = app.world().resource::<crate::capture_ready::CaptureReady>();
            assert_eq!(pipelines.failed, 0, "GPU pipeline failure in {}", view.name);
            let posed = actors.iter().all(|&id| {
                let model = app.world().get::<crate::npc_model::Model>(id).unwrap();
                assert!(!model.failed, "Failed resident in {}", view.name);
                model.ready
            });
            if app.world().resource::<Scene>().ready() && pipelines.ready() && posed {
                settled += 1;
                if settled >= 8 {
                    break;
                }
            } else {
                settled = 0;
            }
            if !reported && start.elapsed().as_secs() > 6 {
                reported = true;
                let missing: Vec<_> = actors
                    .iter()
                    .filter(|&&id| {
                        !app.world()
                            .get::<crate::npc_model::Model>(id)
                            .unwrap()
                            .ready
                    })
                    .map(|&id| app.world().get::<Name>(id).unwrap().as_str())
                    .collect();
                eprintln!(
                    "Waiting in {}. Scene {} pipelines {} poses {missing:?}",
                    view.name,
                    app.world().resource::<Scene>().ready(),
                    pipelines.ready()
                );
            }
            assert!(
                start.elapsed().as_secs() < 120,
                "Offscreen world preparation timed out"
            );
            std::thread::sleep(Duration::from_millis(16));
        }
        capture(
            &mut app,
            image.clone(),
            path.with_file_name(format!("{}.png", view.name)),
        );
        let scene = app.world().resource::<Scene>();
        let grass = app.world().resource::<ground_cover::Scene>().instances();
        println!(
            "{}",
            serde_json::json!({"view":view.name,"eye":view.eye,"target":view.target,"scene":scene.diagnostics(),"grass":grass,"posed_residents":actors.len()})
        );
        assert!(scene.ready());
        assert_eq!(scene.diagnostics.retractions, 0);
        app.world_mut().despawn(ground);
    }
}
