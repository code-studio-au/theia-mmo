"""Plant the road margins, field ends and approaches of the seven retained provinces.

This pass belongs to the full map only. Read the re-based R9 geometry in place,
then add nonblocking decoration through Streets. Keep its random stream intact.
"""
from collections import Counter, defaultdict
import math
from random import Random

from covenant_continent import CODES, translated
from covenant_ground import SITES
from covenant_habitats import city
from covenant_models import KEYS
from covenant_streets import shift


FERN = 'nature.plant-fern-01'
BLOOM = 'kingdom.flowers-04'
TUFT = 'kingdom.grass-tuft-02'
SEDGE = 'kingdom/SM_Generic_Grass_Patch_01'
SHINGLE = 'nature.terrain-rubble-pebbles-03'
STONE = 'nature.rock-small-01'
CHIPS = 'nature.rock-small-02'
HEDGE = 'nature.plant-hedge-bush-01'
BUSH = 'nature.plant-bush-03'
HEATH = 'nature.plant-purpleflower-01'
MOSS = 'enchanted/SM_Env_Moss_Lumps_02'
BRAKE = 'elven/SM_Env_Fern_01'
SPORES = 'dwarven-dungeon-map/SM_Env_Mushroom_Patch_01'
FROST = 'adventure/SM_Env_Rock_03_Snow'
WILD = 'village/SM_Env_Wild_Flower_Grp_01'

# Tall field margin, low roadside drift, small facing flowers or stone.
# The two Aelari roads change from orchard banks to shaded upland moss.
PLANTS = {
    'H1': ((HEDGE, BUSH), (SEDGE, WILD, BLOOM), (TUFT, 'kingdom.flowers-06')),
    'H2': ((BUSH, STONE), (SHINGLE, FERN, SEDGE), (TUFT, CHIPS, HEATH)),
    'H3': ((HEDGE, HEDGE, BUSH), (BLOOM, WILD, SEDGE), ('kingdom.flowers-06', TUFT)),
    'D1': ((FROST, STONE), (STONE, SHINGLE, SHINGLE), (CHIPS, 'alpine/SM_Env_Rock_Pebbles_02')),
    'A1': ((HEDGE, 'elven/SM_Env_Bushes_02'), (BRAKE, WILD, BLOOM), (HEATH, FERN)),
    'A2': ((MOSS, STONE), (MOSS, BRAKE, SPORES), (HEATH, FERN, 'elven/SM_Env_Grass_03')),
    'S2': ((BUSH, STONE), (SEDGE, SHINGLE, WILD), (CHIPS, TUFT, HEATH)),
}
CENTRES = dict(H1='millhaven', H2='stoneford', H3='valecrown', D1='orndal',
               A1='greenward', A2='canopy', S2='treaty')
REGIONS = {CODES.index(key)+1: key for key in PLANTS}
QUOTA = dict(H1=1880, H2=1810, H3=2030, D1=1730, A1=1570, A2=1800, S2=1720)


