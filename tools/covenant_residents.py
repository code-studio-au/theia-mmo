"""Bind working Covenant stories to an exported editor population.

The public index, shrinking mine shifts and orchard/hauling rounds extend
the Human, Dwarven and Aelari campaign briefs in theia-story. All new
assignments here are playable local stories, not changes to canon.
"""

import copy
import json
from pathlib import Path


CONTENT = Path(__file__).resolve().parents[1] / 'content'
SOURCES = CONTENT / 'zones/covenant'
NS = 'theia.covenant.'
WOLF = 'theia.dev.training-creature'
# Two contacts can speak across a lane. Trail sites leave room for the ground case.
PORCHES = [(3, 2, 56), (-3, 2, 304), (0, -3.5, 180)]


def _load(path):
    return json.loads(path.read_text(encoding='utf8'))


def _appearance(person, presets):
    look = copy.deepcopy(presets[person['look']])
    for field, value in zip(('face', 'hair', 'facial_hair', 'skin', 'hair_colour'),
                            person['features'], strict=True):
        look[field] = value
    if person['site'].split('_')[0] in ('greenward', 'canopy'):
        look['parts'][13] = 1  # Ear style.
    for index, colour in enumerate(person['colours']):
        look['dyes'][index] = list(bytes.fromhex(colour))
    return look


def _install_contacts(zone, dialogue, sites, surface, people, first_id=51000):
    presets = {row['name']: row['appearance']
               for row in _load(CONTENT / 'characters/npc-looks.json')}
    used = {}
    for index, (key, person) in enumerate(people.items()):
        site = person['site']
        if 'xz' in person:
            x, z = person['xz']
            yaw = person['yaw']
        else:
            dx, dz, yaw = PORCHES[used.get(site, 0)]
            used[site] = used.get(site, 0) + 1
            x, z = sites[site]
            x, z = x + dx, z + dz
        npc = NS + key
        marker = dict(id=first_id + index, kind='npc', definition=npc, name=person['name'],
                      position=[x, round(float(surface(x, z)), 5), z], yaw_degrees=yaw,
                      radius_metres=1, npc=dict(appearance=_appearance(person, presets)))
        zone['markers'].append(marker)

        greeting = dict(id=npc + '.welcome', text=person['welcome'], choices=[])
        nodes = [greeting]
        for topic, (question, answer) in person['choices'].items():
            choice = f'{npc}.{topic}'
            greeting['choices'].append(dict(id=choice, label=question, next=choice + '.reply'))
            nodes.append(dict(id=choice + '.reply', text=answer, choices=[]))
        dialogue['contacts'].append(dict(schema=1, id=npc + '.dialogue', npc=npc,
                                         name=person['name'], start=greeting['id'], nodes=nodes))


def wayside_contacts(scene, gameplay: Path):
    """Place and bind the staff after the roads and their courtyards are laid out."""
    import numpy as np
    from covenant_road_crews import staff

    path = gameplay / 'dialogue.json'
    dialogue = _load(path)
    people = staff(scene.waysides, scene.zone['markers'], _load(SOURCES / 'residents-waysides.json'),
                   getattr(scene, 'capital_people', ()))
    if len(dialogue['contacts']) + len(people) > 256:
        raise ValueError('Too many contacts for the regional dialogue catalogue')
    _install_contacts(scene.zone, dialogue, {}, scene.ground, people, first_id=52000)
    scene.people = np.asarray([m['position'][::2] for m in scene.zone['markers']])
    dialogue['revision'] += 1
    path.write_text(json.dumps(dialogue, separators=(',', ':'), ensure_ascii=False) + '\n',
                    encoding='utf8')
    return len(people)


def _range(surface, west, north, east, south):
    polygon = [[west, north], [east, north], [east, south], [west, south]]
    heights = [float(surface(*point)) for point in
               [*polygon, ((west + east) / 2, (north + south) / 2)]]
    return dict(polygon=polygon, min_y=min(heights) - 3, max_y=max(heights) + 3)


