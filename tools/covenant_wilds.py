"""Author the seven Covenant regions' woodland, crags and roadside habitats.

The eight-metre region raster provides climate and height samples. The two-
metre terrain grid holds conservative distances to the edges of inhabited
land and routes. All generated models use real catalogue bounds in metres.
"""
import math
from random import Random

import numpy as np

from covenant_library import LOCAL, read


# A glade in the Heartlands, a glade near a mine and a glade on the upper
# Aelari road should have different canopies even at the same elevation.
# Region: woodland cover, upper timberline, dominant tree height, pine bias.
CLIMATE = {
    1: (0.43, 214, 11, 0.16),  # Millhaven pasture and hazel woods
    2: (0.57, 171, 14, 0.55),  # Stoneford river terraces
    3: (0.40, 198, 13, 0.08),  # Valecrown parkland
    4: (0.49, 313, 14, 0.96),  # Orndal mining country
    10: (0.79, 244, 18, 0.03),  # Boughstead orchard margins
    11: (0.72, 205, 17, 0.34),  # Ridgewatch game trails
    14: (0.45, 220, 11, 0.44),  # Treaty foothills
}
OAK = ('nature.tree-01', 'nature.tree-02', 'nature.tree-04', 'nature.tree-round-01',
       'nature.tree-round-02')
BIRCH = ('nature.tree-birch-01', 'nature.tree-birch-04')
HIGH = ('elven/SM_Env_Tree_01', 'elven/SM_Env_Tree_02', 'elven/SM_Env_Tree_03')
PINES = ('nature.tree-polypine-01', 'nature.tree-polypine-02', 'nature.tree-polypine-03')
SNAG = 'nature.tree-pine-dead-01'
SPARSE = 'nature.tree-polypine-sparse-01'
GROVES = ('kingdom.tree-pine-cluster-01', 'kingdom.tree-pine-cluster-02')
OLD_OAK = 'kingdom/SM_Env_Tree_Large_01'
GREY_CRAGS = ('kingdom.rock-cliff-01', 'kingdom.rock-cliff-03', 'kingdom.rock-cliff-05')
OCHRE_CRAGS = ('nature.rock-cluster-large-01', 'nature.rock-cluster-large-03',
               'nature.rock-cluster-large-05')
GREY_SCREE = ('kingdom.rock-chunk-01', 'kingdom.rock-chunk-02', 'kingdom.rock-chunk-03')
OCHRE_SCREE = ('nature.rock-boulder-01', 'nature.rock-pile-04')
SHINGLE = ('nature.rock-rounded-01', 'nature.rock-small-01', 'nature.rock-small-02')
SCRUB = ('nature.plant-bush-01', 'nature.plant-bush-02', 'nature.plant-bush-03',
         'nature.plant-hedge-bush-01')
FERNS = ('nature.plant-fern-01', 'nature.plant-fern-02', 'nature.plant-undergrowth-01')
BLOOM = ('nature.plant-flowers-01', 'nature.plant-purpleflower-01', 'kingdom.flowers-06')
DECAY = ('nature.tree-stump-01', 'nature.tree-log-01', 'nature.plant-mushrooms-03')
MAX_PLACEMENTS = 310000
CANOPY_AND_VERGES = 271000


def environment(pack, names):
    return tuple(f'{pack}/SM_Env_{name}' for name in names.split())


