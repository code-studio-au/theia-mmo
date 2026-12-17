"""Sylvaren's civic canopy, trade routes and woodland edge.

The Aelari settlement register and First Hunt scripts supply the functions
and named residents. These streets and their dialogue do not start quests,
duplicate Talan or Maerin, or change the player's permission to enter a ward.
Coordinates are metres east and south of the market crossing.
"""
import math

from covenant_royal_city import ALIASES
from covenant_streets import samples, shift


ARRIVAL = (0, 35)
ELVEN = {key: 'elven/SM_' + stem for key, stem in {
    'tile': 'Bld_Floor_01',
    'arcade': 'Bld_Wall_Arch_Large_01',
    'window': 'Bld_Wall_Window_02',
    'roof': 'Bld_Roof_Concave_Corner_01',
    'slender': 'Bld_Pillar_01',
    'openarch': 'Bld_Arch_03',
    'rail': 'Bld_Railing_01',
    'silks': 'Bld_Flag_Wall_01',
    'tabletop': 'Prop_Table_01',
    'bed': 'Prop_Bed_01',
    'lattice': 'Prop_Trellis_01',
    'dial': 'Prop_Sun_Dial_01',
    'crane': 'Bld_Crane_01',
}.items()}
MOSS = 'enchanted/SM_Env_Moss_Lumps_02'
PARASOL = 'enchanted/SM_Env_Mushroom_04'
UNDERSTORY = ('elven/SM_Env_Grass_03', 'fern', 'violet', 'aster', 'lily', 'orchid')
MEADOW = ('grasses', 'posy', 'lily', 'sunflower', 'aster')
NURSERY = ('reed', 'lily', 'aster', 'fern', 'elven/SM_Env_Fern_01')


