#!/usr/bin/env python3
"""Stage the current POLYGON animation source ZIPs and reuse the checked FBX bake."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

from convert_synty_locomotion import CLIPS, DIRECTIONAL_CLIPS, SWORD_CLIPS, convert


def polygon_files(archive, prefix, names):
    entries = [entry for entry in archive.infolist() if entry.filename.startswith(prefix)
               and not entry.is_dir() and Path(entry.filename).name in names]
    if len(entries) != len(names) or {Path(e.filename).name for e in entries} != set(names):
        raise ValueError(f'Missing or ambiguous POLYGON sources under {prefix}')
    return entries


def stage(archive, destination, selections):
    destination.mkdir(parents=True, exist_ok=False)
    selected = {}
    for entry in selections:
        if entry.file_size > 32 * 1024 * 1024:
            raise ValueError(f'Oversize source: {entry.filename}')
        name = Path(entry.filename).name
        if name in selected:
            raise ValueError(f'Duplicate staged source {name}')
        payload = archive.read(entry)
        (destination/name).write_bytes(payload)
        selected[name] = dict(path=entry.filename, bytes=len(payload), sha256=sha256(payload).hexdigest())
    report = dict(archive=Path(archive.filename).name,
                  archive_sha256=sha256(Path(archive.filename).read_bytes()).hexdigest(),
                  selected=selected)
    (destination/'extraction.json').write_text(json.dumps(report, indent=2)+'\n')
    return report


def prepare(locomotion, sword, output):
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    with ZipFile(locomotion) as movement, ZipFile(sword) as combat:
        source = stage(movement, output/'locomotion', [
            *polygon_files(movement, 'SourceFiles/Animations/Polygon/', CLIPS.values()),
            *polygon_files(movement, 'SourceFiles/Character/', ['PolygonSyntyCharacter.fbx']),
            *polygon_files(movement, 'SourceFiles/Demo_Textures/', ['T_Polygon_Dummy_01.png']),
        ])
        directions = stage(movement, output/'directions',
                           polygon_files(movement, 'SourceFiles/Animations/Polygon/', DIRECTIONAL_CLIPS.values()))
        sword_source = stage(combat, output/'sword', [
            *polygon_files(combat, 'SourceFiles/Animations/Polygon/', SWORD_CLIPS.values()),
            *polygon_files(combat, 'SourceFiles/Models/', ['PolygonSyntyCharacter.fbx']),
        ])
    result = convert(output/'locomotion', output/'player', four_weight_preview=True,
                     combat_source=output/'sword', directional_source=output/'directions')
    print(json.dumps(dict(clips=result['clips'], locomotion=source['archive'],
                          directional=sorted(directions['selected']), sword=sword_source['archive']), indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--locomotion', required=True, type=Path)
    parser.add_argument('--sword', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    prepare(args.locomotion, args.sword, args.output)
