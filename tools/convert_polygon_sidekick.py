#!/usr/bin/env python3
"""Bind the owned POLYGON modular catalogue to a prepared Sidekick species rig."""

import argparse
import copy
from functools import cache
from io import BytesIO
import json
from pathlib import Path

import numpy as np

from character_appearance import CATALOGUE, default_values, selected_parts
from fit_polygon_headwear import primitive, read, world
from fit_polygon_torso import surface_normals, surface_tree
from prepare_sidekick_lab import digest
from rebake_sidekick_dwarf_animations import hierarchy, write_glb
from sidekick_dwarf import height_profile, remap_axis, shape_positions
from verify_sidekick_lab import accessor


SLOTS = {
    'face': 1, 'hair': 2, 'eyebrows': 3, 'ears': 7, 'facial_hair': 9,
    'torso': 10, 'upper_arm_left': 11, 'upper_arm_right': 12,
    'lower_arm_left': 13, 'lower_arm_right': 14, 'hand_left': 15, 'hand_right': 16,
    'hips': 17, 'leg_left': 18, 'leg_right': 19, 'head_covering': 22,
    'helmet_attachment': 23, 'back': 24, 'hip_attachment': 25,
    'shoulder_left': 29, 'shoulder_right': 30, 'elbow_left': 31, 'elbow_right': 32,
    'knee_left': 33, 'knee_right': 34,
}
HEAD_SLOTS = {1, 2, 3, 7, 9, 22, 23}
MORPHS = ('masculineFeminine', 'defaultBuff', 'defaultSkinny', 'defaultHeavy')
JOINTS = {
    'Root': 'root', 'Hips': 'pelvis', 'Neck': 'neck_01', 'Head': 'head', 'Eyebrows': 'head',
    'Head_Attachment': 'headAttach', 'Back_Attachment': 'backAttach',
    'Cape_Attachment_01': 'backAttach', 'Cape_Attachment_02': 'backAttach',
    'Cape_Attachment_03': 'backAttach', 'Cape_Attachment_04': 'backAttach',
    'Chest_Attachment': 'spine_03',
    **{f'Spine_0{i}': f'spine_0{i}' for i in (1, 2, 3)},
}
for side in ('L', 'R'):
    for a, b in {
        'Clavicle': 'clavicle', 'Shoulder': 'upperarm', 'Elbow': 'lowerarm', 'Hand': 'hand',
        'UpperLeg': 'thigh', 'LowerLeg': 'calf', 'Ankle': 'foot', 'Ball': 'ball', 'Toes': 'ball',
        'Shoulder_Attachment': 'shoulderAttach', 'Elbow_Attachment': 'elbowAttach',
        'Knee_Attachment': 'kneeAttach', 'Prop': 'prop',
    }.items():
        JOINTS[f'{a}_{side}'] = f'{b}_{side.lower()}'
    for a, b in (('Finger', 'middle'), ('IndexFinger', 'index'), ('Thumb', 'thumb')):
        for segment in range(1, (4 if a == 'Thumb' else 5)):
            suffix = '_1' if side == 'R' else ''
            JOINTS[f'{a}_{segment:02d}{suffix}'] = f'{b}_{min(3, segment):02d}_{side.lower()}'
HIP_JOINTS = {25: 'hipAttachFront', 26: 'hipAttachBack', 27: 'hipAttach_l', 28: 'hipAttach_r'}
ATTACHMENT = {
    24: ('Back_Attachment', 'backAttach'),
    29: ('Shoulder_Attachment_L', 'shoulderAttach_l'),
    30: ('Shoulder_Attachment_R', 'shoulderAttach_r'),
    31: ('Elbow_Attachment_L', 'elbowAttach_l'),
    32: ('Elbow_Attachment_R', 'elbowAttach_r'),
    33: ('Knee_Attachment_L', 'kneeAttach_l'),
    34: ('Knee_Attachment_R', 'kneeAttach_r'),
}
ATTACHMENT_DONORS = {24: (10,), 25: (17,), 26: (17,), 27: (17,), 28: (17,),
                     29: (11,), 30: (12,), 31: (11, 13), 32: (12, 14),
                     33: (17, 18), 34: (17, 19)}
