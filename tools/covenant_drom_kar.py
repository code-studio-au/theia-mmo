"""Drom Kar, K3, a highland capital on the approach to the First Sanctuary.

The Korrath geography and settlements briefs and zone NPC register in
theia-story guide this plan. The restricted archive, Stonewatch deployment
and sanctuary expedition remain in their pre-quest state. Domestic scenes,
local occupations and the names of streets are working world detail.

+Z is south. The through route runs under the high roof. Rooms on the cross
aisle and longhouses around the lower courts share its walkable floor level.
"""

from math import atan2, ceil, degrees, dist

from covenant_royal_city import EXTRAS
from covenant_streets import shift


BASALT = 'dark-fantasy/SM_Env_Cliff_Basalt_01'
HEATH = ('nature.plant-purpleflower-01', 'grasses', 'lily', 'shrub', 'fern')
FLAG = 'kingdom/SM_Prop_Flag_02'
BOOKS = 'kingdom/SM_Prop_Books_01'
WAR_TABLE = 'kingdom/SM_Prop_Table_War_Preset_01'
CLOTH = 'kingdom/SM_Prop_Clothes_Rack_01_Preset_01'
BIG_TENT = 'kingdom/SM_Bld_Tent_Large_01'


def _level(d, x, z):
    return d.r.ground(*d.xy(x, z))


def _roof(d, x, z, width, length, height):
    """A single steep gable over an unbroken hall. All dimensions are in metres."""
    base = _level(d, x, z)
    scale = (width + width*.1) / 5.27
    d.put('gable', x, z, 0, scale, level=base + height - .26*scale)
    # Tie the suspended lamps into a real ceiling. Match the eaves to the
    # collider even when the two ends of the hall remain open.
    cols = 3 if width <= 12 else 4
    spacing = width / cols
    rows = ceil(length/spacing)
    for i in range(cols):
        for j in range(rows):
            d.put(EXTRAS['ridge'], x+(i-(cols-1)/2)*spacing,
                  z+(j-(rows-1)/2)*spacing, 0, spacing/5, level=base+height-.09)
    d.r.box('longhall rafters', *d.xy(x, z), 0, width, .46, length, base + height)


def _pier(d, x, z, yaw, height):
    size = height/5.
    d.put(EXTRAS['column'], x, z, yaw, size, solid=(.86, .86), sink=.06)
    d.put(EXTRAS['banner'], *shift(x, z, yaw, 0, size*.76), yaw, size*.87, sink=-.41*height)


def _lamp(d, x, z, height):
    top = _level(d, x, z) + height
    d.put(EXTRAS['chandelier'], x, z, 0, height*.15, level=top-height*.29)
    u, v = d.xy(x, z)
    d.r.light(u, top-height*.31, v, int(1400*height**2), height+5.)


def _watchstone(d, x, z, yaw, scale, stages=2, top='rune'):
    """The rune cap is silhouetted against the sky at each change of direction."""
    base = _level(d, x, z) - .2
    y = base
    for _ in range(stages):
        y = d.put('stonekeep', x, z, yaw, scale, level=y-.06)
    d.r.box('watchstone', *d.xy(x, z), yaw, 2.55*scale, y-base, 2.55*scale, base)
    d.put('plinth', x, z, yaw, scale, level=y-.55*scale)
    d.put(top, x, z, yaw, 1.16*scale, level=y+1.26*scale)
    for angle in (yaw, yaw+180):
        d.put(EXTRAS['banner'], *shift(x, z, angle, 0, scale*1.32), angle,
              scale*.93, level=y-2.54*scale)


def _longhall(d):
    # A south-facing double-height front, with no raised step under the arch.
    # Two rows of council benches and the Elders' desks flank a clear cross aisle.
    z = -94
    d.plaza(0, z, 29)
    _roof(d, 0, z, 32, 46, 15)
    for u in (-12, -4, 4, 12):
        for v in (-20, -12, -4, 4, 12, 20):
            d.put(EXTRAS['flagstone'], u, z+v, 0, 1.6, sink=.45)
    for sign in (-1, 1):
        yaw = 90-90*sign
        d.arch('dragons', 0, z+sign*23, yaw, 4.08)
        d.arch('barbican', sign*15.8, z, 90*sign, 2.95)
        d.put(EXTRAS['runner'], 0, z+sign*11.5, 0, 2.27, sink=.012)
        _lamp(d, 0, z+sign*11, 15.)
        for side in (-1, 1):
            x, v = side*15.8, z+sign*15.5
            d.solid(EXTRAS['tracery'], x, v, 90*side, 3., sink=.08)
            _pier(d, x, z+sign*7.85, -90*side, 15.)
            _pier(d, x, z+sign*22.7, -90*side, 15.)
            _watchstone(d, side*22, z+sign*21, yaw, 2.84, 3, 'totem')
            d.put('coal', side*10, z+sign*25, 0, 1.91)
        for i in range(3):
            d.solid(EXTRAS['pew'], sign*8, -77-i*4.4, 181, 1.81)
        d.desk(sign*8, -105, -19*sign)
        d.desk(sign*8, -111, -24*sign)
        d.solid(EXTRAS['pew'], sign*12, -89, -sign*90, 1.38)
        d.put('rune', sign*12.8, -102, -90*sign, 1.51, solid=True)
        d.put(EXTRAS['curtain'], sign*14.68, -109, -90*sign, 2.53, sink=-1.8)
    d.put('rosette', 0, z, 0, 1.29, sink=.25)
    d.place('Council precinct', 0, -98,
            'First Elder Dromak hears petitions between the Keeper benches and the open archive gallery.')
    d.walk('Hearing before Dromak', [(0, 4), (0, -94), (0, -102), (5, -102)])
    d.person('dromak', 'First Elder Dromak', 6, -102, 'noble',
             'The watch has lost a son. A mother fears for her own. They will both have time to speak today.')
    d.person('hadrak', 'Hadrak', -7, -102, 'korrath',
             'I keep a place on the first bench for anyone who has walked down from the heights.')
    d.person('selka', 'Selka', -12, -83, 'scribe',
             'Speak slowly and I can take down every word. A hurried copy can turn a question into an accusation.')


