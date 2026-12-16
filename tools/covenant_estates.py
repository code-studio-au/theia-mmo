"""Outlying farms, working yards and haunted precincts in the Seven Roads.

The positive local Z axis leads to the lane. The clear centre of each front
court gives a sightline to the job, its workers or the occupied ruins.
"""
import math
from random import Random

from covenant_encounters import REGIONS, _group
from covenant_streets import shift


DESCRIPTIONS = {
    'grange': 'Grain farm with a mill, threshing yard, kitchen garden and poultry run.',
    'presshouse': 'Follow the fruit carts to the orchard, cider press and cooper’s yard.',
    'quarry': 'A working stone cut with a hoist, spoil yard and smithy.',
    'salvage': 'A timber crew is salvaging wagons and dressing new beams beside the bunkhouse.',
    'muster': 'A field kitchen, drill ground and pickets guard the supply wagons.',
    'abbey': 'Broken cloisters surround the old altar. The dead still keep the watch.',
    'barrows': 'A trail of fallen stones leads to a burial court patrolled by the dead.',
}


class Yard:
    def __init__(self, r, site, index):
        self.r, self.site, self.index = r, site, index
        self.yaw = site['yaw']
        self.kind = site['landmark']
        self.region = site['region']
        self.rng = Random(30841 + index)
        self.hand = -1 if self.region in (2, 4, 11) else 1
        self.site['seats'] = []
        self.site['groups'] = []

    def at(self, u, v):
        return shift(self.site['x'], self.site['z'], self.yaw, self.hand*u, v)

    def put(self, key, u, v, rotation=0, scale=1., **kw):
        return self.r.put(key, *self.at(u, v), self.yaw+self.hand*rotation, scale, **kw)

    def house(self, key, u, v, rotation, scale=1.):
        self.r.house(key, *self.at(u, v), self.yaw+self.hand*rotation, scale)

    def stock(self, kind, u, v, angle=0):
        self.r.stock(*self.at(u, v), self.yaw+self.hand*angle, kind)

    def seat(self, u, v):
        self.site['seats'].append([round(q, 2) for q in self.at(u, v)])

    def line(self, points, width=4, surface='dirt', strength=.78):
        self.r.path([self.at(*p) for p in points], width, surface, strength)

    def fence(self, start, end, kind='rails'):
        self.r.fence(self.at(*start), self.at(*end), kind)

    def group(self, u, v, dx, dz, mob, count, name, roam):
        _, low, high, *_ = REGIONS[self.region]
        number = 170000 + self.index*10 + len(self.site['groups'])
        level = round((high+low)/2) if self.site.get('inland') else low+1
        _group(self.r, number, *self.at(u, v), dx, dz, self.yaw, mob, count, level, name, roam)
        self.site['groups'].append(number)

    def hearth(self, u, v):
        self.put('firepit', u, v, 15, 1.28, sink=.09)
        self.put('cookpot', u, v, 35, 1.15, sink=.12)
        self.put('firewood', u+3, v-.4, 75, .78, solid=True)
        self.put('bucket', u+1.6, v+1, 0)
        self.put('seat', u-1.95, v, 93, 1.25)
        self.r.meal(*self.at(u, v-3.65), self.yaw+9)

    def gate(self):
        # Stop short of the middle. The road, NPCs and supply carts must fit.
        for side in (-1, 1):
            self.fence((side*4, 22), (side*15, 22), 'picket')
            self.put('lamp', side*4, 21.4, 0, 1.58, sink=.35)
            self.r.fringe(self.at(side*6, 22.7), self.at(side*15, 22.7))
        self.put('sign', 5.7, 23.4, -19, 1.17, sink=.2)
        self.put('hitch', -7, 19.4, 0, 1.08, sink=.32)
        self.seat(-1.95, 15.5)
        self.line([(0, 26), (0, 9), (-2, 0), (1, -12)], 5.3)

    def farm(self):
        orchard = self.kind == 'presshouse'
        self.gate()
        self.house('cottage' if not orchard else 'lean', -15, -14, 24, 1.24)
        self.house('mill' if not orchard else 'store', 3, -19, 4, 1.26)
        self.house('barn', 18, -11, -89, 1.06)
        self.put('stonewell', -6.4, -4, 16, 1.16, solid=True)
        self.line([(-15, -8), (-11, -4), (0, -8), (12, -10)])
        self.line([(0, 5), (9, 2), (13, -4)])
        self.line([(-15, -8), (-19, -3), (-19, 7)], strength=.45)
        # Cultivated rows, a wagon turning area and a smaller kitchen garden.
        self.r.field(*self.at(14, 10), 3 if orchard else 9, 3 if orchard else 9, self.yaw,
                     ['plum', 'apple', 'apricot'] if orchard else None)
        self.fence((22.4, 1), (22.4, 16.5))
        self.put('furrows', -13.6, 6.1, 2, .9, sink=.23)
        for i in range(6):
            for j in range(8):
                x = -17.9+i*1.63+self.rng.uniform(-.1, .1)
                self.put('cabbage' if i < 4 else 'sunflower', x, 2+j*1.17,
                         self.rng.randrange(360), self.rng.uniform(.92, 1.42), sink=.06)
        self.fence((-19.2, 12), (-8.5, 12))
        self.fence((-19.4, 11.9), (-19.4, .5))
        self.put('hayshed', -12, 16.8, -9, 1.19)
        self.put('haystack', -12.7, 17.2, 17, .92, solid=True)
        self.put('roundbale', -9.2, 15.3, 30)
        self.put('coop', -21.7, -7, 80, 1.18, solid=True)
        self.group(-21.8, -1.2, 2.5, 3.2, 'hen', 2, 'Yard Hen', 2.8)
        self.put('marketcart' if orchard else 'graincart', 5.8, -1.8, -38, 1.23, solid=True)
        self.stock('wine' if orchard else 'grain', 9.2, -5, 18)
        self.stock('produce', -8, -11)
        self.put('dryingrack', -12, -8, 3, 1.24)
        self.put('workbench', 8.2, -13.5, 64, 1.1, solid=True)
        self.put('grainbags', 4, -13, -15)
        self.put('laundry', -10, -17, 82)
        if orchard:
            for i in range(3):
                self.stock('wine', 12+i*3, -20, -8)
            self.put('tub', 6.7, -8, 0, 1.68)
        else:
            for i in range(4):
                self.put('roundbale', 12+i*2.1, -20, self.rng.randrange(90), 1.3)
        self.seat(-5, .5)
        self.seat(5, -9)

    def works(self):
        mine = self.kind == 'quarry'
        self.gate()
        self.house('smith' if mine else 'barn', -16, -11, 83, 1.03)
        self.house('store' if mine else 'cottage', -16, 6, 90, 1.1)
        self.put('warshelter', 14, 10, -35, 1.2)
        self.put('tent', 12, 16, -66, 1.85, solid=True)
        self.put('tent', 17, 12, -51, 1.63, solid=True)
        self.hearth(-8.4, 9)
        self.put('workbench', -9, -4, 87, 1.36, solid=True)
        self.put('grindstone', -9, -7, 100, 1.49)
        self.put('forgepit', -6.7, -10.5, 18, 1.18, solid=True)
        self.put('timberroof', -6.5, -10.5, -9, 1.28)
        self.put('dryingrack', -19, 13, 51, 1.16)
        self.stock('grain', 8.2, 11.4)
        self.stock('cargo', -16, 14)
        self.line([(-10, 4), (0, 4), (9, 5), (16, -2)], 5.1)
        self.line([(-11, -8), (0, -5), (14, -9)], 6.2, 'rock' if mine else 'dirt')
        if mine:
            self.house('hoist', 2, -17, -7, 1.03)
            self.put('derrick', 16.8, -12, -18, 1.16, solid=True)
            for i in range(7):
                self.put('boulder', 7+i*2.5, -21+i*.92, i*51, self.rng.uniform(1.3, 2.5),
                         solid='rock', sink=1.17)
            for i in range(3):
                self.put('orecart', 9+i*3.4, -1.3, 12*i-15, 1.32, solid=True)
                for n in range(7):
                    self.put('ore', 9+i*3.4+self.rng.uniform(-1, 1), 1+n*.3, 45*n, 1.45, sink=.08)
        else:
            self.put('watch', 4, -18, -6, 1.36, solid=True)
            self.put('smashcart', 13, -5, 48, 1.09, solid=True)
            self.put('wagon', 7, 4, 26, 1.27, solid=True)
            for i in range(5):
                self.stock('timber', 10+i*2.5, -15, 91)
                self.put('stump', 12+i*2.5, -9, 58*i, 1.65, sink=.4)
            self.put('hayshed', -5, -18, 13, 1.12)
            self.put('firewood', -5, -18, 10, 1.58, solid=True)
        self.seat(-5.8, -3)
        self.seat(6.5, -6)

    def muster(self):
        self.gate()
        self.house('hall', -2, -18, 0, 1.25)
        self.put('watch', 18, 10, -63, 1.43, solid=True)
        self.put('platform', -19, 11, 61, 1.62, solid=True)
        for side in (-1, 1):
            self.fence((side*24, -13), (side*24, 11), 'timbers')
            self.fence((side*8, -21), (side*16, -21), 'timbers')
            for n in range(3):
                self.put('tent', side*17, -14+n*6.3, -side*79, 2.01, solid=True)
            self.stock('cargo', side*11, -13.3, 13*side)
            self.put('wagon', side*11, 12.7, -26*side, 1.16, solid=True)
            self.put('post', side*6, -7, 0, 1.7)
        self.line([(-13, -11), (-11, -3), (-10, 5), (0, 6), (10, 5), (12, -12)], 4.)
        self.hearth(-8, 2)
        self.put('warshelter', -8, -.5, 14, 1.24)
        self.stock('wine', -13, 5)
        self.put('board', 6, 7, -31, 1.45, solid=True)
        self.put('workbench', 11, 4, -84, 1.24, solid=True)
        self.put('grainbags', 13, 3, 34)
        self.put('forgepit', 8.5, -.9, -4, 1.11, solid=True)
        self.put('timberroof', 8.2, -.9, -4, 1.27)
        self.put('pennants', .1, 7.1, 0, 1.26, level=self.r.ground(*self.at(0, 7.1))+3.8)
        for side in (-1, 1):
            self.put('lamp', side*6.3, 7.1, 0, 1.45)
        self.seat(-5.1, 5.5)
        self.seat(5.8, -3)

    def ruin(self):
        barrow = self.kind == 'barrows'
        self.line([(0, 26), (0, 10), (1, 0), (0, -16)], 5., 'rock', .57)
        # The open stone arch has separate piers, no invisible wall across its mouth.
        self.put('abbeyarch', 0, 18, 0, 2.12, sink=.22)
        for side in (-1, 1):
            self.r.box('arch', *self.at(side*3.6, 18), self.yaw, 1.35, 9.1, 2.6)
            self.put('abbeywall', 10*side, 18, side*7, 2.25, sink=.5, solid=True)
            self.put('abbeycorner', 19*side, 15, -side*48, 1.54, sink=.47, solid=True)
            self.put('gap' if side < 0 else 'ruin', 18*side, -13, -side*26, 1.95, sink=1, solid=True)
            for i in range(4):
                key = 'rune' if barrow else 'abbeycolumn'
                self.put(key, 14*side, 8-i*4.7, 90*side+i*9, self.rng.uniform(1.4, 2.12),
                         solid=True, sink=self.rng.uniform(.2, 1.12))
                self.put('rubble', 18*side, 9-i*5, 52*i, self.rng.uniform(1, 2.5), sink=.1)
                self.r.knot(*self.at(side*17, 10-i*5), 6, ('fern','shrub','lily','grasses'), 3.)
            for i in range(4):
                self.put('abbeywall', side*(5+4.5*i), -21+abs(i-1), side*14, 1.5, sink=.4, solid=True)
        self.put('bloodshrine' if barrow else 'fallenstatue', 0, -14, -5, 1.43 if barrow else 6.2,
                 solid=True, sink=.21)
        if barrow:
            self.put('cliffarch', 0, -20, 0, 1.21, sink=1.8)
            for side in (-1, 1):
                self.r.box('crag', *self.at(11.7*side, -20), self.yaw, 6, 10, 10)
        else:
            self.put('ruinarch', -8.4, -13, 7, 1.73, solid=True, sink=.6)
            self.put('abbeycorner', 8, -13, -12, 1.62, solid=True, sink=.5)
        self.put('smashcart', 8.4, 12, 48, 1.2, solid=True)
        self.put('fallenstatue', -10, 11, -45, 2.8, sink=.37)
        self.group(-7, 1, 4.1, 6, 'skeleton', 4, 'Barrow Sentry' if barrow else 'Silent Sexton', 2.2)
        self.group(7, 0, 4, 6, 'zombie', 3, 'Grave Tender' if barrow else 'Unquiet Penitent', 2.)
        self.group(0, -7, 2.2, 2.4, 'skeleton', 1, 'Ossuary Keeper', 1.3)

    def draw(self):
        self.r.clear(*self.at(0, 0), 44)
        if self.kind in ('abbey', 'barrows'):
            self.ruin()
        elif self.kind in ('grange', 'presshouse'):
            self.farm()
        elif self.kind == 'muster':
            self.muster()
        else:
            self.works()
        for i in range(10):
            angle = math.tau*(i+self.rng.random()*.67)/10
            u, v = 30*math.cos(angle), 30*math.sin(angle)
            if abs(u) < 6 and v > 0:
                continue
            species = ('pine', 'birch') if self.region == 4 else (
                ('silver', 'gold') if self.region in (10, 11) else ('beech', 'chestnut', 'lime'))
            if i % 3:
                self.r.tree(self.rng.choice(species), *self.at(u, v), self.rng.uniform(.8, 1.28))
            self.r.knot(*self.at(u, v), 8, ('fern','grasses','aster','lily'), 2.6)
        self.site['view'] = f'estate-{self.region}-{self.kind}'
        self.r.view(self.site['view'], *self.at(-20, 42), *self.at(2, -4), 18, 2.8)


def estates(scene, sites):
    for i, site in enumerate(scene.waysides):
        if site['landmark'] in ('ruined', 'ford', 'pyre'):
            yard = Yard(scene, site, 100+i)
            x, z = yard.at(0, -9)
            scene.clear(x, z, 9)
            yard.group(0, -9, 3.5, 3.5, 'skeleton', 2, 'Restless Wayfarer', 1.3)
    for i, site in enumerate(sites):
        Yard(scene, site, i).draw()
    scene.waysides.extend(sites)
