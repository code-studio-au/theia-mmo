#!/usr/bin/env python3
"""Prepare the owned bow prop libraries and the Bows and Crossbows weapon demos."""
import argparse
from pathlib import Path
from tarfile import open as open_tar
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import bpy

from prepare_sidekick_combat import fbx_from_zip
from prepare_sidekick_lab import glb_document

ASSET_MODELS = {
    'polygon-bow': 'SM_Rigged_Bow_Testing',
    'polygon-native-bow': 'SM_Rigged_Bow_NativeAmerican_Testing',
    'polygon-crossbow': 'SM_Rigged_CrossBow_Testing',
}
COMBAT_MODELS = {
    'Cmp': ('compound-bow', 'Wep_CompoundBow_01'),
    'Lng': ('longbow', 'Wep_LongBow_01'),
    'Rcv': ('recurve-bow', 'Wep_RecurveBow_01'),
}


def load(path, animation):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(path), use_anim=animation,
                             automatic_bone_orientation=False, use_custom_props=False)
    return set(bpy.data.objects) - before


def rig(objects):
    armature, = (obj for obj in objects if obj.type == 'ARMATURE')
    return armature


def export(output, names):
    pending = output.with_suffix('.pending.glb')
    bpy.ops.export_scene.gltf(
        filepath=str(pending), export_format='GLB', export_animations=True,
        export_animation_mode='ACTIONS', export_anim_single_armature=True,
        export_frame_range=False, export_anim_slide_to_zero=True,
        export_rest_position_armature=True, export_force_sampling=True,
        export_yup=True, export_skins=True, export_influence_nb=4,
        export_cameras=False, export_lights=False)
    document = glb_document(pending)
    if {a['name'] for a in document['animations']} != set(names) or not document.get('skins'):
        raise ValueError(f'Incomplete skinned export for {output}')
    pending.replace(output)


def unpack_asset(archive, suffix, work):
    path, = [m for m in archive.getmembers() if m.name.endswith('/pathname')
             and archive.extractfile(m).read().decode().strip().endswith(suffix)]
    entry = archive.getmember(path.name.rsplit('/', 1)[0] + '/asset')
    if not entry.isfile() or entry.size > 128 * 1024 * 1024:
        raise ValueError(f'Invalid asset for {suffix}')
    output = work / Path(suffix).name
    output.write_bytes(archive.extractfile(entry).read())
    return output


def material(name, image=None):
    result = bpy.data.materials.new(name)
    result.use_nodes = True
    shader = next(n for n in result.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Base Color'].default_value = (0.29, 0.17, 0.085, 1)
    shader.inputs['Roughness'].default_value = .76
    if image:
        texture = result.node_tree.nodes.new('ShaderNodeTexImage')
        texture.image = bpy.data.images.load(str(image))
        texture.image.pack()
        texture.interpolation = 'Closest'
        result.node_tree.links.new(texture.outputs['Color'], shader.inputs['Base Color'])
    return result


def paint(mesh, mat):
    mesh.data.materials.clear()
    mesh.data.materials.append(mat)
    for polygon in mesh.data.polygons:
        polygon.material_index = 0


def prepare_asset_weapons(package, output, work):
    with open_tar(package, 'r:gz') as archive:
        palette = unpack_asset(archive, '/PolygonBowCrossbow/Textures/PolygonBowCrossbow_01.png', work)
        for label, stem in ASSET_MODELS.items():
            fbx = unpack_asset(archive, '/PolygonBowCrossbow/Models/' + stem + '.fbx', work)
            bpy.ops.wm.read_factory_settings(use_empty=True)
            objects = load(fbx, True)
            armature = rig(objects)
            action = armature.animation_data.action
            action.name = 'Draw and release'
            mat = material('Bows and Crossbows', palette)
            for obj in objects:
                if obj.type == 'MESH':
                    paint(obj, mat)
            export(output / (label + '.glb'), [action.name])


def transfer_action(target, source, action_name):
    scene = bpy.context.scene
    source_action = source.animation_data.action
    first, last = map(round, source_action.frame_range)
    if set(target.pose.bones.keys()) != set(source.pose.bones.keys()):
        raise ValueError(f'Incompatible prop skeleton for {action_name}')
    action = bpy.data.actions.new(action_name)
    action.use_fake_user = True
    target.animation_data.action = action
    conversion = target.matrix_world.inverted() @ source.matrix_world
    previous = {}
    for frame in range(first, last + 1):
        scene.frame_set(frame)
        desired = {}
        for bone in target.data.bones:
            parent = bone.parent
            matrix = conversion @ source.pose.bones[bone.name].matrix
            desired[bone.name] = matrix
            pose = target.pose.bones[bone.name]
            parents = {} if parent is None else dict(parent_matrix=desired[parent.name],
                                                      parent_matrix_local=parent.matrix_local)
            pose.matrix_basis = bone.convert_local_to_pose(matrix, bone.matrix_local, invert=True, **parents)
            rotation = pose.rotation_quaternion.copy()
            if bone.name in previous:
                rotation.make_compatible(previous[bone.name])
            pose.rotation_quaternion = rotation
            previous[bone.name] = rotation
            for channel in ('location', 'rotation_quaternion', 'scale'):
                pose.keyframe_insert(channel, frame=frame)
    return source_action


def prepare_bow(archive, kind, output, work):
    label, stem = COMBAT_MODELS[kind]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    model, _ = fbx_from_zip(archive, stem, work, 'SourceFiles/Models/Bows/')
    objects = load(model, False)
    target = rig(objects)
    target.animation_data_create()
    for bone in target.pose.bones:
        bone.rotation_mode = 'QUATERNION'
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = 30, 1.
    main_meshes = {stem.lower(), (stem[:-2] + 'String_01').lower()}
    for obj in objects:
        if obj.type == 'MESH' and obj.name.lower() not in main_meshes:
            bpy.data.objects.remove(obj, do_unlink=True)
    mat = material('Bow')
    for obj in bpy.data.objects:
        if obj.type == 'MESH':
            paint(obj, mat)
    prefix = 'SourceFiles/Animations/Sidekick/'
    names = sorted(Path(n).stem for n in archive.namelist() if n.startswith(prefix)
                   and n.endswith('.fbx') and Path(n).stem.startswith(f'A_MOD_BOW_{kind}_'))
    if not names:
        raise ValueError(f'Missing {kind} prop animations')
    for name in names:
        path, _ = fbx_from_zip(archive, name, work, prefix)
        source_objects = load(path, True)
        source_action = transfer_action(target, rig(source_objects), name)
        for obj in source_objects:
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.actions.remove(source_action)
        print(name, flush=True)
    target.animation_data.action = None
    export(output / (label + '.glb'), names)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bow', type=Path, required=True)
    parser.add_argument('--weapons', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--set', choices=('assets', *COMBAT_MODELS))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='sidekick-bow-props-') as temporary:
        work = Path(temporary)
        if args.set in (None, 'assets'):
            prepare_asset_weapons(args.weapons, args.output, work)
        with ZipFile(args.bow) as archive:
            for kind in COMBAT_MODELS:
                if args.set in (None, kind):
                    prepare_bow(archive, kind, args.output, work)
