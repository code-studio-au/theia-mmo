#!/usr/bin/env python3
"""Apply the fantasy accessory selection and fit POLYGON capes to each race."""
import argparse
from collections import Counter, defaultdict
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from convert_polygon_sidekick import Buffer
from fit_polygon_headwear import primitive, read
from prepare_sidekick_lab import digest, paint_palette
from rebake_sidekick_dwarf_animations import write_glb
from verify_sidekick_lab import accessor

ACCESSORIES = range(24, 29)
RETIRED_ACCESSORY_PREFIXES = (
    'SK_MDRN_POLC_', 'SK_SCFI_CIVL_', 'SK_SCFI_SOLD_',
    'SK_GOBL_FIGT_01_', 'SK_GOBL_FIGT_02_', 'SK_GOBL_FIGT_10_',
    'SK_VIKG_WARR_01_', 'SK_VIKG_WARR_10_',
)
RETIRED_HAIR_PREFIXES = ('SK_SCFI_CIVL_01_', 'SK_SCFI_CIVL_02_')
RETIRED_FACIAL_HAIR_PREFIXES = ('SK_SCFI_CIVL_01_', 'SK_SCFI_SOLD_02_', 'SK_SCFI_SOLD_04_')
RETIRED_BROW_PREFIXES = (
    'SK_SCFI_SOLD_02_', 'SK_SCFI_SOLD_03_', 'SK_SCFI_SOLD_05_', 'SK_SCFI_SOLD_09_',
)
RETIRED_OUTFIT_PREFIXES = ('SK_MDRN_POLC_',) + tuple(
    f'SK_{family}_{number:02d}_'
    for family, numbers in (
        ('APOC_OUTL', (2, 3, 5, 6, 7, 8, 9, 10)),
        ('APOC_SURV', (1, 2, 3, 5, 6)),
        ('MDRN_CIVL', (6, 7, 8, 9, 13, 15, 16, 17, 18)),
    )
    for number in numbers
)
RETIRED_TORSO_PREFIXES = (
    'SK_APOC_SURV_04_', 'SK_MDRN_THUG_01_', 'SK_SCFI_CIVL_', 'SK_SCFI_SOLD_',
)
REFERENCE_CAPE = 'SK_ELVN_WARR_02_24ABAC_HU01'
BACK_ACCESSORY_NAMES = {
    'SK_APOC_OUTL_04_24ABAC_HU01': 'Cape 16',
    REFERENCE_CAPE: 'Cape 17',
    'SK_FANT_KNGT_02_24ABAC_HU01': 'Cape 18',
    'SK_FANT_KNGT_11_24ABAC_HU01': 'Cape 19',
    'SK_FANT_SORC_04_24ABAC_HU01': 'Cape 20',
}
LIBRARY = {
    'ELVN_WARR': {3}, 'FANT_KNGT': {4, 12}, 'FANT_SORC': {2, 3, 6},
    'PIRT_CAPT': {1},
}
REMOVED = {
    'FANT_KNGT': {5, 6, 7, 8, 15, 17}, 'FANT_SORC': {7, 8, 9, 10},
    'FANT_VILL': {4, 5}, 'PIRT_CAPT': set(range(3, 11)),
}
SLOTS = {24: 'Back', 25: 'Front Belt', 26: 'Back Belt', 27: 'Left Hip', 28: 'Right Hip'}
FAMILIES = {
    'ELVN_WARR': 'Elven Warrior', 'FANT_KNGT': 'Fantasy Knight',
    'FANT_SORC': 'Fantasy Sorcerer', 'PIRT_CAPT': 'Pirate Captain',
}


def classify(part):
    name = part['name']
    if part['slot'] not in ACCESSORIES:
        return 'wardrobe'
    if name.startswith('Chr_BackAttachment_'):
        number = int(name.rsplit('_', 1)[-1])
        return 'cape' if 3 <= number <= 15 else 'removed'
    if not name.startswith('SK_'):
        return 'wardrobe'
    _, family, group, number, *_ = name.split('_')
    family = f'{family}_{group}'
    number = int(number)
    if family == 'FANT_SORC' and number == 1:
        return 'spell'
    if number in LIBRARY.get(family, ()):
        return 'library'
    if (number in REMOVED.get(family, ()) or family in ('MDRN_CIVL', 'MDRN_THUG')
            or family.startswith('APOC_') and (family != 'APOC_OUTL' or number != 4)):
        return 'removed'
    return 'wardrobe'


def mesh_data(path):
    doc, binary = read(path)
    node, = (n for n in doc['nodes'] if 'mesh' in n)
    mesh = primitive(doc, node)
    return doc, binary, node, mesh, accessor(doc, binary, mesh['attributes']['POSITION'])


def collar(positions):
    top = positions[:, 1].max()
    band = positions[positions[:, 1] >= top - .025]
    return np.array((0., top, band[:, 2].min()))


