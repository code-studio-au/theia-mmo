"""Covenant field encounters, graded camps and checked regional distributions."""
from collections import Counter, defaultdict
import csv
import math
import shutil
from random import Random

import numpy as np

from covenant_ground import SITES
from covenant_library import read, write
from covenant_streets import shift

# X, Z, entry bearing, map name, named enemy, model, sentries, associates,
# level and local account. The terrain grade, artwork and unit homes share one frame.
CAMPS = {
 1: [
    (1216,3392,0,'Crowsack Yard','Grinny Two-Sacks','goblin_chief','goblin','goblin',3,
     'Yellow grain on the north road leads back to stolen sacks.'),
    (1344,2880,-86,'The Briar Pens','Lorn of the Briars','werewolf','werewolf','bat',4,
     'There are claw marks on the inside of the old hurdles.'),
    (576,2752,143,'Bluewick Apiary','Mother Wick','witch','bee','spider',5,
     'The beekeeper sold her last jar of honey a year ago.')],
 2: [
    (3264,4416,-44,'The False Customs','Captain Edda Rill','pirate_captain','pirate','pirate',7,
     'Wagons pay twice for the same bridge. Follow the second set of seals.'),
    (2752,4288,135,'Split Axle','Kip the Leveller','goblin_chief','goblin','troll',8,
     'Broken wheels, fresh spokes and a pile of stolen road money.'),
    (4544,5312,-57,'Greyfall East Cut','Hollow Harl','golem','skeleton','golem',10,
     'A tapping sound travels through the abandoned stone workings.')],
 3: [
    (5824,5056,135,'The Burnt Register','Registrar Venn','zombie','skeleton','zombie',12,
     'The names in the burned ledger still answer the evening roll.'),
    (5184,4672,-40,'Gilded Toll','Lady of Dusk','dark_elf','dark_elf','witch',13,
     'An old court has begun collecting its own tribute.'),
    (6336,4288,-36,'Night Oven Hollow','Ashmouth','demon','magma','golem',15,
     'Black glass from the abandoned kilns has turned up in royal flour.')],
 4: [
    (1216,1600,22,'Slagpicker Row','Dint Brassfinger','goblin_chief','goblin','magma',3,
     'The missing ore wagons bear a second shift mark.'),
    (2112,2112,-141,'Cold Shift','The Last Foreman','giant','troll','goblin',5,
     'The old shift bell rings from a yard that closed before the collapse.'),
    (2624,2112,-105,'Vein of Embers','The Red Seam','golem','magma','golem',7,
     'Stone hands guard the last unworked shelf.')],
 10: [
    (1984,6592,111,'Silkpress','Orchard Widow','spider','spider','bee',3,
     'Fine silk binds the missing presses shut.'),
    (2368,6976,180,'The Root Parliament','Old Curlbark','treant','treant','bee',5,
     'The old fruit trees have gathered around the boundary stone.'),
    (1216,6464,79,'The Still Garden','Nessa of the Veil','witch','cobra','spider',7,
     'The missing mint jars stand open around the ruined shrine.')],
 11: [
    (2624,6848,176,'The Empty Kennels','Blackthorn','werewolf','werewolf','bat',10,
     'The last patrol heard its own whistle from beyond the ridge.'),
    (3520,6080,44,'Bitterleaf Lodge','The Antler Judge','dark_elf','dark_elf','treant',12,
     'A hunting party has turned its watch against the game hall.'),
    (4160,6336,-151,'The Broken Perch','Cloudscar','dragon','bat','cobra',14,
     'A scorched nest rests among the broken watchstones.')],
 14: [
    (3520,3008,0,'The Unlit Gate','Varka the Toll','troll','troll','goblin',16,
     'The loaned lamps are piled against the wrong side of the gate.'),
    (4160,2880,-79,'Flagless Court','Captain Saltglass','pirate_captain','pirate','dark_elf',18,
     'A shipless crew sells safe passage under stolen colours.'),
    (2752,3520,168,'Oathbreak Rise','Vow-Eater','demon','skeleton','demon',20,
     'Two broken seals lie beneath the old truce stones.')],
}

