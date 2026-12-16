"""Portable player export checks using a synthetic player catalogue."""
import hashlib
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest

from covenant_player_assets import check_metadata, check_model, copy_asset, player_catalogue


def model(**extra):
    data = json.dumps(dict(scenes=[{}], **extra)).encode()
    data += b' ' * (-len(data) % 4)
    return struct.pack('<4sIII4s', b'glTF', 2, len(data)+20, len(data), b'JSON') + data


class PlayerAssets(unittest.TestCase):
    def test_menu_and_fixed_parts_survive_but_editor_data_does_not(self):
        def part(name, slot, **extra):
            return dict(name=name, slot=slot, glb=name+'.glb', packs=[0],
                        source_sha256='private', colour_ids=[], **extra)
        parts = dict(head=part('head', 1), hair=part('hair', 2), sleeve=part(
            'sleeve', 11, mesh_with_part={'hair': 'short.glb', 'hat': 'hat-sleeve.glb'}),
            base=part('SK_HUMN_BASE_01_TORSO', 10), wrap=part('SK_HUMN_BASE_01_WRAP', 38),
            hat=part('hat', 22), costume=part('other', 11))
        source = dict(schema=1, sidekick_only=True, base_palette=[0]*4096, parts=parts,
                      races=[dict(id='human', preset='human')],
                      presets=[dict(id='human', pack=0, parts={'1': 'head', '22': 'hat'})])
        wire = dict(races=[dict(id='human', preset='human', parts=0)],
                    parts=[{'2': ['hair'], '11': ['sleeve']}])
        defaults = dict(human=dict(parts={'2': None}))
        cat = player_catalogue(source, wire, defaults)
        self.assertEqual(set(cat['parts']), {'head', 'hair', 'sleeve', 'base', 'wrap'})
        self.assertEqual(cat['presets'][0]['parts'], {'1': 'head'})
        self.assertEqual(cat['parts']['sleeve']['mesh_with_part'], {'hair': 'short.glb'})
        self.assertNotIn('private', json.dumps(cat))
        wire['parts'][0]['2'] = ['head']
        with self.assertRaisesRegex(ValueError, 'Invalid Sidekick slot'):
            player_catalogue(source, wire, defaults)

    def test_copy_only_approved_stock_links_and_check_hash(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp).resolve()
            source, stock, out = directory/'art', directory/'parts', directory/'export'
            (source/'stock').mkdir(parents=True)
            stock.mkdir()
            glb = stock/'player.glb'
            glb.write_bytes(model())
            link = source/'stock/player.glb'
            link.symlink_to(glb)
            digest = hashlib.sha256(glb.read_bytes()).hexdigest()
            with self.assertRaisesRegex(ValueError, 'outside'):
                copy_asset(source, out, 'stock/player.glb', digest)
            with self.assertRaisesRegex(ValueError, 'differs'):
                copy_asset(source, out, 'stock/player.glb', '0'*64, stock)
            copy_asset(source, out, 'stock/player.glb', digest, stock)
            exported = out/'stock/player.glb'
            self.assertFalse(exported.is_symlink())
            self.assertEqual(exported.read_bytes(), glb.read_bytes())

    def test_unusable_or_external_models_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'self-contained'):
            check_model(model(buffers=[dict(uri='external.bin')]), 'stock/other.glb')
        with self.assertRaisesRegex(ValueError, 'Missing Sidekick animation'):
            check_model(model(animations=[dict(name='Idle')]), 'races/human/player-motion.glb')
        for path in ('/home/developer/assets', '../outside', 'build/assets', 'C:/Users/player'):
            with self.assertRaisesRegex(ValueError, 'local path'):
                check_metadata(json.dumps({'private': path}).encode())