def fit_cape(source, output, anchor):
    doc, binary, node, mesh, positions = mesh_data(source)
    skin = doc['skins'][node['skin']]
    names = [doc['nodes'][joint]['name'] for joint in skin['joints']]
    weights = accessor(doc, binary, mesh['attributes']['WEIGHTS_0'])
    old_joints = accessor(doc, binary, mesh['attributes']['JOINTS_0'])
    if {names[i] for i in np.unique(old_joints[weights > 0])} != {'backAttach'}:
        raise ValueError(f'Expected one back mount for {source.name}')
    shift = anchor - collar(positions)
    points = positions + shift
    out = Buffer(doc)
    out.bytes.extend(binary)
    attrs = primitive(out.doc, next(n for n in out.doc['nodes'] if 'mesh' in n))['attributes']
    attrs.update(POSITION=out.array(points, 'VEC3', bounds=True),
                 JOINTS_0=out.array(np.full(old_joints.shape, names.index('spine_03')), 'VEC4', '<u2'))
    output.parent.mkdir(parents=True, exist_ok=True)
    write_glb(output, out.doc, out.bytes)
    return dict(bounds=[points.min(0).tolist(), points.max(0).tolist()],
                glb_sha256=digest(output)), shift.tolist()


def static_prop(source, destination, stock, part_id, part, identifier, scratch):
    doc, data, _, mesh, original = mesh_data(source)
    bounds = np.stack((original.min(0), original.max(0)))
    origin = bounds.mean(0)
    origin[1] = bounds[0, 1]
    positions = original - origin
    attrs = mesh['attributes']
    seed = dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=[0])],
                nodes=[dict(name=part['name'], mesh=0)], buffers=[dict(byteLength=0)],
                bufferViews=[], accessors=[])
    out = Buffer(seed)
    palette = next((p['colours'] for p in stock['presets'] if part_id in p['parts'].values()), {})
    pixels = paint_palette(stock['base_palette'], stock['properties'], palette)
    png = BytesIO()
    Image.frombytes('RGBA', (32, 32), pixels).save(png, format='PNG')
    out.doc.update(images=[dict(bufferView=out.view(png.getvalue()), mimeType='image/png')],
                   textures=[dict(source=0, sampler=0)],
                   samplers=[dict(magFilter=9728, minFilter=9728)],
                   materials=[dict(doubleSided=True,
                                   pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),
                                                            metallicFactor=0., roughnessFactor=.8))])
    indices = accessor(doc, data, mesh['indices'])
    out.doc['meshes'] = [dict(primitives=[dict(attributes=dict(
        POSITION=out.array(positions, 'VEC3', bounds=True),
        NORMAL=out.array(accessor(doc, data, attrs['NORMAL']), 'VEC3'),
        TEXCOORD_0=out.array(accessor(doc, data, attrs['TEXCOORD_0']), 'VEC2')),
        indices=out.array(indices, 'SCALAR', '<u4', target=34963), material=0)])]
    write_glb(scratch, out.doc, out.bytes)
    checksum = digest(scratch)
    path = destination / f'{checksum}.glb'
    if not path.exists():
        shutil.copyfile(scratch, path)
    _, family, group, number, *_ = part['name'].split('_')
    name = f'{FAMILIES[f"{family}_{group}"]} {number} {SLOTS[part["slot"]]}'
    return dict(id=f'theia.accessory.{identifier}', name=name, category='Other Props',
                file=path.name, bytes=path.stat().st_size, sha256=checksum,
                bounds=[positions.min(0).tolist(), positions.max(0).tolist()],
                triangles=indices.size // 3, source=dict(model=part['name'],
                    skinned_source=f'skinned/{part_id}.glb', source_sha256=digest(source),
                    browse_category='Other Props'))


def collect_library(bundle, stock_root, stock):
    destination = bundle / 'asset-library'
    origin = destination / 'skinned'
    reserved = bundle / 'reserved-spells' / 'fantasy-sorcerer-01'
    origin.mkdir(parents=True)
    reserved.mkdir(parents=True)
    assets, spells = [], []
    with TemporaryDirectory(prefix='sidekick-props-') as temp:
        for part_id, part in stock['parts'].items():
            decision = classify(part)
            if decision not in ('library', 'spell'):
                continue
            source = stock_root / part['glb']
            folder = origin if decision == 'library' else reserved
            target = folder / f'{part_id}.glb'
            target.symlink_to(source.resolve())
            if decision == 'library':
                assets.append(static_prop(source, destination, stock, part_id, part,
                                          part['name'].lower().replace('_', '-'),
                                          Path(temp) / 'asset.glb'))
            else:
                spells.append(dict(name=part['name'], file=target.name, sha256=digest(source)))
    catalog = dict(schema=1, id='theia.sidekick.accessories', assets=assets)
    (destination / 'catalog.json').write_text(json.dumps(catalog, indent=2) + '\n')
    (reserved / 'manifest.json').write_text(json.dumps({
        'note': 'Revisit Fantasy Sorcerer 01 when expanding spell effects.',
        'assets': spells,
    }, indent=2) + '\n')
    return len(assets), len(spells)


def name_back_accessories(catalogue):
    for part in catalogue['parts'].values():
        if part['slot'] == 24 and part['name'] in BACK_ACCESSORY_NAMES:
            part['name'] = BACK_ACCESSORY_NAMES[part['name']]


