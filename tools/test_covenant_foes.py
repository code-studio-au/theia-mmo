"""Run with the isolated Synty Python SDK. Envelope tests need no licensed archives."""
import json
from pathlib import Path
import struct
import tempfile
import unittest

from covenant_foes import CREATURES, FAUNA, NAMES, OUT, PEOPLE, WILDLIFE, creature_names
from covenant_foes_bake import ACTING, PROPS
from covenant_foes_fauna import MODELS
from covenant_foes_portraits import PORTRAITS
from covenant_foes_verify import envelope, verify_all


class Foes(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / 'test.glb'

    def model(self, **overrides):
        doc = dict(asset=dict(version='2.0'), scene=0, scenes=[{}], meshes=[{}], materials=[{}],
                   images=[{}], skins=[{}], buffers=[dict(byteLength=4)],
                   animations=[dict(name=name) for name in NAMES])
        doc.update(overrides)
        data = json.dumps(doc).encode()
        data += b' ' * (-len(data) % 4)
        header = struct.pack('<4sIII4s', b'glTF', 2, 32 + len(data), len(data), b'JSON')
        self.path.write_bytes(header + data + struct.pack('<I4sI', 4, b'BIN\0', 0))
        return self.path

    def test_distinct_key_and_portrait_for_every_rig(self):
        keys = [*CREATURES, *PEOPLE, *WILDLIFE]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(set(keys), set(PORTRAITS))
        self.assertEqual(set(MODELS), set(WILDLIFE))
        self.assertEqual(set(ACTING), set(PEOPLE))
        self.assertLessEqual(set(PROPS), set(PEOPLE))
        for species in CREATURES:
            self.assertEqual(len(creature_names(species)[2]), len(NAMES))

    def test_rejects_nonlocal_or_ambiguous_resources(self):
        envelope(self.model(), NAMES)
        for overrides in (dict(images=[dict(uri='external.png')]),
                          dict(buffers=[dict(byteLength=4, uri='bad.bin')]),
                          dict(skins=[{}, {}]), dict(materials=[]), dict(scene=1)):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                envelope(self.model(**overrides), NAMES)

    def test_clip_and_size_contract(self):
        with self.assertRaises(ValueError):
            envelope(self.model(), NAMES[:3])
        with self.assertRaises(ValueError):
            envelope(self.model(animations=[dict(name='Idle')] * 6), NAMES)
        with self.assertRaises(ValueError):
            envelope(self.model(pad='x' * (2 * 1024 * 1024)), NAMES)

    @unittest.skipUnless((OUT / 'goblin.glb').is_file() and (FAUNA / 'deer.glb').is_file(),
                         'Local Covenant rigs have not been built')
    def test_local_skinning_and_portraits(self):
        reports = verify_all()
        self.assertEqual(len(reports), len(PEOPLE) + len(CREATURES) + len(WILDLIFE))


if __name__ == '__main__':
    unittest.main()