def _roaming(zone, sites, surface):
    # Reassign three peripheral wolf packs. Keep both freight-road packs,
    # the quarry approaches and all three wolves from Elowen's escort.
    packs = [
        (1253, 'orndal', 44, 18, 'Old Mine wolves', WOLF, 'neutral', 2),
        (1303, 'canopy', 48, 0, 'Slate Shelf wolves', WOLF, 'dangerous', 3),
        (1304, 'treaty', 48, 0, 'Pass wolves', WOLF, 'veteran_neutral', 2),
        (51200, 'valecrown', 0, -48, 'North Stores rabbits', 'theia.wildlife.rabbit', 'standard', 4),
        (51201, 'greenward', 0, 48, 'Windfall foxes', 'theia.wildlife.fox', 'standard', 4),
    ]
    groups = zone['spawn_groups']
    groups[:] = [group for group in groups if group['id'] not in (1253, 1303, 1304)]
    # The old wildlife rectangles overlap the adjacent wolf spawns. A different
    # nav bake could then place two animals inside the 2.5 m cross-group limit.
    # Leave at least a cart's width between their full roaming boundaries.
    boundaries = {
        1252: (1265, 3690, 1290, 3719),  # east of the orchard
        1300: (3513, 4615, 3530, 4635),  # east bank
        1302: (3494, 4612, 3508, 4630),  # north of the inn
    }
    for group in groups:
        if group['id'] in boundaries:
            group.update(volume=_range(surface, *boundaries[group['id']]), roam_radius_metres=4)
        if group['id'] == 1305:
            group.update(seed=96455, roam_radius_metres=4)
    for number, region, dx, dz, name, creature, rank, count in packs:
        x, z = sites[region + '_trail']
        x, z = x + dx, z + dz
        groups.append(dict(id=number, name=name, enabled=True, creature=creature, rank=rank,
                           volume=_range(surface, x - 9, z - 9, x + 9, z + 9),
                           target_alive=count, respawn_seconds=30 if creature == WOLF else 40,
                           roam_radius_metres=4, seed=29 * number))


def _install_quests(zone, data, sites, surface, source):
    locations = dict(sites)
    x, z = sites['canopy_trail']
    locations['shelf_wolves'] = x + 48, z
    areas = {}
    names = dict(source['sites'], shelf_wolves='Eastern bank of the Slate Shelf')
    for index, (key, name) in enumerate(names.items()):
        x, z = locations[key]
        y = float(surface(x, z))
        areas[key] = dict(id=51100 + index, name=name, definition=NS + 'area.' + key.replace('_', '-'),
                          min=[x - 13, y - 7, z - 13], max=[x + 13, y + 7, z + 13],
                          map_objectives=[])
        zone['quest_areas'].append(areas[key])

    people = source['residents']

    def objective(quest_id, objective_id, spec):
        kind, target, *args, label = spec
        obj = dict(id=objective_id, label=label)
        site = target
        if kind == 'talk':
            key, topic = target.split('.')
            if topic not in people[key]['choices']:
                raise ValueError(f'Unknown dialogue topic {target}')
            site = people[key]['site']
            obj.update(kind='npc_interaction', npc=NS + key, interaction=NS + target)
        elif kind == 'reach':
            obj.update(kind='reach_area', area=areas[site]['definition'])
        elif kind == 'kill':
            obj.update(kind='kill', creature=WOLF, required=args[0])
        elif kind == 'pickup':
            item_id = quest_id + '.item'
            x, z = locations[site]
            z -= 2
            ground = dict(position=[x, float(surface(x, z)), z], quest=quest_id, area=names[site])
            data['items']['items'].append(dict(id=item_id, name=args[0], maximum_stack=1))
            data['rewards']['rewards'].append(dict(
                id=quest_id + '.ground', name=args[0], scope='once_per_character', ground=ground,
                quest_required=True, grants=[dict(item=item_id, count=1)]))
            obj.update(kind='possess_item', item=item_id, required=1, consume_on_turn_in=True)
        else:
            raise ValueError(f'Unknown quest objective {kind}')
        areas[site]['map_objectives'].append(objective_id)
        return obj

    for row in _load(SOURCES / 'residents-quests.json'):
        qid = NS + row['id']
        stages = []
        for number, tasks in enumerate(row['stages'], 1):
            sid = f'{qid}.s{number}'
            if stages:
                stages[-1]['next'] = sid
            goals = [objective(qid, f'{sid}.o{i}', task) for i, task in enumerate(tasks, 1)]
            stages.append(dict(id=sid, completion=dict(kind='all'), next=None, objectives=goals))
        recipient = people[row['turn_in']]
        name = recipient['name'].split(' - ')[0]
        place = names[recipient['site']]
        data['quest']['quests'].append(dict(
            id=qid, version=1, title=row['title'], description=row['description'],
            prerequisites=[NS + row['after']] if 'after' in row else [],
            giver=NS + row['giver'], turn_in=NS + row['turn_in'],
            repeat_policy='once', credit_scope='character', experience=row['experience'],
            start_stage=stages[0]['id'], stages=stages, ready_label=f'Speak with {name} at {place}'))
        if 'after' in row:
            data['quest_item_rewards']['rewards'].append(dict(
                quest=qid, grants=[dict(item='theia.dev.training-token', count=4)]))
    data['quest_areas']['areas'] = [
        dict(id=area['definition'], name=area['name'], min=area['min'], max=area['max'],
             map_objectives=area['map_objectives']) for area in zone['quest_areas']]


