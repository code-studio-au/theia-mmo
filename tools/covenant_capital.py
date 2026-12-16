"""Valecrown's six outer wards around the audience quarter.

The public index, barracks supplies and courier testimony link these streets
to the Human campaign. Distances are metres east and south of the inner court.
"""
from random import Random

import numpy as np

from covenant_seats import gate, spire, statue
from covenant_streets import samples, shift


def at(u, v):
    return 5890 + u, 4878 + v


# Keep these particular Fantasy Kingdom pieces with their original prefab
# pivots, just as the inner wall uses the basement level of its house kits.
KINGDOM = {name: 'kingdom/SM_' + model for name, model in {
    'almonry': 'Bld_Preset_Church_01_A_Optimized',
    'tallhouse': 'Bld_Preset_House_01_A_Optimized',
    'steward': 'Bld_Preset_House_09_C_Optimized',
    'croft': 'Bld_Preset_Hut_01_Optimized',
    'shed': 'Bld_Preset_Hut_02_Optimized',
    'greenhall': 'Bld_Preset_House_05_Optimized',
    'bluehall': 'Bld_Preset_House_07_Optimized',
    'weaver': 'Bld_Preset_House_09_B_Optimized',
    'tenement': 'Bld_Preset_House_Archway_02_Optimized',
    'marquee': 'Bld_Tent_Large_01',
    'trim': 'Env_Hedge_01',
    'bellows': 'Prop_Bellows_01',
    'anvil': 'Prop_Anvil_02',
    'books': 'Prop_Books_01',
    'map': 'Prop_Map_01',
    'outfits': 'Prop_Clothes_Rack_01_Preset_01',
    'counter': 'Prop_Market_Stall_03',
    'angel': 'Prop_Statue_Angel_01',
    'champion': 'Prop_Statue_Hero_01',
    'council': 'Prop_Table_War_Preset_01',
    'standard': 'Prop_Flag_02',
}.items()}

STREETS = (
    ('Westgate Exchange', 6, [(-111, -110), (-111, 0), (-111, 105)]),
    ('The Weighhouse', 6, [(-111, 105), (0, 105), (108, 105)]),
    ('Garrison Green', 6, [(108, 105), (108, 0), (108, -110)]),
    ('Royal promenade', 7, [(108, -110), (0, -110), (-111, -110)]),
    ('Coppersmith Row', 4, [(-111, -55), (-138, -55), (-138, -13)]),
    ('Carters Lane', 4, [(-111, 41), (-142, 41), (-142, 81), (-111, 81)]),
    ('Court of Petitions', 5, [(-95, -110), (-95, -136), (-24, -136), (-24, -110)]),
    ('Collegium cloister', 5, [(58, -110), (58, -136), (108, -136), (108, -110)]),
    ('Quartermasters Walk', 4, [(108, -69), (131, -69), (131, -25), (108, -25)]),
)

# Staff stand just inside the relevant yards, with open approaches from
# their street. The scene supplies these to the ordinary dialogue bindings.
PEOPLE = (
    ('Westgate Exchange', -118, -13, 265), ('Westgate Exchange', -104, 10, 85),
    ('Coppersmith Row', -126, -59, 180), ('Coppersmith Row', -105, -73, 91),
    ('The Weighhouse', -27, 99, 175), ('The Weighhouse', 36, 110, 5),
    ('Court of Petitions', -62, -132, 4), ('Court of Petitions', -30, -104, 14),
    ('The Collegium', 61.5, -124, 90), ('The Collegium', 98, -114, 174),
    ('Garrison Green', 113, -52, 93), ('Garrison Green', 102, 43, 271),
)

WARD_VIEWS = {
    'Westgate Exchange': ('westgate', (-155, 2), (-90, 0), 3.3, 9.2),
    'Coppersmith Row': ('coppersmith', (-111, -47), (-130, -80), 3.1, 9.4),
    'The Weighhouse': ('weighhouse', (-42, 104), (-1, 99), 2.1, 4.5),
    'Court of Petitions': ('petitions', (-58, -108), (-58, -149), 2.2, 11.6),
    'The Collegium': ('collegium', (61, -112), (82, -122), 5.8, 6.4),
    'Garrison Green': ('garrison', (107, 63), (126, 26), 3.1, 4.8),
}
VIEWS = {
    **WARD_VIEWS,
    'Above Carters Lane': ('carters', (-161, 67), (-105, 4), 39, 6),
    'Westgate rooftops': ('roofline', (-112, 6), (-98, -70), 31, 10),
    'Royal promenade': ('beacons', (36, -154), (-47, -108), 24, 9),
    'The palace quarter': ('highcourt', (-68, 67), (20, -30), 34, 12),
}


