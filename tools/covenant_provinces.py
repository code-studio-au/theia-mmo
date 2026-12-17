"""Surface districts outside the original Seven Roads.

Use theia-story's Dwarven and Aelari settlement registers, Korrath geography
brief and settlement profiles for the homelands. The late campaign sites
follow the Human campaign's sequence. Their field crews and street names
are local colour. They establish no quest states, borders or gate access.

All plans are in metres relative to a level pad. The two roads on the axes
reach its edge so a caller can route the realm before placing any scenery.
The third road and named walks describe actual paths through the set pieces.
"""

import math
from random import Random

import covenant_kar_durn
import covenant_sylvaren
import covenant_drom_kar
from covenant_continent import radius
from covenant_shared_districts import SHARED_CAST, public_works
from covenant_streets import samples, shift


BASALT = 'dark-fantasy/SM_Env_Cliff_Basalt_01'
GRANITE = 'dark-fantasy/SM_Env_Rock_Cliff_03'
QUARTZ = 'dungeon-realms/SM_Env_Crystals_Cluster_Large_01'
MOSS = 'enchanted/SM_Env_Moss_Lumps_02'
PARASOL = 'enchanted/SM_Env_Mushroom_04'
DEAD = 'dark-fantasy/SM_Env_Tree_Dead_02'
PINE = 'alpine/SM_Env_Pine_02'
FLAG = 'kingdom/SM_Prop_Flag_02'
CAMPAIGN = 'kingdom/SM_Bld_Tent_Large_01'
COUNCIL = 'kingdom/SM_Prop_Table_War_Preset_01'
BOOKS = 'kingdom/SM_Prop_Books_01'
MAP = 'kingdom/SM_Prop_Map_01'
FLOWERS = ('fern', 'lily', 'aster', 'posy', 'grasses')
HEATH = ('grasses', 'grasses', 'shrub', 'nature.plant-purpleflower-01', 'chips')
SCREE = ('chips', 'chips', 'grasses', 'fern', 'nature.rock-small-02')
FOREST = ('fern', 'morels', 'violet', 'lily', 'elven/SM_Env_Grass_03', 'orchid')
SNOW = 'adventure/SM_Env_TreePine_01_Snow'
FIR = 'adventure/SM_Env_TreePine_02_Snow'
DRIFT = 'adventure/SM_Env_Rock_05_Snow'
WINTER = ('chips', 'nature.rock-small-01', 'grasses', 'nature.rock-small-02', 'shrub')
COGS = 'dungeon-realms/SM_Prop_Dwarf_Cog_Box_01'
GEARS = 'dungeon-realms/SM_Prop_Dwarf_Cog_Pile_02'
SMELTER = 'dungeon-realms/SM_Env_Dwarf_Forge_01'
OBELISK = 'dungeon-realms/SM_Env_Dwarf_Obelisk_01'
ARMOURY = 'kingdom/SM_Prop_Camp_Weapon_Rack_01'
MEDICINE = 'kingdom/SM_Prop_Workbench_Alchemy_01_Preset'
BED = 'dungeon-realms/SM_Prop_Dwarf_Bed_01'
SUN = 'elven/SM_Prop_Sun_Dial_01'
FOREST_LAMP = 'elven/SM_Prop_Lamp_Post_02'


class _District:
    def __init__(self, r, code, center):
        self.r = r
        self.code = code
        self.center = center
        self.radius = radius(code)
        self.data = dict(roads=[], landmarks=[], people=[], walks=[])
        self.start = len(r.solids)
        r.clear(*center, self.radius)

    def xy(self, x, z):
        return self.center[0] + x, self.center[1] + z

    def put(self, name, x, z, *args, **kw):
        return self.r.put(name, *self.xy(x, z), *args, **kw)

    def solid(self, name, x, z, turn=0, scale=1., **kw):
        return self.put(name, x, z, turn, scale, solid=True, **kw)

    def houses(self, *rows):
        for name, x, z, yaw, scale in rows:
            self.r.house(name, *self.xy(x, z), yaw, scale)

    def fence(self, a, b, kind='rails', height=1.):
        self.r.fence(self.xy(*a), self.xy(*b), kind, height)

    def ledge(self, name, x, z, turn, scale=1., sink=1.6):
        self.put(name, x, z, turn, scale, sink=sink, solid='rock')
        self.r.paint(*self.xy(x, z), 8 * scale, 'rock', .63)

    def plaza(self, x, z, radius=12, surface='rock'):
        self.r.paint(*self.xy(x, z), radius, surface, .86)

    def beds(self, x, z, count=6, palette=FLOWERS, spread=1.9):
        self.r.knot(*self.xy(x, z), count, palette, spread)

    def trees(self, *rows):
        for name, x, z, scale in rows:
            self.r.tree(name, *self.xy(x, z), scale)
            self.beds(x, z, 8, FOREST if self.code == 'A3' else HEATH, 2.5)

    def trail(self, points, stone=False, breadth=1.):
        line = [self.xy(*point) for point in points]
        self.r.path(line, 4.6 * breadth, 'rock' if stone else 'dirt')
        if stone:
            self.r.paving(line, breadth)

    def _road(self, name, points, width, paved):
        self.data['roads'].append((name, [self.xy(*p) for p in points], width))
        self.trail(points, paved, width / 5.)

    def crossroads(self, east_west, north_south, stone=(False, False)):
        m = self.radius
        self._road(east_west, [(-m, 0), (0, 0), (m, 0)], 6., stone[0])
        self._road(north_south, [(0, -m), (0, 0), (0, m)], 6., stone[1])
        self.put('sign', 5.6, 5.6, -37, 1.18, sink=.28)

    def branch(self, name, points, paved=False):
        self._road(name, points, 4.6, paved)
        self.walk(name, points)

    def walk(self, name, points):
        self.data['walks'].append((name, [self.xy(*p) for p in points]))

    def place(self, name, x, z, note):
        self.data['landmarks'].append((name, *self.xy(x, z), note))

    def person(self, slug, name, x, z, role, greeting):
        key = self.code.lower() + '-' + slug
        self.data['people'].append((key, name, *self.xy(x, z), role, greeting))

    def arch(self, name, x, z, yaw, scale):
        # Separate jambs preserve a walkable centre. The lintel stays above
        # the controller and camera. Dimensions follow the staged GLB openings.
        half, gap, head, depth = {
            'dragons': (3.91, 2.48, 4., 1.3),
            'sunarch': (3.14, 1.86, 2.6, 1.2),
            'gate': (7.69, 4.83, 5., 1.24),
            'barbican': (2.7, 1.08, 1.95, 1.45),
            'cliffarch': (12., 6.4, 6.2, 7.2),
            'portal': (2., 1.26, 2.58, .76),
        }[name]
        gx, gz = self.xy(x, z)
        self.put(name, x, z, yaw, scale, sink=.15 * scale)
        for side in (-1, 1):
            pillar = shift(gx, gz, yaw, side * (half + gap) * .5 * scale, 0)
            self.r.box(name, *pillar, yaw,
                       (half - gap) * scale, head * scale, depth * scale)
        self.r.box(name, gx, gz, yaw, 2 * half * scale, scale, depth * scale,
                   self.r.ground(gx, gz) + (head - .15) * scale)

    def desk(self, x, z, yaw=0):
        top = self.solid('table', x, z, yaw, 1.23)
        for name, u, v, turn, scale in [(MAP, -.25, .04, -13, 1.18), (BOOKS, .91, 0, 90, .81),
                                        ('lantern', -1.03, -.26, 18, .84), ('mug', .52, .23, 20, 1.)]:
            self.put(name, *shift(x, z, yaw, u, v), turn + yaw, scale, level=top-.008)
        self.put('seat', *shift(x, z, yaw, 0, -.91), yaw)

    def smithy(self, x, z, yaw=0):
        top = self.solid('forgepit', x, z, yaw, 1.15, sink=.11)
        gx, gz = self.xy(x, z)
        self.r.light(gx, top+.4, gz, 56000, 5.4)
        for name, u, v, angle in [('kingdom/SM_Prop_Bellows_01', -3.44, 0, 0),
                                   ('kingdom/SM_Prop_Anvil_02', 2.56, .85, -20),
                                   ('grindstone', 3.4, -1.4, -53), ('bucket', 2.1, 1.6, 10),
                                   ('ore', -1.5, 1.5, 26), ('ore', -1.9, 1.68, 7)]:
            self.put(name, *shift(x, z, yaw, u, v), angle + yaw, 1.12, solid='Anvil' in name)
        self.beds(x, z, 10, ('chips', 'nature.rock-small-02'), 3.65)

    def marker(self, x, z, yaw, scale=1., idol='rune'):
        y = self.solid('plinth', x, z, yaw, scale, sink=.28)
        self.put(idol, x, z, yaw, scale, level=y-.045)
        self.beds(x, z, 9, HEATH, 2.24 * scale)

    def stalls(self, *rows):
        for x, z, yaw, kind in rows:
            tent = 'greengrocer' if kind == 'produce' else 'stall'
            self.r.market(*self.xy(x, z), yaw, tent, kind)

    def stores(self, *rows):
        for x, z, yaw, kind in rows:
            self.r.stock(*self.xy(x, z), yaw, kind)

    def supper(self, *rows):
        for x, z, yaw in rows:
            self.r.meal(*self.xy(x, z), yaw)

    def copse(self, species, floor, *banks):
        """Place small windbreaks by yards and paths, leaving each building's frontage open."""
        for i, (x, z, yaw, scale) in enumerate(banks):
            self.r.paint(*self.xy(x, z), 5*scale, 'rock' if floor == WINTER else 'dirt', .42)
            for j, (u, v, size) in enumerate(((0, 0, 1.32), (3.9, -.75, .79), (-2.1, -2.4, .62))):
                a, b = shift(x, z, yaw, u, v)
                self.r.tree(species[(i+j) % len(species)], *self.xy(a, b), size*scale)
                self.beds(a, b, 8, floor, 2.55)
            for j, (u, v) in enumerate(((-2.7, .2), (2.1, 1.), (4.1, -1.5))):
                a, b = shift(x, z, yaw, u, v)
                name = (DRIFT if floor == WINTER else MOSS if floor == FOREST
                        else 'rock' if j == 0 else 'nature.rock-rounded-01')
                self.put(name, a, b, i*53+j*144, 1.09 if j == 0 else .71, sink=.29)
                self.beds(a, b, 5, floor, 1.44)

    def booth(self, x, z, turn, roof, use):
        """Open-fronted work shelter. The job, tools and supplies travel together."""
        self.put(roof, x, z, turn, 1.54, sink=.1)
        self.plaza(x, z, 6, 'dirt')
        if use == 'mess':
            self.supper((x, z, turn))
        elif use == 'office':
            self.desk(x, z, turn)
        elif use == 'care':
            self.solid(MEDICINE, *shift(x, z, turn, -1.15, -.2), turn, 1.14)
            self.solid(BED, *shift(x, z, turn, 1.66, -.15), turn)
        else:
            top = self.solid('workbench', x, z, turn, 1.42)
            for i in range(5):
                self.put('ore', *shift(x, z, turn, -.82+i*.34, .15*(-1)**i),
                         72*i, .76, level=top-.06)
            self.put('lantern', *shift(x, z, turn, .96, -.14), turn, level=top-.01)
            self.solid('grindstone', *shift(x, z, turn, 2.28, -.3), turn+37)
        self.put('bucket', *shift(x, z, turn, -2.42, .81), turn+27)
        self.put('cask', *shift(x, z, turn, -2.58, -.56), turn)
        self.put('sack', *shift(x, z, turn, -2.16, .13), turn+18)
        self.put('firewood', *shift(x, z, turn, 2.4, 1.5), turn+67, .83)

    def beacons(self, kind, *rows):
        for x, z, yaw in rows:
            top = self.put(kind, x, z, yaw, 1.52, sink=.15)
            u, v = self.xy(x, z)
            self.r.light(u, top-.73, v, 41500, 7.5)
            self.put('setts', x, z, yaw, .78, sink=.264)
            self.beds(x, z, 6, FOREST if kind == FOREST_LAMP else HEATH, 1.48)

    def verge(self, floor, *banks):
        """Low edges around roads, foundations and paddocks without closing an exit."""
        for a, b in banks:
            yaw = math.degrees(math.atan2(a[1]-b[1], b[0]-a[0]))
            for i, (x, z) in enumerate(samples([a, b], 2.4)):
                k = self.r.seed.uniform(.59, 1.08)
                self.beds(x, z, 4, floor, 1.3)
                if i % 3 == 0:
                    self.put(DRIFT if floor == WINTER else 'nature.rock-rounded-01',
                             x, z, yaw+i*11, k, sink=.22*k)
                if i % 3 == 1:
                    self.put('shrub' if floor != SCREE else 'rubble', x, z, yaw+i*13, k, sink=.16)

    def grove(self, species, floor, count, inner=.72):
        """Feather the edge of each clearing without seeding the roads or yards."""
        rng = self.r.seed
        keep = []
        for _, x, z, _, w, d, base, _ in self.r.solids[self.start:]:
            if base <= self.r.ground(x, z) + 2:
                keep.append((x, z, (math.hypot(w, d)+2.8)**2))
        keep.extend((x, z, 20.) for _, _, x, z, _, _ in self.data['people'])
        keep.extend((x, z, 20.) for _, x, z, _ in self.data['landmarks'])
        keep.extend((x, z, 28.) for _, line in self.data['walks'] for x, z in samples(line, 3.))
        # A switchback may cut back inside the pad on its way to an axial exit.
        if len(self.r.lanes):
            nearby = (abs(self.r.lanes - self.center) < self.radius + 8).all(axis=1)
            keep.extend((x, z, 64.) for x, z in self.r.lanes[nearby][::4])
        for _ in range(count * 12):
            theta = rng.uniform(-math.pi, math.pi)
            radius = rng.uniform(inner, .96) * self.radius
            dx, dz = radius * math.sin(theta), radius * math.cos(theta)
            if min(abs(dx), abs(dz)) < 8:
                continue
            x, z = self.xy(dx, dz)
            if any((x-u)**2 + (z-v)**2 < gap for u, v, gap in keep):
                continue
            keep.append((x, z, 14.))
            name = rng.choice(species)
            scale = rng.uniform(.78, 1.52)
            if name == DEAD:
                self.put(DEAD, dx, dz, rng.randrange(360), scale, sink=.5, solid='trunk',
                         trunk_radius=.26)
            else:
                self.r.tree(name, x, z, scale)
            self.r.knot(x, z, rng.randint(4, 9), floor, rng.uniform(1.5, 3.2))
            if rng.random() < .33:
                self.put('nature.rock-rounded-01', dx+1.2, dz-.6, rng.randrange(360),
                         rng.uniform(.84, 1.6), sink=.2)
            count -= 1
            if count == 0:
                break


