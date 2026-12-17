"""Valecrown in the Covenant realm, measured east and south of the public index.

The processional avenue and the six old wards retain their story contacts. The
south road joins a public ring around a separate, enterable royal enclosure.
"""
from math import ceil
from random import Random

from covenant_capital import KINGDOM, STREETS
from covenant_passage import SORN, _court
from covenant_seats import gate, spire
from covenant_streets import shift


# Original Fantasy Kingdom meshes. Keep their source keys for the catalogue
# builder so the floor, roof and dressed interiors use the same atlas as the city.
EXTRAS = {key: 'kingdom/SM_' + stem for key, stem in {
    'flagstone': 'Bld_Castle_Floor_Stone_01',
    'tracery': 'Bld_Castle_Wall_Window_Fancy_01',
    'column': 'Bld_Castle_Pillar_Stone_Round_01',
    'ridge': 'Bld_Castle_Roof_Flat_01',
    'pitch': 'Bld_Castle_Roof_L_01',
    'hip': 'Bld_Castle_Roof_L_Corner_01',
    'throne': 'Prop_Throne_01',
    'dais': 'Prop_Throne_Plinth_01',
    'chandelier': 'Prop_Chandelier_01_Preset',
    'banner': 'Prop_Banner_01',
    'curtain': 'Prop_Curtain_Large_01',
    'runner': 'Prop_Rug_05',
    'butt': 'Prop_Dummy_Archery_01',
    'quintain': 'Prop_Dummy_Armour_01',
    'arms': 'Prop_Camp_Weapon_Rack_01',
    'physic': 'Prop_Workbench_Alchemy_01_Preset',
    'pew': 'Prop_Bench_Seat_Pew_01',
}.items()}
ALIASES = KINGDOM | EXTRAS


