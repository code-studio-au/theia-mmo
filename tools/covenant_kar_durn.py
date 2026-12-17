"""Kar Durn, the confederated holds' mountain capital.

The Dwarven homeland settlement register and DW-M17–20 inform the rooms.
The surviving mountain is built over the public galleries on the level pad.
The freight road's northern continuation and the expedition route stay separate.
"""
import math

from covenant_streets import shift


ENV = 'dungeon-realms/SM_Env_Dwarf_'
PROP = 'dungeon-realms/SM_Prop_Dwarf_'
STONE = ENV+'Wall_Block_Cube_01'
ARCH = ENV+'Wall_Archway_01'
FLOOR = ENV+'Floor_02'
PILLAR = ENV+'Pillar_01'
CAP = ENV+'Pillar_Cap_01'
TRIM = ENV+'Wall_Trim_01'
SPIRE = ENV+'Obelisk_01'
COG = PROP+'Cog_Box_02'
CHEST = PROP+'TreasureChest_01'
BASALT = 'dark-fantasy/SM_Env_Cliff_Basalt_01'
QUARTZ = 'dungeon-realms/SM_Env_Crystals_Cluster_Large_01'
COUNCIL = 'kingdom/SM_Prop_Table_War_Preset_01'
FLAG = 'kingdom/SM_Prop_Flag_02'
BANNER = 'kingdom/SM_Prop_Banner_01'
BADGE = 'kingdom/SM_Wep_Shield_02'
RUNNER = 'kingdom/SM_Prop_Rug_05'
BRONZE = 'saga/SM_Prop_Statue_03'
GRATE = PROP+'Fire_Pit_01'
EMBER = 'dungeon-realms/SM_Env_Lava_Plane_01'
COALS = 'ancient-empire/SM_Prop_Brazier_01_Insert_02'
BOOKS = 'kingdom/SM_Prop_Books_01'
MAP = 'kingdom/SM_Prop_Map_01'
TENT = 'kingdom/SM_Bld_Tent_Large_01'
PINES = ('pine', 'pine', 'alpine/SM_Env_Pine_02', 'birch')
HEATH = ('fern', 'grasses', 'chips', 'nature.rock-small-02', 'aster')


def _pave(d, x, z, width, length, step=12):
    """Bed the carved slabs in ashlar. The ground is the collision surface."""
    scale = step / 5
    # The top of Floor_02 has chipped corners and deep joints. Exposing only
    # the highest vertices leaves snow in the cuts. A cube's upper face spans
    # all 5 x 5 m and supplies the continuous mortar bed underneath the tiles.
    depths = {}
    for key, top in ((STONE, .018), (FLOOR, .074)):
        lo, hi = d.r.models[key]['bounds']
        depths[key] = (hi[1]-lo[1])*scale-top
    for i in range(width):
        for j in range(length):
            a, b = x+step*(i+.5-width/2), z+step*(j+.5-length/2)
            d.put(STONE, a, b, 0, scale, sink=depths[STONE])
            d.put(FLOOR, a, b, 90*((i+j)%4), scale, sink=depths[FLOOR])


def _floor(d, x, z, width, length, roof, step=12):
    """A continuous ceiling and flush tiles over the actual controller floor."""
    _pave(d, x, z, width, length, step)
    y = d.r.ground(*d.xy(x, z))
    scale = step / 5
    for i in range(width):
        for j in range(length):
            a, b = x+step*(i+.5-width/2), z+step*(j+.5-length/2)
            d.put(FLOOR, a, b, 0, scale, level=y+roof-.27)
    d.r.box('vault', *d.xy(x, z), 0, step*width, .7, step*length, y+roof-.27)


def _wall(d, x, z, yaw, bays, *, doors=(), levels=1, step=12, windows=False):
    """Local +Z faces the street. Arch jambs leave the full centre open."""
    scale = step/5
    for i in range(bays):
        a, b = shift(x, z, yaw, step*(i+.5-bays/2), 0)
        door = i in doors
        y = d.r.ground(*d.xy(a, b))-.1
        for j in range(levels):
            model = ENV+('Wall_Window_02' if windows and (i+j)%2 else 'Wall_01')
            d.put(ARCH if door and not j else model, a, b, yaw, scale, level=y+step*j)
            u, v = shift(a, b, yaw, 0, .34*scale)
            d.put(TRIM, u, v, yaw, scale, level=y+step*(j+1)-.85*scale)
        if door:
            for side in (-1, 1):
                u, v = shift(a, b, yaw, side*2.15*scale, 0)
                d.r.box('arch jamb', *d.xy(u, v), yaw, .7*scale, step, .78*scale)
            d.r.box('arch lintel', *d.xy(a, b), yaw, step, step*levels-3.5*scale,
                    .78*scale, y+3.5*scale)
        else:
            d.r.box('hold stone', *d.xy(a, b), yaw, step, step*levels, .67*scale)


