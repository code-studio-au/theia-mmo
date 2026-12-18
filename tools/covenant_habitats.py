"""Woodland, roadside verges, crags and roaming populations for the eastern and outer provinces."""
from collections import Counter, defaultdict
from math import ceil, cos, hypot, sin, tau
from random import Random

import numpy as np
from PIL import Image, ImageDraw

from covenant_continent import CAMPAIGN, CODES, PORT, ROYAL, SITES, BURNT, translated, radius
from covenant_field import templates
from covenant_library import read
from covenant_wilds import (BIRCH, BLOOM, CRYSTAL, FALL, FERNS, HIGH, OAK, PINES, RIVER,
                            SCRUB, SHINGLE, SPINES, WOODLAND)

# Each line chooses the local vegetation, height, density, character level
# range and the mixes of aggressive and neutral inhabitants. The shared
# provinces use the existing <=20 combat fixtures until their quest packs land.
PINE = ('alpine/SM_Env_Pine_01','alpine/SM_Env_Pine_02',*PINES)
GHOST = ('dark-fantasy/SM_Env_Tree_Dead_02','nature.tree-pine-dead-01')
GLOW = (*HIGH,'elven/SM_Env_Tree_Glowing_01','enchanted/SM_Env_Tree_Medium_01')
HEATH = ('adventure/SM_Env_TreeBirch_02','meadow/SM_Env_Tree_Birch_03',*BIRCH)
FROST = ('adventure/SM_Env_TreePine_01_Snow','adventure/SM_Env_TreePine_02_Snow',
         'adventure/SM_Env_TreeDead_02_Snow')
CLIFF = ('alpine/SM_Env_Rock_Cliff_03','alpine/SM_Env_Rock_Cliff_05')
BASALT = ('dark-fantasy/SM_Env_Cliff_Basalt_01','dark-fantasy/SM_Env_Rock_Cliff_03')
GROVE = ('elven/SM_Env_Rock_Cliff_02','elven/SM_Env_Rock_Cliff_04')
MOOR = (*BLOOM,'village/SM_Env_Wild_Flower_Grp_01','adventure/SM_Env_Bush_03')
MOSS = ('elven/SM_Env_Fern_01','enchanted/SM_Env_Mushroom_04','elven/SM_Env_Bushes_02',
        'enchanted/SM_Env_Moss_Lumps_02','elven/SM_Env_Grass_03')
SCREE = ('alpine/SM_Env_Rock_Pebbles_02','nature.rock-pile-04','nature.rock-small-02')
PROFILES = {
    # trees, rock faces, understory, canopy height, cover, levels, enemies, fauna
    'D2': (PINE,CLIFF,SCREE,14,.52,6,12,'goblin golem magma bat','goat reindeer boar'),
    'D3': (PINE+GHOST,BASALT,SCREE,15,.46,12,20,'golem troll giant skeleton','goat reindeer'),
    'K1': (HEATH+PINES,CLIFF,MOOR,11,.58,1,6,'goblin bee spider werewolf','sheep goat fox'),
    'K2': (PINE,CLIFF,SCREE,14,.44,6,12,'troll werewolf golem witch','reindeer goat fox'),
    'K3': (HEATH+PINE,BASALT,MOOR,13,.56,12,20,'giant troll dark_elf witch','goat boar reindeer'),
    'A3': (GLOW,GROVE,MOSS,20,.94,12,20,'treant spider dark_elf witch','deer squirrel rabbit fox'),
    'S1': (OAK+HEATH,CLIFF,SCRUB,12,.56,15,20,'pirate pirate skeleton goblin','boar hen fox'),
    'S3': (PINES+GHOST,CLIFF,SCREE,10,.38,16,20,'goblin troll skeleton giant','goat sheep fox'),
    'S4': (GHOST+PINES,BASALT,SHINGLE,12,.36,16,20,'giant dark_elf demon skeleton','goat boar'),
    'S5': (PINE+GHOST,CLIFF,SCREE,13,.47,17,20,'troll giant demon dark_elf','goat reindeer'),
    'S6': (HEATH+OAK,CLIFF,MOOR,11,.6,16,20,'pirate troll witch','fox deer goat'),
    'S7': (HEATH+GHOST,GROVE,MOOR,13,.62,17,20,'giant demon skeleton witch','boar deer rabbit'),
    'S8': (OAK+GLOW,GROVE,MOSS,18,.9,16,20,'dark_elf treant witch troll','deer squirrel fox'),
}

