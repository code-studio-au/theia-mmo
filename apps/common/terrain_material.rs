//! Shared terrain material and original seamless surface textures for client and editor.
use bevy::{
    asset::{RenderAssetUsages, io::embedded::EmbeddedAssetRegistry},
    image::{ImageAddressMode, ImageFilterMode, ImageSampler, ImageSamplerDescriptor},
    mesh::VertexAttributeValues,
    pbr::{ExtendedMaterial, MaterialExtension},
    prelude::*,
    render::render_resource::{
        AsBindGroup, Extent3d, TextureDimension, TextureFormat, TextureViewDescriptor,
        TextureViewDimension,
    },
    shader::ShaderRef,
};
use std::path::{Path, PathBuf};
use theia_network::terrain_surface::{Biome, Season, Style};

const SHADER: &str = "theia_shared/terrain_surface.wesl";
const SIDE: usize = 64;
pub type Material = ExtendedMaterial<StandardMaterial, Surface>;

#[derive(Asset, TypePath, AsBindGroup, Clone)]
pub struct Surface {
    #[texture(100, dimension = "2d_array")]
    #[sampler(101)]
    mask: Handle<Image>,
    #[texture(102, dimension = "2d_array")]
    #[sampler(103)]
    palette: Handle<Image>,
}

impl MaterialExtension for Surface {
    fn fragment_shader() -> ShaderRef {
        "embedded://theia_shared/terrain_surface.wesl".into()
    }
}

pub fn install(app: &mut App) {
    app.world()
        .resource::<EmbeddedAssetRegistry>()
        .insert_asset(
            PathBuf::from(file!()),
            Path::new(SHADER),
            include_bytes!("terrain_surface.wesl").as_slice(),
        );
    app.add_plugins(MaterialPlugin::<Material>::default());
}

pub fn continental([lo, hi]: [[f64; 2]; 2]) -> bool {
    (hi[0] - lo[0]).max(hi[1] - lo[1]) > 8192.
}

pub fn coordinates(mesh: &mut Mesh, local_xz: [f32; 2], local_y: f32, continent: bool) {
    let Some(VertexAttributeValues::Float32x3(vertices)) = mesh.attribute(Mesh::ATTRIBUTE_POSITION)
    else {
        return;
    };
    let uv0: Vec<_> = vertices
        .iter()
        .map(|p| [(p[0] - local_xz[0]) / 128., (p[2] - local_xz[1]) / 128.])
        .collect();
    let uv1: Vec<_> = vertices
        .iter()
        .map(|p| [p[1] - local_y, f32::from(continent)])
        .collect();
    mesh.insert_attribute(Mesh::ATTRIBUTE_UV_0, uv0);
    mesh.insert_attribute(Mesh::ATTRIBUTE_UV_1, uv1);
}

pub fn mask(pixels: Vec<u8>, regional: bool) -> Image {
    let layers = if regional { 2 } else { 1 };
    let samples = (pixels.len() / (4 * layers)).isqrt() as u32;
    let mut image = Image::new(
        Extent3d {
            width: samples,
            height: samples,
            depth_or_array_layers: layers as u32,
        },
        TextureDimension::D2,
        pixels,
        TextureFormat::Rgba8Unorm,
        RenderAssetUsages::RENDER_WORLD,
    );
    image.texture_view_descriptor = Some(TextureViewDescriptor {
        dimension: Some(TextureViewDimension::D2Array),
        ..default()
    });
    image.sampler = ImageSampler::linear();
    image
}

pub fn material(mask: Handle<Image>, palette: Handle<Image>) -> Material {
    Material {
        base: StandardMaterial {
            perceptual_roughness: 0.92,
            cull_mode: None,
            opaque_render_method: bevy::material::OpaqueRendererMethod::Forward,
            ..default()
        },
        extension: Surface { mask, palette },
    }
}

fn hash(x: usize, y: usize, seed: u32) -> f32 {
    let mut n = (x as u32).wrapping_mul(0x1f123bb5)
        ^ (y as u32).wrapping_mul(0x6a51e1d5)
        ^ seed.wrapping_mul(0x01234567);
    n = (n ^ (n >> 16)).wrapping_mul(0x7feb352d);
    n = (n ^ (n >> 15)).wrapping_mul(0x846ca68b);
    ((n ^ (n >> 16)) & 65535) as f32 / 65535.
}