def _millhaven(data):
    """Retain existing objective and interaction IDs for saved journals."""
    content = _load(SOURCES / 'residents-millhaven.json')
    contacts = {c['npc']: c for c in data['dialogue']['contacts']}
    guide = contacts['theia.dev.guide']
    welcome = guide['nodes'][0]
    welcome['text'] = content['guide']['welcome']
    guide['nodes'] = [welcome]
    for choice in welcome['choices']:
        topic = choice['id'].rsplit('.', 1)[1]
        label, response = content['guide']['choices'][topic]
        choice.update(label=label, next=choice['id'] + '.reply')
        guide['nodes'].append(dict(id=choice['next'], text=response, choices=[]))
    for key, texts in content['voices'].items():
        for node, text in zip(contacts['theia.dev.' + key]['nodes'], texts, strict=True):
            node['text'] = text

    quests = {q['id']: q for q in data['quest']['quests']}
    for key, changes in content['quests'].items():
        quest = quests['theia.dev.quest-' + key]
        if 'labels' in changes:
            goals = [obj for stage in quest['stages'] for obj in stage['objectives']]
            for goal, text in zip(goals, changes.pop('labels'), strict=True):
                goal['label'] = text
        quest.update(changes)
    data['documents']['documents'][0]['pages'] = content['pages']
    for rows in (data['items']['items'], data['vendor']['offers'], data['rewards']['rewards']):
        for row in rows:
            row['name'] = content['names'].get(row['name'], row['name'])
    for reward in data['rewards']['rewards']:
        if reward['id'] == 'theia.dev.compass-ground':
            reward['ground']['area'] = 'Millhaven meadow'


def populate(zone, gameplay: Path, sites, surface):
    """Extend a fresh copy of the r9 gameplay directory and its editor bindings."""
    source = _load(SOURCES / 'residents.json')
    paths = {key: gameplay / f'{key}.json'
             for key in ('dialogue', 'quest', 'quest_areas', 'items', 'vendor', 'rewards',
                         'documents', 'quest_item_rewards')}
    data = {key: _load(path) for key, path in paths.items()}
    for doc in data.values():
        if 'revision' in doc:
            doc['revision'] += 1
    people = source['residents']
    neighbours = _load(SOURCES / 'residents-neighbours.json')
    if people.keys() & neighbours.keys():
        raise ValueError('A resident and neighbour share a dialogue key')
    _install_contacts(zone, data['dialogue'], sites, surface, people | neighbours)
    _millhaven(data)
    _install_quests(zone, data, sites, surface, source)
    _roaming(zone, sites, surface)
    for key, doc in data.items():
        paths[key].write_text(json.dumps(doc, separators=(',', ':'), ensure_ascii=False) + '\n',
                              encoding='utf8')