def retire_wardrobe_parts(catalogue):
    parts = catalogue['parts']
    retired = {
        key for key, part in parts.items()
        if (part['slot'] in ACCESSORIES and part['name'].startswith(RETIRED_ACCESSORY_PREFIXES))
        or (part['slot'] == 2 and part['name'].startswith(RETIRED_HAIR_PREFIXES))
        or (part['slot'] == 9 and part['name'].startswith(RETIRED_FACIAL_HAIR_PREFIXES))
        or (part['slot'] in (3, 4) and part['name'].startswith(RETIRED_BROW_PREFIXES))
        or (part['slot'] in (7, 8) and part['name'].startswith('SK_SCFI_SOLD_')
            and not part['name'].startswith('SK_SCFI_SOLD_06_'))
        or (part['slot'] in (10, 17) and part['name'].startswith(RETIRED_OUTFIT_PREFIXES))
        or (part['slot'] == 10 and part['name'].startswith(RETIRED_TORSO_PREFIXES))
        or (part['slot'] in (27, 28)
            and part['name'].startswith(('SK_VIKG_WARR_04_', 'SK_APOC_OUTL_04_')))
        or (part['slot'] in (1, 2, 3, 4, 7, 8, 9) and key.startswith('POLYGON/'))
    }
    for key in retired:
        del parts[key]
    for preset in catalogue['presets']:
        preset['parts'] = {slot: key for slot, key in preset['parts'].items() if key not in retired}
    catalogue['retired_accessories'] = sorted(set(catalogue['retired_accessories']) | retired)
    return len(retired)


def hide_duplicate_bases(catalogue, stock):
    starter, = (i for i, pack in enumerate(stock['packs']) if pack['id'] == 'SIDEKICK_Starter')
    starter_parts = {key for key, part in stock['parts'].items() if starter in part['packs']}
    variants = defaultdict(list)
    for key, part in catalogue['parts'].items():
        name = part['name']
        if name.startswith('SK_') and '_BASE_' in name:
            race, part_id = key.split('/', 1)
            variants[race, part['slot'], name].append((part_id, part))
    for copies in variants.values():
        # Prefer the Starter copy and retain every ID for existing looks.
        copies.sort(key=lambda copy: (copy[0] not in starter_parts, copy[0]))
        for _, part in copies[1:]:
            part['hidden_in_wardrobe'] = True


def curate(bundle, stock_root):
    path = bundle / 'catalogue.json'
    catalogue = json.loads(path.read_text())
    previous = catalogue['fingerprint']
    parts = catalogue['parts']
    decisions = {key: classify(part) for key, part in parts.items()}
    retired = sorted(key for key, action in decisions.items() if action not in ('wardrobe', 'cape'))
    stock = json.loads((stock_root / 'catalogue.json').read_text())
    library_count, spell_count = collect_library(bundle, stock_root, stock)
    anchors = {key.split('/', 1)[0]: collar(mesh_data(bundle / part['glb'])[-1])
               for key, part in parts.items() if part['name'] == REFERENCE_CAPE}
    if set(anchors) != {race['id'] for race in catalogue['races']}:
        raise ValueError('Every race needs the Elven Warrior cape reference')
    fitted = {}
    for key, action in decisions.items():
        if action != 'cape':
            continue
        race = key.split('/')[1]
        part = parts[key]
        number = part['name'].rsplit('_', 1)[-1]
        filename = Path('races') / race / 'capes' / f'cape-{number}.glb'
        update, shift = fit_cape(bundle / part['glb'], bundle / filename, anchors[race])
        part.update(**update, glb=filename.as_posix(), name=f'Cape {number}')
        fitted[key] = shift
    for key in retired:
        del parts[key]
    for preset in catalogue['presets']:
        preset['parts'] = {slot: key for slot, key in preset['parts'].items() if key in parts}
    catalogue.update(previous_fingerprint=previous, retired_accessories=retired)
    catalogue['fingerprint'] = hashlib.sha256(json.dumps(catalogue, sort_keys=True).encode()).hexdigest()
    # Preserve the catalogue identity so existing looks can drop retired parts.
    retired_wardrobe_count = retire_wardrobe_parts(catalogue)
    hide_duplicate_bases(catalogue, stock)
    # Display names can change without invalidating saved looks.
    name_back_accessories(catalogue)
    # Replace the inode because a staged bundle can share files with the source.
    pending = path.with_suffix('.pending')
    pending.write_text(json.dumps(catalogue, indent=2) + '\n')
    pending.replace(path)
    report = dict(actions=Counter(decisions.values()), library_props=library_count,
                  spell_parts=spell_count, shoulder_fit_m=fitted)
    report['actions']['removed'] += retired_wardrobe_count
    report['actions']['wardrobe'] -= retired_wardrobe_count
    (bundle / 'accessory-curation.json').write_text(json.dumps(report, indent=2) + '\n')
    print({**report, 'shoulder_fit_m': len(fitted)})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--stock', type=Path, default=Path('build/sidekick-lab/art'))
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    shutil.copytree(args.input, args.output, symlinks=True, copy_function=os.link)
    curate(args.output, args.stock)