# Low growth at the foot of the established trees. Use the same regional
# materials on approach roads and across the edges of adjacent provinces.
SHALE = ('dark-fantasy/SM_Env_Rocks_Small_01', *SHINGLE)
VERGES = {
    # Seedlings, field margins, fragments at the foot of cliffs
    'D2': (PINES, FERNS+SCREE, SHALE+(CRYSTAL,)),
    'D3': (PINES, SHALE+(SPINES,), SHALE+(CRYSTAL,)),
    'K1': (BIRCH, MOOR+FERNS, SHINGLE+RIVER),
    'K2': (PINES, SCREE+SCRUB, SHINGLE+RIVER),
    'K3': (BIRCH+PINES, MOOR+SCREE, SHALE),
    'A3': (HIGH, MOSS+FERNS, (MOSS[3], *RIVER)),
    'S1': (OAK, SCRUB+FERNS, RIVER+SHINGLE),
    'S3': (PINES, SCREE+FERNS, SHALE),
    'S4': (GHOST, SHALE+(SPINES,), SHALE),
    'S5': (PINES, SCREE+FERNS, SHALE),
    'S6': (BIRCH, MOOR+SCRUB, RIVER+SHINGLE),
    'S7': (BIRCH, MOOR+WOODLAND[14], SHINGLE),
    'S8': (OAK+HIGH, MOSS+SCRUB, (MOSS[3], *RIVER)),
}


def reservations(ground, width):
    image = Image.new('L',(4000,4000))
    pen = ImageDraw.Draw(image)
    for _,line,w in ground.routes:
        pen.line([(x/4,z/4) for x,z in line], 1, round((w+2*width)/4),joint='curve')
    return np.asarray(image)


def city(x,z,margin=0):
    u,v = x-ROYAL[0],z-ROYAL[1]
    return -230-margin<=u<=216+margin and -184-margin<=v<=268+margin


def districts(pen, margin):
    for code,(x,z) in SITES.items():
        r = radius(code)+margin
        pen.ellipse(((x-r)/4,(z-r)/4,(x+r)/4,(z+r)/4),1)
    x,z = PORT
    pen.rectangle(((x-556-margin)/4,(z-354-margin)/4,(x+340+margin)/4,(z+354+margin)/4),1)
    x,z = ROYAL
    pen.rectangle(((x-232-margin)/4,(z-185-margin)/4,(x+218+margin)/4,(z+270+margin)/4),1)
    x,z = BURNT
    r = 54+margin
    pen.ellipse(((x-r)/4,(z-r)/4,(x+r)/4,(z+r)/4),1)