SNOW = environment('adventure', 'TreePine_01_Snow TreePine_02_Snow Tree_01_Snow')
ALPINE_PINE, ALPINE_SLENDER = environment('alpine', 'Pine_01 Pine_02')
TWISTED, GREAT = environment('enchanted', 'Tree_Small_01 Tree_Medium_01')
MEADOW_BIRCH, = environment('meadow', 'Tree_Birch_03')
# Trunk radii at 0.8 m above the roots, measured at original prefab scale.
STEMS = {ALPINE_PINE:.23, ALPINE_SLENDER:.2, TWISTED:.2, GREAT:.71, MEADOW_BIRCH:.08}
WILLOW = environment('adventure', 'TreeBirch_02 Tree_04 Tree_06')
WINDBREAK = environment('kingdom', 'Tree_Round_03 Bush_Flowers_05 Fern_03')
BLEACHED = 'dark-fantasy/SM_Env_Tree_Dead_02'
ALPINE = environment('alpine', 'Rock_Cliff_03 Rock_Cliff_05')
BASALT = environment('dark-fantasy', 'Cliff_Basalt_01 Rock_Cliff_03')
FALL = environment('adventure', 'Rock_03_Snow Rock_05_Snow')
RIVER = environment('alpine', 'Rock_River_01 Rock_Pebbles_02')
ELVEN = environment('elven', 'Rock_Cliff_02 Rock_Cliff_04')
PINK = 'enchanted/SM_Env_Dirt_Cliff_03'
MOSS, CAP, LOG = environment('enchanted', 'Moss_Lumps_02 Mushroom_04 Log_03')
CRYSTAL, SPINES = environment('dungeon-realms', 'Crystals_Cluster_Large_01 Plant_Spikey_01')
WOODLAND = {
    1: environment('adventure','Mushroom_01 Bush_03 Plant_03') + BLOOM,
    2: RIVER + FERNS + ('adventure/SM_Env_TreeLog_01',),
    3: WINDBREAK[1:] + BLOOM,
    4: FALL + ('dark-fantasy/SM_Env_Rocks_Small_01',),
    10: (MOSS, LOG) + environment('elven','Bushes_02 Fern_01 Grass_03'),
    11: (MOSS, LOG, 'dark-fantasy/SM_Env_Plant_Fern_01', 'elven/SM_Env_Fern_01'),
    14: (SPINES, 'adventure/SM_Env_TreeStump_01', 'dark-fantasy/SM_Env_Rocks_Small_01') + SCRUB,
}
ESCARPMENTS = {1: OCHRE_CRAGS, 2: ALPINE+GREY_CRAGS, 3: OCHRE_CRAGS+ALPINE,
               4: BASALT+ALPINE, 10: (PINK, *ELVEN), 11: ELVEN+GREY_CRAGS, 14: BASALT+GREY_CRAGS}

# Broken rock faces frame the hall and the approach to each dig. Coordinates
# are plan offsets from the settlement, heights are before bedding the rock.
SHELVES = {
    'orndal': [(-35,-123,12), (-26,-127,21), (-13,-133,27), (-3,-131,16),
               (21,-145,18), (32,-146,27), (50,-153,31), (72,-155,16)],
    'orndal_trail': [(-38,-84,18), (-27,-81,22), (-12,-87,15), (12,-78,21),
                     (23,-81,17), (37,-88,12)],
    'canopy': [(-95,137,11), (-87,138,15), (-79,142,9), (-66,141,8),
               (-42,136,15), (-29,131,17), (-17,128,12), (24,132,9), (34,127,13),
               (47,124,14), (61,119,19), (73,117,13), (83,118,10)],
    'canopy_trail': [(-51,-67,7), (-41,-64,9), (-32,-58,13), (-23,-59,9),
                     (25,-56,8), (34,-50,12), (43,-48,11)],
}

# Long axis of each copse faces across the approach, leaving a gap to read
# farm buildings, the warehouses above the river and the treaty outworks.
# Site, centre offset, axis in plan degrees, spread along axis, tree community.
COPSES = (
    ('millhaven', -145, -94, 42, 41, (OLD_OAK,*OAK)),
    ('millhaven', 112, -124, -10, 54, BIRCH),
    ('millhaven', 146, 62, -36, 35, OAK),
    ('millhaven', -64, 157, 12, 41, BIRCH),
    ('stoneford', -177, 23, 85, 50, BIRCH),
    ('stoneford', 68, -158, 12, 68, PINES),
    ('valecrown', -168, -49, -61, 39, (OLD_OAK,*OAK)),
    ('valecrown', -168, 69, 59, 39, (OLD_OAK,*OAK)),
    ('valecrown', 139, 115, -55, 55, BIRCH),
    ('greenward', -105, -43, 74, 78, HIGH),
    ('greenward', 14, 114, 6, 70, HIGH),
    ('greenward_trail', -87, -35, -12, 60, HIGH),
    ('canopy', -111, -51, 25, 36, HIGH),
    ('canopy', 129, -47, -15, 44, PINES),
    ('treaty', -84, -104, -16, 65, PINES),
    ('treaty', 91, 99, -74, 53, (OLD_OAK,*OAK)),
)


