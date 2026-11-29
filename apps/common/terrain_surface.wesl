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
        let powers = pow(abs(normalize(in.world_normal)), vec3(4.0));
        let blend = powers / max(dot(powers, vec3(1.0)), 0.00001);
        var ground = vec3(0.0);
        if textureNumLayers(mask) > 1u {
            let mixture = textureSampleLevel(mask, mask_sampler, uv, 1, 0.0).rgb;
            for (var i = 0; i < 3; i += 1) {
                if mixture[i] > 0.0 {
                    ground += mixture[i] * shade(i * 5, weights, position, dx, dz, blend);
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