class _Space:
    """Clearance for complete footprints. Coordinates are global metres."""
    def __init__(self):
        self.grid = defaultdict(list)

    def rect(self, x, z, w, d, angle=0.):
        c, s = math.cos(angle), math.sin(angle)
        # Neighbour queries are bounded to two metres of extra clearance.
        dx, dz = abs(c)*w+abs(s)*d+3, abs(s)*w+abs(c)*d+3
        row = x, z, c, s, w, d
        for i in range(math.floor((x-dx)/12), math.floor((x+dx)/12)+1):
            for j in range(math.floor((z-dz)/12), math.floor((z+dz)/12)+1):
                self.grid[i, j].append(row)

    def clear(self, x, z, radius):
        return all(abs(c*(x-a)-s*(z-b)) > w+radius or abs(s*(x-a)+c*(z-b)) > d+radius
                   for a, b, c, s, w, d in self.grid.get((int(x//12), int(z//12)), ()))


def _region(r, x, z):
    if not (0 <= x < 16000 and 0 <= z < 16000) or city(x, z, 12):
        return None
    return REGIONS.get(int(r.ground.mask[int(z//8), int(x//8)]))


def _reserve_quests(space):
    # These are compiled after dressing. Reserve the proposed contacts and
    # visit/pickup sites now, including the edge of each journal area.
    import covenant_quests_aelari
    import covenant_quests_dwarf
    for pack in (covenant_quests_dwarf, covenant_quests_aelari):
        for _, x, z, *_ in pack.CONTACTS.values():
            space.rect(x, z, 7, 7)
        for _, x, z, *_ in pack.GROUPS.values():
            space.rect(x, z, 16, 16)
        for *_, steps in pack.QUESTS:
            for step in steps:
                if step[0] in ('pickup', 'visit'):
                    space.rect(*step[1:3], 9, 9)


def _survey(r, saved):
    space = _Space()
    grain = defaultdict(list)
    segments = defaultdict(list)
    for path in r.zone['paths']:
        points = path['points']
        width = path['width_metres']*.5
        road = path['kind'] == 'road'
        for (x, _, z), (u, _, v) in zip(points, points[1:]):
            length = math.hypot(u-x, v-z)
            if not length:
                continue
            yaw = math.atan2(u-x, v-z)
            cx, cz = (x+u)/2, (z+v)/2
            # Square-ended buffers include the inside of sharp turns.
            margin = width+(.9 if road else 4.)
            space.rect(cx, cz, margin, length*.5+margin, yaw)
            code = _region(r, cx, cz)
            if road and code:
                segments[code].append((x, z, math.degrees(yaw), length, width))
    for p in r.zone['markers']:
        x, _, z = p['position']
        radius = max(4, p.get('radius_metres', 1)+2)
        space.rect(x, z, radius, radius)
    for area in r.zone['quest_areas']:
        x, _, z = area['min']
        u, _, v = area['max']
        space.rect((x+u)/2, (z+v)/2, (u-x)/2+1.5, (v-z)/2+1.5)
    for group in r.zone['spawn_groups']:
        xs, zs = zip(*group['volume']['polygon'])
        x, u, z, v = min(xs), max(xs), min(zs), max(zs)
        space.rect((x+u)/2, (z+v)/2, 4+(u-x)/2, 4+(v-z)/2)
    _reserve_quests(space)
    for row in r.layer['objects']:
        if row['kind'] != 'box':
            continue
        x, _, z = row['center']
        w, _, d = row['size']
        q = row.get('rotation', (0, 0, 0, 1))
        space.rect(x+r.x0, z+r.z0, w*.5+1.3, d*.5+1.3, 2*math.atan2(q[1], q[3]))
    for x, _, z, radius, _ in r.trunks:
        space.rect(x+r.x0, z+r.z0, radius+.55, radius+.55)
    # The field edges follow the planted crops, even on oblique holdings.
    # Old buildings have colliders, but stage props and produce generally do
    # not. Use the source bounds so that carts and hand tools stay visible.
    by_id = {entry['id']: entry for entry in r.models.values()}
    crop = r.models[KEYS['grain']]['id']

    def reserve(asset, x, z, yaw, scale):
        item = by_id.get(asset)
        if not item:
            return
        lo, hi = item['bounds']
        w, d = (hi[0]-lo[0])*scale*.5, (hi[2]-lo[2])*scale*.5
        if max(w, d) > 34:
            return
        a, b = shift(x, z, yaw, (lo[0]+hi[0])*scale*.5, (lo[2]+hi[2])*scale*.5)
        if asset == crop:
            code = _region(r, a, b)
            if code:
                grain[code].append((a, b))
        space.rect(a, b, w+.22, d+.22, math.radians(yaw))

    for entry in r.zone['scenery']:
        x, _, z = entry['position']
        reserve(entry['asset'], x, z, entry['yaw_degrees'], entry['scale'])
    if saved:
        # Index old nonblocking props. Canopy and cliffs are covered by the
        # trunk and solids passes, leaving room for the natural forest floor.
        keep = {i: key for i, key in enumerate(saved['assets']) if key in by_id and not
                any(word in by_id[key]['name'].lower() for word in
                    ('tree', 'pine', 'cliff', 'river plane', 'cobblestone'))}
        for slot, x, _, z, yaw, scale in saved['instances']:
            if slot in keep:
                reserve(keep[slot], x+r.x0, z+r.z0, yaw, scale)
    return space, grain, segments


class _Verge:
    def __init__(self, r, space, code):
        self.r, self.space, self.code = r, space, code
        self.rng = Random(97504+CODES.index(code))
        self.centre = translated(SITES[CENTRES[code]])
        self.tally = Counter()
        self.lamps = 0
        self.used = _Space()
        self.left = QUOTA[code]

    def add(self, key, x, z, size, reason, yaw=None, *, prop=False):
        if self.left <= 0 or _region(self.r, x, z) != self.code:
            return False
        lo, hi = self.r.models[KEYS.get(key, key)]['bounds']
        w, h, d = (b-a for a, b in zip(lo, hi))
        scale = round(size/max(w, d, h), 3)
        radius = .5*math.hypot(w, d)*scale+.07
        if radius > 2.5 or not self.space.clear(x, z, radius):
            return False
        if not self.used.clear(x, z, radius*(.73 if prop else .33)):
            return False
        surface = self.r.ground
        height = surface(x, z)
        if height < 3.:
            return False
        delta = max(abs(surface(x+a, z+b)-height) for a, b in
                    ((radius, 0), (-radius, 0), (0, radius), (0, -radius)))
        if delta > (.13 if prop else min(.42, h*scale*.47)):
            return False
        turn = yaw if yaw is not None else self.rng.randrange(360)
        sink = min(.075, delta+.02) if prop else min(h*scale*.35, .06+delta*.58)
        self.r.put(key, x, z, turn, scale, sink=sink)
        self.tally[reason] += 1
        self.left -= 1
        block = radius*(.8 if prop else .38)
        self.used.rect(x, z, block, block)
        return True

    def plants(self, x, z, yaw, reach, field=False):
        rng = self.rng
        hedge, low, facing = PLANTS[self.code]
        # Each drift repeats a species down a short tapered line, occasionally
        # broken by a contrasting plant facing the road or a stone in scree.
        species = rng.choice(hedge if field or rng.random() < .32 else low)
        step = rng.uniform(.82, 1.27)
        bend = rng.uniform(-.12, .12)
        for i in range(-reach, reach+1):
            t = i*step
            u, v = shift(x, z, yaw, bend*t*t+rng.uniform(-.34, .34), t)
            size = rng.uniform(1.05, 1.97)*(1-.42*(i/reach)**2)
            if not self.add(species, u, v, size, 'field' if field else 'verge'):
                continue
            if rng.random() < .62:
                key = rng.choice(facing)
                a, b = shift(u, v, yaw, rng.uniform(.67, 1.12), rng.uniform(-.65, .65))
                self.add(key, a, b, rng.uniform(.35, .86), 'understory')

    def farm(self, crops):
        cells = {(round(x/3), round(z/3)) for x, z in crops}
        for x, z in sorted(cells):
            for a, b in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                if (x+a, z+b) in cells or (x-a, z-b) not in cells:
                    continue
                if self.rng.random() < .48:
                    self.plants(3*x+3.5*a, 3*z+3.5*b, 0 if a else 90, 3, True)

    def planter(self, x, z, yaw):
        """Low barrel gardens on the last bend into town. Ore bins in D1."""
        if self.left < 4 or not self.add('tub', x, z, .94, 'planter', yaw, prop=True):
            return False
        blooms = {
            'H1': 'kingdom.flowers-06', 'H2': FERN, 'H3': BLOOM, 'A1': WILD,
            'A2': BRAKE, 'D1': 'dwarven-dungeon-map/SM_Env_Gold_Ore_Small_03', 'S2': HEATH,
        }
        key = blooms[self.code]
        lo, hi = self.r.models[KEYS.get(key, key)]['bounds']
        size = .46/max(b-a for a, b in zip(lo, hi))
        base = self.r.ground(x, z)+.46
        for i in range(3):
            u, v = shift(x, z, yaw+120*i, .14, 0)
            self.r.put(key, u, v, yaw+120*i, size, level=base+.026*i)
            self.tally['planter'] += 1
            self.left -= 1
        return True

    def station(self, x, z, yaw):
        # Produce exchange, spare cart parts or a survey post. Keep the
        # grouping at verge scale, with a low lantern at the first two stops.
        goods = {
            'H1': ('hay', 'basket', 'sack'), 'H2': ('bin', 'cask', 'sack'),
            'H3': ('tub', 'basket', 'bin'), 'S2': ('bin', 'cask', 'bucket'),
            'A1': ('basket', 'sack', 'tub'), 'A2': ('nature.tree-stump-01', 'basket', 'sack'),
            'D1': ('bin', 'bucket', 'dwarven-dungeon-map/SM_Env_Gold_Ore_Small_03'),
        }
        if not self.add('sign', x, z, 2.09, 'signpost', yaw, prop=True):
            return
        for i, key in enumerate(goods[self.code]):
            a, b = shift(x, z, yaw, (-1.32, -2.5, -1.69)[i], (-.23, -.06, .9)[i])
            self.add(key, a, b, (1.12, .85, .55)[i], 'supplies', yaw+13*i, prop=True)
        if self.lamps < 2:
            a, b = shift(x, z, yaw, 1.12, .13)
            if self.add('lantern', a, b, .71, 'lantern', yaw, prop=True):
                self.r.light(a, self.r.ground(a, b)+.54, b, 22000, 4.5)
                self.lamps += 1

    def roads(self, segments):
        banks = []
        for x, z, yaw, length, width in segments:
            for side in (-1, 1):
                t = self.rng.uniform(0, 7)
                while t < length:
                    a, b = shift(x, z, yaw, side*(width+self.rng.uniform(3.1, 6.7)), t)
                    # Prioritise the settlement cutbacks without spending all
                    # the placement allowance on their short internal lanes.
                    near = math.dist(self.centre, (a, b)) < 275
                    turn = yaw if side < 0 else yaw+180
                    banks.append((a, b, turn, near))
                    t += self.rng.uniform(5, 9) if near else self.rng.uniform(10, 18)
        self.rng.shuffle(banks)
        stops, pots = [], []
        for x, z, yaw, near in banks:
            if near:
                if len(pots) < 10 and all(math.dist((x, z), p) > 22 for p in pots):
                    if self.planter(x, z, yaw):
                        pots.append((x, z))
                continue
            if len(stops) >= 6 or any(math.dist((x, z), p) < 285 for p in stops):
                continue
            self.station(x, z, yaw+90)
            if self.tally['signpost'] > len(stops):
                stops.append((x, z))
        # Fill the final bends first. Retain room for the longer journeys.
        remaining = self.left//2
        for near_first in (True, False, True):
            for x, z, yaw, near in banks:
                if not self.left:
                    return
                if self.left <= remaining and near_first:
                    remaining = 0
                    break
                if near != near_first:
                    continue
                self.plants(x, z, yaw, self.rng.randint(2, 5))


def decorate(r, saved=None):
    space, fields, segments = _survey(r, saved)
    report = {}
    for code in PLANTS:
        verge = _Verge(r, space, code)
        verge.farm(fields[code])
        verge.roads(segments[code])
        report[code] = dict(instances=QUOTA[code]-verge.left, lights=verge.lamps,
                            details=dict(verge.tally))
    return report
