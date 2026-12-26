"""Geometry contracts plus cross-file checks on the private full realm build."""
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from covenant_continent import (ARCHIVE, BOUNDS, CAMPAIGN, CAPITALS, CODES, Continent, FULL,
                                GENTLE, ORIGIN, PORT, SITES, links, mask_runs, radius, source,
                                translated)
from covenant_wardrobe import WIRE
from covenant_encounters import admitted_field
from covenant_library import read
from play_covenant import CAPITAL_RACES, FULL_REALM, inputs
from prepare_covenant_continent import CONVERSATIONS, arrival_points, harbour, roads, share_arrival_assets


CITIES = {'valecrown': 'H3', 'tidehold': 'S1', 'kar-durn': 'D3',
          'drom-kar': 'K3', 'sylvaren': 'A3'}


class Geography(unittest.TestCase):
    def test_only_identical_runtime_assets_are_shared(self):
        with TemporaryDirectory() as tmp:
            realm = Path(tmp)
            start = realm/'starts'/'a'
            for folder in (realm,start):
                for name in ('world/terrain.glb','world/authoring.zone.json','navigation/tile.json'):
                    file = folder/'playtest'/name
                    file.parent.mkdir(parents=True, exist_ok=True)
                    file.write_bytes(b'tile')
            (start/'playtest/navigation/tile.json').write_bytes(b'edit')
            share_arrival_assets(realm,start)
            share_arrival_assets(realm,start)
            def shared(name):
                return (realm/'playtest'/name).samefile(start/'playtest'/name)
            self.assertTrue(shared('world/terrain.glb'))
            self.assertFalse(shared('world/authoring.zone.json'))
            self.assertFalse(shared('navigation/tile.json'))

    def test_map_encodes_across_rows_in_order(self):
        ids = np.array([[0, 0, 1], [1, 13, 20]], dtype=np.uint8)
        self.assertEqual(mask_runs(ids), [[0, 2], [1, 2], [13, 1], [20, 1]])

    def test_editor_splits_long_roads_without_losing_the_shared_vertex(self):
        class Flat:
            @staticmethod
            def feet(x, z):
                return [x, 0, z]

        zone = {'paths': []}
        roads(zone, Flat(), 'Crossing', [(0, 0), (15_000, 0)], 7)
        a, b = zone['paths']
        self.assertEqual(a['points'][-1], b['points'][0])
        self.assertEqual(b['points'][-1], [15000, 0, 0])
        self.assertEqual(len(a['points']), 64)
        self.assertNotEqual(a['id'], b['id'])
        self.assertEqual(len({route[0] for route in links()}), 21)

    def test_invalid_arrivals_never_escape_the_build(self):
        with self.assertRaises(ValueError):
            inputs(FULL_REALM, '1280x800', '../../other-world')


