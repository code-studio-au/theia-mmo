"""Covenant story coverage, level curves and installed objective references."""
from collections import Counter
import os
from pathlib import Path
import unittest

import covenant_quests_aelari as aelari
import covenant_quests_dwarf as dwarf
import covenant_quests_korrath as korrath
from covenant_continent import CURRENT_DRAFT, FULL
from covenant_homelands import adapt_millhaven_bounties, experience, install_shared_summons
from covenant_guides import GUIDES, DECISIONS
from covenant_waystations import STOPS
from covenant_library import read
from covenant_wardrobe import WIRE


REALM = Path(os.environ.get('THEIA_COVENANT_DRAFT',FULL/CURRENT_DRAFT))
EXPECTED = {'human':(19,15),'dwarf':(24,16),'aelari':(18,16),'korrath':(24,16)}


class Register(unittest.TestCase):
    def test_bounty_text_matches_realm_wide_kill_selectors(self):
        quests = []
        for slug, kind, count in [('split-sacks', 'enemy', 3), ('camp-bounty', 'boss', 1)]:
            goal = dict(kind='kill', creature='theia.foe.' + kind, required=count)
            quests.append(dict(id='theia.covenant.' + slug, version=1,
                               stages=[dict(objectives=[goal])]))
        catalog = dict(quests=quests, revision=5)
        adapt_millhaven_bounties(catalog)
        self.assertEqual(catalog['revision'], 6)
        for quest, kind, count in zip(quests, ('enemy', 'boss'), (3, 1)):
            self.assertEqual(quest['version'], 1)
            goal = quest['stages'][0]['objectives'][0]
            self.assertIn('realm', quest['description'])
            self.assertIn('realm', goal['label'])
            self.assertEqual((goal['kind'], goal['creature'], goal['required']),
                             ('kill', 'theia.foe.' + kind, count))
        goal['creature'] = 'theia.foe.group.61000'
        with self.assertRaisesRegex(ValueError, 'camp-bounty'):
            adapt_millhaven_bounties(catalog)

    def test_curve_discards_no_level_budget(self):
        curve = [0,100,250,425,650,900,1200,1550,1950,2400,
                 2900,3450,4050,4700,5400,6150,6950,7800,8700,9650]
        for pack in dwarf,aelari,korrath:
            grants = list(experience(pack.QUESTS,curve))
            self.assertEqual((len(grants),len(pack.QUESTS)-len(grants)),EXPECTED[pack.RACE])
            self.assertEqual(grants[0],curve[1])
            self.assertTrue(all(0<=n<=1000 for n in grants))
            self.assertEqual(sum(grants),curve[-1])

    def test_post_and_encounter_ids_do_not_alias(self):
        for key in ['CONTACTS','GROUPS']:
            keys = Counter(k for mod in [dwarf,aelari,korrath] for k in getattr(mod,key))
            self.assertEqual(max(keys.values()),1)