def _gate(d, x, z, yaw, scale):
    # The model includes ten metres of foundation below its opening.
    # Cross sections at the sill and spring line measure 6.31 m across.
    d.put(ENV+'Gate_01', x, z, yaw, scale, sink=9.82*scale)
    y = d.r.ground(*d.xy(x, z))
    for side in (-1, 1):
        u, v = shift(x, z, yaw, side*12.05*scale, 0)
        d.r.box('gate pier', *d.xy(u, v), yaw, 17.9*scale, 34*scale, 7.65*scale)
    d.r.box('gate lintel', *d.xy(x, z), yaw, 6.25*scale, 28*scale, 7.65*scale, y+6.4*scale)
    # The gate's three panels step back from the central relief. Dress the
    # projecting central panel, the sloping piers and their recessed flanks
    # at the local depths of those faces, including the three outer gates.
    def relief(key, lateral, projection, height, size):
        a, b = shift(x, z, yaw, lateral*scale, projection*scale)
        d.put(key, a, b, yaw, size*scale, level=y+height*scale)

    relief(BADGE, 0, 3.24, 13.3, 9.8)
    for side in (-1, 1):
        relief(FLAG, side*6.18, 2.43, 10.4, 1.55)
        relief(BANNER, side*12.22, 1.14, 12.33, 5.58)
        relief(TRIM, side*12.22, 1.04, 24.35, 1.22)
        relief(BADGE, side*17.96, 1.58, 13.76, 4.62)
        # Bronze founders sit on the broad sill above the public notice wall.
        relief(TRIM, side*12.22, .91, 7.05, 1.44)
        relief(STONE, side*12.22, .15, 5.35, .55)
        relief(BRONZE, side*12.22, 1.14, 8.05, .95)


def _beacon(d, x, z, size, tiers, yaw=0):
    y = d.r.ground(*d.xy(x, z))-.14
    for i in range(tiers):
        d.put(STONE, x, z, yaw, size/5, level=y+size*i)
        for turn in range(0, 360, 90):
            a, b = shift(x, z, turn+yaw, 0, size*.5)
            d.put(TRIM, a, b, turn+yaw, size/5, level=y+size*(i+.81))
    d.put(SPIRE, x, z, yaw, size*.26, level=y+size*tiers-.08)
    d.r.box('beacon', *d.xy(x, z), yaw, size, size*tiers, size)


def _column(d, x, z, height):
    y = d.r.ground(*d.xy(x, z))-.08
    scale = height/6.
    d.put(PILLAR, x, z, 0, scale, level=y)
    d.put(CAP, x, z, 0, scale, level=y+5*scale-.04)
    d.r.box('vault column', *d.xy(x, z), 0, 1.23*scale, height, 1.23*scale)


def _brazier(d, x, z, scale=1.):
    y = d.solid(PROP+'Brazier_01', x, z, 0, scale)
    d.put(COALS, x, z, 45, .94*scale, level=y-.49*scale)
    d.put(EMBER, x, z, 45, .183*scale, level=y-.23*scale)
    a, b = d.xy(x, z)
    d.r.light(a, y+.48, b, 340000, 15)


def _chandelier(d, x, z, height):
    a, b = d.xy(x, z)
    y = d.r.ground(a, b)+height
    scale = height/16.
    d.put(PROP+'Chandelier_01_Preset', x, z, 0, scale, level=y-9.48*scale)
    d.r.light(a, y-8.8*scale, b, 490000, 26)


def _table(d, x, z, yaw, records=False):
    y = d.solid(PROP+'Table_03', x, z, yaw, 1.07)
    for side in (-1, 1):
        d.put(PROP+'Chair_Bench_01', *shift(x, z, yaw, 0, side*1.22), yaw, 1.37)
    objects = ([(MAP, -.2, 0), (BOOKS, .98, .05), ('lantern', -1.38, -.12)] if records else
               [('bread', -.4, .12), ('mug', -1.24, .31), ('mug', .68, -.39),
                ('cheese', .25, -.06), ('lantern', 1.38, .04)])
    for i, (key, a, b) in enumerate(objects):
        d.put(key, *shift(x, z, yaw, a, b), yaw+11*i, level=y-.009)


def _audience(d):
    """The long witness aisle turns towards Bromund's seat in the east."""
    y = d.r.ground(*d.center)
    # Twin lengths of woven carpet leave the stone visible along the sides.
    for side in (-1, 1):
        for z in (-26, -46, -66, -86, -106):
            d.put(RUNNER, side*1.02, z, 0, 2., level=y+.076)
        for x in (8.1, 20.1):
            d.put(RUNNER, x, -84+side*.625, 90, 1.2, level=y+.076)
        for z in (-71.5, -91.5):
            _table(d, side*14, z, 0, True)
        for z in (-46, -105):
            d.put(BANNER, side*34.83, z, -90*side, 6.3, level=y+7.9)
            d.put(BADGE, side*34.55, z, -90*side, 2.85, level=y+17.3)
        for z in (-42, -54, -96, -108):
            d.put(BADGE, side*15.1, z, -90*side, 2.86, level=y+12.35)
            for offset in (-2.54, 2.54):
                d.put(BANNER, side*18, z+offset, 0 if offset > 0 else 180, 3.65, level=y+7.4)
    # The court has a lower ring of electors' seats and a pair of long
    # grates. Keep the straight witness path and both side doors unobstructed.
    for side in (-1, 1):
        for x in (17.8, 21.8):
            d.solid(PROP+'Chair_Bench_01', x, -84+side*7.4, 180 if side > 0 else 0, 1.65)
        d.solid(GRATE, 20, -84+side*4.7, 90, .92, sink=-.05)
    for z in (-78.5, -89.5):
        d.put(FLAG, 34.8, z, -90, 1.8, level=y+4.25)
        d.put(BADGE, 34.3, z, -90, 3.9, level=y+14.9)
    d.put(BADGE, 34.07, -84, -90, 6.9, level=y+12.35)
    a, b = d.xy(29, -84)
    d.r.light(a, y+6., b, 490000, 20)