def _wings(d):
    # The Keeper hall and public reading rooms both have open east-west
    # doors onto the colonnade. Their north and south walls carry the gable.
    for side in (-1, 1):
        x = side*72
        _roof(d, x, -94, 22, 30, 10)
        for i in (-1, 1):
            for j in (-1, 1):
                d.solid(EXTRAS['tracery'], x+i*5, -94+j*15, 90-90*j, 2.)
                for offset in (6.4, 14.7):
                    _pier(d, x+i*10.5, -94+j*offset, -90*i, 10)
                d.put(EXTRAS['pew'], x+i*5, -94+j*11.8, 90-90*j, 1.38, solid=True)
            d.arch('dragons', x+i*10.5, -94, 90*i, 1.88)
        for j in (-1, 1):
            d.put(EXTRAS['runner'], x, -94+j*6, 0, 1.26, sink=.006)
            _lamp(d, x, -94+j*6, 10.)
        for offset in (32, 46, 58):
            for j in (-1, 1):
                _pier(d, side*offset, -94+j*5, -90*side, 7.5)
                d.beds(side*offset, -94+j*5, 8, HEATH)
        for offset in range(21, 60, 9):
            d.put(EXTRAS['ridge'], side*offset, -94, 0, 1.8, sink=-7.39)
        d.r.box('records walk', *d.xy(side*39, -94), 0, 45, .51, 9, _level(d, x, -94)+7.39)
        for j in (-1, 1):
            d.marker(side*39, -94+13*j, -90*side, 1.8, 'totem')
            d.trees(('pine', side*52, -94+14*j, 1.75))
    # Books share the public copy tables. Original records are behind a
    # separate guarded entrance to the north beyond the reading gallery.
    for x in (-78, -66):
        for z in (-101, -87):
            d.desk(x, z, 180 if z == -87 else 0)
            y = d.put('workbench', x, z+(2 if z == -87 else -2), 0, 1.09, solid=True)
            for dx in (-.47, .47):
                d.put(BOOKS, x+dx, z+(2 if z == -87 else -2), 0, .88, level=y-.025)
    d.place('Ancestral Archive', -72, -94,
            'Clerks copy public records here. Custodians guard the older chambers behind the hall.')
    d.walk('Reading room', [(0, -94), (-72, -94), (-72, -101)])
    d.person('nera', 'Archivist Nera', -73, -100, 'scribe',
             'We put a gap in the copy where the vellum has worn through. You may have an idea what belongs there.')
    d.person('tarek', 'Tarek Oss', -65, -98, 'korrath',
             'The line changes direction at the old watercourse. I want to see the ground before I say why.')
    d.person('kavren', 'Kavren', -75, -90, 'scribe',
             'I learned to read by copying petitions. The oldest tell us which roofs leaked on the day the council met.')
    for x in (66, 78):
        for z in (-101, -87):
            d.marker(x, z, 0, 1.19)
            d.put('lantern', x, z+(1.65 if z == -101 else -1.65), 0, 1.41)
    d.solid('elder', 72, -105, 0, .89)
    d.put('rosette', 72, -94, 0, 1.16, sink=.25)
    d.place('Hall of the Oath of Keeping', 72, -94,
            'The Keeper and the witnesses stand between four ward stones to speak the oath.')
    d.walk('Keeper procession', [(0, -94), (72, -94), (72, -101)])
    d.person('urodan', 'Urodan', 69, -100, 'korrath',
             'When I was young I asked what the words meant. I should remember that when others ask me.')
    d.person('vorga', 'Vorga', 75, -87, 'worker',
             'I trim the wicks before the witnesses arrive. No one wants to cough through the oath.')


def _high_pass(d):
    # An outer rock throat and a second open arch on the sanctuary road.
    d.arch('cliffarch', 0, -177, 180, 2.62)
    d.arch('dragons', 0, -151, 180, 3.35)
    d.place('Sanctuary road', 0, -147,
            'Survey crews mark the north pass beneath the black cliffs. The sanctuary lies farther into the highlands.')
    for s in (-1, 1):
        for i, (u, v, yaw, size) in enumerate(((26,-184,-12,2.34), (53,-171,-26,2.68),
                                                (86,-169,-8,2.11), (110,-151,-37,2.09),
                                                (130,-129,-47,1.85), (150,-106,-65,1.45))):
            d.ledge(BASALT, u*s, v, yaw*s, size, 4.9)
            d.ledge('crag', (u+6)*s, v-8, i*33, size*1.27, 4.18)
        d.ledge('shelf', s*25, -155, s*24, 1.23, 3.25)
        _watchstone(d, s*17, -151, 0, 2.79, 3)
        d.put('coal', s*8, -145, 0, 1.76)
        d.marker(s*9, -132, -90*s, 1.48, 'totem')
        d.houses(('archive' if s == -1 else 'watch', s*71, -138, -12*s, 1.55),
                 ('cabin', s*44, -139, s*38, 1.59), ('lodge', s*93, -134, -s*41, 1.99))
        d.stores((s*43, -127, s*7, 'cargo'), (s*52, -130, s*19, 'timber'))
        d.solid('wagon', s*26, -126, 90, 1.11)
        for u in (32, 58, 81, 108):
            d.trees(('pine', u*s, -148, 1.6 if u%2 else 1.29))
    d.arch('barbican', -71, -126, 0, 2.08)
    d.solid('board', -60, -117, 114, 1.17)
    d.person('oldren', 'Oldren', -64, -122, 'guard',
             'The reading room is under the lower gable. Only the archivists carry keys for these doors.')
    d.person('rusk', 'Rusk', 13, -139, 'hunter',
             'Snow melts from the eastern face first. A dry morning here tells you very little about the pass.')


