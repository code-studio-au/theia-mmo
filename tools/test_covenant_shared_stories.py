"""Local quest coverage and authored-world binding checks."""
from collections import Counter
import math
import os
from pathlib import Path
import unittest

from covenant_continent import CURRENT_DRAFT, FULL, SITES
from covenant_library import read
from covenant_shared_stories import GROUPS, QUESTS, install


REALM = Path(os.environ.get('THEIA_COVENANT_DRAFT', FULL / CURRENT_DRAFT))
IDS = {'theia.covenant.' + key for key, *_ in QUESTS}


class SharedStories(unittest.TestCase):
    def test_six_independent_local_stories(self):
        codes = [key.split('.')[0] for key, *_ in QUESTS]
        self.assertCountEqual(codes, [f's{i}' for i in range(3, 9)])
        counts = Counter()
        contacts = {}
        for key, title, start, end, description, steps in QUESTS:
            code = key.split('.')[0]
            people = {start, end}
            self.assertLessEqual(len(steps), 8)
            self.assertLessEqual(len(description.encode()), 480)
            for index, op in enumerate(steps):
                counts[op[0]] += 1
                if op[0] in ('visit', 'pickup'):
                    self.assertLess(math.dist(SITES[code.upper()], op[1:3]), 100)
                    self.assertLessEqual(len(op[-1].encode()), 80)
                    if op[0] == 'pickup':
                        self.assertEqual(index, len(steps) - 1)
                        self.assertLessEqual(len(op[3].encode()), 45)
                elif op[0] == 'kill':
                    self.assertIn(op[1], GROUPS)
                    self.assertEqual(op[2], 1)
                else:
                    self.assertIn(op[0], ('talk', 'either'))
                    people.add(op[1])
                    choices = op[2] if op[0] == 'either' else [op[2:]]
                    if op[0] == 'either':
                        self.assertEqual(len(set(choices)), 2)
                    for button, answer in choices:
                        self.assertLessEqual(len(button.encode()), 96)
                        self.assertLessEqual(len(answer.encode()), 480)
            self.assertEqual(len(people), 4, title)
            for slug in people:
                self.assertTrue(slug.startswith(code + '-'), slug)
                contacts[slug] = dict(npc='theia.people.' + slug)
        self.assertEqual(counts['pickup'], 2)
        self.assertLessEqual(counts['visit'] + counts['pickup'] + counts['kill'], 17)
        self.assertLessEqual(sum(counts.values()) + counts['either'], 32)

        # Exercise the stage adapter independently of the local asset cache.
        journal = []
        plan = dict(local=['existing'])
        install(journal, contacts, plan, lambda qid, oid, op: [op])
        self.assertEqual(set(plan['local']), IDS | {'existing'})
        self.assertEqual(set(plan), {'local'})
        for job, (*_, steps) in zip(journal, QUESTS, strict=True):
            self.assertEqual(job['prerequisites'], [])
            self.assertEqual(job['repeat_policy'], 'once')
            self.assertEqual(job['credit_scope'], 'character')
            cursor = job['start_stage']
            for stage, op in zip(job['stages'], steps, strict=True):
                self.assertEqual(stage['id'], cursor)
                self.assertEqual(stage['objectives'], [op])
                self.assertEqual(stage['completion'], dict(kind='at_least', count=1)
                                 if op[0] == 'either' else dict(kind='all'))
                cursor = stage['next']
            self.assertIsNone(cursor)

    @unittest.skipUnless((REALM / 'homeland-sites.json').exists(), 'requires the expanded realm')
    def test_installed_jobs_on_public_routes(self):
        plan = read(REALM / 'campaign-bindings.json')
        self.assertTrue(IDS.issubset(plan['local']))
        for route in plan['homelands'].values():
            self.assertTrue(IDS.isdisjoint(route['order']))
        world = read(REALM / 'realm.zone.json')
        groups = {g['id']: g for g in world['spawn_groups'] if g['enabled']}
        files = REALM / 'gameplay'
        quests = {q['id']: q for q in read(files / 'quest.json')['quests']}
        areas = {o: a for a in world['quest_areas'] for o in a['map_objectives']}
        rewards = {r['ground']['quest']: r for r in read(files / 'rewards.json')['rewards']
                   if r.get('ground')}
        for key, *_, steps in QUESTS:
            qid = 'theia.covenant.' + key
            for stage, op in zip(quests[qid]['stages'], steps, strict=True):
                objectives = stage['objectives']
                self.assertEqual(len(objectives), 2 if op[0] == 'either' else 1)
                first = objectives[0]
                if op[0] in ('talk', 'either'):
                    for obj in objectives:
                        self.assertEqual(obj['npc'], 'theia.people.' + op[1])
                    continue
                area = areas[first['id']]
                centre = [(u+v)/2 for u, v in zip(area['min'][::2], area['max'][::2])]
                if op[0] == 'kill':
                    self.assertEqual(first['creature'], f'theia.foe.group.{op[1]}')
                    self.assertEqual(groups[op[1]]['model'], GROUPS[op[1]][3])
                    self.assertLess(math.dist(centre, GROUPS[op[1]][1:3]), 8)
                else:
                    self.assertLess(math.dist(centre, op[1:3]), 4)
                    if op[0] == 'pickup':
                        self.assertTrue(first['consume_on_turn_in'])
                        self.assertEqual(rewards[qid]['grants'][0]['item'], first['item'])
                        self.assertEqual(rewards[qid]['ground']['position'][::2], centre)


if __name__ == '__main__':
    unittest.main()