def _great_hall(d):
    # The central vault is twice the height of the four side rooms. The
    # thanes meet east of the through aisle, with the public benches opposite.
    d.place('Great Hall', 4, -84, 'The thanes sit across from the witnesses. Each hold speaks for its own people.')
    d.place('Treaty Archive', 55, -46, 'Aldrun preserves the records of the first trade road alongside the works of its builders.')
    d.place('Custody Hall', -54, -46, 'Cooperatives lodge tools and valuables with Uldin under a double tally.')
    _floor(d, 0, -72, 6, 8, 24)
    _gate(d, 0, -24, 0, 1.72)
    _wall(d, 0, -120, 180, 7, step=10, doors=(3,), levels=2)
    for side in (-1, 1):
        _floor(d, side*60, -72, 4, 8, 12)
        _wall(d, side*36, -72, side*90, 8, doors=(3, 4), levels=2, windows=True)
        _wall(d, side*84, -72, side*90, 8, doors=(3, 4), windows=True)
        _wall(d, side*60, -24, 0, 4, doors=((1,) if side > 0 else (2,)), windows=True)
        _wall(d, side*60, -72, 0, 4, doors=(1, 2))
        _wall(d, side*60, -120, 180, 4, windows=True)
        for z in (-24, -120):
            _beacon(d, side*36, z, 10, 4)
            _beacon(d, side*84, z, 8, 3)
        for z in (-42, -54, -96, -108):
            _column(d, 18*side, z, 24)
            d.put(FLAG, 15.5*side, z, -90*side, 1.42, sink=-3.9)
        for z in (-40, -104):
            _chandelier(d, side*59, z, 12)
            _brazier(d, 10*side, z, 1.19)
        for x in (45, 63, 74):
            _column(d, side*x, -24, 12)
            d.put(SPIRE, side*x, -24, 0, 1.44, sink=-11.89)
        for x in (24, 30):
            for z in (-39, -46, -53):
                _table(d, side*x, z, 90)
        for x in (44, 75):
            for z in (-47, -96):
                _column(d, side*x, z, 12)
        for z in (-71, -93, -111):
            d.solid(PROP+'Chair_Bench_01', side*10, z, 90, 1.62)
        for z in (-89, -112):
            d.solid(SPIRE, side*80, z, side*90, 1.31)
        d.solid(FLAG, side*29, -14, 0, 1.53, sink=-.73)
    for z in (-50, -84, -108):
        _chandelier(d, 0, z, 24)
    d.solid(PROP+'Throne_01', 32, -84, -90, 1.55, sink=.1)
    for z in (-76, -92):
        d.solid(SPIRE, 31, z, -90, 1.8)
        _brazier(d, 26, z, 1.28)
    d.solid(COUNCIL, -26, -84, 31, 1.73)
    for z in (-80, -74, -88):
        _table(d, -17, z, 90, True)
    for side in (-1, 1):
        for x in (45, 64, 74):
            _table(d, side*x, -35, 0, True)
            _table(d, side*x, -56, 0, True)
        for z in (-99, -106):
            for x in (49, 69):
                _table(d, side*x, z, 0, side > 0)
        d.solid('board', side*41, -61, -15*side, 1.54)
        d.solid('board', side*72, -61, -12*side, 1.54)
    for z in (-33, -45, -57):
        d.solid(CHEST, -80, z, 90, .95)
        d.solid(SPIRE, 79, z, -90, 1.55)
        d.desk(71, z+4, -90)
    for x in (-76, -61, -46):
        d.stores((x, -114, 6, 'wine'), (x+4, -114, 6, 'grain'))
        d.solid('cookpot', x, -88)
        d.solid('firewood', x+4, -88)
    for x in (46, 58, 70):
        d.solid(PROP+'Cog_Box_01', x, -113, 15, 1.32)
        d.put(PROP+'Cog_Pile_02', x+3, -113, 4, 1.3)
    _audience(d)
    d.walk('Audience before the holds', [(0, 8), (0, -84), (25, -84)])
    d.walk('Great Hall cross aisle', [(-108, -66), (0, -66), (108, -66)])
    d.walk('Records and works', [(54, 0), (54, -66), (54, -93)])
    d.walk('The custody ledger', [(-54, 0), (-54, -66), (-54, -93)])


