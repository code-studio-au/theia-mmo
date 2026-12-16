"""Export only the two in-game player libraries to a fresh payload directory.

The public client embeds the game HUD. Its legacy players source still draws
NPCs and existing characters. The account roster and new avatars load Sidekick
beside the installed executable.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
from tempfile import TemporaryDirectory

from client_install import relative


ROOT = Path(__file__).resolve().parents[1]
SIDEKICK = ROOT/'build/sidekick-customiser/art'
STOCK = ROOT/'build/sidekick-lab/art/parts'
LEGACY = ROOT/'build/modular-hero-v2/art'
WIRE = ROOT/'crates/core/src/appearance/sidekick-v1.json'
DEFAULTS = ROOT/'apps/client/src/sidekick_customiser/player-defaults.json'
MOTION = {'Idle', 'Walk', 'Run', 'Ready', 'Combo A', 'Combo B', 'Combo C', 'Recover', 'Jump'}
MOTION.update(gait + direction for gait in ('Walk', 'Run')
              for direction in ('Back', 'Left', 'Right', 'ForwardLeft', 'ForwardRight', 'BackLeft', 'BackRight'))


def load(path):
    return json.loads(path.read_text(encoding='utf8'))


def pick(data, keys):
    return {k: data[k] for k in keys.split() if k in data}


def player_catalogue(source, wire, defaults):
    """Keep all network choices and the fixed parts used by player.rs."""
    cat = pick(source, 'schema fingerprint sidekick_only slots base_palette packs properties races')
    if cat['schema'] != 1 or not cat['sidekick_only'] or len(cat['base_palette']) != 4096:
        raise ValueError('Prepare the Sidekick player catalogue')
    parts = source['parts']
    presets = {p['id']: pick(p, 'id name pack species parts colours body muscle_midpoint muscle_maximum')
               for p in source['presets']}
    selected = set()
    if {(r['id'], r['preset']) for r in cat['races']} != {(r['id'], r['preset']) for r in wire['races']}:
        raise ValueError('Sidekick races differ from the player appearance schema')
    for race in wire['races']:
        preset = presets[race['preset']]
        pack = preset['pack']
        # Player creation discards headwear and accessories before presenting a preset.
        preset['parts'] = {s: k for s, k in preset['parts'].items() if not 22 <= int(s) <= 28}
        for options in (wire['parts'][race['parts']], preset['parts'], defaults[preset['id']]['parts']):
            for slot, choices in options.items():
                for key in choices if isinstance(choices, list) else [choices]:
                    if key is None:
                        continue
                    part = parts[key]
                    if part['slot'] != int(slot) or pack not in part['packs']:
                        raise ValueError(f'Invalid Sidekick slot or pack for {key}')
                    selected.add(key)
        # Game creation uses the first base part per slot in Rust BTreeMap
        # order. Some base meshes are hidden from the wardrobe picker.
        name = preset['id'].split('/')[-1]
        prefix = ('SK_ELVN_BASE_01_' if name in ('elf', 'vaelari') else
                  'SK_GOBL_BASE_01_' if name in ('orc', 'troll', 'vorrath') else 'SK_HUMN_BASE_01_')
        base = {}
        for key in sorted(parts):
            part = parts[key]
            if pack not in part['packs']:
                continue
            if part['name'].startswith(prefix) and (10 <= part['slot'] <= 21 or part['slot'] == 38):
                base.setdefault(part['slot'], key)
            if name in ('troll', 'vorrath') and part['name'] == 'SK_GOBL_BASE_02_36TETH_GO01':
                base.setdefault(36, key)
        selected.update(base.values())
    cat['presets'] = list(presets.values())
    cat['parts'] = {}
    for key in sorted(selected):
        part = parts[key]
        row = pick(part, 'name slot glb packs colour_ids covers_slots hidden_in_wardrobe')
        variants = {k: path for k, path in part.get('mesh_with_part', {}).items() if k in selected}
        if variants:
            row['mesh_with_part'] = variants
        cat['parts'][key] = row
    return cat


def check_metadata(raw):
    if re.search(rb'(?i)(?:file://|/home/|/tmp/|/users/|[a-z]:[\\/]|"(?:/|\.\./|build/))', raw):
        raise ValueError('Unexpected local path in player metadata')


def write_metadata(path, data):
    raw = json.dumps(data, sort_keys=True, separators=(',', ':')).encode()
    check_metadata(raw)
    path.write_bytes(raw)


def check_model(raw, name):
    magic, version, total, length, chunk = struct.unpack_from('<4sIII4s', raw)
    if (magic, version, total, chunk) != (b'glTF', 2, len(raw), b'JSON'):
        raise ValueError(f'Invalid GLB for {name}')
    metadata = raw[20:20+length]
    check_metadata(metadata)
    data = json.loads(metadata)
    if not data.get('scenes') or any('uri' in entry for k in ('images', 'buffers') for entry in data.get(k, [])):
        raise ValueError(f'Expected a self-contained scene in {name}')
    if name.startswith('races/') and '/parts/' not in name:
        required = MOTION if name.endswith('/player-motion.glb') else {'Idle'}
        if not required <= {a['name'] for a in data['animations']}:
            raise ValueError(f'Missing Sidekick animation in {name}')


def copy_asset(source, destination, name, digest=None, stock=None):
    """Materialise the preparation tool's stock links as verified regular files."""
    path = (source/relative(name)).resolve(strict=True)
    if not path.is_relative_to(source) and not (
            stock and name.startswith('stock/') and path == stock/Path(name).name):
        raise ValueError(f'Player asset outside its prepared directory {name}')
    raw = path.read_bytes()
    if digest and hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f'Player asset differs from its catalogue {name}')
    if name.endswith('.glb'):
        check_model(raw, name)
    elif not (name.endswith('.png') and raw.startswith(b'\x89PNG\r\n\x1a\n')):
        raise ValueError(f'Invalid player asset {name}')
    target = destination/name
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('xb') as stream:
        stream.write(raw)