def _hearing(d):
    # Interrupted arcs face the speakers. Steer the seating off both main axes.
    d.plaza(0, -37, 31)
    d.put('rosette', 0, -37, 0, 2.47, sink=.57)
    for yaw in range(0, 360, 15):
        if yaw % 90 == 0:
            continue
        u, v = shift(0, -37, yaw, 0, 24.)
        d.solid('rune', u, v, yaw, 1.31 if yaw%45 else 2.57, sink=.26)
        d.beds(u, v, 6, HEATH, 1.64)
        if yaw%90 not in (15, 75):
            for ring in (15., 19.):
                d.put(EXTRAS['pew'], *shift(0, -37, yaw, 0, ring), yaw, 1.15, solid=True)
    d.place('Public hearing ring', 0, -37,
            'Keepers, guards, families and peaceful Unbound speakers each have a place in the hearing circle.')
    d.walk('Public debate', [(-34, -37), (0, -37), (34, -37)])
    d.person('sela', 'Sela', -7, -34, 'woman',
             'I want the council to give us reasons. Anyone who takes up arms in my name has stopped listening.')
    d.person('ranek', 'Ranek', 8, -42, 'guard',
             'I came to speak for my son. Dromak says the woman from the market will have her turn as well.')
    for s in (-1, 1):
        d.solid('board', 14*s, -10, -25*s, 1.43)
        d.marker(39*s, -15, -s*33, 1.89, 'elder')
        d.put('rosette', 39*s, -15, 0, 1.3, sink=.28)
        d.solid('bell', 30*s, -26, s*20, 1.4)
        d.trees(('birch', s*26, -14, 1.7), ('pine', 34*s, -52, 2.12))
        d.beds(s*39, -15, 20, HEATH, 4.5)


def _street_plan(d):
    d.crossroads('Stonewatch road', 'Sanctuary road')
    # The public roads pass beneath the high roof. Keep the floor between
    # the two great portals clear of the cobbles used on the outer streets.
    d.trail([(-182, 0), (182, 0)], True, 1.49)
    d.trail([(0, 181), (0, -69)], True, 1.53)
    d.trail([(0, -119), (0, -179)], True, 1.42)
    for side in (-1, 1):
        d.trail([(side*3.7, 153), (side*3.7, -68)], True, 1.14)
    for name, points, paved in (
        ('Council Ascent', [(-116, 0), (-116, -94), (0, -94), (116, -94), (116, 0)], True),
        ('Upper Commons', [(-116, -37), (0, -37), (116, -37)], True),
        ('Record walk', [(-116, -94), (-116, -121), (0, -121), (116, -121), (116, -94)], False),
        ('Memorial lane', [(-72, 0), (-72, -37), (-72, -64), (0, -64), (72, -64), (72, 0)], False),
        ('Low circuit', [(-116, 0), (-116, 98), (-72, 142), (72, 142), (116, 98), (116, 0)], True),
        ('Loomfield walk', [(-116, 55), (0, 55), (116, 55)], True),
        ('Highland byres', [(-116, 98), (116, 98)], False),
        ('Hearth lane', [(-56, 0), (-56, 142)], True),
        ('Wool exchange', [(56, 0), (56, 142)], True),
        ('Garrison lane', [(116, -37), (145, -37), (145, 55), (116, 55)], False),
    ):
        d._road(name, points, 4.6, paved)
    d.place('Drom Kar', 8, 8,
            'The highland capital gathers round a market of wool traders, smiths and carriers.')
    d.walk('Chronicle approach', [(0, 221), (0, 47), (0, 0), (0, -37)])
    d.walk('Mountain throat', [(0, -95), (0, -181), (0, -222)])