def _mountain(d):
    d.place('North Gallery', 0, -146, 'A freight passage runs beneath the ridge. Maintenance crews work the separate galleries on the west.')
    # Roof the north road with fitted masonry and then build the mountain
    # over it. The collision slab is above a continuous passable ground plane.
    _floor(d, 0, -156, 1, 6, 12)
    _wall(d, 0, -192, 180, 1, doors=(0,))
    for side in (-1, 1):
        _wall(d, side*6, -156, 90*side, 6)
        for z in (-127, -146, -165, -184):
            _brazier(d, side*4.35, z, .73)
        for i in range(10):
            x, z = side*(28+14*i), -190+6*i+i*i*.48
            d.ledge(BASALT, x, z, side*(12-8*i), 1.94+i%3*.38, 4.5)
            d.ledge('crag', x+side*5, z-5, 43*i, 2.16+i%3*.49, 3.2)
            d.ledge('shelf', x, z+9, -6*i, 1.46+i%2*.26, 4.7)
        for x in (42, 67, 92):
            d.ledge(BASALT, x*side, -140, -13*side, 2.45+x%3*.32, 4.)
        for z in (-106, -75, -48):
            _beacon(d, side*88, z, 7, 3)
        d.put(QUARTZ, side*19, -191, 48*side, 1.8, sink=.7)
        d.solid(SPIRE, side*10, -196, 0, 2.1)
    y = d.r.ground(*d.center)
    for i, z in enumerate(range(-178, -125, 14)):
        d.put('shelf', 0, z, 9*i, 2.44, level=y+11.3)
        d.put(BASALT, 0, z, 8*i, 2.22, level=y+15)
    # Vary the roofline along the natural seam. Keep the gate fully visible.
    for i, x in enumerate(range(-76, 81, 19)):
        height = 24 if abs(x) <= 38 else 12
        for j, z in enumerate((-116, -99, -82, -65, -48)):
            d.put('shelf', x, z, (i*93+j*42)%360, 1.84, level=y+height)
            d.put(BASALT, x, z, i*13+j*7, (2.85-j*.39)+(i%3)*.14, level=y+height+4)
        d.put('crag', x, -100, i*23, 3.25+i%3, level=y+height+18)
    d.walk('The north freight vault', [(0, -84), (0, -192), (0, -212)])


def _ramparts(d):
    # The south curtain has two angled returns. Freight enters from the
    # west, the expedition road passes east under a matching gate.
    for x, z, yaw in ((180, 0, 90), (-180, 0, 270), (0, 180, 0)):
        _gate(d, x, z, yaw, .98)
        for side in (-1, 1):
            _beacon(d, *shift(x, z, yaw, side*24, 0), 8, 3)
            d.solid(SPIRE, *shift(x, z, yaw, side*9, 9), yaw, 1.84)
            for reach in (42, 72):
                _wall(d, *shift(x, z, yaw, side*reach, 0), yaw, 3, step=10)
            _beacon(d, *shift(x, z, yaw, side*86, 0), 8, 2)
    for side in (-1, 1):
        _wall(d, side*133, 133, 45*side, 13, step=94*2**.5/13)
        for n in (105, 133, 161):
            _beacon(d, side*n, 266-n, 8, 2, side*45)


def _ways(d):
    d.crossroads('Hold market', 'Deepsteel way', (True, True))
    d.branch('Great Hall aisle', [(-108, -66), (0, -66), (108, -66)], True)
    d.branch('Chainmakers Road', [(-108, -66), (-108, 0), (-108, 108)], True)
    d.branch('Road of the Packs', [(108, -66), (108, 0), (108, 108)], True)
    d.branch('Furnace Row', [(-156, 58), (-108, 58), (0, 58), (108, 58), (156, 58)], True)
    d.branch('The Shift Walk', [(-108, 108), (0, 108), (108, 108)], True)
    d.branch('The Mill Cut', [(-54, 0), (-54, 58), (-54, 108)], True)
    d.branch('Hearth Road', [(54, 0), (54, 58), (54, 108)], True)
    d.branch('The Lower Track', [(-108, -40), (-134, -40), (-134, -12), (-134, 0)])
    d.branch('Muster Walk', [(108, -42), (144, -42), (144, 0)])
    d.branch('Seven Hearths', [(-79, 108), (-79, 135), (79, 135), (79, 108)])
    d.walk('The Great Gate', [(0, 192), (0, 108), (0, 58), (0, -84)])
    d.walk('The Karvek road', [(-212, 0), (0, 0), (212, 0)])
    for x in (-146, -120, -95, -73, -40, -16, 16, 40, 73, 95, 120, 156):
        d.r.bunting(*d.xy(x, 0), 90, 1.21)
    for z in (15, 42, 70, 98, 124, 155):
        for side in (-1, 1):
            d.solid(SPIRE, 7*side, z, side*90, 1.23, sink=.16)
            d.put('lamp', 7*side, z+2.7, side*90, 1.44, sink=.11)
            d.beds(7*side, z, 6, HEATH, 2.1)
    for a in (-160, -80, 0, 80, 160):
        d.plaza(a, 0, 24)
    for z in (30, 71, 130, 172):
        d.plaza(0, z, 26)
    # The exposed approach is paved from the south gate to the hall.
    # Cover the open market terrace and join both city gates at the ends.
    _pave(d, 0, -6, 18, 3)
    _pave(d, 0, 96, 1, 14)
    for side in (-1, 1):
        _pave(d, side*144, 0, 6, 1)
        _brazier(d, side*8, -14, 1.76)
        _brazier(d, side*8, 29, 1.24)
        for z in (15, 42, 70, 98, 124, 155):
            d.put(BADGE, side*7, z+.62, 0, 1.56, sink=-2.8)
        for z in (-16, -4, 8):
            d.put(RUNNER, side*3.17, z, 0, 1.19, sink=-.076)