def _fringes(r, counts, crags):
    """Place low, passable patches without changing the forest or its collision survey."""
    g = r.ground
    rng = Random(482915)
    # Protect the painted carriageway, including switches, road crossings and
    # approaches cut back towards another district. Keep the yards untouched.
    protected = Image.new('L', (4000,4000))
    pen = ImageDraw.Draw(protected)
    districts(pen, 5)
    for path in r.zone['paths']:
        pts = [(x/4,z/4) for x,_,z in path['points']]
        pad = (1.1*path['width_metres']+6.5)/4
        pen.line(pts, 1, ceil(2*pad), joint='curve')
        for x,z in (pts[0],pts[-1]):
            pen.ellipse((x-pad,z-pad,x+pad,z+pad), 1)
    for marker in r.zone['markers']:
        x,_,z = marker['position']
        pen.ellipse(((x-4)/4,(z-4)/4,(x+4)/4,(z+4)/4), 1)
    blocked = np.asarray(protected)

    def patch(kind, x, z, tx, tz, n):
        # A low central shrub, then scattered, progressively smaller pieces
        # along the verge or contour. Each piece gets its own ground contact.
        if not (6 < x < 15994 and 6 < z < 15994):
            return
        region = int(g.mask[int(z/8),int(x/8)])
        if not region or (code := CODES[region-1]) not in VERGES:
            return
        trees, herbs, chips = VERGES[code]
        y = g(x,z)
        if y < 2.3:
            return
        if y > 205 and code in ('D2','D3','K2','K3','S5'):
            trees, herbs, chips = FROST[:2], FALL+SCREE, FALL+chips
        elif y < 16:
            herbs, chips = FERNS+RIVER, RIVER+SHINGLE
        talus = kind == 'talus'
        local = rng.choice(chips if talus else herbs)
        for j in range(n):
            along = rng.uniform(-1,1) * (4.8 if kind == 'verge' else 3.4) if j else 0.
            across = rng.uniform(-1.75,1.75) if j else 0.
            a, b = x+tx*along-tz*across, z+tz*along+tx*across
            if blocked[int(b/4),int(a/4)] or g.mask[int(b/8),int(a/8)] != region:
                continue
            u,v = round(a/2),round(b/2)
            slope = hypot(g.samples[v,u+1]-g.samples[v,u-1],
                          g.samples[v+1,u]-g.samples[v-1,u])/4
            if slope > 1.36 or g(a,b)<2.3:
                continue
            stone = talus or slope > .66
            sapling = not stone and not j and y > 16 and rng.random() < .32
            if sapling:
                key = rng.choice(trees)
            elif stone:
                key = rng.choice(chips)
            else:
                key = local if rng.random() < .52 else rng.choice(herbs)
            lo,hi = r.models[key]['bounds']
            w,h,d = (high-low for low,high in zip(lo,hi))
            # Restrict all rigid pieces to boot height. Full trees and large
            # boulders remain exclusively in the surveyed pass below.
            height = 2.55 if sapling else .56 if stone or 'Rock' in key or '.rock' in key else 1.45
            scale = min(2.1,height/h,2.65/hypot(w,d))*rng.uniform(.62,1.)
            if j:
                scale *= 1-.36*j/n
            sink = min(h*.37, .05*h + slope*.16*min(w,d))*scale
            r.put(key,a,b,rng.randrange(360),scale,sink=sink)
            counts[code][kind] = counts[code].get(kind,0)+1

    # Intermittent growth parallel to the road, changing sides independently
    # of the nearest stand of trees. Leave gaps for the long approach views.
    for _,line,width in g.routes:
        for (x,z),(a,b) in zip(line,line[1:]):
            length = hypot(a-x,b-z)
            if not length:
                continue
            tx,tz = (a-x)/length,(b-z)/length
            for _ in range(int(length/15+rng.random())):
                s = rng.random()*length
                t = rng.choice((-1,1))*(width+rng.uniform(4.7,10.2))
                patch('verge',x+tx*s-tz*t,z+tz*s+tx*t,tx,tz,rng.randint(4,8))

    # The outer 32 m of each province and the transition off the levelled
    # settlement pads. Use discontinuous pockets so no outline is traced.
    edge = np.zeros_like(g.mask,dtype=bool)
    for axis in (0,1):
        for shift in (-4,4):
            edge |= np.roll(g.mask,shift,axis) != g.mask
    pads = Image.new('L',protected.size)
    districts(ImageDraw.Draw(pads), 26)
    skirts = np.asarray(pads)[1::2,1::2].astype(bool)
    for j,i in np.argwhere((edge|skirts) & (g.mask!=0) & (blocked[1::2,1::2]==0)):
        if rng.random() < (.25 if skirts[j,i] else .035):
            yaw = rng.random()*tau
            patch('fringe',8*i+rng.uniform(.5,7.5),8*j+rng.uniform(.5,7.5),
                  cos(yaw),sin(yaw),rng.randint(3,6))

    # The gradient points uphill. Place a fan below an existing rock face,
    # following its local contour, even when the face turns a corner.
    for x,z,span in crags:
        if rng.random() > .098:
            continue
        u,v = round(x/2),round(z/2)
        dx = float(g.samples[v,u+1]-g.samples[v,u-1])
        dz = float(g.samples[v+1,u]-g.samples[v-1,u])
        length = hypot(dx,dz)
        if length:
            dx,dz = dx/length,dz/length
            depth = span*rng.uniform(.47,.78)
            patch('talus',x-dx*depth,z-dz*depth,dz,-dx,rng.randint(2,4))