def _west_quarter(d):
    # Three standing memorials, with the same arrangement of offerings
    # found in the First Highlands. Mourners can step aside into the garden.
    d.place('Remembrance court', -52, -52,
            'Sprigs of heather are laid before the three markers, as they are in the First Highlands.')
    d.trail([(-72, -52), (-43, -52), (-43, -37)], True)
    d.walk('Names of the valley', [(-72, -52), (-43, -52), (-43, -37)])
    for x, yaw in [(-63, 26), (-54, 0), (-45, -26)]:
        d.marker(x, -58, yaw, 1.93)
        d.put('rosette', x, -58, 0, .9, sink=.19)
        d.put('lantern', x-2, -56, yaw, 1.33)
        d.beds(x+1, -56, 10, ('violet', 'lily', 'nature.plant-purpleflower-01'))
        d.put('seat', x-1, -46, 180, 1.33)
    d.person('edda', 'Edda', -60, -49, 'worker',
             'My mother could tell which valley a family came from by the shade of heather they brought.')
    d.houses(('cabin', -55, -23, 23, 1.62), ('lodge', -88, -17, 41, 1.98),
             ('lodge', -105, -23, -36, 1.76), ('cabin', -103, -76, 5, 1.4),
             ('cabin', -93, -107, 17, 1.38), ('hall', -98, -51, -8, 1.09))
    d.solid('canopy', -82, -55, 8, 1.46)
    d.solid(EXTRAS['physic'], -83, -48, -9, 1.17)
    d.solid('stonewell', -90, -43, -16, 1.07)
    d.solid('board', -104, -43, 6, 1.19)
    d.stores((-102, -8, -8, 'timber'), (-84, -29, 12, 'grain'), (-64, -29, 97, 'produce'),
             (-107, -67, 25, 'wine'), (-98, -86, 5, 'cargo'))
    d.supper((-54, -10, 6), (-60, -11, 21))
    d.place('Highland infirmary', -84, -42,
            'A covered worktable outside the clinic serves patients arriving from the lower city.')
    d.person('sovra', 'Sovra', -83, -44, 'woman',
             'We take the lower lane to walk people home. The climb to the records office can wait.')
    d.person('arev', 'Arev', -91, -25, 'scribe',
             'I copy letters for the wounded. Most start with a request to bring something warmer to wear.')
    d.trees(('birch', -39, -26, 1.62), ('birch', -63, -14, 1.37),
            ('pine', -81, -76, 1.76), ('pine', -101, -114, 1.83),
            ('lime', -91, -60, 1.54), ('birch', -106, -33, 1.27))
    # The exposed water route and inspection station are separate from
    # the council's restricted archive. Stone copings keep feet off the lip.
    for row in (-77, -37):
        x = -139
        for j in range(-1, 2):
            d.put('stream', x, row+10*j, 0, 2, sink=-.22)
            d.put('pads', x-1., row+10*j, 17*j, 1.1, sink=-.246)
            d.put('lotus', x+2., row+10*j, 44*j, 1.13, sink=-.251)
            for side in (-1, 1):
                for offset in (-2.5, 2.5):
                    z = row+10*j+offset
                    d.put('ashlar', x+side*5.02, z, 90, 1., sink=4.42)
                    d.beds(x+side*6., z, 4, HEATH, .91)
        for s in (-1, 1):
            d.put('ashlar', x, row+s*15, 0, 2., sink=9.42)
        for u, v, w, depth in [(x, row+15, 10., .85), (x, row-15, 10., .85),
                                (x-5, row, .78, 30.), (x+5, row, .78, 30.)]:
            d.r.box('channel coping', *d.xy(u, v), 0, w, .78, depth)
        for j in (-10, 0, 10):
            d.trees(('pine', -153, row+j, 1.68+j*.021))
    d.trail([(-127, 0), (-127, -57), (-127, -96), (-116, -96)])
    d.walk('Water inspection', [(-127, 0), (-127, -57), (-127, -96), (-116, -96)])
    d.houses(('watch', -145, -13, 14, 1.52), ('cabin', -134, -107, 39, 1.41))
    d.desk(-135, -57, 92)
    d.person('morden', 'Morden', -131, -57, 'worker',
             'Check the two waterlines against each other. A change here gives us time to clear the lower channel.')


def _stonewatch(d):
    d.place('Stonewatch approach', 145, 0,
            'Caravans pass between the city muster yard and the road to Stonewatch.')
    d.place('Trial terrace', 119, -59,
            'The endurance course winds between the posts. The archers use the walled range to the east.')
    d.houses(('smith', 52, -24, -4, 1.22), ('smith', 93, -23, 8, 1.23),
             ('lodge', 104, -55, -12, 1.65), ('lodge', 85, -52, 12, 1.76),
             ('watch', 128, -103, -38, 1.56), ('barn', 99, -108, 7, 1.22),
             ('lodge', 104, -76, -24, 1.64), ('lodge', 130, -18, 18, 1.68))
    d.smithy(53, -12, -6)
    d.smithy(92, -11, 13)
    for x in (64, 81, 102):
        d.solid(EXTRAS['arms'], x, -18, -16, 1.23)
        d.solid(EXTRAS['quintain'], x+2, -17, -5, 1.09)
        d.beds(x, -18, 4)
    d.stores((62, -29, 84, 'timber'), (103, -29, 26, 'cargo'), (85, -30, 6, 'timber'),
             (104, -11, -8, 'wine'), (83, -72, 25, 'grain'), (92, -84, 12, 'timber'))
    d.person('krodan', 'Krodan Ironhand', 53, -8, 'smith',
             'Out at Stonewatch a tool has to work in a gloved hand. Try the grip with your mitts on.')
    d.person('velka', 'Velka Stonehide', 88, -7, 'merchant',
             'Reach overhead for me. If the harness shifts now, it will rub through by the second mile.')
    # The first half of the endurance trial uses a slalom. Keep its lane
    # represented in the same geometry the controller will be testing.
    slalom = [(128, -37)]
    for i in range(6):
        x, z = 128, -46-8*i
        d.solid('rune', x, z, i*31, 1.14)
        slalom.append((x+4*(-1)**i, z))
        d.put('chips', x+1, z, 48*i, 1.18, sink=.15)
    slalom.extend([(128, -94), (116, -94)])
    d.trail(slalom)
    d.walk('Ordan trial run', slalom)
    d.person('ordan', 'Trial Keeper Ordan', 123, -42, 'guard',
             'Take the first marker wide. Everyone who clips the second one started too close to the first.')
    d.fence((139, -91), (139, -44), 'rails')
    d.fence((142, -86), (158, -86), 'timbers')
    for x in (144, 150, 156):
        d.solid(EXTRAS['butt'], x, -83, 0, 1.32)
        d.put('hay', x, -84, 0, 1.14)
        d.put('post', x, -52, 0, .81)
    d.solid(EXTRAS['arms'], 156, -49, 32, 1.17)
    d.solid('warshelter', 154, -28, 151, 1.21)
    d.solid(WAR_TABLE, 155, -35, 0, 1.22)
    d.solid('board', 134, -29, 177, 1.14)
    d.put(FLAG, 150, -37, 22, 1.11)
    d.person('varka', 'Commander Varka', 151, -33, 'guard',
             'Two reports before I send a patrol into the pass. One from the scouts and one from the last wagon through.')
    d.trees(('pine', 80, -115, 1.63), ('birch', 110, -17, 1.46), ('pine', 152, -19, 1.22))


