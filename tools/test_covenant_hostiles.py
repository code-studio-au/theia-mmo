"""Run with build/asset-tools/bin/python after tools/covenant_hostiles.py."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from covenant_foes import NAMES, PEOPLE
from covenant_hostiles import ART, CAST, PREVIEW, human_enemy_appearance, outfit, read, stage, takes


class Hostiles(unittest.TestCase):
    def test_only_living_humans_and_elves_keep_the_enemy_animation_contract(self):
        self.assertEqual(set(CAST), {'pirate', 'pirate_captain', 'witch', 'dark_elf'})
        self.assertLess(set(CAST), set(PEOPLE))
        for species in CAST:
            for female in (True, False):
                motions = takes(species, female)
                self.assertEqual(tuple(motions), NAMES)
                self.assertEqual(len(set(motions.values())), len(NAMES))
                self.assertTrue(all(key.startswith('A_MOD_') for key in motions.values()))
                self.assertIn('Femn' if female else 'Masc', motions['Run'])

    def test_staging_keeps_source_hardlinks_and_unrelated_foes(self):
        def bake(args, check):
            self.assertTrue(check)
            for species in CAST:
                for suffix in ('.glb', '.png'):
                    (Path(args[-1]) / (species + suffix)).write_bytes(b'sidekick')
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            source = folder / 'original'
            source.write_bytes(b'polygon')
            for name in ('pirate.glb', 'werewolf.glb'):
                (folder / name).hardlink_to(source)
            with patch('covenant_hostiles.run', side_effect=bake):
                stage(folder)
            self.assertEqual((folder/'pirate.glb').read_bytes(), b'sidekick')
            self.assertEqual((folder/'werewolf.glb').read_bytes(), b'polygon')
            self.assertEqual(source.read_bytes(), b'polygon')

    @unittest.skipUnless((ART/'catalogue.json').is_file(), 'Requires the local Sidekick wardrobe')
    def test_cast_has_distinct_costumes_and_palettes(self):
        catalogue = read(ART/'catalogue.json')
        tops, dyes = set(), set()
        for species, (variant, *_) in CAST.items():
            look = human_enemy_appearance(species, variant)
            pieces, palette, morphs = outfit(catalogue, look)
            pieces = {part['slot']: part for part in pieces}
            self.assertTrue(set(range(10, 22)) <= pieces.keys())
            self.assertEqual(morphs['masculineFeminine'], float(look['female']))
            self.assertEqual(38 in pieces, look['female'])
            self.assertEqual(22 in pieces, species == 'pirate_captain')
            self.assertFalse(22 in pieces and 2 in pieces)
            self.assertEqual(len(palette), 4096)
            tops.add(pieces[10]['name'])
            dyes.add(palette)
        self.assertEqual(len(tops), len(CAST))
        self.assertEqual(len(dyes), len(CAST))

    @unittest.skipUnless((PREVIEW/'pirate.glb').is_file(), 'Requires local Sidekick hostile preview')
    def test_compact_skinned_draw_and_visible_motion_in_all_six_clips(self):
        from PIL import Image
        from covenant_foes_verify import envelope, validate
        for species, (variant, *_) in CAST.items():
            path = PREVIEW / (species + '.glb')
            report = validate(path, NAMES)
            self.assertLess(report['joints'], 80)
            self.assertLess(report['triangles'], 20000)
            doc, _ = envelope(path, NAMES)
            self.assertEqual(len(doc['meshes'][0]['primitives']), 1)
            extra = doc['asset']['extras']
            self.assertEqual(extra['source'], 'Synty Sidekick')
            self.assertEqual(extra['species'], species)
            self.assertEqual(extra['clips'], takes(species, human_enemy_appearance(species, variant)['female']))
            self.assertIn('prop_r', {node['name'] for node in doc['nodes']})
            with Image.open(path.with_suffix('.png')) as image:
                self.assertEqual(image.size, (192, 192))
                self.assertEqual(image.getchannel('A').getextrema(), (0, 255))


if __name__ == '__main__':
    unittest.main()