def scatter(r):
    # Use two scales of continuous noise for meadows and forest edges.
    ground = r.ground
    rng = np.random.default_rng(873587)
    roll = Random(43028)
    blocked = Image.fromarray(reservations(ground,8).copy())
    districts(ImageDraw.Draw(blocked),14)
    allowed = np.asarray(blocked)==0
    ridges = reservations(ground,22)
    counts = {}
    crags = []
    r.wild = True
    for code,(canopy,stone,plants,height,cover,*_) in PROFILES.items():
        ids = np.argwhere(ground.mask==CODES.index(code)+1)
        # At 8 m there is room for small, asymmetric groups but never a
        # regular grid. Windward slopes break up the lower canopy.
        x,z = (ids[:,::-1]*8+rng.uniform(.65,7.35,ids.shape)).T
        x,z = x.round(2),z.round(2)
        u,v = np.rint(x/2).astype(int),np.rint(z/2).astype(int)
        y = ground.samples[v,u]
        slope = np.hypot(ground.samples[v,u+1]-ground.samples[v,u-1],
                         ground.samples[v+1,u]-ground.samples[v-1,u])/4
        ok = allowed[(z/4).astype(int),(x/4).astype(int)] & (y>2.3)
        field = (np.sin(x*.024+np.sin(z*.019))*np.sin(z*.018-x*.01)
                 +np.sin(x*.055+z*.037)*.42+np.cos(z*.081-x*.017)*.26)
        woods = np.clip(cover-.22+field*.32,.016,.9)
        draw = rng.random(len(x))
        trees = ok & (draw<woods*.55) & (slope<.6)
        rocks = ok & (slope>.39) & (draw<.058)
        shrubs = ok & (draw>.92) & (slope<.5)
        tally = Counter()
        for i in np.flatnonzero(rocks | shrubs | trees):
            a,b = float(x[i]),float(z[i])
            yaw = roll.randrange(360)
            if rocks[i] and not ridges[int(b/4),int(a/4)]:
                model = roll.choice(stone)
                low,high = r.models[model]['bounds']
                span = roll.uniform(6,14)
                size = span/max(high[j]-low[j] for j in (0,2))
                r.put(model,a,b,yaw,size,sink=.23*size*(high[1]-low[1]))
                r.trunk('crag',a,b,min(3.4,max(1.,size*(high[0]-low[0])*.24)),
                        min(15.,(high[1]-low[1])*size*.6),sparse=True)
                tally['crags'] += 1
                crags.append((a,b,span))
            elif trees[i]:
                model = roll.choice(FROST if y[i]>355 else canopy)
                low,high = r.models[model]['bounds']
                size = height*roll.uniform(.6,1.28)/(high[1]-low[1])
                r.put(model,a,b,yaw,size,sink=.28,solid='timber',trunk_radius=.31)
                tally['trees'] += 1
            elif shrubs[i]:
                model = roll.choice(plants if roll.random()<.76 else SCRUB)
                r.put(model,a,b,yaw,roll.uniform(.73,1.5),sink=.13)
                tally['understory'] += 1
        counts[code] = dict(tally)
    _fringes(r,counts,crags)
    r.wild = False
    return counts


# The R11 and capital collision surveys found folded contours and cliffs with
# >256 m relief in these 128 m squares. Keep them as playable scenery. Do
# not ask the population baker to navigate them, even during a pursuit.
SCENIC_TILES = {
    (34,59), (34,61), (37,61), (37,68), (38,86), (38,94), (41,39), (41,40),
    (42,40), (42,89), (45,15), (48,49), (57,40), (60,115), (61,18), (63,40),
    (63,66), (69,14), (70,100), (72,37), (74,34), (80,44), (82,41), (84,41),
    (88,44), (90,30), (90,59), (99,44), (101,43),
    (55,19), (88,49), (94,45),
}


def relocate_roamers(zone, ground, rows, avoid):
    """Move individual hostiles and wildlife onto surveyed homes of the same province.

    Transfer the home, including a clear patrol margin. Leave scripted groups,
    camp followers and bosses in place.
    """
    safe = np.array([[x, z] for _, x, _, z in rows])
    valid = np.ones(len(safe), bool)
    for i, j in avoid:
        valid &= (np.abs(safe[:,0]-i*128-64)>141) | (np.abs(safe[:,1]-j*128-64)>141)
    owners = ground.mask[(safe[:,1]/8).astype(int), (safe[:,0]/8).astype(int)]
    removed = set()
    moved = {}
    for group in zone['spawn_groups']:
        if group['id']<100000 or group.get('patrol_path') is not None:
            continue
        if group['target_alive']!=1 and not group['creature'].startswith('theia.wildlife.'):
            continue
        vol = group['volume']
        points = np.array(vol['polygon'])
        margin = 37 + group['roam_radius_metres']
        lo, hi = (points.min(axis=0)-margin)//128, (points.max(axis=0)+margin)//128
        if not any(lo[0]<=i<=hi[0] and lo[1]<=j<=hi[1] for i,j in avoid):
            continue
        x,z = points.mean(axis=0)
        distances = np.hypot(safe[:,0]-x,safe[:,1]-z)
        region = ground.mask[int(z/8),int(x/8)]
        candidates = np.flatnonzero(valid & (owners==region) & (distances<1800))
        for index in candidates[np.argsort(distances[candidates])]:
            a,b = safe[index]
            i,j = int(a/2),int(b/2)
            patch = ground.samples[j-7:j+8,i-7:i+8]
            if np.ptp(patch)>4.5:
                continue
            vol.update(polygon=np.round(points+[a-x,b-z],4).tolist(),
                       min_y=float(patch.min())-2,max_y=float(patch.max())+2)
            moved[group['id']] = [a,b]
            valid &= np.hypot(safe[:,0]-a,safe[:,1]-b)>48
            removed.add(index)
            break
        else:
            raise ValueError(f"No clear patrol home for {group['name']} at {x}, {z}")
    return [row for index,row in enumerate(rows) if index not in removed], moved


