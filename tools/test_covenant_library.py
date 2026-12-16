"""Contract tests for the local Covenant asset inventory and legacy Village conversions."""
import io
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory
import unittest

from covenant_library import alias, correct_atlas, inspect_source, read


class LibraryTests(unittest.TestCase):
    def test_same_stem_in_different_packs_and_curated_ids(self):
        def name(pack):
            return alias(dict(id='synty.pack.test', source=dict(
                pack=f'Biomes/{pack} Pack/source.unitypackage',
                prefab='Assets/Synty/Props/SM_Prop_Barrel_01.prefab')))

        self.assertEqual(name('Fantasy Village'), 'village/SM_Prop_Barrel_01')
        self.assertEqual(name('Elven Realm'), 'elven/SM_Prop_Barrel_01')
        self.assertEqual(alias(dict(id='synty.kingdom.hut-01')), 'kingdom.hut-01')

    def test_only_confirmed_opaque_atlas_replaces_an_earlier_matching_pass(self):
        def material(name, mode):
            return dict(name=name, alphaMode=mode, alphaCutoff=0.5,
                        pbrMetallicRoughness=dict(baseColorFactor=[1, 1, 1, 0]))

        def part(index, mat):
            return dict(indices=index, attributes={'POSITION': 0}, material=mat)

        atlas = material('Atlas-layer-4', 'MASK')
        glass = material('Window-1', 'BLEND')
        fringe = material('Thatch-1', 'MASK')
        doc = dict(materials=[atlas, glass, fringe], meshes=[dict(
            primitives=[part(1, 1), part(1, 0), part(2, 2), part(3, 1)])])
        self.assertFalse(correct_atlas(doc, {'Unrelated'}))
        self.assertTrue(correct_atlas(doc, {'Atlas'}))
        self.assertEqual(atlas['alphaMode'], 'OPAQUE')
        self.assertNotIn('alphaCutoff', atlas)
        self.assertEqual(atlas['pbrMetallicRoughness']['baseColorFactor'][3], 1)
        self.assertEqual(fringe, material('Thatch-1', 'MASK'))
        self.assertEqual(glass, material('Window-1', 'BLEND'))
        self.assertEqual(doc['meshes'][0]['primitives'], [part(1, 0), part(2, 2), part(3, 1)])
        self.assertFalse(correct_atlas(doc, {'Atlas'}))

    def test_package_inventory_is_content_addressed_and_rejects_unsafe_paths(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            archive = root / 'example.unitypackage'

            def inspect_asset(path):
                with tarfile.open(archive, 'w:gz') as package:
                    for kind, data in [('pathname', path.encode()), ('asset', b'payload')]:
                        member = tarfile.TarInfo('a' * 32 + '/' + kind)
                        member.size = len(data)
                        package.addfile(member, io.BytesIO(data))
                return inspect_source((archive, root, root))

            safe = 'Assets/Pack/Prefabs/Props/SM_Barrel.prefab'
            report = inspect_asset(safe)
            self.assertEqual(report['files'], 1)
            self.assertEqual(report['scenery'], 1)
            self.assertEqual(report, inspect_source((archive, root, root)))
            self.assertIn('error', inspect_asset('Assets/../outside.prefab'))
            self.assertEqual(read(root / 'packages' / (report['sha256'] + '.json'))[safe]['bytes'], 7)


if __name__ == '__main__':
    unittest.main()
