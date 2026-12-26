#!/usr/bin/env python3
"""Non-destructive full Covenant build, from Seven Roads R9 + its story pass."""
import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

import covenant_port_city as port
import covenant_provinces as provinces
import covenant_royal_city as royal
from covenant_shared_districts import yard_walks
import covenant_habitats as habitats
from covenant_campaign import actor, add_choice, write
from covenant_wardrobe import appearance
from covenant_residents import dress
from covenant_continent import (ARCHIVE, BURNT, CAMPAIGN, CODES, Continent, DX, DZ, FULL,
                                CURRENT_DRAFT,
                                CAPITALS, radius, GENTLE, NAMES, ORIGIN, PORT, REGISTER, ROYAL, SEVEN,
                                SITES, terrain, translated)
from covenant_ground import BIN, Ground, OLD, editor
from covenant_library import LOCAL, read
from covenant_models import bind, lookup, stage
from covenant_streets import Streets, samples

REVISION = 17
ROLES = dict(guard='ranger', merchant='weapon-merchant', noble='arden', worker='evin',
             soldier='quarry-watch', dwarf='borin', dwarven='borin', aelari='nivelle',
             elf='talan', sylvari='maerin', scribe='lysa', sailor='torren', hunter='ranger',
             korrath='garrick', cook='sella', smith='joss', farmer='brenna', woman='evin')


def harbour(name):
    x,z = port.CONTACTS[name]
    return PORT[0]+x,PORT[1]+z


def roads(zone,g,name,line,width,level=None):
    # Break long paths into linked editor splines, sharing the final point.
    vertices = []
    for a,b in zip(line,line[1:]):
        length = math.dist(a,b)
        if length < .25:
            continue
        count = math.ceil(length/144)
        for i in range(count):
            vertices.append([round(u+(v-u)*i/count,3) for u,v in zip(a,b)])
    line = vertices+[line[-1]]
    for offset in range(0,len(line)-1,63):
        points = [g.feet(x,z) if level is None else [x,level,z] for x,z in line[offset:offset+64]]
        zone['paths'].append(dict(id=440000+len(zone['paths']),
                                  name=name + (f' {offset//63+1}' if offset else ''),
                                  points=points,width_metres=width,
                                  kind='road' if level is None else 'stream'))


def old_town(x,z):
    return habitats.city(x,z) and math.dist((x,z),REGISTER)>35


def shape_paths(zone,g):
    saved = zone['paths']
    zone['paths'] = []
    for p in saved:
        if p['id'] in (93200,10057,10058,10059) or 10073<=p['id']<=10081:
            continue
        if p['id']==10021:
            p['points'] = [pt for pt in p['points'] if pt[0]<5726]+[[5730,0,4878]]
        points = []
        for x,y,z in p['points']:
            u,v = translated((x,z))
            points.append(g.feet(u,v) if p['kind']=='road' else [u,y,v])
        p['points'] = points
        zone['paths'].append(p)
    for name,line,width in g.routes:
        if name=='Embassy Highway':
            line.insert(1,[ROYAL[0]+175,ROYAL[1]])
        elif name=='Tidehold harbour road':
            line.insert(-1,[PORT[0]-556,PORT[1]])
        # Follow the existing lanes through each settlement instead of sending
        # the cost-field route through the nearest house, tree or mine brace.
        elif name=='Deepward cart road':
            line[:3]=[[6410,6818],[6425,6822],[6435,6820],[6441,6808],[6444,6787],[6447,6770]]
        elif name=='North Stores post road':
            line[1:2]=[[10550,9477],[10550.2,9472],[10550,9469],[10549,9466],[10549,9462],[10554,9459]]
        elif name=='The Green Stair':
            line[1:5]=[[7681,11735],[7698,11733],[7714,11733],[7721,11744],[7723,11753]]
        elif name=='Treaty caravan road':
            line[1:2]=[[8440,7795],[8431,7795],[8424,7793]]
        elif name=='Pillar Road':
            line[-2:-1]=[[7897,11459],[7893,11455],[7882,11454],[7877,11457],[7877,11465]]
        roads(zone,g,name,line,width)