class _Crown:
    def __init__(self, d):
        self.d, self.r = d, d.r
        self.y = d.r.ground(*d.center)

    def put(self, key, x, z, yaw=0, scale=1., **kw):
        # The ward post has automatic lights in the Seven Roads. Choose the
        # lit posts explicitly here so a move of the whole city is harmless.
        if key == 'ward':
            key = 'elven/SM_Prop_Lamp_Post_02'
        return self.d.put(ELVEN.get(key, ALIASES.get(key, key)), x, z, yaw, scale, **kw)

    def box(self, label, x, z, yaw, w, h, depth, base=None):
        self.r.box(label, *self.d.xy(x, z), yaw, w, h, depth, base)

    def light(self, x, z, height, power=47000, reach=8):
        a, b = self.d.xy(x, z)
        self.r.light(a, self.y+height, b, power, reach)

    def ward(self, x, z, yaw, size=1.24, lit=False):
        self.put('ward', x, z, yaw, size, sink=.09)
        self.d.beds(x, z, 5, UNDERSTORY, 1.05)
        if lit:
            self.light(x, z, 3.23*size)

    def hall_tree(self, x, z, yaw, size):
        self.put('treehall', x, z, yaw, size, pivot=True)
        self.r.trunk('treehall', *self.d.xy(x, z), min(3.8, 1.76*size), 7.8*size)
        self.put(MOSS, x, z, yaw, size*1.37, sink=.54*size)
        self.d.beds(x, z, 10, UNDERSTORY, size*3.14)

    def pavilion(self, x, z, size, high=False, yaw=0):
        """Separate the columns of each open pavilion from its walkable centre."""
        model = 'spire' if high else 'gazebo'
        self.put(model, x, z, yaw, size, sink=.04*size)
        # These are the surveyed radii of the twelve or eight pillar feet.
        offsets = range(15, 360, 30) if high else (27, 63, 117, 153, 207, 243, 297, 333)
        radius, width = (2.72, .36) if high else (1.63, .36)
        for angle in offsets:
            turn = yaw+angle
            self.box('pavilion foot', *shift(x, z, turn, 0, radius*size), turn,
                     width*size, (4.9 if high else 2.4)*size, .34*size)
        self.put('rosette', x, z, yaw, size*(.57 if high else .38), sink=size*(.174 if high else .111))

    def way(self, name, points, width=5, paved=False):
        self.d._road(name, points, width, paved)

    def avenues(self):
        d = self.d
        n = d.radius
        self.way('Lower Walk', [(-n, 0), (0, 0), (n, 0)], 8, True)
        self.way('Court of Boughs', [(0, -n), (0, 0), (0, n)], 9, True)
        self.way('The Covered Load', [(0, -192), (-57, -182), (-106, -157), (-153, -119),
                                     (-181, -72), (-194, -28), (-194, 0), (-182, 47),
                                     (-160, 99), (-122, 137), (-65, 161), (0, 177)], 6)
        self.way('Orchard Mouth', [(0, 177), (58, 170), (110, 146), (149, 105),
                                  (172, 71), (192, 33), (192, 0), (182, -45), (159, -97),
                                  (104, -151), (57, -180), (0, -192)], 5)
        self.way('The Heralds Walk', [(-181, -72), (-130, -106), (-68, -110), (0, -110),
                                      (68, -110), (115, -106), (159, -97)], 6, True)
        self.way('South of the Crown', [(-194, 0), (-147, -24), (-101, -33), (-68, -34),
                                       (0, -34), (68, -34), (125, -34), (182, -45)])
        self.way('Guest hall walk', [(-101, -33), (-103, -67), (-103, -91), (-130, -106)], 5, True)
        self.way('Nursery circuit', [(68, 0), (68, -34), (68, -110), (89, -140), (104, -151)])
        self.way('Clinic lane', [(-68, 0), (-68, -34), (-68, -110), (-75, -150), (-106, -157)])
        self.way('Market Gate carriageway', [(-182, 47), (-162, 30), (-130, 25), (-65, 25),
                                            (-40, 23), (-33, 0)], 6)
        self.way('Crew footlane', [(-182, 47), (-127, 47), (-65, 47), (-42, 47),
                                   (-28, 38), (0, 38)], 4)
        self.way('Beneath the Canopy', [(-160, 99), (-125, 92), (-82, 93), (-37, 104), (0, 104),
                                       (57, 96), (104, 90), (149, 105)], 6)
        self.way('Houses below the crossing', [(172, 71), (144, 79), (125, 72), (125, 42),
                                               (93, 34), (54, 42), (0, 38)], 4)
        self.way('Woodworkers Row', [(-65, 161), (-62, 128), (-65, 96), (-65, 47), (-65, 25), (-65, 0)])
        self.way('The Outer Rows', [(58, 170), (73, 143), (73, 94), (62, 64), (54, 42), (54, 0)])
        d.walk('From the Green Stair', [(0, -223), (0, -110), (0, -72), (0, -34), (0, 0)])
        d.walk('Lower Walk gates', [(-220, 0), (0, 0), (220, 0)])
        d.walk('Under the high walk', [(0, 221), (0, 104), ARRIVAL, (0, 0)])
        d.place('Sylvaren', -7, -7,
                'The market opens on the Lower Walk beneath a crown of silver boughs. The high arches lead north to the Queen.')
        for yaw in range(0, 360, 90):
            x, z = shift(0, 0, yaw, 0, 210)
            d.arch('sunarch', x, z, yaw, 3.57)
            for side in (-1, 1):
                self.hall_tree(*shift(x, z, yaw, 16*side, -3), yaw+side*17, 1.68)
                self.ward(*shift(x, z, yaw, 6*side, -9), yaw-side*72, 1.4, True)
                for v in (17, 29):
                    d.trees(('silver' if side > 0 else 'gold', *shift(0, 0, yaw, side*8, v), 1.41))
            d.plaza(x, z, 16, 'sand')
        d.plaza(0, 0, 28, 'sand')
        self.put('rosette', 0, 0, 0, 2.27, sink=.663)
        for x in (-11, 11):
            for z in (-11, 11):
                self.put('jets', x, z, 0, 1.36, solid=True)
                self.put('rosette', x, z, 0, 1.08, sink=.28)
        for i, x in enumerate((-187, -140, -110, -85, -56, -42, 41, 79, 110, 132, 164, 183)):
            for side in (-1, 1):
                self.ward(x, 5.8*side, 90+90*side, 1.15, i % 5 == 2)
        for i, z in enumerate((-180, -147, -124, -97, -41, -20, 20, 49, 82, 131, 155, 188)):
            for side in (-1, 1):
                self.ward(side*6, z, -90*side, 1.23, i in (2, 6, 9))


    def bell_house(self, x, z, bay, yaw=0, public=False):
        """Four complete bays of the modular Elven kit, around an open floor.

        The upswept corner rises towards (+X,-Z) from its source pivot.
        A passage straight through the front and back joins the civic wings.
        """
        s = bay/2.5
        for quarter in range(4):
            turn = yaw+90*quarter
            px, pz = shift(x, z, turn, -bay/2, bay/2)
            self.put('tile', px, pz, turn, s, sink=.10*s-.044)
            px, pz = shift(x, z, turn, -bay, bay)
            self.put('roof', px, pz, turn, s, pivot=True, level=self.y+6*s)
            for level in (0, 3):
                self.put('slender', px, pz, turn, s, level=self.y+level*s-.055)
            if quarter % 2 == 0:
                px, pz = shift(x, z, turn, 0, bay)
                self.put('arcade', px, pz, turn, s, sink=.04)
                for sign in (-1, 1):
                    self.box('arch wall', *shift(px, pz, turn, sign*1.65*s, 0), turn,
                             1.7*s, 5.99*s, .37*s)
                self.box('door head', px, pz, turn, 1.59*s, 3.56*s, .37*s, self.y+2.38*s)
                self.put('silks', *shift(px, pz, turn, 0, .24*s), turn, 1.09*s, sink=-3.07*s)
            else:
                for sign in (-1, 1):
                    px, pz = shift(x, z, turn, bay*.5*sign, bay)
                    for level in (0, 3):
                        self.put('window', px, pz, turn, s, level=self.y+level*s-.04)
                self.box('window wall', *shift(x, z, turn, 0, bay), turn, 2*bay, 6*s, .26*s)
        self.put('chandelier', x, z, yaw, s, level=self.y+5.55*s)
        if public:
            self.light(x, z, 4.46*s, 166000, 19)
        else:
            for sign in (-1, 1):
                self.put('bed', *shift(x, z, yaw, sign*bay*.55, -bay*.32), yaw+sign*90, 1.18, solid=True)
                self.put('seat', *shift(x, z, yaw, sign*bay*.56, bay*.33), yaw+sign*90, 1.22)
            self.put('runner', x, z, yaw, bay/5.3, sink=-.062)

    def government(self):
        d = self.d
        # The axis through the great lantern stays public. Queen Seralyth
        # hears visitors on its western side, opposite the delegation table.
        self.pavilion(0, -72, 8.62, True)
        d.arch('sunarch', 0, -40, 0, 3.16)
        d.arch('sunarch', 0, -104, 180, 2.8)
        d.plaza(0, -72, 31, 'rock')
        d.place('Seralyth’s Court', -11, -72,
                'Visitors approach the Queen from the south. The central aisle stays open to the Green Stair.')
        for sign in (-1, 1):
            x = sign*45
            self.bell_house(x, -72, 10, 90*sign, True)
            d.arch('sunarch', sign*29.5, -72, sign*90, 2.33)
            for v in (-1, 1):
                for u in (17, 34, 56):
                    size = {17: 3.31, 34: 4.04, 56: 2.82}[u]
                    self.pavilion(sign*u, -72+v*24, size)
                    self.put('jets', sign*u, -72+v*24, 0, size*.59, solid=True)
                self.hall_tree(45*sign, -72+v*25, 70*sign, 1.32)
                d.plaza(45*sign, -72+v*16, 8, 'sand')
            for z in (-86, -58):
                d.trees(('gold', sign*28, z, 1.78), ('silver', sign*59, z, 1.48))
            for z in (-88, -56):
                self.put('shrine', sign*9, z, sign*-18, 1.71, solid=True)
            for z in (-91, -55):
                self.ward(4.8*sign, z, -90*sign, 1.26, True)
            for z in (-78, -65):
                d.desk(x, z, 90 if sign < 0 else -90)
                self.put('pew', x+5, z, 90, 1.24, solid=True)
            self.put('runner', x, -72, 90, 1.95, sink=-.064)
        # A semicircular bench leaves the dais and both sets of doors clear.
        for angle in (-62, -31, 0, 31, 62):
            x, z = shift(-11, -72, angle, 0, 8)
            self.put('pew', x, z, angle+180, 1.24, solid=True)
        top = self.put('dais', -11, -80, 0, 1.76, solid=True)
        self.put('throne', -11, -80.6, 0, 1.75, level=top-.03)
        self.put('runner', -11, -71.25, 0, 1.13, sink=-.139)
        self.put('tabletop', 11, -77, 0, 1.39, solid=True)
        for a in (45, 135, 225, 315):
            self.put('seat', *shift(11, -77, a, 0, 2.66), a, 1.13)
        self.put('council', 11, -67, 0, 1.32, solid=True)
        for x in (-16, 16):
            for z in (-81, -64):
                self.put('standard', x, z, -29, 1.42, sink=.09)
        d.walk('The two chambers', [(-68, -72), (0, -72), (68, -72)])
        d.walk('An audience with Seralyth', [(0, -34), (0, -72), (-11, -72), (-11, -76)])
        d.person('seralyth', 'Queen Seralyth', -11, -75, 'aelari',
                 'Bring me the people who live at the boundary. Then I will hear what the boundary ought to be.')
        d.person('caelith', 'Caelith Rowan', 45, -75, 'elf',
                 'Anyone may ask a question here. To take a cutting away, you will need the keeper’s leave.')
        d.person('petitions', 'Elyra - Petitions', -45, -68, 'aelari',
                 'Give me the name of your household. I will find the right entry before you go in.')
        d.person('chamberlain', 'Theron - Chamberlain', 16, -67, 'elf',
                 'I set places at the eastern table for visiting envoys. The public aisle runs right through.')
        d.person('guard', 'Leris - Royal Guard', -9, -44, 'elf',
                 'Take the western side for an audience. You can reach the guest hall without entering the court.')
        d.person('ledger', 'Tirie - Copyist', 50, -69, 'aelari',
                 'A wet sheet buckles before the ink dries. Leave it flat here and I will bring you a clean copy.')

    def water(self, name, line, width):
        self.d.data.setdefault('waters', []).append(
            (name, [self.d.xy(x, z) for x, z in line], width, self.y+.13))
        for index, ((x, z), (u, v)) in enumerate(zip(line, line[1:])):
            turn = math.degrees(math.atan2(u-x, v-z))
            span = math.hypot(u-x, v-z)
            starts = math.ceil(span/5)
            for i in range(starts):
                a = x+(u-x)*(i+.5)/starts
                b = z+(v-z)*(i+.5)/starts
                if (index+i) % 2 == 0:
                    self.put('lotus' if i % 3 else 'pads', a, b, 31*i, .89, sink=-.158)
                for side in (-1, 1):
                    p, q = shift(a, b, turn, (width/2+.33)*side, .26*side)
                    self.put(MOSS, p, q, 44*i, 1.22, sink=.71)
                    self.d.beds(p, q, 4, NURSERY, 1.31)
                    self.put('reed', p, q, turn+i*47, .48, sink=.21)

    def nursery(self):
        d = self.d
        # The main channel splits at the Water Gate. It runs to two separate
        # trays among the young trees, leaving a dry inspection path between.
        self.water('The Nursery Feeder', [(120, -94), (120, -81), (105, -81)], 4.6)
        self.water('The East Tray', [(110, -81), (110, -48), (122, -48)], 4)
        self.water('The West Tray', [(105, -81), (86, -81), (86, -50), (95, -46)], 4)
        d.arch('sunarch', 120, -85, 0, 2.03)
        self.put('jets', 120, -94, 0, 1.25, solid=True)
        for x in (90, 96, 102):
            for z in (-74, -68, -62, -56):
                self.r.tree('apricot' if (x-z) % 4 == 0 else 'cherry', *d.xy(x, z), 1.17)
                d.beds(x, z, 5, MEADOW, 1.67)
        for x in (74, 118):
            for z in (-71, -66, -61, -56):
                self.r.planter(*d.xy(x, z))
                self.r.planter(*d.xy(x+2, z))
            self.put('lattice', x+1, -74, 0, 1.32, solid=True)
            self.put('lattice', x+1, -53, 180, 1.32, solid=True)
        self.pavilion(142, -65, 4.22)
        d.desk(142, -69)
        self.put('dial', 136, -58, 44, 1.4, solid=True)
        d.walk('Irrigation inspection', [(68, -43), (80, -43), (80, -89), (111, -89)])
        d.place('Canopy Nursery', 125, -61,
                'Young stock grows between two channels. Nelari checks the dry and waterlogged trays on the inspection walk.')
        d.place('Water Gate', 111, -89,
                'The fountain feeds both nursery trays beneath a single gate. A path follows the outer bank.')
        d.person('yllareth', 'Yllareth', 143, -65, 'aelari',
                 'Look at the young trees beside the water. Which ones do you think came from the same orchard?')
        d.person('nelari', 'Nelari', 124, -60, 'aelari',
                 'One tray is wet to the rim and the other is drying out. Follow the channel all the way to the gate.')
        self.hall_tree(150, -79, 114, 1.46)
        self.hall_tree(83, -97, 192, 1.36)
        self.hall_tree(166, -60, 256, 1.38)
        for x, z in ((99, -96), (145, -45), (166, -38), (132, -88)):
            d.trees(('silver', x, z, 1.52), ('gold', x+6, z+3, 1.2))
            d.beds(x, z, 9, UNDERSTORY, 3.48)


    def skywalk(self):
        # A continuous pedestrian deck, six metres above the carriage lanes.
        # The two flights descend into separate yards, keeping the axes and
        # the public clinic route underneath open to ground traffic.
        d = self.d
        height, z = 6.4, 64
        top = self.y+height
        for i in range(26):
            x = (i-12.5)*6.25
            self.put('tile', x, z, 180*(i % 2), 2.5, level=top-.25)
            for edge in (-1, 1):
                for dx in (-1.5625, 1.5625):
                    self.put('rail', x+dx, z+edge*3, 90-90*edge, 1.25, level=top-.035)
        for s in (-1, 1):
            self.box('canopy deck', s*40.625, z, 0, 81.25, .25, 6.25, top-.25)
            for side in (-1, 1):
                self.box('high rail', s*40.625, z+side*3, 0, 81.25, 1.34, .24, top-.05)
            for x in (15.625, 40.625, 56.25, 78.125):
                self.put('openarch', x*s, z, 90, 1.27, sink=.035)
                for edge in (-1, 1):
                    self.put('slender', x*s, z+edge*2.55, 0, 2.07, solid=(.79, .79))
                    self.put('lantern', x*s, z+edge*2.89, 0, 1.32, level=top+1.27)
            # Two planks per 20 cm step. A continuous support surface follows
            # the pitch of each flight, ending flush with deck and terrain.
            pitch = -s*math.atan2(height, 25)
            cx, cz = d.xy(s*93.75, z)
            self.r.layer['objects'].append(dict(
                kind='box', center=[cx-self.r.x0+.15*math.sin(pitch),
                                    self.y+height/2-.15*math.cos(pitch), cz-self.r.z0],
                size=[math.hypot(25, height), .30, 6.25],
                rotation=[0, 0, math.sin(pitch/2), math.cos(pitch/2)]))
            for i in range(32):
                x = s*(81.25+(i+.5)*.78125)
                h = (31.5-i)*.20
                for dx in (-.1953125, .1953125):
                    self.put('bracket', x+dx, z, 0, 2.5, level=self.y+h-.3)
                for side in (-1, 1):
                    self.put('slender', x, z+side*2.75, 0, 1.21, level=self.y+h-3.6)
                    if i % 2 == 0:
                        self.put('post', x, z+side*2.94, 0, .85, level=self.y+h-.18)
            for t in (1, -1):
                self.hall_tree(s*81, z+(14 if t > 0 else -9), 90*(1+t), 1.22)
            self.ward(s*109, z-5, -90*s, 1.29, True)
        cx, cz = d.center
        d.data['elevated_walks'] = [('High Leaf Walk', [
            [cx+x, self.y+(height if abs(x) < 81 else 0), cz+z] for x in (-111, -74, 0, 74, 111)])]
        d.place('High Leaf Walk', 111, 64,
                'Twin flights lead over the Lower Walk. The wide lane beneath the arches stays open for the crews.')
        d.walk('Footlane to the stairs', [(-127, 47), (-115, 54), (-111, 64)])
        d.person('walk', 'Lirien - Walk Keeper', 110, 68, 'aelari',
                 'Take the steps for the long view. With a laden basket I would go round by the market.')

    def guests(self):
        d = self.d
        # The final meal is in a public hall, independent of the court.
        self.pavilion(-103, -67, 5.08, True)
        d.plaza(-103, -67, 20, 'sand')
        for i in (-1, 1):
            x = -103+i*6
            for z in (-74, -70, -66, -62):
                d.supper((x, z, 90))
            self.put('silks', x, -76, 0, 1.83, sink=-7.2)
            self.ward(x, -48, 90*i, 1.09, True)
            self.hall_tree(-103+i*20, -48, i*60, 1.43)
            self.hall_tree(-103+i*21, -86, -i*41, 1.16)
        d.desk(-97, -44, 0)
        self.put('board', -112, -44, 18, 1.27, solid=True)
        self.bell_house(-134, -57, 7.5, -17)
        self.bell_house(-87, -64, 5.25, 90)
        self.put('silk', -129, -39, -44, 1.48, solid=True)
        d.stores((-132, -34, 79, 'wine'), (-92, -41, 0, 'produce'))
        d.place('Guest Hall', -103, -67,
                'Apprentices and travellers sit together here. Aelwen keeps the long table open for the hunters’ evening meal.')
        d.person('aelwen', 'Aelwen', -98, -49, 'aelari',
                 'The guest hall catches the evening breeze. Sit on the west side if you want the last of the light.')
        d.person('faerun', 'Faerun', -106, -68, 'elf',
                 'Tell the apprentices what you noticed before you drew your bow. They can learn the rest on the range.')
        d.person('saela', 'Saela', -100, -63, 'aelari',
                 'There is room beside me. I want to hear what the youngest hunters saw in the orchard today.')
        d.walk('A place at supper', [(-103, -35), (-103, -67), (-106, -67)])
        # Separate entry for patients at ground level, accessible from the
        # watch and the timber gate without climbing the pedestrian walk.
        self.pavilion(-145, -145, 3.84)
        self.bell_house(-144, -75, 6, 74)
        self.bell_house(-154, -47, 6.5, 45)
        self.pavilion(-157, -77, 2.6)
        self.bell_house(-114, -123, 7, -32)
        self.bell_house(-43, -142, 9, 0, True)
        for i in (-1, 1):
            for z in (-146, -138):
                self.put('bed', -43+i*5, z, 90*i, 1.24, solid=True)
            self.put('lattice', -43+i*5, -127, 0, 1.16, solid=True)
            d.beds(-43+i*5, -126, 9, MEADOW, 2.4)
        self.put('physic', -34, -131, 37, 1.14, solid=True)
        self.put('tabletop', -27, -130, 10, 1.12, solid=True)
        self.pavilion(-31, -128, 2.68)
        self.hall_tree(-58, -154, 24, 1.49)
        self.hall_tree(-22, -147, -35, 1.9)
        self.hall_tree(-88, -136, 54, 1.47)
        self.hall_tree(-102, -143, -66, 1.77)
        d.place('Lethiel’s Clinic', -43, -141,
                'The central beds face the herb shelter. Dressings go down to a second treatment table by the timber yard.')
        d.person('lethiel', 'Lethiel', -43, -137, 'aelari',
                 'The climb costs some workers half a day. We keep fresh dressings below the high walk as well.')
        d.person('herbs', 'Isara - Herbalist', -31, -128, 'aelari',
                 'Look for the trays on the sunny side. The leaves dry quickly there, even after heavy rain.')
        d.walk('Clinic entrance', [(-43, -110), (-43, -141)])
        # Edrin's post faces the Green Stair from Tidehold. The watch has
        # its own dispatch desk, separated from the royal gatehouse.
        self.bell_house(35, -150, 8, 90, True)
        self.pavilion(30, -125, 3)
        d.desk(30, -128)
        self.put('arms', 35, -155, 165, 1.4, solid=True)
        self.put('board', 22, -155, -66, 1.36, solid=True)
        for x in (49, 57, 65):
            self.put('butt', x, -158, 0, 1.48, sink=.35, solid=True)
            self.put('quintain', x, -138, 180, 1.28, solid=True)
        self.hall_tree(66, -121, -43, 1.26)
        self.hall_tree(17, -164, 233, 1.58)
        d.place('Outer Watch', 18, -150,
                'Edrin receives the covered wagons at the northern post. The freight lane skirts the court to the west.')
        d.person('edrin', 'Edrin', 24, -149, 'elf',
                 'The cart register stays at my post. Sireth can tell you which loads reached the enclosed yard.')
        d.person('watch', 'Aeril - Watch Clerk', 30, -125, 'aelari',
                 'See how low the wheel marks run? That wagon left the gate carrying more than its driver declared.')
        d.walk('Watch post', [(0, -150), (35, -150), (49, -150)])


    def timber(self):
        d = self.d
        # The timber compound has separately visible entrances on the cart
        # road and the crew road. Its own through lane stays open at both ends.
        x = -138
        for z in (56, 84):
            d.arch('sunarch', x, z, 0, 1.94)
            d.fence((-157, z), (-143, z), 'timbers', .77)
            d.fence((-133, z), (-120, z), 'timbers', .77)
            self.ward(-131, z+2, -49, .97)
        for u in (-157, -120):
            d.fence((u, 56), (u, 84), 'timbers', .78)
        self.way('Behind the timber gates', [(x, 47), (x, 94)], 4.8)
        d.place('Timber Yard', -138, 70,
                'Both timber gates face public lanes. A covered wagon stands beside the repair benches and stacks of cut wood.')
        d.solid('coach', -147, 66, -12, 1.32)
        d.solid('wagon', -147, 77, 11, 1.16)
        self.put('crane', -126, 64, 90, 1.83, solid=True)
        for z in (72, 75, 78):
            d.stores((-126, z, 0, 'timber'))
            self.put('log', -127, z+.42, 90, 1.15, sink=-.56)
        d.solid('workbench', -153, 72, 90, 1.36)
        d.walk('The two timber gates', [(-138, 47), (-138, 70), (-138, 94)])
        d.walk('The separated cart road', [(-182, 47), (-162, 30), (-130, 25), (-65, 25),
                                            (-40, 23), (-33, 0)])
        # An open treatment alcove on the pedestrian side, with a dry route
        # to the clinic which avoids both the timber gates and the stairs.
        self.pavilion(-97, 36, 3.62)
        self.put('physic', -97, 33, 0, 1.24, solid=True)
        self.put('bed', -100, 36, 90, 1.09, solid=True)
        self.r.planter(*d.xy(-94, 34))
        self.put('lattice', -91, 36, -90, 1.45, solid=True)
        d.place('The Lower Table', -97, 38,
                'Lethiel’s treatment table is on the crew side of the yard. A worker can reach it without climbing the high walk.')
        d.walk('Dressings for the crew', [(-43, -141), (-43, -110), (-68, -110), (-68, 0),
                                              (-65, 6), (-65, 47), (-97, 47), (-97, 38)])
        for i, x in enumerate((-155, -133, -111, -87)):
            self.hall_tree(x, 13, 30-24*i, 1.23)
            d.solid('handcart', x+6, 18, 78, 1.07)
            d.stores((x-4, 19, 0, 'timber'))
        for x in (-149, -120, -80):
            self.put('canopy', x, 36, 175, 1.83)
            d.supper((x, 36, 0))
            d.stores((x+5, 38, 0, 'timber'))
        d.arch('sunarch', -86, 25, 90, 2.44)
        self.bell_house(-97, 78, 7, 177)
        self.hall_tree(-112, 79, 136, 1.03)
        self.hall_tree(-162, 64, 81, 1.49)
        d.put('sign', -174, 52, -88, 1.42, sink=.32)
        d.put('sign', -130, 29, 70, 1.25, sink=.21)
        d.person('sireth', 'Sireth', -142, 63, 'aelari',
                 'A wheel with a cracked rim knocks once every turn. What I heard from that covered wagon was different.')
        d.person('ilyen', 'Ilyen', -115, 43, 'aelari',
                 'We eat in this shelter when the rain comes. Leave the cart road free and my crew will find you.')
        d.person('rennel', 'Rennel', -168, 42, 'elf',
                 'The sign at the fork looks right from here. Try reading it from the driver’s side.')
        d.person('sawyer', 'Eris - Sawyer', -88, 38, 'aelari',
                 'I used to haul my tools up the stairs before I could see a healer. I can stop here on my way home.')

    def market(self):
        d = self.d
        d.arch('sunarch', -25, 0, -90, 2.27)
        d.arch('sunarch', 63, 0, 90, 2.41)
        d.place('Market Gate and Silk Exchange', 36, -6,
                'Nimarel and the cloth traders face the public board. Storage, dispatch and the workshops share the Lower Walk.')
        for i, (x, z) in enumerate(((-128, -12), (-108, -12), (-88, -13), (-53, -13),
                                    (-39, -13), (-23, -12), (25, -13), (39, -13), (53, -13),
                                    (79, -14), (95, -14), (111, -14), (129, -14), (144, -14),
                                    (26, 12), (41, 14), (69, 15), (87, 15), (105, 15))):
            turn = (0 if z < 0 else 180) + 7*math.sin(i*1.6)
            self.r.market(*d.xy(x, z), turn, 'silk' if i % 3 else 'canopy',
                          ('produce', 'cargo', 'wine', 'grain')[i % 4])
            if i % 3 == 0:
                self.put('outfits', x-4, z, turn, 1.18, solid=True)
            self.r.planter(*d.xy(x-2, z+(-2 if z < 0 else 2)))
        for x in (-109, -73, -19, 93, 119, 159):
            self.r.bunting(*d.xy(x, 0), 90, 1.22)
        self.put('board', 50, -8, 4, 1.28, solid=True)
        self.put('board', 76, 9, 177, 1.1, solid=True)
        d.desk(80, 22, 0)
        d.desk(105, 24, 0)
        for i, x in enumerate((25, 43, 83, 100, 119)):
            self.put('lattice', x, -24, 0, 1.61, solid=True)
            self.put('dial', x+5, -24, 18, 1.35, solid=True)
            d.beds(x, -25, 8, MEADOW, 2.5)
            d.trees(('gold' if i % 2 else 'silver', x-4, -24, 1.38))
        d.person('nimarel', 'Nimarel', 25, -8, 'aelari',
                 'The first apples come down the Lower Walk at dawn. By noon the crew has eaten most of the good ones.')
        d.person('faelith', 'Faelith', 47, -7, 'aelari',
                 'The left sheet lists the asking price. The right one shows what the grower will take in exchange.')
        d.person('serinel', 'Serinel', 80, 26, 'elf',
                 'Count the sealed jars with me. I keep one copy here and send the other home with the owner.')
        d.person('orielan', 'Orielan', 105, 28, 'aelari',
                 'Tell me your next stop. I can show you where the footpath leaves the wagon road.')
        d.place('Woodworkers Court', -39, 38,
                'Calenor keeps the fine bow staves on the quiet side. Ithrel sets buckles, reshapes armour and mends harness.')
        self.pavilion(-49, 35, 3.04)
        self.put('workbench', -50, 34, 0, 1.39, solid=True)
        self.put('arms', -56, 35, 90, 1.36, solid=True)
        d.stores((-57, 31, 0, 'timber'), (-57, 39, 0, 'timber'))
        self.put('silk', -48, 12, 174, 1.54)
        d.smithy(-48, 13)
        self.put('quintain', -56, 11, 184, 1.12, solid=True)
        d.person('calenor', 'Calenor', -46, 35, 'elf',
                 'Run your thumb along that grain. I can get two good bows out of this log and a fine walking stick besides.')
        d.person('ithrel', 'Ithrel', -48, 17, 'aelari',
                 'Turn your shoulders for me. You should never have to fight your own armour.')
        d.walk('Bowyers lane', [(-65, 0), (-65, 47), (-42, 47), (-42, 39)])

    def orchards(self):
        d = self.d
        # The warded residential fork lies on the inside of the stones.
        # Beyond the fork an unobstructed path leads back into the forest.
        d.place('The Old Crossing', 172, 71,
                'The path from the outer orchard meets a branch down to the houses. Beyond the ward the trail stays clear into the woods.')
        d.place('The Lower Houses', 124, 59,
                'The worn steps belong to Avariel’s neighbours. The revised stones follow the orchard edge beyond their doors.')
        self.way('Beyond the Ward', [(172, 71), (184, 69), (194, 61), (204, 48)], 4)
        d.walk('The residential fork', [(172, 71), (144, 79), (125, 72), (125, 42), (93, 34)])
        d.walk('Return to the trees', [(149, 105), (172, 71), (184, 69), (194, 61), (204, 48)])
        d.arch('sunarch', 182, 69, 65, 2.32)
        for a, b in ((148, 25), (154, 36), (159, 48), (162, 58), (166, 89), (156, 100)):
            d.solid('rune', a, b, a+54, 1.24, sink=.21)
            self.put(MOSS, a, b, 0, .93, sink=.49)
            d.beds(a, b, 9, UNDERSTORY, 1.88)
        self.bell_house(141, 56, 8, -84)
        self.bell_house(132, 27, 7, -127)
        self.bell_house(112, 52, 6, 90)
        for x, z, yaw, size in [(145, 15, 180, 1.33), (154, 63, -110, 1.38),
                                 (118, 81, -140, 1.01), (102, 74, 96, 1.27),
                                 (168, 26, 68, 1.34), (138, 90, 172, 1.07)]:
            self.hall_tree(x, z, yaw, size)
        for x, z in ((148, 41), (135, 70), (115, 68)):
            self.put('laundry', x, z, -23, 1.25)
            self.r.planter(*d.xy(x+2, z))
            self.put('seat', x-3, z-.4, -26)
        d.person('avariel', 'Avariel', 131, 58, 'aelari',
                 'The children turn here for home. Walk up from their doors and you can see why the opening belongs farther along.')
        d.person('neris', 'Neris', 160, 66, 'elf',
                 'Stand beside this stone. You should be able to see the turn towards the houses and the path into the woods.')
        for x, z, nx, nz, angle in [(99, 115, 6, 5, 8), (49, 126, 4, 6, -8),
                                     (89, 48, 5, 3, -3), (31, 81, 6, 3, 6)]:
            self.r.field(*d.xy(x, z), nx, nz, angle, ('plum', 'apple', 'apricot', 'cherry'))
        for i, (x, z) in enumerate(((33, 116), (32, 139), (118, 119), (83, 138))):
            self.put('marketcart', x, z, i*48, 1.17, solid=True)
            d.stores((x+2, z, 11, 'produce'))
            self.put('awning', x+2, z+1, 176, 1.36)
        self.pavilion(29, 153, 3.18)
        d.supper((29, 153, 0))
        d.person('apples', 'Rian - Orchard Hand', 34, 132, 'elf',
                 'The small trees by the old path give the sweetest fruit. The fallen apples go to the press.')
        d.person('keeper', 'Hesta - Grower', 116, 131, 'aelari',
                 'My grandfather put the first sapling in this row. We still leave the grass between the trees for the bees.')


    def forest(self):
        d = self.d
        # A southern neighbourhood of homes and covered walks, where a
        # gap between the trunk houses admits the stream from the woods.
        for x, z, b, yaw in ((-38, 129, 8, -12), (-81, 125, 7, 14),
                            (-96, 109, 6.5, 54), (-116, 114, 7, 135),
                            (-29, 82, 7, 72), (103, -126, 6, -21),
                            (124, -149, 6.5, 53), (160, -15, 7, -35)):
            self.bell_house(x, z, b, yaw)
            self.r.planter(*d.xy(*shift(x, z, yaw, -b*.6, b+1)))
            self.r.planter(*d.xy(*shift(x, z, yaw, b*.6, b+1)))
        self.water('The Fallen Petals', [(-50, 115), (-52, 133), (-38, 146), (-25, 145)], 6.4)
        d.solid('jets', -50, 115, 0, 1.48)
        for side in (-1, 1):
            self.ward(16*side, 95, 90*side, 1.22, True)
            self.pavilion(16*side, 103-side, 3.13, yaw=4*(1+side))
            self.hall_tree(21*side, 122, 22*side, 1.52)
            for x, z in ((25, 187), (72, 175), (115, 155), (166, 112), (200, 34),
                         (199, -42), (174, -103), (126, -171), (74, -187), (32, -202)):
                self.hall_tree(x*side, z, math.degrees(math.atan2(-x*side, -z)), 1.31)
        for x, z, yaw, size in [
                (-92, 139, -146, 1.24), (-48, 151, 47, 1.2), (-28, 159, 160, 1.22),
                (-12, 82, -56, 1.31), (14, 83, 79, 1.23), (39, -119, 145, 1.16),
                (-165, -24, -45, 1.39), (-165, 13, -72, 1.44), (-134, -87, 120, 1.44),
                (147, -128, 41, 1.22), (42, 25, 67, 1.25), (-19, 17, 89, 1.25)]:
            self.hall_tree(x, z, yaw, size)
        for x, z, yaw in [(-112, -22, -11), (-142, -9, 31), (-116, 98, -47),
                          (39, -123, 30), (148, 117, -54), (-101, 128, 63)]:
            self.put(PARASOL, x, z, yaw, 1.38, sink=.45, solid='trunk', trunk_radius=.35)
            self.put(PARASOL, x+1, z+1, yaw+12, .79, sink=.38)
            d.beds(x, z, 11, UNDERSTORY, 3.19)
        # Keep roots away from the precise roads and walks, including the
        # uphill alternative at the old crossing. Tall trees flank each gate.
        clear = [(x, z, (math.hypot(w, h)+3.6)**2)
                 for _, x, z, _, w, h, low, _ in self.r.solids[d.start:] if low < self.y+2]
        for _, line, *_ in d.data['roads']+d.data['walks']+d.data['waters']:
            clear.extend((x, z, 7**2) for x, z in samples(line, 4))
        clear.extend((x, z, 6**2) for _, _, x, z, _, _ in d.data['people'])
        clear.extend((x, z, 6**2) for _, x, z, _ in d.data['landmarks'])
        rng = self.r.seed
        planted = 0
        while planted < 132:
            # A fixed trial budget keeps this pass bounded even on a more
            # tightly packed future version of the district.
            for _ in range(30):
                yaw, dist = rng.uniform(-180, 180), rng.uniform(131, 220)
                u, v = shift(0, 0, yaw, 0, dist)
                x, z = d.xy(u, v)
                if all((x-a)**2+(z-b)**2 > gap for a, b, gap in clear):
                    break
            else:
                break
            clear.append((x, z, 6**2))
            species = rng.choice(('silver', 'gold', 'glow', 'beech', 'silver', 'oak'))
            size = rng.uniform(1.62, 2.78) if dist > 180 else rng.uniform(1.09, 1.67)
            d.trees((species, u, v, size))
            self.put(MOSS, u, v, yaw, size*.9, sink=.52*size)
            planted += 1


def build(d):
    """Append the Aelari court and daily-life districts to an A3 survey."""
    city = _Crown(d)
    city.avenues()
    city.government()
    city.nursery()
    city.skywalk()
    city.guests()
    city.timber()
    city.market()
    city.orchards()
    city.forest()
