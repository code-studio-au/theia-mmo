"""Validate the Dwarven campaign independently of the shared compiler."""
from collections import Counter
from pathlib import Path
import re
import unittest

from covenant_quests_dwarf import ALIASES, CONTACTS, GROUPS, QUESTS


STORY = Path(__file__).resolve().parents[2]/'theia-story/Theia'
SOURCE = STORY/'Campaigns/Dwarves_1_20_Campaign.md'
REGISTER = STORY/'Characters/Dwarven_1_20_Zone_NPC_Register.md'
PEOPLE = {
    'borin': 'Borin', 'dagna': 'Dagna', 'torven': 'Torven',
    'd3-bromund': 'High Thane Bromund', 'd3-brynja': 'Brynja Flintwake',
    'd3-harek': 'Captain Harek', 'd3-rurik': 'Rurik Anvilmark', 'd3-aldrun': 'Historian Aldrun',
}


class DwarfOpening(unittest.TestCase):
    def test_route_and_hand_off(self):
        self.assertEqual([q[0] for q in QUESTS if q[3]], [f'DW-M{i:02}' for i in range(1, 25)])
        self.assertEqual([q[2] for q in QUESTS if q[3]],
                         [*range(1, 8), 7, *range(8, 15), 14, 15, 15, 16, 17, 18, 18, 19, 20])
        self.assertEqual(len({q[0] for q in QUESTS}), 40)
        self.assertEqual(len(QUESTS), 40)
        by_ref = {q[0]: q for q in QUESTS}
        self.assertEqual(by_ref['DW-M01'][4], 'borin')
        self.assertEqual(by_ref['DW-M16'][5], 'd3-bromund')
        self.assertEqual(by_ref['DW-M24'][4:6], ('d3-bromund', 'torven'))
        self.assertFalse(any(step[0] in ('pickup', 'kill') for step in by_ref['DW-M15'][-1]))
        self.assertIn(('kill', 81018, 1, 'Defeat Commander Varek'), by_ref['DW-M23'][-1])
        self.assertEqual(GROUPS[81018][0], 'Commander Varek')
        self.assertTrue(GROUPS[81018][-1])

    @unittest.skipUnless(SOURCE.exists() and REGISTER.exists(), 'requires sibling story checkout')
    def test_story_ids_titles_levels_and_endpoints(self):
        headings = re.findall(r'^### (DW-[\w-]+) — (.+?) \(level (\d+)(, optional)?\)$',
                              SOURCE.read_text(), re.MULTILINE)
        self.assertEqual([q[:4] for q in QUESTS],
                         [(ref, title, int(level), not opt) for ref, title, level, opt in headings])
        register = {line.split()[1]: [p.strip() for p in line.split('|')[3:5]]
                    for line in REGISTER.read_text().splitlines() if line.startswith('| DW-')}
        endpoints = PEOPLE | {k: row[0].split(' - ')[0].removeprefix('Thane ')
                              for k, row in CONTACTS.items()}
        for q in QUESTS:
            self.assertEqual([endpoints[k] for k in q[4:6]], register[q[0]], q[0])

    def test_interactions_and_credited_groups(self):
        known = set(PEOPLE) | set(CONTACTS) | {
            'gann', 'helva', 'road-otti', 'd2-ragnik', 'd2-bregan', 'd3-volda', 'd3-sten',
        }
        self.assertLess(len(CONTACTS), 25)
        self.assertTrue(ALIASES.keys() <= CONTACTS.keys())
        self.assertTrue(set(ALIASES.values()) <= known - ALIASES.keys())
        kills = Counter()
        for ref, _, level, _, start, end, description, steps in QUESTS:
            self.assertTrue({start, end} <= known)
            self.assertLessEqual(len(description.encode()), 480)
            self.assertGreaterEqual(len(steps), 2)
            for i, step in enumerate(steps):
                op = step[0]
                if op in ('talk', 'either'):
                    self.assertIn(step[1], known)
                    for label, response in (step[2] if op == 'either' else [step[2:]]):
                        self.assertLessEqual(len(label.encode()), 96)
                        self.assertLessEqual(len(response.encode()), 480)
                else:
                    self.assertIn(op, ('kill', 'visit', 'pickup'))
                    self.assertLessEqual(len(step[-1].encode()), 96)
                if op == 'pickup':
                    self.assertEqual(i, len(steps)-1)
                    self.assertLessEqual(len(step[3].encode()), 45)
                if op == 'kill':
                    group = step[1]
                    self.assertIn(group, range(81001, 82000))
                    self.assertEqual(step[2], 1)
                    kills[group] += 1
                    *_, model, boss = GROUPS[group]
                    self.assertEqual(model.endswith('.boss'), boss)
                    self.assertEqual(int(model.split('.')[3]), level, ref)
        self.assertEqual(kills, Counter(GROUPS.keys()))


if __name__ == '__main__':
    unittest.main()