@unittest.skipUnless((REALM/'homeland-sites.json').exists(),'requires the full homeland draft')
class Campaign(unittest.TestCase):
    def test_journal_guides_and_correctable_choices(self):
        zone = read(REALM/'realm.zone.json')
        people = {m['definition']:m for m in zone['markers'] if m['kind']=='npc'}
        destinations = {m['id']:m for m in zone['markers'] if m['kind']=='quest'}
        quests = {q['id']:q for q in read(REALM/'gameplay/quest.json')['quests']}
        order = read(REALM/'campaign-bindings.json')
        for key,name,_,home,end,stop,*_ in GUIDES:
            q = quests['theia.covenant.'+key]
            self.assertIn(q['id'],order['local'])
            self.assertTrue(all(q['id'] not in race['order'] for race in order['homelands'].values()))
            stage, = q['stages']
            goal, = stage['objectives']
            self.assertEqual(goal['kind'],'follow_npc')
            self.assertEqual({q['giver'],q['turn_in']},{goal['npc']})
            guide = people[goal['npc']]
            self.assertEqual(guide['name'],name)
            self.assertEqual(tuple(guide['position'][::2]),home)
            target = destinations[goal['travel']['destination']]
            self.assertEqual((target['name'],tuple(target['position'][::2])),(stop,end))
        for code in STOPS:
            self.assertIn('theia.people.road-stop-'+code.lower(),people)
        choices = {a['id']:a for c in read(REALM/'gameplay/dialogue.json')['contacts']
                   for node in c['nodes'] for a in node['choices']}
        attempts = 0
        for q in quests.values():
            for stage in q['stages']:
                for o in stage['objectives']:
                    if o['kind']!='npc_interaction':
                        continue
                    right = choices[o['interaction']]
                    key = (o['npc'].rsplit('.',1)[-1],right['label'])
                    if key in DECISIONS:
                        hint = choices[o['id']+'.retry-1']
                        self.assertEqual(hint['requires_objective'],o['id'])
                        self.assertNotEqual(right['next'],hint['next'])
                        self.assertNotIn(right['label'],o['label'])
                        attempts += 1
        self.assertEqual(attempts,len(DECISIONS))

    def test_independent_ordered_paths_and_unique_names(self):
        data = REALM/'gameplay'
        index = read(REALM/'campaign-bindings.json')
        quests = {q['id']:q for q in read(data/'quest.json')['quests']}
        cap = read(data/'progression.json')['level_thresholds'][-1]
        self.assertEqual(len(quests), 194 if "expeditions" in index else 192)
        done = set()
        for race,(main,extra) in EXPECTED.items():
            route = index['homelands'][race]
            self.assertEqual(WIRE['races'][route['appearance']['race']]['id'],race)
            self.assertEqual(len(route['order']),main+extra)
            self.assertEqual(len(route['main']),main)
            seen = set()
            for key in route['order']:
                self.assertNotIn(key,done)
                self.assertLessEqual(set(quests[key]['prerequisites']),seen,key)
                seen.add(key)
                done.add(key)
            main_set = set(route['main'])
            self.assertLessEqual(main_set,seen)
            self.assertEqual(sum(quests[k]['experience'] for k in main_set),cap,race)
            for key in main_set:
                self.assertLessEqual(set(quests[key]['prerequisites']),main_set,key)
        self.assertEqual(len(done),148)
        for pack in dwarf,aelari,korrath:
            for ref,title,*_ in pack.QUESTS:
                self.assertEqual(quests[index['campaign'][ref]['id']]['title'],title)

    def test_summons_has_one_local_delivery_per_finale_and_one_briefing(self):
        plan = read(REALM/'campaign-bindings.json')
        catalog = read(REALM/'gameplay/quest.json')
        dialogue = read(REALM/'gameplay/dialogue.json')
        # A retained v5 export is also a valid input to the isolated upgrade check.
        if catalog['schema'] == 5:
            install_shared_summons(catalog, dialogue, plan)
        self.assertEqual(catalog['schema'], 7 if 'expeditions' in plan else 6)
        quests = {q['id']: q for q in catalog['quests']}
        self.assertEqual(len(quests), 194 if "expeditions" in plan else 192)
        shared = ['theia.quest.human.launch.0035', 'theia.quest.human.launch.0036']
        summons, briefing = (quests[key] for key in shared)
        self.assertEqual(summons['prerequisites'], [])
        self.assertEqual(briefing['prerequisites'], shared[:1])
        self.assertEqual(summons['version'], 2)
        self.assertEqual(summons['turn_in'], 'theia.people.amabel')
        self.assertEqual(summons['start_stage'], shared[0]+'.s2')
        self.assertEqual(summons['race_finales'], {
            'human': 'theia.quest.human.launch.0031', 'dwarf': 'theia.quest.dwarven.launch.dw-m24',
            'aelari': 'theia.quest.aelari.launch.ae1-18', 'korrath': 'theia.quest.korrath.launch.k3-08'})
        contacts = {c['npc']: c for c in dialogue['contacts']}
        for race, name in dict(human='Elara', dwarf='Torven', aelari='Talan', korrath='Dromak').items():
            route = plan['homelands'][race]
            self.assertEqual(route['main'][-1], summons['race_finales'][race])
            self.assertEqual(route['shared'], shared)
            npc = quests[route['main'][-1]]['turn_in']
            self.assertIn(name, contacts[npc]['name'])
            self.assertEqual(plan['campaign']['Q035']['delivery']['contacts'][race], npc)
        self.assertEqual(len(set(summons['race_acknowledgements'].values())), 4)
        self.assertNotIn(shared[0]+'.o1', str(dialogue))
        with self.assertRaises(ValueError):
            install_shared_summons(catalog, dialogue, plan)

    def test_sites_and_action_bindings(self):
        world = read(REALM/'realm.zone.json')
        markers = {p['definition']:p for p in world['markers'] if p['kind']=='npc'}
        groups = {g['id']:g for g in world['spawn_groups'] if g['enabled']}
        source = REALM/'gameplay'
        actors = {c['npc']:c for c in read(source/'dialogue.json')['contacts']}
        self.assertEqual(markers.keys(),actors.keys())
        self.assertEqual(sum(not k.startswith('theia.people.ashen-') for k in markers),584)
        for key,c in actors.items():
            self.assertEqual(c['name'],markers[key]['name'])
            self.assertEqual(markers[key]['npc']['appearance']['schema'],4)
        area = {a['definition']:a for a in world['quest_areas']}
        links = {o for a in area.values() for o in a['map_objectives']}
        items = {r['ground']['quest'] for r in read(source/'rewards.json')['rewards'] if r.get('ground')}
        for q in read(source/'quest.json')['quests']:
            for s in q['stages']:
                for o in s['objectives']:
                    if o.get('creature','').startswith('theia.foe.group.'):
                        group = groups[int(o['creature'].rsplit('.',1)[1])]
                        self.assertGreaterEqual(group['target_alive'],o['required'])
                        self.assertIn(o['id'],links)
                    if o['kind']=='reach_area':
                        self.assertIn(o['area'],area)
                    if o['kind']=='possess_item' and q['id'].startswith('theia.quest.'):
                        self.assertIn(q['id'],items)
                    if o['kind']=='npc_interaction':
                        self.assertIn(o['interaction'],[c['id'] for n in actors[o['npc']]['nodes']
                                                        for c in n['choices']])


if __name__=='__main__':
    unittest.main()