def _caravan(d):
    d.place('Caravan court', 133, 30,
            'Dispatch desks overlook the loading sheds. Pack teams water behind the stables.')
    d.houses(('barn', 130, 38, 175, 1.39), ('barn', 131, 74, -12, 1.24),
             ('store', 132, 13, 80, 1.19), ('shelter', 155, 26, -89, 1.11),
             ('cabin', 153, 50, -79, 1.45), ('watch', 134, 98, -24, 1.42))
    d.trail([(116, 24), (145, 24), (145, 63), (116, 63)])
    d.walk('Carrier yard', [(116, 24), (145, 24), (145, 63), (116, 63)])
    for i in range(4):
        d.solid('coach' if i%2 else 'wagon', 123+5*i, 47, 180, 1.08)
        d.put('hitch', 123+5*i, 43, 90, 1.23)
        d.stores((122+i*5, 84, 11*i, 'grain' if i%2 else 'cargo'))
    d.solid('stonewell', 153, 37, 28, 1.1)
    d.desk(126, 18, -8)
    d.desk(139, 30, -11)
    d.person('tovrek', 'Tovrek', 127, 21, 'worker',
             'The military road runs through the timber gate. Wait for the supply wagons to clear before you cross.')
    d.person('keldra', 'Quartermaster Keldra', 139, 26, 'merchant',
             'Tie each bundle so a single carrier can lift it. The last mile to Stonewatch is on foot.')
    d.person('marl', 'Marl', 151, 43, 'farmer',
             'The pack animals get the first bucket. By the time the drivers arrive our trough is full again.')


def _hearth_house(d, x, z, yaw, name, street, trade):
    """A family longhouse with a 4 m opening under the carved front beam."""
    def local(u, v):
        return shift(x, z, yaw, u, v)

    _roof(d, x, z, 12, 16, 4.83)
    d.plaza(x, z, 11., 'dirt')
    d.arch('dragons', *local(0, 8), yaw, 1.44)
    for side in (-1, 1):
        for v in (-6, -2, 2, 6):
            d.put(EXTRAS['tracery'] if abs(v) == 2 else 'ashlar',
                  *local(side*6, v), yaw+side*90, .8, sink=.09)
        d.r.box('longhouse side', *d.xy(*local(side*6, 0)), yaw, .51, 4., 16.)
        for v in (-8, 0, 8):
            _pier(d, *local(side*5.73, v), yaw-side*90, 4.86)
        d.put('lantern', *local(side*4, 9.3), yaw, 1.42)
        d.beds(*local(side*6, 9.), 8, HEATH, 1.82)
    for u in (-4, 0, 4):
        d.put('ashlar', *local(u, -8), yaw+180, .8, sink=.09)
        for v in (-6, -2, 2, 6):
            d.put(EXTRAS['flagstone'], *local(u, v), yaw, .8, sink=.217)
    d.r.box('longhouse back', *d.xy(*local(0, -8)), yaw, 12., 4., .51)
    d.put(EXTRAS['runner'], x, z, yaw, 1.27, sink=.002)
    d.put('coal', *local(0, -5.8), yaw, 1.55)
    d.supper((*local(3.42, 1.34), yaw+90))
    d.stores((*local(-3.3, -5.6), yaw, trade))
    d.put(CLOTH, *local(3.5, -5.79), yaw+6, 1.05, solid=True)
    y = d.solid('workbench', *local(-4, .3), yaw+90, 1.21)
    d.put('lantern', *local(-4, 1.12), yaw, .89, level=y)
    d.put(BOOKS if trade == 'cargo' else 'bread', *local(-4, .12), yaw+84, .99, level=y)
    d.walk(name, [(x, street), (x, z), local(0, -3)])
    d.trail([(x, street), local(0, 8.5)])


