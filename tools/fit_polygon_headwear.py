#!/usr/bin/env python3
"""Fit a POLYGON crown and optional short hair to the Sidekick Knight lab."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import struct

import numpy as np

from prepare_sidekick_lab import glb_document
from verify_sidekick_lab import accessor, matrix

CAP = 'Chr_HeadCoverings_Base_Hair_04'
HAIR = 'Chr_Hair_03'
SOURCE_HEAD = 'Chr_Head_Male_00'
KNIGHT_HEAD = 'SK_HUMN_BASE_01_01HEAD_HU01'
KNIGHT_HELMET = 'SK_FANT_KNGT_01_22AHED_HU01'
MOUNT = 'PolygonHeadwearFit'
DEMO = 'fantasy-knight-combat.glb'
# Model-space band for this crown. Fade the tuck in below its lower rim.
HAIR_TUCK = (1.645, 1.682, .20)


def read(path):
    doc = glb_document(path)
    raw = path.read_bytes()
    offset = 20 + struct.unpack_from('<I', raw, 12)[0]
    length, kind = struct.unpack_from('<I4s', raw, offset)
    if kind != b'BIN\0' or offset + 8 + length != len(raw) or len(doc['buffers']) != 1:
        raise ValueError(f'Expected one embedded GLB buffer: {path}')
    return doc, raw[offset + 8:]


def named(doc, name):
    index, = (i for i, node in enumerate(doc['nodes']) if node.get('name') == name)
    return index, doc['nodes'][index]


def world(doc, index):
    parents = {child: parent for parent, node in enumerate(doc['nodes'])
               for child in node.get('children', [])}
    result = matrix(doc['nodes'][index])
    while index in parents:
        index = parents[index]
        result = matrix(doc['nodes'][index]) @ result
    return result


def primitive(doc, node):
    result, = doc['meshes'][node['mesh']]['primitives']
    return result


def positions(doc, data, name):
    _, node = named(doc, name)
    attributes = primitive(doc, node)['attributes']
    values = accessor(doc, data, attributes['POSITION'])
    joints = accessor(doc, data, attributes['JOINTS_0'])
    weights = accessor(doc, data, attributes['WEIGHTS_0'])
    skin = doc['skins'][node['skin']]
    bind = accessor(doc, data, skin['inverseBindMatrices'])
    transforms = np.stack([world(doc, joint) @ inverse.reshape(4, 4, order='F')
                           for joint, inverse in zip(skin['joints'], bind)])
    homogeneous = np.column_stack([values, np.ones(len(values))])
    posed = np.einsum('nvij,nj->nvi', transforms[joints], homogeneous)
    return (posed[:, :, :3] * weights[:, :, None]).sum(axis=1)


def fit(polygon, knight_assets, output, with_hair=False):
    knight = knight_assets / DEMO
    source, source_bytes = read(polygon)
    target, original = read(knight)
    source_head = positions(source, source_bytes, SOURCE_HEAD)
    knight_head = positions(target, original, KNIGHT_HEAD)
    # Use the skull crown as an anchor and keep the height of the cap itself.
    # The width includes a little extra room over the narrower Sidekick skull.
    scale = np.array([.87, 1., .98])
    source_anchor = np.array([0., source_head[:, 1].max(), .006])
    knight_anchor = np.array([0., knight_head[:, 1].max() + .005, .001])
    head_index, head = named(target, 'head')
    inverse = np.linalg.inv(world(target, head_index))
    binary = bytearray(original)

    def append(key, value):
        values = target.setdefault(key, [])
        values.append(value)
        return len(values) - 1

    def new_view(payload, template):
        view = dict(template, byteOffset=len(binary), byteLength=len(payload))
        binary.extend(payload)
        binary.extend(b'\0' * (-len(binary) % 4))
        return append('bufferViews', view)

    def copy_view(index):
        view = source['bufferViews'][index]
        start = view.get('byteOffset', 0)
        return new_view(source_bytes[start:start + view['byteLength']], view)

    def copy_accessor(index):
        a = source['accessors'][index]
        return append('accessors', dict(a, bufferView=copy_view(a['bufferView'])))

    def vector(values, bounds=False):
        values = np.asarray(values, dtype='<f4')
        a = dict(bufferView=new_view(values.tobytes(), {'buffer': 0, 'target': 34962}),
                 componentType=5126, count=len(values), type='VEC3')
        if bounds:
            a.update(min=values.min(axis=0).tolist(), max=values.max(axis=0).tolist())
        return append('accessors', a)

    _, cap = named(source, CAP)
    source_material = primitive(source, cap)['material']
    material = copy.deepcopy(source['materials'][source_material])
    texture_ref = material['pbrMetallicRoughness']['baseColorTexture']
    texture = source['textures'][texture_ref['index']]
    image = source['images'][texture['source']]
    image_index = append('images', dict(image, bufferView=copy_view(image['bufferView'])))
    sampler = append('samplers', source['samplers'][texture['sampler']])
    texture_ref['index'] = append('textures', dict(texture, source=image_index, sampler=sampler))
    material_index = append('materials', material)

    def fit_mesh(name, part_scale, offset):
        _, node = named(source, name)
        mesh = primitive(source, node)
        attributes = mesh['attributes']
        joints = accessor(source, source_bytes, attributes['JOINTS_0'])
        weights = accessor(source, source_bytes, attributes['WEIGHTS_0'])
        skin = source['skins'][node['skin']]
        joint, = np.unique(joints[weights > 0])
        if (source['nodes'][skin['joints'][joint]]['name'] != 'Head'
                or mesh.get('targets') or mesh['material'] != source_material):
            raise ValueError(f'{name} must use only Head and share the POLYGON palette')
        bind = accessor(source, source_bytes, skin['inverseBindMatrices'])[joint]
        source_bind = world(source, skin['joints'][joint]) @ bind.reshape(4, 4, order='F')
        aligned = (positions(source, source_bytes, name) - source_anchor) * part_scale
        aligned += knight_anchor + offset
        linear = np.diag(part_scale) @ source_bind[:3, :3]
        normals = accessor(source, source_bytes, attributes['NORMAL']) @ np.linalg.inv(linear)
        if name == HAIR:
            low, high, depth = HAIR_TUCK
            t = np.clip((aligned[:, 1] - low) / (high - low), 0., 1.)
            factor = 1. - depth * t**2 * (3. - 2. * t)
            slope = -6. * depth * t * (1. - t) / (high - low)
            radial = aligned[:, [0, 2]] - knight_anchor[[0, 2]]
            # Apply the inverse derivative to keep the normals consistent with the tuck.
            normals[:, [0, 2]] /= factor[:, None]
            normals[:, 1] -= slope * (radial * normals[:, [0, 2]]).sum(axis=1)
            aligned[:, [0, 2]] = knight_anchor[[0, 2]] + radial * factor[:, None]
        geometry = aligned @ inverse[:3, :3].T + inverse[:3, 3]
        normals = normals @ np.linalg.inv(inverse[:3, :3])
        normals /= np.linalg.norm(normals, axis=1, keepdims=True)
        result = {'name': name, 'primitives': [{
            'attributes': {
                'POSITION': vector(geometry, bounds=True),
                'NORMAL': vector(normals),
                'TEXCOORD_0': copy_accessor(attributes['TEXCOORD_0']),
            },
            'indices': copy_accessor(mesh['indices']),
            'material': material_index,
        }]}
        return result, len(geometry)

    # Reuse the old helmet's mesh slot. Joint and animation node indices stay fixed.
    _, helmet = named(target, KNIGHT_HELMET)
    cap_mesh = helmet.pop('mesh')
    if any(node.get('mesh') == cap_mesh for node in target['nodes']):
        raise ValueError('Expected an exclusive Knight helmet mesh')
    del helmet['skin']
    helmet.pop('weights', None)
    target['meshes'][cap_mesh], crown_vertices = fit_mesh(CAP, scale, np.zeros(3))
    mount = {'name': MOUNT, 'mesh': cap_mesh}
    head.setdefault('children', []).append(append('nodes', mount))
    hair_report = None
    if with_hair:
        hair_scale = np.array([.94, .92, 1.04])
        hair_offset = np.array([0., -.004, -.004])
        hair, hair_vertices = fit_mesh(HAIR, hair_scale, hair_offset)
        mount['children'] = [append('nodes', {'name': 'PolygonShortHairFit',
                                             'mesh': append('meshes', hair)})]
        hair_report = {'source': HAIR, 'vertices': hair_vertices, 'scale_xyz': hair_scale.tolist(),
                       'offset_metres': hair_offset.tolist(),
                       'tuck_height_metres': list(HAIR_TUCK[:2]), 'max_radial_tuck': HAIR_TUCK[2]}
    target['buffers'][0]['byteLength'] = len(binary)

    output.mkdir(parents=True, exist_ok=False)
    for name in ('catalogue.json', 'parts', 'support'):
        path = knight_assets / name
        (output / name).symlink_to(path.resolve(), target_is_directory=path.is_dir())
    text = json.dumps(target, separators=(',', ':'), allow_nan=False).encode()
    text += b' ' * (-len(text) % 4)
    result = output / DEMO
    with result.open('xb') as stream:
        stream.write(struct.pack('<4sII', b'glTF', 2, 28 + len(text) + len(binary)))
        stream.write(struct.pack('<I4s', len(text), b'JSON'))
        stream.write(text)
        stream.write(struct.pack('<I4s', len(binary), b'BIN\0'))
        stream.write(binary)
    emitted, data = read(result)
    baseline = glb_document(knight)
    if emitted['animations'] != baseline['animations'] or emitted['skins'] != baseline['skins']:
        raise ValueError('Knight animation or skin table changed')
    if not data.startswith(original):
        raise ValueError('Original Knight binary payload changed')
    report = {
        'source': CAP,
        'mount': 'head',
        'replaced': KNIGHT_HELMET,
        'vertices': crown_vertices,
        'hair': hair_report,
        'scale_xyz': scale.tolist(),
        'source_anchor_metres': source_anchor.tolist(),
        'knight_anchor_metres': knight_anchor.tolist(),
        'preserved_animations': len(emitted['animations']),
        'sha256': {key: hashlib.sha256(path.read_bytes()).hexdigest()
                   for key, path in [('polygon', polygon), ('knight', knight), ('output', result)]},
    }
    (output / 'headwear-fit.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--polygon', type=Path, required=True)
    parser.add_argument('--knight-assets', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--with-hair', action='store_true')
    args = parser.parse_args()
    fit(args.polygon, args.knight_assets, args.output, args.with_hair)
