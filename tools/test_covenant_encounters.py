"""Authored camps and the independently admitted field population."""
from collections import Counter, defaultdict
from itertools import combinations
import json
import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PIL import Image

from covenant_encounters import CAMPS, admitted_field, field_separation, gameplay
from covenant_field import TARGETS
from covenant_field_map import add_patrols, field_map
from covenant_ground import SITES
from covenant_library import read, write
from play_covenant import DEFAULT_REALM
from review_covenant import LANDSCAPES


class EncounterPlans(unittest.TestCase):
    def test_guide_matches_post_areas_and_routes_in_shuffled_roster(self):
        camps = [dict(group=61000)]
        groups = [dict(id=61000+i, volume=dict(polygon=[[i,0],[i,1],[i+1,1]]),
                       roam_radius_metres=5 if i<3 else 4) for i in range(1, 5)]
        groups.append(dict(id=101000, target_alive=1, roam_radius_metres=3))
        points = [[x, 0, 1, 'goblin', 'Goblin', 2, 101000, 0, int(x!=0)] for x in (44, 0, 20)]
        population = dict(field=dict(enemy_patrol_radii_metres=[3, 4]),
                          enemy_spawns=[dict(group=101000, feet=[x,0,0]) for x in (0,20,44)])
        add_patrols(dict(spawn_groups=groups), camps, points, population, 1)
        self.assertEqual([p[8:] for p in points], [[1,4], [1,3,'limit'], [1,3]])
        self.assertEqual([p['radius'] for p in camps[0]['posts']], [5,5,4,4])
        self.assertEqual(camps[0]['posts'][2]['polygon'], groups[2]['volume']['polygon'])

    def test_nearest_hostile_can_be_a_guard_or_in_a_more_distant_cell(self):
        rows = [dict(feet=[x, 0, 0]) for x in (25, 46, 151, 270)]
        self.assertEqual(list(field_separation(rows, 1)), [21, 105, 119])

    @patch('covenant_field_map.landscape', return_value={})
    def test_field_guide_binds_camps_and_animals_to_the_export(self, _plan):
        with TemporaryDirectory() as directory:
            out = Path(directory)
            write(out/'map/overview.json', dict(
                bounds=[[0, 0], [16, 8]], north_positive_z=False,
                regions=[dict(id=3, name='Vale'), dict(id=4, name='Mine')],
                landmarks=[dict(major=True, xz=[3, 4], name='Market')]))
            mask = Image.new('RGB', (2, 1))
            mask.putdata([(3, 0, 0), (4, 0, 0)])
            mask.save(out/'map/regions.png')
            write(out/'region-review.json', {'3': dict(name='Vale'), '4': dict(name='Mine')})
            write(out/'encounters.json', [dict(group=66, region=4, boss='Red <Ash>')])
            write(out/'playtest/population-export.json', dict(population_export=dict(
                enemy_spawns=[dict(group=66, feet=[13.854, 0, 2])],
                wildlife=[dict(kind='Deer', feet=[2, 0, 4])])))
            roster = out/'encounter-roster.csv'
            csv = ('region,group,name,species,level,boss,x,y,z\n'
                   'Mine,66,Red <Ash>,goblin,8,1,13.85,0,2\n')
            roster.write_text(csv)
            field_map(out)
            html = (out/'field-guide.html').read_text()
            self.assertNotIn('<Ash>', html)
            data, _ = json.JSONDecoder().raw_decode(html.split('const data=', 1)[1])
            self.assertEqual(data['hubs'], [[3, 4, 3, 'Market']])
            self.assertEqual([point[2] for point in data['points']], [4, 3])
            self.assertEqual(data['points'][0][4], 'Red <Ash>')
            roster.write_text(csv.replace('13.85', '14.85'))
            with self.assertRaisesRegex(ValueError, 'roster'):
                field_map(out)
            roster.write_text(csv.replace('Red', 'Wrong'))
            with self.assertRaisesRegex(ValueError, 'leader'):
                field_map(out)

    @patch('covenant_field_map.landscape', return_value={})
    def test_guide_uses_only_admitted_individuals_and_binds_crew_to_their_estate(self, _plan):
        with TemporaryDirectory() as directory:
            out = Path(directory)
            package = out/'playtest'
            write(out/'map/overview.json', dict(bounds=[[0, 0], [16, 8]], north_positive_z=False,
                regions=[dict(id=3, name='Vale')], landmarks=[]))
            Image.new('RGB', (2, 1), (3, 0, 0)).save(out/'map/regions.png')
            write(out/'region-review.json', {'3': dict(name='Vale', field_animals=1, field_enemies=1)})
            write(out/'encounters.json', [])
            write(out/'waysides.json', [dict(x=1, z=2, landmark='muster', road='Pass', big=True,
                   title='North Watch', region=3, inland=True, seats=[[1, 3]])])
            write(package/'zone.json', dict(
                markers=[dict(kind='npc', name='Wren', position=[1, 0, 3])],
                spawn_groups=[dict(id=1, enabled=True, creature='theia.wildlife.fox'),
                              dict(id=2, enabled=True, creature='foe', model='theia.foe.goblin.3')]))
            write(package/'field-enemies.json', [[1, 2, 0, 4], [2, 13.8, 0, 2]])
            write(package/'population-export.json', dict(population_export=dict(
                field=dict(requested=3, accepted=2, skipped=1, rejected=dict(navigation=1)),
                enemy_spawns=[dict(group=2, feet=[13.85, 0, 2])],
                wildlife=[dict(kind='Fox', feet=[3, 0, 4]), dict(kind='Fox', feet=[2, 0, 4])])))
            roster = out/'encounter-roster.csv'
            csv = ('region,group,name,species,level,boss,x,y,z,field\n'
                   'Vale,2,Ash,goblin,3,0,13.85,0,2,1\n')
            roster.write_text(csv)
            field_map(out)
            html = (out/'field-guide.html').read_text()
            data, _ = json.JSONDecoder().raw_decode(html.split('const data=', 1)[1])
            self.assertEqual([point[8] for point in data['points']], [1, 0, 1])
            estate, = data['sites']
            self.assertTrue(estate['big'] and estate['inland'])
            self.assertEqual(estate['crew'], [[1, 3, 'Wren']])
            roster.write_text(csv.replace('2,1\n', '2,0\n'))
            with self.assertRaisesRegex(ValueError, 'roster'):
                field_map(out)
            write(package/'field-enemies.json', [[1, 3, 0, 4], [2, 13.8, 0, 2]])
            with self.assertRaisesRegex(ValueError, 'field kind'):
                field_map(out)

    def test_camp_grading_and_boss_names_are_independent(self):
        self.assertEqual(set(CAMPS), set(LANDSCAPES))
        camps = [site for sites in CAMPS.values() for site in sites]
        self.assertEqual(len(camps), 21)
        for sites in CAMPS.values():
            self.assertEqual(len(sites), 3)
        for field in (3, 4, 9):
            self.assertEqual(len({site[field] for site in camps}), len(camps))
        for site, other in combinations(camps, 2):
            self.assertGreater(math.dist(site[:2], other[:2]), 74)
        self.assertTrue(all(1 < site[8] <= 20 for site in camps))

    def test_road_bounties_and_boss_loot_are_distinct_from_wolves(self):
        with TemporaryDirectory() as directory:
            out = Path(directory)
            root = out/'gameplay'
            write(root/'progression.json', dict(level_thresholds=list(range(10)), kill_rewards=[]))
            write(root/'quest.json', dict(quests=[]))
            write(root/'rewards.json', dict(rewards=[]))
            gameplay(out)
            normal, boss = read(root/'quest.json')['quests']
            self.assertEqual(boss['prerequisites'], [normal['id']])
            rewards = read(root/'rewards.json')['rewards']
            progression = read(root/'progression.json')
            self.assertEqual(len(progression['level_thresholds']), 20)
            for i, (quest, count, name, xp) in enumerate([
                    (normal, 3, 'theia.foe.enemy', 25), (boss, 1, 'theia.foe.boss', 100)]):
                goal, = quest['stages'][0]['objectives']
                self.assertEqual((goal['kind'], goal['creature'], goal['required']), ('kill',name,count))
                self.assertEqual(rewards[i]['creature'], name)
                self.assertEqual(progression['kill_rewards'][i], dict(creature=name, experience=xp))