def _hammer(d):
    d.place('Hammer Court', -33, 24, 'The smiths balance a blade here before they stamp it. Harness fittings are tested beside the western hearth.')
    d.place('The Twin Crucibles', -137, 49, 'Two smelting towers work alternate charges while the moulds cool in the casting yard.')
    # The furnace crews unload from the railhead across the road. Two
    # large melt houses and ingot yards back onto the western wall.
    for x in (-155, -126):
        d.solid(ENV+'Forge_Smelter_01', x, 28, 0, 1.34, sink=.5)
        d.solid(ENV+'Forge_Smelter_02', x, 47, 4, 1.18)
        d.solid(COG, x+8, 47, 12, 1.36)
        _brazier(d, x+7, 10, 1.1)
        for i in range(5):
            d.put('track', x-2.99*i, 11, 90, 1., sink=.176)
        d.stores((x-5, 49, 14, 'timber'), (x+2, 9, 0, 'cargo'))
        d.plaza(x, 35, 19)
    for x in (-86, -32):
        _wall(d, x, 47, 180, 3, step=10, windows=True)
        for u in (x-15, x+15):
            _beacon(d, u, 47, 6, 2)
        for i in (-1, 1):
            a = x+8*i
            d.solid(ENV+'Forge_01', a, 43, 180, 1.28)
            d.smithy(a, 34, 180)
            d.solid('workbench', a, 26, 180, 1.24)
            d.solid(PROP+'Weapon_Barrel_02', a+2.4, 26, 12, 1.17)
            d.stores((a+1, 17, 4, 'cargo'), (a-2, 21, 0, 'timber'))
        d.plaza(x, 29, 18)
    d.walk('Armour fitting', [(-32, 0), (-32, 24), (-32, 41)])
    # Students can walk the central bay of the testing shed and compare
    # armour against tools at working height on either side.
    _floor(d, -81, 82, 3, 2, 10, 10)
    _wall(d, -81, 72, 180, 3, doors=(1,), step=10)
    _wall(d, -81, 92, 0, 3, doors=(1,), step=10)
    _chandelier(d, -81, 82, 10)
    for x in (-96, -66):
        _wall(d, x, 82, 90, 2, step=10, windows=True)
        for z in (72, 92):
            _column(d, x, z, 10)
            d.put(SPIRE, x, z, 0, 1.03, sink=-9.93)
    for x in (-91, -71):
        d.solid('kingdom/SM_Prop_Camp_Weapon_Rack_01', x, 88, 180, 1.28)
        _table(d, x, 77, 0, True)
        d.solid('grindstone', x, 82, 33, 1.24)
    d.walk('Tempering shed', [(-81, 58), (-81, 108)])
    d.houses(('smith', -37, 74, 176, 1.32), ('smith', -21, 94, -74, 1.15),
             ('cabin', -43, 93, 72, 1.33), ('lodge', -17, 71, 191, 1.47))
    for x, z in [(-35, 86), (-21, 81), (-46, 66)]:
        d.solid('workbench', x, z, 13, 1.27)
        d.stores((x+3.3, z, 4, 'cargo'))
    for x, z in ((-155, 75), (-132, 82), (-124, 110)):
        d.solid('hoist', x, z, 135, 1.26)
        d.solid(COG, x+5, z-10, -12, 1.12)
        d.stores((x-8, z-9, 7, 'timber'))
    d.solid('stonewell', -118, 87, -7, 1.28)
    d.place('The Testing Shed', -81, 82, 'Apprentices check the balance of finished tools here and learn which flaws can be mended.')


def _railhead(d):
    d.place('The Maintenance Cut', -127, -40, 'Rurik keeps a public inspection bay beside the blocked workings. Survey crews mark safe supports in chalk.')
    d.place('The Chain House', -111, -15, 'Brynja teaches pattern work on a row of spare hoist gears.')
    # Dead-end mine track with two passing sidings. The cart line is separate
    # from the working inspection walk all the way to the head of the shaft.
    for x in (-145, -154):
        for i in range(20):
            d.put('track', x, -67+i*3, 0, 1., sink=.17)
        for z in (-19, -26, -33, -53):
            d.solid('orecart', x, z, 180, 1.06)
            for j in range(3):
                d.put('ore', x+.17*(j-1), z+.25*(j-1), 43*j, 1.42, sink=-.74)
        d.solid('derrick', x, -65, 0, 1.79)
    for z in (-15, -29, -44, -55):
        d.stores((-165, z, 90, 'cargo'), (-160, z, 90, 'timber'))
        d.put(PROP+'Cog_Pile_02', -140, z, 43, 1.32)
    d.houses(('hoist', -123, -60, -7, 1.39), ('hoist', -123, -23, 0, 1.28))
    for z in (-30, -48, -58):
        d.solid(COG, -98, z, -85, 1.42)
        d.put(PROP+'Cog_Pile_02', -98, z+3.8, 15, 1.33)
        d.solid('workbench', -102, z, -90, 1.24)
    d.solid('board', -117, -36, 182, 1.24)
    d.desk(-124, -35, 180)
    for x in (-136, -127, -118):
        d.solid('brace', x, -72, 0, 2.26)
    for z in (-88, -104):
        d.ledge(BASALT, -112, z, -12, 1.46, 2.3)
        d.ledge('crag', -126, z, 6, 1.83, 3.2)
    d.solid('cabin', -96, -15, -51, 1.39)
    d.plaza(-129, -42, 25)


