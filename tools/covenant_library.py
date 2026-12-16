#!/usr/bin/env python3
"""Index locally owned Synty scenery for Covenant authoring, without editing the pack cache."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
import struct
import tarfile
from tempfile import TemporaryDirectory

from browse_synty_packs import prefab_cards
from merge_static_glb import read as read_glb
from unity_materials import properties
from unity_package import extract_selected, inspect
from unity_scene import records

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / 'build'
BROWSER = BUILD / 'synty-pack-browser-v1'
VILLAGE = BUILD / 'fantasy-village-ingame'
LOCAL = BUILD / 'covenant-realm'
DOWNLOADS = Path.home() / 'Downloads' / 'Synty Models'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as temp:
        pending = Path(temp) / path.name
        pending.write_text(json.dumps(data, ensure_ascii=False, sort_keys=True) + '\n', encoding='utf-8')
        pending.replace(path)


def inspect_source(task):
    """Record every source path. Reuse earlier inventories only for identical archive hashes."""
    archive, root, output = task
    before = archive.stat()
    with archive.open('rb') as file:
        digest = file_digest(file, 'sha256').hexdigest()
    summary = dict(package=str(archive.relative_to(root)), bytes=before.st_size, sha256=digest)
    target = output / 'packages' / f'{digest}.json'
    try:
        inventory = read(target) if target.is_file() else inspect(archive)
        after = archive.stat()
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise ValueError('Source changed during inventory')
        if not target.is_file():
            write(target, inventory)
        items, shared = prefab_cards(inventory)
        summary.update(extensions=Counter(Path(name).suffix.lower() for name in inventory),
                       files=len(inventory), scenery=len(items), shared=len(shared))
    except (OSError, ValueError, tarfile.TarError, EOFError) as exc:
        summary['error'] = str(exc)
    return summary


def index_packages(root, output):
    archives = sorted(p for p in root.rglob('*') if p.suffix.lower() == '.unitypackage' and p.is_file())
    if not archives:
        raise FileNotFoundError(f'No Unity packages in {root}')
    with ProcessPoolExecutor(max_workers=4) as pool:
        reports = list(pool.map(inspect_source, ((p, root, output) for p in archives)))
    write(output / 'packages.json', reports)
    with (output / 'packages.csv').open('w', encoding='utf-8', newline='') as file:
        table = csv.writer(file)
        columns = ['.prefab', '.fbx', '.mat', '.png', '.tga', '.unity']
        table.writerow(['package', 'bytes', 'files', *columns, 'scenery', 'shared', 'sha256', 'error'])
        for report in reports:
            counts = report.get('extensions', {})
            table.writerow([report['package'], report['bytes'], report.get('files'),
                            *(counts.get(col, 0) for col in columns), report.get('scenery'),
                            report.get('shared'), report['sha256'], report.get('error')])
    failed = [report for report in reports if 'error' in report]
    print(len(reports), 'Unity packages,', len(failed), 'inspection failures,',
          sum(report.get('files', 0) for report in reports), 'indexed source files')
    for report in failed:
        print(report['package'], report['error'])
    if failed:
        raise ValueError('One or more Unity inventories are incomplete. See packages.csv.')


def alias(entry):
    """Use prefab names, keeping hand-curated editor models under their established IDs."""
    if not entry['id'].startswith('synty.pack.'):
        return entry['id'].removeprefix('synty.')
    source = entry['source']
    prefab = Path(source['prefab'])
    pack = Path(source['pack']).parent.name.removesuffix(' Pack')
    slug = {
        'Fantasy Kingdom': 'kingdom', 'Fantasy Village': 'village', 'Elven Realm': 'elven',
        'Alpine Mountian': 'alpine', 'Enchanted Forest': 'enchanted', 'Meadow Forest': 'meadow',
    }.get(pack, re.sub(r'[^a-z0-9]+', '-', pack.lower()))
    if 'PolygonGeneric' in prefab.parts:
        slug = 'shared'
    return f'{slug}/{prefab.stem}'


def sources():
    """Prefer repaired GLBs and collision-bearing authoring libraries over decorative previews."""
    for folder in ('scene-rock-repair', 'scene-material-repair', 'corrected', 'conversion', 'targeted',
                   'extra-presets', 'extra-0', 'extra-1', 'extra-2', 'extra-3'):
        yield from sorted((VILLAGE / folder / 'converted').glob('*/*/catalog.json'))
    for folder in ('millhaven-dressing-20261213/scenery', 'covenant-fresh/civic-scenery', 'nature-scenery-v1'):
        yield BUILD / folder / 'catalog.json'
    for record in sorted((BROWSER / 'approved').glob('*.json')):
        archive = read(record)
        if not re.fullmatch('[0-9a-f]{64}', archive) or not re.fullmatch('[0-9a-f]{32}', record.stem):
            raise ValueError(f'Invalid approval {record}')
        yield BROWSER / 'converted' / archive / record.stem / 'catalog.json'


def scenery():
    restrictions = read(BROWSER / 'restrictions.json')
    entries = {}
    seen = set()
    for path in sources():
        for entry in read(path)['assets']:
            key = entry['id']
            if key in restrictions or key in seen:
                continue
            seen.add(key)
            if (path.parent / entry['file']).stat().st_size != entry['bytes']:
                raise ValueError(f'Incomplete cached GLB in {path}')
            name = alias(entry)
            if name in entries:
                name += '~' + key.rsplit('.', 1)[-1][:8]
            if name in entries:
                raise ValueError(f'Duplicate alias {name}')
            entries[name] = dict(entry, root=str(path.parent.relative_to(ROOT)))
    return entries


def write_scenery(entries, output):
    write(output / 'assets.json', entries)
    with (output / 'assets.csv').open('w', encoding='utf-8', newline='') as file:
        table = csv.writer(file)
        table.writerow(['category', 'name', 'alias', 'width_m', 'height_m', 'depth_m',
                        'triangles', 'collision', 'id', 'prefab', 'archive_sha256'])
        for name, entry in sorted(entries.items(), key=lambda kv: (kv[1]['category'], kv[0])):
            lo, hi = entry['bounds']
            table.writerow([entry['category'], entry['name'], name,
                            *(round(b - a, 4) for a, b in zip(lo, hi)),
                            entry['triangles'], entry['collision']['kind'], entry['id'],
                            entry['source']['prefab'], entry['source']['archive_sha256']])


def opaque_atlases(entries, downloads, output):
    """Recheck only the Fantasy Village material definitions used by local conversions."""
    required = defaultdict(set)
    for key, entry in entries.items():
        if key.startswith('village/'):
            src = entry['source']
            required[src['archive_sha256'], src['pack']].update(
                name for name in src['materials'] if name.endswith('.mat') and '/PolygonFantasyVillage/' in name)
    result = set()
    for (digest, pack), names in required.items():
        archive = (downloads / pack).resolve()
        if not archive.is_relative_to(downloads.resolve()):
            raise ValueError(f'Invalid source package {pack}')
        index = output / 'packages' / f'{digest}.json'
        inventory = read(index) if index.is_file() else inspect(archive)
        with TemporaryDirectory(dir=output) as temp:
            selected = Path(temp) / 'materials'
            extract_selected(archive, selected, sorted(names), verified_index=(digest, inventory))
            for name in names:
                fields, = [r['fields'] for r in records(selected / name).values() if r['kind'] == 21]
                # Match the Generic Standard shader condition in prepare_nature_pack.material_plan.
                if (fields['m_Shader'].get('guid') == '3b44a38ec6f81134ab0f820ac54d6a93'
                        and (fields.get('stringTagMap') or {}).get('RenderType') == 'TransparentCutout'
                        and properties(fields['m_SavedProperties']['m_Floats']).get('_Alpha_Clip_Threshold') == 0):
                    result.add((digest, name))
    return result


def correct_atlas(document, atlases):
    """Restore solid atlas surfaces. Preserve glass, thatch and separate geometry."""
    solid = set()
    for i, material in enumerate(document['materials']):
        name = re.sub(r'(?:-layer)?-\d+$', '', material['name'])
        if name in atlases and material.get('alphaMode') == 'MASK':
            material['alphaMode'] = 'OPAQUE'
            material.pop('alphaCutoff', None)
            material['pbrMetallicRoughness']['baseColorFactor'][3] = 1
            solid.add(i)
    if not solid:
        return False
    for mesh in document['meshes']:
        covered, visible = set(), []
        for p in reversed(mesh['primitives']):
            face = (p.get('indices'), tuple(sorted(p['attributes'].items())))
            if face not in covered:
                visible.append(p)
            if p['material'] in solid:
                covered.add(face)
        mesh['primitives'] = visible[::-1]
    return True


def restore_village(entries, downloads, output):
    """Refresh cached GLB headers without re-encoding embedded textures or geometry."""
    output.mkdir(parents=True, exist_ok=True)
    opaque = opaque_atlases(entries, downloads, output.parent)
    corrected = 0
    for name, entry in entries.items():
        if not name.startswith('village/'):
            continue
        src = entry['source']
        targets = {Path(mat).stem for mat in src['materials'] if (src['archive_sha256'], mat) in opaque}
        if not targets:
            continue
        source = ROOT / entry['root'] / entry['file']
        if sha256(source.read_bytes()).hexdigest() != entry['sha256']:
            raise ValueError(f'Changed source GLB {source}')
        document, binary = read_glb(source)
        if not correct_atlas(document, targets):
            continue
        if entry['collision']['kind'] != 'decorative':
            raise ValueError(f'Expected a decorative Village GLB for {name}')
        triangles = sum(document['accessors'][p['indices']]['count'] // 3
                        for mesh in document['meshes'] for p in mesh['primitives'])
        header = json.dumps(document, separators=(',', ':'), allow_nan=False).encode()
        header += b' ' * (-len(header) % 4)
        data = (struct.pack('<4sIII4s', b'glTF', 2, 28 + len(header) + len(binary), len(header), b'JSON')
                + header + struct.pack('<I4s', len(binary), b'BIN\0') + binary)
        digest = sha256(data).hexdigest()
        destination = output / f'{digest}.glb'
        if not destination.exists():
            destination.write_bytes(data)
        elif sha256(destination.read_bytes()).hexdigest() != digest:
            raise ValueError(f'Changed corrected GLB {destination}')
        src['before_atlas_repair_sha256'] = entry['sha256']
        entry.update(file=destination.name, bytes=len(data), sha256=digest,
                     root=str(output.resolve().relative_to(ROOT)), triangles=triangles)
        corrected += 1
    print(corrected, 'cached Fantasy Village GLBs restored')


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=LOCAL)
    parser.add_argument('--packages', action='store_true', help='Also inspect all local Unity packages')
    parser.add_argument('--downloads', type=Path, default=DOWNLOADS)
    args = parser.parse_args()
    if args.packages:
        index_packages(args.downloads, args.output)
    entries = scenery()
    restore_village(entries, args.downloads, args.output / 'village')
    write_scenery(entries, args.output)
    print(len(entries), 'scenery assets', Counter(name.split('/')[0].split('.')[0] for name in entries))


if __name__ == '__main__':
    main()
