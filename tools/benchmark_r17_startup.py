"""Linux R17 startup qualification. Run from the checkout with isolated local services."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import platform
import re
import selectors
import signal
import statistics
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from urllib.parse import urlsplit

if __package__:
    from . import prepare_covenant_server_release as release
else:
    import prepare_covenant_server_release as release


ACTORS, HOMES, CONTACTS = 67_944, 66_726, 606
MODES = ('none', 'v2', 'v3')
PIN = 'THEIA_FIELD_ROUTES_SHA256'
PHASES = ('terrain_start', 'terrain_collision', 'world', 'population_start', 'population_loaded', 'actors', 'contacts_start',
          'contacts', 'follow_start', 'follow', 'registries', 'persistence_start', 'persistence')


DETAILS = ('zone_parse', 'zone_ground', 'zone_validate', 'population_assets', 'field_proposals',
           'navigation_tiles', 'navigation_meshes', 'navigation_links',
           'field_projection', 'field_spacing', 'field_patches')


def hex32(value):
    if isinstance(value, list) and len(value) == 32 and all(type(x) is int for x in value):
        return bytes(value).hex()
    if isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value):
        return value
    raise ValueError('Expected a 32-byte identity or lowercase SHA-256')


def validate(root, mode, pins):
    if release.payload_digest(root, staged=mode != 'none') != pins['shared']:
        raise ValueError(f'{mode}: shared payload mismatch')
    if mode == 'none':
        world = json.loads((root / 'world/world.manifest.json').read_bytes())
        if (world['content_id'], world['revision']) != ('theia.zone.covenant-full', 17):
            raise ValueError('Expected Covenant R17')
        report = json.loads((root / 'population-export.json').read_bytes())['population_export']
        if report['count'] != ACTORS:
            raise ValueError('Wrong R17 export count')
        proof = {k: hex32(report['input_digest'][k]) for k in ('inputs', 'routes')}
        proof['population'] = hex32(report['population_identity'])
        stamp = b'theia-regional-population-v1\0' + bytes.fromhex(proof['routes'] + proof['inputs'])
        if sha256(stamp).hexdigest() != proof['population']:
            raise ValueError('Inconsistent population proof')
        return proof
    cache = root / release.CACHE
    release.check_size(cache)
    # The trusted digests are supplied by the operator. Metadata is only a cross-check.
    if release.digest(cache) != pins[mode]:
        raise ValueError(f'{mode}: wrong independent cache pin')
    proof = release.header(cache, mode, pins['binary'], HOMES)
    expected = dict(schema=2, server_version=pins['version'], server_binary_sha256=pins['binary'],
                    shared_sha256=pins['shared'], cache_format=mode, field_routes_sha256=pins[mode],
                    verified_field_homes=HOMES, field_routes_bytes=cache.stat().st_size, **proof)
    if json.loads((root / release.METADATA).read_bytes()) != expected:
        raise ValueError(f'{mode}: incorrect staging metadata')
    return proof


def verify(binary, packages, pins):
    if release.digest(binary) != pins['binary'] or pins['v2'] == pins['v3']:
        raise ValueError('Expected the reviewed binary and distinct V2/V3 pins')
    proof = validate(packages['none'], 'none', pins)
    for mode in MODES[1:]:
        bound = validate(packages[mode], mode, pins)
        if any(bound[k] != proof[k] for k in bound):
            raise ValueError(f'{mode}: cache input or route digest differs from SHARED')
    sizes = [(packages[m] / release.CACHE).stat().st_size for m in MODES[1:]]
    if sizes[1] - sizes[0] != release.release_delta(HOMES):
        raise ValueError('Unexpected V2/V3 size delta for R17')
    return proof


def environment(mode, pins):
    env = {k: v for k, v in os.environ.items() if not k.startswith('THEIA_')}
    for key in ('THEIA_DATABASE_URL', 'THEIA_OIDC_ISSUER', 'THEIA_OIDC_CLIENT_ID'):
        if not os.environ.get(key):
            raise ValueError(f'Missing local fixture variable {key}')
        env[key] = os.environ[key]
    db = urlsplit(env['THEIA_DATABASE_URL'])
    issuer = urlsplit(env['THEIA_OIDC_ISSUER'])
    if (db.scheme not in ('postgres', 'postgresql') or db.hostname != '127.0.0.1'
            or issuer.scheme != 'http' or issuer.hostname != '127.0.0.1'):
        raise ValueError('Use dedicated numeric loopback PostgreSQL and HTTP OIDC fixtures')
    if 'THEIA_DEV_REALM_ID' in os.environ:
        env['THEIA_DEV_REALM_ID'] = os.environ['THEIA_DEV_REALM_ID']
    env.update(THEIA_ACCOUNT_BIND='127.0.0.1:0', THEIA_STARTUP_PROFILE='1')
    if mode != 'none':
        env[PIN] = pins['v3' if mode == 'prepared' else mode]
    if mode == 'prepared':
        env['THEIA_STARTUP_DIR'] = pins['startup_dir']
        env['THEIA_STARTUP_PINS'] = json.dumps(pins['startup'])
        env['THEIA_STARTUP_WORLD'] = pins['world']
    return env


def milestones(label, expected, log):
    checkpoints = re.findall(r'^' + label + r' (\w+) (\d+)$', log, re.M)
    times = [int(t) for _, t in checkpoints]
    if tuple(k for k, _ in checkpoints) != expected or times != sorted(times):
        raise ValueError(f'Missing or unordered {label} milestones')
    return dict(zip(expected, times))


def one(pattern, log):
    matches = re.findall('^' + pattern + '$', log, re.M)
    if len(matches) != 1:
        raise ValueError(f'Expected exactly one {pattern.split()[0]} record')
    return matches[0]


def check_log(log, mode, proof, world):
    actual, elapsed, count = one(r'population_prepared cache=(\w+) elapsed_ms=(\d+) actors=(\d+)', log)
    homes = int(one(r'verified_field_homes=(\d+)', log))
    installed = int(one(r'development_population count=(\d+) respawn_ms=\d+', log))
    contacts = len(re.findall('^guide_ready ', log, re.M))
    if (actual, int(count), installed, homes, contacts) != (mode, ACTORS, ACTORS, HOMES, CONTACTS):
        raise ValueError(f'Wrong mode or population: {actual}, {count}/{installed}, {homes}, {contacts}')
    identity = json.loads(one(r'population_identity (.+)', log))
    if {k: hex32(identity[k]) for k in proof} != proof:
        raise ValueError('Authority population, input or route identity mismatch')
    ready = json.loads(one(r'account_game_ready (.+)', log))
    if hex32(ready['world']) != world:
        raise ValueError('World differs from reviewed client')
    population_phases = ('inputs', 'navigation', 'primary_escorts', 'groups', 'feet', 'routes')
    # Durations, unlike cumulative milestones, need not increase.
    details = re.findall(r'^startup_detail_us (\w+) (\d+)$', log, re.M)
    if tuple(key for key, _ in details) != DETAILS:
        raise ValueError('Missing, duplicate or unordered startup detail')
    return dict(detail_us={key: int(value) for key, value in details},
                mode=mode, population_ms=int(elapsed), actors=installed, field_homes=homes,
                contacts=contacts, world=world, **proof, startup_ms=milestones('startup_ms', PHASES, log),
                population_load_ms=milestones('population_load_ms', population_phases, log))


def wait_ready(process, start, timeout):
    deadline = start + timeout
    data = bytearray()
    with selectors.DefaultSelector() as selector:
        selector.register(process.stdout, selectors.EVENT_READ)
        while True:
            if time.monotonic() >= deadline or not selector.select(deadline - time.monotonic()):
                raise TimeoutError('Server failed to reach account_game_ready')
            chunk = os.read(process.stdout.fileno(), 65536)
            if not chunk:
                raise RuntimeError('Server exited before account_game_ready')
            data.extend(chunk)
            if len(data) > 4 * 1024**2:
                raise ValueError('Startup log exceeded 4 MiB')
            match = re.search(rb'^account_game_ready (.+)\n', data, re.M)
            if match:
                break
    marker = time.monotonic()
    address = json.loads(match[1])['account_address']
    port = re.fullmatch(r'http://127\.0\.0\.1:(\d+)', address)
    if not port:
        raise ValueError('Expected a loopback account listener')
    conn = HTTPConnection('127.0.0.1', int(port[1]), timeout=max(0.01, min(10, deadline - marker)))
    try:
        conn.request('GET', '/ready')
        response = conn.getresponse()
        if response.status != 200 or response.read(32) != b'theia-account-ready\n':
            raise ValueError('Listener failed readiness check')
        ready = time.monotonic()
    finally:
        conn.close()
    if ready > deadline:
        raise TimeoutError('Readiness timeout')
    status = Path(f'/proc/{process.pid}/status').read_text()
    peak = int(one(r'VmHWM:\s+(\d+) kB', status))
    return data.decode('utf-8', errors='replace'), dict(
        account_game_ready_ms=round((marker - start) * 1000, 3),
        ready_ms=round((ready - start) * 1000, 3), peak_rss_kib=peak)


def sample(binary, root, arguments, mode, pins, proof, timeout):
    env = environment(mode, pins)
    if release.digest(binary) != pins['binary']:
        raise ValueError('Server changed between runs')
    with TemporaryDirectory() as scratch:
        command = [str(binary), '127.0.0.1:0', str(Path(scratch) / 'cert.der'),
                   *arguments, '--tick-hz', '30', '--account-login']
        start = time.monotonic()
        process = subprocess.Popen(command, cwd=root, env=env, start_new_session=True,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        try:
            log, timing = wait_ready(process, start, timeout)
            if process.poll() is not None:
                raise RuntimeError('Server exited during startup')
            process.send_signal(signal.SIGINT)
            tail, _ = process.communicate(timeout=45)
            if process.returncode:
                raise RuntimeError(f'Unclean server shutdown ({process.returncode})')
            log += tail.decode('utf-8', errors='replace')
            shutdown = json.loads(one(r'account_persistence_summary (.+)', log))
            if shutdown['failed'] is not False:
                raise RuntimeError('Persistence did not flush')
            expected = 'v3' if mode == 'prepared' else mode
            row = check_log(log, expected, proof, pins['world'])
            announced = json.loads(one(r'account_game_ready (.+)', log))
            if (announced.get('server') != pins['version']
                    or one(r'server_release=(.+)', log) != pins['version']):
                raise ValueError('Wrong running server release')
            if mode == 'prepared':
                metrics = re.findall(r'^startup_cache (\w+) hits=(\d+) misses=(\d+) compute_us=(\d+)$', log, re.M)
                row['domains'] = {k: dict(hits=int(h), misses=int(m), compute_us=int(u))
                                  for k, h, m, u in metrics}
                row['verify_ms'] = int(one(r'startup_verify_ms=(\d+)', log))
                if any(row['domains'][k]['hits'] == 0 for k in pins['startup']):
                    raise ValueError('No cache reuse for a pinned startup product')
            return {**row, **timing, 'mode': mode}
        finally:
            if process.poll() is None:
                process.kill()
            process.wait()
            process.stdout.close()


def run(options):
    from theia_playtest_profile import arguments
    if not sys.platform.startswith('linux') or not 2 <= options.runs <= 100 or options.timeout < 1:
        raise ValueError('Linux, 2..100 runs per mode and a positive timeout required')
    packages = dict(zip(MODES, [p.resolve(strict=True) for p in options.packages]))
    binary = options.server_binary.resolve(strict=True)
    if any(options.output.resolve().is_relative_to(root) for root in packages.values()):
        raise ValueError('Results must be outside the immutable packages')
    pins = {name: hex32(getattr(options, name + '_sha256')) for name in ('shared', 'v2', 'v3')}
    pins.update(binary=hex32(options.server_sha256), version=options.server_version,
                world=hex32(options.world if not options.world.startswith('[') else json.loads(options.world)))
    proof = verify(binary, packages, pins)
    modes = MODES
    if options.prepared or options.startup_pins:
        from prepare_startup import verify as verify_startup, VERSION
        if not options.prepared or not options.startup_pins or pins['version'] != VERSION:
            raise ValueError('Supply matching candidate version, directory and independent pins')
        prepared = options.prepared.resolve(strict=True)
        if options.output.resolve().is_relative_to(prepared):
            raise ValueError('Output must be outside preparation directory')
        pins['startup'] = json.loads(options.startup_pins)
        pins['startup_dir'] = str(prepared)
        verify_startup(prepared, pins['startup'], pins['binary'])
        modes += ('prepared',)
        packages['prepared'] = packages['v3']
    args = arguments(packages['none'], 'server')
    environment('none', pins)
    sizes = {mode: (packages[mode] / release.CACHE).stat().st_size for mode in MODES[1:]}
    with options.output.open('x', encoding='utf-8') as output:
        def record(kind, **values):
            print(json.dumps(dict(kind=kind, **values), sort_keys=True), file=output, flush=True)

        if options.prepared:
            sizes['products'] = {name: (prepared / (name + '.json')).stat().st_size
                                 for name in pins['startup']}
        record('setup', utc=datetime.now(timezone.utc).isoformat(), platform=platform.platform(),
               cpus=len(os.sched_getaffinity(0)), python=platform.python_version(), pins=pins,
               proof=proof, runs=options.runs, bytes=sizes, profile=args, tick_hz=30,
               harness_sha256=release.digest(Path(__file__)))
        rows = []
        for i in range(options.runs):
            offset = i % len(modes)
            for mode in modes[offset:] + modes[:offset]:
                print(f'Round {i+1}/{options.runs} {mode}', file=sys.stderr, flush=True)
                row = sample(binary, packages[mode], args, mode, pins, proof, options.timeout)
                rows.append(row)
                record('sample', round=i+1, **row)
        if verify(binary, packages, pins) != proof:
            raise ValueError('Inputs changed during qualification')
        if options.prepared:
            verify_startup(prepared, pins['startup'], pins['binary'])
        for mode in modes:
            metrics = {}
            for key in ('population_ms', 'account_game_ready_ms', 'ready_ms', 'peak_rss_kib'):
                values = [r[key] for r in rows if r['mode'] == mode]
                metrics[key] = dict(first=values[0], median=statistics.median(values),
                                    restart_median=statistics.median(values[1:]),
                                    minimum=min(values), maximum=max(values))
            metrics['detail_median_us'] = {
                k: statistics.median(r['detail_us'][k] for r in rows if r['mode'] == mode)
                for k in DETAILS
            }
            record('summary', mode=mode, **metrics)
        record('complete', samples=len(rows))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packages', type=Path, nargs=3, metavar='DIR', help='SHARED SERVER_V2 SERVER_V3')
    parser.add_argument('--server-binary', type=Path, required=True)
    parser.add_argument('--server-version', required=True)
    for name in ('server', 'shared', 'v2', 'v3'):
        parser.add_argument(f'--{name}-sha256', required=True)
    parser.add_argument('--world', required=True, help='Client world ID as hex or JSON byte array')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--prepared', type=Path)
    parser.add_argument('--startup-pins', help='Independent JSON map of product SHA-256 pins')
    parser.add_argument('--runs', type=int, default=3, help='Fresh processes per mode (default 3)')
    parser.add_argument('--timeout', type=int, default=1800, help='Readiness deadline in seconds')
    run(parser.parse_args())