def shift_groups(zone,g,old):
    # A handful of outdoor pack volumes formerly occupied the new wards.
    # Keep the template IDs because independent patrols reference them.
    open_country = [(5390,4990),(5460,4704),(6160,5290),(6220,4740),(5740,4540),
                    (6240,5012),(6310,4684),(5532,5140),(6180,5148),(5700,4616),
                    (6050,5420),(5490,5332),(5280,5140),(6230,4520)]
    for group in zone['spawn_groups']:
        vol = group['volume']
        x,z = np.mean(vol['polygon'],axis=0)
        u,v = translated((x,z))
        if 63000<=group['id']<=63004:
            u,v = u+BURNT[0]-REGISTER[0],v+BURNT[1]-REGISTER[1]
        elif group['id']>=100000 and habitats.city(u,v,52):
            u,v = translated(open_country.pop(0))
        dy = g(u,v)-old(x,z)
        vol['polygon'] = [[round(a+u-x,4),round(b+v-z,4)] for a,b in vol['polygon']]
        vol['min_y'] += dy
        vol['max_y'] += dy
        if abs(dy)>.15:
            ys = [g(*pt) for pt in vol['polygon']]
            vol.update(min_y=min(vol['min_y'],min(ys)-2),max_y=max(vol['max_y'],max(ys)+2))


def rebase(g,root,campaign=CAMPAIGN):
    zone = read(campaign/'realm.zone.json')
    imp = zone['imported_terrain']
    old = Ground(Path(imp['package']))
    zone.update(name='The Covenant Realm',origin=ORIGIN,imported_terrain=g.descriptor(root))
    x,y,z = zone['spawn']
    zone['spawn'] = [x+DX,y,z+DZ]
    shape_paths(zone,g)
    shift_groups(zone,g,old)
    for m in zone['markers']:
        x,y,z = m['position']
        u,v = translated((x,z))
        if m['id'] in (53030,53031,53032):
            key = m['definition'].split('.')[-1]
            u,v = harbour('office' if key=='amabel' else key)
            m['position'] = [u,port.DECK,v]
        else:
            m['position'] = [u,round(y+g(u,v)-old(x,z),5),v]
    for area in zone['quest_areas']:
        x,y,z = [(a+b)*.5 for a,b in zip(area['min'],area['max'])]
        u,v = translated((x,z))
        if area['definition']=='theia.area.story.quay':
            u,v = harbour('quay')
        for k in ('min','max'):
            a,b,c = area[k]
            area[k] = [a+u-x,b,c+v-z]
    stamps = []
    for page in imp['journal']:
        for stamp in page:
            p = stamp['paint']
            x,z = translated(p['centre'])
            if habitats.city(x,z):
                continue
            p['centre'] = [x,z]
            stamps.append(stamp)
    zone['imported_terrain']['journal'] = [stamps[i:i+128] for i in range(0,len(stamps),128)]
    return zone,old


def resettle(zone,ground,old,r):
    """Use the original pre-harbour layer to recover the unoccupied western shore."""
    cat = read(SEVEN/'scenery/catalog.json')
    original = read(SEVEN/'scenery'/cat['regional_layer']['file'])
    x0,_,z0 = original['origin']
    cleared = habitats.reservations(ground,6)
    tally = Counter()

    def change(x,y,z,terrain_only=False):
        a,b = translated((x,z))
        if math.dist((a,b),REGISTER)<=35:
            a += BURNT[0]-REGISTER[0]
            b += BURNT[1]-REGISTER[1]
            tally['moved'] += 1
        elif habitats.city(a,b) or math.dist((a,b),BURNT)<45:
            tally['replaced'] += 1
            return None
        elif cleared[int(b/4),int(a/4)] and terrain_only:
            tally['road_clearance'] += 1
            return None
        # Old and new elevations coincide throughout the interior of the seven
        # territories. Preserve each plinth's offset, including buried bases.
        dy = ground(a,b)-old(min(x,7295.99),min(z,8191.99))
        return [round(a-r.x0,3),round(y+dy,3),round(b-r.z0,3)]

    for p in zone['scenery']:
        x,y,z = p['position']
        loc = change(x,y,z)
        if loc:
            p['position'] = [loc[0]+r.x0,loc[1],loc[2]+r.z0]
        else:
            p['position'] = None
    zone['scenery'] = [p for p in zone['scenery'] if p['position']]
    ids = {a['id']:a for a in cat['assets']}
    foliage = [any(word in ids[key]['name'].lower() for word in (
        'tree','pine','rock','plant','cliff','bush','fern','shrub','stump','log','mushroom','grass'))
        for key in original['assets']]
    saved = {'assets':original['assets'],'instances':[]}
    for slot,x,y,z,yaw,scale in original['instances']:
        pt = change(x+x0,y,z+z0,foliage[slot])
        if pt:
            saved['instances'].append([slot,*pt,yaw,scale])
    for src,dest in [('trunks',r.trunks),('lights',r.layer.setdefault('lights',[]))]:
        for x,y,z,w,d in original[src]:
            pt = change(x+x0,y,z+z0,src=='trunks')
            if pt:
                dest.append([*pt,w,d])
    for row in original['objects']:
        x,y,z = row['center']
        pt = change(x+x0,y,z+z0)
        if pt:
            row['center'] = pt
            r.layer['objects'].append(row)
    print('R9 placement changes',dict(tally),flush=True)
    return saved


