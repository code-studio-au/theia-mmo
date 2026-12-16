"""Fit the imported Dungeon Realms shortsword to a Sidekick Lab fighter."""

import argparse
import json
from pathlib import Path

import numpy as np

from fit_polygon_headwear import DEMO, named, read, world
from merge_static_glb import merge_documents, read as read_static
from prepare_sidekick_lab import digest
from rebake_sidekick_dwarf_animations import write_glb
from verify_sidekick_lab import accessor, matrix

SHORTSWORD = 'SM_Wep_Sword_Small_01'
DEMO_SWORD = 'SidekickDemoSword'


def fit(assets, weapon, output):
    model, animation_data = read(assets / DEMO)
    source, weapon_data = read_static(weapon)
    if len(source['nodes']) != 1 or len(source['meshes']) != 1:
        raise ValueError('Expected the single imported shortsword mesh')
    source_node, = source['nodes']
    if (source_node.get('name') != SHORTSWORD or source_node.get('mesh') != 0
            or not np.array_equal(matrix(source_node), np.eye(4))):
        raise ValueError('The imported shortsword must retain its authored grip origin and axes')

    sword_index, sword = named(model, DEMO_SWORD)
    _, socket = named(model, 'prop_r')
    if sword_index not in socket.get('children', []) or any(
        c['target'].get('node') == sword_index
        for a in model['animations'] for c in a['channels']
    ):
        raise ValueError('Expected a rigid sword mounted on the animated right-hand socket')
    original_world = world(model, sword_index)
    if not np.allclose(np.linalg.norm(original_world[:3, :3], axis=0), .01, atol=1e-6):
        raise ValueError('Unexpected Sidekick sword bind units')

    # The imported mesh uses +Y for the blade. The demo mesh uses -Z and
    # centimetres. Both assets put the origin in the grip.
    source_to_demo = np.array(((100, 0, 0, 0), (0, 0, 100, 0),
                               (0, -100, 0, 0), (0, 0, 0, 1)))
    fitted_local = matrix(sword) @ source_to_demo
    source['nodes'] = []
    source['scenes'][0]['nodes'] = []
    fitted = merge_documents(model, source, len(animation_data))
    fitted['asset'] = model['asset']
    fitted['nodes'][sword_index] = dict(
        name=DEMO_SWORD, mesh=len(model['meshes']),
        matrix=fitted_local.flatten(order='F').tolist())
    result_world = world(fitted, sword_index)
    if not np.allclose(result_world[:3, 3], original_world[:3, 3], atol=1e-8):
        raise ValueError('Shortsword grip moved away from the existing mount')

    primitive, = source['meshes'][0]['primitives']
    vertices = accessor(source, weapon_data, primitive['attributes']['POSITION'])
    blade_span = float(np.ptp(vertices[:, 1]))
    if not .59 < blade_span < .61:
        raise ValueError('Shortsword source length differs from the inspected import')

    output.mkdir(parents=True, exist_ok=False)
    path = output / DEMO
    write_glb(path, fitted, animation_data + weapon_data)
    for asset in assets.iterdir():
        if asset.name in ('catalogue.json', 'parts') or (asset.suffix == '.glb' and asset.name != DEMO):
            (output / asset.name).symlink_to(asset.resolve(), target_is_directory=asset.is_dir())
    report = dict(source=SHORTSWORD, source_sha256=digest(weapon), model_sha256=digest(assets / DEMO),
                  fitted_sha256=digest(path), length_axis_metres=blade_span,
                  animations=len(model['animations']), socket='prop_r', units='metres')
    (output / 'shortsword-fit.json').write_text(json.dumps(report, indent=2) + '\n')
    library = assets / 'animation-library.json'
    if library.is_file():
        manifest = json.loads(library.read_text())
        manifest.update(glb_sha256=report['fitted_sha256'], preview_sword=report)
        (output / library.name).write_text(json.dumps(manifest, indent=2) + '\n')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, required=True)
    parser.add_argument('--shortsword', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(fit(args.assets, args.shortsword, args.output), indent=2))
