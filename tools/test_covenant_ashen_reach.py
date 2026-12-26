"""Dominion-only Ashen Reach content and full-realm integration contracts."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

import numpy as np

from covenant_ashen_reach import (FORT, LOOKOUT, LOWER, PIER, PIT, POST, RACES, REGION, UPPER,
                                  expedition, peninsula)
from covenant_campaign import write
from covenant_continent import ARCHIVE, FULL, Continent
from covenant_library import read
from covenant_wardrobe import ARMOUR, ART, BODY, WIRE
from play_covenant import FULL_REALM, inputs


GARRISON = {'gate', 'relief', 'warden', 'stores', 'patrol'}
EXPEDITION = {
    'orc': {'captain', 'south', 'lower', 'stevedore', 'foreman'},
    'halfling': {'purser', 'dockhand', 'upper', 'surveyor', 'hauler'},
    'vaelari': {'north', 'scout', 'stonecut'},
    'vorrath': {'watch', 'pier', 'smith', 'miner'},
}


def check_cast(test, looks):
    expected = {key: race for race, keys in EXPEDITION.items() for key in keys}
    expected.update(dict.fromkeys(GARRISON, 'human'))
    test.assertEqual(looks.keys(), expected.keys())
    for key, look in looks.items():
        race = WIRE['races'][look['race']]
        test.assertEqual(race['id'], expected[key], key)
        slots = sorted(map(int, WIRE['parts'][race['parts']]))
        parts = dict(zip(slots, look['parts'], strict=True))
        test.assertTrue(all(parts[s] for s in BODY), key)
        if key in GARRISON | {'captain', 'south', 'north', 'watch', 'pier'}:
            test.assertTrue(all(parts[s] for s in ARMOUR), key)


@skipUnless((ART/'catalogue.json').is_file(), 'requires locally prepared Sidekick art')
class Expedition(TestCase):
    def test_both_visits_require_dominion_and_no_garrison_or_player_interactions(self):
        class Level:
            @staticmethod
            def feet(x, z):
                return [x, 2, z]

        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            files = folder/'gameplay'
            files.mkdir()
            for file, rows in [('quest','quests'), ('dialogue','contacts'), ('rewards','rewards'),
                               ('items','items'), ('quest_areas','areas'), ('documents','documents')]:
                write(files/(file+'.json'), {rows:[], 'revision':1})
            write(folder/'campaign-bindings.json', {})
            zone = dict(markers=[], quest_areas=[])
            self.assertEqual(expedition(folder, zone, Level()), 22)
            book = read(files/'quest.json')
            self.assertEqual(book['schema'], 7)
            first, second = book['quests']
            self.assertEqual(first['prerequisites'], [])
            self.assertEqual(second['prerequisites'], [first['id']])
            routes = read(folder/'campaign-bindings.json')['expeditions']
            self.assertEqual(set(routes), set(RACES))
            for race, route in routes.items():
                self.assertEqual(WIRE['races'][route['appearance']['race']]['id'], race)
                self.assertEqual(route['order'], [first['id'], second['id']])
            cast = {m['definition']: WIRE['races'][m['npc']['appearance']['race']]['id']
                    for m in zone['markers']}
            check_cast(self, {m['definition'].removeprefix('theia.people.ashen-'): m['npc']['appearance']
                              for m in zone['markers']})
            for q in book['quests']:
                self.assertEqual(q['alliance'], 'dominion')
                self.assertEqual(q['experience'], 0)
                self.assertIn(cast[q['giver']], RACES)
                self.assertIn(cast[q['turn_in']], RACES)
                for stage in q['stages']:
                    for o in stage['objectives']:
                        self.assertIn(o['kind'], ('reach_area','npc_interaction','possess_item','read_document'))
                        if 'npc' in o:
                            self.assertIn(cast[o['npc']], RACES)
            slip, reading = second['stages'][-1]['objectives']
            reward, = read(files/'rewards.json')['rewards']
            document, = read(files/'documents.json')['documents']
            self.assertTrue(slip['consume_on_turn_in'] and reward['quest_required'])
            self.assertEqual(reward['ground']['quest'], second['id'])
            self.assertEqual(reward['grants'], [dict(item=slip['item'], count=1)])
            self.assertEqual(document['id'], reading['document'])
            self.assertEqual(document['item'], slip['item'])


@skipUnless((FULL_REALM/'playtest/population.json').is_file(), 'requires a full R17 export')
class FullRealm(TestCase):
    def test_exported_quarry_docks_and_expedition_are_staffed_by_dominion_races(self):
        world = read(FULL_REALM/'playtest/world/authored.world.json')
        prefix = 'theia.people.ashen-'
        check_cast(self, {c['npc'].removeprefix(prefix): c['settings']['appearance']
                          for c in world['contacts'] if c['npc'].startswith(prefix)})

    def test_peninsula_is_one_dry_component_and_does_not_regrade_any_existing_region(self):
        old = Continent(FULL/'terrain')
        g = Continent(FULL_REALM/'terrain')
        self.assertEqual(g.samples.shape, (8001, 8001))
        self.assertTrue(np.array_equal(old.mask, np.where(g.mask == REGION, 0, g.mask)))
        for x, z in (FORT, LOOKOUT, LOWER, PIER, PIT, POST, UPPER):
            self.assertEqual(g.mask[z//8, x//8], REGION)
            self.assertGreater(g(x, z), .77)
        self.assertGreater(g(*UPPER)-g(*LOWER), 180)
        if ARCHIVE.is_file():
            reach = peninsula(ARCHIVE)
            idx = np.rint(np.arange(8001)*2*4096/16000).astype(int)
            for i in range(0, len(idx), 128):
                part = slice(i, i+128)
                changed = old.samples[part] != g.samples[part]
                self.assertFalse((changed & ~reach[idx[part,None],idx]).any())

    def test_dominion_arrival_is_the_full_realm(self):
        root = FULL_REALM
        base = read(root/'realm.zone.json')
        self.assertEqual(base['imported_terrain']['regions']['map']['names'][-1],
                         dict(id=REGION, name='Ashen Reach'))
        opts = inputs(root, '1280x800', 'ashen-reach')
        self.assertEqual(WIRE['races'][opts.appearance['race']]['id'], 'orc')
        self.assertEqual(opts.map_directory, root/'map')
        self.assertEqual(opts.package, root/'starts/ashen-reach/playtest')
        if (opts.package/'zone.json').exists():
            other = read(opts.package/'zone.json')
            self.assertEqual(other['spawn'][::2], list(PIER))
            self.assertEqual(other, dict(base, spawn=other['spawn']))
            self.assertEqual((opts.package/'field-enemies.json').read_bytes(),
                             (root/'playtest/field-enemies.json').read_bytes())
            for file in (root/'playtest/world/gameplay').glob('*.json'):
                self.assertEqual(file.read_bytes(), (opts.package/'world/gameplay'/file.name).read_bytes())