@unittest.skipUnless((FULL_REALM/'districts.json').is_file(), 'requires the continental draft')
class Draft(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g = Continent(FULL_REALM/'terrain')
        cls.z = read(FULL_REALM/'realm.zone.json')
        cls.chart = read(FULL_REALM/'map/overview.json')

    @unittest.skipUnless(ARCHIVE.is_file() and GENTLE.is_file(), 'requires the original terrain')
    def test_contour_and_regions_outside_the_harbour(self):
        ids, land, _ = source(ARCHIVE, GENTLE)
        idx = np.rint((np.arange(2000)*8+4)/3.90625).astype(int)
        from covenant_ashen_reach import REGION, peninsula
        reach = peninsula(ARCHIVE)
        self.assertTrue(np.array_equal(self.g.mask == REGION, reach[idx[:,None],idx]))
        original = np.where(self.g.mask == REGION, 0, self.g.mask)
        rows, cols = np.nonzero(ids[idx[:, None],idx] != original)
        self.assertLess(len(rows), 1600)
        self.assertTrue(np.all(np.abs(rows*8 - PORT[1]) <= 352))
        self.assertTrue(np.all(np.abs(cols*8 - PORT[0]) <= 544))
        # The coast and islands must still be surrounded by water even where
        # a transplanted tile crossed the old crop boundary.
        idx = np.rint(np.arange(8001)*2/3.90625).astype(int)
        for off in range(0, 8001, 128):
            block = slice(off, off+128)
            wet = ~land[idx[block, None],idx]
            outside = ((np.abs(np.arange(8001)*2-PORT[0]) > 700) |
                       (np.abs(np.arange(8001)[block, None]*2-PORT[1]) > 500))
            self.assertFalse(self.g.samples[block][outside & wet].any())

    def test_atlas_has_one_major_destination_in_each_region(self):
        terrain = self.z['imported_terrain']
        self.assertEqual(self.z['origin'], ORIGIN)
        self.assertEqual(self.chart['bounds'], BOUNDS)
        self.assertEqual(self.chart['terrain_identity'], terrain['identity'])
        names = terrain['regions']['map']['names']
        self.assertEqual(self.chart['regions'], [*names[:-1], dict(names[-1], alliance='dominion')])
        restricted = [mark for mark in self.chart['landmarks'] if 'alliance' in mark]
        self.assertEqual({mark['name'] for mark in restricted},
                         {'Ashen Reach', 'Ashen Landing', 'Ore lift', 'Ancient quarry',
                          'Eastern lookout', 'Covenant garrison'})
        self.assertTrue(all(mark['alliance']=='dominion' for mark in restricted))
        image = (FULL_REALM/'map/local.png').read_bytes()
        self.assertEqual(list(hashlib.sha256(image).digest()), self.chart['local_chart_sha256'])
        majors = [m['xz'] for m in self.chart['landmarks'] if m['major']]
        self.assertCountEqual([int(self.g.mask[int(z/8),int(x/8)]) for x,z in majors],
                              range(1, len(CODES)+2))
        for key,code in CITIES.items():
            x,z = arrival_points()[key]
            self.assertEqual(int(self.g.mask[z//8,x//8]), CODES.index(code)+1)

    def test_five_city_arrivals_and_their_sidekick_identities(self):
        for key in CITIES:
            settings = inputs(FULL_REALM, '1280x800', key)
            self.assertEqual(WIRE['races'][settings.appearance['race']]['id'],
                             CAPITAL_RACES.get(key, 'human'))
        self.assertEqual(inputs(FULL_REALM, '1280x800', 'sylvaren', 'human').appearance,
                         inputs(FULL_REALM, '1280x800').appearance)
        for code in CAPITALS:
            x,z = SITES[code]
            span = radius(code)
            pad = self.g.samples[(z-span)//2:(z+span)//2+1, (x-span)//2:(x+span)//2+1]
            east,south = np.ogrid[-span:span+1:2,-span:span+1:2]
            self.assertEqual(np.ptp(pad[np.hypot(east,south)<=span]), 0, code)
        walks = dict(read(FULL_REALM/'walks.json'))
        deck = walks['High Leaf Walk']
        self.assertAlmostEqual(deck[2][1]-deck[0][1], 6.4)
        self.assertEqual(deck[0][1], deck[-1][1])

    def test_every_speaker_has_an_authored_wardrobe_and_valid_local_conversation(self):
        speakers = {m['definition']:m for m in self.z['markers'] if m['kind']=='npc'}
        dialogue = {p['npc']:p for p in read(FULL_REALM/'gameplay/dialogue.json')['contacts']}
        self.assertEqual(speakers.keys(), dialogue.keys())
        self.assertGreaterEqual(len(speakers), 437)
        for key, m in speakers.items():
            self.assertEqual(m['npc']['appearance']['schema'], 4, key)
        for key in CONVERSATIONS:
            npc = 'theia.people.'+key
            # The ordinary local conversation stays available when a speaker
            # also has conditional dialogue for one or more homeland quests.
            greeting, response = dialogue[npc]['nodes'][:2]
            self.assertNotIn('requires_objective', greeting['choices'][0])
            self.assertEqual(greeting['choices'][0]['next'], response['id'])
        for key, code in CITIES.items():
            prefix = 'theia.people.'+code.lower()+'-'
            looks = [m['npc']['appearance'] for k,m in speakers.items() if k.startswith(prefix)]
            self.assertGreaterEqual(len(looks), 25)
            self.assertGreaterEqual(len({a['colours'][0] & 15 for a in looks}), 5)
            self.assertGreaterEqual(len({a['parts'][0] for a in looks}), 5)
            if code in CAPITALS:
                self.assertEqual({WIRE['races'][a['race']]['id'] for a in looks}, {CAPITAL_RACES[key]})

    def test_campaign_locations_and_entire_loot_catalogue_move_together(self):
        story = read(CAMPAIGN/'realm.zone.json')
        self.assertEqual(self.z['spawn'][::2], list(translated(story['spawn'][::2])))
        old = {g['id'] for g in story['spawn_groups']}
        additions = {int(g) for g in read(FULL_REALM/'homeland-sites.json')['encounters']}
        self.assertFalse(old & additions)
        self.assertEqual(old | additions, {g['id'] for g in self.z['spawn_groups']})
        new = FULL_REALM/'gameplay'
        def catalogue(path):
            return {q['id'] for q in read(path/'quest.json')['quests']}
        self.assertLess(catalogue(CAMPAIGN/'gameplay'), catalogue(new))
        self.assertEqual(len(catalogue(new)), 194)
        def pickups(path):
            return {r['id']:r['ground']['position'] for r in read(path/'rewards.json')['rewards']
                    if r.get('ground')}
        before, after = pickups(CAMPAIGN/'gameplay'), pickups(new)
        self.assertLess(before.keys(), after.keys())
        self.assertEqual(len(after), 27)
        for key, point in before.items():
            if key.startswith(('theia.quest.aelari.', 'theia.quest.dwarven.')):
                self.assertEqual(after[key], self.g.feet(*after[key][::2]))
            else:
                self.assertEqual(after[key], self.g.feet(*translated(point[::2])))
        for name in ('amabel','corven','delegates'):
            m, = [m for m in self.z['markers'] if m.get('definition')=='theia.people.'+name]
            self.assertEqual(m['position'][::2], list(harbour('office' if name=='amabel' else name)))
        area, = [a for a in read(new/'quest_areas.json')['areas'] if a['id'].endswith('.quay')]
        self.assertEqual(tuple((a+b)/2 for a,b in zip(area['min'][::2],area['max'][::2])),
                         harbour('quay'))


@unittest.skipUnless((FULL_REALM/'playtest/population.json').is_file(), 'requires final export')
class Publication(unittest.TestCase):
    def test_existing_regions_and_expedition_have_their_planned_population(self):
        from covenant_zone_review import review
        report = review(FULL_REALM)
        zones = report['zones']
        self.assertEqual(list(zones),[*CODES, "AR"])
        self.assertEqual(report['empty_chunks'], [])
        self.assertEqual(zones["AR"]["contacts"], 22)
        self.assertEqual(zones["AR"]["quest_starts"], 2)
        self.assertGreater(zones["AR"]["trees"], 500)
        for code in CODES:
            row = zones[code]
            for kind in ('contacts','scenery','cliffs','enemies','wildlife','quest_starts','road_m'):
                self.assertGreater(row[kind],0,(code,kind))
            self.assertGreater(row['trees'],500,code)
            self.assertLess(row['furthest_road_sample_m'],500,code)
        # Count by the origin of each instance. Large structures and harbour
        # scenery may project beyond the coloured regions on the map.
        all_rows = [report['outside'], *zones.values()]
        self.assertEqual(sum(row.get('contacts',0) for row in all_rows),606)
        self.assertEqual(sum(row['quest_starts'] for row in zones.values()),194)
        coverage = report['objectives_by_start']
        self.assertFalse(coverage['outside'])
        self.assertEqual(sum(row['follow_npc'] for row in coverage.values()),5)
        self.assertTrue(all(len(coverage[code]) >= 2 for code in CODES))
        export = read(FULL_REALM/'playtest/population-export.json')['population_export']
        self.assertEqual(len(export['quest_travel']),5)
        field = export['field']
        self.assertEqual(sum(row['enemies']+row['wildlife'] for row in all_rows), field['accepted'])

    def test_patrol_templates_and_runtime_admission(self):
        play = FULL_REALM/'playtest'
        report = read(play/'population-export.json')['population_export']
        enemies, animals = admitted_field(play, read(play/'zone.json'), report)
        self.assertTrue(report['passed'])
        self.assertGreater(len(enemies), 40_000)
        self.assertGreater(len(animals), 5_000)
        self.assertEqual(len(report['ground_items']), 27)
        self.assertEqual(len(report['field']['enemy_patrol_radii_metres']), len(enemies))
        mobile = sum(bool(r) for r in report['field']['enemy_patrol_radii_metres'])
        wildlife = report['field']['patrol_radii_metres']
        # The editor includes zero-length enemy patrols, but omits stationary animals.
        self.assertGreater(mobile, len(enemies)*.99)
        self.assertGreater(len(wildlife), len(animals)*.99)
        self.assertLessEqual(len(wildlife), len(animals))
        self.assertGreater(np.median(wildlife), 20)

    def test_baked_capital_starts_only_change_the_spawn(self):
        main = read(FULL_REALM/'realm.zone.json')
        base = FULL_REALM/'playtest'
        gameplay = Path('world/gameplay')
        files = sorted(path.relative_to(base) for path in (base/gameplay).glob('*.json'))
        self.assertIn(gameplay/'quest.json', files)
        self.assertIn(gameplay/'dialogue.json', files)
        for key in (*CITIES,'orndal','boughstead','first-highlands'):
            play = FULL_REALM/'starts'/key/'playtest'
            if not (play/'zone.json').is_file():
                self.skipTest('requires all five capital and three other homeland arrivals')
            alternate = read(play/'zone.json')
            self.assertEqual(alternate, dict(main, spawn=alternate['spawn']))
            self.assertEqual(alternate['spawn'][::2],list(arrival_points()[key]))
            self.assertEqual(sorted(p.relative_to(play) for p in (play/gameplay).glob('*.json')), files, key)
            for path in [*files, Path('field-enemies.json')]:
                self.assertTrue((play/path).read_bytes() == (base/path).read_bytes(), (key, path))

    def test_public_walks_match_the_six_district_entrances(self):
        from covenant_shared_districts import yard_walks
        walks = read(FULL_REALM/'walks.json')
        actual = {k:points for k,points in walks if k.startswith('Yard · ')}
        self.assertEqual(len(actual), 6)
        self.assertEqual(actual, dict(yard_walks(SITES)))


if __name__ == '__main__':
    unittest.main()
