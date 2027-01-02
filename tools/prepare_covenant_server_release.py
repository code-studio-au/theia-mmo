"""Prepare the reviewed Covenant server release once, before realm activation.

The shared payload remains unchanged. The operator independently reviews and pins
the cache digest printed by this command in the deployment configuration.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory


def digest(path):
    with path.open('rb') as source:
        result = sha256()
        for chunk in iter(lambda: source.read(1024 * 1024), b''):
            result.update(chunk)
        return result.hexdigest()


def prepare(shared, destination, binary, version):
    shared = shared.resolve(strict=True)
    binary = binary.resolve(strict=True)
    destination = destination.absolute()
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(destination)
    destination = destination.resolve()
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}', version):
        raise ValueError('Expected an immutable server release version')
    if not shared.is_dir() or not binary.is_file():
        raise ValueError('Expected shared payload and compiled server')
    if destination.is_relative_to(shared):
        raise ValueError('Server destination must be outside the shared payload')
    if (shared / 'field-routes.bin').exists() or (shared / 'server-preparation.json').exists():
        raise ValueError('Shared payload must not contain a server preparation artifact')
    # The exporter writes only regular files. Do not follow symlinks in a
    # substituted source into unrelated host data.
    if any(path.is_symlink() for path in shared.rglob('*')):
        raise ValueError('Shared payload contains symlinks')
    binary_hash = digest(binary)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temporary:
        staged = Path(temporary) / 'server'
        shutil.copytree(shared, staged)
        result = subprocess.run(
            [str(binary), '--prepare-field-routes', str(staged)],
            check=True, capture_output=True, text=True,
        )
        pins = re.findall(r'^THEIA_FIELD_ROUTES_SHA256=([0-9a-f]{64})$', result.stdout, re.M)
        counts = re.findall(r'^verified_field_homes=([0-9]+)$', result.stdout, re.M)
        cache = staged / 'field-routes.bin'
        if (len(pins) != 1 or len(counts) != 1 or int(counts[0]) <= 0
                or not cache.is_file() or cache.is_symlink()
                or digest(cache) != pins[0] or digest(binary) != binary_hash):
            raise ValueError('Server preparation output or binary identity mismatch')
        metadata = {
            'schema': 1, 'server_version': version, 'server_binary_sha256': binary_hash,
            'field_routes_sha256': pins[0], 'verified_field_homes': int(counts[0]),
        }
        (staged / 'server-preparation.json').write_text(
            json.dumps(metadata, indent=2) + '\n', encoding='utf-8',
        )
        if destination.exists() or destination.is_symlink():
            raise FileExistsError(destination)
        staged.rename(destination)
    return metadata


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('shared', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--server-binary', type=Path, required=True)
    parser.add_argument('--server-version', required=True)
    options = parser.parse_args()
    metadata = prepare(options.shared, options.destination, options.server_binary,
                       options.server_version)
    print('server_version=' + metadata['server_version'])
    print('server_binary_sha256=' + metadata['server_binary_sha256'])
    print('verified_field_homes=' + str(metadata['verified_field_homes']))
    print('THEIA_FIELD_ROUTES_SHA256=' + metadata['field_routes_sha256'])
