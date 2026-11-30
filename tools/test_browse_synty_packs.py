import io
from pathlib import Path
import struct
import tarfile
import tempfile
import unittest

from browse_synty_packs import index, index_path, shared_index, write_json


class SyntyPackIndexTests(unittest.TestCase):
    def test_indexes_prefab_variants_and_source_thumbnails_without_model_conversion(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / 'Pack.unitypackage'
            cache = root / 'cache'
            mesh = 'a' * 32
            table = 'b' * 32
            character = 'c' * 32
            misplaced_character = 'f' * 32
            variant = 'd' * 32
            shared = 'e' * 32
            shared_path = 'Assets/Synty/PolygonGeneric/Prefabs/Props/SM_Gen_Prop_Aircon_01.prefab'
            png_header = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR' + struct.pack('>II', 128, 128) + b'\0' * 9

            def write_package(suffix, themed=True):
                def add(tar, path, payload):
                    entry = tarfile.TarInfo(path)
                    entry.size = len(payload)
                    tar.addfile(entry, io.BytesIO(payload))

                with tarfile.open(archive, 'w:gz') as tar:
                    entries = (
                        (mesh, 'Models/SM_Table.fbx', b''),
                        (table, 'Prefabs/Props/SM_Table.prefab', png_header),
                        (variant, f'Prefabs/Props/SM_Table_{suffix}.prefab', b'invalid thumbnail'),
                        (character, 'Prefabs/Characters/SM_Character.prefab', png_header),
                        (misplaced_character, 'Prefabs/SM_Chr_Guard.prefab', png_header),
                    ) if themed else ()
                    for guid, name, preview in entries:
                        add(tar, f'{guid}/pathname', f'Assets/Pack/{name}'.encode())
                        add(tar, f'{guid}/asset', b'source')
                        add(tar, f'{guid}/preview.png', preview)
                    add(tar, f'{shared}/pathname', shared_path.encode())
                    add(tar, f'{shared}/asset', b'shared source')
                    add(tar, f'{shared}/preview.png', png_header)

            write_package('Variant')
            first = index(archive, cache)
            self.assertEqual([(item['name'], item['thumbnail']) for item in first['items']],
                             [('Table', True), ('Table Variant', False)])
            self.assertEqual(index(archive, cache), first)
            self.assertIn(shared_path, first['inventory'])
            shared_card, = shared_index(root, cache)
            self.assertEqual(shared_card['guid'], shared)
            self.assertTrue(shared_card['thumbnail'])
            write_json(index_path(archive, cache), dict(first, schema=1, items=[shared_card]))
            self.assertEqual(index(archive, cache), first)
            self.assertFalse((cache / 'converted').exists())
            self.assertEqual((cache / 'thumbnails' / first['archive_hash'] / f'{table}.png').read_bytes(), png_header)
            write_package('Updated')
            second = index(archive, cache)
            self.assertNotEqual(second['archive_hash'], first['archive_hash'])
            self.assertEqual(second['items'][1]['name'], 'Table Updated')
            copy = root / 'Other.unitypackage'
            copy.write_bytes(archive.read_bytes())
            index(copy, cache)
            self.assertEqual([card['guid'] for card in shared_index(root, cache)], [shared])
            write_package('Shared', themed=False)
            self.assertEqual([card['guid'] for card in index(archive, cache)['items']], [shared])


if __name__ == '__main__':
    unittest.main()