class City:
    """Translate a plan once, keeping scenery, collision and gameplay together."""
    def __init__(self, streets, center):
        self.r = streets
        self.x, self.z = center
        self.data = dict(roads=[], landmarks=[], people=[], walks=[])

    def xy(self, x, z):
        return self.x + x, self.z + z

    def line(self, points):
        return [self.xy(*p) for p in points]

    def ground(self, x, z):
        return self.r.ground(*self.xy(x, z))

    def put(self, name, x, z, yaw=0, scale=1., **kw):
        return self.r.put(ALIASES.get(name, name), *self.xy(x, z), yaw, scale, **kw)

    def box(self, name, x, z, yaw, width, height, depth, base=None):
        self.r.box(name, *self.xy(x, z), yaw, width, height, depth, base)

    def mark(self, name, x, z, text):
        self.data['landmarks'].append((name, *self.xy(x, z), text))

    def person(self, slug, name, x, z, role, text):
        self.data['people'].append((slug, name, *self.xy(x, z), role, text))

    def walk(self, name, *path):
        self.data['walks'].append((name, self.line(path)))

    def road(self, name, width, line, surface='rock'):
        road = self.line(line)
        self.data['roads'].append((name, road, width))
        self.r.path(road, width * .77, surface, .87)
        if width >= 6 and surface == 'rock':
            self.r.paving(road, width / 6)

    def houses(self, rows):
        for name, x, z, yaw, scale in rows:
            if name in KINGDOM:
                # Kingdom's plinth extends below its ground-plane pivot.
                basement = -self.r.models[KINGDOM[name]]['bounds'][0][1]
                self.put(name, x, z, yaw, scale, sink=basement*scale+.07, solid=(.78, .75))
            else:
                self.r.house(name, *self.xy(x, z), yaw, scale)

    def tree(self, name, x, z, size=1.):
        self.r.tree(name, *self.xy(x, z), size)

    def statue(self, name, x, z, yaw, scale):
        y = self.put('plinth', x, z, yaw, scale, solid=True, sink=.16)
        self.put(name, x, z, yaw, scale, level=y-.05)

    def office(self, x, z, yaw):
        y = self.put('table', x, z, yaw, 1.34, solid=True)
        self.put('map', *shift(x, z, yaw, -.21, .07), yaw+6, 1.1, level=y-.001)
        self.put('books', *shift(x, z, yaw, .92, .03), yaw+90, .83, level=y-.01)
        self.put('lantern', *shift(x, z, yaw, -1.08, -.24), yaw+23, level=y-.01)
        self.put('seat', *shift(x, z, yaw, 0, -.88), yaw)

    def wall(self, x, z, yaw, length, height, *, window=False, parapet=True):
        """Join equal-width stone bays. Use a single collision strip per run."""
        count = max(1, int(length / height))
        step = length / count
        scale = max(height, step) / 5
        for i in range(count):
            a, b = shift(x, z, yaw, step * (i + .5 - count / 2), 0)
            top = self.put('tracery' if window else 'ashlar', a, b, yaw, scale,
                           sink=5*scale-height+.12)
            if parapet:
                self.put('merlon', a, b, yaw, scale, level=top-.04)
        spans = ceil(length / 64)
        for i in range(spans):
            center = shift(x, z, yaw, length*((i+.5)/spans-.5), 0)
            self.box('curtain', *center, yaw, length/spans, height + (.24*step if parapet else 0),
                     (.56 if window else .5) * scale)

    def gatehouse(self, x, z, yaw, size):
        gate(self, x, z, yaw, s=size, pillar=1.53, depth=2.02)
        for side in (-1, 1):
            a, b = shift(x, z, yaw, side*3.4*size, 0)
            spire(self, a, b, size*.87, 3)
            u, v = shift(x, z, yaw, side*1.98*size, 1.18*size)
            self.put('banner', u, v, yaw, size*.66, sink=-size*2.1)
            reach = 3.16 if yaw == 135 else 1.84
            u, v = shift(x, z, yaw, side*1.74*size, reach*size)
            self.statue('lion', u, v, yaw, size*.57)

    def ramparts(self):
        # Keep the four through roads level. The diagonal archive road exits
        # through an off-centre gate east of the Q030 patrol court.
        for x, z, yaw, left, right, size in [
            (-160, 0, 270, 168, 164, 3.8), (163, 0, 90, 164, 168, 3.4),
            (0, 164, 0, 160, 163, 3.6), (60, -168, 180, 103, 220, 3.),
        ]:
            diagonal = yaw == 180
            approach = 135 if diagonal else yaw
            self.gatehouse(x, z, approach, size)
            u, v = shift(x, z, approach, 1.6*size, -1.63*size)
            y = self.put('lamp', u, v, approach+90, 1.66, sink=.1)
            a, b = self.xy(u, v)
            self.r.light(a, y-.9, b, 45000, 8)
            for side, span in ((-1, left), (1, right)):
                if diagonal:
                    start = size*3.4 / 2**.5
                    self.wall(x-side*start, z-side*start/2, 90, start, 7.2)
                else:
                    start = size*2.67
                self.wall(*shift(x, z, yaw, side * (start+span)/2, 0), yaw,
                          span-start, 9.7)
                towers = ceil(span / 59)
                for j in range(1, towers):
                    a, b = shift(x, z, yaw, side*span*j/towers, 0)
                    spire(self, a, b, 1.88, 2)
                    self.put('banner', *shift(a, b, yaw, 0, 2.6), yaw, 1.9, sink=-5)
            spire(self, *shift(x, z, yaw, right, 0), 2.48, 3, True)

    def roof(self, left, bays, height):
        """Hipped 10 m bays, continuous soffit and stone floor.

        The source corner rises towards +X, -Z. Pitch, ridge and hip share
        edges at the same height. Only the overhead slab needs a collider.
        """
        y = self.ground(left, 35)
        for i in range(bays):
            for j in range(5):
                x, z = left + 5 + 10*i, 40 + 10*j
                self.put('flagstone', x, z, 0, 2, sink=.56)
                self.put('ridge', x, z, 0, 2, level=y+height-.51)
                edge = i == 0 or i == bays-1
                if edge and j in (0, 4):
                    yaw = (270 if i == 0 else 180) if j == 0 else (0 if i == 0 else 90)
                    self.put('hip', x, z, yaw, 2, level=y+height)
                elif edge or j in (0, 4):
                    yaw = (270 if i == 0 else 90) if edge else (180 if j == 0 else 0)
                    self.put('pitch', x, z, yaw, 2, level=y+height)
                else:
                    self.put('ridge', x, z, 0, 2, level=y+height+9.45)
        self.box('vault', left+bays*5, 60, 0, bays*10, .56, 50, y+height-.51)

    def lantern_tower(self):
        # The high roof has a 20 by 30 metre flat ridge. Its four-windowed
        # lantern rises over the crossing of the galleries, visible from the gate.
        y = self.ground(0, 60) + 24.92
        for yaw in (0, 90, 180, 270):
            self.put('tracery', *shift(0, 60, yaw, 0, 6), yaw, 2.4, level=y)
            self.put('column', *shift(0, 60, yaw, 6, 6), yaw, 2.4, level=y)
            self.put('hip', *shift(0, 60, yaw, -3, 3), yaw, 1.2, level=y+11.96)
            for side in (-1, 1):
                self.put('banner', *shift(0, 60, yaw, 4*side, 6.7), yaw, 2.8, level=y+4)
        self.put('finial', 0, 60, 0, 1.23, level=y+16.6)
        self.box('lantern tower', 0, 60, 0, 13, 12, 13, y)

    def palace(self):
        # The royal audience is aligned with the old archive steps. A cross
        # gallery leads to both courtyards without crossing the sovereign's dais.
        self.roof(-50, 3, 10)
        self.roof(-20, 4, 15)
        self.roof(20, 3, 10)
        self.lantern_tower()
        for x in range(-48, 49, 12):
            for z in range(38, 84, 11):
                self.r.paint(*self.xy(x, z), 19, 'rock', 1)
        gate(self, 0, 35, 180, s=3.72, pillar=1.53, depth=2.02)
        self.wall(0, 85, 0, 40, 15, window=True, parapet=False)
        for side in (-1, 1):
            self.wall(15*side, 35, 180, 10, 15, window=True, parapet=False)
            self.wall(35*side, 35, 180, 30, 10, window=True, parapet=False)
            for x in (25, 45):
                self.wall(x*side, 85, 0, 10, 10, window=True, parapet=False)
            gate(self, 35*side, 85, 0, s=1.96, pillar=1.53, depth=2.02)
            for x, height in ((20, 15), (50, 10)):
                for z in (45, 75):
                    self.wall(x*side, z, side*90, 20, height,
                              window=x == 50, parapet=False)
                gate(self, x*side, 60, side*90, s=1.96, pillar=1.53, depth=2.02)
                if height == 15:
                    for z in (57.5, 62.5):
                        self.put('tracery', x*side, z, side*90, sink=-9.9)
                for z in (35, 85):
                    spire(self, x*side, z, 3.38 if x == 20 else 2.47, 3, z == 85)
            for z in (55, 65):
                for x in (25, 45):
                    self.wall(x*side, z, 0, 10, 10, window=True, parapet=False)
                gate(self, 35*side, z, 0, s=1.94, pillar=1.53, depth=2.02)
            for z in (43, 52, 68, 77):
                x = 12*side
                self.put('column', x, z, 0, 2.96, solid=(.87, .87))
                self.put('banner', x-2.21*side, z, -90*side, 2.55, sink=-7)
            for z in (43, 49, 55):
                self.put('pew', 7.4*side, z, 0, 1.58, solid=True)
            for x in (9, 15):
                self.put('curtain', x*side, 83.62, 180, 1.45, sink=-6.9)
            self.statue('sentinel', 6.7*side, 79, 180, 1.66)
            self.put('standard', 6.7*side, 83.8, 180, 1.32, sink=-.75)
            self.put('banner', 7*side, 30.58, 180, 2.82, sink=-7)
        for x, height in ((0, 15), (-35, 10), (35, 10)):
            for z in (46, 74):
                self.put('chandelier', x, z, 0, 2.2, sink=4.58-height)
                a, b = self.xy(x, z)
                self.r.light(a, self.ground(x, z)+height-5, b, 480000 if x == 0 else 210000, height+10)
        # Scale also changes the rug's thickness. The surface stays within
        # 3 cm of the controller's ground plane even on the broad centre strip.
        self.put('runner', 0, 55, 0, 3.9, sink=.055)
        y = self.put('dais', 0, 77.8, 180, 1.8, solid=(.96, .93), sink=-.015)
        self.put('throne', 0, 78.7, 180, 1.73, level=y-.04)
        self.put('curtain', 0, 83.54, 180, 2.1, sink=-3.2)
        self.mark('Hall of the Crown', 0, 65,
                  'Aldren hears petitions beneath the high vault. The side galleries lead to the royal offices and visiting delegations.')
        self.walk('Audience with Aldren', (0, 0), (0, 60), (0, 68), (3, 68))

        # The four suites connect by two galleries. South doors open onto a
        # service lane. Only the offices have paper desks, leaving the larger
        # council and dining rooms free for seated delegations.
        for side in (-1, 1):
            x = 35*side
            self.walk('Privy gallery' if side < 0 else 'Delegate gallery',
                      (0, 60), (x, 60), (x, 45))
            self.walk('West postern' if side < 0 else 'East postern',
                      (x, 105), (x, 60), (x, 47))
            for z in (45, 75):
                self.put('runner', x, z, 0, 1.72, sink=.011)
                self.put('banner', 49.32*side, z, -90*side, 1.76, sink=-4.4)
            self.office(42*side, 46, -90*side)
            self.put('pew', 45*side, 40, 0, 1.35, solid=True)
        self.put('council', -28, 45, 15, 1.52, solid=True)
        for x in (-24, -32):
            self.put('pew', x, 45, 90 if x == -32 else -90, solid=True)
        self.statue('regent', -28, 39, 0, 1.35)
        self.office(-28, 74, 90)
        self.office(-42, 74, -90)
        self.put('arms', -27, 81, 180, 1.3, solid=True)
        self.put('quintain', -43, 81, 180, 1.23, solid=True)
        self.mark('Privy Council', -35, 45, 'The Crown keeps a separate map table and warrant office west of the throne.')
        self.office(27, 42, 90)
        self.put('council', 28, 49, -19, 1.26, solid=True)
        self.mark('Envoys’ Chambers', 35, 45, 'Delegates lodge their copies with the royal secretaries before an audience.')
        for x in (28, 42):
            for z in (70, 73, 76, 79):
                self.r.meal(*self.xy(x, z), 90)
        self.mark('The Long Tables', 35, 75, 'A banqueting room for the delegations, with a separate delivery entrance from the Weighhouse.')

    def pool(self, x, z, fountain):
        # The two 5 m water planes tile edge to edge. A buried course of
        # ashlar makes a low coping. A single solid keeps feet out of the basin.
        for offset in (-5, 5):
            self.put('stream', x+offset, z, 0, 2, sink=-.34)
        for side in (-1, 1):
            for offset in (-5, 5):
                self.put('ashlar', x+offset, z+side*5, 0, 2, sink=9.45)
            self.put('ashlar', x+side*10, z, 90, 2, sink=9.45)
        self.box('basin', x, z, 0, 21, .71, 11)
        if fountain:
            self.put('jets', x, z, 0, 1.82)
            for offset in (-7, 7):
                self.put('lotus', x+offset, z+.7, offset*10, 1.07, sink=-.31)
        else:
            for i in range(8):
                a, b = x-7.8+2.15*i, z+(-1)**i*2.2
                self.put('pads', a, b, 23*i, 1.1, sink=-.32)
                if i % 3:
                    self.put('lotus', a, b, 64*i, .67, sink=-.36)
                else:
                    self.put('reed', a, b, 78*i, .52, sink=.26)

    def gardens(self):
        r = self.r
        self.gatehouse(0, 27, 180, 2.77)
        # The king's figure sits on the parapet above the arch, facing the index.
        self.put('regent', 0, 26, 180, 1.95, sink=-13.65)
        self.put('banner', 0, 23.58, 180, 2.55, sink=-7.68)
        for x in (-2.5, 2.5):
            for z in (22.5, 27.5, 32.5):
                self.put('flagstone', x, z, 0, 1., sink=.275)
        for side in (-1, 1):
            # Posterns align with the south doors of the service and dining rooms.
            self.wall(50.5*side, 27, 180, 87, 5.8)
            self.wall(94*side, 61.5, 90*side, 69, 5.7)
            self.wall(15*side, 96, 0, 30, 5.6)
            self.wall(67*side, 96, 0, 54, 5.8)
            gate(self, 35*side, 96, 0, s=1.94, pillar=1.53, depth=2.02)
            for z in (27, 96):
                spire(self, 94*side, z, 1.82, 2)
            for x in (22, 55, 85):
                self.put('banner', x*side, 26.65, 180, 1.45, sink=-2)
            for x in (18, 35, 50, 65, 80):
                y = self.put('column', x*side, 27, 180, 1.39, solid=(.92, .92))
                self.put('lion' if x in (18, 80) else 'sentinel', x*side, 27, 180, 1.24, level=y-.05)
                r.knot(*self.xy(x*side, 25.6), 6, ('lily', 'rose', 'aster'), .92)
            for z, jet in ((42, True), (78, False)):
                self.pool(72*side, z, jet)
                for sign in (-1, 1):
                    for x in (64, 80):
                        a, b = x*side, z+sign*9
                        self.put('trim', a, b, 0, 1.42, sink=.23, solid=True)
                        for d in (-2.4, 0, 2.4):
                            r.knot(*self.xy(a+d, b-sign), 4, ('rose', 'orchid', 'lily'), .66)
                    self.put('pew', 72*side, z+sign*9, 180 if sign > 0 else 0, 1.35, solid=True)
                self.put('lamp', 57*side, z, 90*side, 1.26)
            for i, z in enumerate(range(33, 94, 6)):
                self.tree(('lime', 'cherry', 'gold')[i%3], side*89, z, .91)
                r.knot(*self.xy(side*89, z), 6, spread=1.5)
            for x in (60, 83):
                for z in (55, 65):
                    self.statue('angel' if x == 83 else 'lion', side*x, z, -side*90, 1.18)
            r.path(self.line([(51*side, 60), (87*side, 60)]), 4, 'dirt', .58)
            r.paving(self.line([(51*side, 60), (87*side, 60)]), .86)
            self.walk('Western pools' if side < 0 else 'Eastern pools',
                      (0, 60), (71*side, 60), (85*side, 60), (85*side, 78))
            self.mark('The Lily Walk' if side < 0 else 'The Fountain Walk', side*72, 60,
                      'A public walk between the lily ponds and the fountains in the royal gardens.')
        self.mark('Lion Gate', 0, 23, 'The inner gate of the royal enclosure, watched by the Kingsguard.')

    def public_ways(self):
        # These are the established approach, court and merchant routes, with
        # the archive road terminating at its original Q030 encounter.
        for name, width, points in STREETS:
            self.road(name, width, points)
        self.road('The Royal Avenue', 9, [(-160, 0), (0, 0), (163, 0)])
        self.road('Archive steps', 7, [(0, -126), (0, 0), (0, 27)])
        self.road('The Harvest Road', 7, [(0, 105), (0, 164), (0, 245)], 'dirt')
        self.road('Saddlers Lane', 5, [(-111, -55), (-51, -55), (0, -55)])
        self.road('The Scholars Walk', 5, [(0, -55), (54, -55), (108, -55)])
        self.road('Salt Row', 5, [(-111, 105), (-111, 135), (108, 135), (108, 105)])
        self.road('Fallow Lane', 4, [(-105, 202), (0, 202), (108, 202)], 'dirt')
        # The royal procession follows a narrower paved cross from the city
        # gate to the registry, then turns into the inner court.
        for i in range(-20,21):
            self.put('flagstone', i*8, 0, 90*(i % 4), 1.6, sink=.43)
        for j in (*range(-15,0),1,2,3):
            self.put('flagstone', 0, j*8, 90*(j % 4), 1.6, sink=.43)
        for x, z, yaw in [(-128, 0, 90), (-72, 0, 90), (65, 0, 90), (129, 0, 90),
                          (-111, 58, 0), (-111, -32, 0), (108, -82, 0), (108, 72, 0),
                          (-58, 105, 90), (74, 105, 90), (0, 127, 0), (0, -86, 0)]:
            self.r.bunting(*self.xy(x, z), yaw, 1.3)
        self.walk('Royal Avenue', (-160, 0), (0, 0), (163, 0))
        self.walk('Archive pursuit', (0, 68), (0, 0), (0, -126), (0, -148), (0, -155))
        self.walk('Harvest Road', (0, 245), (0, 105), (108, 105), (108, 0), (0, 0))
        self.walk('The ring', (-111, 0), (-111, -110), (108, -110), (108, 105),
                  (-111, 105), (-111, 0))

    def registry(self):
        r, p = self.r, self.put
        r.paint(*self.xy(0, 0), 22, 'rock', .97)
        self.office(5, 4.7, 183)
        self.office(-6, 5.5, 87)
        p('board', 9, 4.5, 201, 1.2, solid=True)
        p('board', -10.6, -7, 38, 1.06, solid=True)
        p('jets', -15, 14, 0, 1.72, solid=True)
        p('rosette', -15, 14, 0, 1.25, sink=.23)
        self.statue('king', 15, 14, -33, 1.98)
        p('rosette', 15, 14, 0, 1.25, sink=.23)
        for x in (-13, 13):
            spire(self, x, -17, 2.73, 2, True)
            p('standard', x, -13.2, 0, 1.1, sink=-3)
            self.office(x/2, -15, 90 if x < 0 else -90)
            p('lamp', x, 6, 180, 1.5)
        self.houses([
            ('archive', -12, -32, 91, 1.32), ('archive', 12, -32, -91, 1.32),
            ('tallhouse', 12, -46, -90, 1.05), ('store', -12, -46, 90, 1.24),
            ('hall', 34, -16, 4, 1.42), ('turret', 51, -14, -10, 1.52),
            ('bluehall', 69, -13, -3, 1.23), ('dormer', 83, -14, 7, 1.2),
            ('hall', -34, -15, -4, 1.32), ('inn', -60, -16, 3, 1.1),
            ('tallhouse', -78, -13, 6, 1.08),
        ])
        for x in (-85, -70, -51, -30, 30, 51, 70, 85):
            p('lamp', x, 5, 180, 1.22)
            r.planter(*self.xy(x+1, 5.2))
        for i, x in enumerate((-82, -68, -53, -39)):
            r.market(*self.xy(x, 15), 180, ('stall', 'awning', 'greengrocer', 'canvas')[i],
                     ('grain', 'wine', 'produce', 'produce')[i])
            self.tree('lime', x+4, 19, 1.12)
        p('outfits', -29, 20, -5, 1.23, solid=True)
        p('linen', -26, 19, 4, 1.4)
        p('laundry', -32, 22, 40, 1.2)
        p('cart', 46, 10, 68, 1.24, solid=True)
        r.stock(*self.xy(50, 12), 8, 'timber')
        p('workbench', 53, 10, 25, 1.22, solid=True)
        p('bell', 17, -7, 20, 1.11, solid=True)
        for x in (26, 58, 75, 89):
            self.tree('cherry', x, 16, 1.61)
            r.knot(*self.xy(x, 16), 7)
            p('pew', x, 12, 180, 1.11, solid=True)
        self.mark('The Crown Exchange', 27, -6, 'Money changers keep their strongroom opposite the wheelwrights and the city bell.')
        self.office(34, -6, 0)
        for x in (31, 37):
            self.statue('lion', x, -7, 0, 1.26)
        for x in (-69, -64, -55):
            r.meal(*self.xy(x, -5), x%13)
        self.mark('The Brass Ladle', -60, -4, 'Alma serves the first carters before the royal kitchens open.')

    def westgate(self):
        r, p = self.r, self.put
        # Incoming mail turns south. The coach team can turn north and reach
        # the hitching yard without crossing the coach inn's dining yard.
        self.houses([
            ('barn', -127, -24, 4, 1.38), ('barn', -149, -34, 89, 1.14),
            ('lean', -147, -49, 88, 1.), ('shed', -124, -43, 77, 1.34),
            ('bluehall', -94, -14, -88, 1.14), ('dormer', -95, -30, -94, 1.22),
            ('shelter', -95, -44, -84, 1.12), ('archive', -95, 13, -90, 1.14),
            ('inn', -132, 23, 81, 1.38), ('turret', -121, 13, -10, 1.3),
            ('croft', -149, 39, 78, 1.14), ('weaver', -128, 55, 94, 1.28),
            ('hall', -128, 71, 85, 1.1), ('steward', -150, 64, 89, 1.13),
            ('almonry', -143, 95, 92, 1.56), ('tower', -127, 94, 3, 1.21),
            ('tallhouse', -147, 117, 96, 1.2), ('greenhall', -128, 117, 177, 1.22),
            ('shelter', -146, 143, 91, 1.4), ('lean', -127, 147, 177, 1.2),
        ])
        r.paint(*self.xy(-125, -13), 14, 'dirt', .9)
        p('coach', -144, -10, 78, 1.22, solid=True)
        p('wagon', -144, -17, 98, 1.11, solid=True)
        p('haystack', -134, -37, 7, 1.4, solid=True)
        p('handcart', -130, -38, 52, solid=True)
        for i in range(4):
            x = -135+4.2*i
            p('hitch', x, -14, 90, 1.19, sink=.23)
            p('hay', x, -15, 18*i, 1.1)
            p('bucket', x+1.2, -14, -15)
        r.stock(*self.xy(-135, -46), 9, 'grain')
        self.office(-101, 12, -90)
        p('board', -101, 7, -68, 1.3, solid=True)
        p('sign', -117, 6, -30, 1.4, sink=.2)
        self.mark('Dispatch House', -104, 10, 'Packets from Stoneford are sorted by seal across from the stable yard.')
        for x, z, yaw in [(-119, 23, 11), (-120, 30, 24), (-125, 36, -15),
                          (-133, 36, -2), (-138, 107, 15), (-128, 105, 0), (-119, 93, -7)]:
            r.meal(*self.xy(x, z), yaw)
            r.planter(*self.xy(x+2, z))
        for x, z in [(-137, 48), (-137, 75), (-118, 52), (-119, 65), (-146, 126)]:
            r.stock(*self.xy(x, z), 10, 'cargo')
            p('cart', x-1.4, z+2.6, 77, solid=True)
        p('stonewell', -149, 81, 0, 1.37, solid=True)
        p('firepit', -137, 132, 0, 1.18, solid=True)
        p('cookpot', -137, 132, 33, 1.14)
        for x in (-142, -132):
            r.stock(*self.xy(x, 132), 5, 'produce')
        self.mark('Carters’ Hospice', -136, 101, 'The ward sisters keep a kitchen by the carters’ well and beds for travellers.')
        for z in (30, 46, 62, 78, 92):
            self.tree('lime', -100, z, 1.34)
            r.planter(*self.xy(-102, z))
            p('pew', -100, z+4, -90, 1.2, solid=True)
        for x, z in [(-148, 53), (-141, 114), (-123, 131), (-130, 134), (-96, 88)]:
            self.tree('chestnut', x, z, .89)

    def workshops(self):
        r, p = self.r, self.put
        self.houses([
            ('smith', -129, -73, 3, 1.24), ('smith', -96, -81, -89, 1.27),
            ('mill', -146, -92, 9, 1.66), ('loft', -148, -69, 91, 1.43),
            ('weaver', -125, -95, 174, 1.24), ('shelter', -98, -98, -92, 1.19),
            ('croft', -147, -118, 87, 1.33), ('barn', -125, -117, -6, 1.21),
            ('lean', -146, -139, 89, 1.24), ('hall', -129, -151, 0, 1.25),
            ('store', -110, -143, 92, 1.34), ('tallhouse', -110, -124, 7, 1.11),
            ('weaver', -79, -44, 184, 1.25), ('smith', -61, -42, 182, 1.09),
            ('steward', -43, -43, 186, 1.21), ('cottage', -28, -46, 172, 1.1),
            ('greenhall', -80, -71, 4, 1.27), ('loft', -60, -68, -7, 1.52),
            ('bluehall', -45, -70, -2, 1.17), ('dormer', -26, -69, -6, 1.29),
        ])
        self.mark('The Guild Steps', -59, -55, 'Toolmakers, leatherworkers and cloth merchants share the covered yards of Saddlers Lane.')
        for x, z, yaw in [(-133, -62, 0), (-101, -70, -90), (-72, -33, 0)]:
            p('forgepit', x, z, yaw, 1.23, sink=.12, solid=True)
            p('bellows', *shift(x, z, yaw, 4, -.5), yaw, 1.06, solid=True)
            p('anvil', *shift(x, z, yaw, 2.5, 2), yaw, 1.15, solid=True)
            p('bucket', x-1.4, z+2)
        for x, z, yaw in [(-120, -62, -8), (-121, -49, 180), (-104, -89, -90),
                          (-58, -49, 180), (-46, -31, 5), (-32, -62, -9)]:
            p('workbench', x, z, yaw, 1.23, solid=True)
            p('grindstone', *shift(x, z, yaw, -1.36, .9), yaw, 1.2)
            p('firewood', *shift(x, z, yaw, 3.35, 0), yaw, solid=True)
        p('orecart', -97, -61, 38, 1.23, solid=True)
        p('graincart', -138, -113, -67, 1.23, solid=True)
        p('dryingrack', -56, -31, 13, 1.1, solid=True)
        p('linen', -63, -32, 8, 1.34)
        p('laundry', -81, -28, -7, 1.33)
        p('outfits', -81, -60, 7, 1.25, solid=True)
        for x, z, goods in [(-135, -128, 'grain'), (-126, -125, 'grain'), (-130, -84, 'timber'),
                            (-78, -61, 'cargo'), (-38, -51, 'wine'), (-146, -105, 'grain')]:
            r.stock(*self.xy(x, z), x%17, goods)
        for x, z in [(-121, -131), (-104, -102), (-81, -87), (-31, -29), (-65, -84)]:
            self.tree('lime', x, z, 1.39)
            r.knot(*self.xy(x, z))

    def petition(self):
        r, p = self.r, self.put
        self.houses([
            ('archive', -78, -96, 172, 1.23), ('almonry', -57, -94, 182, 1.36),
            ('steward', -33, -94, 175, 1.31), ('turret', -15, -94, 174, 1.4),
            ('manor', -60, -151, 0, 1.23), ('hall', -89, -151, 7, 1.27),
            ('archive', -28, -150, -7, 1.37), ('bluehall', -81, -123, 91, 1.16),
            ('greenhall', -39, -122, -92, 1.21),
        ])
        r.paint(*self.xy(-60, -122), 24, 'rock', .9)
        r.paving(self.line([(-60, -110), (-60, -138)]), 1.1)
        gate(self, -60, -115, 0, s=2.04, pillar=1.53, depth=2.02)
        for side in (-1, 1):
            x = -60 + 14*side
            spire(self, x, -152, 2.43, 2, True)
            self.statue('angel', -60+8*side, -129, -46*side, 1.53)
            self.office(-60+10*side, -120, -90*side)
            p('board', -60+11*side, -114, -42*side, 1.25, solid=True)
            for z in (-118, -126):
                p('pew', -60+29*side, z, 90*side, 1.38, solid=True)
            for z in (-88, -77):
                self.tree('cherry', -53+7*side, z, 1.24)
        self.office(-37, -103, 180)
        self.statue('regent', -14, -120, 34, 1.77)
        p('rosette', -14, -120, 0, 1.01, sink=.23)
        p('board', -25, -103, 194, 1.3, solid=True)
        self.walk('Witness route', (0, -110), (-60, -110), (-60, -131))

    def collegium(self):
        r, p = self.r, self.put
        self.houses([
            ('archive', 16, -96, 174, 1.38), ('manor', 39, -92, 180, 1.22),
            ('tallhouse', 62, -95, 191, 1.32), ('archive', 88, -96, 176, 1.35),
            ('dormer', 15, -121, -2, 1.14), ('greenhall', 38, -121, 5, 1.11),
            ('hall', 84, -151, -2, 1.35), ('turret', 101, -151, 0, 1.7),
            ('bluehall', 123, -149, 4, 1.24), ('tower', 143, -149, -11, 1.21),
            ('archive', 79, -125, 3, 1.25), ('lean', 123, -128, -92, 1.24),
            ('loft', 15, -70, 8, 1.53), ('hall', 37, -71, 3, 1.32),
            ('almonry', 64, -72, -4, 1.56), ('chapel', 86, -73, 4, 1.62),
            ('store', 31, -42, 182, 1.22), ('dormer', 49, -43, 184, 1.18),
            ('tallhouse', 76, -40, 176, 1.45), ('cottage', 95, -37, -96, 1.16),
        ])
        self.mark('Collegium Court', 97, -123, 'Examiners compare the sealed originals with the copyists’ work under the cloister bells.')
        r.paint(*self.xy(80, -124), 20, 'rock', .86)
        spire(self, 67, -127, 2.47, 2, True)
        spire(self, 92, -127, 2.47, 2, True)
        self.statue('champion', 80, -116, 180, 1.44)
        self.office(65, -117, 8)
        self.office(95, -117, -8)
        self.office(51, -124, 90)
        self.office(116, -131, -90)
        for z in (-124, -133):
            p('pew', 101, z, 90, 1.56, solid=True)
            p('lamp', 104, z, 270, 1.33)
        for x, z in [(14, -137), (33, -134), (49, -146), (67, -147),
                     (114, -149), (137, -130), (27, -85), (76, -95), (57, -74)]:
            self.tree('lime', x, z, 1.31)
            r.knot(*self.xy(x, z))
        for x, z in [(24, -61), (37, -61), (80, -47)]:
            p('physic', x, z, x%17, 1.14, solid=True)
            r.planter(*self.xy(x-2, z))
        self.mark('Physic Court', 63, -55, 'The Collegium’s apothecaries teach here beside the chapel and the almshouse.')
        for x in (60, 69, 79, 91):
            for z in (-30, -50):
                p('trim', x, z, 0, 1.14, sink=.28, solid=True)
                r.knot(*self.xy(x, z-1.3), 8, ('violet', 'lily', 'fern'), 1.45)
        p('fountain', 49, -29, 0, 1.42, solid=True)
        p('rosette', 49, -29, 0, 1.25, sink=.23)

    def garrison(self):
        r, p = self.r, self.put
        self.houses([
            ('tower', 122, -103, -3, 1.35), ('manor', 143, -103, -82, 1.42),
            ('hall', 121, -82, -89, 1.22), ('turret', 151, -78, -90, 1.33),
            ('smith', 146, -15, -96, 1.23), ('shelter', 120, -13, 183, 1.36),
            ('hall', 124, 22, -93, 1.42), ('hall', 146, 22, 91, 1.43),
            ('inn', 126, 50, -91, 1.34), ('store', 146, 47, 91, 1.24),
            ('hall', 124, 79, -91, 1.51), ('hall', 146, 79, 91, 1.51),
            ('loft', 146, 102, 90, 1.35), ('barn', 125, 114, -87, 1.34),
            ('tower', 146, 128, 85, 1.18), ('bluehall', 126, 143, 174, 1.48),
        ])
        self.mark('The Watch Mess', 102, 43, 'Alwin checks the bread count in full view of the barracks.')
        self.walk('Muster at the lists', (108, 0), (108, -51), (120, -51), (131, -51))
        # The west lists have practice armour. Longbows shoot east into
        # a timber backstop against the curtain wall, away from all foot traffic.
        r.paint(*self.xy(132, -47), 24, 'dirt', .77)
        r.fence(self.xy(154, -66), self.xy(154, -28), 'timbers')
        for i, z in enumerate(range(-62, -28, 6)):
            p('butt', 150, z, -90, 1.34, sink=.21, solid=True)
            p('hay', 152, z, i*2, 1.26)
            p('quintain', 123, z+1.3, -90, 1.23, solid=True)
            p('post', 135, z, 0, .74, sink=.07)
        for z in (-64, -31):
            p('arms', 115, z, 90, 1.2, solid=True)
            p('arms', 140, z, -90, 1.2, solid=True)
            p('standard', 117, z, 0, .93, sink=-.28)
        r.fence(self.xy(127, -65), self.xy(127, -56), 'rails')
        r.fence(self.xy(127, -46), self.xy(127, -30), 'rails')
        self.office(142, -81, 5)
        p('council', 134, -87, 9, 1.3, solid=True)
        self.statue('champion', 115, -94, -90, 1.48)
        self.statue('sentinel', 136, 13, 180, 1.84)
        self.office(101, 49, 90)
        p('board', 114, 10, -51, 1.32, solid=True)
        p('board', 102, 37, 74, 1.16, solid=True)
        for z in (21, 27, 72, 79, 86):
            p('arms', 115, z, -90, solid=True)
            p('standard', 137, z, 90, .74, sink=-.48)
        for z in (41, 47, 53):
            r.meal(*self.xy(115, z), 90)
            r.meal(*self.xy(139, z), 90)
            r.stock(*self.xy(149, z+14), 12, 'grain' if z != 47 else 'wine')
        for z in (30, 57, 71, 89):
            self.tree('lime', 101, z, 1.28)
            p('lamp', 101, z-2.2, 90, 1.28)
            r.planter(*self.xy(101, z+2.2))
        for x, z in [(128, 98), (134, 106), (142, 110), (138, 144), (151, 144)]:
            p('wagon', x, z, 86, 1.14, solid=True)
            r.stock(*self.xy(x, z+2.7), 4, 'cargo')
        p('stonewell', 140, 36, -83, 1.3, solid=True)
        p('firewood', 133, -17, 82, 1.25, solid=True)
        p('anvil', 135, -13, 4, 1.2, solid=True)
        self.mark('Eastern Armoury', 134, -10, 'New fittings and serviceable blades go out by the eastern gate to the Harbour Coast.')

    def market(self):
        r, p = self.r, self.put
        self.houses([
            ('hall', -91, 117, 180, 1.28), ('turret', -76, 117, 184, 1.23),
            ('weaver', -47, 117, 181, 1.12), ('store', -29, 117, 176, 1.23),
            ('lean', -14, 116, 189, 1.15), ('croft', 14, 117, 180, 1.12),
            ('greenhall', 36, 118, 176, 1.13), ('tower', 73, 118, 184, 1.27),
            ('archive', 91, 118, 176, 1.17), ('tallhouse', -89, 149, 172, 1.21),
            ('dormer', -70, 147, 183, 1.17), ('shelter', -54, 146, 186, 1.35),
            ('loft', -39, 148, 177, 1.3), ('steward', -27, 149, 183, 1.2),
            ('hall', 31, 148, 175, 1.22), ('bluehall', 59, 149, 183, 1.34),
            ('weaver', 78, 148, 174, 1.21), ('store', 94, 149, 186, 1.18),
        ])
        self.mark('Cloth Hall', 36, 110, 'Guild factors inspect the bolts here before the dyers set their price.')
        self.mark('Salt Row', 0, 135, 'Farm carts turn off the Harvest Road here. Grain and fresh fruit arrive before the first audience.')
        self.office(-20, 99, 0)
        self.office(-31, 100, 8)
        for x in (30, 42):
            p('outfits', x, 111, 178, 1.23, solid=True)
            p('linen', x, 113, 180, 1.14)
        p('graincart', -13, 99, 78, 1.24, solid=True)
        for i, x in enumerate((-96, -82, -69, -56, -43, -30, -17, 17, 31, 44, 57, 70, 83, 96)):
            kind = ('wine', 'grain', 'produce', 'timber', 'produce')[i%5]
            stall = ('stall', 'awning', 'greengrocer', 'canvas')[i%4]
            r.market(*self.xy(x, 129), (i%3-1)*4, stall, kind)
            p('lamp', x-4, 131, 0, 1.22)
        for side in (-1, 1):
            p('jets', side*59, 116, 0, 1.72, solid=True)
            p('rosette', side*59, 116, 0, 1.19, sink=.22)
            for x in (52, 66):
                p('pew', x*side, 116, 90*side, 1.46, solid=True)
            for x in (10, 22, 48, 77, 93):
                r.meal(*self.xy(x*side, 140), x%15)
            for x in (19, 48, 69, 101):
                self.tree('cherry', x*side, 152, 1.28)
                r.knot(*self.xy(x*side, 152))
            p('board', 8*side, 145, -27*side, 1.23, solid=True)

    def farms(self):
        r, p = self.r, self.put
        # Settled fields, raised rails and orchard rows stop short of the roads.
        # Leave an uninterrupted line through both the western and southern gates.
        self.houses([
            ('mill', -87, 224, -16, 1.64), ('cottage', -64, 221, 176, 1.22),
            ('barn', -49, 185, -5, 1.12), ('croft', -89, 183, 10, 1.19),
            ('lean', 65, 186, 11, 1.13), ('cottage', 99, 222, -89, 1.2),
            ('mill', 125, 193, -28, 1.47), ('barn', 122, 239, -72, 1.12),
            ('store', -185, -29, 172, 1.1), ('inn', -194, 43, -11, 1.12),
        ])
        r.field(*self.xy(-32, 230), 15, 14, 6)
        r.field(*self.xy(-122, 215), 14, 15, -8)
        r.field(*self.xy(97, 184), 13, 9, 3)
        r.field(*self.xy(57, 231), 9, 7, -3, ('apple', 'apricot', 'plum'))
        r.field(*self.xy(-199, -58), 7, 4, 6, ('apple', 'cherry'))
        r.field(*self.xy(-196, 74), 13, 10, 12)
        for x, z in [(-69, 185), (-78, 237), (78, 186), (109, 228), (-193, -14)]:
            p('hayshed', x, z, x%21, 1.27, solid=True)
            p('roundbale', x-5, z-2, 32, 1.35, solid=True)
            p('haystack', x-5, z+2, 23, 1.14, solid=True)
            r.stock(*self.xy(x+5, z+2), 7, 'grain')
        for x, z in [(-57, 209), (-98, 195), (81, 215), (108, 197), (-192, 23)]:
            p('graincart', x, z, 75, 1.2, solid=True)
            p('grainbags', x+2.9, z+1, 8, 1.14)
        for i in range(4):
            p('furrows', -59-12*i, 250, -1, .92, sink=.32)
            for j in range(9):
                p('cabbage', -55-i*12-(j//3)*2.2, 247+(j%3)*2, 18*j, 1.23)
        self.mark('Fallow Mills', -87, 202, 'Flour wagons clear the southern scales before the bakers strike their first loaves.')
        self.mark('The Palace Orchards', 57, 209, 'The fruit pickers set aside windfalls for the carters’ kitchen.')
        # Shelter and a shared soup pot outside the customs line. The smaller
        # camp by the western approach faces a kitchen garden and the road inn.
        p('marquee', 29, 182, -29, 1.07, solid=True)
        for i, (x, z) in enumerate([(15, 180), (15, 187), (18, 194), (34, 194),
                                    (10, 218), (21, 225), (-176, 18), (-185, 28), (-208, 18)]):
            p('tent', x, z, i*37, 1.33, solid=True)
            p('sack', x+2, z+.9, i*19)
            p('basket', x+2.6, z+.54, 33)
            p('straw', x, z, i*37, 1.22, sink=.23)
            r.paint(*self.xy(x, z), 5, 'dirt', .68)
        for x, z in [(24, 190), (14, 229), (-185, 16)]:
            p('firepit', x, z, 0, 1.18, solid=True)
            p('cookpot', x, z, 21, 1.08)
            p('firewood', x+2.4, z+2, 15, 1.17, solid=True)
            p('seat', x-2, z, 85, 1.23, solid=True)
            r.meal(*self.xy(x-1, z+4), -7)
        p('stonewell', -26, 185, 0, 1.32, solid=True)
        for x, z in [(-209, -24), (-181, 39), (-14, 185), (40, 185), (52, 194),
                     (79, 207), (-117, 183), (-148, 220), (-60, 235), (107, 251)]:
            self.tree('oak', x, z, .92)
            r.knot(*self.xy(x, z), 7)
        self.mark('The Waiting Field', 20, 189, 'Visitors awaiting a hearing share bread and a fire beside the Harvest Road.')

    def staff(self):
        # Keep campaign principals, services and their quest bindings in the
        # campaign source. These residents offer directions and local colour.
        for row in (
            ('bennet', 'Bennet - Kingsguard', -2.15, 23, 'guard',
             'Keep the centre stones clear. When the bell rings the ushers bring the next family through.'),
            ('lois', 'Lois - Kingsguard', 2.15, 23, 'guard',
             'The gardens are open. Take either gallery at the back of the benches.'),
            ('hett', 'Hett - Kingsguard', -5, 71, 'guard',
             'The council sits to the west. A great many people come out of that room wanting a quiet turn by the pools.'),
            ('oswin', 'Oswin - Kingsguard', 5, 71, 'guard',
             'Aldren will hear you from the end of the carpet. Let the clerk finish reading first.'),
            ('cora', 'Cora Vale - Privy clerk', -35, 42, 'noble',
             'Each mark on the map is a crossing the Crown must keep passable. I have run out of blue pins again.'),
            ('rell', 'Rell - Envoys’ usher', 35, 44, 'noble',
             'We leave two empty places at supper. They always send more translators than they promise.'),
            ('frayne', 'Frayne - Warrant keeper', -35, 76, 'noble',
             'When the ink is dry I send the copy to the public index. No copying from memory, even for a king.'),
            ('sella', 'Sella - Carver', 37, 76, 'worker',
             'It takes two kitchens to feed a delegation. Mind the serving door behind you.'),
            ('maris', 'Maris - Fountain keeper', 70, 56, 'worker',
             'Those lilies open before the bells. The gardeners on the other side insist theirs are earlier.'),
            ('aulde', 'Aulde - Gardener', -84, 72, 'worker',
             'One cutting from the old orchard, and now the entire walk smells of cherry blossom.'),
            ('maive', 'Maive - Money changer', 34, -3, 'merchant',
             'You can tell a harbour purse by the salt in the seams. Lay the coins flat and I will weigh them.'),
            ('sel', 'Sel - Apothecary', 38, -58, 'merchant',
             'The apprentices grow their simples behind the chapel. Anything with a red string stays in the teaching room.'),
            ('frank', 'Frank - Saddler', -57, -52, 'merchant',
             'See the worn stitch by the buckle? It will take me less time to mend it than to tell the story.'),
            ('dory', 'Dory - Porter', -133, 101, 'worker',
             'If the inn is full, ask at the hospice. There is always another blanket in the airing room.'),
            ('ness', 'Ness - Coach driver', -132, -8, 'worker',
             'We leave by the west arch for Stoneford. You can go all the way round to the stables without leaving the wall.'),
            ('dace', 'Dace - West gate watch', -154, 5, 'guard',
             'The dispatch house is on your right. Leave your team with Gareth across the way.'),
            ('penn', 'Penn - North watch', 50, -154, 'guard',
             'Follow the diagonal road for North Stores. Keep the left wheel well in at the arch.'),
            ('ryder', 'Ryder - Harbour watch', 154, -6, 'guard',
             'The harbour road runs east. When the sea fog comes in, listen for the wheels on the paving.'),
            ('adela', 'Adela - Armourer', 132, -13, 'merchant',
             'I will match a buckle to a strap at a glance. Hold it up to the light.'),
            ('sayer', 'Sayer - Bow sergeant', 137, -48, 'guard',
             'Wait for the whistle before you cross. The far butts look empty until you hear the first shaft land.'),
            ('orm', 'Orm - Barracks corporal', 134, 73, 'guard',
             'We eat by companies. If the watch comes in late we save them the heels of the loaves.'),
            ('winn', 'Winn - Seal reader', 101, -117, 'noble',
             'The seal looks clean. Tilt the sheet a little and you can see where someone pressed it twice.'),
            ('catrin', 'Catrin - Court reader', -53, -121, 'noble',
             'If you cannot read your number, bring it here. I will call you when your turn comes.'),
            ('ess', 'Ess - South gate watch', -6, 157, 'guard',
             'The first street is Salt Row. Take the next turning for the cloth factors and the ration scales.'),
            ('leah', 'Leah - Market reeve', -16, 133, 'merchant',
             'Fruit spoils faster than cloth. Give the orchard carts room to turn.'),
            ('jacob', 'Jacob - Miller', -80, 218, 'worker',
             'With this wind I can grind enough by midday to feed two streets. Then the bakers get their turn.'),
            ('megan', 'Megan - Orchard hand', 51, 208, 'worker',
             'We send the best crates up to the palace and take the sweetest fruit home in our pockets.'),
            ('osric', 'Osric - Camp cook', 22, 187, 'worker',
             'Still waiting for a hearing? Bring a cup. There is barley in the pot and the night will be cold.'),
            ('grace', 'Grace - Traveller', -179, 14, 'worker',
             'I could see the high roofs from halfway down the road. My little boy counted the towers till he fell asleep.'),
        ):
            self.person(*row)


def build(r, center):
    """Append a graded Valecrown to this Streets instance and return global routes."""
    city = City(r, center)
    seed = r.seed
    r.seed = Random(93203)
    try:
        city.ramparts()
        city.palace()
        city.gardens()
        city.public_ways()
        city.registry()
        city.westgate()
        city.workshops()
        city.petition()
        city.collegium()
        city.garrison()
        city.market()
        city.farms()
        city.staff()
        # Reuse the campaign's tested Sorn encounter, including its actual
        # soffit and arrest desk, at (0,-148) relative to the relocated index.
        _court(City(r, city.xy(-SORN[0], -SORN[1]-148)))
    finally:
        r.seed = seed
    return city.data