BODY_DONORS = {10: (10, 11, 12, 17), 11: (10, 11, 13), 12: (10, 12, 14),
               13: (11, 13, 15), 14: (12, 14, 16), 15: (13, 15), 16: (14, 16),
               17: (10, 17, 18, 19), 18: (17, 18), 19: (17, 19)}
POLYGON_COLOURS = ('Cloth', 'Cloth trim', 'Leather', 'Leather trim',
                   'Metal', 'Metal trim', 'Dark metal', 'Hair', 'Skin')


def dense_vec3(doc, data, index):
    item = doc['accessors'][index]
    sparse = item.get('sparse')
    if not sparse:
        return accessor(doc, data, index)
    # Blender emits implicit-zero accessors with sparse deltas for small targets.
    if 'bufferView' in item:
        base = dict(item)
        del base['sparse']
        result = accessor(dict(doc, accessors=[base]), data, 0).copy()
    else:
        result = np.zeros((item['count'], 3), dtype=np.float32)

    def offset(item):
        return doc['bufferViews'][item['bufferView']].get('byteOffset', 0) + item.get('byteOffset', 0)
    indices = sparse['indices']
    dtype = {5121: '<u1', 5123: '<u2', 5125: '<u4'}[indices['componentType']]
    selected = np.frombuffer(data, dtype=dtype, count=sparse['count'], offset=offset(indices))
    result[selected] = np.frombuffer(data, dtype='<f4', count=sparse['count'] * 3,
                                     offset=offset(sparse['values'])).reshape(-1, 3)
    return result


class Geometry:
    def __init__(self, path):
        self.doc, self.data = read(path)
        self.nodes = {n['name']: n for n in self.doc['nodes'] if 'mesh' in n}
        joints, _, poses = hierarchy(self.doc)
        self.joints = {name: poses[index][:3, 3] for name, index in joints.items()}

    def vertex(self, mesh, name):
        return accessor(self.doc, self.data, mesh['attributes'][name])

    def indices(self, mesh):
        return accessor(self.doc, self.data, mesh['indices']).reshape(-1, 3)


class Buffer:
    def __init__(self, seed):
        self.doc = copy.deepcopy(seed)
        self.bytes = bytearray()

    def view(self, payload, target=None):
        index = len(self.doc['bufferViews'])
        view = dict(buffer=0, byteOffset=len(self.bytes), byteLength=len(payload))
        if target is not None:
            view['target'] = target
        self.doc['bufferViews'].append(view)
        self.bytes.extend(payload)
        self.bytes.extend(b'\0' * (-len(self.bytes) % 4))
        return index

    def array(self, values, kind, dtype='<f4', *, bounds=False, target=34962):
        values = np.asarray(values, dtype=dtype)
        if not np.isfinite(values).all():
            raise ValueError(f'Nonfinite {kind} accessor')
        index = len(self.doc['accessors'])
        entry = dict(bufferView=self.view(values.tobytes(), target),
                     componentType={'<f4': 5126, '<u2': 5123, '<u4': 5125}[dtype],
                     count=len(values), type=kind)
        if bounds:
            entry.update(min=values.min(axis=0).tolist(), max=values.max(axis=0).tolist())
        self.doc['accessors'].append(entry)
        return index


def rig_template(rig):
    doc = rig.doc
    skin = doc['skins'][0]
    _, parents, rest = hierarchy(doc)
    kept = set(skin['joints'])
    for index in skin['joints']:
        while index in parents:
            index = parents[index]
            kept.add(index)
    ids = {old: i for i, old in enumerate(sorted(kept))}
    nodes = []
    for old in sorted(kept):
        node = {key: value for key, value in doc['nodes'][old].items() if key in
                ('name', 'rotation', 'translation', 'scale', 'matrix')}
        children = [ids[x] for x in doc['nodes'][old].get('children', []) if x in kept]
        if children:
            node['children'] = children
        nodes.append(node)
    seed = dict(asset=dict(version='2.0', generator='Theia POLYGON to Sidekick'),
                scene=0, scenes=[{'nodes': [ids[x] for x in kept if x not in parents]}],
                buffers=[{'byteLength': 0}], bufferViews=[], accessors=[], nodes=nodes)
    inverse = np.linalg.inv(np.stack([rest[i] for i in skin['joints']]))
    inverse = inverse.transpose(0, 2, 1).reshape(-1, 16)
    return seed, [ids[i] for i in skin['joints']], inverse


