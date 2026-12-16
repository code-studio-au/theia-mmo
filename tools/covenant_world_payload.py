"""Stage the shared Seven Roads runtime from a checked Zone Studio export."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from theia_playtest_profile import CATALOGS, arguments


def digest(data):
    return sha256(data).digest()


def read(root, name):
    path = root / name
    if path.resolve(strict=True) != path or not path.is_file():
        raise ValueError(f'Expected a regular runtime file at {name}')
    return path.read_bytes()


def models(zone):
    files = {'creature.glb'}
    for group in zone['spawn_groups']:
        if not group['enabled']:
            continue
        if group['creature'].startswith('theia.wildlife.'):
            files.add('wildlife/' + group['creature'].removeprefix('theia.wildlife.') + '.glb')
        if group.get('model'):
            files.add('enemies/' + group['model'].split('.')[2] + '.glb')
    for name in sorted(files):
        if not re.fullmatch(r'(?:creature|(?:wildlife|enemies)/[a-z0-9_]+)\.glb', name):
            raise ValueError(f'Invalid creature path {name}')
        yield name


def proof(root, routes, zone_bytes=None):
    """Match network's presentation.rs and field.rs for the schema-4 profile.

    Only the package path changes. Preserve the editor's closed route digest.
    The authoritative server always rebuilds those routes independently.
    """
    nav = read(root, 'navigation/navigation.manifest.json')
    stamp = bytearray(b'theia-regional-population-input-v1\0')
    stamp.extend(json.loads(nav)['source'])
    stamp.extend(digest(b'theia-static-navigation-v1\0' + nav))
    if zone_bytes is None:
        zone_bytes = read(root, 'zone.json')
    for data in (read(root, 'creature.json'), read(root, 'population.json'), zone_bytes):
        stamp.extend(digest(data))
    for model in models(json.loads(zone_bytes)):
        for name in (model, model[:-4] + '.png'):
            if name.endswith('.png') and not (root / name).exists():
                continue
            stamp.extend(name.encode() + b'\0' + digest(read(root, name)))
    field = digest(read(root, 'field-enemies.json'))
    inputs = digest(b'theia-field-homes-v1\0' + digest(stamp) + field)
    identity = digest(b'theia-regional-population-v1\0' + bytes(routes) + inputs)
    return dict(input_digest=dict(inputs=list(inputs), routes=routes),
                population_identity=list(identity))


def copy_runtime(root, dest, zone):
    def copy(name, expected=None):
        data = read(root, name)
        if expected is not None and digest(data) != bytes(expected):
            raise ValueError(f'Runtime digest mismatch for {name}')
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as output:
            output.write(data)
        return data

    config = json.loads(copy('population.json'))
    if config['schema'] != 4 or config.get('field_enemy_patrols') is not True:
        raise ValueError('Expected the schema-4 Covenant patrol profile')
    copy('creature.json')
    copy('field-enemies.json')
    for model in models(zone):
        copy(model)
        portrait = model[:-4] + '.png'
        if (root / portrait).exists():
            copy(portrait)

    world = json.loads(copy('world/world.manifest.json'))
    copy('world/terrain.glb', world['visual_sha256'])
    copy('world/terrain.json', world['collision_sha256'])
    anchor = json.loads(copy('world/authored.world.json'))
    ground = anchor['imported']
    if ground['directory'] != 'heightfield' or ground['identity'] != zone['imported_terrain']['identity']:
        raise ValueError('Covenant map and exported heightfield disagree')
    heights = json.loads(copy('world/heightfield/terrain.manifest.json'))
    surface = json.loads(copy('world/heightfield/surface.manifest.json'))
    copy('world/heightfield/grass.glb', surface['grass_digest'])
    width, depth = heights['chunks_xz']
    if heights['chunk_origin'] != [0, 0]:
        raise ValueError('Covenant tiles must start at the chart origin')
    for i, height, paint in zip(range(width*depth), heights['tiles'], surface['hashes'], strict=True):
        base = f'world/heightfield/tile_{i % width}_{i // width}'
        copy(base + '.height', height)
        copy(base + '.surface', paint)
    nav = json.loads(copy('navigation/navigation.manifest.json'))
    for tile in nav['tiles']:
        x, z = tile['id']
        copy(f'navigation/tile_{int(x)}_{int(z)}.nav.json', tile['sha256'])

    manifest = json.loads(copy('world/gameplay/gameplay.manifest.json'))
    for role in [*CATALOGS.values(), 'creature']:
        if manifest[role] != f'{role}.json':
            raise ValueError(f'Unexpected gameplay path for {role}')
        copy(f'world/gameplay/{role}.json')
    arguments(dest, 'server')


def stage(playtest, destination):
    root = playtest.resolve(strict=True)
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(destination)
    report = json.loads(read(root, 'population-export.json'))['population_export']
    routes = report['input_digest']['routes']
    if not report['passed'] or not report['count'] or len(routes) != 32:
        raise ValueError('Incomplete Covenant export')
    zone_bytes = read(root, 'zone.json')
    zone = json.loads(zone_bytes)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temporary:
        dest = Path(temporary).resolve() / 'shared'
        copy_runtime(root, dest, zone)
        # Check the bytes that will ship, not a second read from a mutable
        # authoring tree. Only the editor's original zone is still in memory.
        for key, expected in proof(dest, routes, zone_bytes).items():
            if report[key] != expected:
                raise ValueError(f'Population {key} does not match the editor export')
        # Zone::load_with_ground binds the actual packaged heightfield at
        # runtime. Replace the workstation path with a portable placeholder.
        zone['imported_terrain']['package'] = '/theia/world/heightfield'
        (dest / 'zone.json').write_bytes(json.dumps(zone, separators=(',', ':')).encode())
        compact = dict(count=report['count'], **proof(dest, routes))
        (dest / 'population-export.json').write_bytes(
            json.dumps(dict(population_export=compact), separators=(',', ':')).encode())
        dest.rename(destination)
    return compact


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('playtest', type=Path)
    parser.add_argument('destination', type=Path)
    options = parser.parse_args()
    result = stage(options.playtest, options.destination)
    print('Staged', result['count'], 'actors with population identity',
          bytes(result['population_identity']).hex())
