"""Covenant contact, story, placement and compass checks."""
from collections import Counter
from copy import deepcopy
from itertools import combinations
import json
import math
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PIL import Image

from covenant_atlas import PLACES, atlas
from covenant_branches import PLANS
from covenant_capital import PEOPLE, at
from covenant_ground import DRAFT, SITES, Ground
from covenant_library import LOCAL
from covenant_road_crews import _bearing, staff
from covenant_waysides import ROUNDS
from covenant_residents import (
    SOURCES, _install_contacts, _install_quests, _roaming, _range, populate, wayside_contacts,
    _HOMELANDS, _OCCUPATION, _OCCUPATIONS, _STATURE, _WOMEN, dress,
)
from covenant_wardrobe import ART, WIRE


def height(x, z):
    return (x + z) / 100


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


class Residents(unittest.TestCase):
    def setUp(self):
        self.zone = dict(markers=[], quest_areas=[])
        self.data = dict(dialogue=dict(contacts=[]), quest=dict(quests=[]), quest_areas={},
                         items=dict(items=[]), rewards=dict(rewards=[]),
                         quest_item_rewards=dict(rewards=[]))
        source = read(SOURCES / 'residents.json')
        _install_contacts(self.zone, self.data['dialogue'], SITES, height, source['residents'])
        _install_quests(self.zone, self.data, SITES, height, source)

    def test_all_objectives_link_to_an_area_and_resolve(self):
        markers = {m['definition']: m for m in self.zone['markers']}
        self.assertEqual(len(markers), 17)
        choices = {c['npc']: {s['id'] for s in c['nodes'][0]['choices']}
                   for c in self.data['dialogue']['contacts']}
        quests = {q['id']: q for q in self.data['quest']['quests']}
        self.assertEqual(len(quests), 15)
        existing = {c['npc'] for c in read(SOURCES / 'contacts.json')}
        linked = {obj: area for area in self.zone['quest_areas'] for obj in area['map_objectives']}
        targets = set()
        for quest in quests.values():
            self.assertIn(quest['giver'], existing | markers.keys())
            self.assertIn(quest['turn_in'], markers)
            for prior in quest['prerequisites']:
                self.assertFalse(quests[prior]['prerequisites'])
            for stage in quest['stages']:
                for obj in stage['objectives']:
                    area = linked[obj['id']]
                    self.assertNotIn(obj['id'], targets)
                    targets.add(obj['id'])
                    if obj['kind'] == 'npc_interaction':
                        self.assertIn(obj['interaction'], choices[obj['npc']])
                        point = markers[obj['npc']]['position']
                        for lo, p, hi in zip(area['min'], point, area['max'], strict=True):
                            self.assertTrue(lo <= p <= hi)
                    elif obj['kind'] == 'reach_area':
                        self.assertEqual(obj['area'], area['definition'])
        self.assertEqual(targets, set(linked))
        for name in read(SOURCES / 'residents.json')['sites']:
            self.assertIn(name, PLACES)
            self.assertIn(name, SITES)
        self.assertLessEqual(len(PLACES), 16)

    def test_neighbours_have_unique_markers_dialogue_and_clear_approaches(self):
        neighbours = read(SOURCES / 'residents-neighbours.json')
        self.assertEqual(len(neighbours), 32)
        visitors = read(SOURCES / 'residents.json')['residents']
        self.assertTrue(visitors.keys().isdisjoint(neighbours))
        zone, dialogue = dict(markers=[]), dict(contacts=[])
        people = visitors | neighbours
        _install_contacts(zone, dialogue, SITES, height, people)
        points = [m['position'][::2] for m in zone['markers']]
        self.assertEqual(len({m['id'] for m in zone['markers']}), len(people))
        for site in SITES:
            self.assertTrue(any(p['site'] == site for p in neighbours.values()), site)
        for marker, contact, person in zip(zone['markers'], dialogue['contacts'],
                                           people.values(), strict=True):
            self.assertEqual(contact['npc'], marker['definition'])
            self.assertTrue(contact['nodes'][0]['choices'])
            if 'xz' in person:
                x, z = person['xz']
                self.assertEqual(marker['position'], [x, round(height(x, z), 5), z])
                self.assertEqual(marker['yaw_degrees'], person['yaw'])
                self.assertLess(math.dist(person['xz'], SITES[person['site']]), 85)
        for pair in combinations(points, 2):
            self.assertGreaterEqual(math.dist(*pair), 3)
        self.assertGreaterEqual(sum(p['site'] == 'valecrown' for p in people.values()), 10)

    def test_ground_items_are_gated_and_consumed_at_the_destination(self):
        grants = {r['ground']['quest']: r for r in self.data['rewards']['rewards']}
        self.assertEqual(len(grants), 3)
        catalogue = {i['id'] for i in self.data['items']['items']}
        for quest in self.data['quest']['quests']:
            for goal in quest['stages'][-1]['objectives']:
                if goal['kind'] != 'possess_item':
                    continue
                reward = grants.pop(quest['id'])
                self.assertIn(goal['item'], catalogue)
                self.assertTrue(goal['consume_on_turn_in'])
                self.assertTrue(reward['quest_required'])
                self.assertEqual(reward['grants'], [dict(item=goal['item'], count=goal['required'])])
                x, y, z = reward['ground']['position']
                self.assertEqual(y, height(x, z))
                self.assertGreater(min(math.dist((x, z), m['position'][::2])
                                       for m in self.zone['markers']), 2)
        self.assertFalse(grants)

    def test_full_roaming_rectangles_do_not_overlap(self):
        # These four old packs caused cross-group overlaps after rebaking.
        self.zone['spawn_groups'] = [
            dict(id=key, volume=_range(height, *bounds)) for key, bounds in (
                (1251, (1239, 3709, 1260, 3725)), (1252, (1258, 3690, 1293, 3719)),
                (1300, (3505, 4615, 3530, 4635)), (1302, (3494, 4612, 3518, 4630)))]
        _roaming(self.zone, SITES, height)
        self.check_ranges(self.zone['spawn_groups'])

    def check_ranges(self, groups):
        for a, b in combinations(groups, 2):
            x, u = a['volume']['polygon'][::2]
            y, v = b['volume']['polygon'][::2]
            gap = [max(0, y[k] - u[k], x[k] - v[k]) for k in (0, 1)]
            self.assertGreaterEqual(math.hypot(*gap), 2.5, (a['id'], b['id']))

    @unittest.skipUnless((DRAFT / 'covenant.zone.json').is_file(), 'requires local Covenant draft')
    def test_exported_r9_gameplay_fit_and_atlas_identity(self):
        zone = read(DRAFT / 'covenant.zone.json')
        ground = Ground(DRAFT / 'terrain')
        contacts = {m['definition'] for m in zone['markers'] if m['kind'] == 'npc'}
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            profiles = folder / 'gameplay'
            shutil.copytree(DRAFT / 'gameplay', profiles)
            populate(zone, profiles, SITES, ground)
            self.check_ranges(zone['spawn_groups'])
            self.assertEqual(sum(g['target_alive'] for g in zone['spawn_groups']), 45)
            self.assertEqual(len(zone['spawn_groups']), 16)
            self.assertEqual(len(zone['quest_areas']), 22)
            roster = read(profiles / 'dialogue.json')['contacts']
            self.assertEqual(len(roster), 64)
            self.assertEqual({p['npc'] for p in roster},
                             {m['definition'] for m in zone['markers'] if m['kind'] == 'npc'})
            self.assertLessEqual(contacts, {p['npc'] for p in roster})
            self.assertEqual(len(read(profiles / 'quest.json')['quests']), 30)
            for key, limit in [('quest', 65536), ('quest_areas', 16384), ('dialogue', 262144)]:
                self.assertLessEqual((profiles / (key + '.json')).stat().st_size, limit)
            atlas(zone, ground, SITES, folder)
            meta = read(folder / 'map/overview.json')
            self.assertEqual(meta['terrain_identity'], zone['imported_terrain']['identity'])
            self.assertEqual((folder / 'map/regions.png').read_bytes(),
                             (DRAFT / 'map/regions.png').read_bytes())
            with Image.open(folder / 'map/overview.png') as chart:
                self.assertEqual(chart.mode, 'RGBA')
                self.assertEqual(chart.size, (1824, 2048))
                chart.verify()


