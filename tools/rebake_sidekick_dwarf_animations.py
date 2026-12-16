#!/usr/bin/env python3
"""Retarget one owned Synty animation archive to the prepared Sidekick dwarf."""

import argparse
import copy
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import bpy
from mathutils import Matrix
import numpy as np

from fit_polygon_headwear import DEMO, read
from prepare_sidekick_lab import digest
from sidekick_dwarf import HEIGHT, height_profile, remap_axis
from verify_sidekick_lab import matrix


PREFIX = 'SourceFiles/Animations/Sidekick/'
TO_Y_UP = np.array(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
FEET = ('foot_l', 'foot_r', 'ball_l', 'ball_r')


def inventory(archive):
    characters, weapons = {}, {}
    for entry in archive.infolist():
        if not entry.filename.startswith(PREFIX) or not entry.filename.endswith('.fbx'):
            continue
        name = Path(entry.filename).stem
        weapon = name.startswith(('A_MOD_BOW_Cmp_', 'A_MOD_BOW_Lng_', 'A_MOD_BOW_Rcv_'))
        group = weapons if weapon else characters
        if name in group or entry.file_size > 128 * 1024 * 1024:
            raise ValueError(f'Invalid Sidekick take {entry.filename}')
        group[name] = entry
    if not characters:
        raise ValueError('No Sidekick character takes in the archive')
    return characters, weapons


def hierarchy(document):
    nodes = document['nodes']
    parents = {child: index for index, node in enumerate(nodes) for child in node.get('children', [])}
    rest = {}

    def visit(index):
        if index not in rest:
            local = matrix(nodes[index])
            rest[index] = visit(parents[index]) @ local if index in parents else local
        return rest[index]

    joints = document['skins'][0]['joints']
    for index in joints:
        visit(index)
    # A parent is visited before any child, even when glTF stores children first.
    ordered = {nodes[index]['name']: index for index in rest if index in joints}
    return ordered, parents, rest


class DwarfRig:
    def __init__(self, human, dwarf, height=HEIGHT):
        human_joints, _, human_rest = hierarchy(human)
        joints, parents, rest = hierarchy(dwarf)
        self.joints = list(joints)
        self.nodes = list(joints.values())
        lookup = {index: i for i, index in enumerate(self.nodes)}
        self.parents = [lookup.get(parents[node], -1) for node in self.nodes]
        self.armature_inverse = np.linalg.inv(rest[parents[joints['root']]])
        self.rest_local = [np.linalg.solve(rest[parents[node]], rest[node]) for node in self.nodes]
        self.corrections = {}
        self.grounded = set()
        for i, name in enumerate(self.joints):
            parent = self.parents[i]
            if name == 'pelvis' or parent in self.grounded:
                self.grounded.add(i)
            if parent < 0 or name not in human_joints:
                continue
            old = human_rest[human_joints[name]][:3, 3]
            old_parent = human_rest[human_joints[self.joints[parent]]]
            new = rest[joints[name]][:3, 3]
            new_parent = rest[self.nodes[parent]][:3, 3]
            self.corrections[i] = np.linalg.solve(
                old_parent[:3, :3], (new - new_parent) - (old - old_parent[:3, 3]))
        self.feet = [self.joints.index(foot) for foot in FEET]
        self.height = height

    def retarget(self, source, indices):
        count = len(source)
        desired = np.empty((len(self.nodes), count, 4, 4))
        authored = np.empty_like(desired)
        for i, (name, parent) in enumerate(zip(self.joints, self.parents)):
            if name not in indices:
                if parent < 0:
                    raise ValueError(f'Source is missing the root joint {name}')
                desired[i] = desired[parent] @ self.rest_local[i]
                authored[i] = authored[parent] @ self.rest_local[i]
                continue
            authored[i] = source[:, indices[name]]
            desired[i] = authored[i]
            if parent >= 0:
                correction = desired[parent, :, :3, 3] - authored[parent, :, :3, 3]
                if i in self.corrections:
                    correction += desired[parent, :, :3, :3] @ self.corrections[i]
                desired[i, :, :3, 3] += correction
        source_height = authored[self.feet, :, 1, 3].min(axis=0)
        target_height = desired[self.feet, :, 1, 3].min(axis=0)
        desired[list(self.grounded), :, 1, 3] += remap_axis(source_height, self.height) - target_height
        return np.stack([
            np.linalg.solve(desired[parent], desired[i]) if parent >= 0
            else self.armature_inverse @ desired[i]
            for i, parent in enumerate(self.parents)
        ])


def sample(path, rig):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path), use_anim=True, use_custom_props=False,
                             automatic_bone_orientation=False)
    (source,) = [obj for obj in bpy.data.objects if obj.type == 'ARMATURE']
    action = source.animation_data.action
    scene = bpy.context.scene
    start, end = action.frame_range
    first, last = round(start), round(end)
    if abs(first - start) > .001 or abs(last - end) > .001 or first > last:
        raise ValueError(f'Nonintegral animation range {tuple(action.frame_range)}')
    required = {'root', 'pelvis', 'hand_l', 'hand_r', *FEET}
    if not required.issubset(source.pose.bones.keys()):
        raise ValueError(f'Missing required joints: {required - set(source.pose.bones.keys())}')
    bones = [bone for bone in source.pose.bones if bone.name in rig.joints]
    source_matrices = np.array([
        pose_frame(scene, frame, bones) for frame in range(first, last + 1)
    ])
    world = TO_Y_UP @ np.array(source.matrix_world)
    return rig.retarget(world @ source_matrices, {bone.name: i for i, bone in enumerate(bones)}), (
        scene.render.fps / scene.render.fps_base)