def charts():
    points = read(SEVEN/'map/overview.json')['landmarks']
    for p in points:
        x,z = translated(p['xz'])
        if p['name']=='The Burnt Register':
            x,z = BURNT
        if p['name']=='Valecrown':
            p['description'] = 'Royal Avenue opens onto the public index. Cross Lion Gate for the royal audience and the envoys’ galleries.'
        p['xz'] = [x,z]
    points.append(dict(name='Tidehold',major=True,xz=list(harbour('office')),
                       description='Follow the Embassy Highway east from Valecrown. The High Ruler’s office faces the four delegations on the road to the quay.'))
    return points


def ground_rewards(gameplay, ground):
    # Ground collection points are absolute coordinates in the rewards
    # catalogue, independent of the quest areas and the visible map marks.
    rewards = read(gameplay/'rewards.json')
    for reward in rewards['rewards']:
        if pickup := reward.get('ground'):
            x,_,z = pickup['position']
            pickup['position'] = ground.feet(*translated((x,z)))
    write(gameplay/'rewards.json',rewards)


# Preserve R11's numeric marker order and the appearance seed stream used by
# the legacy contacts. New residents and map pins are appended after that set.
RETURNING = dict(D3='merrik volda thorek berrit molda sten',
                 K3='kavren havra durnak odrava krodan tovrek',
                 A3='aelwen nimarel calenor ilyen lethiel yllareth')
STATURE = dict(D3='dwarven', A3='aelari', K3='korrath')
GATES = dict(D3=108, K3=47, A3=35)
CONVERSATIONS = {
    'd3-bromund': ('Who speaks for the smaller holds?',
                   'Their own people. Sit at the end of the table and you can hear a pump keeper as clearly as you hear me. We widened the aisle for the carts. It turned out to be good for the acoustics.'),
    'd3-brynja': ('How do you know when a tooth needs changing?',
                  'See the bright patch on the inside edge? The shaft is pulling sideways. We can cut a new tooth before supper. Leave it another week and we’ll be cutting a new shaft.'),
    'd3-vigar': ('Can I walk out through the North Gallery?',
                 'Follow the line of pillars north. The carts keep to the middle. If you hear a whistle, step into a bay and let the loaded teams pass.'),
    'a3-seralyth': ('Why hold court among the trees?',
                    'When the canopy takes a wound we see it here, sometimes before the first runner arrives. And the people who tend it can walk straight into my court.'),
    'a3-nimarel': ('Where can I cross above the carts?',
                   'Go south from the market and follow the foot of the High Leaf Walk out to either end. Both slopes are broad enough for a litter. From the crown you can see all the way back to court.'),
    'a3-aelwen': ('How do you find your way after dark?',
                  'Listen before you look. Water falling in a narrow channel sounds quite different from water slipping into a pool. I know the turn for home by ear.'),
    'k3-dromak': ('Why leave the centre of the circle open?',
                  'Stand there and look around. You can see the face of every person who heard you. When I speak, I stand there too.'),
    'k3-kavren': ('What happens when two accounts disagree?',
                  'I ask both speakers where they stood. A rider can see over a wall. A child at the foot of it can hear what the rider missed. I keep both accounts.'),
    'k3-krodan': ('What wears out first on a long march?',
                  'Straps, then buckles. I keep a handful ready for Stonewatch. I can make a fine blade, but a dropped pack will cost you a day on the uplands.'),
}