# Names are localised and some residents share a given name. Use the full suffix
# of the definition, including city/road prefixes, never title text or coordinates.
# The D1, A1 and A2 crews follow their authored homes in the Seven Roads register.
# The multi-racial port has separate postings in the harbour and the four wards.
_HOMELANDS = {
    'dwarf': '''
        borin dagna torven odri frida gann helva brek road-brol road-hilda
        road-harl road-greta road-dorr road-helmi road-vorn road-ulric road-rurik
        road-otti road-dag road-sigrid road-orrik road-runa
        s1-repair s1-forge s1-balance
    ''',
    'aelari': '''
        nivelle talan maerin sareth elir lyth cael rhael thaelis veyrien tiril
        veris inna sira aereth thiriel packer hauler-one hauler-two herbalist grower
        road-lirra road-oren road-saeri road-iven road-luma road-aelis road-thiel
        road-liora road-yara road-nilo road-elva road-thane road-veila road-arlen
        road-olin road-ilya road-seren road-elen road-falen road-sylva road-teren
        road-aven road-kael road-vela road-iriel road-rielle road-eon road-syl
        road-leth road-veyla road-aerin road-kier road-anwen road-ren road-orielis
        road-aro road-nira s1-tailor s1-warden s1-herbs s1-trees s1-host
    ''',
    'korrath': 's1-keeper s1-mason s1-tutor',
}
_RACE = {slug: race for race, keys in _HOMELANDS.items() for slug in keys.split()}
_STATURE = {'dwarf': 'dwarven', 'aelari': 'aelari', 'korrath': 'korrath'}
_DISTRICT_RACE = {'d2': 'dwarf', 'k1': 'korrath', 'k2': 'korrath'}

# For the original cast use the authored body choice, including for unnamed
# workers. The extension used stand-ins borrowed for their clothing. Give its
# named residents their own casting so a change of donor cannot recast a city.
_NEW_CAST = {'h3', 's1', 'd2', 'k1', 'k2'}
_WOMEN = frozenset('''
    h3-lois h3-hett h3-cora h3-sella h3-maris h3-maive h3-sel h3-dory h3-dace
    h3-adela h3-catrin h3-ess h3-leah h3-megan h3-grace
    s1-gate-n s1-scribe s1-admiralty s1-clerk s1-netter s1-maribel s1-watch
    s1-supplies s1-trade s1-tailor s1-keeper s1-forge s1-porter s1-clinic
    s1-linen s1-warden s1-herbs s1-host d2-olfra d2-hilda k1-borga k2-belka
    k2-zadra k2-quartermaster
'''.split())

