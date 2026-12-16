#!/usr/bin/env python3
"""Independently check prepared GLB skinning, palettes and preset references."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

import numpy as np


def accessor(doc, binary, index):
    a = doc['accessors'][index]
    assert not a.get('sparse'), 'Sparse base skin/position accessor is unsupported by this verifier'
    view = doc['bufferViews'][a['bufferView']]
    dtype = {5121: '<u1', 5123: '<u2', 5125: '<u4', 5126: '<f4'}[a['componentType']]
    width = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]
    item = np.dtype(dtype).itemsize
    offset = view.get('byteOffset', 0) + a.get('byteOffset', 0)
    result = np.ndarray((a['count'], width), dtype=dtype, buffer=binary, offset=offset,
                        strides=(view.get('byteStride', item*width), item))
    assert np.isfinite(result).all()
    return result


def matrix(node):
    if 'matrix' in node:
        return np.array(node['matrix']).reshape((4,4), order='F')
    x,y,z,w = node.get('rotation', [0,0,0,1])
    result = np.eye(4)
    result[:3,:3] = np.array([
        [1-2*y*y-2*z*z, 2*x*y-2*z*w, 2*x*z+2*y*w],
        [2*x*y+2*z*w, 1-2*x*x-2*z*z, 2*y*z-2*x*w],
        [2*x*z-2*y*w, 2*y*z+2*x*w, 1-2*x*x-2*y*y]]) @ np.diag(node.get('scale',[1,1,1]))
    result[:3,3] = node.get('translation',[0,0,0])
    return result


def verify(root, report_path=None):
    cat = json.loads((root/'catalogue.json').read_text())
    assert cat['schema'] == 1 and len(cat['base_palette']) == 4096
    property_ids = {str(p['id']) for p in cat['properties']}
    if size := cat.get('polygon_palette'):
        mask = (root/'polygon-palette.mask').read_bytes()
        pixels = (root/'polygon-palette.rgba').read_bytes()
        assert len(mask) == size['width'] * size['height'] and len(pixels) == 4 * len(mask)
        assert set(mask) == set(range(12))
    for p in cat['properties']:
        assert 0 <= p['u'] < 16 and 0 <= p['v'] < 16
    for preset in cat['presets']:
        assert set(preset['colours']) <= property_ids
        for slot, key in preset['parts'].items():
            assert cat['parts'][key]['slot'] == int(slot)
        assert 0 <= preset['body'][0] <= 1 and 0 <= preset['body'][1] <= 1
        assert -1 <= preset['body'][2] <= 1
    max_rest_error = 0.
    max_weight_error = 0.
    vertices = 0
    for part_id, part in cat['parts'].items():
        assert {str(id_) for id_ in part['colour_ids']} <= property_ids
        assert set(part.get('covers_slots') or []) <= {int(slot) for slot in cat['slots']}
        raw = (root/part['glb']).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == part['glb_sha256']
        magic,version,total = struct.unpack_from('<4sII',raw)
        assert magic == b'glTF' and version == 2 and total == len(raw)
        length,kind = struct.unpack_from('<II',raw,12)
        assert kind == 0x4e4f534a
        doc = json.loads(raw[20:20+length])
        bin_length,bin_kind = struct.unpack_from('<II',raw,20+length)
        assert bin_kind == 0x004e4942
        binary = raw[28+length:28+length+bin_length]
        nodes = doc['nodes']
        parents = {child:i for i,node in enumerate(nodes) for child in node.get('children',[])}
        worlds = {}
        def world(i):
            if i not in worlds:
                worlds[i] = (world(parents[i]) if i in parents else np.eye(4)) @ matrix(nodes[i])
            return worlds[i]
        rendered_points = []
        for i,node in enumerate(nodes):
            if 'mesh' not in node:
                continue
            skin = doc['skins'][node['skin']]
            inverse = accessor(doc,binary,skin['inverseBindMatrices'])
            bind_transforms = []
            for j,joint in enumerate(skin['joints']):
                rest = world(joint) @ inverse[j].reshape((4,4),order='F')
                bind_transforms.append(rest)
                error = float(np.max(np.abs(rest-bind_transforms[0])))
                max_rest_error = max(max_rest_error,error)
                assert error < 1e-4, (part['name'],error)
            mesh = doc['meshes'][node['mesh']]
            names = mesh.get('extras',{}).get('targetNames',[])
            assert len(names) <= 256
            for primitive in mesh['primitives']:
                attrs = primitive['attributes']
                positions = accessor(doc,binary,attrs['POSITION'])
                weights = accessor(doc,binary,attrs['WEIGHTS_0'])
                joints = accessor(doc,binary,attrs['JOINTS_0'])
                uv = accessor(doc,binary,attrs['TEXCOORD_0'])
                assert len(positions) == len(weights) == len(joints) == len(uv)
                assert (weights >= 0).all() and (joints < len(skin['joints'])).all()
                error = float(np.max(np.abs(weights.sum(axis=1)-1)))
                max_weight_error = max(max_weight_error,error)
                assert error < 1e-5, (part['name'],error)
                assert len(primitive.get('targets',[])) == len(names)
                if part_id.startswith('POLYGON/'):
                    assert set(names) == {'masculineFeminine', 'defaultBuff',
                                          'defaultSkinny', 'defaultHeavy'}
                    for target in primitive['targets']:
                        assert accessor(doc, binary, target['POSITION']).shape == positions.shape
                        assert accessor(doc, binary, target['NORMAL']).shape == positions.shape
                homogeneous = np.column_stack([positions,np.ones(len(positions))])
                blended = np.zeros_like(homogeneous)
                for influence in range(4):
                    transform = np.array(bind_transforms)[joints[:,influence]]
                    blended += np.einsum('nij,nj->ni',transform,homogeneous) * weights[:,influence,None]
                rendered_points.append(blended[:,:3])
                vertices += len(positions)
        points = np.concatenate(rendered_points)
        bounds = np.array([points.min(axis=0),points.max(axis=0)])
        assert np.max(np.abs(bounds-np.array(part['bounds']))) < 1e-4, (part['name'],bounds,part['bounds'])
    report = {'passed':True,'parts':len(cat['parts']),'presets':len(cat['presets']),
              'exported_vertices':vertices,'max_bind_pose_matrix_error':max_rest_error,
              'max_weight_sum_error':max_weight_error,'catalogue':cat['fingerprint'],
              'scope':'All GLB hashes, bind matrices, four-weight sums, finite base attributes, joint ranges and preset references. Does not qualify animated source weight approximation.'}
    (report_path or root.parent/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    verify(args.root, args.report)
