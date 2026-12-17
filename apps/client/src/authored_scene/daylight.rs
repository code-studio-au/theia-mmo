//! Optional daylight for large outdoor scenes. World camera only, so local
//! character previews and portraits keep their own ambient and fill lights.
use bevy::{
    asset::RenderAssetUsages,
    camera::Exposure,
    light::Skybox,
    pbr::FogFalloff,
    prelude::*,
    render::{
        render_resource::{
            Extent3d, TextureDimension, TextureFormat, TextureViewDescriptor, TextureViewDimension,
        },
        view::{ColorGrading, ColorGradingGlobal},
    },
};

const HAZE: Vec3 = Vec3::new(0.91, 1.38, 2.08);
const SATURATION: f32 = 1.22;
const EXPOSURE: f32 = 0.08;

fn ray(face: u32, u: f32, v: f32) -> Vec3 {
    // Bevy flips world Z when sampling a left-handed cubemap.
    match face {
        0 => Vec3::new(1., -v, u),
        1 => Vec3::new(-1., -v, -u),
        2 => Vec3::new(u, 1., -v),
        3 => Vec3::new(u, -1., v),
        4 => Vec3::new(u, -v, -1.),
        _ => Vec3::new(-u, -v, 1.),
    }
    .normalize()
}

fn noise(p: Vec2) -> f32 {
    let corner = p.floor().as_ivec2();
    let sample = |dx, dz| {
        let mut n = ((corner.x + dx) as u32).wrapping_mul(0x9e37_79b9)
            ^ ((corner.y + dz) as u32).wrapping_mul(0x85eb_ca6b);
        n = (n ^ (n >> 16)).wrapping_mul(0x7feb_352d);
        n = (n ^ (n >> 15)).wrapping_mul(0x846c_a68b);
        (n ^ (n >> 16)) as f32 / u32::MAX as f32
    };
    let f = p - p.floor();
    let t = f * f * (3. - 2. * f);
    let row = |z| sample(0, z).lerp(sample(1, z), t.x);
    row(0).lerp(row(1), t.y)
}

fn smooth(t: f32) -> f32 {
    let t = t.clamp(0., 1.);
    t * t * (3. - 2. * t)
}

fn sky_color(direction: Vec3, horizon: Vec3, sun: Vec3) -> Vec3 {
    if direction.y <= 0. {
        return horizon;
    }
    let altitude = 1. - (1. - direction.y).powi(3);
    let clear = horizon.lerp(Vec3::new(0.024, 0.18, 0.565), altitude);
    // Project a single wind-stretched cloud field across all faces. A shallow
    // curve flattens the projection at the horizon, where the haze takes over.
    let plane = direction.xz() / (direction.y + 0.14);
    let mut p = plane * Vec2::new(0.82, 1.65) + Vec2::new(11.2, -6.3);
    p.y += 0.65 * noise(p * 0.72);
    let mut veil = 0.;
    for weight in [0.51, 0.27, 0.145, 0.075] {
        veil += noise(p) * weight;
        p = Vec2::new(1.62 * p.x - 1.25 * p.y, 1.25 * p.x + 1.62 * p.y);
    }
    let clouds = smooth((veil - 0.46) / 0.32) * smooth((direction.y - 0.04) / 0.23);
    let sky = clear.lerp(Vec3::new(0.96, 0.965, 0.98), clouds * 0.58);
    let facing = direction.dot(sun).max(0.);
    let glow = 0.2 * facing.powi(12) + 0.53 * facing.powi(208) + 0.6 * facing.powi(3300);
    sky.lerp(Vec3::new(1., 0.966, 0.85), glow.min(1.) * altitude)
}

fn sky() -> Image {
    // Bake once at admission. Rendering uses the standard skybox sampler.
    const SIDE: u32 = 256;
    let sun = Vec3::new(8., 12., 6.).normalize();
    // On the game's LDR camera Bevy tone maps the PBR pass but samples
    // the skybox directly. Match the fog's Reinhard output at the horizon.
    let haze = HAZE * EXPOSURE.exp2();
    let graded = haze / (Vec3::ONE + haze);
    let luma = graded.dot(Vec3::new(0.2126, 0.7152, 0.0722));
    let horizon = Vec3::splat(luma).lerp(graded, SATURATION);
    let mut pixels = Vec::with_capacity((6 * SIDE * SIDE * 4) as usize);
    let coord = |i| ((i as f32 + 0.5) * 2. / SIDE as f32) - 1.;
    for face in 0..6 {
        for row in 0..SIDE {
            for column in 0..SIDE {
                let (u, v) = (coord(column), coord(row));
                let color = sky_color(ray(face, u, v), horizon, sun);
                pixels.extend(color.to_array().map(|n| (255. * n).round() as u8));
                pixels.push(255);
            }
        }
    }
    let mut sky = Image::new(
        Extent3d {
            width: SIDE,
            height: SIDE,
            depth_or_array_layers: 6,
        },
        TextureDimension::D2,
        pixels,
        TextureFormat::Rgba8Unorm,
        RenderAssetUsages::RENDER_WORLD,
    );
    sky.texture_view_descriptor = Some(TextureViewDescriptor {
        dimension: Some(TextureViewDimension::Cube),
        ..default()
    });
    sky
}

