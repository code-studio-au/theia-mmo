#!/usr/bin/env python3
"""Reshape the lower Orc face in an existing Sidekick Lab bundle."""

import argparse
import json
from pathlib import Path

import numpy as np

from convert_polygon_sidekick import Buffer, dense_vec3, smooth_range
from fit_polygon_headwear import DEMO, read
from prepare_sidekick_lab import digest
from rebake_sidekick_dwarf_animations import hierarchy, write_glb
from sidekick_orc import PRESET
from verify_sidekick_lab import accessor


def lower_face(points):
    """Widen the corners of the jaw and lengthen the chin in bind-space metres."""
    x, y, z = points.T
    jaw = smooth_range(y, 1.64, 1.70) * (1. - smooth_range(y, 1.767, 1.826))
    front = smooth_range(z, -.060, .075)
    corners = smooth_range(abs(x), .026, .089)
    length = jaw * front
    return points + np.column_stack((
        x * length * (.08 + .12 * corners),
        -.027 * length,
        .010 * length * (1. - .4 * corners),
    ))


def transform_normals(points, normals):
    # Transport the authored normals with the inverse transpose of the warp.
    step = np.eye(3) * 1e-5
    jacobian = np.stack([
        (lower_face(points + axis) - lower_face(points - axis)) / 2e-5
        for axis in step
    ], axis=-1)
    if np.any(np.linalg.det(jacobian) <= 0.):
        raise ValueError('Orc face deformation folds the surface')
    moved = np.linalg.solve(jacobian.transpose(0, 2, 1), normals[..., None])[..., 0]
    return moved / np.linalg.norm(moved, axis=1, keepdims=True)


def fit(assets, output):
    catalogue = json.loads((assets / 'catalogue.json').read_text())
    if catalogue['combat_preset'] != PRESET:
        raise ValueError('Expected a prepared Orc preview')
    preset = next(p for p in catalogue['presets'] if p['id'] == PRESET)
    names = {catalogue['parts'][part]['name'] for slot, part in preset['parts'].items()
             if int(slot) < 10 or int(slot) in (35, 36, 37)}

    original = assets / DEMO
    doc, data = read(original)
    _, _, rest = hierarchy(doc)
    target = Buffer(doc)
    target.bytes.extend(data)
    report = {}
    for node in doc['nodes']:
        name = node.get('name')
        if name not in names or 'mesh' not in node:
            continue
        skin = doc['skins'][node['skin']]
        inverse = accessor(doc, data, skin['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
        if not np.allclose(np.stack([rest[j] for j in skin['joints']]) @ inverse,
                           np.eye(4), atol=1e-5):
            raise ValueError(f'Expected {name} vertices in the Orc bind space')
        for old, new in zip(doc['meshes'][node['mesh']]['primitives'],
                            target.doc['meshes'][node['mesh']]['primitives'], strict=True):
            attributes = old['attributes']
            positions = accessor(doc, data, attributes['POSITION']).astype(np.float64)
            normal = accessor(doc, data, attributes['NORMAL']).astype(np.float64)
            shaped = lower_face(positions)
            shaped_normal = transform_normals(positions, normal)
            new['attributes'].update(POSITION=target.array(shaped, 'VEC3', bounds=True),
                                     NORMAL=target.array(shaped_normal, 'VEC3'))
            for old_morph, new_morph in zip(old.get('targets', []), new.get('targets', []), strict=True):
                endpoint = positions + dense_vec3(doc, data, old_morph['POSITION'])
                endpoint_normal = normal
                if 'NORMAL' in old_morph:
                    endpoint_normal = normal + dense_vec3(doc, data, old_morph['NORMAL'])
                    # The mesh normals can cancel a delta on degenerate morph triangles.
                    endpoint_normal = np.where(np.linalg.norm(endpoint_normal, axis=1,
                                                              keepdims=True) > 1e-7,
                                               endpoint_normal, normal)
                new_morph.update(
                    POSITION=target.array(lower_face(endpoint) - shaped, 'VEC3', bounds=True),
                    NORMAL=target.array(transform_normals(endpoint, endpoint_normal) - shaped_normal, 'VEC3'))
            offset = shaped - positions
            report[name] = {'vertices': len(positions), 'morphs': len(old.get('targets', [])),
                            'maximum_displacement_m': float(np.linalg.norm(offset, axis=1).max())}
    if report.keys() != names:
        raise ValueError('The prepared Orc preview is missing its face parts')

    output.mkdir(parents=True, exist_ok=False)
    write_glb(output / DEMO, target.doc, target.bytes)
    for entry in assets.iterdir():
        if entry.name in ('catalogue.json', 'parts') or (entry.suffix == '.glb' and entry.name != DEMO):
            (output / entry.name).symlink_to(entry.resolve(), target_is_directory=entry.is_dir())
    fit_report = {'source_sha256': digest(original), 'glb_sha256': digest(output / DEMO),
                  'animation_clips_retained': len(doc['animations']), 'face_parts': report}
    (output / 'face-fit.json').write_text(json.dumps(fit_report, indent=2) + '\n')
    manifest = assets / 'animation-library.json'
    if manifest.is_file():
        library = json.loads(manifest.read_text())
        if library['glb_sha256'] != fit_report['source_sha256']:
            raise ValueError('The starting Orc model differs from its animation library')
        library.update(glb_sha256=fit_report['glb_sha256'], face_fit=fit_report)
        (output / manifest.name).write_text(json.dumps(library, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    fit(args.assets, args.output)
