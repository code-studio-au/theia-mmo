"""Synthetic process and failure-path tests. These do not measure Theia."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import benchmark_r17_startup as bench
from tools import prepare_covenant_server_release as stage

TOOLS = Path(__file__).resolve().parents[1]
FIXTURE = dict(THEIA_DATABASE_URL='postgres://127.0.0.1/test',
               THEIA_OIDC_ISSUER='http://127.0.0.1:8000/test', THEIA_OIDC_CLIENT_ID='fixture',
               THEIA_FIELD_ROUTES_SHA256='stale', THEIA_HOSTED_GAME_ADDRESS='forbidden')
INPUTS, ROUTES = bytes([1])*32, bytes([2])*32
POPULATION = sha256(b'theia-regional-population-v1\0' + ROUTES + INPUTS).digest()
WORLD = '03'*32

# A stub emits the real log protocol, uses an ephemeral HTTP listener and waits for SIGINT.
STUB = r'''#!/usr/bin/env python3
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, HTTPServer
import json, os, sys
from pathlib import Path

if sys.argv[1].startswith('--prepare'):
    assert not any(k.startswith('THEIA_') for k in os.environ)
    tag = 'v2' if sys.argv[1].endswith('-v2') else 'v3'
    data = f'theia-field-excursions-{tag}\0'.encode() + b'\1'*32 + b'\2'*32
    if tag == 'v3':
        data += sha256(Path(sys.argv[0]).read_bytes()).digest()
        data += (66726).to_bytes(4, 'little') + bytes(66726*24)
    data += bytes(8)
    (Path(sys.argv[2])/'field-routes.bin').write_bytes(data)
    print('verified_field_homes=66726')
    print('THEIA_FIELD_ROUTES_SHA256=' + sha256(data).hexdigest())
    sys.exit()

assert '--account-login' in sys.argv and '--population-config' in sys.argv
assert 'THEIA_HOSTED_GAME_ADDRESS' not in os.environ
cache = Path('field-routes.bin')
mode = 'none'
if cache.exists():
    data = cache.read_bytes()
    assert os.environ['THEIA_FIELD_ROUTES_SHA256'] == sha256(data).hexdigest()
    mode = data.split(b'\0')[0][-2:].decode()
else:
    assert 'THEIA_FIELD_ROUTES_SHA256' not in os.environ

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        assert self.path == '/ready'
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'theia-account-ready\n')

with HTTPServer(('127.0.0.1', 0), Handler) as listener:
    print('verified_field_homes=66726')
    print('server_release=0.1.0.19')
    if 'THEIA_STARTUP_DIR' in os.environ:
        assert mode == 'v3' and os.environ['THEIA_STARTUP_WORLD'] == '03'*32
        print('startup_verify_ms=5')
        for product in json.loads(os.environ['THEIA_STARTUP_PINS']):
            print(f'startup_cache {product} hits=3 misses=1 compute_us=4')
    print(f'population_prepared cache={mode} elapsed_ms=1 actors=67944')
    print('development_population count=67944 respawn_ms=1000')
    for i in range(606):
        print('guide_ready epoch=1 entity=' + str(i))
    report = json.loads(Path('population-export.json').read_bytes())['population_export']
    print('population_identity', json.dumps(dict(report['input_digest'], population=report['population_identity'])))
    details = ('zone_parse zone_ground zone_validate population_assets field_proposals '
               'navigation_tiles navigation_meshes navigation_links field_projection field_spacing field_patches')
    for i, name in enumerate(details.split()):
        print('startup_detail_us', name, 100-i)
    for i, name in enumerate('inputs navigation primary_escorts groups feet routes'.split()):
        print('population_load_ms', name, i)
    for i, name in enumerate('terrain_start terrain_collision world population_start population_loaded actors contacts_start contacts follow_start follow registries persistence_start persistence'.split()):
        print('startup_ms', name, i)
    try:
        print('account_game_ready', json.dumps(dict(server='0.1.0.19', world=[3]*32, account_address='http://127.0.0.1:' + str(listener.server_port))), flush=True)
        listener.serve_forever()
    except KeyboardInterrupt:
        print('account_persistence_summary {"failed":false}')
'''


@unittest.skipUnless(sys.platform.startswith('linux'), 'Linux process measurements')
class ProcessTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.binary = self.root / 'fake-server'
        self.binary.write_text(STUB)
        self.binary.chmod(0o700)
        self.dirs = {k: self.root / 'pair' / k for k in bench.MODES}
        self.dirs['none'] = self.root / 'shared'
        shared = self.dirs['none']
        gameplay = shared / 'world/gameplay'
        gameplay.mkdir(parents=True)
        (shared / 'world/world.manifest.json').write_text(json.dumps(
            dict(content_id='theia.zone.covenant-full', revision=17)))
        (shared / 'population.json').write_text('{}')
        report = dict(count=67944, input_digest=dict(inputs=list(INPUTS), routes=list(ROUTES)),
                      population_identity=list(POPULATION))
        (shared / 'population-export.json').write_text(json.dumps(dict(population_export=report)))
        with patch.object(sys, 'path', [str(TOOLS), *sys.path]):
            from theia_playtest_profile import CATALOGS
        manifest = {name: name + '.json' for name in CATALOGS.values()}
        for path in manifest.values():
            (gameplay / path).write_text('{}')
        (gameplay / 'gameplay.manifest.json').write_text(json.dumps(dict(schema=21, **manifest)))
        self.pins = dict(binary=stage.digest(self.binary), version='0.1.0.19', world=WORLD,
                         shared=stage.payload_digest(shared))
        records = stage.prepare_pair(shared, self.root / 'pair', self.binary, '0.1.0.19',
                                     expected_binary=self.pins['binary'])
        for meta in records:
            self.pins[meta['cache_format']] = meta['field_routes_sha256']

    def test_pair_is_not_published_if_second_control_disagrees(self):
        broken = self.root / 'inconsistent'
        broken.write_text(STUB.replace('66726*24', '66725*24'))
        broken.chmod(0o700)
        destination = self.root / 'rejected'
        with self.assertRaises(ValueError):
            stage.prepare_pair(self.dirs['none'], destination, broken, 'test',
                               expected_binary=stage.digest(broken))
        self.assertFalse(destination.exists())

    def test_staging_and_full_cli_matrix(self):
        out = self.root / 'results.jsonl'
        cmd = [sys.executable, '-B', str(TOOLS / 'benchmark_r17_startup.py'), *self.dirs.values(),
               '--server-binary', self.binary, '--server-version', '0.1.0.19', '--world', WORLD,
               '--server-sha256', self.pins['binary'], '--output', out, '--timeout', '8']
        for name in ('v2', 'v3', 'shared'):
            cmd += [f'--{name}-sha256', self.pins[name]]
        result = subprocess.run(cmd, capture_output=True, timeout=45, env={**os.environ, **FIXTURE})
        self.assertEqual(result.returncode, 0, result.stderr)
        records = [json.loads(row) for row in out.read_text().splitlines()]
        rows = [row for row in records if row['kind'] == 'sample']
        self.assertEqual([r['mode'] for r in rows], 'none v2 v3 v2 v3 none v3 none v2'.split())
        self.assertTrue(all(r['detail_us']['field_patches'] == 90 for r in rows))
        self.assertTrue(all(r['detail_median_us']['zone_parse'] == 100
                            for r in records if r['kind'] == 'summary'))
        self.assertTrue(all(r['ready_ms'] >= r['account_game_ready_ms'] > 0
                            and r['peak_rss_kib'] > 0 for r in rows))
        self.assertEqual(len([r for r in records if r['kind'] == 'summary']), 3)
        self.assertEqual(records[-1], dict(kind='complete', samples=9))
        self.assertNotIn('postgres://', out.read_text())
        prepared = self.root / 'prepared'
        prepared.mkdir()
        pins = {}
        for name in ('placement', 'travel', 'collision', 'catalogue', 'navigation'):
            product = prepared / (name + '.json')
            product.write_text(json.dumps(dict(schema=1, domain=name, binary=self.pins['binary'],
                                               rows={'a'*64: '[]'})))
            pins[name] = stage.digest(product)
        dest = self.root / 'extended.jsonl'
        cmd[cmd.index(out)] = dest
        cmd += ['--prepared', prepared, '--startup-pins', json.dumps(pins)]
        result = subprocess.run(cmd, capture_output=True, timeout=45, env={**os.environ, **FIXTURE})
        self.assertEqual(result.returncode, 0, result.stderr)
        records = [json.loads(line) for line in dest.read_text().splitlines()]
        warm = [r for r in records if r['kind'] == 'sample' and r['mode'] == 'prepared']
        self.assertEqual(len(warm), 3)
        self.assertEqual(warm[0]['domains']['travel']['hits'], 3)
        self.assertEqual(records[-1], dict(kind='complete', samples=12))
        from tools.stage_r17_candidate import stage as candidate
        previous = self.root / 'previous.json'
        realm = dict(client='0.1.0.18', server='old', launcher_min='0.1.23', protocol='p', content='r17')
        previous.write_text(json.dumps(realm))
        trusted = self.root / 'trusted.json'
        trusted.write_text(json.dumps(dict(self.pins, startup=pins, realm_sha256=stage.digest(previous))))
        directory = self.root / 'records'
        args = (previous, trusted, self.binary, self.dirs['none'], self.root / 'pair', prepared)
        candidate(directory, *args)
        self.assertEqual(json.loads((directory / 'realm-release.json').read_text()),
                         dict(realm, server='0.1.0.19'))
        previous.write_text('{}')
        with self.assertRaises(ValueError):
            candidate(self.root / 'rejected', *args)


    def test_external_pins_and_stale_metadata(self):
        for name in ('binary', 'v2', 'v3', 'shared', 'version'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                bench.verify(self.binary, self.dirs, {**self.pins, name: '00'*32})
        with self.assertRaises(ValueError):
            bench.verify(self.binary, self.dirs, {**self.pins, 'v3': self.pins['v2']})
        (self.dirs['v3'] / stage.METADATA).write_text('{}')
        with self.assertRaises(ValueError):
            bench.verify(self.binary, self.dirs, self.pins)

    def test_reject_changed_payload_and_missing_or_corrupt_pins(self):
        f = self.dirs['v2'] / 'population.json'
        f.write_text('[]')
        with self.assertRaises(ValueError):
            bench.verify(self.binary, self.dirs, self.pins)
        f.write_text('{}')
        cache = self.dirs['v3'] / stage.CACHE
        cache.write_bytes(cache.read_bytes() + b'bad')
        with self.assertRaises(ValueError):
            bench.verify(self.binary, self.dirs, self.pins)
        cache.unlink()
        with self.assertRaises(ValueError):
            bench.verify(self.binary, self.dirs, self.pins)

    def test_unreviewed_binary_never_executed(self):
        with patch.object(stage.subprocess, 'run') as run, self.assertRaises(ValueError):
            stage.prepare(self.dirs['none'], self.root / 'new', self.binary, 'test',
                          expected_binary='00'*32)
        run.assert_not_called()

    def test_incomplete_startup_fails(self):
        with patch.dict(os.environ, FIXTURE), self.assertRaises(RuntimeError):
            bench.sample(Path('/bin/false'), self.dirs['none'], [], 'none',
                         {**self.pins, 'binary': stage.digest(Path('/bin/false'))}, {}, 5)

    def test_no_ready_timeout(self):
        with subprocess.Popen(['sleep', '10'], stdout=subprocess.PIPE) as child:
            try:
                with self.assertRaises(TimeoutError):
                    bench.wait_ready(child, bench.time.monotonic(), 0.05)
            finally:
                child.kill()


class EvidenceTests(unittest.TestCase):
    def test_exact_counts_mode_and_identities_required(self):
        proof = dict(inputs=INPUTS.hex(), routes=ROUTES.hex(), population=POPULATION.hex())
        log = ('verified_field_homes=66726\npopulation_prepared cache=v3 elapsed_ms=7 actors=67944\n'
               'development_population count=67944 respawn_ms=500\n' + 'guide_ready a\n'*606
               + 'population_identity ' + json.dumps(proof) + '\naccount_game_ready '
               + json.dumps(dict(world=WORLD)) + '\n'
               + ''.join(f'startup_detail_us {k} {i}\n' for i, k in enumerate(bench.DETAILS))
               + ''.join(f'population_load_ms {k} {i}\n' for i, k in enumerate(
                   'inputs navigation primary_escorts groups feet routes'.split()))
               + ''.join(f'startup_ms {k} {i}\n' for i, k in enumerate(bench.PHASES)))
        self.assertEqual(bench.check_log(log, 'v3', proof, WORLD)['population_ms'], 7)
        for old in ('66726', 'actors=67944', 'count=67944', 'v3', 'guide_ready',
                    *proof.values(), WORLD, 'follow_start', *bench.DETAILS):
            with self.subTest(old=old), self.assertRaises(ValueError):
                bench.check_log(log.replace(old, '0', 1), 'v3', proof, WORLD)
        with self.assertRaises(ValueError):
            bench.check_log(log + 'startup_detail_us field_patches 0\n', 'v3', proof, WORLD)
        with self.assertRaises(ValueError):
            bench.check_log(log + 'verified_field_homes=66726\n', 'v3', proof, WORLD)


if __name__ == '__main__':
    unittest.main()