use crate::fantasy_ui::graphics::ViewDistance;

pub(super) fn continental_fog(world: &mut World, view: ViewDistance) {
    // Keep the harbour skyline readable across the basin. Fade the horizon
    // before the edge of the available ground at each streaming distance.
    let density = match view {
        ViewDistance::Nearby => 0.00315,
        ViewDistance::Far => 0.00175,
        ViewDistance::Maximum => 0.00125,
    };
    for mut fog in world
        .query_filtered::<&mut DistanceFog, crate::frontend::WorldCamera>()
        .iter_mut(world)
    {
        fog.falloff = FogFalloff::ExponentialSquared { density };
    }
}

pub(super) fn install(world: &mut World) {
    let image = world.resource_mut::<Assets<Image>>().add(sky());
    let cameras: Vec<_> = world
        .query_filtered::<Entity, crate::frontend::WorldCamera>()
        .iter(world)
        .collect();
    let [red, green, blue] = HAZE.to_array();
    for camera in cameras {
        world.entity_mut(camera).insert((
            ColorGrading {
                global: ColorGradingGlobal {
                    post_saturation: SATURATION,
                    exposure: EXPOSURE,
                    ..default()
                },
                ..default()
            },
            Skybox {
                image: Some(image.clone()),
                brightness: 1. / Exposure::default().exposure(),
                ..default()
            },
            DistanceFog {
                color: Color::linear_rgb(red, green, blue),
                falloff: FogFalloff::ExponentialSquared { density: 0.0038 },
                directional_light_color: Color::NONE,
                ..default()
            },
            AmbientLight {
                color: Color::srgb(0.90, 0.94, 1.),
                brightness: 650.,
                ..default()
            },
        ));
    }
    for mut light in world
        .query_filtered::<&mut DirectionalLight, With<crate::floating_origin::Anchored>>()
        .iter_mut(world)
    {
        light.color = Color::srgb(1., 0.965, 0.90);
        light.illuminance = 9_000.;
    }
}

#[test]
fn cubemap_edges_and_horizon_are_continuous() {
    let horizon = Vec3::new(0.55, 0.68, 0.77);
    let sun = Vec3::new(8., 12., 6.).normalize();
    for t in [-1., -0.4, 0., 0.6, 1.] {
        assert_eq!(ray(0, -1., t), ray(4, 1., t));
        assert_eq!(ray(0, 1., t), ray(5, -1., t));
        assert_eq!(ray(2, t, 1.), ray(4, t, -1.));
        assert_eq!(sky_color(ray(0, t, 0.), horizon, sun), horizon);
    }
    assert!(sky_color(sun, horizon, sun).min_element() > 0.8);
}

#[test]
fn sky_and_lighting_do_not_change_portrait_cameras_or_preview_lights() {
    let mut world = World::new();
    world.init_resource::<Assets<Image>>();
    let camera = world.spawn(Camera3d::default()).id();
    let portrait = world
        .spawn((Camera3d::default(), crate::frontend::PreviewCamera))
        .id();
    let light = world.spawn(DirectionalLight::default()).id();
    install(&mut world);
    assert!(world.get::<Skybox>(camera).unwrap().image.is_some());
    assert!(matches!(
        world.get::<DistanceFog>(camera).unwrap().falloff,
        FogFalloff::ExponentialSquared { density: 0.0038 }
    ));
    let mut previous = 0.0038;
    for view in ViewDistance::ALL {
        continental_fog(&mut world, view);
        let FogFalloff::ExponentialSquared { density } =
            world.get::<DistanceFog>(camera).unwrap().falloff
        else {
            panic!("Expected exponential fog");
        };
        assert!(density > 0. && density < previous);
        previous = density;
    }
    assert!(world.get::<Skybox>(portrait).is_none());
    assert!(world.get::<DistanceFog>(portrait).is_none());
    assert_eq!(
        world.get::<DirectionalLight>(light).unwrap().color,
        DirectionalLight::default().color
    );
}