PACKAGE = Path(os.environ.get('THEIA_COVENANT_PACKAGE', DEFAULT_REALM/'playtest'))


@unittest.skipUnless('THEIA_COVENANT_PACKAGE' in os.environ or (PACKAGE.parent/'encounters.json').is_file(),
                     'requires a locally baked Seven Roads package')
class AdmittedEncounters(unittest.TestCase):
    def test_initial_feet_clear_regional_boxes_and_trunks(self):
        # Independent conservative 0.41 m clearance against the artist's
        # Y-up props, including the part of each upright within body height.
        folder = PACKAGE.parent/'scenery'
        layer = read(folder/read(folder/'catalog.json')['regional_layer']['file'])
        x0, _, z0 = layer['origin']
        trees, boxes = defaultdict(list), defaultdict(list)
        for a, b, c, radius, height in layer['trunks']:
            trees[int(a//8),int(c//8)].append((a,b,c,radius,height))
        for body in layer['objects']:
            a,b,c = body['center']
            dx,dy,dz = [f*.5 for f in body['size']]
            _,y,_,w = body['rotation']
            angle = 2*math.atan2(y,w)
            span = math.hypot(dx,dz)+.41
            for i in range(int((a-span)//8),int((a+span)//8)+1):
                for j in range(int((c-span)//8),int((c+span)//8)+1):
                    boxes[i,j].append((a,b,c,dx,dy,dz,math.cos(angle),math.sin(angle)))
        population = read(PACKAGE/'population-export.json')['population_export']
        for home in population['enemy_spawns'] + population['wildlife']:
            x,y,z = home['feet']
            x,z = x-x0,z-z0
            cell = int(x//8),int(z//8)
            for a,b,c,dx,dy,dz,cos,sin in boxes[cell]:
                if b-dy <= y+1.8 and b+dy >= y:
                    u = max(0,abs(cos*(x-a)-sin*(z-c))-dx)
                    v = max(0,abs(sin*(x-a)+cos*(z-c))-dz)
                    self.assertGreaterEqual(math.hypot(u,v), .41, home)
            for i in (-1,0,1):
                for j in (-1,0,1):
                    for a,b,c,radius,height in trees[cell[0]+i,cell[1]+j]:
                        if b <= y+1.8 and b+height >= y:
                            self.assertGreaterEqual(math.hypot(x-a,z-c)-radius,.41,home)

    def test_each_destination_has_a_named_boss_and_four_guard_groups(self):
        root = PACKAGE.parent
        draft = read(PACKAGE/'zone.json')
        groups = {g['id']:g for g in draft['spawn_groups'] if g.get('model') and g['enabled']}
        export = read(PACKAGE/'population-export.json')['population_export']
        actual = Counter(s['group'] for s in export['enemy_spawns'])
        enemies, _ = admitted_field(PACKAGE, draft, export)
        expected = Counter({i:g['target_alive'] for i,g in groups.items()})
        expected.update(group for group, _, _ in enemies)
        self.assertEqual(actual, expected)
        chart = read(root/'map/overview.json')
        pins = {row['name']:row for row in chart['landmarks']}
        self.assertEqual(chart['entry_pitch_degrees'],12)
        camps = read(root/'encounters.json')
        for camp in camps:
            base = camp['group']
            self.assertEqual([actual[base+i] for i in range(5)], [1,3,3,2,2])
            self.assertEqual(groups[base]['name'], camp['boss'])
            self.assertTrue(groups[base]['model'].endswith('.boss'))
            self.assertEqual(pins[camp['name']]['xz'], camp['xz'])
            self.assertIn(camp['boss'], pins[camp['name']]['description'])
        self.assertEqual({g for g in groups if groups[g]['model'].endswith('.boss')},
                         {camp['group'] for camp in camps})

    def test_all_regions_have_distinct_wildlife_woodlands_and_field_packs(self):
        rows = read(PACKAGE.parent/'region-review.json')
        self.assertEqual(set(map(int, rows)), set(CAMPS))
        population = read(PACKAGE/'population-export.json')['population_export']
        self.assertEqual(sum(v['enemies'] for v in rows.values()), len(population['enemy_spawns']))
        self.assertEqual(sum(sum(v['wildlife'].values()) for v in rows.values()), len(population['wildlife']))
        self.assertEqual(len(set().union(*(v['types'] for v in rows.values()))), 20)
        if population.get('field'):
            self.assertEqual(sum(v['field_enemies'] + v['field_animals'] for v in rows.values()),
                             population['field']['accepted'])
            radii = population['field'].get('patrol_radii_metres')
            if radii is not None:
                animals = sum(v['field_animals'] for v in rows.values())
                # Short routes are legitimate where a long excursion would
                # cross water, a cliff or a trunk. Most should range widely.
                self.assertLessEqual(len(radii), animals)
                self.assertGreaterEqual(sum(d >= 19 for d in radii), .95 * animals)
                self.assertGreaterEqual(sum(d >= 30 for d in radii), .5 * animals)
        for region in rows.values():
            self.assertEqual(region['bosses'], 3)
            self.assertGreaterEqual(region['enemies'], 400)
            self.assertGreaterEqual(region['tiles'], 60)
            self.assertGreaterEqual(region['trees'], 8000)
            self.assertGreaterEqual(len(region['wildlife']), 3)
            self.assertGreater(region['cliffs'], 0)
            if population.get('field'):
                self.assertGreaterEqual(region['field_enemies'], 1000)
                self.assertGreaterEqual(region['field_animals'], 100)
                self.assertGreaterEqual(region['field_tiles'], 100)
                separation = region['field_separation']
                self.assertEqual(sum(separation.values()), region['field_enemies'])
                if 'enemy_patrol_radii_metres' in population['field']:
                    self.assertGreaterEqual(region['nearest_enemy_metres']['min'], 17.)
                    self.assertGreater(region['nearest_enemy_metres']['median'], 20.)
                    self.assertGreater(region['nearest_enemy_metres']['p95'] -
                                       region['nearest_enemy_metres']['p10'], 3.)

    def test_roaming_field_and_bounded_camp_posts(self):
        report = read(PACKAGE/'population-export.json')['population_export']
        radii = report.get('field', {}).get('enemy_patrol_radii_metres')
        if radii is None:
            self.skipTest('predates the roaming field roster')
        zone = read(PACKAGE/'zone.json')
        groups = {g['id']: g for g in zone['spawn_groups'] if g.get('model') and g['enabled']}
        rows = read(PACKAGE.parent/'region-review.json')
        self.assertEqual({int(r): v['enemies'] for r,v in rows.items()}, TARGETS)
        self.assertEqual(len(report['enemy_spawns']), 47692)
        self.assertEqual(len(radii), sum(row['field_enemies'] for row in rows.values()))
        self.assertTrue(all(3 <= radius <= 5 for radius in radii))
        self.assertTrue(read(PACKAGE/'population.json')['field_enemy_patrols'])
        scouts = [g for key,g in groups.items() if 100000 <= key < 120000]
        self.assertEqual(len(scouts), 471)
        for scout in scouts:
            self.assertEqual(scout['target_alive'], 1)
            self.assertGreater(scout['roam_radius_metres'], 0)
        for camp in read(PACKAGE.parent/'encounters.json'):
            base = camp['group']
            self.assertEqual([groups[base+i].get('roam_radius_metres', 0) for i in range(5)],
                             [0., 5., 5., 4., 4.])

    @unittest.skipUnless((PACKAGE/'field-enemies.json').exists(), 'no individual field homes')
    def test_admitted_individuals_leave_roads_and_town_centres_clear(self):
        # Check projected feet directly against authored segments, independently
        # of the lattice and the editor's admission pass.
        zone = read(PACKAGE/'zone.json')
        export = read(PACKAGE/'population-export.json')['population_export']
        enemies, animals = admitted_field(PACKAGE, zone, export)
        cells = defaultdict(list)
        for route in zone['paths']:
            if route['kind'] != 'road':
                continue
            radius = route['width_metres'] / 2 + 12
            for a, b in zip(route['points'], route['points'][1:]):
                x, _, z = a
                u, _, v = b
                for i in range(math.floor((min(x, u)-radius)/32), math.floor((max(x, u)+radius)/32)+1):
                    for j in range(math.floor((min(z, v)-radius)/32), math.floor((max(z, v)+radius)/32)+1):
                        cells[i, j].append((x, z, u-x, v-z, radius))
        towns = [p for name, p in SITES.items() if not name.endswith('_trail')]
        for key, count in (('enemy_spawns', len(enemies)), ('wildlife', len(animals))):
            self.assertGreater(count, 0)
            for record in export[key][-count:]:
                x, _, z = record['feet']
                self.assertTrue(all(math.dist((x, z), town) >= 62 for town in towns), record)
                for a, b, dx, dz, radius in cells.get((int(x//32), int(z//32)), ()):
                    t = ((x-a)*dx + (z-b)*dz) / max(dx*dx + dz*dz, 1e-10)
                    t = min(1., max(0., t))
                    self.assertGreaterEqual(math.hypot(x-a-t*dx, z-b-t*dz), radius, record)


if __name__ == '__main__':
    unittest.main()