fn noise(x: usize, y: usize, cells: usize, seed: u32) -> f32 {
    let x = x * cells;
    let y = y * cells;
    let [a, b] = [x / SIDE, y / SIDE];
    let ease = |p| {
        let f = (p % SIDE) as f32 / SIDE as f32;
        f * f * (3. - 2. * f)
    };
    let u = ease(x);
    let v = ease(y);
    let [left, right] = [a, (a + 1) % cells];
    let [top, bottom] = [b, (b + 1) % cells];
    let upper = hash(left, top, seed).lerp(hash(right, top, seed), u);
    let lower = hash(left, bottom, seed).lerp(hash(right, bottom, seed), u);
    upper.lerp(lower, v)
}

fn palette_bytes(style: Style) -> Vec<u8> {
    let season_grass = match style.season {
        Season::Spring => [109., 150., 59.],
        Season::Summer => [112., 139., 63.],
        Season::Autumn => [156., 125., 59.],
        Season::Winter => [127., 119., 78.],
    };
    let (mut colors, seed) = match style.biome {
        Biome::Meadow => (
            [
                season_grass,
                [138., 103., 69.],
                [132., 127., 111.],
                [181., 159., 109.],
                [229., 237., 241.],
            ],
            4,
        ),
        Biome::Desert => (
            [
                [149., 136., 71.],
                [170., 112., 69.],
                [169., 105., 66.],
                [220., 177., 108.],
                [231., 228., 215.],
            ],
            57,
        ),
        Biome::Alpine => (
            [
                season_grass.map(|c| c * 0.87),
                [111., 99., 86.],
                [111., 119., 134.],
                [158., 151., 135.],
                [230., 239., 251.],
            ],
            103,
        ),
    };
    if style.biome == Biome::Desert {
        let temperature = match style.season {
            Season::Spring => 2.,
            Season::Summer => 5.,
            Season::Autumn => 0.,
            Season::Winter => -5.,
        };
        for layer in [1, 2, 3] {
            colors[layer][0] += temperature;
            colors[layer][2] -= temperature * 0.6;
        }
    }
    let mut pixels = Vec::with_capacity(SIDE * SIDE * 5 * 4);
    for (layer, color) in colors.into_iter().enumerate() {
        let seed = seed + layer as u32 * 11;
        for y in 0..SIDE {
            for x in 0..SIDE {
                let broad = noise(x, y, 5, seed) - 0.5;
                let detail = noise(x, y, 17, seed + 1) - 0.5;
                let grain = hash(x, y, seed + 2) - 0.5;
                let stripes = (std::f32::consts::TAU * (y as f32 * 6. + x as f32 * 2.)
                    / SIDE as f32
                    + broad * 4.)
                    .sin();
                let relief = match layer {
                    0 => broad * 32. + detail * 36. + grain * 11.,
                    1 => broad * 28. + detail * 24. + grain * 19.,
                    2 => broad * 57. + detail * 32. + stripes * 12.,
                    3 => broad * 26. + detail * 13. + stripes * 9. + grain * 8.,
                    _ => broad * 14. + detail * 10. + grain * 5.,
                };
                pixels.extend(color.map(|value| (value + relief).round().clamp(0., 255.) as u8));
                pixels.push(255);
            }
        }
        // Store mip levels after each layer, in Bevy's default layer-major order.
        let mut offset = pixels.len() - SIDE * SIDE * 4;
        let mut side = SIDE;
        while side > 1 {
            let start = pixels.len();
            for y in 0..side / 2 {
                for x in 0..side / 2 {
                    for channel in 0..4 {
                        let p = offset + (y * side + x) * 8 + channel;
                        let sum: u16 = [p, p + 4, p + side * 4, p + side * 4 + 4]
                            .map(|i| u16::from(pixels[i]))
                            .into_iter()
                            .sum();
                        pixels.push((sum / 4) as u8);
                    }
                }
            }
            offset = start;
            side /= 2;
        }
    }
    pixels
}

pub fn textures(style: Style, regional: bool) -> Image {
    let mut image = Image::new_uninit(
        Extent3d {
            width: SIDE as u32,
            height: SIDE as u32,
            depth_or_array_layers: if regional { 15 } else { 5 },
        },
        TextureDimension::D2,
        TextureFormat::Rgba8UnormSrgb,
        RenderAssetUsages::RENDER_WORLD,
    );
    image.data = Some(if regional {
        Biome::ALL
            .into_iter()
            .flat_map(|biome| palette_bytes(Style { biome, ..style }))
            .collect()
    } else {
        palette_bytes(style)
    });
    image.texture_descriptor.mip_level_count = SIDE.ilog2() + 1;
    image.sampler = ImageSampler::Descriptor(ImageSamplerDescriptor {
        address_mode_u: ImageAddressMode::Repeat,
        address_mode_v: ImageAddressMode::Repeat,
        mag_filter: ImageFilterMode::Linear,
        min_filter: ImageFilterMode::Linear,
        mipmap_filter: ImageFilterMode::Linear,
        ..default()
    });
    image
}