# Each current dialogue contact has a profession. The source occupations are
# in theia-story's settlement rosters, the campaign cast, the estate crews and
# the district builders. The presentation role does not grant gameplay actions.
_OCCUPATIONS = {
    'leader': 'aldren corven',
    'noble': 'steward martin agnes cassian h3-rell h3-frayne h3-leah s1-usher k1-urodan',
    'delegate': 'delegates s1-host s1-keeper isen s6-reader',
    'kingsguard': 'h3-bennet h3-lois h3-hett h3-oswin',
    'captain': '''
        rhael merrin garrick gaoler city-kelda road-mabel road-hester road-iona
        road-sigrid road-yara road-berit h3-sayer s1-admiralty s1-watch s1-drill
        s7-convoy
    ''',
    'guard': '''
        quarry-watch jeri elara darian road-enna road-erys road-leda road-lirra
        road-ruth road-luma road-dora road-vela h3-dace h3-penn h3-ryder h3-ess
        s1-gate-n s1-gate-s s1-porter-s s1-warden s4-spotter s5-warden
    ''',
    'soldier': 'arden edwin h3-orm s1-training k2-quartermaster',
    'hunter': 'talan road-nell road-iven road-elva road-nira s5-guide',
    'ranger': '''
        guide ranger mara survivor rusk-scout veyrien road-iriel road-aerin
        road-seren road-sylva road-ira road-anwen s5-surveyor s8-scout
    ''',
    'healer': '''
        nivelle thaelis tiril anwen herbalist road-runa h3-sel s1-clinic s1-herbs
        d2-hilda k1-nadru k2-zadra
    ''',
    'sailor': 'lorn s1-harbour s1-coxswain s1-netter s1-rope',
    'cook': '''
        oda netta alma frey road-brice road-nessa road-effie road-liora
        h3-osric s1-maribel s1-cook d2-olfra k1-borga k2-belka s4-aid s8-kitchen
    ''',
    'merchant': '''
        weapon-merchant brenna nera torven helva senna courier thiriel veris
        road-orra road-aubrey road-york road-dinah road-falen road-rielle
        road-syl city-lyra h3-maive h3-frank s1-bank s1-trade s1-goods
        s1-tailor s1-supplies s1-balance s6-post
    ''',
    'smith': '''
        sella torren dagna gann frida tess oakes inna road-ansel road-willa
        road-ida road-marn road-orin road-helmi road-ulric road-olin road-leth
        city-artin h3-adela s1-repair s1-forge d2-ragnik k1-rovan k2-gorven s3-axle
    ''',
    'scribe': '''
        evin perrin joss correspondent lysa bess hal amabel road-mina road-wren
        road-hob road-saul road-rufus road-walden road-orrik road-nilo road-arno
        road-odell city-opal city-peter city-elsin city-basil city-talia city-alwin
        h3-cora h3-winn h3-catrin s1-scribe s1-clerk s1-post s1-tutor
        d2-bregan s3-tally s4-roll s5-registrar s6-copy s7-recorder s8-scribe s8-observer
    ''',
    'farmer': '''
        villager maerin lyth cael tomas worker miller milling-agent grower
        road-pip road-edda road-hazel road-alric road-huw road-ross road-elen
        road-aven road-oren road-edwin road-jess road-otto road-amos road-lem
        road-giles road-tansy road-noel road-crispin road-alf road-hugh
        road-rurik road-otti road-dag road-aelis road-thane road-veila road-arlen
        road-eon road-otis road-fia road-benno city-gareth h3-aulde h3-jacob
        h3-megan s1-trees s3-drover s7-hay
    ''',
    'worker': '''
        devon borin pell els corin vessa abbe iren tobin delia bren wil odri brek
        sareth elir sira oswin taela heddan porter miner witness intermediary
        aereth packer hauler-one hauler-two road-tuck road-emmet road-oriel
        road-kit road-una road-piers road-dun road-marla road-brol road-hilda
        road-joan road-finn road-reed road-teren road-saeri road-kael road-flint
        road-earl road-bryn road-milo road-zella road-fenn road-gil road-rose
        road-esme road-hale road-sibyl road-jem road-addy road-merle road-perry
        road-rilla road-tam road-harl road-greta road-dorr road-vorn road-thiel
        road-ilya road-veyla road-kier road-ren road-orielis road-aro road-marda
        road-lew road-tilda road-eira road-anja road-seth city-della city-dane
        h3-sella h3-maris h3-dory h3-ness h3-grace s1-mason s1-porter s1-linen
        s3-brake s4-shelter s6-keeper s7-steward
    ''',
}
_OCCUPATION = {slug: job for job, slugs in _OCCUPATIONS.items() for slug in slugs.split()}


def dress(zone, additional_cast=None):
    """Assign Sidekick appearances after installing all Seven Roads and realm contacts."""
    from covenant_wardrobe import resident_appearance

    for marker in zone['markers']:
        if marker['kind'] != 'npc':
            continue
        slug = marker['definition'].rsplit('.', 1)[-1]
        district = slug.partition('-')[0]
        if district in ('d3', 'a3', 'k3'):
            continue  # Dedicated capital casts already have their own regalia.
        settings = marker.setdefault('npc', {})
        old = settings.get('appearance', {})
        if district in _NEW_CAST:
            female = slug in _WOMEN
        else:
            female = bool(old.get('female', old.get('body', 0)))
        race = _DISTRICT_RACE.get(district, _RACE.get(slug, 'human'))
        role = _OCCUPATION.get(slug, 'worker')
        if additional_cast and slug in additional_cast:
            race,role,female = additional_cast[slug]
        settings['appearance'] = resident_appearance(race, slug, marker['name'], role, female)
        if race in _STATURE:
            settings['stature'] = _STATURE[race]
