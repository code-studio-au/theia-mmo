"""Build immutable startup artifacts on an isolated Linux build runner."""
import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

if __package__:
    from . import prepare_covenant_server_release as release
else:
    import prepare_covenant_server_release as release

DOMAINS = ('placement', 'travel', 'navigation', 'collision', 'catalogue')
VERSION = '0.1.0.19'


def verify(root, pins, binary_sha):
    if not pins or not set(pins).issubset(DOMAINS):
        raise ValueError('Expected independent preparation pins')
    for name, pin in pins.items():
        path = root / (name + '.json')
        if (path.is_symlink() or not path.is_file() or path.stat().st_size > 64 * 1024**2
                or release.digest(path) != pin):
            raise ValueError(f'{name}: missing, oversized or incorrect startup product')
        value = json.loads(path.read_bytes())
        if (value['domain'] != name or value['schema'] != 1 or value['binary'] != binary_sha
                or not isinstance(value['rows'], dict) or not 1 <= len(value['rows']) <= 131072):
            raise ValueError(f'{name}: incompatible startup product')


def prepare(shared, destination, binary, server_pin, shared_pin, profile):
    shared, binary = shared.resolve(strict=True), binary.resolve(strict=True)
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(destination)
    destination = destination.resolve()
    if destination.is_relative_to(shared):
        raise ValueError('Preparation must be outside the shared package')
    if release.digest(binary) != server_pin or release.payload_digest(shared) != shared_pin:
        raise ValueError('Unexpected server or shared package')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as tmp:
        out = Path(tmp).resolve() / 'prepared'
        command = [str(binary), '--prepare-startup', str(out), '127.0.0.1:0',
                   str(out / 'unused.der'), *profile, '--tick-hz', '30', '--account-login']
        result = subprocess.run(command, cwd=shared, timeout=3600, check=True, text=True,
                                capture_output=True,
                                env={k: v for k, v in os.environ.items() if not k.startswith('THEIA_')})
        def record(key):
            matches = [s.removeprefix(key) for s in result.stdout.splitlines() if s.startswith(key)]
            if len(matches) != 1:
                raise ValueError('Invalid preparation receipt for ' + key)
            return matches[0]
        pins = json.loads(record('THEIA_STARTUP_PINS='))
        world = bytes(json.loads(record('startup_prepared world=')))
        if (record('server_release=') != VERSION or len(world) != 32 or set(pins) != set(DOMAINS)
                or release.digest(binary) != server_pin or release.payload_digest(shared) != shared_pin):
            raise ValueError('Inconsistent preparation result')
        verify(out, pins, server_pin)
        receipt = dict(server=VERSION, server_sha256=server_pin, shared_sha256=shared_pin,
                       world=world.hex(), pins=pins,
                       sizes={f.name: f.stat().st_size for f in out.iterdir()})
        if destination.exists() or destination.is_symlink():
            raise FileExistsError(destination)
        out.rename(destination)
        return receipt


if __name__ == '__main__':
    from theia_playtest_profile import arguments
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('shared', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--server-binary', type=Path, required=True)
    parser.add_argument('--server-sha256', required=True)
    parser.add_argument('--shared-sha256', required=True)
    a = parser.parse_args()
    print(json.dumps(prepare(a.shared, a.destination, a.server_binary, a.server_sha256,
                             a.shared_sha256, arguments(a.shared, 'server')), sort_keys=True))
