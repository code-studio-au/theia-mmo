#!/usr/bin/env python3
"""Bake one owned Fantasy Knight and its Sidekick animation clips for the Bevy lab."""
import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import tempfile
from zipfile import ZipFile

from prepare_sidekick_lab import digest, glb_document, paint_palette

PRESET = 'SIDEKICK_Fantasy_Knights/FantasyKnights_01'
HALFLING_PRESET = 'THEIA_Dominion/Halfling'
LOCOMOTION = {
    'Idle': 'A_MOD_BL_Idle_Standing_Masc',
    'Walk': 'A_MOD_BL_Walk_FwdStrafeF_Masc',
    'Run': 'A_MOD_BL_Run_FwdStrafeF_Masc',
}
SWORD = {
    'Ready': 'A_MOD_SWD_Idle_Base_Neut',
    'Enter': 'A_MOD_SWD_Idle_Masc_ToBase_Neut',
    'Combo A': 'A_MOD_SWD_Attack_LightCombo01A_Neut',
    'Combo B': 'A_MOD_SWD_Attack_LightCombo01B_Neut',
    'Combo C': 'A_MOD_SWD_Attack_LightCombo01C_Neut',
    'Recover': 'A_MOD_SWD_Attack_LightCombo01C_ReturnToIdle_Neut',
    'Exit': 'A_MOD_SWD_Idle_Base_ToIdle_Masc',
}


GAME_LOCOMOTION = LOCOMOTION | {
    'Jump': 'A_MOD_BL_Jump_Idle_Masc',
    **{
        gait + direction: f'A_MOD_BL_{gait}_{stem}_Masc'
        for gait in ('Walk', 'Run')
        for direction, stem in [
            ('Back', 'BckStrafeB'), ('Left', 'FwdStrafeL'), ('Right', 'FwdStrafeR'),
            ('ForwardLeft', 'FwdStrafeFL'), ('ForwardRight', 'FwdStrafeFR'),
            ('BackLeft', 'BckStrafeBL'), ('BackRight', 'BckStrafeBR'),
        ]
    },
}
GAME_SWORD = {
    'SwordIdle': SWORD['Ready'],
    'Death': 'A_MOD_SWD_Death_B_Neut',
}
COMBO_SEGMENTS = ('Combo A', 'Combo B', 'Combo C', 'Recover')
SINGLE_SEGMENTS = ('Combo A', 'Recover A')


def bake_sequence(bpy, scene, rig, name, names):
    frames = []
    segments = {}
    for segment in names:
        source = bpy.data.actions[segment]
        rig.animation_data.action = source
        first, last = map(round, source.frame_range)
        segments[segment] = len(frames) / 30
        for frame in range(first, last + 1):
            scene.frame_set(frame)
            frames.append([
                (bone.location.copy(), bone.rotation_quaternion.copy(), bone.scale.copy())
                for bone in rig.pose.bones
            ])
    action = bpy.data.actions.new(name)
    action.use_fake_user = True
    rig.animation_data.action = action
    previous = {}
    for frame, transforms in enumerate(frames, 1):
        for bone, (location, rotation, scale) in zip(rig.pose.bones, transforms):
            if bone.name in previous:
                rotation.make_compatible(previous[bone.name])
            previous[bone.name] = rotation
            bone.location, bone.rotation_quaternion, bone.scale = location, rotation, scale
            for channel in ('location', 'rotation_quaternion', 'scale'):
                bone.keyframe_insert(channel, frame=frame)
    return dict(frames=len(frames), seconds=(len(frames)-1)/30, segment_starts_seconds=segments)


def fbx_from_zip(archive, stem, directory, prefix):
    matches = [n for n in archive.infolist()
               if n.filename.startswith(prefix) and Path(n.filename).name == stem + '.fbx']
    if len(matches) != 1 or matches[0].file_size > 128 * 1024 * 1024:
        raise ValueError(f'Expected one bounded source FBX for {stem}')
    entry = matches[0]
    out = directory / (stem + '.fbx')
    out.write_bytes(archive.read(entry))
    return out, {'path': entry.filename, 'sha256': digest(out)}