def _market(d):
    d.place('Molda’s Long Hearth', 30, 33, 'The inn seats visiting makers with the oldest apprentices. A spare place at every table is reserved for late arrivals.')
    d.place('Caravan Exchange', 124, 43, 'Pack trains leave their seals with Sten. The mail bags travel under the driver’s bench.')
    d.solid('board', 11, -10, -8, 1.34)
    d.desk(17, -11, -9)
    d.solid('board', -13, -11, 15, 1.48)
    d.desk(-20, -12, 7)
    for side in (-1, 1):
        for i, x in enumerate((39, 65, 77, 90, 121, 151)):
            if side < 0 and x > 100:
                continue
            d.stalls((side*x, -10, -4*side, ('produce', 'grain', 'wine')[i%3]))
            d.put('sign', side*(x+4), -8, side*24, 1.13, sink=.28)
    for x in (20, 70, 84, 98):
        d.stalls((x, 11, 176, 'grain' if x in (20, 84) else 'produce'))
    # Vaulted common room. The kitchen faces the open middle aisle and
    # a shorter western door leads straight onto the south road.
    _floor(d, 30, 34, 3, 3, 10, 10)
    for z, yaw in ((19, 180), (49, 0)):
        _wall(d, 30, z, yaw, 3, doors=(1,), step=10, windows=True)
    for x in (15, 45):
        _wall(d, x, 34, 90, 3, doors=(1,), step=10, windows=True)
        for z in (19, 49):
            _beacon(d, x, z, 4.5, 3)
    for x in (21, 39):
        for z in (25, 30, 39, 44):
            _table(d, x, z, 90)
        _chandelier(d, x, 34, 10)
        d.stores((x, 53, 182, 'wine'))
    d.walk('The inn tables', [(30, 0), (30, 58)])
    d.houses(('store', 69, 28, 171, 1.3), ('hall', 89, 28, 174, 1.23),
             ('shelter', 72, 44, 6, 1.29), ('cottage', 94, 44, 4, 1.1),
             ('barn', 128, 25, 8, 1.38), ('barn', 155, 32, -88, 1.38),
             ('loft', 119, 19, 97, 1.1), ('store', 129, 76, -72, 1.23),
             ('shelter', 154, 80, 122, 1.22), ('hall', 129, 110, -76, 1.13))
    d.solid('stonewell', 81, 41, 6, 1.42)
    d.solid('board', 116, 42, 0, 1.32)
    d.desk(121, 40, 16)
    for i in range(5):
        x = 125+4*i
        d.solid('hitch', x, 35, 90, 1.13, sink=.25)
        d.put('bucket', x+1, 36, 8*i)
        d.put('hay', x, 33.6, 5*i, 1.19)
    for x, z, yaw in [(130, 49, 85), (147, 48, 78), (122, 85, 134), (139, 66, 107)]:
        d.solid('coach', x, z, yaw, 1.25)
        d.stores((x+4, z+2, 11, 'cargo'))
    for x, z in ((141, 93), (124, 92), (150, 69), (116, 12), (93, 51)):
        d.solid('wagon', x, z, 78, 1.1)
        d.stores((x, z-3, -4, 'grain'))