class WorkCrews(unittest.TestCase):
    """Check the real story roster on synthetic ground, independently of the terrain cache."""

    def setUp(self):
        self.book = read(SOURCES / 'residents-waysides.json')
        self.zone = dict(markers=[])
        self.dialogue = dict(contacts=[], revision=6)
        people = (read(SOURCES / 'residents.json')['residents'] |
                  read(SOURCES / 'residents-neighbours.json'))
        _install_contacts(self.zone, self.dialogue, SITES, height, people)
        for row in read(SOURCES / 'contacts.json'):
            x, z = row['xz']
            self.zone['markers'].append(dict(definition=row['npc'], position=[x, height(x, z), z]))
        self.sites = []
        for road, stops in self.book['roads'].items():
            for label in stops:
                kind = label.removesuffix('-2')
                self.assertIn(kind, ROUNDS[road].split())
                x, z = 2100 + len(self.sites) * 50, 3100
                seats = [] if kind in ('ruined', 'ford', 'pyre') else [(x, z)]
                self.sites.append(dict(landmark=kind, region=1, x=x, z=z, yaw=225,
                                       road=road, seats=seats))
        estates = read(SOURCES / 'estates.json')
        for region, plan in PLANS.items():
            self.assertCountEqual(plan.split(), self.book['estates'][str(region)])
            self.assertCountEqual(plan.split(), [s['landmark'] for s in estates if s['region'] == region])
        for site in estates:
            count = 0 if site['landmark'] in ('abbey', 'barrows') else 3
            site['seats'] = [(site['x'], site['z'] + 5 * i) for i in range(count)]
            self.sites.append(site)
        self.capital = [(district, *at(u, v), yaw) for district, u, v, yaw in PEOPLE]

    def test_cast_and_directions_bind_to_final_grounded_markers(self):
        scene = SimpleNamespace(zone=self.zone, waysides=self.sites,
                                ground=height, capital_people=self.capital)
        first = len(self.zone['markers'])
        first_dialogue = len(self.dialogue['contacts'])
        with TemporaryDirectory() as temp:
            directory = Path(temp)
            path = directory / 'dialogue.json'
            path.write_text(json.dumps(self.dialogue))
            self.assertEqual(wayside_contacts(scene, directory), 136 + 12)
            self.assertLessEqual(path.stat().st_size, 256 * 1024)
            catalogue = read(path)
        self.assertEqual(catalogue['revision'], 7)
        self.assertEqual(len({s['title'] for s in self.sites}), 65 + 42)
        self.assertEqual(len(scene.people), len(self.zone['markers']))
        markers = self.zone['markers'][first:]
        roster = catalogue['contacts'][first_dialogue:]
        self.assertEqual(len({m['definition'] for m in markers}), len(markers))
        self.assertEqual(len({m['name'] for m in markers}), len(markers))
        self.assertEqual(len({json.dumps(m['npc']['appearance']) for m in markers}), len(markers))
        self.assertEqual(len({c['nodes'][0]['text'] for c in roster}), len(markers))
        wards = {(x, z): yaw for _, x, z, yaw in self.capital}
        fields = read(SOURCES.parents[1] / 'characters/modular-catalogue.json')['fields']
        for m, c in zip(markers, roster, strict=True):
            self.assertEqual((m['definition'], m['name']), (c['npc'], c['name']))
            x, y, z = m['position']
            self.assertAlmostEqual(y, height(x, z))
            look = m['npc']['appearance']
            values = [look[f] for f in ('body', 'face', 'hair', 'facial_hair', 'skin',
                                        'hair_colour', 'outfit')] + look['parts']
            for field, n in zip(fields, values, strict=True):
                self.assertIn(n, range(len(field['parts'][look['body']])))
            root, work, directions, *trail = c['nodes']
            self.assertEqual(c['start'], root['id'])
            self.assertIn('metres', directions['text'])
            self.assertEqual([a['next'] for a in root['choices']],
                             [node['id'] for node in [work, directions, *trail]])
            if '.road-' in c['npc']:
                self.assertTrue(any(site['title'] in trail[0]['text'] for site in self.sites))
            else:
                self.assertFalse(trail)
                self.assertEqual(m['yaw_degrees'], wards.pop((x, z)))
        self.assertFalse(wards)

    def test_incomplete_or_duplicated_crews_are_refused(self):
        site = next(s for s in self.sites if s['landmark'] == 'grange')
        with self.assertRaisesRegex(ValueError, 'Staff count'):
            staff([dict(site, seats=site['seats'][:1])], self.zone['markers'], self.book)
        with self.assertRaisesRegex(ValueError, 'Duplicate resident'):
            staff([site, site], self.zone['markers'], self.book)

    def test_bearing_uses_negative_z_north_and_global_metric_distance(self):
        self.assertIn('100 metres north ', _bearing(2000, 6100, 2000, 6000))
        self.assertIn('140 metres southeast ', _bearing(2000, 6100, 2100, 6200))
        self.assertIn('1,200 metres west ', _bearing(2000, 6100, 800, 6100))