def facing(x, z, paths):
    # Face approaching pedestrians. For a person exactly on a path, look
    # along the street rather than deriving a heading from a zero vector.
    points = (p for _, line, *_ in paths for p in samples(line, .8))
    a,b = min(points, key=lambda p: math.hypot(x-p[0],z-p[1]))
    return round(math.degrees(math.atan2(x-a,z-b))) % 360


def populate(zone,r,gameplay,districts):
    ground_rewards(gameplay,r.ground)
    dialogue = read(gameplay/'dialogue.json')
    markers = charts()
    walks, pins, original, newcomers, crews = [], [], [], [], []
    for code,report in districts.items():
        for path in report['roads']:
            roads(zone,r.ground,*path)
        for water in report.get('waters',[]):
            roads(zone,r.ground,*water)
        walks.extend(report['walks'])
        walks.extend(report.get('elevated_walks',[]))
        for index,(name,x,z,text) in enumerate(report['landmarks']):
            target = pins if code in CAPITALS and index >= 4 else markers
            target.append(dict(name=name,xz=[x,z],description=text,
                               major=index==0 and code not in ('S1','H3')))
        if code in CAPITALS:
            by_id = {p[0]:p for p in report['people']}
            for slug in RETURNING[code].split():
                original.append((code,by_id.pop(code.lower()+'-'+slug)))
            newcomers.extend((code,p) for p in by_id.values())
        else:
            # Keep marker keys for the original shifts and capital residents.
            for p in report['people']:
                slug = p[0].removeprefix(code.lower()+'-')
                target = crews if code.lower()+'-'+slug in provinces.SHARED_CAST else original
                target.append((code,p))
    markers.extend(pins)
    wardrobe = []
    for code,(slug,name,x,z,role,greeting) in original + newcomers + crews:
        prefix = code.lower()+'-'
        slug = prefix + slug.removeprefix(prefix)
        key = ROLES.get(role,'villager')
        if code in ('D2','D3'):
            key = ('torven','dagna','borin')[len(zone['markers'])%3]
        elif code=='A3':
            key = ('talan','maerin','rhael','nivelle')[len(zone['markers'])%4]
        if not any(m.get('definition','').endswith('.'+key) for m in zone['markers']):
            key = 'ranger'
        yaw = int.from_bytes(hashlib.sha256(slug.encode()).digest()[:2],'big') % 360
        if code in CAPITALS or slug in provinces.SHARED_CAST:
            plan = districts[code]
            yaw = facing(x,z,plan['roads']+plan['walks'])
        actor(zone,dialogue,r.ground(x,z),slug,(name,x,z,yaw,key,greeting),
              470000+len(zone['markers']))
        if code in CAPITALS:
            wardrobe.append((zone['markers'][-1],code,slug,name,role))
            if slug in CONVERSATIONS:
                add_choice(dialogue['contacts'][-1], 'theia.people.'+slug+'.life',
                           *CONVERSATIONS[slug], None)
    for marker,code,slug,name,role in wardrobe:
        marker['npc'] = dict(stature=STATURE[code],appearance=appearance(code,slug,name,role))
    # Resolve the occupational clothing and linked skin swatches only after
    # all old and new identities have been reconciled.
    dress(zone,provinces.SHARED_CAST)
    write(gameplay/'dialogue.json',dialogue)
    areas = read(gameplay/'quest_areas.json')
    areas['areas'] = [dict(id=a['definition'],name=a['name'],min=a['min'],max=a['max'],
                            map_objectives=a['map_objectives']) for a in zone['quest_areas']]
    write(gameplay/'quest_areas.json',areas)
    return markers,walks