def _residences(d):
    d.place('The Clinic', 81, 82, 'Hegra treats travelling families and shift workers in the little stone infirmary beyond the well.')
    _floor(d, 81, 82, 3, 2, 10, 10)
    for z in (72, 92):
        _wall(d, 81, z, 0 if z == 92 else 180, 3, doors=(1,), step=10, windows=True)
    for x in (66, 96):
        _wall(d, x, 82, 90, 2, windows=True, step=10)
        for z in (72, 92):
            _column(d, x, z, 10)
            d.put(SPIRE, x, z, 0, 1.1, sink=-9.93)
    for x in (69, 73, 89, 93):
        for z in (75, 89):
            d.solid(PROP+'Bed_01', x, z, 0 if z == 75 else 180)
            d.put('tub', x+.94, z, 0, .8)
            d.put('bucket', x+.89, z+.72, 14)
    for x in (71, 91):
        d.solid('kingdom/SM_Prop_Workbench_Alchemy_01_Preset', x, 82, 90, 1.11)
        d.put('linen', x+2, 82, 90, 1.22)
        d.r.planter(*d.xy(x-2, 82))
    _chandelier(d, 81, 82, 10)
    d.walk('Clinic aisle', [(81, 58), (81, 108)])
    d.houses(('inn', 28, 81, 5, 1.39), ('lodge', 45, 91, 186, 1.56),
             ('loft', 44, 74, 182, 1.32), ('lean', 13, 87, 79, 1.12))
    for x in (17, 25, 34, 43):
        d.supper((x, 99, x%19), (x, 65, -x%23))
    # Shift households share yards, laundry and the hot well. The older
    # stone dwellings run under a common roof along the south curtain.
    d.houses(('lodge', -98, 122, 163, 1.62), ('cabin', -67, 120, 171, 1.49),
             ('lean', -50, 120, -176, 1.2), ('dormer', -32, 121, 175, 1.2),
             ('lodge', -15, 119, 186, 1.45), ('lodge', 17, 120, 177, 1.49),
             ('cottage', 34, 121, 173, 1.15), ('cabin', 53, 119, 184, 1.42),
             ('dormer', 67, 118, 179, 1.18), ('lodge', 96, 118, 174, 1.71),
             ('lodge', -88, 148, 105, 1.67), ('cabin', 92, 148, -86, 1.53))
    for side in (-1, 1):
        x = side*51
        _floor(d, x, 158, 6, 2, 10, 10)
        _wall(d, x, 148, 180, 6, doors=(0, 2, 4), step=10, windows=True)
        _wall(d, x, 168, 0, 6, step=10, windows=True)
        for pos in (-30, -10, 10, 30):
            _wall(d, x+pos, 158, 90, 2, step=10)
            _column(d, x+pos, 148, 10)
            d.put(SPIRE, x+pos, 148, 0, 1.04, sink=-9.88)
        for offset in (-20, 0, 20):
            a = x+offset
            for i in (-1, 1):
                d.solid(PROP+'Bed_01', a+i*6, 165, 180)
                d.put('tub', a+i*5, 165, 0, .98)
            _table(d, a-3, 156, 90)
            d.stores((a-6, 151, 5, 'wine'))
            d.solid('cookpot', a+1, 165)
            d.put('firewood', a+4, 165)
            d.solid('lamp', a-1, 146, 175, 1.21)
            d.r.planter(*d.xy(a+2, 146))
        for a in (20, 41, 64, 86):
            u = side*a
            d.put('laundry', u, 128, 9, 1.22)
            d.put('tub', u+1, 129)
            d.put('bucket', u-1, 129)
            d.supper((u+3, 142, side*12))
            d.beds(u, 143, 9, HEATH, 1.9)
        d.walk('West hearth' if side < 0 else 'East hearth', [(x+5, 135), (x+5, 161)])
    d.solid('stonewell', 12, 144, 11, 1.29)
    d.solid('stonewell', -13, 143, 17, 1.31)


def _expedition(d):
    d.place('Expedition Muster', 126, -42, 'Captain Harek’s crews prepare here before setting out for the highlands. The city posts keep a separate watch.')
    d.solid(TENT, 126, -58, -9, 1.23)
    d.solid(COUNCIL, 126, -48, -12, 1.31)
    d.solid('watch', 161, -55, -67, 1.83)
    d.solid('watch', 121, -76, -11, 1.69)
    d.solid('board', 116, -49, -11, 1.47)
    d.fence((115, -68), (143, -68), 'timbers', 1.13)
    d.fence((154, -35), (154, -15), 'timbers', 1.13)
    for x in (119, 128, 137):
        for z in (-24, -34):
            d.solid('tent', x, z, 11, 1.73)
            d.put('straw', x, z, 11, 1.57, sink=.36)
            d.put('sack', x+2, z, 15)
            d.put(PROP+'Weapon_Barrel_02', x-2, z, 17, 1.11)
        d.solid(FLAG, x, -65, 0, .97, sink=-.43)
        d.stores((x, -18, 13, 'cargo'))
    for z in (-29, -20):
        d.solid('firepit', 162, z, 0, 1.46)
        d.put('cookpot', 162, z, 35, 1.11)
        d.supper((166, z, 90))
        d.stores((160, z+3, 13, 'grain'))
    for z in (-30, -48, -60):
        d.solid('kingdom/SM_Prop_Dummy_Armour_01', 98, z, 90, 1.4)
        d.solid(PROP+'Weapon_Barrel_02', 102, z, 21, 1.25)
    d.houses(('barn', 97, -86, 92, 1.19), ('shelter', 143, -56, 27, 1.16),
             ('hall', 98, -16, -5, 1.19))
    d.walk('The muster table', [(108, -42), (126, -42), (126, -45)])


