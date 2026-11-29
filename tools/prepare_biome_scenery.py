#!/usr/bin/env python3
"""Build the editor biome catalog from local Synty Unity packages and verified forest assets."""
import argparse
import json
from pathlib import Path
import tempfile

from preview_unity_static import preview
from stage_editor_scenery import stage
from unity_package import extract_selected, inspect
from unity_scene import records, references
from verify_unity_static import verify


PACKS = {
    'farm': 'POLYGON Farm',
    'kingdom': 'POLYGON Fantasy Kingdom',
    'desert': 'POLYGON - Arid Desert',
}


def source_dependencies(root, names, inventory, suffixes):
    return {
        path
        for name in names
        for record in records(root / name).values()
        for ref, _ in references(record['fields'])
        if ref['fileID'] and (path := inventory.get(ref['guid']))
        and Path(path).suffix.lower() in suffixes
    }


def prepare_pack(archive, entries, work):
    prefabs = {entry['source'] for entry in entries}
    inventory = {entry['guid']: name for name, entry in inspect(archive).items()}
    work.mkdir()
    with tempfile.TemporaryDirectory(dir=work) as scratch:
        raw = Path(scratch)
        extract_selected(archive, raw / 'prefabs', sorted(prefabs))
        dependencies = source_dependencies(raw / 'prefabs', prefabs, inventory, ('.fbx', '.mat'))
        materials = sorted(p for p in dependencies if p.endswith('.mat'))
        extract_selected(archive, raw / 'materials', materials)
        textures = source_dependencies(raw / 'materials', materials, inventory, ('.png',))
    source = work / 'source'
    extract_selected(archive, source, sorted(prefabs | dependencies | textures), include_meta=True)
    outputs = []
    for entry in entries:
        destination = work / entry['id']
        albedo = entry['profile'] == 'scenery-albedo'
        preview(source, entry['source'], destination, False, not albedo, scenery=albedo)
        evidence = verify(source, destination)
        (destination / 'independent-verification.json').write_text(json.dumps(evidence, indent=2) + '\n')
        outputs.append(destination)
    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('unity_directory', type=Path)
    parser.add_argument('forest_batch', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--selection', type=Path, default=Path('content/scenery/biomes.selection.json'))
    parser.add_argument('--prototype', type=Path, action='append', default=[], help='verified village hut prototype')
    parser.add_argument('--work', type=Path, required=True, help='new local directory for extracted assets and verification')
    args = parser.parse_args()
    selected = json.loads(args.selection.read_text())['assets']
    args.work.mkdir(parents=True)
    prototypes = list(args.prototype)
    for pack, prefix in PACKS.items():
        entries = [entry for entry in selected if entry.get('pack') == pack]
        if not entries:
            continue
        packages = sorted(args.unity_directory.glob(prefix + '*.unitypackage'))
        if len(packages) != 1:
            raise ValueError(f'Expected one Unity package for {pack}')
        prototypes.extend(prepare_pack(packages[0], entries, args.work / pack))
    print(json.dumps(stage(args.forest_batch, args.selection, args.output, prototypes), indent=2))


if __name__ == '__main__':
    main()
