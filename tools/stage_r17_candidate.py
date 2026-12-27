"""Write private release records in a fresh directory. Never mutate an active realm."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

if __package__:
    from . import benchmark_r17_startup as bench, prepare_startup as startup
else:
    import benchmark_r17_startup as bench
    import prepare_startup as startup


def stage(destination, previous, approved, binary, shared, controls, products):
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(destination)
    pins = json.loads(approved.read_bytes())
    data = previous.read_bytes()
    if sha256(data).hexdigest() != pins['realm_sha256']:
        raise ValueError('Unreviewed compatibility record')
    source = json.loads(data)
    if (set(source) != {'server', 'launcher_min', 'client', 'protocol', 'content'}
            or source['client'] != '0.1.0.18' or not all(source.values())
            or pins['version'] != startup.VERSION or source['server'] == startup.VERSION):
        raise ValueError('Expected the prior R17 release and matching candidate')
    bench.hex32(pins['world'])
    packages = dict(none=shared, v2=controls / 'v2', v3=controls / 'v3')
    for path in (*packages.values(), products):
        if destination.resolve().is_relative_to(path.resolve()):
            raise ValueError('Separate the candidate from immutable inputs')
    proof = bench.verify(binary, packages, pins)
    if set(pins['startup']) != set(startup.DOMAINS):
        raise ValueError('Expected five independent production pins')
    startup.verify(products, pins['startup'], pins['binary'])
    realm = dict(source, server=startup.VERSION)
    record = dict(schema=1, realm=realm, server_sha256=pins['binary'], shared_sha256=pins['shared'],
                  cache_format='v3', field_routes_sha256=pins['v3'], startup=pins['startup'],
                  world=pins['world'], actors=bench.ACTORS, homes=bench.HOMES,
                  expected=proof, qualification='pending')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temp:
        out = Path(temp) / 'release'
        out.mkdir()
        for name, value in [('realm-release', realm), ('server-candidate', record)]:
            (out / (name + '.json')).write_text(json.dumps(value, sort_keys=True) + '\n')
        if destination.exists() or destination.is_symlink():
            raise FileExistsError(destination)
        out.rename(destination)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('destination', 'previous', 'approved', 'binary', 'shared', 'controls', 'products'):
        parser.add_argument(key, type=Path)
    stage(**vars(parser.parse_args()))