def prepare(root, locomotion, sword_archive, source_cache, game_output=None,
            preview_output=None, bow_archive=None, dwarf_preview=False, dwarf_height_cut=0.,
            halfling_preview=False, orc_preview=False):
    import bpy
    import numpy as np
    from mathutils import Matrix

    def load(path, animation=False):
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=str(path), use_anim=animation,
                                 automatic_bone_orientation=False, use_custom_props=False)
        return set(bpy.data.objects) - before

    def armature(objects):
        rigs = [o for o in objects if o.type == 'ARMATURE']
        if len(rigs) != 1:
            raise ValueError('Expected one Sidekick armature')
        return rigs[0]

    def max_delta(a, b):
        return max(abs(a[i][j] - b[i][j]) for i in range(4) for j in range(4))

    output = game_output or preview_output or root
    output.mkdir(parents=True, exist_ok=True)
    movement_clips, sword_clips = (GAME_LOCOMOTION, GAME_SWORD) if game_output else (LOCOMOTION, SWORD)
    if game_output:
        sword_clips = sword_clips | {name: SWORD[name] for name in COMBO_SEGMENTS}
        sword_clips['Recover A'] = 'A_MOD_SWD_Attack_LightCombo01A_ReturnToIdle_Neut'
    catalogue = json.loads((root / 'catalogue.json').read_text())
    preset = next(p for p in catalogue['presets'] if p['id'] == PRESET)
    shaped_preview = dwarf_preview or halfling_preview or orc_preview
    if shaped_preview:
        from sidekick_dwarf import DEPTH, WIDTH, ground_feet, height_profile, reshape, retarget_translation

        height_cut = .134 if halfling_preview else dwarf_height_cut
        if orc_preview:
            import sidekick_orc

            height, width, depth = sidekick_orc.HEIGHT, sidekick_orc.WIDTH, sidekick_orc.DEPTH
            preset = sidekick_orc.source_preset(catalogue)
        else:
            height, width, depth = height_profile(height_cut), WIDTH, DEPTH
            human = next(p for p in catalogue['presets'] if p['id'] == 'SIDEKICK_Starter/HumanSpecies_03')
            preset = dict(preset, parts=preset['parts'].copy())
            # Expose the face and keep the shoulder silhouette visible during review.
            for slot in ('22', '24', '29', '30'):
                preset['parts'].pop(slot)
            for slot in ('2', '9'):
                preset['parts'][slot] = human['parts'][slot]
            if halfling_preview:
                preset.update(name='Dominion Halfling', species='Halfling', body=[0., 0., -1.])
            else:
                preset.update(name='Dwarf Prototype', species='Dwarf', body=[0., .45, .35])
        if halfling_preview or orc_preview:
            preset_id = sidekick_orc.PRESET if orc_preview else HALFLING_PRESET
            pack_name = 'Orc' if orc_preview else 'Dominion'
            pack_index = len(catalogue['packs'])
            preset.update(id=preset_id, pack=pack_index)
            catalogue['packs'].append(dict(name=pack_name, presets=[preset_id]))
            catalogue['presets'].append(preset)
            catalogue['combat_preset'] = preset_id
            catalogue['fingerprint'] += '-orc' if orc_preview else '-dominion-halfling'
            for part_id in preset['parts'].values():
                catalogue['parts'][part_id]['packs'].append(pack_index)
        else:
            original_preset = next(p for p in catalogue['presets'] if p['id'] == PRESET)
            original_preset.update(preset)
    jobs = {j['id']: j for j in json.loads((root / 'conversion-jobs.json').read_text())}
    resolved = {}
    if source_cache is not None:
        for report in source_cache.rglob('extraction.json'):
            for name, entry in json.loads(report.read_text())['selected'].items():
                if name.endswith('.fbx'):
                    resolved.setdefault(entry['sha256'], report.parent / name)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    rig, meshes, samples = None, [], []
    bind_error = 0.
    palette = bpy.data.materials.new('Sidekick palette')
    palette.diffuse_color = (1, 1, 1, 1)
    muscle = np.interp(preset['body'][1], (0., .5, 1.),
                       (0., preset.get('muscle_midpoint', .5), preset.get('muscle_maximum', 1.)))
    body_morphs = dict(masculineFeminine=preset['body'][0], defaultBuff=muscle,
                       defaultSkinny=max(-preset['body'][2], 0), defaultHeavy=max(preset['body'][2], 0))
    meshes_by_slot = []
    for slot, part_id in preset['parts'].items():
        job = jobs[part_id]
        path = resolved.get(job['sha256'], Path(job['source']))
        if digest(path) != job['sha256']:
            raise ValueError(f'Changed prepared source {path.name}')
        objects = load(path)
        part_rig = armature(objects)
        if rig is None:
            rig = part_rig
            rig.name = 'SidekickKnightRig'
        missing = [b for b in part_rig.data.bones if b.name not in rig.data.bones]
        if missing:
            bpy.context.view_layer.objects.active = rig
            bpy.ops.object.mode_set(mode='EDIT')
            for original in missing:
                b = rig.data.edit_bones.new(original.name)
                b.parent = rig.data.edit_bones[original.parent.name]
                b.matrix = rig.matrix_world.inverted() @ part_rig.matrix_world @ original.matrix_local
                b.length = original.length
            bpy.ops.object.mode_set(mode='OBJECT')
        for b in part_rig.data.bones:
            other = rig.data.bones.get(b.name)
            if other is None or (b.parent and b.parent.name) != (other.parent and other.parent.name):
                raise ValueError(f'Part skeleton mismatch {path.name}: {b.name}')
            error = max_delta(part_rig.matrix_world @ b.matrix_local, rig.matrix_world @ other.matrix_local)
            bind_error = max(error, bind_error)
            if error > .08:
                raise ValueError(f'Part bind mismatch {path.name}: {b.name} ({error})')
        for mesh in sorted((o for o in objects if o.type == 'MESH'), key=lambda o: o.name):
            world = mesh.matrix_world.copy()
            mesh.parent = rig
            mesh.matrix_world = world
            for modifier in mesh.modifiers:
                if modifier.type == 'ARMATURE':
                    modifier.object = rig
            mesh.data.materials.clear()
            mesh.data.materials.append(palette)
            meshes.append(mesh)
            if orc_preview:
                meshes_by_slot.append((slot, mesh))
        if part_rig != rig:
            bpy.data.objects.remove(part_rig, do_unlink=True)

    original_bind = reshape(bpy, rig, meshes, height, width, depth) if shaped_preview else None
    if orc_preview:
        sidekick_orc.add_leg_muscle(rig, meshes_by_slot)
        sidekick_orc.add_elbow_muscle(rig, meshes_by_slot, muscle, preset['muscle_maximum'])
        sidekick_orc.add_wrist_fit(rig, meshes_by_slot, preset['muscle_maximum'])
        sidekick_orc.fit_elbow_join(rig, meshes_by_slot)
    if shaped_preview:
        pelvis = rig.data.bones['pelvis']
        pelvis_joints = [b.name for b in [pelvis, *pelvis.children_recursive]]
    # Measure reduction on the final rig under the preset's actual body morphs.
    for mesh in meshes:
        world = mesh.matrix_world
        keys = mesh.data.shape_keys
        if keys:
            for key in list(keys.key_blocks)[1:]:
                key.value = body_morphs.get(key.name, 0.)
        vertices = []
        for v in mesh.data.vertices:
            groups = sorted(((g.weight, mesh.vertex_groups[g.group].name)
                             for g in v.groups if g.weight > 1e-8), reverse=True)
            if len(groups) <= 4:
                continue
            point = v.co.copy()
            if keys:
                for key in list(keys.key_blocks)[1:]:
                    if key.value:
                        point += key.value * (key.data[v.index].co - keys.reference_key.data[v.index].co)
            vertices.append((groups, tuple(world @ point) + (1.,)))
        if keys:
            for key in list(keys.key_blocks)[1:]:
                key.value = 0.
        if vertices:
            names = sorted({name for groups, _ in vertices for _, name in groups})
            index = {name: i for i, name in enumerate(names)}
            difference = np.zeros((len(vertices), len(names)))
            for i, (groups, _) in enumerate(vertices):
                total = sum(w for w, _ in groups)
                top = sum(w for w, _ in groups[:4])
                for j, (weight, name) in enumerate(groups):
                    difference[i, index[name]] = weight / total - (weight / top if j < 4 else 0.)
            samples.append((mesh.name, names, difference, np.array([p for _, p in vertices])))

    inverse_bind = {b.name: (rig.matrix_world @ b.matrix_local).inverted() for b in rig.data.bones}
    rig.animation_data_create()
    for bone in rig.pose.bones:
        bone.rotation_mode = 'QUATERNION'
    scene.render.fps, scene.render.fps_base = 30, 1.
    clips, source_details = {}, {}
    with ExitStack() as stack:
        work = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix='sidekick-combat-')))
        movement = stack.enter_context(ZipFile(locomotion))
        combat = stack.enter_context(ZipFile(sword_archive))
        sources = {name: (movement, stem) for name, stem in movement_clips.items()}
        sources.update({name: (combat, stem) for name, stem in sword_clips.items()})
        bulk = set()
        if bow_archive:
            bow = stack.enter_context(ZipFile(bow_archive))
            for package in (combat, bow):
                for path in package.namelist():
                    if not path.startswith('SourceFiles/Animations/Sidekick/') or not path.endswith('.fbx'):
                        continue
                    stem = Path(path).stem
                    if package == bow and stem.split('_')[3] in {'Cmp', 'Lng', 'Rcv'}:
                        continue
                    sources[stem] = (package, stem)
                    bulk.add(stem)
        if game_output:
            from PIL import Image
            palette_bytes = paint_palette(catalogue['base_palette'], catalogue['properties'], preset['colours'])
            palette_file = work / 'Fantasy Knight palette.png'
            Image.frombytes('RGBA', (32, 32), palette_bytes).save(palette_file)
            palette_image = bpy.data.images.load(str(palette_file))
            palette_image.pack()
            palette.use_nodes = True
            shader = next(n for n in palette.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            shader.inputs['Roughness'].default_value = .75
            texture = palette.node_tree.nodes.new('ShaderNodeTexImage')
            texture.interpolation = 'Closest'
            texture.image = palette_image
            palette.node_tree.links.new(texture.outputs['Color'], shader.inputs['Base Color'])
        weapon_path, source_details['Sword'] = fbx_from_zip(combat, 'SM_Wep_Sword_01', work, 'SourceFiles/Models/')
        weapon, = load(weapon_path)
        sword_world = weapon.matrix_world.copy()
        weapon.name = 'SidekickDemoSword'
        weapon.parent = rig
        weapon.parent_type = 'BONE'
        weapon.parent_bone = 'prop_r'
        # Blender parents at the bone tail. Move the mount to the head,
        # then express the prop's imported FBX axes in the armature's space.
        weapon.matrix_parent_inverse = Matrix.Translation((0, -rig.data.bones['prop_r'].length, 0))
        weapon.matrix_basis = rig.matrix_world.inverted() @ sword_world
        weapon.data.materials.clear()
        steel = bpy.data.materials.new('Demo sword steel')
        steel.diffuse_color = (.47, .53, .62, 1.)
        steel.metallic, steel.roughness = .58, .29
        weapon.data.materials.append(steel)
        for poly in weapon.data.polygons:
            poly.material_index = 0
        for name, (archive, stem) in sources.items():
            path, source_details[name] = fbx_from_zip(
                archive, stem, work, 'SourceFiles/Animations/Sidekick/')
            source_objects = load(path, True)
            source = armature(source_objects)
            original = source.animation_data.action
            frames = original.frame_range
            first, last = map(round, frames)
            if abs(first - frames[0]) > .001 or abs(last - frames[1]) > .001 or last < first:
                raise ValueError(f'Unexpected frame range for {name}: {tuple(frames)}')
            if scene.render.fps != 30 or abs(scene.render.fps_base - 1.) > .001:
                raise ValueError(f'Expected a 30 fps source: {name}')
            if name not in bulk and ('prop_r' not in source.pose.bones or 'hand_r' not in source.pose.bones):
                raise ValueError(f'Missing source grip in {name}')
            conversion = rig.matrix_world.inverted() @ source.matrix_world
            action = bpy.data.actions.new(name)
            action.use_fake_user = True
            rig.animation_data.action = action
            pose_error, worst, worst_part = 0., 0., None
            previous = {}
            grip_distances = []
            root_positions = []
            inherited_joints = sorted(set(rig.pose.bones.keys()) - set(source.pose.bones.keys()))
            for frame in range(first, last + 1):
                scene.frame_set(frame)
                desired = {}
                authored = {}
                for b in rig.data.bones:
                    parent = b.parent
                    source_pose = source.pose.bones.get(b.name)
                    if source_pose is not None:
                        # Animation-only FBXs import with a posed rest rig. Copy the
                        # evaluated authored transforms, not deltas from that rest pose.
                        desired[b.name] = conversion @ source_pose.matrix
                        if original_bind is not None:
                            authored[b.name] = desired[b.name].copy()
                            if parent is not None:
                                desired[b.name].translation += retarget_translation(
                                    b, parent, authored[parent.name], original_bind, desired[parent.name])
                    elif parent is not None:
                        desired[b.name] = desired[parent.name] @ parent.matrix_local.inverted() @ b.matrix_local
                        if original_bind is not None:
                            authored[b.name] = (authored[parent.name]
                                @ original_bind[parent.name].inverted() @ original_bind[b.name])
                    else:
                        raise ValueError(f'Missing animation root in {name}')
                if original_bind is not None:
                    ground_feet(rig, authored, desired, pelvis_joints, height)
                for b in rig.data.bones:
                    parent = b.parent
                    kwargs = {} if parent is None else dict(parent_matrix=desired[parent.name],
                                                              parent_matrix_local=parent.matrix_local)
                    pose = rig.pose.bones[b.name]
                    pose.matrix_basis = b.convert_local_to_pose(desired[b.name], b.matrix_local, invert=True, **kwargs)
                    q = pose.rotation_quaternion.copy()
                    if b.name in previous:
                        q.make_compatible(previous[b.name])
                    pose.rotation_quaternion = q
                    previous[b.name] = q
                    for channel in ('location', 'rotation_quaternion', 'scale'):
                        pose.keyframe_insert(channel, frame=frame)
                if name in bulk:
                    continue
                bpy.context.view_layer.update()
                pose_error = max(pose_error, *(max_delta(rig.matrix_world @ rig.pose.bones[b].matrix,
                                                         rig.matrix_world @ desired[b]) for b in desired))
                root_positions.append(tuple(rig.matrix_world @ rig.pose.bones['root'].matrix.translation))
                wrist = rig.matrix_world @ rig.pose.bones['hand_r'].matrix.translation
                socket = rig.matrix_world @ rig.pose.bones['prop_r'].matrix.translation
                grip_distances.append((wrist - socket).length)
                skin = {b: np.array(rig.matrix_world @ rig.pose.bones[b].matrix @ inverse_bind[b])[:3] for b in desired}
                for mesh_name, bones, diff, points in samples:
                    displacement = np.einsum('vb,bij,vj->vi', diff, np.array([skin[b] for b in bones]), points)
                    error = float(np.linalg.norm(displacement, axis=1).max())
                    if error > worst:
                        worst, worst_part = error, mesh_name
            if pose_error > .0001:
                raise ValueError(f'Pose transfer error in {name}: {pose_error}')
            horizontal_root = float(np.ptp(np.array(root_positions)[:, :2], axis=0).max()) if root_positions else None
            if game_output and horizontal_root > .002:
                raise ValueError(f'{name} moves the horizontal root: {horizontal_root} m')
            clips[name] = dict(frames=last-first+1, seconds=(last-first)/30,
                               max_pose_matrix_error=pose_error,
                               max_weight_reduction_metres=worst, worst_part=worst_part,
                               wrist_to_socket_metres=[min(grip_distances), max(grip_distances)] if grip_distances else None,
                               inherited_joints=inherited_joints, horizontal_root_span_metres=horizontal_root)
            for obj in source_objects:
                bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.actions.remove(original)
            print(name, clips[name], flush=True)
    if game_output:
        for name, segments in (('SwordCombo', COMBO_SEGMENTS), ('SwordAttack', SINGLE_SEGMENTS)):
            clips[name] = bake_sequence(bpy, scene, rig, name, segments)
            source_details[name] = {segment: source_details[segment] for segment in segments}
        for name in set(COMBO_SEGMENTS) | set(SINGLE_SEGMENTS):
            clips.pop(name)
            source_details.pop(name)
            bpy.data.actions.remove(bpy.data.actions[name])
    rig.animation_data.action = None
    scene.frame_set(0)
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    if game_output:
        for mesh in meshes:
            if mesh.data.shape_keys:
                for key in list(mesh.data.shape_keys.key_blocks)[1:]:
                    key.value = body_morphs.get(key.name, 0.)
    pending = output / 'character.pending.glb' if game_output else output / 'fantasy-knight-combat.pending.glb'
    bpy.ops.export_scene.gltf(
        filepath=str(pending), export_format='GLB',
        export_animations=True, export_animation_mode='ACTIONS', export_anim_single_armature=True,
        export_rest_position_armature=True, export_frame_range=False, export_force_sampling=True,
        export_anim_slide_to_zero=True, export_vertex_color='NONE', export_all_vertex_colors=False,
        export_skins=True, export_yup=True, export_cameras=False, export_lights=False,
        export_morph=True, export_morph_animation=False, export_influence_nb=4)
    doc = glb_document(pending)
    exported = {a['name'] for a in doc['animations']}
    if exported != set(clips) or len(doc['skins']) != 1:
        raise ValueError(f'Unexpected exported animations or skins: {exported}, {len(doc["skins"])}')
    socket = next(n for n in doc['nodes'] if n.get('name') == 'prop_r')
    if [doc['nodes'][i].get('name') for i in socket.get('children', [])] != ['SidekickDemoSword']:
        raise ValueError('Sword is not mounted to the exported prop_r')
    joint_nodes = set(doc['skins'][0]['joints'])
    expected_channels = {(i, target) for i in joint_nodes for target in ('translation', 'rotation', 'scale')}
    for animation in doc['animations']:
        observed = {(c['target']['node'], c['target']['path']) for c in animation['channels']}
        if observed != expected_channels or len(animation['channels']) != len(expected_channels):
            raise ValueError(f"Incomplete exported channels for {animation['name']}")
    if game_output:
        if (len(doc.get('images', [])) != 1 or not doc.get('samplers')
                or doc['samplers'][0].get('magFilter') != 9728
                or not any(any(w > 0 for w in mesh.get('weights', [])) for mesh in doc['meshes'])):
            raise ValueError('Game visual lost its embedded nearest palette or preset morphs')
        if clips['SwordAttack']['frames'] != 49:
            raise ValueError('SwordAttack frame count differs from the inspected swing and recovery')
        if clips['SwordCombo']['frames'] != 93:
            raise ValueError('SwordCombo frame count differs from the inspected source sequence')
    report = dict(schema=1, preset=preset['id'], parts=len(meshes), joints=len(rig.data.bones),
                  catalogue=catalogue['fingerprint'], max_part_bind_matrix_error=bind_error,
                  revised_vertices=sum(len(points) for _, _, _, points in samples), clips=clips,
                  locomotion_zip_sha256=digest(locomotion), sword_zip_sha256=digest(sword_archive),
                  sources=source_details, glb_sha256=digest(pending))
    pending.replace(output / ('character.glb' if game_output else 'fantasy-knight-combat.glb'))
    if shaped_preview:
        if orc_preview:
            report['profile'] = 'orc'
            catalogue['animation_height_profile'] = height
        else:
            report['profile'] = 'dominion-halfling' if halfling_preview else 'dwarf'
            report['height_cut_metres'] = height_cut
            catalogue['dwarf_height_cut_metres'] = height_cut
        (output / 'parts').symlink_to(root / 'parts', target_is_directory=True)
        (output / 'catalogue.json').write_text(json.dumps(catalogue, indent=2) + '\n')
    (output / ('sidekick-knight.json' if game_output else 'fantasy-knight-combat.json')).write_text(
        json.dumps(report, indent=2) + '\n')



if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--locomotion', type=Path, required=True)
    parser.add_argument('--sword', type=Path, required=True)
    parser.add_argument('--source-cache', type=Path)
    parser.add_argument('--game-output', type=Path, help='Prepare a separate --player-assets directory for Theia')
    parser.add_argument('--preview-output', type=Path, help='Write the lab GLB to another directory')
    parser.add_argument('--bow', type=Path, help='Include the Sidekick sword and bow character clip libraries in the lab')
    profiles = parser.add_mutually_exclusive_group()
    profiles.add_argument('--dwarf-preview', action='store_true', help='Build the dwarf silhouette in a new lab directory')
    profiles.add_argument('--halfling-preview', action='store_true', help='Build the Dominion Halfling in a new lab directory')
    profiles.add_argument('--orc-preview', action='store_true', help='Build the Orc in a new lab directory')
    parser.add_argument('--dwarf-height-cut', type=float, default=0.,
                        help='Reduce the dwarf leg and torso height by this many metres')
    args = parser.parse_args()
    if args.game_output and (args.preview_output or args.bow):
        parser.error('--preview-output and --bow are for the separate lab')
    if (args.dwarf_preview or args.halfling_preview or args.orc_preview) and (
            not args.preview_output or args.preview_output.exists() or args.bow):
        parser.error('Character profile previews require a new --preview-output directory and the core demo clips')
    if args.dwarf_height_cut and not args.dwarf_preview:
        parser.error('--dwarf-height-cut requires --dwarf-preview')
    prepare(args.assets.resolve(), args.locomotion, args.sword, args.source_cache,
            args.game_output, args.preview_output, args.bow, args.dwarf_preview, args.dwarf_height_cut,
            args.halfling_preview, args.orc_preview)