def stage(payload):
    payload = payload.resolve()
    if payload.exists():
        raise FileExistsError(f'Choose a fresh output directory, {payload} already exists')
    payload.parent.mkdir(parents=True, exist_ok=True)
    source = load(SIDEKICK/'catalogue.json')
    cat = player_catalogue(source, load(WIRE), load(DEFAULTS))
    meshes = {}
    for key, part in cat['parts'].items():
        digest = source['parts'][key]['glb_sha256']
        if meshes.setdefault(part['glb'], digest) != digest:
            raise ValueError(f'Conflicting hashes for {key}')
        for path in part.get('mesh_with_part', {}).values():
            meshes.setdefault(path, None)
    for race in cat['races']:
        meshes[race['idle']] = None
        meshes[Path(race['idle']).with_name('player-motion.glb').as_posix()] = None
    with TemporaryDirectory(prefix='.player-assets-', dir=payload.parent) as directory:
        root = Path(directory)/'payload'
        art = root/'art/sidekick'
        art.mkdir(parents=True)
        for name, digest in sorted(meshes.items()):
            copy_asset(SIDEKICK, art, name, digest, STOCK)
        write_metadata(art/'catalogue.json', cat)
        players = root/'players'
        for name in ('character.glb', 'character-variants.glb', 'dye-mask.png'):
            copy_asset(LEGACY, players, name)
        for skin in range(12):
            for hair in range(4):
                copy_asset(LEGACY, players, f'palette-{skin}-{hair}.png')
        write_metadata(players/'modular-hero.json',
                       pick(load(LEGACY/'modular-hero.json'), 'schema catalogue_schema dye_channels'))
        root.rename(payload)
    return {'player_parts': len(cat['parts']), 'sidekick_glb': len(meshes), 'races': len(cat['races'])}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('payload', type=Path)
    print(json.dumps(stage(parser.parse_args().payload)))