def pose_frame(scene, frame, bones):
    scene.frame_set(frame)
    return [np.array(bone.matrix) for bone in bones]


def append_animation(doc, binary, name, nodes, local, fps):
    def accessor(values, kind, limits=False):
        values = np.asarray(values, dtype='<f4')
        if not np.isfinite(values).all():
            raise ValueError(f'Nonfinite {name} {kind} samples')
        view = len(doc['bufferViews'])
        doc['bufferViews'].append(dict(buffer=0, byteOffset=len(binary), byteLength=values.nbytes))
        binary.extend(values.tobytes())
        result = len(doc['accessors'])
        entry = dict(bufferView=view, componentType=5126, count=len(values), type=kind)
        if limits:
            entry.update(min=[float(values[0])], max=[float(values[-1])])
        doc['accessors'].append(entry)
        return result

    frames = local.shape[1]
    clocks = np.arange(frames) / fps
    clock = accessor(clocks, 'SCALAR', limits=True)
    constant_clock = None
    channels, samplers = [], []
    for node, transforms in zip(nodes, local):
        translations, rotations, scales = [], [], []
        previous = None
        for transform in transforms:
            translation, rotation, scale = Matrix(transform.tolist()).decompose()
            if previous is not None:
                rotation.make_compatible(previous)
            previous = rotation
            translations.append(tuple(translation))
            rotations.append((rotation.x, rotation.y, rotation.z, rotation.w))
            scales.append(tuple(scale))
        for path, values, kind in (('translation', translations, 'VEC3'),
                                   ('rotation', rotations, 'VEC4'), ('scale', scales, 'VEC3')):
            times = clock
            # Leave one full timeline even when the source is a static hold.
            duration_track = node == nodes[0] and path == 'translation'
            if not duration_track and frames > 1 and np.max(np.abs(np.asarray(values) - values[0])) < 1e-6:
                if constant_clock is None:
                    constant_clock = accessor([0.], 'SCALAR', limits=True)
                times, values = constant_clock, values[:1]
            channels.append(dict(sampler=len(samplers), target=dict(node=node, path=path)))
            samplers.append(dict(input=times, output=accessor(values, kind), interpolation='LINEAR'))
    doc['animations'].append(dict(name=name, channels=channels, samplers=samplers))
    return dict(frames=frames, fps=fps, seconds=float(clocks[-1]))


def write_glb(path, doc, binary):
    doc['buffers'][0]['byteLength'] = len(binary)
    data = json.dumps(doc, separators=(',', ':')).encode()
    data += b' ' * (-len(data) % 4)
    with path.open('wb') as stream:
        stream.write(struct.pack('<4sIII4s', b'glTF', 2, 28 + len(data) + len(binary), len(data), b'JSON'))
        stream.write(data)
        stream.write(struct.pack('<I4s', len(binary), b'BIN\0'))
        stream.write(binary)


def link_catalogue(output, dwarf_assets):
    (output / 'catalogue.json').symlink_to((dwarf_assets / 'catalogue.json').resolve())
    (output / 'parts').symlink_to((dwarf_assets / 'parts').resolve(), target_is_directory=True)


def rebake(human_assets, dwarf_assets, archive_path, output, selected=()):
    human, _ = read(human_assets / DEMO)
    doc, binary = read(dwarf_assets / DEMO)
    binary = bytearray(binary)
    catalogue = json.loads((dwarf_assets / 'catalogue.json').read_text())
    height = catalogue.get('animation_height_profile')
    if height is None:
        height = height_profile(catalogue.get('dwarf_height_cut_metres', 0.))
    target = DwarfRig(human, doc, height)
    output.mkdir(parents=True, exist_ok=False)
    provenance = {}
    with ZipFile(archive_path) as archive, TemporaryDirectory(prefix='dwarf-motion-') as scratch:
        characters, weapons = inventory(archive)
        names = sorted(selected or characters)
        for name in names:
            entry = characters[name]
            fbx = Path(scratch) / (name + '.fbx')
            fbx.write_bytes(archive.read(entry))
            try:
                local, fps = sample(fbx, target)
                report = append_animation(doc, binary, name, target.nodes, local, fps)
            except (RuntimeError, ValueError, TypeError, np.linalg.LinAlgError) as error:
                raise ValueError(f'{entry.filename}: {error}') from error
            provenance[name] = dict(source=entry.filename, additive='Additive' in entry.filename, **report)
            fbx.unlink()
            print(f'{len(provenance)}/{len(names)} {name}', flush=True)
    write_glb(output / DEMO, doc, binary)
    link_catalogue(output, dwarf_assets)
    (output / 'animation-pack.json').write_text(json.dumps(dict(
        archive=archive_path.name, archive_sha256=digest(archive_path),
        dwarf_sha256=digest(dwarf_assets / DEMO), clips=provenance,
        weapon_tracks={name: entry.filename for name, entry in weapons.items()},
        glb_sha256=digest(output / DEMO)), indent=2) + '\n')


