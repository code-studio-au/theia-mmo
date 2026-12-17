// Shared Bevy PBR extension for baked terrain weights.
import bevy_pbr::render::{
    forward_io::{VertexOutput, FragmentOutput},
    pbr_fragment::pbr_input_from_standard_material,
    pbr_functions::{apply_pbr_lighting, main_pass_post_lighting_processing},
};

@group(constants::MATERIAL_BIND_GROUP) @binding(100) var mask: texture_2d_array<f32>;
@group(constants::MATERIAL_BIND_GROUP) @binding(101) var mask_sampler: sampler;
@group(constants::MATERIAL_BIND_GROUP) @binding(102) var palette: texture_2d_array<f32>;
@group(constants::MATERIAL_BIND_GROUP) @binding(103) var palette_sampler: sampler;

fn shade(offset: i32, weights: vec4<f32>, position: vec3<f32>, dx: vec3<f32>, dz: vec3<f32>, blend: vec3<f32>) -> vec3<f32> {
    let snow = max(0.0, 1.0 - dot(weights, vec4(1.0)));
    let stone = textureSampleGrad(palette, palette_sampler, position.zy, offset + 2, dx.zy, dz.zy).rgb * blend.x
        + textureSampleGrad(palette, palette_sampler, position.xz, offset + 2, dx.xz, dz.xz).rgb * blend.y
        + textureSampleGrad(palette, palette_sampler, position.xy, offset + 2, dx.xy, dz.xy).rgb * blend.z;
    return textureSampleGrad(palette, palette_sampler, position.xz, offset, dx.xz, dz.xz).rgb * weights.x
        + textureSampleGrad(palette, palette_sampler, position.xz, offset + 1, dx.xz, dz.xz).rgb * weights.y
        + stone * weights.z
        + textureSampleGrad(palette, palette_sampler, position.xz, offset + 3, dx.xz, dz.xz).rgb * weights.w
        + textureSampleGrad(palette, palette_sampler, position.xz, offset + 4, dx.xz, dz.xz).rgb * snow;
}

// Tilted beds and exposed seams on steep continental cuts. Both horizontal
// coordinates wrap every 16 units (128 m). Absolute Y crosses tile edges
// unchanged. The palette still supplies the rock type at each point.
fn strata(p: vec3<f32>, base: vec3<f32>, lod: f32) -> vec3<f32> {
    let folds = abs(fract(vec3(
        (p.x + 2.0 * p.z) / 16.0 + p.y * 0.082,
        (3.0 * p.x - p.z) / 16.0 - p.y * 0.143,
        (5.0 * p.z - 7.0 * p.x) / 16.0 + p.y * 0.19
    )) - vec3(0.5));
    // Break the beds along two oblique joint sets. Integer turns across a
    // tile keep the same fracture on both sides of a streaming boundary.
    let joints = vec2(
        (11.0 * p.x + 7.0 * p.z) / 16.0 + p.y * 0.23,
        (7.0 * p.x - 13.0 * p.z) / 16.0 - p.y * 0.38
    ) + vec2(folds.y - folds.z, folds.x - folds.y) * 0.72;
    let terrace = p.y * 1.16 + dot(folds, vec3(1.3, -0.75, 0.29))
        + dot(abs(fract(joints) - vec2(0.5)), vec2(0.38, -0.25));
    let bed = fract(terrace);
    let face = floor(terrace);
    let tone = sin(face * 2.17 + folds.x * 3.0) * 0.106 + sin(face * 0.61) * 0.058;
    let seam = smoothstep(0.0, 0.09, bed) * (1.0 - smoothstep(0.78, 1.0, bed));
    let lip = smoothstep(0.04, 0.14, bed) * (1.0 - smoothstep(0.14, 0.36, bed));
    let exposure = dot(folds - vec3(0.25), vec3(0.42, -0.27, 0.19));
    // Stagger the breaks from bed to bed. Continuous crossed lines read as
    // a grid on long runs of pale, exposed rock.
    let split = smoothstep(0.17, 0.38, folds.x + folds.y * 0.3);
    let cuts = fract(joints + face * vec2(0.382, -0.271) + folds.zy * 1.4);
    let panel = mix(cuts.x, cuts.y, split);
    let joint = smoothstep(0.41, 0.50, abs(panel - 0.5)) * seam;
    let ledge = tone * 1.35 + 0.31 * (seam - 1.0) + 0.16 * lip;
    let variation = ledge + (panel - 0.5) * 0.32 - joint * 0.20;
    let colour = mix(vec3(0.76, 0.83, 0.93), vec3(1.08, 1.01, 0.91), folds.z * 2.0);
    return base * colour * max(0.33, 1.0 + exposure + 0.16 * (split - 0.5)
        + variation * (1.0 - smoothstep(0.09, 0.34, lod)));
}

@fragment
fn fragment(in: VertexOutput, @builtin(front_facing) is_front: bool) -> FragmentOutput {
    var pbr = pbr_input_from_standard_material(in, is_front);
    @if(VERTEX_UVS_A && VERTEX_UVS_B) {
        // Map shared endpoints to texel centres. LOD skirts carry the same XZ.
        let size = vec2<f32>(textureDimensions(mask));
        let uv = (in.uv * (size - 1.0) + 0.5) / size;
        let weights = textureSample(mask, mask_sampler, uv, 0);
        // Texture repeats divide 128 m. Absolute height comes from the mesh,
        // so projection stays fixed through floating-origin changes.
        let position = vec3(in.uv.x * 16.0, in.uv_b.x / 8.0, in.uv.y * 16.0);
        let dx = dpdx(position);
        let dz = dpdy(position);
        let normal = abs(normalize(in.world_normal));
        let powers = pow(normal, vec3(4.0));
        let blend = powers / max(dot(powers, vec3(1.0)), 0.00001);
        let cliff = in.uv_b.y * (1.0 - smoothstep(0.68, 0.89, normal.y));
        var ground = vec3(0.0);
        if textureNumLayers(mask) > 1u {
            let mixture = textureSampleLevel(mask, mask_sampler, uv, 1, 0.0).rgb;
            for (var i = 0; i < 3; i += 1) {
                if mixture[i] > 0.0 {
                    ground += mixture[i] * (1.0 - 0.82 * cliff) * shade(i * 5, weights, position, dx, dz, blend);
                    if cliff > 0.0 {
                        // Blend the small grain with a coarser triplanar projection.
                        let mass = shade(i * 5, vec4(0.0, 0.0, 1.0, 0.0),
                            position * 0.25, dx * 0.25, dz * 0.25, blend);
                        ground += mixture[i] * cliff * 0.82 * strata(position, mass, max(length(dx), length(dz)));
                    }
                }
            }
        } else {
            ground = shade(0, weights, position, dx, dz, blend);
        }
        pbr.material.base_color = vec4(ground, 1.0);
    }
    var out: FragmentOutput;
    out.color = main_pass_post_lighting_processing(pbr, apply_pbr_lighting(pbr));
    return out;
}
