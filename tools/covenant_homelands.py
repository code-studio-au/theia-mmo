"""Compile the four homeland campaigns into one Covenant editor world.

Source IDs are evidence, not authority. The ordinary game catalogue, dialogue,
XP, loot and group credit rules run all four itineraries. The route index is
an offline qualification aid and never grants a completion.
"""
from collections import Counter, defaultdict
import math
from types import SimpleNamespace

import numpy as np

from covenant_campaign import SHARED_IDS, SOURCE, add_choice, refresh_combat_profiles, write
from covenant_continent import ORIGIN
from covenant_encounters import _group
from covenant_habitats import SCENIC_TILES
from covenant_library import read
from covenant_streets import samples
from covenant_wardrobe import resident_appearance
from play_covenant import wayfarer


def experience(quests, thresholds):
    """Award the gap to the next story level across all mains at this level."""
    levels = [row[2] for row in quests if row[3]]
    if levels != sorted(levels) or levels[0]!=1 or levels[-1]!=len(thresholds):
        raise ValueError('The homeland must run from level 1 to the level cap')
    # A two-level story jump can exceed the server's 1,000 XP grant limit.
    # Put any surplus on preceding steps. Optional and combat XP remain extra.
    totals = [thresholds[level-1] for level in levels] + [thresholds[-1]]
    for i in range(len(levels)-1,-1,-1):
        totals[i] = max(totals[i],totals[i+1]-1000)
    grants = []
    for level,n in Counter(levels).items():
        first = levels.index(level)
        budget = totals[first+n]-totals[first]
        grants.extend(budget//n+int(i<budget%n) for i in range(n))
    if sum(grants)!=thresholds[-1] or max(grants)>1000:
        raise ValueError('Quest grants cannot fit the progression profile')
    return iter(grants)


class Grounding:
    """Select open, gently graded sites near the writer's requested pin."""

    def __init__(self, zone, ground, layer, walks):
        self.ground = ground
        self.obstacles = defaultdict(list)
        ox,_,oz = ORIGIN
        for x,_,z,w,_ in layer['trunks']:
            self.reserve(x+ox,z+oz,w)
        for box in layer['objects']:
            if box.get('kind')!='box':
                continue
            u,y,v = box['center']
            x,z = u+ox,v+oz
            w,h,d = box['size']
            if y-h/2 <= ground(x,z)+2.1 and y+h/2 > ground(x,z)+.18:
                # A conservative disc on long walls would fill open halls.
                q = box.get('rotation', [0,0,0,1])
                self.reserve(x,z,w/2,d/2,2*math.atan2(q[1],q[3]))
        for marker in zone['markers']:
            self.reserve(*marker['position'][::2],1.35)
        roads = [[p[::2] for p in r['points']] for r in zone['paths'] if r['kind']=='road']
        roads += [points for _,points in walks if len(points[0])==2]
        self.lanes = np.asarray([p for line in roads for p in samples(line,1.5)])
        self.posts = {}

    def reserve(self,x,z,w,d=None,yaw=0):
        c,s = math.cos(yaw),math.sin(yaw)
        r = math.hypot(w,d or w)+18
        for i in range(int((x-r)//32),int((x+r)//32)+1):
            for j in range(int((z-r)//32),int((z+r)//32)+1):
                self.obstacles[i,j].append((x,z,c,s,w,d or w))

    def free(self,x,z,r):
        return all(abs(c*(x-a)-s*(z-b))>w+r or abs(s*(x-a)+c*(z-b))>d+r
                   for a,b,c,s,w,d in self.obstacles[int(x//32),int(z//32)])

    def clear(self,x,z,r):
        if not self.free(x,z,r):
            return False
        y = self.ground(x,z)
        span = max(r,1.6)
        return y>1.4 and all(abs(self.ground(x+a*span,z+b*span)-y)<.32*span
            for a,b in ((0,1),(0,-1),(1,0),(-1,0)))

    def pin(self,x,z,r=1.,combat=False):
        # Golden-angle spiral avoids alignment to the sampling grid.
        for n in range(3600):
            span = math.sqrt(n)*(1.9 if combat else .68)
            a = round(x+math.cos(n*2.39996)*span,2)
            b = round(z+math.sin(n*2.39996)*span,2)
            if combat:
                # Reserve the whole navigation request, including the
                # volume, spawn search and pursuit apron, across tile edges.
                if any(abs(a-i*128-64)<120+r and abs(b-j*128-64)<120+r
                       for i,j in SCENIC_TILES):
                    continue
                if not self.clear(a,b,r):
                    continue
                lanes = (self.lanes[:,0]-a)**2+(self.lanes[:,1]-b)**2
                if lanes.min()<(r+5)**2:
                    continue
            elif not self.clear(a,b,r):
                continue
            return a,b
        raise ValueError(f'No clear site near {x,z} radius {r}')

    def post(self,slug,x,z):
        delta = (self.lanes[:,0]-x)**2+(self.lanes[:,1]-z)**2
        for index in np.argsort(delta):
            u,v = self.lanes[index]
            angle = math.atan2(x-u,z-v)
            for extra in (0,math.pi,math.pi/2,-math.pi/2):
                a = round(float(u+math.sin(angle+extra)*2.55),2)
                b = round(float(v+math.cos(angle+extra)*2.55),2)
                if self.clear(a,b,1.25):
                    self.reserve(a,b,1.35)
                    self.posts[slug] = dict(requested=[x,z],actual=[a,b])
                    return a,b,round(math.degrees(angle+extra))%360
        raise ValueError(f'No public approach for {slug}')


def remove_provisional(data,zone,bindings):
    # Preserve the seven already issued IDs. Their first-pass objectives are
    # superseded by the complete, ordered versions in the racial registers.
    old = {entry['id'] for ref,entry in bindings['campaign'].items() if not ref.startswith('Q')}
    previous = {q['id']:q for q in data['quest']['quests'] if q['id'] in old}
    if len(previous)!=7:
        raise ValueError('Expected the seven original regional scripts')
    obsolete = {o['id'] for q in previous.values() for s in q['stages'] for o in s['objectives']}
    for p in data['dialogue']['contacts']:
        branches = {c['next'] for n in p['nodes'] for c in n['choices']
                    if c.get('requires_objective') in obsolete}
        p['nodes'] = [n for n in p['nodes'] if n['id'] not in branches]
        for node in p['nodes']:
            node['choices'] = [c for c in node['choices'] if c['next'] not in branches]
    kept = []
    for area in zone['quest_areas']:
        links = area['map_objectives']
        if links and all(o in obsolete for o in links):
            continue
        area['map_objectives'] = [o for o in links if o not in obsolete]
        kept.append(area)
    zone['quest_areas'] = kept
    for key,suffix in [('items','.item'),('rewards','.ground'),('quest','')]:
        ids = {q+suffix for q in old}
        field = 'quests' if key=='quest' else key
        data[key][field] = [entry for entry in data[key][field] if entry['id'] not in ids]
    return previous


def adapt_millhaven_bounties(catalog):
    """Vessa's two imported kill selectors apply throughout the full realm."""
    quests = {q['id']: q for q in catalog['quests']}
    for slug, creature, count, description, label in (
        ('split-sacks', 'enemy', 3,
         'The team came back with half the grain. Look for a red pennant north of Millhaven. '
         'The gang at Crowsack Yard left a yellow trail straight to their gate. '
         'I can pay for three ordinary enemies anywhere in the realm. The road wolves do not count.',
         'Defeat three ordinary enemies anywhere in the realm, excluding road wolves'),
        ('camp-bounty', 'boss', 1,
         'The millers pooled their copper. Grinny Two-Sacks at Crowsack Yard is the closest '
         'name on the list, but any named boss in the realm will earn you the bounty. Take friends.',
         'Defeat one named boss anywhere in the realm'),
    ):
        quest = quests['theia.covenant.' + slug]
        stage, = quest['stages']
        goal, = stage['objectives']
        if (goal['kind'], goal['creature'], goal['required']) != ('kill', 'theia.foe.' + creature, count):
            raise ValueError('Review the full-realm bounty wording for ' + slug)
        quest['description'] = description
        goal['label'] = label
    catalog['revision'] += 1


def install_shared_summons(catalog, dialogue, plan):
    """Bind the summons to the four existing finale turn-ins, with one shared journal entry."""
    quests = {q['id']: q for q in catalog['quests']}
    campaign = plan['campaign']
    routes = plan['homelands']
    finales = {race: route['main'][-1] for race, route in routes.items()}
    if (any(campaign[ref]['id'] != qid for ref, qid in SHARED_IDS.items())
            or finales != dict(human=SHARED_IDS['Q031'], dwarf='theia.quest.dwarven.launch.dw-m24',
                               aelari='theia.quest.aelari.launch.ae1-18',
                               korrath='theia.quest.korrath.launch.k3-08')):
        raise ValueError('Unreviewed summons or homeland finale')
    summons, briefing = (quests[SHARED_IDS[ref]] for ref in ('Q035', 'Q036'))
    givers = {race: quests[qid]['turn_in'] for race, qid in finales.items()}
    contacts = {c['npc']: c for c in dialogue['contacts']}
    if (catalog['schema'] != 5 or summons['prerequisites'] != [finales['human']]
            or briefing['prerequisites'] != [summons['id']] or summons['giver'] != givers['human']
            or len(set(givers.values())) != 4 or not set(givers.values()) <= contacts.keys()):
        raise ValueError('Unreviewed summons prerequisites or contacts')

    # Receiving the letter is now the local acceptance itself. Keep the common
    # quay and registration stages and their original source IDs.
    first = summons['stages'][0]
    goal, = first['objectives']
    source = campaign['Q035']['source_actions']
    if (first['id'] != summons['start_stage'] or goal['npc'] != summons['giver']
            or source[0]['objectives'] != [goal['id']] or first['next'] != summons['stages'][1]['id']):
        raise ValueError('Unreviewed summons delivery stage')
    speaker = contacts[goal['npc']]
    start, = (node for node in speaker['nodes'] if node['id'] == speaker['start'])
    choice, = (c for c in start['choices'] if c.get('requires_objective') == goal['id']
               and c['id'] == goal['interaction'])
    letter, = (node for node in speaker['nodes'] if node['id'] == choice['next'])
    start['choices'].remove(choice)
    speaker['nodes'].remove(letter)
    # Local delivery is presentation only. Corven's formal wording is shared.
    summons.update(prerequisites=[], race_finales=finales, version=summons['version'] + 1,
                   race_acknowledgements=read(SOURCE/'summons.json'),
                   description=letter['text'], start_stage=first['next'], stages=summons['stages'][1:])
    catalog.update(schema=6, revision=catalog['revision'] + 1)
    campaign['Q035']['delivery'] = dict(source=source.pop(0)['source'], contacts=givers)
    for route in routes.values():
        route['shared'] = [summons['id'], briefing['id']]


def install(folder,zone,ground,layer):
    import covenant_quests_dwarf as dwarf
    import covenant_quests_aelari as aelari
    import covenant_quests_korrath as korrath
    import covenant_shared_stories as shared
    import covenant_guides as guides
    import covenant_waystations
    from covenant_provinces import SHARED_CAST
    packs = [dwarf,aelari,korrath]
    plan = read(folder/'campaign-bindings.json')
    refresh_combat_profiles(folder)
    files = folder/'gameplay'
    data = {key:read(files/f'{key}.json') for key in
            ('quest','dialogue','quest_areas','items','rewards')}
    thresholds = read(files/'progression.json')['level_thresholds']
    where = Grounding(zone,ground,layer,read(folder/'walks.json'))
    previous = remove_provisional(data,zone,plan)
    adapt_millhaven_bounties(data['quest'])
    journal = data['quest']['quests']
    campaign = plan['campaign']
    speakers = data['dialogue']['contacts']
    contacts = {p['npc'].split('.')[-1]:p for p in speakers}
    marks = {m['definition'].split('.')[-1]:m for m in zone['markers'] if m['kind']=='npc'}
    assert len(contacts)==len(marks)==len(speakers)
    plan['homelands'] = {'human':dict(
        order=[campaign[f'Q{i:03}']['id'] for i in range(1,35)],
        main=[campaign[ref]['id'] for ref in plan['main'] if ref not in ('Q035','Q036')],
        appearance=wayfarer(),notes=[])}
    for pack in packs:
        race = pack.RACE
        stature = dict(dwarf='dwarven',aelari='aelari',korrath='korrath')[race]
        for slug,(name,x,z,role,female,greeting) in pack.CONTACTS.items():
            if slug in contacts:
                raise ValueError('Repeated region post '+slug)
            x,z,yaw = where.post(slug,x,z)
            npc = 'theia.people.'+slug
            style = resident_appearance(race,slug,name,role,female)
            marker = dict(id=600000+len(marks)-len(SHARED_CAST), name=name, kind='npc', definition=npc,
                          radius_metres=1.,yaw_degrees=yaw,position=ground.feet(x,z),
                          npc=dict(stature=stature,appearance=style))
            node = dict(id=npc+'.welcome',text=greeting,choices=[])
            contact = dict(schema=1,id=npc+'.dialogue',npc=npc,name=name,start=node['id'],nodes=[node])
            marks[slug] = marker
            zone['markers'].append(marker)
            contacts[slug] = contact
            speakers.append(contact)
        for slug,alias in getattr(pack,'ALIASES',{}).items():
            marks[slug]['npc']['appearance'] = marks[alias]['npc']['appearance']
    contacts['k2-quartermaster']['name'] = 'Hedra Flint'
    for slug,contact in contacts.items():
        marks[slug]['name'] = contact['name']
    # Each camp is an actual authoritative group. A journal cannot advance
    # on a similar-looking enemy elsewhere in the province.
    groups = {g['id']:g for g in zone['spawn_groups']}
    hunt = {}
    need = Counter()
    for pack in (*packs,shared):
        for *_,steps in pack.QUESTS:
            for op in steps:
                if op[0]=='kill':
                    need[op[1]]=max(need[op[1]],op[2])
    scene = SimpleNamespace(zone=zone,ground=ground)
    for pack in (*packs,shared):
        for gid,(name,x,z,model,boss) in pack.GROUPS.items():
            if gid in groups or not need[gid]:
                raise ValueError(f'Unbound or duplicate group {gid}')
            n = need[gid]
            _,_,species,level,*_ = model.split('.')
            size = 3.4 if n==1 else 3+math.sqrt(n)*2.8
            u,v = where.pin(x,z,size,True)
            where.reserve(u,v,size+3)
            group = _group(scene,gid,u,v,size,size,0,species,n,int(level),name,
                           roam=0. if boss else 2.5,boss=boss)
            # Let a fresh solo character pull one member of a pack at a time.
            # This applies to quest packs. Ambient hostiles still patrol and aggro.
            if n >= 3 and not boss:
                group['rank'] = 'neutral'
            groups[gid] = group
            hunt[gid] = [u,v]
    def area(oid,name,x,z,r):
        y = ground(x,z)
        key = 'theia.area.home.'+str(len(zone['quest_areas']))
        zone['quest_areas'].append(dict(
            id=620000+len(zone['quest_areas']),definition=key,name=name,
            min=[x-r,y-8,z-r],max=[x+r,y+8,z+r],map_objectives=[oid]))
        return key
    def talk(oid,slug,button,answer):
        person = contacts[slug]
        decision = guides.DECISIONS.get((slug,button))
        if decision:
            add_choice(person,oid+'.retry-1',*decision[1],oid)
        add_choice(person,oid+'.say',button,answer,oid)
        return dict(kind='npc_interaction',id=oid,npc=person['npc'],
                    label=decision[0] if decision else button,interaction=oid+'.say')
    def goals(qid,oid,op):
        kind,*args = op
        if kind=='talk':
            return [talk(oid,*args)]
        if kind=='either':
            return [talk(oid+f'.option-{i}',args[0],*pair) for i,pair in enumerate(args[1],1)]
        if kind=='visit':
            x,z,label = args
            x,z = where.pin(x,z)
            return [dict(id=oid,label=label,kind='reach_area',area=area(oid,label,x,z,6))]
        if kind=='kill':
            gid,n,label = args
            group = groups[gid]
            x,z = np.mean(group['volume']['polygon'],axis=0)
            area(oid,group['name'],float(x),float(z),15)
            return [dict(id=oid,label=label,kind='kill',creature=f'theia.foe.group.{gid}',required=n)]
        if kind!='pickup':
            raise ValueError(f'Unknown action {op}')
        x,z,name,label = args
        name = name.replace('’', "'")
        x,z = where.pin(x,z)
        area(oid,name,x,z,5)
        item = qid+'.item'
        data['items']['items'].append(dict(id=item,name=name,maximum_stack=1))
        data['rewards']['rewards'].append(dict(id=qid+'.ground',name=name,scope='once_per_character',
            ground=dict(position=ground.feet(x,z),quest=qid,area=name),
            quest_required=True,grants=[dict(item=item,count=1)]))
        return [dict(kind='possess_item',id=oid,label=label,item=item,required=1,consume_on_turn_in=True)]
    for pack in packs:
        race = pack.RACE
        order,main = [],[]
        route = dict(order=order,main=main,appearance=wayfarer(race),notes=pack.NOTES)
        plan['homelands'][race] = route
        grants = experience(pack.QUESTS, thresholds)
        for ref,title,level,mandatory,start,end,description,steps in pack.QUESTS:
            nation = 'dwarven' if race=='dwarf' else race
            qid = f'theia.quest.{nation}.launch.{ref.lower()}'
            if ref in campaign and campaign[ref]['id']!=qid:
                raise ValueError(f'Identity drift for {ref}')
            prerequisite = getattr(pack,'OPTIONAL_PREREQUISITES',{}).get(ref)
            needs = main[-1:] if mandatory else ([campaign[prerequisite]['id']] if prerequisite else [])
            stages = []
            for i,op in enumerate(steps,1):
                oid = f'{qid}.o{i}'
                sid = f'{qid}.s{i}'
                tasks = goals(qid,oid,op)
                if stages and stages[-1]['objectives'][0]['kind']=='possess_item':
                    stages[-1]['objectives'].extend(tasks)
                    continue
                if stages:
                    stages[-1]['next'] = sid
                stages.append(dict(id=sid,objectives=tasks,next=None,
                    completion=dict(kind='at_least',count=1) if op[0]=='either' else dict(kind='all')))
            journal.append(dict(id=qid,version=2 if qid in previous else 1,title=title,
                description=description,giver=contacts[start]['npc'],turn_in=contacts[end]['npc'],
                prerequisites=needs,experience=next(grants) if mandatory else 75,stages=stages,
                start_stage=stages[0]['id'],repeat_policy='once',credit_scope='character'))
            campaign[ref] = dict(id=qid,level=level,source_actions=[
                dict(source=i,stage=s['id'],objectives=[o['id'] for o in s['objectives']])
                for i,s in enumerate(stages,1)])
            order.append(qid)
            if mandatory:
                main.append(qid)
    assert len(journal)==len({q['id'] for q in journal})==182
    # This pass supersedes the first schema-6 draft. The witness handoff,
    # contact dialogue and recovery wagon also change the area text.
    for profile in ('quest', 'dialogue', 'quest_areas'):
        data[profile]['revision'] += 1
    shared.install(journal,contacts,plan,goals)
    guides.install(zone,ground,journal,plan,marks,speakers)
    covenant_waystations.install(zone,ground,marks,speakers)
    install_shared_summons(data['quest'], data['dialogue'], plan)
    assert len(journal)==len({q['id'] for q in journal})==192
    assert set(previous)<={q['id'] for q in journal}
    assert len(marks)<=640 and len(data['rewards']['rewards'])<=32
    for contact in speakers:
        if any(len(n['choices'])>24 for n in contact['nodes']):
            raise ValueError('Too many dialogue choices on '+contact['name'])
    data['quest_areas']['areas'] = [dict(id=a['definition'],name=a['name'],min=a['min'],max=a['max'],
        map_objectives=a['map_objectives']) for a in zone['quest_areas']]
    for key,value in data.items():
        if 'revision' in value:
            value['revision'] += 1
        write(files/f'{key}.json',value)
    write(folder/'campaign-bindings.json',plan)
    write(folder/'homeland-sites.json',dict(posts=where.posts,encounters=hunt))
    print('Installed',len(journal),'quests',len(speakers),'speakers',len(hunt),'encounters',flush=True)