def _households(d):
    # Two relatives share a front door even while they disagree in public.
    _hearth_house(d, -83, 27, 180, 'Divided household', 0, 'wine')
    _hearth_house(d, -31, 75, 0, 'Carrier hearth', 98, 'grain')
    _hearth_house(d, -88, 75, 0, 'Loomkeeper hearth', 98, 'produce')
    _hearth_house(d, -31, 119, 0, 'Letter writer hearth', 142, 'cargo')
    d.place('Family courts', -83, 23,
            'Homes, drying lines and shared wells occupy the sheltered lanes behind the inn.')
    d.person('korin', 'Korin', -81, 29, 'korrath',
             'Vessa has every right to ask. I only wish she would speak to me before she takes our quarrel to the square.')
    d.person('vessa', 'Vessa', -90, 13, 'woman',
             'Korin and I still share the same supper. Asking who wrote a rule should hardly cost me my family.')
    d.person('velin', 'Velin', -29, 116, 'scribe',
             'I write letters for the families in the relief court. It helps to know who is waiting at the other end.')
    d.houses(('cabin', -67, 21, 129, 1.42), ('lodge', -102, 19, 147, 1.85),
             ('lodge', -69, 42, 145, 1.53), ('cabin', -102, 42, -98, 1.36),
             ('cabin', -103, 69, 68, 1.31), ('cabin', -71, 68, -122, 1.39),
             ('lodge', -69, 87, 139, 1.53), ('lodge', -46, 78, 21, 1.52),
             ('cabin', -14, 83, 169, 1.39), ('lodge', -68, 112, -39, 1.49),
             ('cabin', -85, 110, -12, 1.26), ('lodge', -46, 119, 23, 1.56),
             ('cabin', -13, 122, -54, 1.36), ('lodge', -14, 68, -31, 1.44))
    d.trail([(-116, 31), (-96, 31), (-96, 41), (-82, 45), (-56, 48)])
    d.trail([(-56, 112), (-38, 106), (-21, 106), (0, 112)])
    for x, z, turn in [(-72, 32, -18), (-90, 40, -68), (-101, 80, 8),
                       (-75, 78, 23), (-41, 63, 38), (-17, 107, -67), (-45, 131, 12)]:
        d.put('laundry', x, z, turn, 1.24)
        d.put('linen', x, z, turn, 1.24, sink=-.72)
        d.put('tub', *shift(x, z, turn, 1.8, .76), turn, 1.13)
        d.put('bucket', *shift(x, z, turn, .77, 1.21), turn, .93)
        d.beds(x, z, 6, HEATH)
    d.solid('stonewell', -82, 43, 0, 1.12)
    d.solid('well', -65, 129, 33, 1.32)
    d.solid('well', -39, 90, 13, 1.13)
    d.supper((-67, 11, 7), (-106, 30, 99), (-77, 104, 11), (-22, 113, 94))
    d.stores((-101, 10, 9, 'wine'), (-91, 34, 83, 'produce'), (-110, 45, -26, 'grain'),
             (-62, 29, 71, 'timber'), (-93, 61, -5, 'timber'), (-24, 90, 13, 'grain'),
             (-76, 122, 106, 'produce'), (-24, 132, -44, 'wine'))
    d.trees(('chestnut', -74, 47, 1.03), ('birch', -94, 22, 1.47),
            ('apple', -65, 77, 1.67), ('apricot', -103, 89, 1.67), ('plum', -19, 73, 1.72),
            ('apple', -77, 67, 1.47), ('birch', -19, 91, 1.59), ('pine', -97, 106, 1.49),
            ('birch', -64, 103, 1.31), ('pine', -42, 109, 1.4), ('birch', -14, 136, 1.83))


def _shelter(d):
    # Havra's common room and bread tables face the market. A separate
    # shelter court keeps vulnerable families out of its bustle.
    d.houses(('inn', -32, 27, 115, 1.6), ('shelter', -46, 42, 143, 1.13),
             ('watch', -134, 89, -134, 1.28), ('lodge', -146, 63, 73, 1.82),
             ('cabin', -149, 17, 142, 1.38))
    d.solid('firepit', -30, 45, 0, 1.41)
    d.put('cookpot', -33, 45, 0, 1.27)
    d.supper((-16, 21, 92), (-16, 26, 95), (-17, 31, 82), (-22, 43, 11),
             (-21, 47, -8), (-25, 11, 8), (-33, 11, 4))
    d.stores((-46, 20, 6, 'wine'), (-45, 26, -23, 'timber'), (-42, 11, 3, 'produce'),
             (-42, 49, 35, 'wine'), (-15, 43, 8, 'grain'))
    d.solid('stonewell', -46, 32, -17, 1.21)
    d.person('havra', 'Havra', -13, 24, 'merchant',
             'My cousins bring half the valley to supper. If you find a seat, you count as family.')
    d.trees(('beech', -12, 13, 1.15), ('plum', -49, 14, 1.71), ('birch', -38, 41, 1.33))
    d.place('Relief court', -133, 34,
            'Families arriving from the uplands register for beds beside the west gate kitchen.')
    d.solid(BIG_TENT, -143, 40, 86, 1.28)
    d.solid('warshelter', -126, 20, -3, 1.17)
    d.desk(-128, 26, 0)
    d.put('cookpot', -145, 26, 14, 1.28)
    d.supper((-141, 28, 59), (-124, 38, 82), (-124, 45, 84))
    d.stores((-139, 22, 101, 'grain'), (-149, 27, 31, 'wine'), (-140, 53, 34, 'produce'))
    d.person('mavra', 'Mavra', -131, 29, 'woman',
             'Tell me how many came over the pass with you. I am keeping one tent free for anyone still on the road.')
    for i in range(4):
        d.solid('tent', -140+i*5, 72, 173-i*5, 1.49)
        d.put('lantern', -139+i*5, 69, 1, 1.06)
        d.beds(-140+i*5, 73, 8, HEATH)
    d.trail([(-136, 0), (-136, 15), (-132, 31), (-131, 57), (-116, 61)])
    d.walk('Shelter roll', [(-136, 0), (-136, 15), (-132, 31), (-131, 57), (-116, 61)])


