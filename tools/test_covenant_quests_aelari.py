"""Check The First Hunt's editorial bindings without modifying a game package."""
from collections import Counter
import json
from pathlib import Path
import re
import unittest

from covenant_continent import CURRENT_DRAFT, FULL
from covenant_quests_aelari import ALIASES, CONTACTS, GROUPS, OPTIONAL_PREREQUISITES, QUESTS


ROOT = Path(__file__).resolve().parents[1]
STORY = ROOT.parent / 'theia-story/Theia'
SCRIPT = STORY / 'Campaigns/Aelari_1_20_NPC_Dialogue_Scripts.md'
REGISTER = STORY / 'Characters/Aelari_1_20_Zone_NPC_Register.md'
STAGED = FULL / CURRENT_DRAFT / 'realm.zone.json'


class FirstHunt(unittest.TestCase):
    def test_sequence_and_independent_work(self):
        main = [q for q in QUESTS if q[3]]
        self.assertEqual([q[0] for q in main], [f'AE1-{i:02}' for i in range(1, 19)])
        self.assertEqual(Counter(q[0][4] for q in QUESTS if not q[3]), {'B': 5, 'R': 6, 'S': 5})
        self.assertEqual(len({q[0] for q in QUESTS}), 34)
        self.assertEqual(len({q[1] for q in QUESTS}), 34)
        self.assertEqual([q[2] for q in main], sorted(q[2] for q in main))
        self.assertEqual((main[0][2], main[-1][2]), (1, 20))
        self.assertEqual(OPTIONAL_PREREQUISITES, {
            'AE1-R01': 'AE1-06', 'AE1-S01': 'AE1-11', 'AE1-S02': 'AE1-S01',
            'AE1-S03': 'AE1-11', 'AE1-S04': 'AE1-S03',
        })
        self.assertEqual([main[i-1][5] for i in (3, 7, 13)], ['talan', 'thaelis', 'a3-lethiel'])
        self.assertEqual(main[-2][5], main[-1][4])
        self.assertEqual(ALIASES[main[-1][5]], 'talan')
        self.assertNotIn('kill', {step[0] for q in main[-7:] for step in q[-1]})

    def test_limits_and_objectives(self):
        self.assertLess(len(CONTACTS), 25)
        assigned = set()
        for name, x, z, _, _, greeting in CONTACTS.values():
            self.assertLessEqual(len(name.encode()), 64)
            self.assertLessEqual(len(greeting.encode()), 512)
        for ref, _, _, _, giver, turn_in, summary, steps in QUESTS:
            self.assertLessEqual(len(summary.encode()), 480, ref)
            self.assertTrue(2 <= len(steps) <= 8, ref)
            assigned.update((giver, turn_in))
            for step in steps:
                kind = step[0]
                self.assertIn(kind, ('visit', 'talk', 'either', 'pickup', 'kill'))
                if kind in ('talk', 'either'):
                    assigned.add(step[1])
                    options = [step[2:]] if kind == 'talk' else step[2]
                    for label, reply in options:
                        self.assertLessEqual(len(label.encode()), 96, ref)
                        self.assertLessEqual(len(reply.encode()), 480, ref)
                else:
                    self.assertLessEqual(len(step[-1].encode()), 96, ref)
                if kind == 'pickup':
                    self.assertEqual(step, steps[-1])
                    self.assertLessEqual(len(step[3].encode()), 45)
                elif kind == 'kill':
                    self.assertIn(step[1], GROUPS)
        self.assertFalse(CONTACTS.keys() - assigned)
        self.assertEqual(next(q for q in QUESTS if q[0] == 'AE1-B03')[-1][-1][3], 'Empty medicine jars')

    @unittest.skipUnless(SCRIPT.exists() and REGISTER.exists(), 'Needs adjacent story repository')
    def test_all_story_ids_titles_contacts_and_order(self):
        headings = re.findall(r'^### (AE1-\w+) — (.+)$', SCRIPT.read_text(), re.M)
        self.assertEqual([q[:2] for q in QUESTS], headings)
        rows = [tuple(cell.strip() for cell in line.split('|')[1:5])
                for line in REGISTER.read_text().splitlines() if line.startswith('| AE1-')]

        def person(key):
            return CONTACTS[key][0].split(' - ')[0] if key in CONTACTS else key.removeprefix('a3-').title()

        self.assertEqual([(f'{ref} {title}', 'Main' if main else 'Optional', person(giver), person(turn))
                          for ref, title, _, main, giver, turn, *_ in QUESTS], rows)

    @unittest.skipUnless(STAGED.exists(), 'Needs a local full realm')
    def test_current_contacts_and_models(self):
        doc = json.loads(STAGED.read_bytes())
        contacts = {m['definition'].rsplit('.', 1)[-1] for m in doc['markers'] if m['kind'] == 'npc'}
        used = {who for q in QUESTS for who in q[4:6]}
        used.update(s[1] for q in QUESTS for s in q[-1] if s[0] in ('talk', 'either'))
        self.assertFalse((used | set(ALIASES.values())) - contacts - CONTACTS.keys())
        models = {g.get('model') for g in doc['spawn_groups']}
        self.assertFalse({row[3] for row in GROUPS.values()} - models)


if __name__ == '__main__':
    unittest.main()