def classify(field, vertices):
    slot = SLOTS[field]
    centre = vertices.mean(0)
    if field in ('leg_left', 'leg_right'):
        slot = 18 if centre[0] > 0 else 19
    if field == 'hip_attachment':
        # The source shares one pelvis socket across all twelve pieces.
        if abs(centre[0]) > .11:
            slot = 27 if centre[0] > 0 else 28
        else:
            slot = 26 if centre[2] < -.025 else 25
    return slot


def cover_rules(field, name, slot):
    if field == 'face':
        covered = [5, 6, 35, 36, 37]
        if '_No_Elements_' in name:
            covered.extend([2, 3, 4, 7, 8, 9, 22, 23])
        return covered
    if field == 'head_covering':
        choices = next(f['parts'][0] for f in CATALOGUE['fields'] if f['key'] == field)
        return [9] if 12 <= choices.index(name) <= 15 else [2]
    return {3: [4], 7: [8], 18: [20], 19: [21]}.get(slot, [])


def smooth_range(values, start, end):
    blend = np.clip((values - start) / (end - start), 0., 1.)
    return blend * blend * (3. - 2. * blend)


def prepare_palette(directory, output, catalogue, embedded_palette):
    from PIL import Image

    paths = [directory / 'dye-mask.png', directory / 'source/mask-4.png',
             directory / 'source/mask-3.png']
    if not all(path.is_file() for path in paths):
        return None
    base = np.array(Image.open(BytesIO(embedded_palette)).convert('RGBA'))
    dye, hair, skin = [np.array(Image.open(path).convert('RGB')) for path in paths]
    if any(mask.shape[:2] != base.shape[:2] for mask in (dye, hair, skin)):
        raise ValueError('POLYGON colour mask dimensions differ from the embedded texture')
    mask = dye[:, :, 0].copy()
    mask[hair[:, :, 2] <= 127] = 8
    mask[skin[:, :, 0] <= 127] = 9
    mask[skin[:, :, 2] <= 127] = 11
    mask[skin[:, :, 1] <= 127] = 10
    if set(np.unique(mask)) != set(range(12)):
        raise ValueError('Unexpected POLYGON colour channels')
    (output / 'polygon-palette.rgba').write_bytes(base.tobytes())
    (output / 'polygon-palette.mask').write_bytes(mask.tobytes())
    catalogue['polygon_palette'] = {'width': base.shape[1], 'height': base.shape[0]}
    for channel, name in enumerate(POLYGON_COLOURS, 1):
        pixels = base[mask == channel, :3]
        colours, frequencies = np.unique(pixels, axis=0, return_counts=True)
        catalogue['properties'].append(dict(
            id=1000 + channel, name=f'POLYGON {name.lower()}', u=0, v=0,
            polygon=dict(channel=channel, default=colours[frequencies.argmax()].tolist())))
    return mask


def palette_properties(mask, uv, triangles):
    if mask is None:
        return []
    uv = np.vstack((uv, uv[triangles].mean(axis=1)))
    h, w = mask.shape
    x = np.clip((uv[:, 0] * w).astype(int), 0, w - 1)
    y = np.clip((uv[:, 1] * h).astype(int), 0, h - 1)
    return [1000 + int(channel) for channel in np.unique(np.minimum(mask[y, x], 9))
            if channel]