class Wards:
    def __init__(self, scene):
        self.r = scene

    def put(self, name, u, v, turn=0, size=1., **options):
        return self.r.put(KINGDOM.get(name, name), *at(u, v), turn, size, **options)

    def house(self, name, u, v, turn, size=1.):
        if name in KINGDOM:
            basement = -self.r.models[KINGDOM[name]]['bounds'][0][1]
            self.r.paint(*at(u, v), 7*size, 'rock', .66)
            self.put(name, u, v, turn, size, sink=basement*size+.07, solid=(.78, .75))
        else:
            self.r.house(name, *at(u, v), turn, size)

    def frontages(self, lots):
        for name, u, v, turn, size in lots:
            self.house(name, u, v, turn, size)

    def goods(self, u, v, turn, goods):
        self.r.stock(*at(u, v), turn, goods)

    def covered_lane(self, u, v, turn, size=1.45):
        # The ground-floor opening traverses local X. Two shops support the
        # rooms overhead. Give the footway its own clearance through the arch.
        self.put('tenement', u, v, turn, size, sink=1.28*size)
        x, z = at(u, v)
        for side in (-1, 1):
            self.r.box('arcade shop', *shift(x, z, turn, 0, 3.7*size*side),
                       turn, 6.2*size, 6.*size, 3.5*size)
        self.r.box('overstreet', x, z, turn, 6.2*size, 2.8*size, 5.*size,
                   self.r.ground(x, z) + 3.7*size)

    def desk(self, u, v, turn):
        # A working scribe's copy table. Follow the actual table surface.
        y = self.put('table', u, v, turn, 1.16, solid=True)
        for name, x, z, angle in [('map', -.41, .02, -7), ('books', .82, .03, 90),
                                  ('lantern', .37, -.24, 12)]:
            a, b = shift(u, v, turn, x, z)
            self.put(name, a, b, turn+angle, level=y-.008)
        self.put('seat', *shift(u, v, turn, 0, -1.06), turn, 1.05)

    def grove(self, points, species='lime'):
        for i, (u, v) in enumerate(points):
            self.r.tree(species, *at(u, v), 1.09+.09*(i%3))
            self.r.knot(*at(u, v), 5, ('rose', 'lily', 'aster', 'grasses'), 1.44)

    def streets(self):
        r = self.r
        # Reserve the blocks between the roads as well as the fronts.
        for u in (-119, -60, 0, 60, 119):
            for v in (-126, -67, -8, 51, 97):
                if abs(u) == 119 or v in (-126, 97):
                    r.clear(*at(u, v), 49)
        lanes = []
        for name, width, points in STREETS:
            road = [at(u, v) for u, v in points]
            path = dict(id=10000+len(r.zone['paths']), name=name, kind='road',
                        width_metres=width, points=[r.ground.feet(x, z) for x, z in road])
            r.zone['paths'].append(path)
            r.roads.append(path)
            lanes.extend(samples(road, .55))
            r.path(road, width*.85, 'rock', .87)
            r.paving(road, width/4.6)
        r.lanes = np.vstack((r.lanes, lanes))
        for u, v, turn in [(-111, -31, 90), (-111, 63, 90), (52, -110, 0), (108, -34, 90)]:
            self.covered_lane(u, v, turn)
        # The crown's stone customs arch is wider than the carriage road.
        gate(r, *at(-145, 1.5), 270, s=2.82, pillar=1.53, depth=1.94)
        for side in (-1, 1):
            spire(r, *at(-145, 1.5+side*10), 2.44, 2, side<0)
            for front in (-1, 1):
                self.put('standard', -145+front*3.26, 1.5+side*10, front*90, 1.05, sink=-3.5)
            r.paving([at(-151, 1.6+side*1.85), at(-126, side*1.85), at(-92, side*1.85)], 1.28)
        for u, v, turn in [(-130, 0, 90), (-111, 17, 0), (-111, -83, 0),
                           (-77, 105, 90), (-10, 105, 90), (62, 105, 90),
                           (16, -110, 90), (-77, -110, 90), (108, 54, 0), (108, -82, 0)]:
            r.bunting(*at(u, v), turn, 1.18)

    def westgate(self):
        r, p = self.r, self.put
        self.frontages([
            ('barn', -127, -30, 90, 1.12), ('inn', -127, 23, 88, 1.23),
            ('turret', -136, 12, 96, 1.21), ('bluehall', -94, -12, -87, 1.18),
            ('store', -95, 10, -95, 1.1), ('shelter', -95, -44, -84, 1.12),
            ('loft', -130, -45, 99, 1.), ('dormer', -126, 56, 89, 1.17),
            ('lean', -126, 71, 94, 1.12), ('hall', -94, 60, -92, 1.19),
            ('weaver', -94, 77, -87, 1.06), ('chapel', -133, 95, 16, 1.58),
            ('croft', -143, 115, 141, 1.12), ('tallhouse', -130, 115, 171, 1.09),
            ('steward', -115, 116, 179, 1.16), ('shed', -101, 116, -165, 1.24),
        ])
        r.paint(*at(-122, -14), 13, 'dirt', .82)
        for i in range(3):
            p('hitch', -121, -13-3.7*i, size=1.08, sink=.33)
            p('hay', -124, -13-3.7*i, 19*i, 1.04)
            p('bucket', -122, -14-3.7*i, 41*i)
        p('haystack', -130, -15, 17, 1.27, solid=True)
        self.goods(-134, -19, 17, 'grain')
        p('coach', -133, -9, 61, 1.14, solid=True)
        p('wagon', -125, -8, 84, 1.14, solid=True)
        p('board', -101, 7, -74, 1.13, solid=True)
        self.desk(-101, 13, 94)
        p('sign', -118, 6, 34, 1.28, sink=.34)
        p('stonewell', -135, 33, 75, 1.16, solid=True)
        for u, v, turn in [(-121, 12, 14), (-127, 36, 7), (-120, 32, 87), (-99, 47, 36)]:
            r.meal(*at(u, v), turn)
        for u, v, turn in [(-138, 52, 8), (-135, 72, 8), (-104, 76, 172)]:
            p('cart', u, v, turn, 1.12, solid=True)
            self.goods(u+2.5, v, turn, 'cargo')
        for u, v in [(-120, 48), (-130, 62), (-90, 44)]:
            p('laundry', u, v, 63, 1.21, sink=.06)
            p('tub', u+.81, v+.8)
        self.grove([(-104, -42), (-104, 31), (-136, 22), (-135, 47), (-133, 63),
                    (-104, 54), (-118, 73), (-126, 89), (-142, 91)], 'cherry')
        # The alms kitchen serves carters, beyond the end of the market.
        r.paving([at(-111, 105), at(-125, 106), at(-141, 107)], .86)
        r.path([at(-111, 105), at(-141, 107)], 3, 'rock')
        for u, v, turn in [(-137, 111, 6), (-144, 103, 66), (-125, 100, 25)]:
            r.meal(*at(u, v), turn)
            r.planter(*at(u+2, v))
        self.goods(-105, 112, 11, 'grain')
        self.goods(-122, 113, -6, 'produce')
        p('well', -141, 98, 8, 1.12, solid=True)
        p('board', -117, 110, 175, 1.09, solid=True)

    def artisans(self):
        r, p = self.r, self.put
        self.frontages([
            ('smith', -127, -72, 7, 1.15), ('smith', -94, -64, -84, 1.12),
            ('greenhall', -94, -83, -93, 1.04), ('dormer', -95, -97, -81, 1.1),
            ('weaver', -124, -96, 172, 1.22), ('loft', -142, -75, 92, 1.33),
            ('cottage', -142, -61, 85, 1.1), ('archive', -124, -121, -8, 1.16),
            ('turret', -139, -121, 11, 1.26), ('shelter', -133, -138, 46, 1.05),
        ])
        # The Kingdom mill has detached sails. Use the intact Meadow mill.
        self.house('mill', -141, -95, 14, 1.67)
        for i in range(4):
            self.goods(-145+4*i, -104, 9, 'grain')
        p('graincart', -133, -87, -85, 1.14, solid=True)
        self.goods(-127, -85, 13, 'timber')
        for u, v, turn in [(-132, -62, 3), (-101, -68, -85)]:
            p('forgepit', u, v, turn, 1.09, solid=True, sink=.1)
            p('bellows', *shift(u, v, turn, 3.76, -.5), turn, 1.1, solid=True)
            p('anvil', *shift(u, v, turn, 2., 1.65), turn, 1.21, solid=True)
            p('bucket', u-.7, v+1.7, turn)
        for u, v, turn in [(-121, -61, 11), (-119, -46, 87), (-103, -94, 100)]:
            p('workbench', u, v, turn, 1.08, solid=True)
            p('firewood', *shift(u, v, turn, 2.75, -.5), turn, 1.08, solid=True)
            p('grindstone', u-.9, v+.92)
        p('orecart', -104, -50, -12, 1.18, solid=True)
        self.goods(-128, -50, -6, 'cargo')
        for i in range(5):
            p('ore', -104+.44*i, -53+.18*(i%2), i*51, 1.54, sink=.08)
        self.grove([(-100, -34), (-121, -81), (-133, -122), (-105, -88), (-132, -145)])

    def weighhouse(self):
        r, p = self.r, self.put
        self.frontages([
            ('inn', -93, 92, 13, .91), ('turret', -83, 117, 181, 1.3),
            ('hall', -66, 117, 175, 1.08), ('weaver', -43, 117, 184, 1.16),
            ('greenhall', -29, 117, 173, 1.16), ('store', -12, 117, 181, 1.15),
            ('weaver', 13, 116, 178, 1.25), ('hall', 32, 117, 186, 1.22),
            ('dormer', 49, 117, 187, 1.13), ('bluehall', 64, 117, 175, 1.03),
            ('lean', 82, 116, 179, 1.19), ('archive', 98, 116, 177, 1.04),
        ])
        p('jets', -52, 91, 0, 1.58, solid=True)
        p('rosette', -52, 91, 0, 1.22, sink=.23)
        for u in (-58, -46):
            p('seat', u, 91, 90, 1.18, solid=True)
            p('seat', u, 94, 90, 1.18, solid=True)
        for i, u in enumerate((-75, -66, -36, -26, -16, 15, 25, 35, 47, 57)):
            kind = ('counter', 'greengrocer', 'awning', 'canvas', 'stall')[i%5]
            turn = (90 if kind=='stall' else 0) + (3 if i%2 else -3)
            p(kind, u, 92, turn, 1.24, sink=.05, solid=(.85, .76))
            if i in (2, 3, 5, 7):
                p('outfits', u+2.3, 95, -23, 1.04, solid=True)
                p('basket', u, 94.5)
            else:
                self.goods(u+2.18, 95, 5, ('grain', 'wine', 'produce')[i%3])
            r.planter(*at(u-2.21, 95))
        p('marketcart', 87, 95, -105, 1.23, solid=True)
        p('wagon', 97, 99, 87, 1.03, solid=True)
        for u in (-89, -67, -35, 22, 47, 75):
            r.meal(*at(u, 111), u%13-6)
        self.grove([(-120, 102), (-82, 89), (-40, 91), (-19, 116),
                    (8, 113), (59, 111), (79, 93), (93, 94)])

    def petitions(self):
        r, p = self.r, self.put
        self.frontages([
            ('archive', -72, -94, 182, 1.33), ('turret', -40, -93, 176, 1.46),
            ('weaver', -24, -94, 186, 1.13), ('archive', -12, -95, 174, 1.05),
            ('manor', -58, -150, 0, 1.21), ('hall', -88, -150, 8, 1.26),
            ('hall', -28, -150, -7, 1.22), ('cottage', -13, -138, -54, 1.07),
            ('greenhall', -109, -148, 14, 1.18), ('lean', -120, -141, 24, .89),
            ('dormer', -108, -126, -4, 1.08),
        ])
        # A pair of public writ houses look onto a paved court. The two
        # belfries flank the northern audience hall beyond the colonnade.
        r.paint(*at(-58, -122), 22, 'rock', .93)
        r.paving([at(-58, -110), at(-58, -140)], 1.36)
        for side in (-1, 1):
            u = -58 + 16*side
            spire(r, *at(u, -148), 2.82, 2, True)
            self.house('bluehall', u, -122, -side*90, 1.15)
            statue(r, *at(-58+7*side, -128), -side*44, KINGDOM['angel'], 1.61)
            self.desk(u-10*side, -118, -side*90)
            p('board', u-9*side, -113.9, -side*85, 1.13, solid=True)
            p('standard', u, -144.23, 0, 1.12, sink=-4.)
            for z in (-125, -120):
                p('trim', u+10*side, z, 90, 1.02, sink=.16, solid=True)
        gate(r, *at(-58, -114), 0, s=1.96, pillar=1.53, depth=1.94)
        p('regent', -14, -118, 33, 1.81, solid=True, sink=.18)
        p('rosette', -14, -118, 0, 1.08, sink=.23)
        self.desk(-29, -100, 176)
        self.grove([(-86, -115), (-86, -130), (-46, -99), (-17, -130),
                    (-34, -130), (-34, -115), (-8, -101), (-105, -136)])
        for u, v in [(-38, -100), (-11, -102), (-88, -119), (-82, -124), (-34, -124)]:
            p('seat', u, v, 90 if v < -110 else 0, 1.21, solid=True)

    def collegium(self):
        r, p = self.r, self.put
        self.frontages([
            ('archive', 18, -95, 176, 1.14), ('manor', 36, -95, 179, 1.12),
            ('greenhall', 68, -94, 187, 1.13), ('turret', 92, -96, 168, 1.28),
            ('inn', 25, -121, -7, .94), ('store', 41, -121, 9, .98),
            ('hall', 79, -149, 3, 1.1), ('archive', 105, -151, -9, 1.23),
            ('weaver', 124, -145, -22, 1.15), ('dormer', 134, -125, -23, 1.12),
            ('hall', 119, -123, -82, 1.03), ('chapel', 69, -123, -90, 1.11),
            ('archive', 96, -124, -86, 1.14),
            ('almonry', 132, -102, -97, 1.33),
        ])
        p('cupola', 90, -148, 0, 1.78, solid=True)
        p('cupola', 96, -148, 0, 1.23, solid=True)
        p('fountain', 82, -122, 11, 1.21, sink=.21, solid=True)
        p('rosette', 82, -122, 0, 1.09, sink=.23)
        p('bell', 139, -99, -68, 1.17, solid=True, sink=.48)
        p('board', 122, -102, -100, 1.14, solid=True)
        r.paving([at(108, -105), at(124, -104)], .89)
        r.fringe(at(126, -96), at(137, -96))
        for u in (76, 88):
            for v in (-129, -115):
                p('trim', u, v, 0, 1.03, sink=.08, solid=True)
            p('seat', u, -122, 90 if u == 76 else 270, 1.2, solid=True)
        for u, v, turn in [(67, -116, -87), (96, -116, 5), (99, -132, 179),
                           (37, -106, 2), (23, -102, -3), (120, -108, 3)]:
            self.desk(u, v, turn)
        self.grove([(12, -103), (27, -103), (69, -132), (82, -132),
                    (84, -114), (98, -103), (121, -97), (125, -132)])
        for u, v, turn in [(9, -118, 53), (37, -134, 113), (47, -145, 139)]:
            p('sign' if u==9 else 'lamp', u, v, turn, 1.41, sink=.34)
            r.knot(*at(u, v), 12, ('aster', 'rose', 'lily', 'grasses'), 1.65)

    def garrison(self):
        r, p = self.r, self.put
        self.frontages([
            ('smith', 125, -84, -82, 1.17), ('shelter', 95, -73, 97, 1.06),
            ('hall', 94, -54, 91, 1.16), ('turret', 94, -32, 89, 1.21),
            ('greenhall', 94, -14, 86, 1.02), ('archive', 94, 14, 91, 1.04),
            ('barn', 94, 63, 87, 1.16), ('dormer', 121, -12, -87, 1.17),
            ('bluehall', 119, 95, -98, 1.18), ('turret', 119, 75, -101, 1.08),
        ])
        gate(r, *at(126, 0), 90, s=2.72, pillar=1.53, depth=1.94)
        for sign in (-1, 1):
            spire(r, *at(131, 10*sign), 2.33, 2, sign>0)
            statue(r, *at(118, sign*7), -88, KINGDOM['champion'], 1.35)
            p('standard', 127.89, 10*sign, -90, 1.02, sink=-3.4)
        for v in (-61, -48):
            p('marquee', 121, v, -90, .81, solid=(.68, .68))
        r.paint(*at(121, 34), 17, 'dirt', .75)
        r.paint(*at(121, -49), 16, 'dirt', .86)
        p('marquee', 122, 24, -94, .93, solid=(.68, .68))
        p('council', 115, 25, 39, 1.13, solid=True)
        p('board', 116, -49, -88, 1.12, solid=True)
        p('bell', 96, 37, 49, 1.29, solid=True, sink=.48)
        for i in range(4):
            # Empty hooks mark the shortage in the garrison register.
            u = 114.5 + 2.48*i
            p('hitch', u, 53, 90, .84, sink=.27)
            if i in (0, 3):
                self.goods(u, 57, 10, 'grain')
            p('tent', 137, -63+i*10, -84, 1.79, solid=True)
            p('hitch', 126, 35+i*3.1, 0, 1.04, sink=.29)
        r.bunting(*at(119, 32), 0, 1.09)
        p('graincart', 98, 48, 176, 1.06, solid=True)
        for u, v, turn in [(99, 42, 83), (101, 57, 8), (119, 68, 12),
                           (100, -73, 89), (138, -24, 21)]:
            self.goods(u, v, turn, 'cargo')
        for u, v, turn in [(116, -16, 89), (101, -44, 50), (138, -38, 89)]:
            r.meal(*at(u, v), turn)
        self.grove([(103, 31), (114, 87), (104, 75), (95, -23),
                    (114, -86), (133, -83), (128, 46), (126, 63)])

    def finish(self):
        r = self.r
        for u, v in [(-99, 36), (-121, 34), (-105, 85), (-77, 116),
                     (-51, 115), (-86, -105), (49, -96), (103, 22),
                     (115, 67), (39, -93), (123, -97), (105, -125)]:
            r.knot(*at(u, v), 9, ('rose', 'orchid', 'grasses', 'lily'), 2.6)
        # Matching tubs on each side of a lamp continue the inner avenue
        # along the four promenades. Leave shop doors and crossing streets open.
        for u, v, turn in [
            (-116, -101, 90), (-106, -94, 90), (-116, -70, 90), (-106, -60, 90),
            (-116, -42, 90), (-106, -20, 90), (-116, 28, 90), (-106, 39, 90),
            (-116, 52, 90), (-106, 88, 90), (-116, 97, 90), (-99, 100, 0),
            (-85, 100, 0), (-57, 110, 0), (-47, 100, 0), (-39, 110, 0),
            (-20, 100, 0), (14, 100, 0), (29, 110, 0), (39, 100, 0),
            (54, 110, 0), (71, 100, 0), (95, 110, 0), (103, 92, 90),
            (113, 79, 90), (103, 66, 90), (113, 41, 90), (103, 15, 90),
            (113, -12, 90), (103, -26, 90), (113, -64, 90), (103, -71, 90),
            (113, -96, 90), (90, -105, 0), (72, -105, 0), (33, -114, 0),
            (-12, -105, 0), (-36, -105, 0), (-51, -105, 0), (-66, -105, 0),
            (-83, -115, 0), (-101, -105, 0),
        ]:
            self.put('lamp', u, v, turn, 1.44, sink=.36)
            for side in (-1, 1):
                r.planter(*shift(*at(u, v), turn, side*.81, 0))
        r.capital_people = [(district, *at(u, v), yaw) for district, u, v, yaw in PEOPLE]
        for name, origin, subject, eye, height in VIEWS.values():
            r.view(name, *at(*origin), *at(*subject), eye, height)


def expand_capital(scene):
    """Finish the old approaches after reserving camps, before planting the wilds."""
    original = scene.seed
    scene.seed = Random(144507)
    try:
        city = Wards(scene)
        city.streets()
        city.westgate()
        city.artisans()
        city.weighhouse()
        city.petitions()
        city.collegium()
        city.garrison()
        city.finish()
    finally:
        scene.seed = original
