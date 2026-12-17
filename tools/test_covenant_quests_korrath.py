"""The Korrath opening must stand alone and preserve the narrative register."""
from pathlib import Path
import re
import unittest

from covenant_quests_korrath import ALIASES, CONTACTS, GROUPS, QUESTS, RACE


REGISTER = (Path(__file__).resolve().parents[2] /
            'theia-story/Theia/Characters/Korrath_1_20_Zone_NPC_Register.md')

# Existing residents come from the settlements. Hedra retains the original slug.
RESIDENTS = {
    'k1-urodan': 'Urodan', 'k1-borga': 'Borga', 'k1-nadru': 'Nadru', 'k1-rovan': 'Rovan Flintarm',
    'k2-quartermaster': 'Hedra Flint', 'k3-urodan': 'Urodan', 'k3-tarek': 'Tarek Oss',
    'k3-dromak': 'First Elder Dromak', 'k3-sela': 'Sela', 'k3-varka': 'Commander Varka',
    'k3-ranek': 'Ranek', 'k3-morden': 'Morden', 'k3-tovrek': 'Tovrek', 'k3-nera': 'Archivist Nera',
    'k3-oldren': 'Oldren', 'k3-rusk': 'Rusk', 'k3-mavra': 'Mavra', 'k3-edda': 'Edda',
    'k3-ordan': 'Trial Keeper Ordan', 'k3-keldra': 'Quartermaster Keldra', 'k3-marl': 'Marl',
    'k3-korin': 'Korin', 'k3-vessa': 'Vessa',
}
NAMES = RESIDENTS | {slug: row[0] for slug, row in CONTACTS.items()}


class KorrathQuests(unittest.TestCase):
    def test_approved_order_and_bands(self):
        self.assertEqual(RACE, 'korrath')
        self.assertEqual(len(QUESTS), 40)
        self.assertEqual([q[0] for q in QUESTS if q[3]],
                         [f'K{k}-{i:02}' for k in (1, 2, 3) for i in range(1, 9)])
        self.assertEqual([q[0] for q in QUESTS if not q[3]],
                         [f'K{k}-S{i:02}' for k, n in enumerate((5, 6, 5), 1) for i in range(1, n+1)])
        levels = [q[2] for q in QUESTS if q[3]]
        self.assertEqual((levels[0], levels[-1]), (1, 20))
        self.assertEqual(levels, sorted(levels))
        for source, _, level, *_ in QUESTS:
            lo, hi = {'K1': (1, 6), 'K2': (6, 12), 'K3': (12, 20)}[source[:2]]
            self.assertTrue(lo <= level <= hi, source)

    @unittest.skipUnless(REGISTER.is_file(), 'sibling narrative checkout unavailable')
    def test_story_register(self):
        rows = re.findall(r'^\| (K[123]-S?\d\d) (.*?) \| (Main|Optional) \| (.*?) \| (.*?) \|',
                          REGISTER.read_text(), re.M)
        actual = [(source, title, 'Main' if main else 'Optional',
                   ('Urodan via ' if source == 'K2-05' else '') + NAMES[giver], NAMES[receiver])
                  for source, title, _, main, giver, receiver, *_ in QUESTS]
        self.assertEqual(actual, rows)

    def test_binding_integrity(self):
        self.assertFalse(CONTACTS.keys() & RESIDENTS.keys())
        for slug, alias in ALIASES.items():
            self.assertEqual(NAMES[slug], NAMES[alias])
        for name, _, _, _, female, greeting in CONTACTS.values():
            self.assertLessEqual(len(name.encode()), 64)
            self.assertIsInstance(female, bool)
            self.assertLessEqual(len(greeting.encode()), 512)
        people, groups, items = set(), set(), set()
        for source, _, _, _, giver, receiver, description, steps in QUESTS:
            people.update((giver, receiver))
            self.assertLessEqual(len(description.encode()), 480)
            self.assertTrue(0 < len(steps) <= 8)
            for step in steps:
                kind, *args = step
                self.assertIn(kind, ('talk', 'either', 'visit', 'pickup', 'kill'))
                if kind in ('talk', 'either'):
                    people.add(args[0])
                    replies = args[1] if kind == 'either' else [args[1:]]
                    self.assertEqual(len(replies), 2 if kind == 'either' else 1)
                    for label, reply in replies:
                        self.assertLessEqual(len(label.encode()), 96)
                        self.assertLessEqual(len(reply.encode()), 480)
                else:
                    self.assertLessEqual(len(args[-1].encode()), 96)
                if kind == 'pickup':
                    self.assertIs(step, steps[-1])
                    self.assertLessEqual(len(args[2].encode()), 45)
                    items.add(source)
                if kind == 'kill':
                    group, count, _ = args
                    self.assertTrue(80001 <= group <= 80999)
                    self.assertGreater(count, 0)
                    if GROUPS[group][-1]:
                        self.assertEqual(count, 1)
                    groups.add(group)
        self.assertEqual(items, {'K1-04', 'K1-06', 'K2-07', 'K3-03', 'K3-05'})
        self.assertEqual(groups, GROUPS.keys())
        self.assertEqual(people, NAMES.keys())

    def test_revelations(self):
        by_id = {q[0]: q[-1] for q in QUESTS}
        self.assertEqual(sum(s[2] for s in by_id['K1-01'] if s[0] == 'kill'), 6)
        self.assertEqual(len({s[1] for s in by_id['K1-07'] if s[0] == 'kill'}), 3)
        self.assertEqual(next(q[0] for q in QUESTS if 'Varokh' in str(q)), 'K1-05')
        self.assertEqual([key for key, steps in by_id.items() for s in steps
                          if s[0] == 'kill' and GROUPS[s[1]][0] == 'Varokh'], ['K3-07'])
        self.assertNotIn('conclave', str((QUESTS, CONTACTS, GROUPS)).lower())


if __name__ == '__main__':
    unittest.main()