class ContactWardrobe(unittest.TestCase):
    @staticmethod
    def marker(slug, body=0):
        return dict(kind='npc', name=slug, definition='theia.people.' + slug,
                    npc=dict(appearance=dict(schema=3, body=body), assist={'radius': 14}))

    def test_unique_assignments(self):
        for assignments in (_HOMELANDS, _OCCUPATIONS):
            counts = Counter(key for group in assignments.values() for key in group.split())
            self.assertFalse([key for key, count in counts.items() if count > 1])
        self.assertTrue(_WOMEN <= _OCCUPATION.keys())
        self.assertTrue({key for group in _HOMELANDS.values() for key in group.split()}
                        <= _OCCUPATION.keys())

    def test_baked_dialogue_contacts_have_explicit_casting(self):
        from covenant_wardrobe import OUTFITS
        import covenant_quests_aelari, covenant_quests_dwarf, covenant_quests_korrath

        from covenant_continent import CURRENT_DRAFT, FULL
        from covenant_guides import GUIDES
        from covenant_waystations import STOPS, TRAVELLERS
        from covenant_provinces import SHARED_CAST
        packages = [LOCAL/'seven-roads-story', FULL/CURRENT_DRAFT]
        catalogues = [p/'gameplay'/'dialogue.json' for p in packages]
        available = [file for file in catalogues if file.is_file()]
        if not available:
            self.skipTest('Requires an authored Covenant dialogue catalogue')
        planned = _OCCUPATION.keys() | {f'{code.lower()}-{key}' for code, key in OUTFITS}
        for pack in covenant_quests_aelari, covenant_quests_dwarf, covenant_quests_korrath:
            planned.update(pack.CONTACTS)
        planned.update(SHARED_CAST)
        planned.update('ashen-'+key for key in ('purser','lower','upper','captain','watch','scout',
                                                'surveyor','north','south','smith','pier','dockhand',
                                                'stevedore','foreman','miner','stonecut','hauler','gate','relief','warden','stores','patrol'))
        planned.update('road-stop-'+code.lower() for code in STOPS)
        planned.update(f'road-traveller-{i}' for i in range(len(TRAVELLERS)))
        planned.update(guide[0] for guide in GUIDES)
        for file in available:
            speakers = {v['npc'].rsplit('.', 1)[-1] for v in read(file)['contacts']}
            self.assertFalse(speakers - planned, file)

    def test_relocation_does_not_recast_crew_or_replace_behaviour(self):
        expected = {
            'ranger': ('human', 'ranger', True),
            'h3-oswin': ('human', 'kingsguard', False),
            'road-hilda': ('dwarf', 'worker', True),
            's1-repair': ('dwarf', 'smith', False),
            's1-host': ('aelari', 'delegate', True),
            's1-keeper': ('korrath', 'delegate', True),
            'road-nira': ('aelari', 'hunter', True),
            'd2-hilda': ('dwarf', 'healer', True),
            'k1-rovan': ('korrath', 'smith', False),
            'k2-zadra': ('korrath', 'healer', True),
        }
        markers = [self.marker(slug, 1) for slug in expected]
        other = [dict(kind='location')] + [self.marker(key) for key in
                                          ('d3-bromund', 'k3-dromak', 'a3-seralyth')]
        zone = dict(markers=markers + deepcopy(other))

        def appear(race, slug, name, role, female):
            self.assertEqual(expected[slug], (race, role, female))
            return dict(schema=4, female=female, race=race)

        with patch('covenant_wardrobe.resident_appearance', side_effect=appear):
            dress(zone)
            cast = deepcopy(zone)
            zone['markers'].reverse()
            dress(zone)
            zone['markers'].reverse()
        self.assertEqual(zone, cast)
        self.assertEqual(zone['markers'][len(markers):], other)
        for actor in markers:
            settings = actor['npc']
            race = expected[actor['name']][0]
            self.assertEqual(settings.get('stature'), _STATURE.get(race))
            self.assertEqual(settings['assist'], {'radius': 14})
            self.assertEqual(settings['appearance']['schema'], 4)

    @unittest.skipUnless((ART/'catalogue.json').is_file(), 'requires locally prepared Sidekick art')
    def test_every_contact_has_a_valid_stable_sidekick(self):
        from character_appearance import validate

        zone = dict(markers=[self.marker(slug, i%2) for i, slug in enumerate(_OCCUPATION)])
        dress(zone)
        once = deepcopy(zone)
        dress(zone)
        self.assertEqual(zone, once)
        races = set()
        for marker in zone['markers']:
            settings = marker['npc']
            look = settings['appearance']
            self.assertEqual(look['schema'], 4)
            self.assertEqual(look, validate(look))
            race = WIRE['races'][look['race']]['id']
            self.assertEqual(settings.get('stature'), _STATURE.get(race))
            races.add(race)
        self.assertEqual(races, {'human', 'dwarf', 'aelari', 'korrath'})


if __name__ == '__main__':
    unittest.main()