def _gallery(d, x, z, sections, scale):
    """An above-grade tunnel, open at both ends, with rails and timber bents."""
    length = 3 * sections * scale
    for i in range(sections):
        centre = z + ((i + .5) * 3 * scale - length / 2)
        d.put('gallery', x, centre, 180 * (i % 2), scale, sink=.095 * scale)
        d.put('brace', x, centre, 0, scale * .98, sink=.2 * scale)
        d.put('track', x, centre, 0, scale, sink=.172 * scale)
    for s in (-1, 1):
        d.arch('portal', x, z + s * length / 2, 90 - 90 * s, scale)
        d.r.box('tunnel lining', *d.xy(x + 1.34 * scale * s, z), 0,
                .48 * scale, 2.66 * scale, length)
        d.put('coal', x + s * 1.13 * scale, z + s * (length/2 + 2), 0, 1.55)
    d.r.box('vault', *d.xy(x, z), 0, 3 * scale, .5 * scale, length,
            d.r.ground(*d.xy(x, z)) + 2.41 * scale)


def _karvek(d):
    d.crossroads('Karvek freight road', 'Basin cartway', (True, False))
    d.branch('Ore weigh', [(-39, 0), (-39, -59)])
    d.place('Karvek Exchange', 16, -7, 'Carters queue at the weigh desk between the ore trains and the grain market.')
    d.place('West Heading', -39, -48, 'The ore tram passes under a low shoulder of rock to the winding wheel.')
    d.plaza(13, -15, 23)
    d.plaza(-41, -13, 15)
    # The tram is a through route. Loaded carts wait in the sidings.
    _gallery(d, -39, -35, 4, 2.)
    d.arch('cliffarch', -39, -35, 0, 1.23)
    for s in (-1, 1):
        d.ledge(GRANITE, -39+s*12, -44, 35*s, 1.38, 1.7)
        d.ledge('crag', -39+s*18, -33, 17*s, 1.22)
        d.ledge('shelf', -39+s*11, -26, 3*s, .76, 2.42)
        d.solid('derrick', -39+s*10, -12, -12*s, 1.28)
        for i in range(3):
            d.put('track', -39+s*4, -16+3*i, 0, 1., sink=.122)
            if i != 1:
                d.solid('orecart', -39+s*4, -16+3*i, 0, 1.23)
                for j in range(4):
                    d.put('ore', -39+s*4+.44*(j%2)-.22, -16+3*i+.46*(j//2)-.23,
                          15*j, 1.16, level=d.r.ground(*d.xy(-39, -16))+.78)
    d.houses(('hoist', -53, -60, 21, 1.23), ('cabin', -26, -59, -25, 1.47),
             ('smith', -16, -16, 15, 1.06), ('watch', -64, -19, 17, 1.19),
             ('barn', 31, -32, -9, 1.18), ('store', 13, -30, 8, 1.15),
             ('shelter', 47, -24, -79, 1.11), ('hall', 43, -52, -24, 1.2),
             ('lodge', 18, -50, 28, 1.76), ('cabin', 58, -10, -103, 1.26))
    d.smithy(-17, -7)
    d.stalls((11, -15, 26, 'produce'), (20, -17, 3, 'grain'), (30, -17, -19, 'wine'))
    d.stores((51, -16, -19, 'timber'), (38, -9, 0, 'cargo'), (29, -7, 15, 'grain'),
             (-25, -7, 7, 'timber'), (-54, -9, -12, 'cargo'), (-46, -54, 5, 'wine'))
    d.desk(17, -10, -11)
    d.solid('board', 9, -8, 29, 1.23)
    d.solid('coach', 46, -9, -99)
    d.solid('wagon', 24, -7, 91)
    d.r.bunting(*d.xy(22, 0), 90, 1.1)
    d.r.bunting(*d.xy(52, 0), 90, 1.1)
    d.trail([(32, -23), (51, -38), (51, 0)])
    # The grain end of town faces the inn. Incoming shifts have a place to wash and eat.
    d.houses(('inn', -22, 23, 126, 1.16), ('lodge', -43, 17, -13, 1.85),
             ('cabin', -43, 37, -68, 1.59), ('cottage', -18, 51, 112, 1.42),
             ('cabin', -60, 15, -24, 1.32), ('mill', 46, 39, -64, 1.37),
             ('barn', 24, 16, 173, 1.1), ('cabin', 45, 17, -134, 1.39))
    d.solid('stonewell', -9, 11, 42, 1.1)
    d.solid('canvas', -42, 8, 16, 1.24)
    d.put('bucket', -7, 12)
    d.supper((-18, 8, 2), (-23, 8, -6), (-10, 21, 80))
    d.stores((-28, 8, 35, 'wine'), (-31, 13, -15, 'grain'), (21, 8, 23, 'grain'),
             (38, 10, -30, 'produce'), (-50, 9, 14, 'produce'))
    d.solid('graincart', 32, 8, -84, 1.1)
    d.solid('coop', 50, 27, -78)
    d.r.field(*d.xy(21, 40), 11, 12, 8)
    d.r.field(*d.xy(26, 62), 12, 7, 9)
    d.r.field(*d.xy(-45, 54), 4, 3, -28, ('apple', 'plum'))
    d.trail([(36, 0), (36, 25), (34, 52), (47, 61)])
    for i in range(10):
        d.put('sunflower', 11+.24*i, 31+i*2, 16*i, 1.17)
    d.trees(('birch', 11, -41, 1.8), ('pine', -63, -36, 2.), ('apple', -31, 34, 1.4),
            ('apple', -10, 31, 1.2), ('plum', -9, 38, 1.56), ('birch', 12, 22, 1.5))
    # Karvek. Furnace stacks at the foot of the mountain face the ore tram.
    # Leave a dry loading aisle between the forge and the inn's guest tables.
    d.solid('dungeon-realms/SM_Env_Dwarf_Forge_Smelter_01', -15, -52, 11, 1.17, sink=.56)
    for i, x in enumerate((-15, -7)):
        d.solid(SMELTER, x, -36, 9-18*i, 1.41)
        d.solid(COGS, x, -31, -17+42*i, 1.14)
        d.put(GEARS, x+3, -32, 21, .91)
        d.put('coal', x, -33, 0, 1.55)
    d.trail([(-12, 0), (-8, -22), (-11, -26), (-11, -44)], True, .84)
    d.arch('barbican', -74, 0, -90, 3.24)
    for s in (-1, 1):
        d.solid(OBELISK, -72, s*10, -90, 1.64)
        d.stores((-65, s*7, 81, 'cargo'))
    d.booth(-33, -59, -14, 'timberroof', 'office')
    d.booth(-57, 28, 71, 'canopy', 'care')
    d.booth(-33, 44, -174, 'warshelter', 'mess')
    d.solid('dryingrack', -52, 28, 90, 1.35)
    d.stores((8, 29, 72, 'grain'), (40, 54, 90, 'grain'), (53, 49, -26, 'timber'))
    d.fence((9, 31), (11, 51), 'picket')
    d.fence((16, 57), (16, 70), 'rails')
    d.beacons('lamp', (-37, 5, 0), (-7, 18, 90), (6, -19, -90),
              (6, 16, -90), (33, 6, 0), (-68, -5, 180))
    d.copse((SNOW, FIR, 'pine'), WINTER, (-57, -9, 10, 1.64), (-53, 41, -61, 1.5),
            (-35, 26, 0, 1.42), (-8, -15, 100, 1.68), (9, -55, 8, 1.55),
            (48, -10, -18, 1.65), (8, 8, -21, 1.27), (54, 35, 77, 1.48),
            (12, 74, 3, 1.83), (-12, 53, -67, 1.57), (63, 15, 41, 1.47))
    d.verge(WINTER, ((-54, 6), (-45, 6)), ((-6, -11), (-6, -48)),
            ((-29, -27), (-55, -37)), ((7, 26), (9, 68)), ((39, 51), (55, 53)),
            ((8, -36), (8, -58)), ((-6, 32), (-7, 61)), ((-65, 22), (-65, 44)))
    d.grove(('birch', PINE, 'pine', 'apricot'), HEATH, 61)
    d.person('bregan', 'Bregan Ledgerstone', 17, -7, 'worker',
             'Mail goes in my left ledger. Ore goes in the right. Guess which one weighs more in winter.')
    d.person('ragnik', 'Ragnik Ironsole', -12, -5, 'merchant',
             'Let me see those buckles. A wet shift down the galleries can eat through a fine pair of boots.')
    d.person('olfra', 'Olfra Caskwell', -16, 11, 'merchant',
             'The last cart in means the first round out. How is the crossing today?')
    d.person('hilda', 'Hilda Mossbeard', -38, 7, 'worker',
             'Sit here by the awning. Give your hands time to warm before you try to close a fist.')


def _first_highlands(d):
    d.crossroads('Hunter road', 'Old highland road')
    d.branch('Memorial Rise', [(-51, 0), (-51, -22), (-37, -31), (-24, -31), (0, -23)], True)
    d.place('Village Commons', -9, 8, 'A shared hearth stands between the stonewrights and the farm terraces.')
    d.place('The Three Markers', -37, -32, 'Families leave fresh heather at the foot of three old ward stones.')
    d.plaza(-12, 9, 23, 'dirt')
    d.plaza(-38, -34, 17)
    d.solid('forgepit', -13, 11, 0, 1.31)
    for yaw in (11, 71, 131, 191, 251, 311):
        d.put('seat', *shift(-13, 11, yaw, 0, 3.69), yaw, 1.28)
    # The three stones are visible across the public walk, with room to gather at each.
    for x, z, yaw in [(-53, -36, 32), (-37, -43, 0), (-21, -38, -24)]:
        d.marker(x, z, yaw, 1.42)
        d.put('rosette', x, z, 0, .96, sink=.21)
        d.put('coal', *shift(x, z, yaw, -2.11, 1.82), 0, 1.14)
        d.beds(x+1, z+2, 9, ('nature.plant-purpleflower-01', 'lily'), 1.4)
    d.ledge(BASALT, -38, -59, -12, 1.56, 7.4)
    d.ledge(GRANITE, -62, -48, 59, 1.38, 1.89)
    d.ledge('crag', -21, -56, 24, 1.19)
    d.houses(('lodge', -35, -16, 16, 1.77), ('cabin', -19, -13, 45, 1.56),
             ('cabin', -66, -13, 42, 1.55), ('barn', 19, -31, 12, 1.17),
             ('watch', 48, -32, -28, 1.68), ('lodge', 40, -15, -35, 1.83),
             ('lodge', 57, -14, -39, 1.47), ('cabin', 22, -54, -7, 1.41),
             ('lodge', -32, 18, 94, 2.13), ('lodge', -17, 36, 156, 1.8),
             ('cabin', -50, 18, 142, 1.65), ('lodge', -36, 43, 156, 1.64),
             ('cabin', -63, 37, 121, 1.48), ('cabin', 54, 20, -115, 1.49))
    d.trail([(31, 0), (31, -35), (18, -45), (0, -45)])
    d.fence((9, -39), (24, -39), 'timbers')
    d.fence((42, -41), (57, -38), 'timbers')
    d.fence((55, -26), (63, -22), 'rails')
    d.solid('warshelter', 15, -14, 6, 1.07)
    d.solid('dryingrack', 24, -12, -20, 1.16)
    d.put('hitch', 58, -7, 89, 1.08)
    d.solid('board', 9, -8, 47, 1.1)
    d.stores((42, -7, -7, 'timber'), (35, -26, -78, 'grain'), (59, -30, 25, 'cargo'),
             (-24, 20, -67, 'wine'), (-45, 10, -13, 'timber'), (-45, 43, 20, 'grain'))
    d.supper((-24, 11, 71), (-25, 15, 91), (21, -20, -8))
    d.put('cookpot', -23, 7, 18, 1.13)
    d.solid('stonewell', -8, 25, 33, 1.07)
    d.smithy(-37, 31, 58)
    d.trail([(0, 24), (-31, 26), (-48, 34), (-57, 51)], True)
    d.trail([(7, 0), (14, 17), (13, 42), (18, 61)])
    d.stalls((24, 10, 174, 'grain'), (35, 11, 196, 'produce'))
    d.r.field(*d.xy(30, 32), 10, 12, -9)
    d.r.field(*d.xy(34, 57), 10, 9, -12)
    d.r.field(*d.xy(56, 46), 3, 4, -11, ('plum', 'apple'))
    d.put('hayshed', 47, 28, 26, 1.08)
    d.solid('graincart', 43, 20, -67)
    d.solid('haystack', 47, 26, 22)
    d.arch('gate', 0, 76, 0, 1.24)
    for s in (-1, 1):
        d.ledge('crag', s*16, 76, -s*29, 1.6, 2.86)
        d.solid('gap' if s == 1 else 'ruin', s*13, 58, 34*s, 1.17)
        d.beds(s*13, 58, 26, HEATH, 5.)
        d.put('coal', s*6, 71, 0, 1.47)
    d.trees(('pine', -59, 8, 1.42), ('birch', -14, -23, 1.53), ('birch', -32, 54, 1.71),
            ('pine', 44, -48, 1.87), ('pine', -61, -27, 1.72), ('birch', -10, -15, 1.16))
    # A hall of offerings opens onto the three markers. The north trail
    # leaves through the cleft behind it, clear of the road to the farms.
    d.arch('dragons', 0, -43, 180, 1.92)
    d.arch('dragons', -51, -12, 180, 1.42)
    d.solid('elder', -38, -50, 3, 1.62)
    for x in (-45, -29):
        d.marker(x, -39, -17 if x == -29 else 17, 1.61, 'totem')
        d.put('lantern', x, -37, 0, 1.32)
    d.booth(-17, -26, -8, 'timberroof', 'office')
    d.booth(-49, 29, 113, 'warshelter', 'tools')
    d.booth(15, -48, -39, 'timberroof', 'mess')
    d.solid(ARMOURY, 35, -32, -75, 1.38)
    d.solid('strawman', 23, 48, -99, 1.07)
    d.fence((12, 29), (13, 38))
    d.fence((20, 48), (31, 46), 'rails')
    d.solid('roundbale', 47, 37, -11, 1.27)
    d.stores((51, 33, 73, 'grain'), (53, 24, -48, 'produce'), (8, 54, 161, 'grain'))
    d.r.bunting(*d.xy(18, 0), 90, 1.16)
    d.r.bunting(*d.xy(45, 0), 90, 1.16)
    d.beacons('lamp', (-14, 6, 0), (-44, -6, 180), (-24, -36, 34),
              (6, 25, 90), (6, -20, 90), (28, 6, 0))
    d.copse(('pine', 'birch', 'lime'), HEATH, (-8, -32, 80, 1.9),
            (-44, -19, 88, 1.65), (9, -31, 76, 1.98), (27, -12, -29, 1.42),
            (-34, 7, -14, 1.66), (-8, 44, 6, 1.42), (47, 12, 22, 1.39),
            (12, 21, 17, 1.28), (49, 60, -45, 1.72), (-51, 52, 15, 1.48))
    d.verge(HEATH, ((-45, -46), (-54, -46)), ((-47, -22), (-28, -23)),
            ((-31, 8), (-42, 8)), ((-7, 31), (-6, 56)), ((6, 17), (9, 48)),
            ((48, 35), (55, 54)), ((6, -26), (6, -62)), ((-9, -37), (-12, -64)))
    d.grove(('birch', 'pine', PINE, 'pine'), HEATH, 55)
    d.person('urodan', 'Urodan', -8, 11, 'noble',
             'Each family brings a sprig from its own slope. In spring you can tell which side of the valley thawed first.')
    d.person('borga', 'Borga', -20, 10, 'merchant',
             'I used to spend half the winter watching sheep chew. Pull up a seat and tell me something interesting.')
    d.person('rovan', 'Rovan Flintarm', -33, 30, 'merchant',
             'The same hinge will hold a pasture gate or a shield strap. The trick is knowing which way it will pull.')
    d.person('nadru', 'Nadru', -14, -7, 'worker',
             'The path up to the markers gets slippery in the mist. Take the long turn if your knees are troubling you.')


def _uplands(d):
    d.crossroads('Signal ridge', 'Expedition road')
    d.branch('Quiet approach', [(0, 27), (-18, 32), (-31, 46), (-49, 46), (-59, 32), (-59, 0)], True)
    d.place('Forward Camp', 8, -8, 'The quartermaster keeps the fires supplied at both ends of Signal Ridge.')
    d.place('Lower Sanctuary', -41, 46, 'The path to the sanctuary skirts the supply yard. A place remains for peaceful teaching.')
    # Two separate signal posts and the sheltered camp in their lee.
    for s in (-1, 1):
        x, z = s*64, -17 if s == 1 else -23
        d.solid('watch', x, z, -s*16, 1.52)
        d.ledge(BASALT, x, z-16, -s*37, 1.11, 7.)
        d.ledge('crag', x+s*11, z-1, -s*44, 1.16)
        d.fence((x-9, z-5), (x-9, z+9), 'timbers', 1.1)
        d.fence((x+9, z-5), (x+9, z+9), 'timbers', 1.1)
        d.put(FLAG, x+s*6, z+5, s*119, 1.17)
        d.solid('forgepit', x, z+8, 39, 1.43)
        d.put('coal', x, z+8, 32, 1.34, sink=-.76)
        d.trail([(x, 0), (x-s*4, z+4)])
        d.solid('platform', 13*s, -64, -s*9, 1.39)
        d.fence((s*16, -64), (s*36, -59), 'timbers')
        d.ledge(GRANITE, s*40, -57, s*22, 1.48, 1.36)
    d.arch('gate', 0, -64, 180, 1.36)
    d.plaza(14, -22, 26, 'dirt')
    d.solid(CAMPAIGN, 21, -33, -12, 1.24)
    d.solid(COUNCIL, 18, -19, -11)
    d.solid('board', 11, -15, 39, 1.25)
    d.solid('warshelter', 36, -19, -59, 1.29)
    d.solid('coach', 32, -9, 92, 1.1)
    d.desk(25, -17, 11)
    d.stores((40, -10, -12, 'cargo'), (28, -22, 12, 'wine'), (12, -25, 22, 'timber'),
             (19, -10, -10, 'grain'), (-28, -8, -4, 'produce'), (-17, -8, 11, 'grain'))
    d.solid('timberroof', -22, -14, 6, 1.6)
    d.put('cookpot', -23, -9, 6, 1.22)
    d.supper((-11, -13, 87), (-11, -18, 83), (-12, -23, 88))
    d.solid('hayshed', -26, -37, 19, 1.19)
    d.smithy(-25, -27)
    d.solid('wagon', -40, -29, 173)
    d.stores((-34, -30, 6, 'timber'), (-19, -36, -8, 'cargo'))
    for i in range(5):
        d.solid('tent', 13+i*6, 32+abs(i-2)*3, 174-i*9, 1.57)
        d.put('firewood', 14+i*5, 44+abs(i-2)*2, -72+i*12, .78)
    d.solid('silk', 21, 15, 175, 1.35)
    d.put('workbench', 21, 10, 175, 1.17)
    d.put('firepit', 23, 25, 30, 1.22)
    d.solid('stonewell', 36, 14, 15, .91)
    d.trail([(0, 22), (24, 22), (45, 16), (45, 0)])
    # A recognisable pair of preserved pillars frames the teaching circle.
    d.plaza(-41, 50, 20)
    d.arch('dragons', -59, 16, 180, 1.3)
    d.arch('dragons', -22, 36, -43, 1.33)
    d.solid('elder', -42, 58, 180, 1.42)
    for x, z, yaw in [(-52, 52, 125), (-31, 55, -122), (-28, 37, -34), (-50, 36, 39)]:
        d.marker(x, z, yaw, 1.25)
    for x, z in [(-47, 50), (-36, 51), (-43, 40), (-38, 40)]:
        d.put('seat', x, z, 12, 1.42)
    d.desk(-41, 35, 188)
    d.ledge(BASALT, -43, 70, -11, 1.7, 4.9)
    d.ledge(QUARTZ, -57, 57, 14, 1.38, 1.11)
    d.ledge(QUARTZ, -27, 63, -8, 1.16, 1.33)
    d.trees(('pine', 46, -17, 1.11), ('pine', 15, 57, 1.51), ('pine', 40, 34, 1.29),
            (PINE, -39, 18, 1.19), ('pine', -22, 17, 1.18), ('pine', -25, 21, 1.42))
    # The saddle lies between the relay towers. Make both fires visible
    # from the expedition road and shelter the pack train behind wind walls.
    for side in (-1, 1):
        x, z = side*64, -17 if side > 0 else -23
        for i in (-1, 1):
            d.marker(x+4.3*i, z+8, -18*i, 1.31, 'totem')
            d.put('coal', x+4.3*i, z+10, 0, 1.29)
        d.solid('platform', 49*side, -38, -side*27, 1.67)
        d.fence((side*42, -42), (side*49, -42), 'timbers', 1.26)
        d.ledge('crag', 32*side, -62, -side*10, 1.31, 2.4)
        d.ledge(QUARTZ, 36*side, -50, 47, .94, 1.5)
        d.put(ARMOURY, side*10, -52, -side*77, 1.21, solid=True)
        d.stores((side*18, -52, 0, 'timber'), (side*13, -42, 0, 'cargo'))
        d.solid('warshelter', side*16, -56, 0, 1.19)
        d.booth(44*side, -28, -side*57, 'timberroof', 'tools' if side < 0 else 'office')
    d.arch('dragons', 0, -30, 180, 2.16)
    d.plaza(0, -31, 13)
    d.r.paving([d.xy(0, -64), d.xy(0, -6)], 1.25)
    d.houses(('lodge', -42, -44, 39, 1.84), ('cabin', 34, -43, -26, 1.53),
             ('cabin', 58, 23, -71, 1.69), ('lodge', 44, 49, -157, 1.9))
    d.booth(15, 48, 156, 'canopy', 'care')
    d.booth(-38, -11, 5, 'warshelter', 'mess')
    d.solid('forgepit', 27, 53, 31, 1.18)
    d.put('coal', 27, 53, 11, 1.6, sink=-.74)
    d.supper((24, 49, 21), (33, 54, 77), (25, 59, 14))
    d.stores((40, 56, 29, 'grain'), (53, 35, -101, 'cargo'), (55, 11, 120, 'timber'))
    d.fence((12, 62), (39, 64), 'timbers')
    d.fence((51, 49), (63, 32), 'timbers')
    d.trail([(0, 53), (20, 53), (37, 44), (50, 39), (50, 0)])
    d.solid('elder', -67, 27, 93, 1.66)
    d.solid('totem', -15, 42, -37, 2.52)
    d.booth(-43, 26, -156, 'silk', 'office')
    d.supper((-35, 32, 18))
    d.beacons('lamp', (-34, 6, 0), (-9, 17, 90), (24, 7, 0), (47, 30, 90))
    d.copse((SNOW, 'pine', FIR), WINTER, (-46, -15, -79, 1.79), (-13, -33, 68, 1.58),
            (-9, -53, -93, 1.63), (49, -53, 23, 2.01), (9, -42, -81, 1.72),
            (52, -12, -31, 1.96), (7, 35, -61, 1.46), (48, 10, -31, 1.61),
            (32, 63, 4, 1.86), (-11, 50, 67, 1.85), (-58, 43, 80, 1.6),
            (-28, 11, -12, 1.97), (-65, 11, 26, 1.72), (66, 32, 22, 1.91),
            (11, 66, 12, 1.67))
    d.verge(WINTER, ((-54, 7), (-19, 7)), ((-6, -25), (-6, -54)), ((7, -19), (7, -54)),
            ((39, -6), (74, -6)), ((31, 7), (55, 7)), ((-12, 41), (-19, 67)),
            ((-36, 22), (-53, 28)), ((-26, 59), (-52, 64)), ((21, 44), (35, 44)),
            ((-55, -48), (-38, -56)), ((-47, -7), (-29, -7)), ((7, 32), (7, 69)))
    d.grove(('pine', PINE, 'pine', 'nature.tree-polypine-sparse-01'), SCREE, 58)
    d.person('quartermaster', 'Camp Quartermaster', 25, -14, 'guard',
             'We keep a reserve for each signal post. If one fire goes out, the other has to last all night.')
    d.person('belka', 'Belka', -20, -10, 'merchant',
             'The bread has to rise twice up here. Come in out of the wind while we wait.')
    d.person('gorven', 'Gorven', -22, -24, 'worker',
             'I can lash a pack frame together well enough for the descent. Get it seen to again when you reach the valley.')
    d.person('zadra', 'Zadra', 19, 8, 'worker',
             'There is a quiet path to the sanctuary past the camp. It keeps clear of the carts on the supply road.')


def _freightworks(d):
    d.crossroads('Freight road', 'Caravan return', (True, False))
    d.branch('Wheelwright lane', [(-37, 0), (-37, -48), (-19, -57), (0, -57)], True)
    d.place('Freightworks Basin', -12, -9, 'A tally desk separates the incoming wagons from the loaded tram lines.')
    d.place('Winding Yard', -38, -41, 'Repair crews keep two great winding wheels turning in the lee of the cliffs.')
    d.plaza(-31, -28, 29)
    d.plaza(32, 14, 28, 'dirt')
    d.houses(('hoist', -55, -37, 90, 1.72), ('hoist', -19, -38, -90, 1.56),
             ('watch', -64, -14, 21, 1.25), ('shelter', -21, -16, -2, 1.18),
             ('barn', 26, -42, -8, 1.43), ('hall', 52, -37, -11, 1.27),
             ('cabin', 16, -14, 12, 1.28), ('lodge', 67, -14, -32, 1.84),
             ('smith', -28, 27, 151, 1.13), ('cabin', -21, 49, 98, 1.51),
             ('lodge', -44, 45, 147, 1.73), ('cabin', -57, 18, 104, 1.53),
             ('shelter', 61, 25, -88, 1.35), ('barn', 26, 51, 177, 1.21))
    d.ledge(BASALT, -47, -68, 14, 1.72, 5.2)
    d.ledge(BASALT, -66, -47, 64, 1.24, 2.71)
    d.ledge('shelf', -21, -72, 29, 1.23, 1.83)
    for s in (-1, 1):
        x = -37+s*6
        for i in range(12):
            d.put('track', x, -43+3*i, 0, 1., sink=.14)
        for i in range(5):
            d.solid('orecart', x, -29+i*3.3, 0, 1.09)
        d.solid('derrick', -37+s*12, -9, -12*s, 1.49)
        d.put('coal', -37+s*4, -6, 5, 1.34)
        d.put('coal', -37+s*4, -43, 5, 1.26)
    d.desk(-14, -7, 11)
    d.solid('board', -9, -11, -16, 1.23)
    d.solid('bell', 9, -10, 23, 1.18)
    d.put('firewood', -10, -24, 87, 1.19)
    d.stores((-19, -8, 13, 'cargo'), (-55, -9, 6, 'timber'), (-52, -19, -14, 'timber'))
    # The covered scales, stock rows and wagons share the same loading aisles.
    for i in range(4):
        x = 25+8*i
        d.solid('coach' if i%3 else 'wagon', x, -12, 3*i, 1.18)
        d.put('hitch', x, -18, 90, 1.2)
        d.stores((x, -27, 177, 'grain' if i == 2 else 'cargo'))
        d.put('awning', x, -27, 182, 1.41)
        d.solid('graincart' if i%2 else 'marketcart', x, 10, 163+6*i, 1.14)
        d.stores((x, 21, -7, 'cargo'), (x, 26, 3, 'wine'), (x, 32, -11, 'grain'))
    d.trail([(0, -22), (56, -22), (56, 0), (56, 40), (0, 40)])
    d.walk('Warehouse court', [(0, -22), (56, -22), (56, 0)])
    d.solid('stonewell', 11, 21, -38, 1.19)
    d.solid('canvas', 11, 35, 66, 1.26)
    d.supper((12, 28, 76), (16, 28, 88), (-13, 25, 75))
    d.smithy(-25, 14, 192)
    d.solid('workbench', -35, 17, -23, 1.26)
    d.stores((-11, 36, 48, 'wine'), (-44, 25, -17, 'timber'), (-45, 14, 33, 'timber'))
    d.solid('wreck', -47, 18, 21, 1.17)
    d.solid('wagon', -58, 33, 77, 1.09)
    d.solid('handcart', -17, 10, 66)
    d.trail([(-40, 0), (-39, 34), (-10, 40), (0, 40)])
    for x in (-64, -51, -31, -19, 14, 33, 51, 69):
        d.put('lamp', x, 5, 0, 1.39)
        d.beds(x, 5, 6, SCREE)
    d.trees(('birch', 48, 51, 1.4), ('pine', 59, -52, 1.7), ('pine', -64, 45, 1.31),
            ('birch', -49, 53, 1.2), ('pine', -70, 12, 1.59))
    # Each tram terminates at its own gear house. The freight road is
    # carried through a pair of gateways instead of crossing the stock aisles.
    for s in (-1, 1):
        x = -37+s*6
        d.solid('dungeon-realms/SM_Prop_Dwarf_Cog_Box_02', x, -44, s*90, 1.57)
        d.solid(COGS, x, -37, 0, 1.31)
        d.put(GEARS, x, -33, 16, 1.18)
        d.solid(SMELTER, -38+s*15, -28, -s*84, 1.18)
        d.put('coal', -38+s*12, -27, 72, 1.42)
        for i in range(4):
            d.put('ore', x, -29+i*3.3, 107*i, 1.34,
                  level=d.r.ground(*d.xy(x, -29))+.72)
        d.arch('barbican', s*73, 0, s*90, 3.39)
        d.stores((s*65, 8, 87*s, 'cargo'), (s*70, 15, 30, 'timber'))
    d.arch('gate', 0, -30, 180, 1.28)
    d.r.paving([d.xy(0, -56), d.xy(0, 40)], 1.23)
    d.booth(-49, 32, 99, 'timberroof', 'tools')
    d.booth(-13, 13, 5, 'canopy', 'office')
    d.booth(-15, -52, 143, 'timberroof', 'office')
    d.booth(38, -55, -32, 'warshelter', 'mess')
    for x in (25, 41):
        d.put('warshelter', x, 25, 0, 1.69)
        d.put('awning', x+8, 32, 179, 1.28)
        d.solid('platform', x-4, 35, -32, 1.09)
    d.solid('dungeon-realms/SM_Env_Dwarf_Forge_Smelter_01', -61, 59, 144, 1.24)
    d.stalls((10, -44, 90, 'grain'), (12, -53, 73, 'produce'))
    d.fence((45, 46), (61, 43), 'timbers')
    d.fence((-51, 8), (-42, 8), 'rails')
    d.beacons('lamp', (-43, -43, 0), (-19, 17, 0), (19, 27, 0), (55, 14, 90))
    d.copse(('pine', PINE, 'birch'), SCREE, (-51, 8, 0, 1.62), (-13, 48, 4, 1.96),
            (-9, -26, -70, 1.47), (10, 9, 32, 1.46), (61, 38, 7, 1.6),
            (47, 60, 28, 1.59), (60, -9, -53, 1.66), (11, -67, -36, 1.63),
            (-65, 30, -21, 1.68), (-56, -54, -18, 1.76))
    d.verge(SCREE, ((-58, -22), (-58, -46)), ((-52, 40), (-15, 41)), ((-47, -8), (-52, -23)),
            ((-11, 28), (-10, 67)), ((-6, -29), (-7, -64)), ((8, 39), (8, 65)),
            ((62, -30), (60, -11)), ((-54, 6), (-18, 6)), ((23, 36), (52, 37)))
    d.person('tally', 'Freight Clerk', -11, -6, 'worker',
             'One copy with the wagon, one with the wheel crew and one here. We learned that after the first ledger went missing.')
    d.person('brake', 'Winding Master', -40, -37, 'worker',
             'Hear the bell? It carries over the wheels on a good day. On a bad one we send a runner.')
    d.person('axle', 'Wheelwright', -37, 15, 'merchant',
             'You can tell who came down the steep road by the colour of the grease on their axles.')
    d.person('drover', 'Caravan Drover', 17, 24, 'worker',
             'Take the return lane on your way out. The loaded wagons swing wide at the yard.')
    public_works(d)
    d.grove(('pine', PINE, 'birch', 'pine'), SCREE, 53)


def _chainworks(d):
    d.crossroads('Scar traverse', 'Works approach', (False, True))
    d.branch('Extraction lane', [(0, 36), (-26, 36), (-43, 26), (-43, 0)])
    d.place('Chainworks Scar', 10, -12, 'A broken line of tramways leads into the damaged mainland works.')
    d.place('Recovery Yard', -26, 36, 'Field kitchens, shelter and a roll of the missing face the road out of the works.')
    # The ruined works are a scene of forced labour. The approach remains
    # in the open world. No active machinery or campaign outcome is implied.
    d.arch('cliffarch', 0, -54, 180, 1.77)
    for s in (-1, 1):
        d.ledge(BASALT, s*27, -63, 26*s, 1.83, 3.65)
        d.ledge('crag', s*14, -68, -13*s, 2.13, 2.35)
        d.ledge(BASALT, s*49, -52, -56*s, 1.64, 3.84)
        d.ledge(GRANITE, s*69, -36, s*47, 1.46)
        d.solid('gap' if s < 0 else 'ruin', s*11, -32, s*16, 1.65, sink=1.)
        d.solid('derrick', s*26, -36, s*21, 1.63)
        d.arch('portal', s*34, -51, 0, 1.58)
        d.solid('collapse', s*34, -52, 0, 1.52)
        for i in range(12):
            d.put('track', s*34, -46+3*i, 0, 1., sink=.14)
        d.solid('orecart', s*34, -30, 0, 1.19)
        d.put('scree', s*34, -25, s*31, 1.12, sink=.44)
        for i in range(7):
            d.put('rubble', s*(16+i*4), -42+i*2, i*74, .89+i*.09, sink=.16)
    d.houses(('hoist', 51, -23, -93, 1.71), ('hoist', -49, -24, 91, 1.55))
    d.solid('smashcart', -23, -10, 62, 1.31)
    d.put('rubble', -27, -8, 25, 1.26, sink=.11)
    d.solid('flood', 18, -11, 23, 1.32)
    d.solid('ruin', 31, -17, 57, 1.13, sink=1.8)
    d.solid('forgepit', 13, -21, 16, 1.34)
    for x, z in [(-19, -26), (17, -31), (-46, -9), (42, -8), (54, -9)]:
        d.put('coal', x, z, 0, 1.57)
        d.beds(x, z, 14, SCREE, 3.17)
    d.plaza(24, -28, 26)
    d.plaza(-31, -23, 29)
    # Deliberately broken west wall and a clear exit around the aid tents.
    d.houses(('platform', -60, 19, -22, 1.43), ('lodge', -63, 41, 102, 1.69),
             ('cabin', -22, 58, 148, 1.3), ('watch', 31, 49, 34, 1.39))
    d.fence((-59, 24), (-59, 32), 'timbers')
    d.fence((-49, 56), (-38, 62), 'timbers')
    d.fence((-54, 38), (-54, 49), 'timbers')
    d.solid(CAMPAIGN, -28, 18, -8, 1.17)
    d.solid('warshelter', -29, 46, 171, 1.31)
    d.desk(-32, 29, -22)
    d.put('workbench', -22, 27, -6, 1.16)
    d.solid('board', -12, 30, 21, 1.21)
    d.solid('stonewell', -15, 14, 6, 1.08)
    d.supper((-17, 42, -14), (-13, 41, 10), (-23, 40, 17))
    d.put('cookpot', -12, 48, 10, 1.18)
    d.stores((-9, 44, 86, 'produce'), (-44, 43, -12, 'grain'), (-47, 37, 34, 'wine'),
             (-51, 22, 78, 'timber'), (-29, 7, 17, 'cargo'))
    d.solid('coach', -53, 10, 91, 1.2)
    for i in range(4):
        d.solid('tent', 14+6*i, 16+i*3, -21, 1.69)
        d.put('bucket', 12+6*i, 18+i*3, 30)
    d.trail([(12, 0), (8, 21), (34, 38), (59, 29)])
    d.ledge('shelf', 54, 23, 0, 1.1, 2.41)
    d.solid('abbeycorner', 36, 10, -23, 1.45)
    d.solid('abbeywall', 44, 13, -53, 1.3)
    # Severed drives and trapped ore trains face the relief entrance.
    # The warm side of the traverse holds the infirmary and spare bedding.
    for s in (-1, 1):
        d.solid(SMELTER, 18*s, -44, -s*18, 1.68)
        d.solid('dungeon-realms/SM_Prop_Dwarf_Cog_Box_02', s*17, -13, 65*s, 1.33)
        for i in range(4):
            x, z = s*(27+i*4), -21+3*(i%2)
            d.put(GEARS, x, z, i*69, .87+i*.09)
            d.beds(x, z, 8, SCREE, 2.1)
        d.solid('abbeycolumn', s*7, -37, s*18, 1.81)
        d.ledge(QUARTZ, s*23, -55, 32*s, 1.57, 1.33)
    d.arch('barbican', 0, -24, 180, 2.64)
    d.booth(-67, 8, 2, 'timberroof', 'office')
    d.booth(24, 43, -97, 'silk', 'care')
    d.booth(-45, 49, 124, 'warshelter', 'mess')
    d.solid(CAMPAIGN, 47, 43, -125, 1.34)
    for i in range(4):
        d.solid(BED, 35+i*3, 32, 180, .96)
        d.put('bucket', 35+i*3, 34, i*37)
        d.put('lantern', 34+i*3, 31, 21)
    d.put('warshelter', 37, 32, 180, 1.33)
    d.put('silk', 45, 32, 180, 1.19)
    d.trail([(0, 54), (27, 54), (42, 54), (57, 45)])
    d.stores((18, 50, 51, 'wine'), (33, 56, -7, 'cargo'), (52, 54, -5, 'timber'))
    d.fence((14, 56), (31, 62), 'rails')
    d.beacons('lamp', (-7, 18, 90), (-38, 33, 0), (-23, 34, 0),
              (9, 29, -90), (26, 36, 17), (48, 34, -32), (13, 51, 39))
    d.copse((DEAD, 'nature.tree-pine-dead-01', 'pine'), SCREE,
            (-65, -16, 46, 1.32), (15, -7, 10, 1.21), (-20, -17, 76, 1.43),
            (67, -18, 76, 1.22), (-49, 14, -42, 1.06), (9, 42, -78, 1.27))
    d.copse(('pine', 'birch', 'lime'), HEATH, (-9, 55, -15, 1.69),
            (-53, 55, 28, 1.62), (61, 45, 56, 1.45), (26, 9, -3, 1.5))
    d.verge(SCREE, ((8, -26), (19, -27)), ((-8, -17), (-7, -40)), ((26, -7), (68, -6)),
            ((-60, -6), (-27, -7)), ((38, 17), (60, 19)), ((54, 28), (66, 36)),
            ((-70, 11), (-70, 33)), ((-9, 44), (-11, 63)))
    d.person('roll', 'Roll Keeper', -28, 30, 'worker',
             'We keep a line open for every missing worker. Bring me a name even if you only heard it once.')
    d.person('aid', 'Relief Cook', -16, 46, 'merchant',
             'The small pot is for people who have gone a long while without a meal. Leave it by the shelter.')
    d.person('spotter', 'Scar Lookout', 8, -16, 'guard',
             'Watch for loose stones under the arch. When the cliff shifts the whole yard hears it.')
    d.person('shelter', 'Tent Steward', 16, 22, 'worker',
             'There is room here for families. The west lane leads to the kitchen and the roll of names.')
    public_works(d)
    d.grove((DEAD, 'pine', 'nature.tree-pine-dead-01', 'birch'), SCREE, 67, .67)


def _passage(d):
    d.crossroads('Ridge cut', 'Upland patrol path')
    d.branch('Surveyor bend', [(22, 0), (22, -21), (35, -33), (50, -33), (64, -19), (64, 0)], True)
    d.place('High survey camp', 18, -12, 'Travellers wait at the low tents while surveyors inspect the ridge.')
    d.place('Old observation court', 42, -33, 'The cairns around the sheltered court record the height of the winter drifts.')
    d.plaza(42, -33, 16)
    # The restricted Passage is off the public track. Only the outer
    # survey court and its weathered, closed galleries are accessible here.
    for i, (x, z, yaw) in enumerate([(16, -38, 57), (26, -53, 25), (44, -56, 0),
                                       (61, -48, -46), (73, -31, -77)]):
        d.ledge(BASALT, x, z, yaw, 1.11+(i%3)*.33, 2.14)
        d.ledge('crag', x+3, z-6, yaw+69, 1.21+i*.11, 2.13)
    d.solid('collapse', 43, -49, 0, 1.84)
    d.arch('portal', 43, -47, 0, 1.85)
    d.put('scree', 44, -44, 48, 1.74, sink=.51)
    d.put('scree', 40, -44, 127, 1.41, sink=.4)
    d.solid('ruin', 33, -42, 7, 1.12)
    d.solid('abbeycorner', 56, -38, -13, 1.4, sink=.26)
    d.solid('abbeywall', 61, -32, -52, 1.28)
    for x, z, turn in [(20, -29, -12), (30, -17, 53), (54, -20, 21), (62, -27, -75),
                       (38, -24, 151), (18, 12, 71), (-26, 15, -48), (-36, 46, 44)]:
        y = d.solid('boulder', x, z, turn, .61, sink=.67)
        y = d.put('rock', x, z, turn+97, .54, level=y-.33)
        d.put('nature.rock-rounded-01', x, z, turn+13, .66, level=y-.15)
        d.beds(x, z, 10, HEATH)
    d.put('ward', 38, -39, 0, 1.09)
    d.put('ward', 49, -39, 0, 1.09)
    d.desk(47, -26, 181)
    d.solid('timberroof', 45, -21, 188, 1.37)
    d.solid('warshelter', 11, -17, 27, 1.23)
    d.solid('board', 11, -9, -19, 1.23)
    d.desk(15, -13, 24)
    d.stores((33, -8, 0, 'grain'), (45, -12, 12, 'cargo'), (54, -9, 6, 'timber'),
             (-13, -7, 11, 'wine'), (-25, -11, -13, 'produce'))
    d.houses(('platform', 71, -9, -18, 1.38), ('cabin', -19, -22, 32, 1.57),
             ('lodge', -39, -19, 17, 1.74), ('watch', -19, -52, 6, 1.23),
             ('cabin', -59, -32, 51, 1.22), ('lodge', -29, 27, 78, 1.59))
    d.fence((-11, -32), (-39, -32), 'rails')
    d.fence((-48, -27), (-48, -16), 'rails')
    d.trail([(-52, 0), (-52, -36), (-22, -41), (0, -41)])
    d.solid('stonewell', -31, -16, 8, 1.02)
    d.solid('wagon', -37, -8, 84, 1.05)
    d.supper((-17, -11, 13), (-20, -12, 24))
    d.put('cookpot', -26, -16, 11, 1.29)
    d.solid('canvas', -11, 14, 127, 1.11)
    d.solid('warshelter', 32, 24, 197, 1.3)
    for i in range(4):
        d.solid('tent', 25+i*6, 11, 192-i*9, 1.34)
        d.beds(25+i*6, 13, 6, HEATH)
    d.stores((22, 23, -33, 'timber'), (37, 19, -11, 'cargo'), (-26, 17, 33, 'grain'))
    d.put('firepit', 29, 18, 0, 1.28)
    d.ledge(GRANITE, 20, 44, 31, 1.47)
    d.ledge('shelf', 45, 46, -11, 1.21)
    d.ledge(GRANITE, -48, 24, 84, 1.63)
    d.trees(('pine', -12, 32, 1.17), (PINE, 56, 17, 1.44), ('pine', -44, -42, 1.11),
            ('pine', 43, 34, 1.48), ('pine', 58, 23, 1.41), ('pine', -18, -38, 1.37))
    # A wooded spine cuts across the plateau behind the sleeping camp.
    # The windbreak stops at the arch, leaving the public route in sight.
    d.arch('dragons', 0, 37, 0, 2.39)
    d.arch('portal', -52, -15, 180, 2.16)
    for s in (-1, 1):
        d.ledge('crag', s*13, 49, 21*s, 1.58, 2.)
        d.marker(s*9, 30, -s*36, 1.68)
        d.solid('platform', s*11, -52, -s*38, 1.36)
        d.fence((s*12, -55), (s*20, -58), 'timbers')
    d.houses(('lodge', -42, 43, 127, 1.87), ('cabin', 32, 52, -121, 1.68),
             ('watch', 64, 37, -16, 1.51), ('lodge', -39, -54, 43, 1.89))
    d.booth(-52, 10, 31, 'timberroof', 'mess')
    d.booth(-19, 18, 170, 'silk', 'care')
    d.booth(45, 24, -148, 'timberroof', 'tools')
    d.booth(-26, -47, 25, 'warshelter', 'office')
    d.solid('stonewell', -18, 40, 114, 1.17)
    d.stores((-34, 37, 63, 'timber'), (-56, 19, 119, 'cargo'), (-51, -46, 19, 'grain'),
             (53, 30, 19, 'wine'), (28, 37, 191, 'timber'), (46, -7, 12, 'wine'))
    d.trail([(0, 47), (-7, 35), (-25, 38), (-54, 32), (-62, 11), (-62, 0)])
    d.solid(SUN, 38, -28, 133, 1.42)
    d.solid(OBELISK, 29, -37, -12, 1.96)
    d.solid(OBELISK, 53, -40, 11, 1.53)
    d.beacons('lamp', (8, -27, -90), (29, -30, 29), (48, -36, 0),
              (17, 20, 96), (-8, -18, 90), (-28, 34, 10), (-56, 7, 21))
    d.copse((SNOW, FIR, 'pine'), WINTER, (8, 11, -27, 1.7), (15, 26, 11, 1.69),
            (26, 34, 184, 1.45), (53, 9, -15, 1.77), (65, 46, -21, 1.83),
            (-10, 22, 69, 1.5), (-37, 10, -11, 1.72), (-23, 52, 56, 1.96),
            (-56, 47, 23, 1.54), (-64, 13, 91, 1.79), (-47, -8, 24, 1.86),
            (-8, -32, 83, 1.59), (-29, -26, -13, 1.37), (9, -37, 84, 1.69),
            (29, -9, 19, 1.52), (-62, -43, 16, 2.1), (18, -62, 17, 1.69))
    d.verge(WINTER, ((-6, -30), (-6, -62)), ((-13, 37), (-43, 32)), ((-42, 8), (-39, 34)),
            ((-51, -8), (-62, -37)), ((-24, -30), (-40, -29)), ((-10, 36), (-19, 68)),
            ((28, 28), (59, 24)), ((23, 55), (55, 48)), ((32, 7), (60, 7)),
            ((28, -44), (40, -47)), ((47, -42), (54, -48)), ((56, -17), (58, -25)))
    d.person('surveyor', 'Ridge Surveyor', 45, -29, 'worker',
             'Last winter we lost sight of three whole cairns. We mark the drift depth before the thaw.')
    d.person('registrar', 'Expedition Clerk', 15, -10, 'worker',
             'Leave your route with me. A place on the survey list only covers the outer ridge.')
    d.person('guide', 'Upland Guide', -17, -8, 'merchant',
             'I carry two pairs of gloves. The second pair usually goes to someone who thought one was enough.')
    d.person('warden', 'Ridge Warden', -9, 9, 'guard',
             'The road stays in the open. Leave the closed workings to the survey teams.')
    public_works(d)
    d.grove((PINE, 'pine', 'pine', 'nature.tree-polypine-sparse-01'), HEATH, 88, .57)


def _delegation(d):
    d.crossroads('Dispatch road', 'Coastway', (True, False))
    d.branch('Witness walk', [(0, 28), (22, 28), (39, 40), (57, 31), (57, 0)], True)
    d.place('Delegation Reach', -11, -9, 'Separate desks hold copies of the accounts brought to the coast.')
    d.place('Empty court', 39, 40, 'Two ranks of empty benches remain within the ruined walls of the meeting place.')
    d.plaza(39, 40, 22, 'sand')
    d.plaza(-21, -19, 21, 'sand')
    # Keep ownership open. Neither side flies a standard over the court.
    for x, z, yaw, scale in [(15, 15, 0, 1.31), (36, 13, 96, 1.49),
                              (68, 25, -29, 1.39), (53, 55, -78, 1.17),
                              (23, 54, 175, 1.38), (12, 39, 62, 1.21)]:
        d.solid('abbeycorner', x, z, yaw, scale, sink=.29)
        d.beds(x, z, 18, FLOWERS, 4.)
        d.put('rubble', x+1.67, z+.7, yaw+13, 1.31)
    for x, z, yaw in [(24, 13, 21), (44, 13, -18), (68, 35, 71),
                       (35, 56, 11), (45, 57, -12), (15, 46, 54)]:
        d.solid('abbeywall', x, z, yaw, 1.62, sink=.2)
    d.solid('gap', 20, 66, 41, 1.46)
    d.solid('ruin', 64, 47, 15, 1.71)
    d.solid('fallenstatue', 45, 48, 84, 1.88)
    d.solid('plinth', 39, 50, 0, 1.29)
    d.put('rosette', 39, 40, 0, 1.17, sink=.25)
    for side in (-1, 1):
        for i in range(4):
            x, z = 39+8*side, 19+3*i
            d.put('seat', x, z, 90, 1.33)
            d.beds(x+side*2, z, 4, FLOWERS, 1.4)
        d.solid('abbeycolumn', 39+side*12, 21, side*34, 1.52)
        d.solid('abbeycolumn', 39+side*12, 26, side*21, 1.14)
    d.solid('table', 39, 22, 0, 1.39)
    d.solid('table', 39, 28, 0, 1.39)
    d.put('lantern', 39, 25, 30, 1.21)
    d.desk(20, 22, -22)
    d.trail([(39, 40), (39, 32)])
    # Two protected reading rooms and a shared, unclaimed fire.
    for i, x in enumerate((-15, -40)):
        turn = 10 if i else -10
        d.solid('silk' if i else 'canopy', x, -21, turn, 1.47)
        d.desk(x, -15, turn)
        d.stores((x-5, -16, turn, 'cargo'), (x+6, -20, turn, 'wine'))
        d.solid('coach', x-4, -8, 77+turn, 1.11)
        d.r.planter(*d.xy(x+3, -14))
    d.solid('firepit', -28, -14, 0, 1.38)
    d.supper((-29, -21, 0), (-27, -27, -16), (-34, -26, 48))
    d.solid(CAMPAIGN, -29, -43, 11, 1.23)
    d.trail([(-54, 0), (-54, -24), (-39, -32), (-9, -32), (0, -32)])
    d.houses(('cabin', 22, -14, -24, 1.42), ('lodge', 42, -27, -51, 1.66),
             ('cabin', -25, 21, 128, 1.33), ('lodge', -46, 25, 78, 1.91),
             ('cabin', -46, 46, 114, 1.27), ('lodge', -12, 43, 154, 1.72))
    d.solid('well', -35, 16, 15, 1.28)
    d.solid('hitch', -15, 11, 90, 1.19)
    d.stalls((-29, 9, 174, 'produce'), (-44, 9, 189, 'grain'))
    d.solid('wagon', 36, -10, 93, 1.06)
    d.solid('board', 9, -12, 36, 1.13)
    d.stores((31, -19, 12, 'wine'), (24, -7, 11, 'cargo'), (-39, 36, -7, 'timber'))
    d.r.field(*d.xy(-29, 47), 3, 4, -12, ('plum', 'apple'))
    d.trees(('beech', 52, -15, 1.12), ('chestnut', -13, 27, 1.38),
            ('oak', -53, -44, 1.22), ('lime', -59, 21, 1.47), ('birch', 12, 53, 1.42),
            ('apricot', 62, 18, 1.19), ('plum', 52, 15, 1.41))
    # Two opposing ranks, with no crest or claim of ownership. The ruined
    # arcade casts a long shadow across the empty seats at the far end.
    for s in (-1, 1):
        x = 39+s*12
        d.solid('ruinarch', x, 16, 12*s, 1.41, sink=.69)
        for i in range(3):
            x, z = 39+s*(8+i*4), 43-i
            d.solid('abbeycolumn', x, z, 19*i, 2.2-i*.52, sink=.43)
            d.put('lantern', x-s, z, 17, 1.24)
            d.beds(x, z, 9, ('lily', 'rose', 'violet'), 1.2)
    d.arch('sunarch', 0, -23, 180, 1.63)
    d.booth(15, -29, 46, 'silk', 'office')
    d.booth(28, -35, 23, 'canopy', 'office')
    d.solid('bell', 33, -30, 6, 1.31)
    d.solid(SUN, 23, -26, -41, 1.67)
    d.desk(9, -9, 60)
    d.trail([(0, -32), (18, -23), (36, -17), (44, 0)])
    d.supper((-33, 28, -21), (-19, 36, 29))
    d.stores((-59, -15, 0, 'cargo'), (-32, 33, 15, 'produce'))
    d.beacons('lamp', (10, -24, -72), (-26, -10, -9), (-8, 12, 90),
              (13, 26, 29), (35, 44, 14), (52, 40, -14))
    d.copse(('birch', 'lime', 'cherry'), FLOWERS, (-7, -42, -12, 1.71),
            (36, -46, 172, 1.85), (-57, 7, -56, 1.97), (7, 45, 82, 1.58),
            (24, 64, -12, 1.65), (67, 11, 170, 1.54), (9, 8, 7, 1.71))
    d.verge(FLOWERS, ((-48, 32), (-26, 36)), ((-7, -18), (-8, -40)),
            ((13, 9), (47, 8)), ((29, 49), (52, 52)), ((25, -22), (47, -17)))
    d.person('copy', 'Dispatch Copyist', -13, -12, 'worker',
             'We copy each account before comparing them. Otherwise a phrase from one has a habit of creeping into the other.')
    d.person('reader', 'Independent Reader', -38, -12, 'noble',
             'There are two different spellings of the same name here. I would like to ask the person who signed it.')
    d.person('keeper', 'Court Keeper', 20, 25, 'worker',
             'People leave flowers where they think a relative sat. I leave the benches where I found them.')
    d.person('post', 'Road Courier', 12, -9, 'merchant',
             'I take the coast road while the light lasts. Anything that travels tonight goes in the sealed bag.')
    public_works(d)
    # The outer seats of the green reach beyond the first garden ring.
    # Keep mature trunks on the rim, clear of the approach behind the bell.
    d.grove(('birch', 'lime', 'chestnut', 'plum'), FLOWERS, 52, .81)


def _anchor_marches(d):
    d.crossroads('Convoy trace', 'Frontier road', (False, True))
    d.branch('Relay circuit', [(0, -39), (-18, -39), (-25, -23), (-42, -19), (-60, -25), (-60, 0)], True)
    d.place('March outpost', 13, -19, 'The east garrison keeps the convoy gate apart from the civilian lane.')
    d.place('Relay watch', -39, -20, 'Survey stations surround a buried site traced by a broad circle of standing stones.')
    d.plaza(-41, -40, 28)
    # Measurements are made at the surface. The buried Anchor and its
    # eventual investigation remain separate campaign work.
    for i in range(12):
        yaw = 30*i
        x, z = shift(-41, -40, yaw, 0, 13)
        d.marker(x, z, yaw, 1.92 if i%3 == 0 else 1.16)
        if i%3 == 0:
            d.put('ward', *shift(-41, -40, yaw, -3, 16), yaw, 1.26)
        d.put('setts', *shift(-41, -40, yaw, 0, 9), yaw, 1.22, sink=.31)
    d.put('rosette', -41, -40, 0, 1.44, sink=.32)
    d.solid('rune', -41, -40, 0, 2.77, sink=.65)
    d.desk(-31, -18, 173)
    d.solid('warshelter', -33, -13, 181, 1.24)
    d.solid('abbeycorner', -20, -57, 12, 1.72)
    d.solid('gap', -66, -44, 32, 1.59)
    d.solid('ruin', -44, -68, 18, 1.37)
    instruments = [(-41, -19), (-37.6, -27), (-38, -31), (-32, -40), (-35, -46)]
    d.trail(instruments, True)
    d.walk('Relay instruments', instruments)
    d.ledge('shelf', -75, -25, 44, .86, 3.13)
    d.ledge(GRANITE, -26, -70, 19, 1.44)
    # A compact palisade faces the convoy road. The west end is open.
    d.arch('gate', 62, 0, 90, 1.49)
    for s in (-1, 1):
        d.fence((62, s*11), (62, s*45), 'timbers', 1.29)
        d.fence((62, s*45), (14, s*45), 'timbers', 1.29)
        d.fence((14, s*45), (7, s*35), 'timbers', 1.29)
        d.houses(('watch', 62, s*44, 44*s, 1.29), ('platform', 14, s*44, -42*s, 1.63))
        d.solid('platform', 62, s*14, s*19, 1.26)
        d.put(FLAG, 54, s*10, s*134, 1.13)
        d.put('coal', 57, s*6, 0, 1.5)
        d.put('coal', 66, s*6, 0, 1.5)
        d.stores((54, s*22, 64, 'timber'), (51, s*32, 16, 'cargo'))
    d.houses(('barn', 34, 32, 173, 1.28), ('lodge', 13, 19, 122, 1.48),
             ('cabin', 40, -31, -16, 1.33), ('lodge', 23, -30, 21, 1.91))
    d.solid(COUNCIL, 22, -16, -9, 1.21)
    d.solid('board', 13, -10, 11, 1.21)
    d.desk(32, -15, -13)
    d.solid('coach', 43, -10, 98, 1.17)
    d.solid('coach', 42, 11, 104, 1.11)
    d.solid('wagon', 29, 13, 83, 1.07)
    d.trail([(0, 7), (18, 7), (21, 20), (50, 20), (50, 0)])
    d.stores((32, 20, 5, 'grain'), (39, 20, 8, 'cargo'), (52, -13, 11, 'grain'))
    # Westbound families can use the shelter lane without passing the stockade.
    d.houses(('cabin', -52, 47, 104, 1.41), ('lodge', -28, 49, 166, 1.7),
             ('shelter', -47, 17, 137, 1.19))
    d.solid(CAMPAIGN, -22, 17, 32, 1.12)
    d.solid('stonewell', -38, 24, 12, 1.14)
    d.supper((-37, 18, 61), (-36, 12, 98), (-12, 37, 20))
    d.put('cookpot', -38, 30, 17, 1.15)
    d.desk(-22, 27, 19)
    d.stores((-41, 9, -11, 'grain'), (-30, 28, 3, 'produce'), (-54, 28, 38, 'wine'))
    d.trail([(0, 33), (-35, 36), (-60, 31), (-60, 0)])
    d.walk('Civilian lane', [(0, 33), (-35, 36), (-60, 31), (-60, 0)])
    d.r.field(*d.xy(-23, 68), 5, 3, -4, ('plum', 'apple'))
    d.trees(('birch', -66, 21, 1.67), ('beech', -42, 58, 1.13),
            ('birch', 29, 52, 1.31), ('oak', 62, -56, 1.23), ('lime', -9, 54, 1.52))
    # The families' shelter court faces away from the convoy marshal.
    # A short practice range and instrument stands stay inside the palisade.
    d.booth(-45, 43, -161, 'canopy', 'care')
    d.booth(42, -20, -51, 'warshelter', 'office')
    d.booth(13, 32, 77, 'timberroof', 'tools')
    d.solid(ARMOURY, 49, -21, -96, 1.28)
    for i in range(3):
        d.solid('kingdom/SM_Prop_Dummy_Archery_01', 28+i*8, -40, 8-i*4, 1.38)
        d.put('straw', 28+i*8, -39, 5*i, 1.29)
        d.solid('tent', -10-i*5, 25, -164, 1.53)
        d.put('firewood', -11-i*5, 28, 11*i, .88)
    d.arch('barbican', 21, 0, 90, 2.64)
    d.beacons('lamp', (-45, 31, 9), (-9, 12, 127), (13, -8, 29),
              (28, 9, -34), (46, -18, 87), (-25, -32, 29))
    d.marker(-14, -14, 37, 1.61)
    d.solid(SUN, -18, -9, 17, 1.39)
    d.solid('spire', -61, -61, 45, 2.31)
    for x, z in ((-28, -59), (-57, -39), (-22, -44)):
        d.ledge(QUARTZ, x, z, 16, .86, 1.41)
    d.copse(('birch', 'pine', 'lime'), HEATH, (-54, -9, -8, 1.71),
            (-10, -57, -26, 1.74), (-13, 46, -16, 1.81), (-56, 8, -48, 1.45),
            (31, 56, 88, 1.69), (72, -19, 99, 1.54), (7, -23, -81, 1.53))
    d.verge(HEATH, ((-48, 28), (-28, 31)), ((-8, -18), (-8, -32)),
            ((-60, 42), (-59, 57)), ((21, 50), (44, 49)), ((55, -36), (56, -25)))
    d.person('recorder', 'Relay Observer', -36, -17, 'worker',
             'I take the first reading alone. My partner writes down the second before we compare them.')
    d.person('convoy', 'Convoy Marshal', 31, -11, 'guard',
             'We use the timber gate for freight. The open lane to the west stays clear for families.')
    d.person('hay', 'Stable Keeper', 24, 21, 'merchant',
             'Split the load between two carts if you can. The last slope takes more out of a team than it looks.')
    d.person('steward', 'Shelter Steward', -19, 29, 'worker',
             'Take the west lane past the well. Our runners check the road before each group leaves.')
    public_works(d)
    d.grove(('birch', 'pine', 'beech', 'lime'), HEATH, 69)


def _field_station(d):
    d.crossroads('Screening trail', 'Forest approach')
    d.branch('Lantern round', [(-29, 0), (-29, -24), (-15, -34), (0, -34),
                               (20, -34), (36, -22), (36, 0)])
    d.place('Guardian Field Station', -6, -11, 'Two teams compare field notes beneath a canopy screened from the road.')
    d.place('Lantern glade', 20, -31, 'A ring of lights marks the last stop on a sheltered training circuit.')
    # The forest conceals a practical, temporary station. No open gate,
    # permanent fortress or claim to the distant Lantern Redoubt.
    d.plaza(-11, -16, 15, 'dirt')
    d.solid(CAMPAIGN, -13.5, -20, -8, 1.21)
    d.solid('canopy', 12, -18, 23, 1.31)
    d.solid('silk', 25, -19, -12, 1.39)
    d.desk(-17, -10, -12)
    d.desk(15, -11, 21)
    d.solid('board', -22, -9, 35, 1.14)
    d.solid('warshelter', -41, -21, 41, 1.26)
    d.solid(COUNCIL, -35, -14, 29, 1.08)
    d.stores((-45, -13, 41, 'cargo'), (24, -10, 18, 'wine'), (46, -11, 14, 'timber'),
             (-16, -30, 31, 'grain'), (13, -25, 21, 'produce'))
    for i, (x, z) in enumerate([(-34, -9), (-31, -26), (-14, -38), (11, -38),
                                 (23, -37), (34, -29), (41, -19), (41, -7)]):
        d.put('ward', x, z, 47*i, 1.27)
        d.beds(x, z, 12, FOREST, 2.4)
    d.trees(('glow', 24, -48, 1.71), ('beech', -23, -47, 1.49), ('silver', -44, -41, 1.66),
            ('silver', 46, -37, 1.42), ('oak', -46, 14, 1.39), ('chestnut', 57, 11, 1.39))
    for x, z, yaw in [(11, -51, 24), (36, -53, -18), (51, -28, 18), (-34, -52, -65)]:
        d.put(MOSS, x, z, yaw, 1.31, sink=.36)
        d.put('abbeycolumn', x, z, yaw, 1.27, sink=1.12, solid=True)
        d.beds(x, z, 14, FOREST, 3.11)
    d.solid('gazebo', 17, -44, 21, 1.19)
    d.put('seat', 23, -41, -27, 1.42)
    d.put('seat', 29, -38, -39, 1.41)
    d.houses(('platform', 59, -13, 47, 1.67), ('platform', -58, -15, -39, 1.41),
             ('cabin', -18, 32, 126, 1.27), ('lodge', -39, 36, 132, 1.56))
    d.solid('hayshed', -23, 14, 157, 1.31)
    d.solid('stonewell', -12, 14, 46, 1.09)
    d.solid('handcart', -34, 12, -81, 1.1)
    d.stores((-23, 14, -32, 'timber'), (-30, 18, -41, 'grain'), (-38, 23, 21, 'cargo'))
    d.solid('timberroof', 18, 34, 171, 1.45)
    d.solid('firepit', 17, 21, 19, 1.12)
    d.put('cookpot', 18, 20, -38, 1.23)
    d.supper((25, 16, 73), (25, 22, 81), (23, 28, 120), (12, 26, 102))
    for i in range(6):
        x, z = shift(24, 22, 48+i*24, 0, 18)
        d.solid('tent', x, z, 228+i*24, 1.52)
        d.put('lantern', x-2, z-1, 118)
        d.beds(x, z, 8, HEATH)
    d.trail([(0, 13), (11, 14), (29, 8), (50, 14), (55, 25)])
    d.trail([(0, 43), (-22, 46), (-47, 32), (-53, 0)])
    d.ledge('shelf', -60, 42, 17, 1.09, 3.48)
    d.ledge('elven/SM_Env_Rock_Cliff_04', 48, 39, -27, 1.23, 3.41)
    # The temporary station is screened by successive curtains of woodland
    # and marked with lanterns. Work and accommodation stay under canvas.
    d.booth(-40, -36, 119, 'canopy', 'office')
    d.booth(-19, 22, 144, 'silk', 'care')
    d.booth(49, -20, -49, 'canopy', 'tools')
    d.booth(18, 52, -176, 'silk', 'mess')
    d.put('warshelter', 25, 22, 84, 1.71)
    d.solid('kingdom/SM_Prop_Clothes_Rack_01_Preset_01', -27, 27, 121, 1.12)
    d.solid(ARMOURY, -46, -28, 99, 1.14)
    d.solid(SUN, 19, -39, -11, 1.61)
    d.put('rosette', 20, -32, 7, 1.07, sink=.27)
    d.stores((-48, -23, 6, 'cargo'), (-22, 51, -37, 'timber'), (31, 46, -31, 'produce'),
             (-48, 27, -45, 'wine'), (-10, 39, 15, 'grain'))
    for x, z, turn in ((-13, -48, 12), (45, -29, -13), (-41, 56, 34),
                       (18, 42, 14), (-32, -35, -18), (44, 22, 38)):
        d.put(PARASOL, x, z, turn, 1.42, sink=.53)
        d.put(MOSS, x, z, turn+32, 1.81, sink=.46)
        d.beds(x, z, 22, FOREST, 3.64)
    d.beacons(FOREST_LAMP, (-27, -19, 0), (-17, -32, 39), (8, -37, 0), (32, -30, 63),
              (39, -13, 17), (9, 21, 0), (-27, 35, 18), (-5, 9, 79))
    d.copse(('silver', 'birch', 'lime'), FOREST, (-7, -18, -88, 1.21),
            (-24, -25, -105, 1.46), (7, -23, 83, 1.27), (31, -13, 87, 1.31),
            (47, 9, 161, 1.41), (-28, 8, 180, 1.31), (-7, 27, 95, 1.25),
            (8, 36, -78, 1.39), (29, 52, 76, 1.38), (-36, -48, 39, 1.12))
    d.copse(('glow', 'birch', 'cherry'), FOREST, (13, -51, 48, 1.28),
            (57, -27, 14, 1.17), (7, 9, 31, 1.06), (-44, 26, -61, 1.32),
            (-26, 57, 19, 1.34), (-12, -42, 172, 1.21))
    d.verge(FOREST, ((-24, -39), (-7, -41)), ((15, -40), (37, -31)),
            ((-32, -22), (-34, -7)), ((7, 22), (7, 49)), ((15, 44), (41, 36)),
            ((-52, 17), (-45, 29)), ((-53, 8), (-26, 6)), ((6, -30), (6, -16)),
            ((-12, 47), (-29, 49)), ((46, -17), (56, -21)))
    d.person('scribe', 'Station Scribe', -14, -8, 'worker',
             'I send a second copy with a different runner. Rain can take a whole season of notes in a morning.')
    d.person('observer', 'Field Instructor', 18, -12, 'noble',
             'Start your round at the western post. After dark, look for the next light before you leave the last one.')
    d.person('scout', 'Trail Scout', 33, -20, 'guard',
             'The trees hide the road from the glade. Listen for wheels before you step out of the brush.')
    d.person('kitchen', 'Station Cook', 20, 24, 'merchant',
             'There is broth for both watches. Leave the ladle where the late shift can find it.')
    public_works(d)
    d.grove(('oak', 'chestnut', 'birch', 'pine', 'beech', 'silver'), FOREST, 101, .54)


DISTRICTS = {
    'D2': _karvek, 'D3': covenant_kar_durn.build, 'A3': covenant_sylvaren.build,
    'K1': _first_highlands, 'K2': _uplands, 'K3': covenant_drom_kar.build,
    'S3': _freightworks, 'S4': _chainworks, 'S5': _passage,
    'S6': _delegation, 'S7': _anchor_marches, 'S8': _field_station,
}


def build(r, code, center):
    """Emit the district and return roads, landmarks, people and walks in world metres."""
    layout = DISTRICTS[code]
    original = r.seed
    # Keep the original Seven Roads' random stream independent of both
    # province count and generation order.
    r.seed = Random('covenant-provinces-' + code)
    try:
        district = _District(r, code, center)
        layout(district)
        return district.data
    finally:
        r.seed = original