class Fit:
    def __init__(self, source, human, target, profile, catalogue, assets):
        self.source, self.human, self.target = source, human, target
        self.profile = profile
        self.assets = assets
        self.catalogue = catalogue
        self.cut = .134 if profile == 'halfling' else 0.
        base = ('SIDEKICK_Elven_Warriors/ElvenSpecies_02' if profile == 'elf'
                else 'SIDEKICK_Starter/HumanSpecies_04')
        self.base_preset = next(p for p in catalogue['presets'] if p['id'] == base)
        self.base = self.base_preset['parts']
        self.knight = next(p['parts'] for p in catalogue['presets']
                           if p['id'] == 'SIDEKICK_Fantasy_Knights/FantasyKnights_01')
        self.head_height = self.donor(1)[0][:, 1].max()
        self.source_head = source.vertex(primitive(source.doc, source.nodes['Chr_Head_Male_00']),
                                         'POSITION')[:, 1].max()

    def shape_profile(self, values):
        if self.profile not in ('dwarf', 'halfling'):
            return values
        blender = np.column_stack((values[:, 0], -values[:, 2], values[:, 1]))
        shaped = shape_positions(blender, height_profile(self.cut))
        return np.column_stack((shaped[:, 0], shaped[:, 2], -shaped[:, 1]))

    @cache
    def donor(self, slot):
        key = str(slot)
        part = self.catalogue['parts'][self.base.get(key) or self.knight[key]]
        source = Geometry(self.assets / part['glb'])
        node = source.nodes[part['name']]
        mesh = primitive(source.doc, node)
        # Sidekick sources store vertices in model metres, with an identity
        # skin deformation in the neutral bind. Account for mesh-local scale.
        skin = source.doc['skins'][node['skin']]
        bind = accessor(source.doc, source.data, skin['inverseBindMatrices'])
        i = skin['joints'][0]
        surface_to_world = world(source.doc, i) @ bind[0].reshape(4, 4, order='F')
        reference = source.vertex(mesh, 'POSITION')
        xyz = reference @ surface_to_world[:3, :3].T + surface_to_world[:3, 3]
        names = source.doc['meshes'][node['mesh']].get('extras', {}).get('targetNames', [])
        shapes = {
            name: dense_vec3(source.doc, source.data, target['POSITION']) @ surface_to_world[:3, :3].T
            for name, target in zip(names, mesh.get('targets', [])) if name in MORPHS and 'POSITION' in target
        }
        triangles = source.indices(mesh)
        return xyz, triangles, shapes, surface_tree(xyz, triangles)

    def body_rest(self, vertices):
        a, b = self.source.joints, self.human.joints
        out = vertices.copy()
        y = vertices[:, 1]
        source_y = [0., a['Ankle_L'][1], a['LowerLeg_L'][1], a['UpperLeg_L'][1], a['Hips'][1],
                    a['Shoulder_L'][1], a['Neck'][1], a['Head'][1], self.source_head]
        target_y = [0., b['foot_l'][1], b['calf_l'][1], b['thigh_l'][1], b['pelvis'][1],
                    b['upperarm_l'][1], b['neck_01'][1], b['head'][1], self.head_height]
        out[:, 1] = remap_axis(y, (source_y, target_y))
        out[:, 0] *= 1.01
        out[:, 2] += np.interp(y, [a['Hips'][1], a['Shoulder_L'][1]], [-.02, 0.])
        return out

    def rest(self, vertices, slot):
        a, b = self.source.joints, self.human.joints
        out = vertices.copy()
        if slot in HEAD_SLOTS:
            out[:, 0] *= .87
            out[:, 1] += self.head_height - self.source_head
            out[:, 2] = vertices[:, 2] * 1.02 - .005
            if slot == 1:
                # The neck ring is shared with the torso on bare-neck faces.
                head = smooth_range(vertices[:, 1:2], 1.50, a['Head'][1])
                out = self.body_rest(vertices) * (1. - head) + out * head
            return out
        if slot in ATTACHMENT:
            source, target = ATTACHMENT[slot]
            return out + b[target] - a[source]
        if slot in HIP_JOINTS:
            source_mount = {
                25: (0., .90, .105), 26: (0., .960, -.100),
                27: (.158, .95, -.025), 28: (-.158, .95, -.025),
            }[slot]
            return out + b[HIP_JOINTS[slot]] - source_mount
        if 11 <= slot <= 16:
            sign = 1 if slot % 2 else -1
            source_side, target_side = ('L', 'l') if sign > 0 else ('R', 'r')
            source = np.stack([a[f'{n}_{source_side}'] for n in ('Shoulder', 'Elbow', 'Hand')])
            target = np.stack([b[f'{n}_{target_side}'] for n in ('upperarm', 'lowerarm', 'hand')])
            source_x = [0., *abs(source[:, 0]), 1.10]
            target_x = [0., *abs(target[:, 0]), 1.00]
            x = abs(vertices[:, 0])
            out[:, 0] = sign * remap_axis(x, (source_x, target_x))
            for i in (1, 2):
                out[:, i] += np.interp(x, source_x[1:-1], target[:, i] - source[:, i])
            if slot in (11, 12):
                socket = 1. - smooth_range(x[:, None], source_x[1] + .02, source_x[1] + .11)
                out = self.body_rest(vertices) * socket + out * (1. - socket)
                out[:, 0] -= sign * .022 * socket[:, 0]
            return out
        # Match the shared waist, knee and ankle planes for independent pieces.
        y = vertices[:, 1]
        out = self.body_rest(vertices)
        if slot in (18, 19):
            side, target_side = ('L', 'l') if slot == 18 else ('R', 'r')
            source = np.stack([a[f'{n}_{side}'] for n in ('Ankle', 'LowerLeg', 'UpperLeg')])
            target = np.stack([b[f'{n}_{target_side}'] for n in ('foot', 'calf', 'thigh')])
            for i in (0, 2):
                out[:, i] = vertices[:, i] + np.interp(y, source[:, 1], target[:, i] - source[:, i])
        return out

    def load_deltas(self, vertices, source, slot):
        from trimesh.triangles import points_to_barycentric

        # Hair, brows, ears and rigid headwear sit on the same head.
        default_donors = (1, 10) if slot == 1 else (1 if slot in HEAD_SLOTS else slot,)
        donor_slots = ATTACHMENT_DONORS.get(slot, BODY_DONORS.get(slot, default_donors))
        rigid = slot in {2, 3, 7, 9, 22, 23, 24, 25, 26, 27, 28}
        samples = vertices.mean(0, keepdims=True) if rigid else vertices
        closest = np.full(len(samples), np.inf)
        deltas = {name: np.zeros_like(samples) for name in MORPHS}
        for donor_slot in donor_slots:
            points, triangles, shapes, tree = self.donor(donor_slot)
            hits = [tree.find_nearest(point) for point in samples]
            distances = np.array([hit[3] for hit in hits])
            selected = distances < closest
            if slot == 1:
                # Use the same donor as the torso at the shared neck ring.
                selected &= (source[:, 1] <= 1.50) == (donor_slot == 10)
            corners = triangles[np.array([hit[2] for hit in hits])[selected]]
            if not selected.any():
                continue
            closest[selected] = distances[selected]
            projected = np.array([hit[0] for hit in hits])[selected]
            barycentric = points_to_barycentric(points[corners], projected)
            weights = np.clip(np.nan_to_num(barycentric), 0., 1.)
            sums = weights.sum(axis=1, keepdims=True)
            weights = np.divide(weights, sums, out=np.full_like(weights, 1/3), where=sums > 0.)
            for name in MORPHS:
                deltas[name][selected] = (np.einsum('vi,vij->vj', weights, shapes[name][corners])
                                          if name in shapes else 0.)
        return deltas, float(closest.max())

    def shoulder_weights(self, vertices, slot, joints, weights, target_names):
        if slot not in (11, 12):
            return joints, weights
        source_side, side = ('L', 'l') if slot == 11 else ('R', 'r')
        socket = abs(self.source.joints[f'Shoulder_{source_side}'][0])
        blend = .65 * (1. - smooth_range(abs(vertices[:, 0]), socket + .015, socket + .085))
        active = blend > 0.
        if not active.any():
            return joints, weights
        merged = np.zeros((int(active.sum()), len(target_names)), dtype=weights.dtype)
        rows = np.arange(len(merged))
        for i in range(4):
            merged[rows, joints[active, i]] += weights[active, i] * (1. - blend[active])
        for joint, share in ((f'upperarm_{side}', .55), (f'clavicle_{side}', .35), ('spine_03', .10)):
            merged[:, target_names[joint]] += blend[active] * share
        strongest = np.argsort(-merged, axis=1)[:, :4]
        strengths = np.take_along_axis(merged, strongest, axis=1)
        joints[active] = strongest
        weights = weights.copy()
        weights[active] = strengths / strengths.sum(axis=1, keepdims=True)
        return joints, weights


