"""Offline orchestration tests; real preparation is qualified with R17."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools.prepare_covenant_server_release import MAGIC, header, prepare


class ServerPreparationTests(unittest.TestCase):
    def test_stages_separate_release_and_records_verified_pin(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            shared = root / 'shared'
            shared.mkdir()
            (shared / 'population.json').write_text('{}')
            binary = root / 'server'
            binary.write_bytes(b'compiled server')
            expected_binary = sha256(binary.read_bytes()).hexdigest()
            destination = root / 'release'
            artifact = (MAGIC['v3'] + bytes(64) + bytes.fromhex(expected_binary)
                        + (2).to_bytes(4, 'little') + bytes(48 + 8))
            sample = root / 'sample'
            sample.write_bytes(artifact)
            with self.assertRaisesRegex(ValueError, 'executable'):
                header(sample, 'v3', '00' * 32, 2)
            with self.assertRaisesRegex(ValueError, 'count'):
                header(sample, 'v3', expected_binary, 1)
            sample.write_bytes(artifact[:-1])
            with self.assertRaisesRegex(ValueError, 'Truncated'):
                header(sample, 'v3', expected_binary, 2)
            expected = sha256(artifact).hexdigest()

            def run(args, **kwargs):
                self.assertEqual(args[:2], [str(binary.resolve()), '--prepare-field-routes'])
                (Path(args[2]) / 'field-routes.bin').write_bytes(artifact)
                return subprocess.CompletedProcess(
                    args, 0, f'verified_field_homes=2\nTHEIA_FIELD_ROUTES_SHA256={expected}\n', '',
                )

            with patch('tools.prepare_covenant_server_release.subprocess.run', side_effect=run):
                result = prepare(shared, destination, binary, '0.1.0.19', expected_binary=expected_binary)
                with self.assertRaises(FileExistsError):
                    prepare(shared, destination, binary, '0.1.0.19', expected_binary=expected_binary)

            self.assertFalse((shared / 'field-routes.bin').exists())
            self.assertEqual((destination / 'field-routes.bin').read_bytes(), artifact)
            self.assertEqual(result['field_routes_sha256'], expected)
            self.assertEqual(result['server_binary_sha256'], sha256(binary.read_bytes()).hexdigest())
            self.assertEqual(json.loads((destination / 'server-preparation.json').read_text()), result)

    def test_wrong_digest_never_publishes_destination(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            shared = root / 'shared'
            shared.mkdir()
            binary = root / 'server'
            binary.write_bytes(b'compiled server')
            expected_binary = sha256(binary.read_bytes()).hexdigest()
            destination = root / 'release'

            def run(args, **kwargs):
                (Path(args[2]) / 'field-routes.bin').write_bytes(MAGIC['v3'] + bytes(72))
                return subprocess.CompletedProcess(
                    args, 0, 'verified_field_homes=1\nTHEIA_FIELD_ROUTES_SHA256=' + '0' * 64 + '\n', '',
                )

            with patch('tools.prepare_covenant_server_release.subprocess.run', side_effect=run):
                with self.assertRaises(ValueError):
                    prepare(shared, destination, binary, '0.1.0.19', expected_binary=expected_binary)
            self.assertFalse(destination.exists())


if __name__ == '__main__':
    unittest.main()