def _people(d):
    # The nine established settlement contacts and the campaign cast keep
    # their story roles. Greetings describe the place without advancing a quest.
    for row in (
        ('merrik', 'Merrik Brasscount', 9, -7, 'merchant',
         'A cartload? I can carry a cartload under one arm if you let me pick the cart. Put a weight on the notice.'),
        ('volda', 'Volda Runechalk', 59, -47, 'noble',
         'Sight along the columns. The builders laid out this whole hall with chalk, a cord and three lengths of wood.'),
        ('thorek', 'Thorek Bronzegrip', -20, 22, 'merchant',
         'My first sword had a fine edge and the balance of a coal shovel. My captain made me carry it for a year.'),
        ('berrit', 'Berrit Deepbuckle', -46, 24, 'worker',
         'Reach for your left boot. If the plates catch there, we can move a buckle.'),
        ('molda', 'Molda Ambermug', 27, 28, 'merchant',
         'The delegates dine in the Great Hall. The rest of us eat just as well here.'),
        ('sten', 'Sten Roadhammer', 123, 43, 'worker',
         'If your post came by cart, the driver signs for it here. Northbound loads go through the gallery.'),
        ('gundrik', 'Gundrik Coinhammer', 78, 7, 'merchant',
         'Buy the stout hinge. I can sell you the pretty one, but you’ll see me again next winter.'),
        ('hegra', 'Hegra Coalvein', 83, 83, 'worker',
         'Sit near the screen. Tell me how it happened, and leave your foreman’s account outside.'),
        ('uldin', 'Uldin Silverlock', -62, -43, 'merchant',
         'One mark on your receipt and one on my copy. We count your grandfather’s awl as carefully as a chest of silver.'),
        ('bromund', 'High Thane Bromund Stonevein', 27, -84, 'noble',
         'You may speak for yourself here. Every hold has a voice in this hall, and a duty to hear the others out.'),
        ('brynja', 'Brynja Flintwake', -100, -21, 'worker',
         'Hold a fresh tooth against the old one. The wear tells you how the shaft was set. Deepsteel obeys the same rules.'),
        ('rurik', 'Rurik Anvilmark', -128, -43, 'worker',
         'See the chips beneath that brace? Good stone still needs a patient eye. I check these supports on every shift.'),
        ('harek', 'Captain Harek', 130, -45, 'guard',
         'Walk the line before you shoulder a pack. See that the dwarf behind you has water and a sound lamp.'),
        ('aldrun', 'Historian Aldrun', 66, -44, 'noble',
         'Start with the treaty map. The road already had two names by the time the Human and Dwarven envoys signed.'),
        ('kelda', 'Kelda Hearthflint', -55, -95, 'worker',
         'Mind the hot handles. A late deputation can eat through three pots before anyone rises to speak.'),
        ('voln', 'Voln Inkstone', 61, -95, 'noble',
         'The survey copies lie flat until the ink sets. Roll them now and you will put two tunnels where there is only one.'),
        ('sigrun', 'Sigrun Chalkhand', -20, -89, 'noble',
         'I leave room beneath each testimony for the questions. A good hearing can run to the foot of the page.'),
        ('oskar', 'Oskar Thornshield', -5, -34, 'guard',
         'Visitors for the thanes take the middle aisle. The treaty shelves are through the east door.'),
        ('vigar', 'Vigar Brasslink', -2, -165, 'worker',
         'Listen to a laden axle under this vault. A loose pin makes a double beat long before you can see it.'),
        ('maera', 'Maera Ringfast', -85, 85, 'worker',
         'Keep the weight over your wrist. A tool can be beautifully sharp and still tire your hand by noon.'),
        ('brin', 'Brin Charwheel', -133, 51, 'worker',
         'We alternate the charges. One tower cools while the other takes the next cart of ore.'),
        ('hild', 'Hild Oathnail', -151, -38, 'worker',
         'Keep off the rails. The brake goes on before a cart is loaded, and I check it twice.'),
        ('fen', 'Fen Caskwright', 36, 95, 'merchant',
         'The inn takes the dark ale. I send the small casks to the shift houses for the evening meal.'),
        ('orna', 'Orna Ashmantle', -45, 152, 'worker',
         'Leave the muddy boots at the door. They make enough work for me at the laundry already.'),
        ('gunn', 'Gunn Greybraid', 38, 130, 'worker',
         'Two families share this hearth. Whoever comes home first puts the kettle on.'),
        ('tarin', 'Tarin Roadbell', -174, 6, 'guard',
         'Welcome from Karvek. Your wagon can go straight across to the exchange. Leave the melting yards clear.'),
        ('sif', 'Sif Flintlock', 171, -6, 'guard',
         'Report a damaged wheel before you take the incline. We have spare rims inside the wall.'),
        ('aldra', 'Aldra Coppersong', 3, 165, 'guard',
         'You can see the Great Gate from here. Follow the paired stones and you will come right to it.'),
        ('gerta', 'Gerta Greyaxe', 149, -47, 'guard',
         'The watch above the tents signals the change of shift. Any other call goes straight to the captain.'),
        ('vil', 'Vil Threadgold', 65, 40, 'merchant',
         'Cloth for the clinic stays wrapped until Hegra opens it. Armour straps go in the other crate.'),
    ):
        d.person(*row)


def build(d):
    d.place('Kar Durn', 7, -7, 'Civic notices face the hold market and the road beneath the mountain.')
    _ways(d)
    _great_hall(d)
    _mountain(d)
    _ramparts(d)
    _hammer(d)
    _railhead(d)
    _market(d)
    _residences(d)
    _expedition(d)
    _people(d)
    d.grove(PINES, HEATH, 137, .76)