# In each territory the bands nearest habitation are deliberately lower level.
# Bias a different mix in wooded hollows, upland shelves and roadside patches.
REGIONS = {
 1: ('millhaven',1,5,'goblin bee spider goblin','werewolf spider bee','goblin bat werewolf'),
 2: ('stoneford',5,10,'pirate goblin pirate','cobra werewolf spider','troll golem goblin'),
 3: ('valecrown',10,15,'skeleton dark_elf zombie','witch bat cobra','golem dark_elf skeleton'),
 4: ('orndal',1,7,'goblin bat goblin','magma spider bat','golem troll goblin'),
 10: ('greenward',1,7,'bee goblin spider','treant cobra spider bee','witch treant bat'),
 11: ('canopy',8,14,'dark_elf werewolf','werewolf treant spider','troll bat dark_elf'),
 14: ('treaty',15,20,'pirate goblin troll','dark_elf skeleton witch','demon troll giant')
}
NAMES = {
 'goblin': ('Sack Snatcher','Road Scrapper','Cinder Goblin'),
 'pirate': ('Toll Runner','Smuggler','Cutpurse'),
 'skeleton': ('Tally Clerk','Bone Watchman','Unquiet Guard'),
 'dark_elf': ('Veil Scout','Dusk Reeve','Hollow Seer'),
 'zombie': ('Ash Drudge','Pale Collector','Charred Clerk'),
 'troll': ('Lane Bully','Briar Troll','Shale Breaker'),
 'golem': ('Rusted Warden','Clay Shaper','Seam Walker'),
 'giant': ('Pass Giant','Bog Giant','Stone Giant'),
 'witch': ('Hedge Witch','Bitterleaf Hag','Slate Oracle'),
 'werewolf': ('Drove Stalker','Briar Howler','Greyhide'),
 'treant': ('Snarebough','Hollow Trunk','Old Knothorn'),
 'magma': ('Coal Scuttler','Cinderling','Living Slag'),
 'demon': ('Oath Collector','Hollow Tempter','Cinder Fiend'),
 'bee': ('Field Stinger','Wild Swarm','Honey Thief'),
 'bat': ('Sootwing','Dusk Bat','Slate Bat'),
 'cobra': ('Ditch Adder','Moss Cobra','Stone Adder'),
 'spider': ('Fence Spinner','Silk Creeper','Crag Weaver'),
}
WILDLIFE = {
    1:'hen sheep sheep goat deer fox squirrel rabbit',
    2:'goat deer boar fox deer squirrel boar rabbit',
    3:'sheep deer hen boar fox goat deer squirrel',
    4:'goat reindeer reindeer goat reindeer fox goat reindeer',
    10:'squirrel deer boar squirrel deer rabbit deer fox',
    11:'deer boar fox reindeer squirrel deer boar goat',
    14:'goat sheep fox boar deer goat boar reindeer',
}


def grade_camps(grade):
    for camps in CAMPS.values():
        for x,z,*_ in camps:
            grade(x,z,35,28)


def _group(scene, number, x, z, dx, dz, yaw, species, count, level, name, roam=0., boss=False):
    # Use an inset six-sided volume and a short approach at one end. Rotate it
    # with the slope and the camp approach instead of lining up world-axis boxes.
    ground = scene.ground
    polygon = [[round(v,3) for v in shift(x,z,yaw,u*dx,w*dz)]
               for u,w in [(0,-1),(.9,-.7),(1,.67),(.12,1),(-.95,.77),(-1,-.67)]]
    heights = [ground(*p) for p in polygon]+[ground(x,z)]
    wildlife = species in ('rabbit','fox','deer','boar','sheep','goat','squirrel','hen','reindeer')
    group = dict(id=number, name=name, enabled=True, seed=1539*number+11,
                 creature=f'theia.wildlife.{species}' if wildlife else 'theia.dev.training-creature',
                 volume=dict(polygon=polygon,min_y=min(heights)-2,max_y=max(heights)+2),
                 target_alive=count,respawn_seconds=42 if wildlife else 30,
                 roam_radius_metres=roam)
    if not wildlife:
        group.update(model=f'theia.foe.{species}.{level}'+('.boss' if boss else ''),
                     rank='veteran_dangerous' if boss else 'dangerous')
    scene.zone['spawn_groups'].append(group)
    return group