def convert(polygon, assets, human_rig, target_rig, profile, output, animation_assets=None):
    import bpy  # Makes Blender's mathutils BVH available through the wheel.

    source, human, target = [Geometry(path) for path in (polygon, human_rig, target_rig)]
    catalogue = json.loads((assets / 'catalogue.json').read_text())
    fit = Fit(source, human, target, profile, catalogue, assets)
    seed, joints, inverse = rig_template(target)
    target_names = {name: i for i, name in enumerate([
        target.doc['nodes'][j]['name'] for j in target.doc['skins'][0]['joints']])}
    source_names = [source.doc['nodes'][j]['name'] for j in source.doc['skins'][0]['joints']]
    paths = {name: f['key'] for f in CATALOGUE['fields']
             for body in f['parts'] for name in body if name}
    if paths.keys() != source.nodes.keys() or len(paths) != 720:
        raise ValueError('Modular catalogue and source mesh inventory differ')
    material = copy.deepcopy(source.doc['materials'][0])
    image = source.doc['images'][source.doc['textures'][0]['source']]
    view = source.doc['bufferViews'][image['bufferView']]
    start = view.get('byteOffset', 0)
    palette = source.data[start:start + view['byteLength']]
    output.mkdir(parents=True, exist_ok=False)
    (output / 'converted').mkdir()
    (output / 'parts').symlink_to(assets.resolve() / 'parts', target_is_directory=True)
    animation_assets = animation_assets or target_rig.parent
    for animation in animation_assets.resolve().glob('*.glb'):
        if animation.name == 'fantasy-knight-combat.glb' or 'bow' in animation.name:
            (output / animation.name).symlink_to(animation)
    if not (output / 'fantasy-knight-combat.glb').exists():
        (output / 'fantasy-knight-combat.glb').symlink_to(target_rig.resolve())
    pack = {'name': f'POLYGON Modular ({profile.title()})', 'presets': []}
    pack_index = len(catalogue['packs'])
    catalogue['packs'].append(pack)
    palette_mask = prepare_palette(polygon.parent, output, catalogue, palette)
    catalogue['fingerprint'] += f'-polygon-{profile}-v4'
    report, choices = {}, {}
    for name, field in sorted(paths.items()):
        node = source.nodes[name]
        original = primitive(source.doc, node)
        vertices = source.vertex(original, 'POSITION')
        weights = source.vertex(original, 'WEIGHTS_0')
        ids = source.vertex(original, 'JOINTS_0')
        slot = classify(field, vertices)
        rest = fit.rest(vertices, slot)
        fitted = fit.shape_profile(rest)
        triangles = source.indices(original)
        uv = source.vertex(original, 'TEXCOORD_0')
        if not np.allclose(weights.sum(axis=1), 1.) or np.any(weights < 0):
            raise ValueError(f'Invalid source skin: {name}')
        mapped = np.zeros_like(ids, dtype='<u2')
        for index in np.unique(ids[weights > 0]):
            key = source_names[index]
            mask = ids == index
            if key == 'Eyes':
                mapped[mask & (vertices[:, :1] >= 0)] = target_names['eye_l']
                mapped[mask & (vertices[:, :1] < 0)] = target_names['eye_r']
            else:
                joint = HIP_JOINTS[slot] if key == 'Hips_Attachment' else JOINTS[key]
                mapped[mask] = target_names[joint]
        mapped, weights = fit.shoulder_weights(vertices, slot, mapped, weights, target_names)
        normals = surface_normals(fitted, triangles, source.vertex(original, 'NORMAL'))
        shape_deltas, distance = fit.load_deltas(rest, vertices, slot)
        out = Buffer(seed)
        gltf = out.doc
        gltf['skins'] = [dict(joints=joints, inverseBindMatrices=out.array(inverse, 'MAT4', target=None))]
        gltf['nodes'].append(dict(name='PolygonConvertedPart', mesh=0, skin=0))
        gltf['scenes'][0]['nodes'].append(len(gltf['nodes']) - 1)
        gltf['images'] = [dict(bufferView=out.view(palette), mimeType=image['mimeType'])]
        gltf['textures'] = [dict(source=0, sampler=0)]
        gltf['samplers'] = [dict(magFilter=9728, minFilter=9728)]
        gltf['materials'] = [material]
        target_mesh = dict(attributes=dict(
            POSITION=out.array(fitted, 'VEC3', bounds=True), NORMAL=out.array(normals, 'VEC3'),
            TEXCOORD_0=out.array(uv, 'VEC2'),
            JOINTS_0=out.array(mapped, 'VEC4', '<u2'), WEIGHTS_0=out.array(weights, 'VEC4')),
            indices=out.array(triangles.flatten(), 'SCALAR', '<u4', target=34963), material=0)
        gltf['meshes'] = [dict(name=name, primitives=[target_mesh])]
        if shape_deltas:
            target_mesh['targets'] = []
            gltf['meshes'][0]['extras'] = dict(targetNames=list(shape_deltas))
            gltf['meshes'][0]['weights'] = [0.] * len(shape_deltas)
            for delta in shape_deltas.values():
                changed = fit.shape_profile(rest + delta)
                target_mesh['targets'].append(dict(
                    POSITION=out.array(changed - fitted, 'VEC3', bounds=True),
                    NORMAL=out.array(surface_normals(changed, triangles, normals) - normals, 'VEC3')))
        path = output / 'converted' / f'{name}.glb'
        write_glb(path, gltf, out.bytes)
        checksum = digest(path)
        part_id = f'POLYGON/{profile}/{name}'
        catalogue['parts'][part_id] = dict(
            name=name, slot=slot, glb=str(path.relative_to(output)), packs=[pack_index],
            colour_ids=palette_properties(palette_mask, uv, triangles),
            glb_sha256=checksum, bounds=[fitted.min(0).tolist(), fitted.max(0).tolist()],
            covers_slots=cover_rules(field, name, slot))
        choices[name] = (str(slot), part_id)
        report[name] = dict(slot=slot, source_field=field, vertices=len(vertices),
                            target_shapes=list(shape_deltas), donor_distance_metres=distance,
                            sha256=checksum)
    for body, name in enumerate(('Masculine', 'Feminine')):
        key = f'POLYGON/{profile}/{name}'
        parts = dict(choices[part] for part in selected_parts(default_values(body)))
        if len(parts) != len(selected_parts(default_values(body))):
            raise ValueError(f'Duplicate slot in the converted {name} preset')
        if profile == 'dwarf' and body == 0:
            beard_slot, beard_id = choices['Chr_FacialHair_Male_12']
            parts[beard_slot] = beard_id
        pack['presets'].append(key)
        catalogue['presets'].append(dict(id=key, name=f'POLYGON {name}', pack=pack_index,
                                           species=profile.title(), parts=parts, colours={},
                                           body=[0., 0., -1. if profile == 'halfling' else 0.]))
    catalogue['editor_preset'] = pack['presets'][0]
    if profile in ('human', 'elf'):
        # Keep the native face and its separate eyes, nose, ears and hair as
        # an example of a Sidekick and POLYGON outfit on the same skeleton.
        identifier = f'POLYGON/{profile}/Sidekick'
        native = fit.base_preset
        outfit_preset = catalogue['presets'][-1 if native['body'][0] >= .5 else -2]
        outfit = {slot: part for slot, part in outfit_preset['parts'].items()
                  if 10 <= int(slot) <= 21}
        head = {slot: part for slot, part in native['parts'].items()
                if int(slot) < 10 or 35 <= int(slot) <= 37}
        colours = dict(native['colours'])
        if palette_mask is not None and '1' in colours:
            colours['1009'] = colours['1']
        pack['presets'].append(identifier)
        catalogue['presets'].append(dict(id=identifier, name='Sidekick with POLYGON outfit',
                                           pack=pack_index, species=profile.title(),
                                           parts=outfit | head, colours=colours,
                                           body=native['body']))
        if profile == 'elf':
            catalogue['editor_preset'] = identifier
    (output / 'catalogue.json').write_text(json.dumps(catalogue, indent=2) + '\n')
    (output / 'polygon-conversion.json').write_text(json.dumps(dict(
        profile=profile, polygon_sha256=digest(polygon), rig_sha256=digest(target_rig),
        parts=report), indent=2) + '\n')
    print(f'{profile}: converted {len(report)} meshes')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--polygon', type=Path, required=True)
    parser.add_argument('--sidekick-assets', type=Path, required=True)
    parser.add_argument('--human-rig', type=Path, required=True)
    parser.add_argument('--target-rig', type=Path, required=True)
    parser.add_argument('--animation-assets', type=Path)
    parser.add_argument('--profile', choices=('human', 'elf', 'dwarf', 'halfling'), required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    convert(args.polygon, args.sidekick_assets, args.human_rig, args.target_rig, args.profile,
            args.output, args.animation_assets)