def stage_layer(directory,r,saved):
    cat = read(SEVEN/'scenery/catalog.json')
    inventory = {entry['id']:entry for entry in cat['assets']}
    layers = r.layer
    layers['trunks'] = r.trunks
    assets = saved['assets']
    slots = []
    for key in layers['assets']:
        model = r.models[key]
        if model['id'] not in assets:
            assets.append(model['id'])
        slots.append(assets.index(model['id']))
        if model['id'] not in inventory:
            inventory[model['id']] = stage(key,model,directory)[0]
    placements = saved['instances']
    for row in [record for _,record,_,_ in r.entries]+layers['instances']:
        row[0] = slots[row[0]]
        placements.append(row)
    # Each model needs exactly one source placement for the editor to attach
    # the GLB nodes to. Keep all the surviving selectable R9 assets too.
    seen = {p['asset'] for p in r.zone['scenery']}
    ids = [p['id'] for p in r.zone['scenery']]
    fresh = max(ids)+1
    keep = []
    for row in placements:
        i,x,y,z,yaw,scale = row
        key = assets[i]
        if key in seen:
            keep.append(row)
            continue
        seen.add(key)
        r.zone['scenery'].append(dict(id=fresh,name=inventory[key]['name'],asset=key,
            position=[x+r.x0,y,z+r.z0],yaw_degrees=yaw,scale=scale))
        fresh += 1
    retained = [key for key in assets if key in seen]
    if len(retained)!=len(assets):
        remap = {i:retained.index(key) for i,key in enumerate(assets) if key in seen}
        for row in keep:
            row[0] = remap[row[0]]
    layers.update(assets=retained,instances=keep)
    raw = json.dumps(layers,separators=(',',':'),allow_nan=False).encode()
    cat.update(assets=list(inventory.values()),regional_layer=bind(directory,raw,'.layer.json'))
    write(directory/'catalog.json',cat)
    print('Staged layer', {k:len(v) for k,v in layers.items() if isinstance(v,list)},flush=True)