def _market(d):
    d.place('Lower Market', 38, 26,
            'The wool exchange opens on the public square. Carriers use the east aisle to reach the barns.')
    d.plaza(33, 28, 27, 'dirt')
    d.plaza(84, 27, 25, 'dirt')
    d.houses(('hall', 90, 16, -11, 1.41), ('shelter', 83, 41, 168, 1.18),
             ('store', 104, 30, -72, 1.25), ('lodge', 68, 18, 122, 1.4),
             ('hall', 33, 74, 2, 1.37), ('store', 14, 69, 74, 1.31),
             ('barn', 91, 71, 2, 1.41), ('store', 71, 78, 14, 1.13),
             ('lodge', 89, 112, -123, 1.35), ('cabin', 18, 112, 149, 1.36))
    d.stalls((19, 13, 173, 'produce'), (30, 12, 181, 'grain'), (42, 13, 188, 'wine'),
             (18, 42, 6, 'wine'), (30, 44, -4, 'produce'), (43, 43, -12, 'cargo'),
             (67, 42, 11, 'grain'), (100, 45, -33, 'produce'), (79, 27, 181, 'cargo'),
             (24, 87, 2, 'wine'), (38, 88, 6, 'grain'), (83, 86, 3, 'produce'))
    d.solid('board', 18, 24, -121, 1.17)
    d.desk(23, 22, 183)
    d.solid('bell', 14, 33, 96, 1.1)
    d.solid('stonewell', 47, 23, 0, 1.33)
    d.solid('wagon', 68, 28, 75, 1.12)
    d.solid('coach', 98, 84, 97, 1.14)
    d.stores((67, 35, 21, 'grain'), (87, 23, -10, 'cargo'), (74, 62, -18, 'timber'),
             (76, 88, 24, 'wine'), (13, 78, 73, 'grain'), (48, 82, -11, 'timber'),
             (78, 33, -16, 'cargo'), (89, 34, 13, 'grain'), (106, 63, -11, 'cargo'))
    d.solid('canvas', 40, 34, 191, 1.11)
    d.solid('canvas', 99, 37, 177, 1.06)
    for x, z, yaw in [(23, 33, -5), (30, 33, 11), (35, 22, 181), (48, 34, 8)]:
        d.solid(CLOTH, x, z, yaw, 1.19)
        d.put('awning', x, z, yaw, 1.13)
        d.put('basket', x+1.72, z+.4, 3, 1.26)
        d.put('tub', x-1.65, z-.4, 19, 1.12)
    d.trail([(0, 28), (56, 28), (56, 36), (71, 36)])
    d.trail([(109, 0), (109, 55), (110, 98)])
    d.walk('Wool traders', [(0, 28), (56, 28), (56, 36), (63, 36)])
    d.person('durnak', 'Durnak', 31, 16, 'merchant',
             'A spool of thread or a new pack strap? The big caravans always forget the little things.')
    d.person('odrava', 'Odrava', 21, 25, 'merchant',
             'Wool weighed after rain can start a feud. We settle the weight here before the buyer leaves.')
    d.person('branik', 'Branik', 92, 26, 'worker',
             'I mark each parcel twice. Once on the cloth and once on a wooden tag beneath the cord.')
    d.person('runa', 'Runa', 39, 38, 'merchant',
             'These cloaks are woven in the family courts across the way. That red stripe is my sister’s work.')
    for x in (17, 42, 78, 102):
        d.r.bunting(*d.xy(x, 0), 90, 1.28)
        d.r.bunting(*d.xy(x, 55), 90, 1.18)
    d.trees(('lime', 45, 67, 1.32), ('lime', 12, 47, 1.12), ('chestnut', 66, 64, 1.08),
            ('plum', 94, 42, 1.34), ('birch', 76, 45, 1.63), ('apple', 68, 90, 1.21))


def _byres(d):
    d.houses(('lodge', 41, 119, -31, 1.38), ('cabin', 17, 131, 21, 1.21),
             ('lodge', 67, 114, 67, 1.41), ('cabin', 68, 131, 31, 1.26))
    d.solid('graincart', 74, 107, -31, 1.21)
    d.solid('wagon', 24, 123, 84, 1.13)
    d.solid('coop', 44, 131, 44, 1.16)
    d.solid('coop', 49, 131, 27, 1.16)
    d.solid('stonewell', 43, 106, 9, 1.1)
    d.solid('hayshed', 28, 112, 91, 1.19)
    d.put('haystack', 28, 112, 91, .93)
    d.stores((75, 121, 64, 'grain'), (42, 137, 22, 'produce'), (28, 136, -13, 'wine'),
             (82, 119, 5, 'timber'), (50, 123, 33, 'timber'))
    for x in (-54, -28, 28, 54):
        d.r.field(*d.xy(x, 155), 4, 3, 0, ('apricot', 'plum', 'apple'))
    # Grain terraces and seasonal shelters just beyond the southern gate.
    for s in (-1, 1):
        d.r.field(*d.xy(s*43, 191), 13, 10, s*8)
        d.houses(('mill' if s < 0 else 'barn', s*71, 188, -s*27, 1.26))
        d.put('hayshed', s*19, 199, 15*s, 1.42)
        d.put('haystack', s*19, 199, 15*s, 1.21)
        d.solid('wagon', s*26, 191, 19*s, 1.14)
        d.stores((s*24, 184, 12*s, 'grain'), (s*59, 193, s*61, 'timber'))
        d.trail([(0, 206), (s*59, 206), (s*64, 197)])
        for i in range(8):
            d.put('sunflower', s*(32+2*i), 203-i*.18, 21*i, 1.26, sink=.07)


