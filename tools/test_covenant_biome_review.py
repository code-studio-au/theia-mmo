"""Synthetic editor and layer fixture for the Covenant per-zone usage report."""
import csv
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

from covenant_biome_review import Regions, biome_review, role
from covenant_library import read, write


class BiomeReviewTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name)
        (self.out / 'map').mkdir()
        mask = Image.new('RGB', (3, 2))
        mask.putdata([(i, 9, 9) for i in [1, 10, 0] * 2])
        mask.save(self.out / 'map/regions.png')
        identity = list(range(32))
        bounds = [[100, 200], [124, 216]]
        chart = dict(terrain_identity=identity, bounds=bounds, north_positive_z=False, size=[3, 2],
                     names=[dict(id=1, name='A & B'), dict(id=10, name='Ridge')],
                     runs=[[1, 1], [10, 1], [0, 1]] * 2)
        self.terrain = dict(identity=identity, bounds=bounds, style=dict(biome='meadow'),
                            regions=dict(map=chart, biomes={'10': 'alpine'}))
        draft = [dict(asset='tree', position=[101, 0, 201]), dict(asset='cabin', position=[109, 0, 201])]
        zone = dict(origin=[108, 0, 208], imported_terrain=self.terrain, scenery=draft,
                    spawn_groups=[dict(id=99, model='theia.foe.dragon.12.boss', name='Bright <Ash>')])
        write(self.out / 'realm.zone.json', zone)
        population = dict(wildlife=[dict(kind='Hen', feet=[101, 0, 201])],
                          enemy_spawns=[dict(group=99, feet=[109, 0, 201])])
        write(self.out / 'playtest/population-export.json', dict(population_export=population))
        keys = ['tree', 'fern', 'cliff', 'cabin']
        layer = dict(schema=1, origin=zone['origin'], terrain_identity=identity, assets=keys,
                     instances=[[0, 1, 0, -7, 90, 1], [1, -7, 0, -7, 180, 1], [2, 8, 0, 0, 0, 1]],
                     trunks=[[0, 0, 0, 1, 4]])
        payload = json.dumps(layer).encode()
        digest = sha256(payload).hexdigest()
        self.layer = self.out / 'scenery' / (digest + '.layer.json')
        self.layer.parent.mkdir()
        self.layer.write_bytes(payload)
        ref = dict(file=self.layer.name, sha256=digest, bytes=len(payload))
        assets = [dict(id=k, file=k+'.glb', source=dict(archive_sha256='archive')) for k in keys + ['unused']]
        write(self.out / 'scenery/catalog.json', dict(assets=assets, regional_layer=ref))
        with (self.out / 'placements.csv').open('w', newline='', encoding='utf-8') as stream:
            fields = 'category name alias placed pack prefab archive archive_sha256 scenery_id catalogue_file'.split()
            writer = csv.writer(stream)
            writer.writerow(fields)
            for k in keys:
                stem = f'SM_Env_{k}_01' if k != 'cabin' else 'SM_Bld_Stone_Cabin_01'
                writer.writerow(['Props', k.title(), k, 2 if k == 'tree' else 1, 'Meadow Forest Pack',
                                 stem+'.prefab', 'POLYGON_NatureBiomes_MeadowForest.unitypackage',
                                 'archive', k, k+'.glb'])

    def test_coordinates_provenance_population_and_unassigned(self):
        data = biome_review(self.out)
        self.assertEqual((data['models'], data['placed'], data['unassigned']), (3, 4, 1))
        self.assertEqual(data['nature_biomes'], ['Meadow Forest Pack'])
        a, b = data['regions'].values()
        self.assertEqual((a['terrain'], b['terrain']), ('meadow', 'alpine'))
        self.assertEqual(a['roles']['Undergrowth'], dict(placed=1, models=1))
        self.assertEqual(b['roles']['Canopy'], dict(placed=1, models=1))
        self.assertEqual(b['categories']['Props'], dict(placed=2, models=2))
        self.assertEqual(a['population']['wildlife'], {'Hen': 1})
        self.assertEqual(b['population']['bosses'], ['Bright <Ash>'])
        with (self.out / 'biomes.csv').open(encoding='utf-8') as stream:
            rows = {(r['zone'], r['alias']): r for r in csv.DictReader(stream)}
        self.assertEqual(rows['Unassigned', 'cliff']['layer'], '1')
        self.assertEqual(rows['Ridge', 'tree']['draft'], '0')
        self.assertEqual(rows['A & B', 'tree']['draft'], '1')
        self.assertIn('Bright &lt;Ash&gt;', (self.out / 'biomes.html').read_text())
        self.assertEqual(read(self.out / 'biomes.json')['regions']['1']['models'], 2)

    def test_map_orientation_and_input_integrity(self):
        self.terrain['regions']['map']['north_positive_z'] = True
        reversed_map = Regions(self.terrain, self.out / 'map/regions.png')
        self.assertEqual(reversed_map.at(123, 215), 1)
        with self.assertRaisesRegex(ValueError, 'outside'):
            reversed_map.at(99, 215)
        self.layer.write_bytes(self.layer.read_bytes() + b' ')
        with self.assertRaisesRegex(ValueError, 'does not match'):
            biome_review(self.out)
        Image.new('RGB', (3, 2)).save(self.out / 'map/regions.png')
        with self.assertRaisesRegex(ValueError, 'pixels differ'):
            biome_review(self.out)

    def test_does_not_count_deadwood_and_buildings_as_canopy(self):
        for stem, expected in [('TreeStump', 'Deadwood'), ('Tree_House', 'Structures'), ('Pine', 'Canopy'),
                               ('TreePine', 'Canopy'), ('Rock_Cliff', 'Rock'), ('Moss_Lumps', 'Undergrowth')]:
            self.assertEqual(role(dict(prefab=f'SM_Env_{stem}_01.prefab', category='Props')), expected)


if __name__ == '__main__':
    unittest.main()
