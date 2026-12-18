"""Compile a story-first Seven Roads editor draft from a reviewed R9 export.

The story repository is an authoring input. Both game processes read only
validated, exported runtime content. Never match a historical save by title.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from prepare_covenant_settlements import surface_sampler

ROOT = Path(__file__).resolve().parents[1]
STORY = ROOT.parent / 'theia-story/Theia/Campaigns'
SOURCE = ROOT / 'content/zones/covenant/campaign'
BASE = ROOT / 'build/covenant-realm/seven-roads-r9'
OUTPUT = BASE.with_name('seven-roads-story')
SHARED_IDS = {ref: f'theia.quest.human.launch.0{ref[1:]}' for ref in ('Q031', 'Q035', 'Q036')}
MAIN = (*range(1, 5), *range(9, 14), *range(18, 23), *range(27, 32))
HOMELAND = [f'Q{n:03}' for n in MAIN]
# R9 local work retains its own IDs and prerequisite chain. Avoid duplicate
# journal headings when an adaptation and its campaign counterpart coexist.
LOCAL = {
    'theia.covenant.at-the-crossing': 'The Freight Yard Receipt',
    'theia.covenant.three-books': 'The Quarry Consignment',
    'theia.covenant.the-quarry-bell': 'A Shift Overdue',
}
# A group's identity comes from the server's credited victim. The journal
# map points to the camp, and only that camp's named unit supplies credit.
UNITS = {'Q009': (61001, 'Cinder Goblin'), 'Q016': (62002, 'Cutpurse'),
         'Q026': (63012, 'Slate Oracle'), 'Q027': (63011, 'Hollow Seer')}
KILLS = {'enemy': 'theia.foe.enemy', 'wolf': 'theia.dev.training-creature'}
ROLES = ('dialogue', 'quest', 'quest_areas', 'items', 'rewards', 'gameplay.manifest')


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, doc):
    path.write_text(json.dumps(doc, ensure_ascii=False, separators=(',', ':')) + '\n',
                    encoding='utf-8')


def inputs(story):
    registry = load(story/'Seven_Roads_Quest_Bindings.json')
    plan = load(story/'Human_1_80_Current_Quest_Authoring_Manifest.json')
    human = {q['campaign_reference']: q for q in plan['quests']}
    bindings = registry['human'] | registry['other']
    if (registry['schema'] != 1 or registry['transfer_playtest_credit']
            or set(human) != set(registry['human']) or len(human) != len(plan['quests'])):
        raise ValueError('The campaign binding registry needs review')
    if 'Q035' in bindings and (
            any(bindings[ref]['runtime_id'] != qid for ref, qid in SHARED_IDS.items())
            or bindings['Q035']['race_completion_gate'] != dict(scope='human_route_only', finale_ref='Q031')
            or bindings['Q036']['prerequisite_runtime_ids'] != [SHARED_IDS['Q035']]):
        raise ValueError('Seven Roads summons bindings need review')
    keys = {b['runtime_id'] for b in bindings.values()}
    if len(keys) != len(bindings) or keys.intersection(registry['playtest']):
        raise ValueError('Campaign IDs alias a local job or another campaign entry')
    for ref, doc in human.items():
        link = bindings[ref]
        if doc['title'] != link['title']:
            raise ValueError(f'Changed editorial title for {ref}')
        if ref in {f'Q{i:03}' for i in range(1, 37)}:
            depends = doc['eligibility']['prerequisite_quest_refs']
            if ref == 'Q035':
                # This source draft contains only the Human main chain. The four-route
                # exporter replaces this edge once all four finale definitions exist.
                depends = [link['race_completion_gate']['finale_ref']]
            if link['prerequisite_runtime_ids'] != [bindings[r]['runtime_id'] for r in depends]:
                raise ValueError(f'Prerequisite mismatch at {ref}')
    return registry, bindings, human


def actor(zone, dialogue, height, key, row, number):
    name, x, z, yaw, model, greeting = row
    actors = {m['definition'].split('.')[-1]: m for m in zone['markers'] if m['kind'] == 'npc'}
    if key in actors:
        raise ValueError(f'Duplicate contact {key}')
    appearance = copy.deepcopy(actors[model]['npc']['appearance'])
    # Borrow checked features from another resident of the same body type.
    # Keep the occupational clothing and race-specific parts on our model.
    features = [m['npc']['appearance'] for m in actors.values()
                if m['npc']['appearance']['body'] == appearance['body']]
    seed = int(hashlib.sha256(key.encode()).hexdigest()[:8], 16)
    style = features[seed % len(features)]
    for field in ('face', 'hair', 'facial_hair', 'hair_colour', 'skin'):
        appearance[field] = style[field]
    for i, rgb in enumerate(appearance['dyes']):
        if rgb:
            appearance['dyes'][i] = [min(255, max(0, c + ((seed >> (j*6+i)) % 35) - 17))
                                     for j, c in enumerate(rgb)]
    npc = 'theia.people.' + key
    zone['markers'].append(dict(id=number, name=name, kind='npc', definition=npc,
                                radius_metres=1., yaw_degrees=yaw, npc=dict(appearance=appearance),
                                position=[x, round(height, 5), z]))
    node = dict(id=npc+'.welcome', text=greeting, choices=[])
    dialogue['contacts'].append(dict(schema=1, id=npc+'.dialogue', npc=npc, name=name,
                                     start=node['id'], nodes=[node]))


def add_choice(person, choice, label, answer, requirement):
    start, = [n for n in person['nodes'] if n['id'] == person['start']]
    if len(label.encode()) > 96 or len(answer.encode()) > 512:
        raise ValueError(f'Dialogue bounds exceeded for {choice}')
    branch = dict(id=choice, label=label, next=choice+'.reply')
    if requirement is not None:
        branch['requires_objective'] = requirement
    start['choices'].append(branch)
    person['nodes'].append(dict(id=choice+'.reply', text=answer, choices=[]))


class Compiler:
    def __init__(self, output, zone, surface, sites, boss, story):
        self.output = output
        self.zone = zone
        self.surface = surface
        self.sites = load(SOURCE/'locations.json') | sites
        self.areas = {}
        self.boss = boss
        self.source = story
        self.registry, self.links, self.human = inputs(story)
        self.data = {role: load(output/f'gameplay/{role}.json') for role in ROLES}
        self.journal = self.data['quest']['quests']
        self.dialogue = self.data['dialogue']
        self.evidence = {}
        self.actors = {}
        self.thresholds = load(output/'gameplay/progression.json')['level_thresholds']
        if {q['id']: q['title'] for q in self.journal} != {
                k: v['title'] for k, v in self.registry['playtest'].items()}:
            raise ValueError('Expected the reviewed, unmodified 32-job Seven Roads base')
        for q in self.journal:
            if q['id'] in LOCAL:
                q['title'] = LOCAL[q['id']]
                q['version'] += 1
        for doc in self.data.values():
            if 'revision' in doc:
                doc['revision'] += 1

    def residents(self, harbour, deck):
        residents = load(SOURCE/'contacts.json')
        residents.update({
            'amabel': ['Amabel Cross - Registrar', *harbour['office'], 90, 'lysa',
                       'The register is here. Leave the seal on your letter until I have entered it.'],
            'corven': ['Corven - High Ruler', *harbour['corven'], 180, 'quarry-watch',
                       'Every ship in this harbour carries two duties. One to its people, one to the agreement that brought it here.'],
            'delegates': ['Covenant delegates', *harbour['delegates'], 250, 'rhael',
                          'If you are here for the joint briefing, the High Ruler can admit you.'],
        })
        for n, (key, row) in enumerate(residents.items(), 53000):
            height = deck if key in ('amabel', 'corven', 'delegates') else self.surface(*row[1:3])
            actor(self.zone, self.dialogue, height, key, row, n)
        for a in self.dialogue['contacts']:
            key = a['npc'].split('.')[-1]
            if key in self.actors:
                raise ValueError('Ambiguous contact alias ' + key)
            self.actors[key] = a
        # R9 contains a retired passenger service. Rebuild the wheelwright's
        # ambient branch from the current resident source before adding quests.
        tess = self.actors['tess']
        welcome, = [node for node in tess['nodes'] if node['id'] == tess['start']]
        resident = load(SOURCE.parent/'residents-neighbours.json')['tess']
        tess['nodes'] = [welcome]
        welcome['choices'] = []
        for key, lines in resident['choices'].items():
            add_choice(tess, tess['npc']+'.'+key, *lines, None)
        # The Human register and working dialogue name Mara's correspondent.
        # Preserve the old NPC content ID for local jobs that visit this desk.
        for key, name in [('correspondent', 'Clerk Rowan Beck - Stoneford'),
                          ('weapon-merchant', 'Millhaven arms merchant')]:
            person = self.actors[key]
            person['name'] = name
            marker, = [m for m in self.zone['markers'] if m.get('definition') == person['npc']]
            marker['name'] = name
        self.actors['guide']['nodes'][0]['text'] = (
            'Elara is at the watch post beside the market. Start with her if you want to take the village watch. '
            'If you have time for a local errand, my post mare came home with an empty saddle.')

    def area(self, key, objective):
        name, x, z, radius = self.sites[key]
        if key not in self.areas:
            y = self.surface(x, z)
            self.areas[key] = dict(id=54000+len(self.areas), definition='theia.area.story.'+key,
                                   name=name, min=[x-radius, y-8, z-radius],
                                   max=[x+radius, y+8, z+radius], map_objectives=[])
        self.areas[key]['map_objectives'].append(objective)
        return self.areas[key]['definition']

    def pickup(self, quest, objective, location, name, label):
        where, x, z, _ = self.sites[location]
        self.area(location, objective)
        item = quest+'.item'
        self.data['items']['items'].append(dict(id=item, name=name, maximum_stack=1))
        self.data['rewards']['rewards'].append(dict(
            id=quest+'.ground', name=name, scope='once_per_character',
            ground=dict(position=[x, self.surface(x, z), z], quest=quest, area=where),
            quest_required=True, grants=[dict(item=item, count=1)]))
        return dict(kind='possess_item', id=objective, label=label, item=item, required=1,
                    consume_on_turn_in=True)

    def talk(self, objective, who, label, reply):
        person = self.actors[who]
        choice = objective+'.say'
        add_choice(person, choice, label, reply, objective)
        return dict(kind='npc_interaction', id=objective, npc=person['npc'], label=label,
                    interaction=choice)

    def translate(self, ref, qid, oid, op):
        kind, *args = op
        if kind == 'visit':
            site, label = args
            return [dict(id=oid, label=label, kind='reach_area', area=self.area(site, oid))]
        if kind in (*KILLS, 'boss'):
            site, count, label = args
            self.area(site, oid)
            creature = f'theia.foe.group.{self.boss}' if kind == 'boss' else KILLS[kind]
            if ref in UNITS:
                number, expected = UNITS[ref]
                unit, = [g for g in self.zone['spawn_groups'] if g['id'] == number]
                if kind != 'enemy' or unit['name'] != expected or not unit['enabled'] or unit['target_alive'] < count:
                    raise ValueError(f'Check the camp roster for {ref}')
                creature = f'theia.foe.group.{number}'
            return [dict(id=oid, label=label, kind='kill', creature=creature, required=count)]
        if kind == 'pickup':
            return [self.pickup(qid, oid, *args)]
        if kind == 'either':
            who, _, alternatives = args
            return [self.talk(oid+f'.option-{i}', who, question, answer)
                    for i, (question, answer) in enumerate(alternatives, 1)]
        if kind == 'check':
            who, label, answers = args
            right, *wrong = answers
            for i, (question, answer) in enumerate(wrong, 1):
                add_choice(self.actors[who], oid+f'.retry-{i}', question, answer, oid)
            objective = self.talk(oid, who, *right)
            objective['label'] = label
            return [objective]
        return [self.talk(oid, kind, *args)]

    def quest(self, ref, script):
        giver, end, description, *ops = script
        link = self.links[ref]
        qid = link['runtime_id']
        if ref in self.human:
            plan = self.human[ref]
            if len(plan['stages']) != len(ops) or any(len(s['objectives']) != 1 for s in plan['stages']):
                raise ValueError(f'{ref} needs a new stage mapping')
        stages, mapping = [], []
        for i, op in enumerate(ops, 1):
            oid = f'{qid}.o{i}'
            goals = self.translate(ref, qid, oid, op)
            if op[0] == 'either':
                rule = dict(kind='at_least', count=1)
            else:
                rule = dict(kind='all')
            # Inventory must still be held at turn-in. For the quarry the
            # recovery and report therefore share the last all-required stage.
            if stages and stages[-1]['objectives'][0]['kind'] == 'possess_item':
                stages[-1]['objectives'].extend(goals)
            else:
                sid = f'{qid}.s{i}'
                if stages:
                    stages[-1]['next'] = sid
                stages.append(dict(id=sid, objectives=goals, completion=rule, next=None))
            mapping.append(dict(source=self.human[ref]['stages'][i-1]['objectives'][0]['objective_id']
                                if ref in self.human else i, stage=stages[-1]['id'],
                                objectives=[g['id'] for g in goals]))
        # A development progression fixture uses the existing level deltas
        # on the 19 mandatory steps. Never change the editorial reward fields.
        xp = 75
        if ref in HOMELAND:
            n = HOMELAND.index(ref)
            xp = self.thresholds[n+1] - self.thresholds[n]
        if ref in ('Q035', 'Q036'):
            xp = 0
        # Keep existing journal IDs and version the changed R16 definitions.
        version = 2 if ref in ('Q012', 'Q013', 'Q021', 'Q025') else 1
        self.journal.append(dict(
            id=qid, version=version, title=link['title'], description=description,
            giver=self.actors[giver]['npc'], turn_in=self.actors[end]['npc'],
            prerequisites=link['prerequisite_runtime_ids'], experience=xp,
            stages=stages, start_stage=stages[0]['id'], repeat_policy='once',
            credit_scope='character'))
        self.evidence[ref] = dict(id=qid, source_actions=mapping)

    def finish(self):
        seen = set()
        for pack in ('millhaven', 'stoneford', 'valecrown', 'tidehold', 'regions'):
            for ref, row in load(SOURCE/f'{pack}.json').items():
                if ref in seen:
                    raise ValueError('Repeated campaign assignment '+ref)
                seen.add(ref)
                self.quest(ref, row)
        if seen != {f'Q{i:03}' for i in range(1, 37)} | self.registry['other'].keys():
            raise ValueError('Incomplete story pass')
        self.zone['quest_areas'].extend(self.areas.values())
        self.data['quest_areas']['areas'] = [
            dict(id=a['definition'], name=a['name'], min=a['min'], max=a['max'],
                 map_objectives=a['map_objectives']) for a in self.zone['quest_areas']]
        for role, data in self.data.items():
            write(self.output/f'gameplay/{role}.json', data)
        write(self.output/'campaign-bindings.json', dict(
            schema=1, campaign=self.evidence, local=list(self.registry['playtest']),
            main=[*HOMELAND, 'Q035', 'Q036'], accepted=False))
        print(f"{len(self.journal)} quests, {len(self.actors)} contacts, "
              f"{len(self.zone['quest_areas'])} areas, {len(self.zone['markers'])} markers")


def refresh_combat_profiles(folder):
    """The retained R9 editor inputs predate the current combat profile schemas."""
    for name in ('white_melee', 'ability_damage'):
        source = ROOT/'content/gameplay'/f"development-{name.replace('_', '-')}.json"
        shutil.copyfile(source, folder/'gameplay'/f'{name}.json')


def prepare(base, output, story):
    import covenant_passage
    import covenant_tidehold
    registry = load(story/'Seven_Roads_Quest_Bindings.json')
    if hashlib.sha256((base/'gameplay/quest.json').read_bytes()).hexdigest() != registry['playtest_quest_sha256']:
        raise ValueError('Changed R9 quest content. Review the bindings before deriving another draft.')
    for directory in ('gameplay', 'scenery', 'map'):
        shutil.copytree(base/directory, output/directory)
    refresh_combat_profiles(output)
    # The harbour approach changes navigation for two Stoneford scouts.
    # Reuse unoccupied R8 homes northeast and southeast of the new road.
    homes = output/'scenery/field-enemies.json'
    field = load(homes)
    for previous, replacement in (
            ([102024, 2485.95, 36.8843, 4534.0], [102024, 2584.41, 39.8806, 4473.99]),
            ([102040, 2550.16, 37.7742, 4543.68], [102040, 2575.8, 57.5708, 4609.67])):
        if field.count(previous) != 1 or replacement in field:
            raise ValueError('Stoneford field roster needs another harbour survey')
        field[field.index(previous)] = replacement
    write(homes, field)
    zone = load(base/'realm.zone.json')
    surface = surface_sampler(Path(zone['imported_terrain']['package']))
    passage = covenant_passage.install(zone, surface, base)
    harbour = covenant_tidehold.install(zone, surface, base, output=output)
    covenant_tidehold.finish(zone, output)
    sites = dict(entry=['North passage', *passage['entry'], 5],
                 sorn=['Dispatch archive', *passage['sorn'], 9],
                 quay=['Tidehold quay', *harbour['quay'], 10])
    c = Compiler(output, zone, surface, sites, passage['group'], story)
    c.residents(harbour, covenant_tidehold.DECK)
    c.finish()
    write(output/'realm.zone.json', zone)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, default=BASE)
    parser.add_argument('--story', type=Path, default=STORY)
    parser.add_argument('--output', type=Path, default=OUTPUT)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--draft-only', action='store_true')
    mode.add_argument('--starts', action='store_true', help='Also publish all eight alternate local starts')
    args = parser.parse_args()
    dest = args.output.resolve()
    if dest.exists():
        parser.error(f'{dest} already exists. Choose another output to retain existing drafts.')
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest.parent) as temp:
        draft = Path(temp)/'campaign'
        draft.mkdir()
        prepare(args.base.resolve(), draft, args.story)
        draft.rename(dest)
    if not args.draft_only:
        from prepare_covenant_realm import publish, starts
        publish(dest, revision=10)
        if args.starts:
            starts(dest)


if __name__ == '__main__':
    main()