def paint_strokes(zone, strokes):
    """Preflight the editor's 8-bit blend rounding. Saturated paint is a no-op,
    which would cause the editor to reject the entire transaction.
    """
    channels = {'grass':0,'dirt':1,'rock':2,'sand':3}
    weights = np.zeros((8001,8001,4),dtype=np.uint8)
    pages = zone['imported_terrain']['journal']
    accepted = []
    for existing,rows in [(True,(s for page in pages for s in page)),(False,strokes)]:
        for stroke in rows:
            paint = stroke['paint']
            x,z = paint['centre']
            radius = paint['radius_metres']
            x0,z0 = int((x-radius)//2),int((z-radius)//2)
            x1,z1 = int((x+radius)//2)+1,int((z+radius)//2)+1
            dist = np.hypot(np.arange(x0,x1)[None,:]*2-x,np.arange(z0,z1)[:,None]*2-z)
            influence = np.maximum(1-dist/radius,0).astype(np.float32)*paint['blend']
            view = weights[z0:z1,x0:x1]
            cur = np.dstack([view,255-view.sum(axis=2)]).astype(np.float32)
            after = np.floor(cur*(1-influence[:,:,None])+.5)
            i = channels[paint['surface']]
            after[:,:,i] += 255-after.sum(axis=2)
            if existing or np.max(np.abs(after-cur))>=2:
                view[:] = after[:,:,:4]
                if not existing:
                    accepted.append(stroke)
    return accepted


def build(root,folder,exclude=(),campaign=CAMPAIGN,archive=ARCHIVE):
    import covenant_ashen_reach as ashen
    from covenant_hostiles import stage as stage_hostiles
    from covenant_escarpments import scatter as dress_cliffs
    from covenant_homelands import install as install_homelands
    from covenant_verges import decorate
    import covenant_waystations

    ground = Continent(root)
    zone,old = rebase(ground,root,campaign)
    for name in ('scenery','gameplay'):
        shutil.copytree(campaign/name,folder/name,ignore=shutil.ignore_patterns(
            '*.layer.json','field-enemies.json','catalog.json') if name=='scenery' else None)
    shutil.copyfile(campaign/'campaign-bindings.json', folder/'campaign-bindings.json')
    r = Streets(zone,ground,lookup() | port.extras())
    saved = resettle(zone,ground,old,r)
    # R9's painted path journal was retained, including the Stoneford bridge.
    for _,line,width in ground.routes:
        for n,(x,z) in enumerate(samples(line,3.7)):
            r.paint(x,z,width*(.96+.07*math.sin(n*.21)),'dirt',.92)
    # The exported ocean uses the same translucent water surface as the river.
    for x in range(0,16000,200):
        for z in range(100,16000,200):
            if ground.samples[(z-100)//2:(z+100)//2+1,x//2:x//2+101].min()<port.SEA:
                r.put('nature.river-plane-01',x+100,z,0,40,level=port.SEA)
    survey = {}
    plans = {}
    for code,site in dict(H3=ROYAL,S1=PORT,**SITES).items():
        def sizes():
            return Counter(instances=len(r.entries)+len(r.layer['instances']),
                           boxes=len(r.layer['objects']),lights=len(r.layer['lights']),trunks=len(r.trunks))
        before = sizes()
        if code=='H3':
            plan = royal.build(r,site)
        elif code=='S1':
            plan = port.build(r,site)
        else:
            plan = provinces.build(r,code,site)
        plans[code] = plan
        survey[code] = dict(sizes()-before,residents=len(plan['people']))
        print(code,survey[code],flush=True)
    markers,walks = populate(zone,r,folder/'gameplay',plans)
    walks.extend(yard_walks(SITES))
    verges = decorate(r,saved)
    habitat = habitats.scatter(r)
    covenant_waystations.build(r,markers)
    # Reserve all actual encounter homes and objectives before seating large
    # cliff pieces. Only scenery is appended between this and the editor bake.
    obstacles = dict(r.layer,trunks=r.trunks)
    rows,counts = habitats.field(zone,ground,obstacles,exclude,campaign)
    install_homelands(folder,zone,ground,obstacles)
    escarpments = dress_cliffs(r,rows)
    # Keep the R16 procedural passes on their original inputs. Only the
    # unclaimed peninsula receives new earthworks and placements.
    terrain_data = ashen.terrain(ground,root,folder,archive)
    zone['imported_terrain'].update(terrain_data)
    r.layer['terrain_identity'] = terrain_data['identity']
    survey['AR'] = ashen.install(r,folder,markers,walks,roads)
    write(folder/'walks.json', walks)
    stage_layer(folder/'scenery',r,saved)
    stage_hostiles(folder/'scenery/enemies')
    write(folder/'scenery/field-enemies.json',rows)
    write(folder/'districts.json',dict(districts=survey,habitats=habitat,escarpments=escarpments,
                                       verges=verges,field_candidates=counts))
    print('Field proposals',len(rows),'landmarks',len(markers),'brush stamps',len(r.strokes),flush=True)
    from covenant_realm_chart import chart
    chart(folder/'map',zone,ground,r.layer,markers, label_alliances={ashen.REGION: 'dominion'})
    # Carry out all new paint operations as actual Bevy editor transactions.
    write(folder/'source.zone.json',zone)
    commands = paint_strokes(zone,r.strokes)
    print('Effective paint edits',len(commands),flush=True)
    editor(folder/'source.zone.json',commands,folder/'realm.zone.json',folder/'scenery/catalog.json')


def export(folder, arrival=None):
    source = arrival or folder
    revision = (read(folder/'playtest/world/world.manifest.json')['revision']
                if arrival else REVISION)
    args = [BIN/'theia-zone-editor','--headless','--zone',source/'realm.zone.json',
        '--scenery-library',folder/'scenery/catalog.json','--export',source/'playtest',
        '--content-id','theia.zone.covenant-full','--revision',str(revision),
        '--gameplay-template',folder/'gameplay/gameplay.manifest.json',
        '--population','--population-creature',folder/'gameplay/creature.json',
        '--navigation-baker',BIN/'theia-nav-bake','--creature-asset',OLD/'creature.glb',
        '--population-spacing','3']
    subprocess.run(args,env=dict(os.environ,THEIA_NAV_TILE_CACHE=str(LOCAL/'tile-cache')),check=True)


def arrival_points():
    # All starts are on public lanes, outside the royal and embassy doors.
    from covenant_ashen_reach import PIER
    return {'ashen-reach':PIER, 'valecrown':(ROYAL[0],ROYAL[1]-8), 'tidehold':(PORT[0]-296,PORT[1]),
            'stoneford':translated((3484,4678)), 'orndal':translated((1568,1732)),
            'boughstead':translated((1626,6536)), 'ridgewatch':translated((3228,6804)),
            'border-pass':translated((3746,3150)), 'old-mine':translated((1968,1932)),
            'crowsack-yard':translated((1216,3423)),
            **{NAMES[CODES.index(code)].lower().replace(' ','-'):(x,z+GATES.get(code,0))
               for code,(x,z) in SITES.items()}}


def share_arrival_assets(folder, start):
    """Share only byte-identical, immutable assets within the same playtest.

    Authoring files, spawn-specific configuration and journals remain separate.
    A tile can carry a different navigation digest even with the same name.
    """
    import filecmp
    base, variant = folder/'playtest', start/'playtest'
    for sub in ('world/heightfield', 'navigation', 'world', 'enemies', 'wildlife'):
        for file in (variant/sub).glob('*'):
            if sub=='world' and file.name!='terrain.glb':
                continue
            other = base/sub/file.name
            if (not file.is_file() or not other.is_file() or file.is_symlink()
                    or other.is_symlink() or file.samefile(other)):
                continue
            if filecmp.cmp(file, other, shallow=False):
                link = file.with_suffix(file.suffix+'.shared')
                os.link(other,link)
                link.replace(file)


def arrival(folder,key):
    from prepare_covenant_settlements import surface_sampler
    source = folder/'realm.zone.json'
    baseline = read(source)
    if baseline['origin']!=ORIGIN or not (folder/'playtest/population-export.json').is_file():
        raise ValueError('Complete the main continental export first')
    if key=='ashen-reach' and 'AR' not in read(folder/'districts.json')['districts']:
        raise ValueError('Ashen Reach requires the R17 full realm')
    x,z = arrival_points()[key]
    # A frozen export retains its original paths in the population digest.
    # Resolve a moved heightfield for editing without rewriting those bytes.
    heights = folder/'terrain/heights'
    original = Path(baseline['imported_terrain']['package'])
    relocated = heights.is_dir() and original != heights
    sample = surface_sampler(heights if relocated else original)
    position = [x,sample(x,z),z]
    dest = folder/'starts'/key
    if dest.exists():
        alternate = read(dest/'realm.zone.json')
        if relocated and alternate['imported_terrain']['package'] == str(heights):
            alternate['imported_terrain']['package'] = str(original)
        if (alternate!=dict(baseline,spawn=position)
                or not (dest/'playtest/population-export.json').is_file()):
            raise ValueError('Incomplete or stale alternate arrival')
        return
    dest.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=dest.parent) as tmp:
        print('Baking a separate starting position in',key,flush=True)
        start = Path(tmp)
        if relocated:
            baseline['imported_terrain']['package'] = str(heights)
            source = start/'working-input.zone.json'
            write(source, baseline)
        editor(source,[dict(op='set_spawn',position=position)],start/'realm.zone.json',
               folder/'scenery/catalog.json')
        if relocated:
            source.unlink()
        if read(start/'realm.zone.json')!=dict(baseline,spawn=position):
            raise ValueError('An arrival should change only the spawn')
        export(folder,start)
        # Keep the editor's diagnostic paths usable after the atomic rename.
        report = start/'playtest/population-export.json'
        report.write_text(report.read_text().replace(str(start/'playtest'),str(dest/'playtest')))
        share_arrival_assets(folder,start)
        start.rename(dest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=FULL)
    parser.add_argument('--campaign',type=Path,default=CAMPAIGN,help='Fresh Seven Roads campaign draft')
    parser.add_argument('--archive',type=Path,default=ARCHIVE)
    parser.add_argument('--gentle',type=Path,default=GENTLE)
    parser.add_argument('--name',default=CURRENT_DRAFT)
    parser.add_argument('--draft-only',action='store_true')
    parser.add_argument('--export-only',action='store_true')
    parser.add_argument('--start',choices=arrival_points(),action='append',default=[])
    args = parser.parse_args()
    root = args.root.resolve()
    if not args.name.isidentifier():
        parser.error('Choose a single draft name')
    dest = root/args.name
    if not args.export_only and not args.start:
        if dest.exists():
            parser.error(f'{dest} exists. Use a new name or --export-only.')
        if not (root/'terrain').exists():
            terrain(root/'terrain',args.archive,args.gentle)
        if read(root/'terrain/survey.json').get('district_radii')!={k:radius(k) for k in SITES}:
            parser.error('The terrain predates the capital gates. Choose a fresh --root.')
        with TemporaryDirectory(dir=root) as tmp:
            draft = Path(tmp)
            build(root/'terrain',draft,campaign=args.campaign.resolve(),archive=args.archive)
            # Both authoring files must point at the final immutable package.
            for path in (draft/'realm.zone.json', draft/'source.zone.json'):
                data = read(path)
                data['imported_terrain']['package'] = str(dest/'terrain/heights')
                write(path, data)
            draft.rename(dest)
    if not args.draft_only and not args.start:
        export(dest)
    for key in args.start:
        arrival(dest,key)


if __name__=='__main__':
    main()