def _field(shape, span, rng):
    """Continuous low-frequency variation without a dependency on a noise library."""
    z, x = np.ogrid[:shape[0], :shape[1]]
    i, j = z // span, x // span
    a, b = (t.astype(np.float32) / span for t in (z % span, x % span))
    a, b = a*a*(3-2*a), b*b*(3-2*b)
    values = rng.standard_normal((int(i.max())+2, int(j.max())+2), dtype=np.float32)
    return ((1-a)*((1-b)*values[i, j]+b*values[i, j+1])
            + a*((1-b)*values[i+1, j]+b*values[i+1, j+1]))


def _reserve(edge, a, b, radius):
    """Signed distance to a road segment or exclusion disk, clipped to its near field."""
    x, z = a
    u, v = b
    pad = radius + 76
    left, top = max(0, int((min(x,u)-pad)/2)), max(0, int((min(z,v)-pad)/2))
    part = edge[top:int((max(z,v)+pad)/2)+1, left:int((max(x,u)+pad)/2)+1]
    dz, dx = np.ogrid[:part.shape[0], :part.shape[1]]
    dx, dz = 2*(dx + left)-x, 2*(dz + top)-z
    u, v = u-x, v-z
    t = np.clip((dx*u+dz*v)/max(u*u+v*v, 1e-10), 0., 1.)
    np.minimum(part, np.hypot(dx-t*u, dz-t*v)-radius, out=part)


def _exclusions(shape, zone, sites, clearings):
    edge = np.full(shape, 76., dtype=np.float32)
    for route in zone['paths']:
        width = route['width_metres'] * 0.5
        for a, b in zip(route['points'], route['points'][1:]):
            _reserve(edge, a[::2], b[::2], width)
    # Maintain a separate unobstructed path between Elowen's two encounter states.
    _reserve(edge, (1350,3594), (1412,3568), 12.)
    for x, z, r in clearings:
        _reserve(edge, (x,z), (x,z), r)
    for key, p in sites.items():
        _reserve(edge, p, p, 22 if key.endswith('_trail') else 50)
    start = zone['spawn'][::2]
    _reserve(edge, start, start, 16)
    for marker in zone['markers']:
        centre = marker['position'][::2]
        _reserve(edge, centre, centre, marker['radius_metres']+7)
    for group in zone['spawn_groups']:
        points = np.asarray(group['volume']['polygon'])
        centre = points.mean(axis=0)
        r = max(math.dist(centre, p) for p in points)
        _reserve(edge, centre, centre, r+group['roam_radius_metres']+3)
    for area in zone['quest_areas']:
        a, b = area['min'][::2], area['max'][::2]
        p = tuple((low+high)*0.5 for low, high in zip(a,b))
        _reserve(edge, p, p, math.dist(a,b)*0.5+2)
    return edge


