"""Exercise runner publication and independent product invalidation without game data."""
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import prepare_startup as startup
from tools import prepare_covenant_server_release as release


class StartupProducts(unittest.TestCase):
    def test_runner_and_selective_invalidation(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            shared = root / 'shared'
            shared.mkdir()
            exe = root / 'server'
            exe.write_bytes(b'fixture')
            binary = release.digest(exe)

            def run(cmd, **kwargs):
                self.assertEqual(cmd[1], '--prepare-startup')
                self.assertFalse(any(k.startswith('THEIA_') for k in kwargs['env']))
                out = Path(cmd[2])
                out.mkdir()
                pins = {}
                for key in startup.DOMAINS:
                    path = out / (key + '.json')
                    path.write_text(json.dumps(dict(domain=key, binary=binary, schema=1,
                                                    rows={'00'*32: '[]'})))
                    pins[key] = release.digest(path)
                receipt = (f'server_release={startup.VERSION}\nTHEIA_STARTUP_PINS={json.dumps(pins)}\n'
                           f'startup_prepared world={list(range(32))}\n')
                return subprocess.CompletedProcess(cmd, 0, receipt, '')

            out = root / 'products'
            with patch.object(subprocess, 'run', side_effect=run):
                receipt = startup.prepare(shared, out, exe, binary, release.payload_digest(shared), [])
            self.assertEqual(len(receipt['pins']), 5)
            with self.assertRaises(ValueError):
                startup.verify(out, receipt['pins'], 'ff'*32)
            (out / 'travel.json').write_text('{}')
            with self.assertRaises(ValueError):
                startup.verify(out, receipt['pins'], binary)
            startup.verify(out, {'placement': receipt['pins']['placement']}, binary)
            with self.assertRaises(FileExistsError):
                startup.prepare(shared, out, exe, binary, release.payload_digest(shared), [])
