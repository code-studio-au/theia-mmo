#!/usr/bin/env python3
"""Stage rabbit and fox model art from the owned Polyperfect Unity package."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import struct
import tempfile

import bpy
from PIL import Image

from unity_package import extract_selected, inspect
from unity_materials import properties
from unity_scene import Sources, records


ANIMALS = {
    'rabbit': ('Rabbit_Rig.fbx', {'Take 001': 'Preview'}),
    'fox': ('Fox.fbx', {'Fox_Idle': 'Idle', 'Fox_Walk': 'Walk', 'Fox_Run': 'Run'}),
}


def base_texture(material_path, by_guid):
    material, = (record['fields'] for record in records(material_path).values() if record['kind'] == 21)
    textures = properties(material['m_SavedProperties']['m_TexEnvs'])
    for name in ('_MainTex', '_BaseMap'):
        if name in textures and (guid := textures[name]['m_Texture'].get('guid')) in by_guid:
            return by_guid[guid]
    raise ValueError(f'Missing base texture for {material_path.name}')


def convert(source, model, texture, species, clips, output):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(source.checked(model)), use_anim=True,
                             use_custom_props=False, use_image_search=False)
    rig, = (obj for obj in bpy.data.objects if obj.type == 'ARMATURE')
    mesh, = (obj for obj in bpy.data.objects if obj.type == 'MESH')
    material = bpy.data.materials.new(species.title())
    material.use_nodes = True
    shader = next(node for node in material.node_tree.nodes if node.type == 'BSDF_PRINCIPLED')
    palette = material.node_tree.nodes.new('ShaderNodeTexImage')
    palette.image = bpy.data.images.load(str(source.checked(texture)))
    palette.image.colorspace_settings.name = 'sRGB'
    material.node_tree.links.new(palette.outputs['Color'], shader.inputs['Base Color'])
    shader.inputs['Roughness'].default_value = .85
    mesh.data.materials.clear()
    mesh.data.materials.append(material)
    for face in mesh.data.polygons:
        face.material_index = 0
    for obj in bpy.data.objects:
        if obj.animation_data:
            obj.animation_data_clear()

    retained = set()
    for action in list(bpy.data.actions):
        host, clip, _ = action.name.split('|')
        if host == rig.name and clip in clips:
            action.name = clips[clip]
            action.use_fake_user = True
            retained.add(clip)
        else:
            bpy.data.actions.remove(action)
    if retained != set(clips):
        raise ValueError(f'{species} FBX did not contain its expected clips')
    rig.animation_data_create()
    bpy.ops.export_scene.gltf(
        filepath=str(output.resolve()), export_format='GLB', export_animations=True,
        export_animation_mode='ACTIONS', export_anim_single_armature=True,
        export_rest_position_armature=True, export_frame_range=False, export_force_sampling=True,
        export_anim_slide_to_zero=True, export_skins=True, export_yup=True,
        export_all_influences=False, export_influence_nb=4, export_vertex_color='NONE',
        export_cameras=False, export_lights=False,
    )
    return verify(output, source.checked(texture), model, set(clips.values()))


def verify(output, palette, model, clips):
    data = output.read_bytes()
    if struct.unpack_from('<4sII', data) != (b'glTF', 2, len(data)):
        raise ValueError('Invalid Blender GLB export')
    length, kind = struct.unpack_from('<I4s', data, 12)
    if kind != b'JSON':
        raise ValueError('Missing GLB JSON')
    glb = json.loads(data[20:20 + length])
    binary = data[28 + length:]
    if any(len(glb[key]) != 1 for key in ('meshes', 'skins', 'images')):
        raise ValueError('Expected a single skinned mesh and embedded palette')
    durations = {
        animation['name']: max(glb['accessors'][sampler['input']]['max'][0]
                               for sampler in animation['samplers'])
        for animation in glb['animations']
    }
    if set(durations) != clips or any(not 0.1 < value < 15 for value in durations.values()):
        raise ValueError('Unexpected exported clip set or duration')
    joints = len(glb['skins'][0]['joints'])
    if joints < 10 or any(len(clip['channels']) < 10 for clip in glb['animations']):
        raise ValueError('Wildlife export lost its skeleton animation')
    view = glb['bufferViews'][glb['images'][0]['bufferView']]
    start = view.get('byteOffset', 0)
    with Image.open(io.BytesIO(binary[start:start + view['byteLength']])) as embedded, Image.open(palette) as original:
        if embedded.size != original.size or embedded.convert('RGBA').tobytes() != original.convert('RGBA').tobytes():
            raise ValueError('Embedded wildlife palette differs from the source')
    return {'source': model, 'palette': palette.name, 'sha256': hashlib.sha256(data).hexdigest(),
            'joints': joints, 'durations': durations}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package', type=Path)
    parser.add_argument('output', type=Path, help='new local wildlife directory beside the scenery catalogue')
    args = parser.parse_args()
    inventory = inspect(args.package)
    by_guid = {entry['guid']: path for path, entry in inventory.items()}
    if args.output.exists() or args.output.is_symlink():
        raise FileExistsError(args.output)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as temporary:
        scratch = Path(temporary)
        staged = scratch / 'wildlife'
        staged.mkdir()
        specs = {}
        for species, (model_name, clips) in ANIMALS.items():
            model, = (name for name in inventory if Path(name).name == model_name)
            material, = (name for name in inventory if Path(name).name == species.title() + '.mat')
            extracted = scratch / species
            extract_selected(args.package, extracted, [material])
            texture = base_texture(extracted / material, by_guid)
            specs[species] = (model, material, texture, clips)
        root = scratch / 'source'
        extract_selected(args.package, root, sorted({name for spec in specs.values() for name in spec[:3]}),
                         include_meta=True)
        source = Sources(root)
        report = {species: convert(source, model, texture, species, clips, staged / f'{species}.glb')
                  for species, (model, _, texture, clips) in specs.items()}
        (staged / 'conversion.json').write_text(json.dumps(report, indent=2) + '\n')
        staged.rename(args.output)
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