def _curtain(d, a, b, courses):
    """Straight stone runs share a collider between two watchstones."""
    yaw = degrees(atan2(a[1]-b[1], b[0]-a[0]))
    length = dist(a, b)
    count = max(1, round(length/7.5))
    scale = length/count/5
    for i in range(count):
        x, z = shift(*a, yaw, length*(i+.5)/count, 0)
        y = _level(d, x, z)-.24
        for _ in range(courses):
            y = d.put('ashlar', x, z, yaw, scale, level=y-.04)
        d.put('merlon', x, z, yaw, scale, level=y-.07)
    d.r.box('rampart', *d.xy((a[0]+b[0])/2, (a[1]+b[1])/2), yaw,
            length, courses*5*scale, scale*.53)


def _fortifications(d):
    # The south walls change material at the caravan yard. The only
    # cross gates are on the cardinal streets, all with open central bays.
    d.arch('dragons', 0, 171, 0, 4.13)
    d.arch('dragons', -172, 0, -90, 2.97)
    d.arch('gate', 172, 0, 90, 2.29)
    for side in (-1, 1):
        _watchstone(d, side*16, 171, 0, 3.15, 3, 'totem')
        d.marker(side*11, 183, -side*28, 1.73, 'elder')
        d.put('coal', side*9, 164, 0, 1.96)
        d.put(FLAG, side*9, 177, -side*38, 1.65)
        _curtain(d, (side*18, 171), (side*79, 171), 2)
        _curtain(d, (side*79, 171), (side*172, 93), 1)
        _watchstone(d, side*80, 170, side*37, 2.67, 3)
        _watchstone(d, side*124, 133, side*37, 1.97)
        _watchstone(d, side*172, 93, 90*side, 2.47, 3)
        for z in (-85, -51, 51):
            _watchstone(d, side*172, z, side*90, 2.14)
        for direction in (-1, 1):
            x = side*172
            if side < 0:
                _watchstone(d, x, direction*13, -90, 2.41, 3, 'totem')
                _curtain(d, (x, direction*14), (x, direction*85), 1)
            else:
                d.houses(('watch', x, direction*19, 88, 1.93))
                d.fence((x, direction*24), (x, direction*85), 'timbers', 1.7)
            d.put(FLAG, x+side*8, direction*9, 45*direction, 1.61)
            d.put('coal', x-side*9, direction*7, 0, 1.73)
            d.marker(x+side*15, direction*10, side*90, 1.83, 'totem')
        _curtain(d, (side*172, 85), (side*172, 93), 1)
        d.ledge('crag', side*167, -97, side*41, 1.71, 3.1)
        d.ledge(BASALT, side*160, -108, -side*47, 1.53, 3.4)
        for x, z, scale in [(88, 163, 1.12), (106, 139, 1.27), (137, 115, 1.63), (155, 101, 1.22)]:
            d.trees(('pine', side*x, z, scale))
        for i in range(4):
            x, z = 95+16*i, 145-13*i
            d.ledge('boulder', side*x, z, 31*i, 1.34, .96)
            d.beds(side*x, z, 12, HEATH, 3.5)


def _avenues(d):
    # Gaps at the market, crossroads and hearing ring keep the route legible.
    for side in (-1, 1):
        for z in (15, 38, 66, 87, 108, 129, 151):
            d.marker(side*8, z, -side*90, 1.43 if z%2 else 1.06,
                     'totem' if z in (15, 66, 129) else 'rune')
        for z in (22, 48, 77, 117, 137):
            d.put('lamp', side*7.36, z, side*90, 1.67, sink=.22)
        for x in (-153, -132, -102, -86, -61, -47, -26, 28, 42, 68, 84, 101, 125, 153):
            d.put('lamp', x, side*6.3, 90-side*90, 1.56, sink=.27)
            if x%2 == 0:
                d.r.planter(*d.xy(x+1.2, side*6.3))
        for z in (13, 46, 68, 89):
            d.put('lamp', 111*side, z, 90*side, 1.32, sink=.22)
        for x in (-103, -84, -65, -37, -24, 25, 44, 71, 90, 104):
            d.put('lamp', x, 55+side*4.9, 90-side*90, 1.31, sink=.23)
    for x, z in [(-7, 91), (7, 91), (7, 34), (-7, 34), (-106, 8), (85, -7)]:
        d.beds(x, z, 9, HEATH, 1.82)


def build(d):
    """Populate the K3 pad with civic buildings, households and road connections."""
    _street_plan(d)
    _longhall(d)
    _wings(d)
    _high_pass(d)
    _hearing(d)
    _west_quarter(d)
    _stonewatch(d)
    _caravan(d)
    _households(d)
    _shelter(d)
    _market(d)
    _byres(d)
    _fortifications(d)
    _avenues(d)
    d.grove(('pine', 'pine', 'birch', 'alpine/SM_Env_Pine_02'), HEATH, 127, .826)