def _camp(scene, region, index, data):
    x,z,yaw,title,boss,model,guard,other,level,story = data
    def at(u,v):
        return shift(x,z,yaw,u,v)
    def put(key,u,v,s=1.,turn=0,**kw):
        scene.put(key,*at(u,v),yaw+turn,s,**kw)
    scene.clear(x,z,37)
    scene.paint(x,z,23,'rock' if region==4 else 'dirt',.88)
    scene.path([at(0,2),at(-1,18),at(1,28),at(0,36)],4.1,blend=.74)
    theme = ('camp' if model in ('goblin_chief','troll','giant') else
             'port' if model=='pirate_captain' else
             'court' if model in ('dark_elf','demon','zombie') else
             'cut' if model=='golem' else 'wood')
    side = 1 if (index+region)%2 else -1
    if theme=='camp':
        put('gate',0,-22,1.36,180)
        put('platform',side*21,-16,1.3,-15,solid=True)
        put('thatch',-7,-18,1.73,40)
        put('wagon',side*23,8,1.18,66,solid=True)
        scene.fence(at(-18,-22),at(-6,-22),'timbers')
        scene.fence(at(6,-22),at(16,-22),'timbers')
        for i in (-1,1):
            put('tent',-19*i,19,1.8,155-i*35,solid=True)
            put('totem',i*5,17,1.2)
        if region==1:
            scene.stock(*at(-6,-15),yaw,'grain')
            put('strawman',-17,8,1.55,45)
    elif theme=='port':
        put('flood',-5,-24,1.65,10,solid=True)
        put('flotsam',12,-20,2.15,54,solid=True)
        put('canvas',-21,7,1.3,70,solid=True)
        put('platform',23,7,1.18,-38,solid=True)
        for i in (-1,1):
            scene.stock(*at(i*17,19),yaw,'wine')
            put('cask',i*7,-17,1.8,i*65)
            put('hitch',i*5,21,1.7,86)
    elif theme=='court':
        put('gap',-17*side,-24,2,37,solid=True,sink=1.1)
        put('ruin',12*side,-23,1.42,231,solid=True,sink=.5)
        for i in (-1,1):
            put('sentinel',i*6,-16,1.5,i*57,sink=.62)
            put('ruin' if i==side else 'gap',23*i,19,1.1,37,solid=True,sink=.8)
            put('silk',i*24,0,1.35,i*-82,solid=True)
    elif theme=='cut':
        put('derrick',-13,-23,1.48,25,solid=True)
        put('hoist',16,-24,1.65,-35,solid=True)
        for i in (-1,1):
            put('crag',i*25,0,1.26,37*i,sink=3,solid=True)
            put('orecart',i*5,20,1.28,65*i,solid=True)
            for j in range(8):
                put('ore',i*(5.6+.65*(j%3)),18+.69*(j//3),1.6,70*j,sink=.15)
    else:
        put('vinearch',0,-23,1.6,8,solid=True)
        for i in (-1,1):
            put('glow' if region==10 else 'oak',i*21,-17,1.39,70*i,solid='trunk')
            put('shelf',i*22,12,1.03,26*i,sink=2.7,solid=True)
            put('log',i*19,17,1.3,30*i,sink=.2)
            put('shrine',i*6,-18,.92,45*i)
    if model in ('werewolf','spider','witch'):
        for side in (-1,1):
            scene.fence(at(7*side,22),at(15*side,22),'rails')
            put('stump',6*side,22,2.1,67,sink=.55)
    if model in ('goblin_chief','pirate_captain'):
        put('coal',-4,-12,1.64)
    else:
        put('morels' if theme=='wood' else 'chips',-4,-12,2.35,23)
    for side in (-1,1):
        scene.knot(*at(side*17,-18),13,('fern','lily','shrub','grasses'),3.7)
        scene.knot(*at(side*21,11),10,('grasses','fern','aster'),3.3)
        scene.stock(*at(side*20,-7),yaw-31*side,'timber' if theme!='port' else 'cargo')
        put('bin',side*21,10,1.6,66)
    base=60000 + region*1000 + index*10
    for n,(u,v,dx,dz,sp,count) in enumerate([
            (0,-8,2.3,2.4,model,1), (-12,-4,4,6,guard,3), (12,-4,4,6,other,3),
            (-8,11,5,4,other,2), (8,11,5,4,guard,2)]):
        # The captain holds the centre. Each watch has its own bounded
        # polygon, so excursions turn back before the gate or another post.
        radius = (0., 5., 5., 4., 4.)[n]
        _group(scene,base+n,*at(u,v),dx,dz,yaw,sp,count,level if n==0 else level-1,
               boss if n==0 else NAMES[sp][0 if n>2 else 2],roam=radius,boss=n==0)
    scene.view('camp-'+str(base),*at(0,27),x,z,3.4,3.)
    return dict(region=region,name=title,boss=boss,model=model,level=level,story=story,
                group=base,xz=[x,z],entry=[round(t,1) for t in at(0,27)])


def field_sites(scene, rng):
    """Survey accessible parts of each drainage basin. One site per selected
    128 m tile, with independent, irregular footprints following the contours.
    Keep a corridor along every road and a wider margin beside safe sites.
    """
    ground = scene.ground
    zone = scene.zone
    reserved = list(scene.clearings)
    reserved.extend((*m['position'][::2],40) for m in zone['markers'])
    for g in zone['spawn_groups']:
        reserved.append((*np.mean(g['volume']['polygon'],axis=0),40))
    reserved = np.asarray(reserved)
    # Sampled in half-metre steps by Streets. The coarser screen has a two
    # metre safety margin. The export independently checks actual spawn feet.
    lanes = scene.lanes[::6]
    candidates = {key:[] for key in REGIONS}
    for j,i in np.argwhere(ground.mask[8::16,8::16]!=0):
        region=int(ground.mask[j*16+8,i*16+8])
        x0,z0=int(i)*128+64,int(j)*128+64
        best = None
        offsets=[(0,0),(-9,-9),(-10,11),(9,-11),(10,10)]
        if region==4:
            offsets.extend([(u,v) for u in (-28,0,28) for v in (-28,0,28) if u or v])
        for u,v in offsets:
            x,z=x0+u+rng.uniform(-3,3),z0+v+rng.uniform(-3,3)
            cx,cz=round(x/2),round(z/2)
            if np.any(ground.mask[int(z/8)-4:int(z/8)+5,int(x/8)-4:int(x/8)+5]!=region):
                continue
            if np.any((reserved[:,0]-x)**2+(reserved[:,1]-z)**2 < (reserved[:,2]+37)**2):
                continue
            radius=7 if region==4 else 10
            heights = ground.samples[cz-radius:cz+radius+1:2,cx-radius:cx+radius+1:2]
            if heights.min()<8 or np.ptp(heights)>13.8:
                continue
            vz,vx = np.gradient(heights,4.)
            gradient=np.hypot(vx,vz)
            if gradient.max()>.55:
                continue
            road=math.sqrt(float(np.min((lanes[:,0]-x)**2+(lanes[:,1]-z)**2)))
            if road<46:
                continue
            # Long axis follows the local slope tangent. Avoid voxel seams
            # at the entrance to the polygon when snapping the first point.
            bearing=math.degrees(math.atan2(float(vz.mean()),-float(vx.mean())))
            cost=float(gradient.mean()) + math.hypot(u,v)*.0014 + rng.random()*.018
            if best is None or cost<best[0]:
                best=(cost,x,z,bearing,road)
        if best is not None:
            candidates[region].append(best)
    return candidates


def wilderness(scene, rng):
    candidates=field_sites(scene,rng)
    for region,rows in candidates.items():
        site,lo,hi,*habitats=REGIONS[region]
        hub=SITES[site]
        def distance(row):
            return math.dist(row[1:3],hub)
        def corridor(row):
            return row[4]+.3*distance(row)+row[0]*310
        # Populate road shoulders and the first hills above each hub, then
        # distribute scouts across the largest remaining gaps in the interior.
        pool=sorted(rows,key=corridor)
        print('Survey',site,len(pool),'suitable cells',flush=True)
        if len(pool)<52:
            raise ValueError(f'Insufficient habitable land for {site}')
        selected=pool[:25]
        pool=pool[25:]
        while len(selected)<76 and pool:
            def priority(row):
                separation=min(math.dist(row[1:3],s[1:3]) for s in selected)
                return min(separation,480) - 189*row[0] - .027*row[4] + rng.random()*38
            choice=max(pool,key=priority)
            selected.append(choice)
            pool.remove(choice)
        wildlife=dict(zip(range(4,len(selected),10), WILDLIFE[region].split()))
        # Preserve the R8 clearing footprints for the tents, ruins and
        # surrounding trees. Only one scout occupies each wilderness post.
        broad = {14} | {n for n in range(16, 76) if (n-16) % 10 in (1,2,3,4,7,8,9)}
        for n,(_,x,z,bearing,road) in enumerate(selected):
            number=100000+region*1000+n
            wild=n in wildlife
            height=scene.ground(x,z)
            tier=0 if road<168 else 2 if height> (225 if region==4 else 100) else 1
            species=rng.choice(habitats[tier].split())
            t = min(1.,math.dist((x,z),hub)/1170.)
            level=max(lo,min(hi,round(lo+t*(hi-lo)+rng.uniform(-.9,.65))))
            count=1
            name=NAMES[species][tier]
            if wild:
                species = wildlife[n]
                count = 3 if n%20==4 else 4
                name = species.title()
            dx=rng.uniform(14,19) if not wild and n in broad else rng.uniform(10,15)
            dz=rng.uniform(8.5,13.8)
            if region==4:
                dx,dz=min(dx,13.),min(dz,10.)
            _group(scene,number,x,z,dx,dz,bearing,species,count,level,name,
                   rng.choice([3.,4.,5.]) if not wild else 4.)
            # A remnant of the activity at the edge of some clearings.
            u,v=shift(x,z,bearing,0,dz+5)
            if not wild and n%3==1:
                if species in ('pirate','goblin','dark_elf'):
                    scene.put('tent',u,v,bearing+170,1.3,solid=True)
                    scene.stock(*shift(u,v,bearing,4,0),bearing,'wine' if species=='pirate' else 'cargo')
                    scene.paint(u,v,6,'dirt',.68)
                elif species in ('golem','magma','troll','skeleton','zombie','demon'):
                    scene.put('orecart' if region==4 else 'sentinel',u,v,bearing+45,1.2,sink=.54)
                    scene.knot(u,v,7,('ore','chips') if region==4 else ('shrub','fern'),3.1)
                else:
                    scene.put('stump',u,v,bearing+20,1.86,sink=.46)
                    scene.knot(u,v,7,('fern','lily','morels'),3.1)
        print(site, 'field groups',len(selected), 'wildlife',len(wildlife),flush=True)


def review_homes(scene):
    """Keep the failed highland shelves as meadows and their props as
    landmarks. A walker can use them even where a pursuit cannot be baked.
    Do this after reserving the clearings so the canopy stays continuous.
    """
    # The first four pursuit bounds cross a drop of more than 256 m on
    # the northern boundary. One reaches a folded contour east of the glade.
    empty = {104028,104033,104035,104047,110073}
    groups=scene.zone['spawn_groups']
    groups[:]=[g for g in groups if g['id'] not in empty]
    for group in groups:
        if group['id'] in (110031,114037):
            # Approach the two upland groups from the lower shoulder.
            pts=group['volume']['polygon']
            pts[:]=pts[3:]+pts[:3]
    for i,(x,z) in enumerate(((1302,3659),(1430,3670),(1272,3681))):
        _group(scene,150001+i,x+4,z-1,3.2,4,0,'hen',3,1,'Hen',2)
    check_budget(scene)


def encounters(scene,out):
    scene.camps = [_camp(scene,r,n,c) for r,areas in CAMPS.items() for n,c in enumerate(areas)]
    write(out/'encounters.json',scene.camps)
    wilderness(scene,Random(173501))
    from covenant_camps import dress
    for region, sites in CAMPS.items():
        for index, camp in enumerate(sites):
            dress(scene,region,index,camp)


def check_budget(scene):
    counts=Counter()
    for g in scene.zone['spawn_groups']:
        if g.get('model'):
            x,z=g['volume']['polygon'][0]
            counts[int(scene.ground.mask[int(z//8),int(x//8)])]+=g['target_alive']
    print('Enemy requests by region',counts,flush=True)
    total=sum(g['target_alive'] for g in scene.zone['spawn_groups'])+3
    # At this stage only scouts, camps, ruins, herds and quests exist.
    # Count the additional free-roaming individuals after editor admission.
    if set(counts)!=set(REGIONS) or min(counts.values())<100 or total>4096:
        raise ValueError(f'Authored groups outside world budget {total}')
    print('Authored group actors including wildlife and escort',total,flush=True)


def gameplay(out):
    path=out/'gameplay/progression.json'
    data=read(path)
    data['level_thresholds'] += [2900,3450,4050,4700,5400,6150,6950,7800,8700,9650]
    data['kill_rewards'].extend([dict(creature='theia.foe.enemy',experience=25),
                                  dict(creature='theia.foe.boss',experience=100)])
    write(path,data)
    path=out/'gameplay/quest.json'
    data=read(path)
    for key,title,story,foe,count,objective,xp in [
        ('split-sacks','The Yellow Trail',
         'The team came back with half the grain. Look for a red pennant north of Millhaven. '
         'The gang at Crowsack Yard left a yellow trail straight to their gate. Any three raiders or wild enemies will do.',
         'enemy',3,'Defeat three ordinary enemies of the Seven Roads, excluding wolves',90),
        ('camp-bounty','A Name for the Ledger',
         'The millers pooled their copper. Grinny Two-Sacks at Crowsack Yard is the closest name on the list, '
         'but any of the twenty-one camp leaders will earn you the bounty. Take friends.',
         'boss',1,'Defeat one named camp boss anywhere in the seven regions',150)]:
        quest='theia.covenant.'+key
        stage=quest+'.s1'
        speaker='theia.covenant.vessa'
        goal=dict(id=stage+'.o1',label=objective,kind='kill',creature='theia.foe.'+foe,required=count)
        data['quests'].append(dict(id=quest,version=1,title=title,description=story,
            prerequisites=[] if foe=='enemy' else ['theia.covenant.split-sacks'],
            giver=speaker,turn_in=speaker,repeat_policy='once',credit_scope='character',
            experience=xp,start_stage=stage,ready_label='Speak with Vessa in Millhaven',
            stages=[dict(id=stage,completion=dict(kind='all'),next=None,objectives=[goal])]))
    write(path,data)
    path=out/'gameplay/rewards.json'
    data=read(path)
    for kind,label,quantity,chance in [
            ('enemy','Road Spoils',1,2700), ('boss',"Champion's Cache",4,10000)]:
        data['rewards'].append(dict(id=f'theia.covenant.{kind}-spoils',name=label,
            scope='per_creature_life',creature=f'theia.foe.{kind}',
            grants=[dict(item='theia.dev.training-token',count=quantity)],chance_basis_points=chance))
    write(path,data)


def bundle(directory,zone,source):
    directory.mkdir(exist_ok=True)
    for model in sorted({g['model'].split('.')[2] for g in zone['spawn_groups'] if g.get('model')}):
        for ext in ('glb','png'):
            name=f'{model}.{ext}'
            if ext=='glb' or (source/name).exists():
                shutil.copyfile(source/name,directory/name)
    for model in sorted({g['creature'].split('.')[-1] for g in zone['spawn_groups']
                         if g['creature'].startswith('theia.wildlife.')} - {'fox','rabbit'}):
        for ext in ('glb','png'):
            name=f'{model}.{ext}'
            shutil.copyfile(source.parent/'fauna'/name,directory.parent/'wildlife'/name)


def admitted_field(package, zone, exported):
    """Verify the final ordered enemy and animal slots against published homes.
    The copied, filtered field list lives beside population.json. The proposals
    in scenery can include positions that failed terrain or spacing checks.
    """
    path = package/'field-enemies.json'
    report = exported.get('field')
    if report is None:
        if path.exists():
            raise ValueError('Unexpected field homes without an admission report')
        return [], []
    homes = read(path)
    if (len(homes) != report['accepted'] or
            report['requested'] != len(homes) + report['skipped'] or
            sum(report['rejected'].values()) != report['skipped']):
        raise ValueError('Published field count disagrees with the admission report')
    groups = {g['id']: g for g in zone['spawn_groups'] if g['enabled']}
    enemies, animals = [], []
    for group, x, _, z in homes:
        template = groups.get(group)
        if template and template['creature'].startswith('theia.wildlife.'):
            animals.append((template['creature'].split('.')[-1], x, z))
        elif template and template.get('model') and not template['model'].endswith('.boss'):
            enemies.append((group, x, z))
        else:
            raise ValueError(f'Invalid published field template {group}')
    for records, expected, key in ((exported['enemy_spawns'], enemies, 'group'),
                                   (exported['wildlife'], animals, 'kind')):
        offset = len(records) - len(expected)
        if offset < 0:
            raise ValueError('Admitted field homes missing from the population export')
        for index, (template, x, z) in enumerate(expected, offset):
            record = records[index]
            actual = record[key] if key == 'group' else record[key].casefold()
            u, _, v = record['feet']
            # Nav projection permits 0.25 m horizontal movement plus f32 rounding.
            if actual != template or max(abs(x-u), abs(z-v)) > .251:
                raise ValueError(f'Published field {key} differs at slot {index}')
    return enemies, animals


def field_separation(enemies, first):
    """Horizontal metres to the closest enemy home, including guards and scouts."""
    cells = defaultdict(list)
    for index, entry in enumerate(enemies):
        x, _, z = entry['feet']
        cells[int(x//32), int(z//32)].append((index, x, z))
    for index in range(first, len(enemies)):
        x, _, z = enemies[index]['feet']
        a, b = int(x//32), int(z//32)
        nearest, radius = math.inf, 0
        while nearest > 32*radius and len(enemies)>1:
            radius += 1
            for i in range(a-radius, a+radius+1):
                for j in range(b-radius, b+radius+1):
                    if radius>1 and max(abs(a-i), abs(b-j))<radius:
                        continue
                    for other, u, v in cells.get((i, j), ()):
                        if index != other:
                            nearest = min(nearest, math.hypot(x-u, z-v))
        yield nearest


def regional_review(out):
    """Check the editor's admitted positions against the same regional map as
    the HUD. Counts include only admitted foe records, never expected maxima.
    """
    from PIL import Image
    zone=read(out/'realm.zone.json')
    groups={g['id']:g for g in zone['spawn_groups'] if g.get('model') and g['enabled']}
    exported=read(out/'playtest/population-export.json')['population_export']
    enemies, animals = admitted_field(out/'playtest', zone, exported)
    first_enemy = len(exported['enemy_spawns']) - len(enemies)
    first_animal = len(exported['wildlife']) - len(animals)
    separation = field_separation(exported['enemy_spawns'], first_enemy)
    gaps = defaultdict(list)
    mask=np.asarray(Image.open(out/'map/regions.png'))[:,:,0]
    towns={r['id']:r['name'] for r in read(out/'map/overview.json')['regions']}
    def region(x,z):
        return int(mask[int(z//8),int(x//8)])
    by_region={r:dict(name=towns[r],enemies=0,bosses=0,groups=set(),tiles=set(),types=Counter(),
                      field_enemies=0,field_animals=0,field_tiles=set(),field_separation=Counter(),
                      wildlife=Counter(),trees=0,cliffs=0,scenery=0,models=set()) for r in CAMPS}
    actual=Counter()
    rows=[]
    for index,entry in enumerate(exported['enemy_spawns']):
        group=groups[entry['group']]
        x,y,z=entry['feet']
        rid=region(x,z)
        polygon=group['volume']['polygon']
        expected=region(*polygon[0])
        if rid!=expected:
            raise ValueError(f"{entry['group']} moved from {expected} to {rid} during preparation")
        _,_,species,level,*suffix = group['model'].split('.')
        stats=by_region[rid]
        actual[group['id']]+=1
        stats['enemies']+=1
        stats['bosses']+=int(bool(suffix))
        stats['types'][species]+=1
        stats['groups'].add(group['id'])
        stats['tiles'].add((int(x//128),int(z//128)))
        field = index >= first_enemy
        if field:
            stats['field_enemies']+=1
            stats['field_tiles'].add((int(x//128),int(z//128)))
            distance = next(separation)
            gaps[rid].append(distance)
            band = 'under_10m' if distance < 10 else '10_to_20m' if distance <= 20 else 'over_20m'
            stats['field_separation'][band]+=1
        rows.append([towns[rid],group['id'],group['name'],species,int(level),int(bool(suffix)),
                     round(x,2),round(y,2),round(z,2),int(field)])
    expected=Counter({key:g['target_alive'] for key,g in groups.items()})
    expected.update(key for key,_,_ in enemies)
    if actual!=expected:
        raise ValueError('Checked home list differs from the field roster')
    expected_wildlife=Counter(kind for kind,_,_ in animals)
    for group in zone['spawn_groups']:
        if group['enabled'] and group['creature'].startswith('theia.wildlife.'):
            expected_wildlife[group['creature'].split('.')[-1]]+=group['target_alive']
    if Counter(w['kind'].casefold() for w in exported['wildlife'])!=expected_wildlife:
        raise ValueError('Checked wildlife list differs from the field roster')
    for index,wildlife in enumerate(exported['wildlife']):
        x,_,z=wildlife['feet']
        stats=by_region[region(x,z)]
        stats['wildlife'][wildlife['kind']]+=1
        stats['field_animals']+=int(index>=first_animal)
    with (out/'encounter-roster.csv').open('w',encoding='utf8',newline='') as f:
        table=csv.writer(f)
        table.writerow(['region','group','name','species','level','boss','x','y','z','field'])
        table.writerows(sorted(rows))
    catalog=read(out/'scenery/catalog.json')
    assets={a['id']:a['name'] for a in catalog['assets']}
    layer=read(out/'scenery'/catalog['regional_layer']['file'])
    x0,_,z0=zone['origin']
    def count(asset,x,z):
        rid=region(x,z)
        if not rid:
            return
        row=by_region[rid]
        row['scenery']+=1
        row['models'].add(asset)
        if 'cliff' in assets[asset].lower() or 'basalt' in assets[asset].lower():
            row['cliffs']+=1
    for slot,x,_,z,*_ in layer['instances']:
        count(layer['assets'][slot],x+x0,z+z0)
    for instance in zone['scenery']:
        count(instance['asset'],*instance['position'][::2])
    for x,_,z,*_ in layer['trunks']:
        rid=region(x+x0,z+z0)
        if rid:
            by_region[rid]['trees']+=1
    for region_id,row in by_region.items():
        if gaps[region_id]:
            row['nearest_enemy_metres'] = dict(zip(
                ('min', 'p10', 'median', 'p90', 'p95', 'max'),
                np.percentile(gaps[region_id], [0,10,50,90,95,100]).round(2).tolist()))
        for key in ('groups','tiles','models','field_tiles'):
            row[key]=len(row[key])
        if row['bosses']!=3 or row['enemies']<300 or row['tiles']<40 or row['trees']<1000:
            raise ValueError(f'Insufficient coverage in {region_id} {row}')
    write(out/'region-review.json',by_region)
    return by_region
