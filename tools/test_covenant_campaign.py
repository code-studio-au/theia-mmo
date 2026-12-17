"""Seven Roads adaptation contracts. Only the integration checks need sibling content."""
import hashlib
import tempfile
import unittest
from pathlib import Path

from covenant_campaign import (
    BASE, HOMELAND, LOCAL, OUTPUT, SOURCE, STORY, UNITS, Compiler,
    add_choice, inputs, load, write,
)


def contact():
    return dict(npc='theia.people.witness', start='start', nodes=[dict(id='start', choices=[])])


class StageContracts(unittest.TestCase):
    def setUp(self):
        self.compiler = Compiler.__new__(Compiler)
        self.witness = contact()
        self.compiler.actors = {'witness': self.witness}

    def test_retry_cannot_match_the_credited_interaction(self):
        goal, = self.compiler.translate('Q012', 'shipment', 'shipment.o1', [
            'check', 'witness', 'Identify the shipment',
            [['Correct', 'Well spotted.'], ['First guess', 'Look again.'], ['Second guess', 'Check the date.']]])
        first = self.witness['nodes'][0]['choices']
        self.assertEqual([c['requires_objective'] for c in first], [goal['id']]*3)
        self.assertEqual([c['id'] == goal['interaction'] for c in first], [False, False, True])
        self.assertEqual({c['next'] for c in first}, {n['id'] for n in self.witness['nodes'][1:]})

    def test_reply_lengths_are_byte_bounded(self):
        with self.assertRaises(ValueError):
            add_choice(self.witness, 'answer', 'é'*49, 'answer', 'objective')
        self.assertEqual(len(self.witness['nodes']), 1)

    def test_player_decision_has_two_valid_outcomes(self):
        goals = self.compiler.translate('Q015', 'bridge', 'bridge.o4', [
            'either', 'witness', 'Set a priority', [['Grain', 'Grain first.'], ['Tools', 'Tools first.']]])
        self.assertEqual(len({g['interaction'] for g in goals}), 2)
        self.assertEqual({g['id'] for g in goals},
                         {c['requires_objective'] for c in self.witness['nodes'][0]['choices']})

    def test_registry_does_not_accept_a_local_alias_or_a_changed_prerequisite(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            registry = dict(schema=1, human={'Q001': dict(title='Opening', runtime_id='opening',
                            prerequisite_runtime_ids=[])}, other={}, transfer_playtest_credit=False,
                            playtest={'errand': {}})
            plan = dict(quests=[dict(campaign_reference='Q001', title='Opening',
                                      eligibility=dict(prerequisite_quest_refs=[]))])
            write(root/'Human_1_80_Current_Quest_Authoring_Manifest.json', plan)
            path = root/'Seven_Roads_Quest_Bindings.json'
            write(path, registry)
            inputs(root)
            for change in [dict(runtime_id='errand'), dict(prerequisite_runtime_ids=['errand']),
                           dict(title='Renamed')]:
                write(path, registry | {'human': {'Q001': registry['human']['Q001'] | change}})
                with self.assertRaises(ValueError):
                    inputs(root)


    def test_four_homeland_finales_have_stable_distinct_runtime_ids(self):
        """Guard the source finale mappings; this is not runtime race admission."""
        import covenant_quests_dwarf as dwarf
        import covenant_quests_aelari as aelari
        import covenant_quests_korrath as korrath

        expected = {
            'dwarf': ('DW-M24', 'theia.quest.dwarven.launch.dw-m24'),
            'aelari': ('AE1-18', 'theia.quest.aelari.launch.ae1-18'),
            'korrath': ('K3-08', 'theia.quest.korrath.launch.k3-08'),
        }
        for pack in (dwarf, aelari, korrath):
            mains = [ref for ref, _title, _level, mandatory, *_ in pack.QUESTS if mandatory]
            finale_ref, finale_id = expected[pack.RACE]
            self.assertEqual(mains[-1], finale_ref)
            nation = 'dwarven' if pack.RACE == 'dwarf' else pack.RACE
            self.assertEqual(f'theia.quest.{nation}.launch.{mains[-1].lower()}', finale_id)
        self.assertEqual(len({value[1] for value in expected.values()}), 3)

    def test_all_authored_jobs_and_locations_have_one_assignment(self):
        sites = load(SOURCE/'locations.json').keys() | {'entry', 'sorn', 'quay'}
        found = set()
        for pack in ('millhaven', 'stoneford', 'valecrown', 'tidehold', 'regions'):
            for ref, (_, _, _, *tasks) in load(SOURCE/f'{pack}.json').items():
                self.assertNotIn(ref, found)
                found.add(ref)
                for kind, target, *_ in tasks:
                    if kind in ('visit', 'enemy', 'boss', 'wolf', 'pickup'):
                        self.assertIn(target, sites)
        self.assertEqual(found, {f'Q{i:03}' for i in range(1, 37)} | {
            'DW-M01', 'DW-M02', 'DW-O-S4', 'AE1-B02', 'AE1-B03', 'AE1-R02', 'AE1-R04'})


@unittest.skipUnless((OUTPUT/'playtest/population-export.json').is_file() and STORY.is_dir(),
                     'requires the authoring checkout and exported local story realm')
class CampaignExport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry, cls.bindings, cls.human = inputs(STORY)
        cls.audit = load(OUTPUT/'campaign-bindings.json')
        cls.package = OUTPUT/'playtest'
        cls.data = cls.package/'world/gameplay'
        cls.jobs = {q['id']: q for q in load(cls.data/'quest.json')['quests']}

    def test_every_story_assignment_matches_the_title_dependencies_and_source_order(self):
        self.assertEqual(len(self.jobs), 75)
        self.assertEqual(len(self.audit['campaign']), 43)
        self.assertEqual(len({q['title'] for q in self.jobs.values()}), len(self.jobs))
        self.assertEqual(self.audit['main'], [*HOMELAND, 'Q035', 'Q036'])
        prior = []
        for ref in self.audit['main']:
            link = self.bindings[ref]
            self.assertEqual(link['prerequisite_runtime_ids'], prior[-1:])
            prior.append(link['runtime_id'])
        for ref, audit in self.audit['campaign'].items():
            link = self.bindings[ref]
            self.assertEqual(link['runtime_id'], audit['id'])
            q = self.jobs[audit['id']]
            self.assertEqual(q['title'], link['title'])
            self.assertEqual(q['prerequisites'], link['prerequisite_runtime_ids'])
            self.assertTrue(set(q['prerequisites']).isdisjoint(self.registry['playtest']))
            if ref in self.human:
                self.assertEqual([r['source'] for r in audit['source_actions']],
                                 [s['objectives'][0]['objective_id'] for s in self.human[ref]['stages']])

    def test_shipped_job_content_stays_separate(self):
        base = BASE/'gameplay/quest.json'
        self.assertEqual(hashlib.sha256(base.read_bytes()).hexdigest(), self.registry['playtest_quest_sha256'])
        for original in load(base)['quests']:
            key = original['id']
            if key in LOCAL:
                original.update(title=LOCAL[key], version=original['version']+1)
            self.assertEqual(self.jobs[key], original)

    def test_guards_pickups_and_harbour_placements(self):
        def goals(ref):
            return [o for s in self.jobs[self.bindings[ref]['runtime_id']]['stages'] for o in s['objectives']]
        for ref, (number, _) in (UNITS | {'Q030': (93030, 'Captain Sorn')}).items():
            self.assertEqual([o['creature'] for o in goals(ref) if o['kind'] == 'kill'],
                             [f'theia.foe.group.{number}'])
        self.assertEqual(sum(o['kind'] == 'possess_item' and o['consume_on_turn_in']
                             for ref in self.audit['campaign'] for o in goals(ref)), 5)
        report = load(self.package/'population-export.json')['population_export']
        self.assertEqual(report['field']['skipped'], 0)
        self.assertTrue(all(report['field']['enemy_patrol_radii_metres']))
        self.assertIn('Tidehold', {p['name'] for p in load(OUTPUT/'map/overview.json')['landmarks']})
        self.assertEqual(len(load(self.data/'dialogue.json')['contacts']), 245)


if __name__ == '__main__':
    unittest.main()