def scatter(ground, zone, sites, clearings, put):
    """Place deterministic forest stands, exposed strata and understory around reserved land."""
    rng = np.random.default_rng(120826)
    random = Random(120826)
    pick, roll, between = random.choice, random.random, random.uniform
    index = read(LOCAL / 'assets.json') | read(LOCAL / 'landmarks.json') | read(LOCAL/'canopies.json')
    if not STEMS.keys() <= index.keys():
        raise ValueError('Missing a Nature Biomes canopy model')
    sizes = {}
    for name, model in index.items():
        lo, hi = model['bounds']
        sizes[name] = (hi[1]-lo[1], math.hypot(*(max(abs(lo[i]),abs(hi[i])) for i in (0,2))))
    mask = ground.mask
    shape = mask.shape
    edge = _exclusions(ground.samples.shape, zone, sites, clearings)
    near = edge[2::4, 2::4]
    heights = ground.samples[2::4, 2::4]
    dz, dx = np.gradient(heights, 8.)
    slope = np.hypot(dx,dz)
    # Shoulder height relative to a roughly 80 m neighbourhood. A bright
    # ridgeline carries stone and sparse pine, a shaded hollow carries birch.
    relief = heights - sum(np.roll(heights, shift, axis=axis)
                           for shift in (-5,5) for axis in (0,1)) * 0.25
    weather = _field(shape, 31, rng)
    coppice = _field(shape, 9, rng)
    light = _field(shape, 4, rng)
    soil = _field(shape, 14, rng)
    # Soften region boundaries by letting nearby seed sources take root.
    rows, cols = np.indices(shape)
    region = mask[(rows+rng.integers(-7,8,shape)).clip(0,shape[0]-1),
                  (cols+rng.integers(-7,8,shape)).clip(0,shape[1]-1)]
    region = np.where(region == 0, mask, region)
    climate = np.zeros((max(CLIMATE)+1,4), np.float32)
    for rid, values in CLIMATE.items():
        climate[rid] = values
    cover, timberline, stature, pine_bias = climate[region].transpose(2,0,1)
    # The minimum distance includes the diagonal error of the two-metre raster.
    land = (mask != 0) & (heights > 6) & (near > -4)
    margin = np.minimum.reduce([rows,cols,shape[0]-rows-1,shape[1]-cols-1])
    land &= margin >= 2
    drought = np.clip((heights-timberline+60)/60,0,1)
    wind = np.clip(relief/15,0,1)
    canopy = np.clip(cover + 0.27*weather + 0.39*coppice + 0.21*light
                     - 0.34*wind - 0.17*dx - 0.55*drought, 0,1)
    conifers = np.clip(pine_bias + soil*0.32 + drought*0.4 + wind*0.28, 0,1)

    # Draw candidates within weighted habitat cells. Vary proximity along
    # a route so forest tunnels alternate with glimpses into longer valleys.
    def candidates(weights, count):
        cells = np.flatnonzero(weights)
        if not cells.size:
            return
        values = weights.ravel()[cells].astype(np.float64)
        offsets = rng.choice(cells, count, p=values/values.sum())
        iz, ix = np.divmod(offsets, shape[1])
        xx, zz = (ix+rng.random(count))*8, (iz+rng.random(count))*8
        yield from zip(xx.tolist(), zz.tolist(), ix.tolist(), iz.tolist())

    rows_out = []
    blockers, timber = [], set()
    # Never plant a trunk in a rock cluster or another trunk. The mask is
    # reserved independently of road distance so root flora may grow nearby.
    occupied = np.zeros_like(edge, dtype=bool)
    seeds = []

    def add(key, x, z, yaw, scale, sink, kind=None):
        # Check exactly the centimetre coordinates stored in the layer. A
        # coast or the edge of a route can coincide with a raster boundary.
        x, z, scale = round(x, 2), round(z, 2), round(scale, 3)
        i, j = round(x/2), round(z/2)
        if len(rows_out) >= MAX_PLACEMENTS or not (0 <= i < edge.shape[1] and 0 <= j < edge.shape[0]):
            return False
        radius = sizes[key][1]*scale
        gap = float(edge[j,i]) - radius
        if (gap < 1.65 or min(x,z,shape[1]*8-x,shape[0]*8-z) < radius + 3
                or not mask[int(z/8), int(x/8)] or ground.samples[j,i] < 4):
            return False
        if kind in ('trunk','grove') and occupied[j,i]:
            return False
        height = sizes[key][0]*scale
        if kind in ('rock','cliff'):
            # Avoid the abrupt ends of imported terrain and leaves of a
            # multi-rock model visibly hanging in mid-air over a steep bank.
            reach = max(1, round(radius*0.32))
            samples = ground.samples
            drop = float(samples[j,i]) - min(samples[j+reach,i], samples[j-reach,i],
                                            samples[j,i+reach], samples[j,i-reach])
            if drop > max(2., height*0.63):
                return False
            sink = min(height*0.49, max(sink,drop*0.7))
        if kind in ('trunk','grove','rock','cliff'):
            # Reserve the tree base, or the stone shoulder, not the entire canopy.
            r = max(1, round(radius*(0.18 if kind == 'trunk' else 0.41)))
            occupied[j-r:j+r+1,i-r:i+r+1] = True
        if kind == 'trunk' and height >= 9:
            timber.add(len(rows_out))
        if (kind == 'trunk' or (kind in ('cliff','rock') and height-sink > 1.25)) and gap < 24:
            score = gap - min(8., height*0.28) + between(-3.,3.)
            if kind != 'trunk':
                score -= 2.5
            blockers.append((score, len(rows_out), 'trunk' if kind == 'trunk' else 'rock'))
        rows_out.append((key, x, z, round(yaw,1), scale, round(sink,3)))
        return True

    for site, shelf in SHELVES.items():
        x0,z0 = sites[site]
        for n,(u,v,h) in enumerate(shelf):
            key = GREY_CRAGS[n%2] if h > 12 else GREY_CRAGS[2]
            turn = 180 if site == 'canopy' else 0
            add(key,x0+u,z0+v,turn+between(-21,21),h/sizes[key][0],h*0.39,'cliff')

    # Broken rock shelves follow the contour tangent. Their aprons drop
    # downhill with a shared local lithology and smaller, detached fragments.
    cliff = (land & (near > 11) & (margin >= 4) & (slope > 0.35) & (slope < 1.42)
             & (relief > -2) & (soil < 0.7))
    outcrop = cliff * np.clip(slope*1.6,0,1) * (0.25+wind) * (1.3-canopy)
    crags = 0
    for x,z,i,j in candidates(outcrop, 23000):
        if crags >= 5100:
            break
        u,v = round(x/2),round(z/2)
        if occupied[v,u]:
            continue
        grey = region[j,i] in (2,4,11,14)
        rid = int(region[j,i])
        stone = ESCARPMENTS[rid]
        strike = math.atan2(float(dz[j,i]), float(dx[j,i]))
        span = between(7,13) * (1+0.75*float(wind[j,i]))
        key = pick(stone)
        scale = min(2.,span/sizes[key][0])
        turn = 90-math.degrees(strike) + between(-13,13)
        if not add(key, x,z,turn,scale,span*0.37,'cliff'):
            continue
        crags += 1
        a,b = math.cos(strike),math.sin(strike)
        for side in (-1,1):
            if roll() < 0.62:
                across = side * sizes[key][1]*scale*between(0.53,0.94)
                depth = span*between(0.06,0.26)
                annex = pick(stone)
                h = span*between(0.45,0.83)
                add(annex, x+b*across-a*depth, z-a*across-b*depth,
                    turn+between(-28,28), h/sizes[annex][0], h*0.4, 'cliff')
        for _ in range(random.randint(1,3)):
            across, depth = span*between(-0.55,0.55), span*between(0.4,0.9)
            scree = FALL if rid==4 and heights[j,i]>180 else GREY_SCREE if grey else OCHRE_SCREE
            add(pick(scree), x+b*across-a*depth,
                z-a*across-b*depth, turn+between(-36,36), between(0.78,1.68), 1., 'rock')
        if rid==4 and roll()<.15:
            add(CRYSTAL,x-a*5,z-b*5,turn,between(.43,.96),1.5,'rock')

    wood = land & (slope < 0.68) & (heights < timberline) & (near >= 2)
    weights = wood * (0.013 + canopy**2.5) * (1-drought*0.86)
    weights *= 1 + np.clip((68-near)/31,0,1.8)
    trees = 0
    for site,u,v,angle,spread,community in COPSES:
        x0,z0 = sites[site]
        a,b = math.cos(math.radians(angle)),math.sin(math.radians(angle))
        for n in range(spread):
            along, across = random.gauss(0,spread*0.55),random.gauss(0,spread*0.24)
            x,z = x0+u+a*along-b*across, z0+v+b*along+a*across
            i,j = int(x/8), int(z/8)
            if not wood[j,i]:
                continue
            key = community[0] if n == 0 else pick(community)
            h = float(stature[j,i])*between(0.68,1.43)
            if key == OLD_OAK or community == HIGH:
                h *= 1.34
            scale = min(4.,h/sizes[key][0])
            if add(key,x,z,between(0,360),scale,h*0.052,'trunk'):
                trees += 1
                seeds.append((x,z,i,j))
    for x,z,i,j in candidates(weights, 390000):
        if trees >= 146000:
            break
        if occupied[round(z/2),round(x/2)]:
            continue
        rid = int(region[j,i])
        h = float(stature[j,i])*between(0.65,1.32)*(1-0.35*float(drought[j,i]))
        s = float(slope[j,i])
        gap = near[j,i]
        kind = 'trunk'
        if rid==4 and heights[j,i] > 165 + light[j,i]*22 and roll()<.77:
            key = pick(SNOW) if roll()<.91 else 'adventure/SM_Env_TreeDead_02_Snow'
        elif rid==14 and soil[j,i]>.46 and roll()<.34:
            key=BLEACHED
        elif rid==3 and gap<46 and roll()<.37:
            key=WINDBREAK[0]
        elif rid in (1,2) and roll()<.32:
            key=pick(WILLOW)
        elif roll() < conifers[j,i]:
            if gap > 33 and s < 0.19 and roll() < 0.23:
                key = pick(GROVES)
                # Multiple trunk feet extend into the slope below the shared pivot.
                h *= 1.55
                kind = 'grove'
            elif roll() < 0.025 + float(drought[j,i])*0.14:
                key = SNAG
            elif wind[j,i] > 0.55 or light[j,i] < -0.92:
                key = SPARSE
            else:
                key = pick(PINES)
        elif rid in (10,11) and roll() < 0.82:
            key = pick(HIGH)
        elif soil[j,i] < -0.48 or relief[j,i] < -5:
            key = pick(BIRCH)
            h *= 0.82
        elif rid in (1,3,14) and s < 0.25 and roll() < 0.095:
            key = OLD_OAK
            h *= 1.35
        else:
            key = pick(OAK)
        scale = min(4.,h/sizes[key][0])
        depth = (3.2*scale if kind=='grove' else 0.038*h) + s*0.45
        if add(key,x,z,between(0,360),scale,depth,kind):
            trees += 1
            if gap < 48 or roll() < 0.23:
                seeds.append((x,z,i,j))

    # The edge of each stand has light for blooms. Deeper inside are rotting
    # trunks, fungi, bracken and low scrub. Fallen logs lie across the slope.
    for x,z,i,j in seeds:
        if roll() < 0.52:
            continue
        direction = 90-math.degrees(math.atan2(float(dz[j,i]),float(dx[j,i])))
        rid=int(region[j,i])
        decay = roll() < 0.14
        key = pick(DECAY if decay else WOODLAND[rid] if roll()<.68 else FERNS if -0.12 < soil[j,i] < 0.7 else SCRUB)
        if rid in (10,11) and light[j,i] < -.65 and roll()<.14:
            add(CAP,x+2,z+2,between(0,360),between(.31,.84),.39)
        for n in range(random.randint(1,3)):
            a, distance = between(0,math.tau), between(1.5,4.6)
            variant = DECAY[2] if decay and n else key
            scale = between(0.49,1.05) if key in (MOSS, LOG, *FALL) else between(0.69,1.42)
            turn = direction if variant == DECAY[1] else between(0,360)
            add(variant, x+math.cos(a)*distance, z+math.sin(a)*distance, turn,
                scale, sizes[variant][0]*scale*0.18)

    # Secondary clusters along banks, field margins and natural openings.
    # Concentrate small-scale detail on the paths a player actually walks.
    fringe = (land & (near > 0) & (slope < 0.53)) * (0.03 + np.maximum(0, 1-near/30)**2)
    fringe *= 0.25 + np.clip(0.47 + light*0.55, 0., 1.)
    for x,z,i,j in candidates(fringe, 42000):
        if len(rows_out) >= CANOPY_AND_VERGES:
            break
        grey = region[j,i] in (2,4,11,14)
        stony = slope[j,i] > 0.31 or wind[j,i] > 0.3 or roll() < (0.41 if grey else 0.17)
        if stony:
            motif = GREY_SCREE if grey else OCHRE_SCREE
        elif roll()<.48:
            motif = WOODLAND[int(region[j,i])]
        elif canopy[j,i] > 0.62:
            motif = FERNS if roll() < 0.55 else SCRUB
        else:
            motif = BLOOM if roll() < 0.7 else SCRUB
        lead = pick(motif)
        heading = math.atan2(float(dx[j,i]), float(dz[j,i]))
        for n in range(random.randint(3,6)):
            across, down = between(-3.2,3.2),between(-1.3,1.3)
            u = x+math.cos(heading)*across+math.sin(heading)*down
            v = z-math.sin(heading)*across+math.cos(heading)*down
            if stony:
                key = lead if n == 0 else pick(SHINGLE)
                scale = between(0.66,1.35) if n == 0 else between(0.75,1.58)
            else:
                key = lead if n < 3 else pick(FERNS if motif == SCRUB else motif)
                scale = between(0.52,1.32)
            depth = sizes[key][0]*scale*(0.35 if stony else 0.15)
            add(key,u,v,between(0,360),scale,depth,'rock' if stony and n == 0 else None)

    # Broken scree between the large rock faces and grass. Trace the
    # downhill toe of existing outcrops, leaving the route buffers intact.
    for stone,x,z,_,scale,_ in rows_out[:]:
        if len(rows_out) >= CANOPY_AND_VERGES + 14000:
            break
        if stone not in ESCARPMENTS.get(int(mask[int(z/8),int(x/8)]),()):
            continue
        i,j = int(x/8),int(z/8)
        angle = math.atan2(-float(dz[j,i]),-float(dx[j,i]))
        for n in range(3):
            t = angle+between(-.57,.57)
            radius = sizes[stone][1]*scale*between(.8,1.46)
            u,v = x+radius*math.cos(t),z+radius*math.sin(t)
            k = (pick(FALL) if region[j,i]==4 and heights[j,i]>180 else
                 pick(SCRUB) if n==1 and slope[j,i]<.7 else pick(SHINGLE))
            s = between(.76,1.62)
            add(k,u,v,between(0,360),s,sizes[k][0]*s*.29)

    # Patches of shrubs, seedling ferns and forest litter between the
    # established trunks. Keep sight lines between patches under the canopy.
    for x,z,i,j in random.sample(seeds,min(len(seeds),20000)):
        if len(rows_out) >= MAX_PLACEMENTS:
            break
        if slope[j,i] > .42 or drought[j,i] > .6:
            continue
        patch = pick(SCRUB if roll()<.52 else WOODLAND[int(region[j,i])])
        direction = between(0,math.tau)
        for n in range(4):
            key = patch if n<2 else pick(FERNS)
            t = direction+between(-.6,.6)
            d = between(1.05,3.9)
            s = between(.78,1.38) if key not in (LOG,MOSS,*FALL) else between(.55,.88)
            add(key,x+math.cos(t)*d,z+math.sin(t)*d,between(0,360),s,sizes[key][0]*s*.21)

    # Only the most prominent road-facing trunks and boulders become solid.
    solid = {index: kind for _,index,kind in sorted(blockers)[:1300]}
    # Match the original tree heights to the local species. Vary in copses
    # instead of drawing a different species for each successive trunk.
    stands = _field(shape, 7, np.random.default_rng(27531))
    seed = Random(52894)
    for n,(key,x,z,yaw,scale,sink) in enumerate(rows_out):
        kind = solid.get(n,'timber' if n in timber else False)
        stem = None
        if kind in ('trunk','timber') and key not in (SNAG, SPARSE, BLEACHED, *SNOW):
            i,j = int(x//8),int(z//8)
            rid = int(mask[j,i])
            share = min(.65, max(.022, .165+.23*stands[j,i]))
            # Keep the original stand and measured navigation clearance at
            # the east headland. Wider roots fold the contour in tile 55,30.
            headland = x > 6960 and 3740 < z < 4096
            if seed.random() < share and slope[j,i] < .52 and not headland:
                h = sizes[key][0]*scale
                if key in PINES or rid == 4:
                    species = ALPINE_PINE if h>13 else ALPINE_SLENDER
                elif rid in (10,11) and key not in BIRCH:
                    species = GREAT if h>=17 else TWISTED
                else:
                    species = MEADOW_BIRCH
                # Root and crown must both fit the original route buffers.
                size = min(2.55, h/sizes[species][0])
                radius = sizes[species][1]*size
                if (size >= .55 and edge[round(z/2),round(x/2)]>radius+1.65
                        and min(x,z,shape[1]*8-x,shape[0]*8-z)>radius+3):
                    stem, key, scale = STEMS[species], species, size
                    roots = -index[species]['bounds'][0][1]*size
                    sink = roots+max(.06,size*(.49 if species==GREAT else .16)*slope[j,i])
        put(key,x,z,yaw,scale,sink=sink,solid=kind,trunk_radius=stem)