def merge_packs(dwarf_assets, packs, output, bow_assets):
    doc, binary = read(dwarf_assets / DEMO)
    binary = bytearray(binary)
    dwarf_hash = digest(dwarf_assets / DEMO)
    occupied = {animation['name'] for animation in doc['animations']}
    reports = []
    weapons = set()
    for pack in packs:
        report = json.loads((pack / 'animation-pack.json').read_text())
        if report['dwarf_sha256'] != dwarf_hash or report['glb_sha256'] != digest(pack / DEMO):
            raise ValueError(f'Animation package differs from the approved dwarf: {pack}')
        source, data = read(pack / DEMO)
        if any(source[section] != doc[section] for section in ('nodes', 'meshes', 'skins')):
            raise ValueError(f'Incompatible animation targets in {pack}')
        accessors, views = {}, {}

        def transfer(index):
            if index in accessors:
                return accessors[index]
            accessor = copy.copy(source['accessors'][index])
            view_id = accessor['bufferView']
            if view_id not in views:
                view = copy.copy(source['bufferViews'][view_id])
                start = view.get('byteOffset', 0)
                view['byteOffset'] = len(binary)
                views[view_id] = len(doc['bufferViews'])
                doc['bufferViews'].append(view)
                binary.extend(data[start:start + view['byteLength']])
            accessor['bufferView'] = views[view_id]
            accessors[index] = len(doc['accessors'])
            doc['accessors'].append(accessor)
            return accessors[index]

        clips = [a for a in source['animations'] if a['name'] in report['clips']]
        if len(clips) != len(report['clips']):
            raise ValueError(f'Missing reported animations in {pack}')
        for clip in clips:
            name = clip['name']
            if name in occupied:
                raise ValueError(f'Duplicate animation {name} in {pack}')
            occupied.add(name)
            for sampler in clip['samplers']:
                sampler['input'] = transfer(sampler['input'])
                sampler['output'] = transfer(sampler['output'])
            duration = max(doc['accessors'][s['input']]['max'][0] for s in clip['samplers'])
            if abs(duration - report['clips'][name]['seconds']) > 1e-5:
                raise ValueError(f'Incorrect duration in {name}: {duration}')
            doc['animations'].append(clip)
        weapons.update(report['weapon_tracks'])
        reports.append(report)
        print(f"{report['archive']}: {len(clips)} tracks", flush=True)

    weapon_files = {}
    if weapons:
        if not bow_assets:
            raise ValueError('A pack has bow weapon tracks. Supply the prepared --bow-assets.')
        observed = set()
        for file in ('compound-bow.glb', 'longbow.glb', 'recurve-bow.glb'):
            path = bow_assets / file
            weapon, _ = read(path)
            names = {clip['name'] for clip in weapon['animations']}
            observed.update(names)
            weapon_files[file] = (path, len(names))
        if weapons != observed:
            raise ValueError(f'Bow weapon tracks differ: {sorted(weapons ^ observed)}')
        for file in ('polygon-bow.glb', 'polygon-native-bow.glb', 'polygon-crossbow.glb'):
            path = bow_assets / file
            if path.is_file():
                weapon_files[file] = (path, None)

    output.mkdir(parents=True, exist_ok=False)
    write_glb(output / DEMO, doc, binary)
    link_catalogue(output, dwarf_assets)
    for file, (path, _) in weapon_files.items():
        (output / file).symlink_to(path.resolve())
    (output / 'animation-library.json').write_text(json.dumps(dict(
        dwarf_sha256=dwarf_hash, glb_sha256=digest(output / DEMO), clips=len(occupied),
        weapon_assets={file: dict(tracks=count, sha256=digest(path))
                       for file, (path, count) in weapon_files.items()},
        packs=reports), indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--human-assets', type=Path)
    parser.add_argument('--dwarf-assets', type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--archive', type=Path)
    mode.add_argument('--merge', type=Path, nargs='+', metavar='PACK')
    parser.add_argument('--bow-assets', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--clip', action='append', default=[])
    args = parser.parse_args()
    if args.archive:
        if not args.human_assets:
            parser.error('--archive requires --human-assets')
        rebake(args.human_assets, args.dwarf_assets, args.archive, args.output, args.clip)
    else:
        merge_packs(args.dwarf_assets, args.merge, args.output, args.bow_assets)
