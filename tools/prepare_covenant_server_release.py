"""Prepare the reviewed Covenant server release once, before realm activation.

The shared payload remains unchanged. The operator independently reviews and pins
the cache digest printed by this command in the deployment configuration.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
from tempfile import TemporaryDirectory


def digest(path):
    with path.open('rb') as source:
        result = sha256()
        for chunk in iter(lambda: source.read(1024 * 1024), b''):
            result.update(chunk)
        return result.hexdigest()


CACHE = 'field-routes.bin'
METADATA = 'server-preparation.json'
MAGIC = {v: f'theia-field-excursions-{v}\0'.encode() for v in ('v2', 'v3')}


def payload_digest(root, *, staged=False):
    """Bind relative filenames and contents, independent of timestamps and root."""
    stamp = sha256(b'theia-shared-tree-v1\0')
    for path in sorted(root.rglob('*')):
        name = path.relative_to(root).as_posix()
        if path.is_symlink() or not (path.is_file() or path.is_dir()):
            raise ValueError(f'Non-regular entry in payload: {name}')
        if path.is_dir():
            continue
        if name in (CACHE, METADATA):
            if not staged:
                raise ValueError('Shared payload contains server artifacts')
            continue
        stamp.update(name.encode('utf-8') + b'\0' + bytes.fromhex(digest(path)))
    return stamp.hexdigest()


def release_delta(homes):
    # Rust ReleaseHomes adds executable SHA-256, LE u32 count and f64 triples.
    return 32 + 4 + 24 * homes


def check_size(cache):
    if not cache.is_file() or cache.is_symlink() or cache.stat().st_size > 64 * 1024**2:
        raise ValueError('Missing or oversized cache')


def header(cache, fmt, binary_hash, homes):
    check_size(cache)
    with cache.open('rb') as source:
        if source.read(len(MAGIC[fmt])) != MAGIC[fmt]:
            raise ValueError('Cache format mismatch')
        inputs, routes = source.read(32), source.read(32)
        if fmt == 'v3':
            if source.read(32).hex() != binary_hash:
                raise ValueError('V3 executable digest mismatch')
            if source.read(4) != homes.to_bytes(4, 'little'):
                raise ValueError('V3 home count mismatch')
            source.seek(24 * homes, 1)
        if len(routes) != 32 or len(source.read(8)) != 8:
            raise ValueError('Truncated cache header')
    return dict(inputs=inputs.hex(), routes=routes.hex())


def prepare(shared, destination, binary, version, fmt='v3', *, expected_binary):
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
    if fmt not in MAGIC:
        raise ValueError('Unsupported field cache format')
    binary_hash = digest(binary)
    if binary_hash != expected_binary:
        raise ValueError('Unreviewed server binary')
    payload_hash = payload_digest(shared)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temporary:
        staged = Path(temporary) / 'server'
        shutil.copytree(shared, staged)
        if payload_digest(staged) != payload_hash:
            raise ValueError('Shared payload changed while staging')
        command = '--prepare-field-routes-v2' if fmt == 'v2' else '--prepare-field-routes'
        result = subprocess.run(
            [str(binary), command, str(staged)],
            env={k: v for k, v in os.environ.items() if not k.startswith('THEIA_')},
            timeout=3600,
            check=True, capture_output=True, text=True,
        )
        pins = re.findall(r'^THEIA_FIELD_ROUTES_SHA256=([0-9a-f]{64})$', result.stdout, re.M)
        counts = re.findall(r'^verified_field_homes=([0-9]+)$', result.stdout, re.M)
        cache = staged / CACHE
        check_size(cache)
        if (len(pins) != 1 or len(counts) != 1 or int(counts[0]) <= 0
                or (staged / METADATA).exists()
                or payload_digest(staged, staged=True) != payload_hash
                or digest(cache) != pins[0] or digest(binary) != binary_hash):
            raise ValueError('Server preparation output or binary identity mismatch')
        proof = header(cache, fmt, binary_hash, int(counts[0]))
        metadata = {
            'schema': 2, 'cache_format': fmt, 'shared_sha256': payload_hash, **proof,
            'server_version': version, 'server_binary_sha256': binary_hash,
            'field_routes_bytes': cache.stat().st_size,
            'field_routes_sha256': pins[0], 'verified_field_homes': int(counts[0]),
        }
        (staged / 'server-preparation.json').write_text(
            json.dumps(metadata, indent=2) + '\n', encoding='utf-8',
        )
        if destination.exists() or destination.is_symlink():
            raise FileExistsError(destination)
        staged.rename(destination)
    return metadata


def prepare_pair(shared, destination, binary, version, *, expected_binary):
    """Build both qualification controls together, without touching the active release."""
    destination = destination.absolute()
    if destination.is_symlink() or destination.exists():
        raise FileExistsError(destination)
    destination = destination.resolve()
    if destination.is_relative_to(shared.resolve(strict=True)):
        raise ValueError('Pair destination must be outside the shared payload')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as temporary:
        pair = Path(temporary) / 'controls'
        records = [prepare(shared, pair / mode, binary, version, mode,
                           expected_binary=expected_binary) for mode in ('v2', 'v3')]
        v2, v3 = records
        keys = ('shared_sha256', 'inputs', 'routes', 'verified_field_homes')
        if (any(v2[key] != v3[key] for key in keys)
                or v2['field_routes_sha256'] == v3['field_routes_sha256']
                or v3['field_routes_bytes'] - v2['field_routes_bytes']
                != release_delta(v2['verified_field_homes'])):
            raise ValueError('Preparation runs disagree on inputs, routes, homes or layout')
        if destination.exists() or destination.is_symlink():
            raise FileExistsError(destination)
        pair.rename(destination)
    return records


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('shared', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--server-binary', type=Path, required=True)
    parser.add_argument('--server-version', required=True)
    parser.add_argument('--server-sha256', required=True, help='Reviewed build digest')
    parser.add_argument('--format', choices=(*MAGIC, 'both'), default='v3')
    options = parser.parse_args()
    started = time.monotonic()
    common = (options.shared, options.destination, options.server_binary, options.server_version)
    if options.format == 'both':
        outputs = prepare_pair(*common, expected_binary=options.server_sha256)
    else:
        outputs = [prepare(*common, options.format, expected_binary=options.server_sha256)]
    print('staging_elapsed_ms=' + str(round(1000 * (time.monotonic() - started))))
    for metadata in outputs:
        print('cache_format=' + metadata['cache_format'])
        print('field_routes_bytes=' + str(metadata['field_routes_bytes']))
        print('shared_sha256=' + metadata['shared_sha256'])
        print('server_version=' + metadata['server_version'])
        print('server_binary_sha256=' + metadata['server_binary_sha256'])
        print('verified_field_homes=' + str(metadata['verified_field_homes']))
        print('THEIA_FIELD_ROUTES_SHA256=' + metadata['field_routes_sha256'])
