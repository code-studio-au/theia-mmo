"""Public Seven Roads coverage must come from matching, independent captures."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from covenant_playtest_evidence import Capture, aggregate


def write(path, value):
    path.write_text(json.dumps(value), encoding='utf-8')


class Evidence(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name)
        self.quest = base / 'quest.json'
        quests = [
            dict(id=key, title=title, version=1, giver='guide', turn_in='guide', experience=20,
                 prerequisites=requires, stages=[dict(id='end', objectives=[dict(id='task', required=2)])])
            for key, title, requires in [('one', 'First', []), ('two', 'Second', ['one'])]
        ]
        write(self.quest, dict(id='test', revision=3, quests=quests))
        self.capture = Capture('2026-12-17', 'd0849688', '0.1.0.16', 'R9',
                               sha256(self.quest.read_bytes()).hexdigest(), world='test')
        write(base / 'quest_item_rewards.json',
              dict(quest_catalog='test', rewards=[dict(quest='two', grants=[dict(count=4)])]))
        write(base / 'progression.json', dict(kill_rewards=[dict(creature='foe', experience=5)]))
        self.runs = [base / 'starter', base / 'roads']
        for epoch, root in enumerate(self.runs, 1):
            root.mkdir()
            write(root / 'results.json', [
                dict(id=q['id'], title=q['title'], status='Completed', stages=1, objectives=1,
                     xp=20, tokens=4 * n, journal_revision=n + 5, total_xp=25 + 20 * n)
                for n, q in enumerate(quests)
            ])
            journal = dict(schema=1, catalog='test', catalog_revision=3, quests=[
                dict(quest=q['id'], status='completed', stage='end', definition_version=1,
                     objectives=[dict(objective='task', count=2)]) for q in quests
            ])
            write(root / 'snapshot.json', dict(
                journal=list(json.dumps(journal).encode()), xp=45, revision=6,
                bag=dict(revision=3, slots=['private loot'])))
            header = 'world_package content_id=test revision=1 collision_verified=true\n'
            (root / 'play.log').write_text(
                header + 'Accept First at guide\n'
                f'Kill 1 KillEvent {{ epoch: WorldEpoch({epoch}), creature: ContentId("foe") }}\n'
                'TurnIn First at guide\nPASS First (+20 XP +0 tokens), 25 XP\n'
                'Accept Second at guide\nTurnIn Second at guide\nPASS Second (+20 XP +4 tokens), 45 XP\n'
                'Finished 1 kills, 0 deaths, 45 XP, 33 ticks, 2 completions\n')
            (root / 'reload.log').write_text(
                header + 'Database restart verified 2 completed 45 XP, bag revision 3, journal revision 6\n')

    def report(self):
        return aggregate(self.quest, self.runs, self.capture)

    def test_only_public_fields_and_unique_objectives_across_runs(self):
        passed = {'done': 2, 'total': 2}
        self.assertEqual(self.report(), dict(
            schema=1, tested='2026-12-17', revision='d0849688', client='0.1.0.16', realm='R9',
            catalogueSha256=self.capture.digest, quests=passed, objectives=passed, restarts=passed))

    def test_reject_changed_catalogue_even_if_titles_match(self):
        self.quest.write_text(self.quest.read_text().replace('guide', 'different'))
        with self.assertRaisesRegex(ValueError, 'SHA-256'):
            self.report()

    def test_reject_duplicate_simulation_under_a_different_path(self):
        (self.runs[1] / 'play.log').write_bytes((self.runs[0] / 'play.log').read_bytes())
        with self.assertRaisesRegex(ValueError, 'Duplicate simulation'):
            self.report()

    def test_reject_consistent_but_wrong_world(self):
        for filename in ('play.log', 'reload.log'):
            path = self.runs[0] / filename
            path.write_text(path.read_text().replace('content_id=test', 'content_id=other'))
        with self.assertRaisesRegex(ValueError, 'World check'):
            self.report()

    def test_reject_changed_or_missing_receipts(self):
        path = self.runs[0] / 'results.json'
        original = path.read_bytes()
        for field, value in [('id', 'one'), ('status', 'Failed'), ('objectives', 3),
                             ('tokens', 5), ('xp', 15), ('total_xp', 44), ('journal_revision', 7)]:
            with self.subTest(field=field):
                receipts = json.loads(original)
                receipts[-1][field] = value
                write(path, receipts)
                with self.assertRaises(ValueError):
                    self.report()
        write(path, json.loads(original)[:-1])
        with self.assertRaisesRegex(ValueError, 'Quest receipts'):
            self.report()
        write(path, json.loads(original)[::-1])
        with self.assertRaisesRegex(ValueError, 'Prerequisite'):
            self.report()

    def test_reject_incomplete_objective_even_with_completed_receipt(self):
        path = self.runs[1] / 'snapshot.json'
        snapshot = json.loads(path.read_bytes())
        journal = json.loads(bytes(snapshot['journal']))
        journal['quests'][0]['objectives'][0]['count'] = 1
        snapshot['journal'] = list(json.dumps(journal).encode())
        write(path, snapshot)
        with self.assertRaisesRegex(ValueError, 'objective progress'):
            self.report()

    def test_reject_unverified_or_failed_runs(self):
        for filename, before, after in [
            ('play.log', 'Accept First', 'FAIL other\nAccept First'),
            ('play.log', 'guide', 'another'),
            ('play.log', '2 completions', '1 completions'),
            ('play.log', 'WorldEpoch(1)', 'WorldEpoch(?)'),
            ('reload.log', 'bag revision 3', 'bag revision 1'),
            ('reload.log', 'Database restart', 'Error: failed\nDatabase restart'),
        ]:
            with self.subTest(filename=filename, change=before):
                path = self.runs[0] / filename
                original = path.read_text()
                path.write_text(original.replace(before, after))
                with self.assertRaises(ValueError):
                    self.report()
                path.write_text(original)