def field(zone, ground, layer, excluded=(), campaign=CAMPAIGN):
    """Retain the approved field mix in the old provinces and extend it across the new land."""
    roll = Random(72143)
    rng = np.random.default_rng(178392)
    variants = defaultdict(list)
    for (_,kind),slots in templates(zone).items():
        variants[kind].extend(slots)
    # Independent characters have the same definition as a validated volume,
    # but are projected/patrolled at their own positions by the editor.
    image = Image.fromarray(reservations(ground,15).copy())
    pen = ImageDraw.Draw(image)
    districts(pen,44)
    avoid = SCENIC_TILES.union(excluded)
    for b in range(125):
        for a in range(125):
            if np.ptp(ground.samples[max(0,b*64-6):b*64+71,max(0,a*64-6):a*64+71])>248:
                avoid.add((a,b))
    for x,z in avoid:
        pen.rectangle((32*x-14,32*z-14,32*x+46,32*z+46),1)
    unavailable = np.asarray(image)
    x0,_,z0 = layer['origin']
    trees = np.array(layer['trunks'])
    blocked = np.zeros(ground.samples.shape,dtype=bool)
    for j in (-1,0,1):
        for i in (-1,0,1):
            blocked[np.rint((trees[:,2]+z0)/2).astype(int)+j,
                    np.rint((trees[:,0]+x0)/2).astype(int)+i] = True
    for obj in layer['objects']:
        x,_,z = obj['center']
        w,_,d = obj['size']
        r = int(max(w,d)*.32+2)
        u,v = round((x+x0)/2),round((z+z0)/2)
        blocked[v-r:v+r+1,u-r:u+r+1] = True
    rows = []
    for key,x,y,z in read(campaign/'scenery/field-enemies.json'):
        x,z = translated((x,z))
        if not unavailable[int(z/4),int(x/4)] and abs(ground(x,z)-y)<.6:
            rows.append([key,round(x,2),round(ground(x,z),4),round(z,2)])
    tally = Counter(retained=len(rows))
    # One shuffled candidate per 24 m patch with a variable offset. Disallow
    # neighbours within 16 m, no matter which side of a zone boundary they use.
    taken = np.zeros_like(blocked)
    for _,x,_,z in rows:
        i,j = round(x/2),round(z/2)
        taken[j-8:j+9,i-8:i+9] = True
    for code,(*_,low,high,foes,animals) in PROFILES.items():
        kinds,fauna = foes.split(),animals.split()
        region = CODES.index(code)+1
        cells = np.argwhere(ground.mask[::3,::3]==region)
        rng.shuffle(cells)
        for (a,b),(dx,dz) in zip(cells,rng.uniform(1,23,cells.shape)):
            x,z = round(float(24*b+dx),2),round(float(24*a+dz),2)
            if z>=15968 or ground.mask[int(z/8),int(x/8)]!=region or unavailable[int(z/4),int(x/4)]:
                continue
            i,j = round(x/2),round(z/2)
            if blocked[j,i] or taken[j,i]:
                continue
            y = ground(x,z)
            if y<7 or np.ptp(ground.samples[j-2:j+3,i-2:i+3])>3.7:
                continue
            neutral = roll.random()<.184
            if neutral:
                group = roll.choice(variants[roll.choice(fauna)])[1]
            else:
                index = int(4+2*sin(x*.012)+2*cos(z*.018)+roll.random()*1.5)
                level = roll.randint(low,high)
                choices = variants[kinds[index%len(kinds)]]
                best = min(abs(t-level) for t,_ in choices)
                group = roll.choice([k for t,k in choices if abs(t-level)==best])
            taken[j-8:j+9,i-8:i+9] = True
            rows.append([group,x,round(y,4),z])
            tally[code+(' fauna' if neutral else ' enemies')] += 1
    rows,moved = relocate_roamers(zone,ground,rows,SCENIC_TILES.union(excluded))
    return rows,dict(tally,relocated=moved)
