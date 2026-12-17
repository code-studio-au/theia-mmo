"""Public workplaces along the shared campaign roads.

These are local people and services in the orbit of the Human 1–80
campaign's freight crews, surveyors, witnesses and field teams. They do
not reveal the hidden investigation, settle ownership of the delegation
site, or assume a particular campaign outcome. Locations are metres east
and south of the district's signpost crossing.
"""
from covenant_streets import shift


# Controller checkpoints from the carriageway through the public entrances.
# Keep these separate from the decorative trail sweeps. Feet must pass the
# actual gate openings and counters in both directions.
YARD_WALKS = {
    'S3': ('Copper Court', [(-40, 0), (-40, 29), (-35, 44), (-35, 54), (-37, 59)]),
    'S4': ('Return Tent', [(64, 0), (64, 14), (61, 19), (61, 26)]),
    'S5': ('Last Light', [(-52, 0), (-52, -32), (-53, -49), (-50, -54)]),
    'S6': ('Copyists’ Green', [(0, -54), (12, -54), (16, -49), (25, -49), (34, -47), (45, -50)]),
    'S7': ('Cartwright’s Row', [(0, 60), (22, 60), (36, 60), (40, 62)]),
    'S8': ('Lantern School', [(60, 0), (59, 10), (57, 17), (56, 20)]),
}


def yard_walks(sites):
    for code, (name, points) in YARD_WALKS.items():
        x, z = sites[code]
        yield 'Yard · ' + name, [[x+u, z+v] for u, v in points]


# The cast and conversation data share a key so a new speaker never has
# to inherit the appearance of the old Seven Roads dialogue stand-in.
RESIDENTS = {
    'S3': [
        ('bela', 'Bela Pinch', -43, 59, 'dwarf', 'smith', True,
         'My father cut the pattern for those great wheels. I cast the little pins that keep them on their shafts. Follow the sparks south of the smithy.'),
        ('kesh', 'Kesh of the Moulds', -32, 55, 'korrath', 'worker', False,
         'I press a thumb into the sand beside every mould. When a batch comes back cracked I know which of us owes the yard a day.'),
        ('nelli', 'Nelli Brakefield', -38, 31, 'human', 'merchant', True,
         'New wheels come from Copper Court. For a patch, take the left track north. The wheelwright keeps a bench beside the broken wagon.'),
        ('ranek', 'Ranek Coil', -39, -14, 'dwarf', 'guard', False,
         'Two bells and we stop both lines. My sister works the far wheel. Even on the clearest morning I need a signal from her before I wave a cart through.'),
        ('vaya', 'Vaya Reedquill', 8, -24, 'aelari', 'scribe', True,
         'I post a copy of the safety sheet on the side of every load. My first week here the only copy went up the ridge in a locked strongbox.'),
        ('bram', 'Bram Littlejohn', 53, -16, 'human', 'worker', False,
         'I haul for three houses now. Blue cords go up to the barn, red to the scales and plain hemp straight back down the return lane.'),
        ('owen', 'Owen Tallow', 32, 16, 'human', 'merchant', False,
         'My cart is the one that smells of wax. An axle takes a good handful of grease. Ask the drover by the well how far a dry one gets.'),
        ('marda', 'Marda Hearth', 38, -51, 'dwarf', 'cook', True,
         'The night crew used to eat standing up between wagons. I set my table behind the barn where even the loudest driver has to come in on foot.'),
    ],
    'S4': [
        ('del', 'Del Rowan', 62, 18, 'human', 'worker', False,
         'I mend the coats that come down from the works. The Return Tent is just east of the beds. Describe the lining before I show you the bundle.'),
        ('torva', 'Torva Copperpin', 66, 29, 'dwarf', 'scribe', True,
         'My brother has three names depending on who is asking. I write down every one a family gives me, then send the list west to the Roll Keeper.'),
        ('ishal', 'Ishal Winterleaf', 37, 37, 'aelari', 'healer', True,
         'Save the beds under canvas for the injured. There is room for anyone who can sit up by the benches east of here.'),
        ('delka', 'Delka of the Line', 12, 32, 'korrath', 'guard', True,
         'The northern arch throws back every shout. We use hand signs when we lead a stretcher through. Give us the middle of the road.'),
        ('arth', 'Arth Threeknots', -35, 38, 'human', 'worker', False,
         'I used to knot the ropes for the ore skips. Now a knot at the end of your blanket tells you which row of beds is yours.'),
        ('baer', 'Baer Pike', -67, 16, 'dwarf', 'smith', False,
         'A bent buckle can still hold a strap. Bring it to the benches under the west tower and save the good iron for the rescue props.'),
        ('maela', 'Maela Ashbeck', -21, 9, 'human', 'cook', True,
         'My father walks the line at dusk with a stack of empty bowls. It gives him an excuse to ask who has eaten and who is too shy to say.'),
        ('zoru', 'Zoru Ridge-Ear', -33, -13, 'korrath', 'ranger', False,
         'I listen for the scrape of the rails. They shift long before a rock rolls. Keep to the crossroad and let the lookout mark a safe way back.'),
    ],
    'S5': [
        ('elva', 'Elva Lastlight', -49, -55, 'human', 'ranger', True,
         'I trim the wicks in the high cairns. The last light you see through the snow is the first one I light at dusk. Aim below it and you will find the lodge.'),
        ('benro', 'Benro Stonecap', -30, -39, 'dwarf', 'smith', False,
         'I cut the depth marks before winter. The guides bring their sticks to the bend by the rail so we can check them against mine.'),
        ('kesri', 'Kesri Longstride', -53, -21, 'korrath', 'hunter', True,
         'The white pines catch snow on the lee side. I learnt that with a wet bed and a very angry pack goat. The west lodge has a roof to spare.'),
        ('harl', 'Harl Felt', -31, -9, 'human', 'merchant', False,
         'I trade in dry socks. My cousin laughs until his patrol comes in from the survey court. That is the paved bend to the east.'),
        ('laer', 'Laer Winterfern', 30, -25, 'aelari', 'scribe', False,
         'The cairns move a little every thaw. I draw the court from this same point each season. The old gallery remains closed.'),
        ('tessa', 'Tessa Latch', 10, 17, 'human', 'guard', True,
         'I count tents before I count boots. That pair outside the end tent has been there since autumn. The clerk keeps the names at the north board.'),
        ('sanna', 'Sanna Snowcup', -23, 21, 'dwarf', 'healer', True,
         'My grandmother made these warming wraps out of worn saddlecloth. Take a seat by the canvas if your fingers will not unbuckle your pack.'),
        ('ulgan', 'Ulgan Windward', 40, 21, 'korrath', 'worker', False,
         'Stretcher poles, tent spars, boot pegs. Everything comes from the same tree. I keep the longest cuts by the road for the search teams.'),
    ],
    'S6': [
        ('ceryn', 'Ceryn Alder', 23, -52, 'aelari', 'scribe', True,
         'I read each line aloud on the green. My sister copies what she hears. If our versions differ, the original stays here until we find out why.'),
        ('ili', 'Ili Alder', 45, -51, 'aelari', 'scribe', True,
         'On a windy day the fountain swallows every other word. I like it that way. It makes my sister slow down when she gets to the names.'),
        ('hugo', 'Hugo Wick', 36, -36, 'human', 'worker', False,
         'I keep the ink pots in sand so they cannot tip. We lost half a spring to one spilled bottle. The public benches are up the path beside the sundial.'),
        ('nila', 'Nila Fairfold', -30, -34, 'human', 'merchant', True,
         'I sell blank books by the sheet. People coming out of the reading tents nearly always need another page. Most of them write on both sides.'),
        ('duro', 'Duro Splitstone', 53, 33, 'dwarf', 'worker', False,
         'I put a chalk mark on every loose stone before I lift it. Families want the gaps left where they remember them. The keeper knows each bench.'),
        ('meris', 'Meris Fen', 22, 31, 'human', 'farmer', True,
         'I grow the little blue flowers at the west orchard. Leave them under the columns if you like. I come through in the morning to change the water.'),
        ('varro', 'Varro of the Post', -9, 14, 'korrath', 'guard', False,
         'I walk the bags as far as the coast road. The courier keeps the seals just across the way. She makes me show both hands before I take a bag.'),
        ('tevin', 'Tevin Orchard', -39, 42, 'human', 'cook', False,
         'We send a basket of fruit to each tent at noon. Once the readers get arguing about a single date it can be hours before anybody remembers to eat.'),
    ],
    'S7': [
        ('danna', 'Danna Rimwise', 41, 61, 'dwarf', 'smith', True,
         'The stockade sends its split rims out here. I keep the hammering on the far side of the wall so the families on the west lane can sleep.'),
        ('ovis', 'Ovis Fallow', 18, 56, 'human', 'worker', False,
         'My father built both those carts in the same week. One has crossed the marches six times. The other is still waiting for a matched pair of wheels.'),
        ('shura', 'Shura Broadback', 49, 18, 'korrath', 'soldier', True,
         'Hay and grain to the south barn. Papers go across the road to the marshal. We unload the heavy carts here before they take the slope.'),
        ('matteo', 'Matteo Farrow', 32, -29, 'human', 'guard', False,
         'The east gate is wide enough for two carriages. I still let one through at a time. A mule with a mind to turn can stop a whole column.'),
        ('ilra', 'Ilra Sunsedge', -52, -24, 'aelari', 'ranger', True,
         'I pace the outer circuit at first light. A scuff of dust can hide a survey mark. Report a loose stone at the desk before you put it back.'),
        ('bend', 'Bend Orris', -33, -36, 'human', 'scribe', False,
         'My copy goes in a sealed tube before I see the other reading. If they differ we walk back round together and start again.'),
        ('mali', 'Mali Redapple', -33, 55, 'human', 'farmer', True,
         'The fruit keeps longer if we dry it on racks. My daughter folds it in cloth for the walkers. Take the lane past the well to reach the shelter.'),
        ('torek', 'Torek Moss', -41, 39, 'dwarf', 'healer', False,
         'Wagon sores are easy to miss under a heavy coat. Send anyone limping to the little tent behind the cookpot. We can catch them up to the convoy later.'),
    ],
    'S8': [
        ('nela', 'Nela Glowreed', 60, 22, 'aelari', 'ranger', True,
         'The first lesson is finding the Lantern School without a light of your own. Sit below the gold leaves until you can pick out the far lamps.'),
        ('adrin', 'Adrin Briar', 47, 17, 'human', 'scribe', False,
         'I keep a sketch of the crossing from each direction. It looks like four different places after dark. Our instructor compares them under the north awning.'),
        ('deya', 'Deya of the Canopy', 38, -15, 'korrath', 'guard', True,
         'I can hear a loaded axle from here before the cart comes into view. Take the round west from the glade and try it with the trees between you.'),
        ('siel', 'Siel Capfern', 10, -38, 'aelari', 'healer', False,
         'Mushrooms grow in a ring where the bark has split. I teach the new runners to leave them standing. A familiar patch has turned me home more than once.'),
        ('kit', 'Kit Candle', -18, -31, 'human', 'worker', True,
         'I dip the wicks twice and wrap each in a dry leaf. Take the lantern round to the east if you want to see how long one lasts.'),
        ('urd', 'Urd Kindling', -42, -15, 'dwarf', 'smith', False,
         'My lamp shutters close with a strip of felt between the plates. Try one and listen for the click. If you hear it, hand it straight back to me.'),
        ('soya', 'Soya of the Moss', -26, 20, 'korrath', 'healer', True,
         'I wash the road dust out of every bandage at the west well. The roof by the drying rack is a good place to put your feet up.'),
        ('vail', 'Vail Brook', 12, 30, 'aelari', 'cook', False,
         'We keep two cookpots. The one beside the fire feeds the early watch. The second goes up the path to the school when the last class is over.'),
    ],
}

SHARED_CAST = {
    f'{code.lower()}-{slug}': (race, role, female)
    for code, rows in RESIDENTS.items()
    for slug, _, _, _, race, role, female, _ in rows
}


SCREE = ('chips', 'grasses', 'nature.rock-small-02', 'fern')
FOLIAGE = ('fern', 'lily', 'orchid', 'violet', 'grasses', 'aster')
IRON = 'dungeon-realms/SM_Prop_Dwarf_Cog_Pile_02'
BOOKS = 'kingdom/SM_Prop_Books_01'


def _stocked(d, x, z, turn, *goods):
    """Display the work on the bench at the height of its actual surface."""
    top = d.solid('workbench', x, z, turn, 1.38)
    for i, name in enumerate(goods):
        u, v = shift(x, z, turn, -.83+i*.54, .21*(-1)**i)
        d.put(name, u, v, turn+21*i, .81, level=top-.025)
    d.put('stump', *shift(x, z, turn, 1.94, .3), 61)
    d.put('bucket', *shift(x, z, turn, -1.9, 0), -20)


def _flowerbed(d, a, b, palette=FOLIAGE):
    d.r.fringe(d.xy(*a), d.xy(*b))
    for i in range(9):
        x, z = (u+(v-u)*i/8 for u, v in zip(a, b))
        d.beds(x, z, 6, palette, 1.32)
        if i % 2 == 0:
            d.put('nature.rock-rounded-01', x, z, 67*i, .77, sink=.19)


def _copper_court(d):
    # The old smelter now fronts an apprentice foundry. A pair of siding
    # tracks leaves the open centre free for returning wheels and repairs.
    d.plaza(-34, 61, 21)
    d.trail([(-40, 29), (-35, 46), (-39, 59), (-31, 62), (0, 61)], True, .91)
    d.arch('portal', -35, 49, 0, 2.15)
    d.smithy(-39, 69, 180)
    d.booth(-27, 71, 182, 'warshelter', 'tools')
    d.booth(-17, 64, -116, 'timberroof', 'office')
    d.beacons('lamp', (-32, 50, -90))
    for side in (-1, 1):
        x = -47 if side < 0 else -27
        for i in range(4):
            d.put('track', x, 53+3*i, 0, sink=.14)
        d.solid('orecart', x, 55, 0, 1.2)
        for i in range(5):
            u, v = x-.25+.48*(i%2), 54.37+i*.31
            d.put('ore', u, v, i*109, 1.29, level=d.r.ground(*d.xy(u, v))+.8)
        d.put(IRON, x, 64, side*35, 1.14)
        d.solid('derrick', x, 59, side*-75, 1.36)
    for i in range(3):
        x = -44+6*i
        _stocked(d, x, 65, 180, 'ore', 'ore', 'ore', 'lantern')
        d.put('awning', x, 65, 180, 1.16)
    d.stores((-51, 49, 15, 'timber'), (-22, 57, -5, 'cargo'), (-12, 58, 0, 'wine'))
    d.fence((-49, 69), (-43, 73), 'rails')
    d.verge(SCREE, ((-16, 68), (-8, 68)), ((-44, 75), (-17, 74)), ((-8, 55), (-9, 37)))
    # The public counter of the freight exchange faces the wagon queue.
    d.r.bunting(*d.xy(35, 0), 0, 1.29)
    d.put('awning', 12, -25, 83, 1.23)
    _stocked(d, 12, -25, 83, BOOKS, 'mug', BOOKS, 'lantern')
    for x in (28, 36, 44):
        d.put('hitch', x, 7, 90)
        d.put('tub', x+1, 8, 12)
        d.put('straw', x, 8, 5*x)
        d.beds(x, 6, 11, SCREE, 1.69)


def _return_tent(d):
    # Missing persons' possessions are washed, repaired and hung in open
    # bays. Keep the Roll Keeper and the covered beds in direct view.
    d.trail([(62, 0), (62, 20), (59, 30), (44, 37), (30, 37)])
    d.plaza(63, 25, 15, 'dirt')
    d.booth(69, 20, -92, 'warshelter', 'office')
    d.booth(60, 37, -141, 'silk', 'care')
    d.beacons('lamp', (57, 28, 7), (68, 14, 41))
    d.solid('stonewell', 73, 12, -67, 1.24)
    for i in range(3):
        z = 17+5*i
        d.put('tub', 75, z, 19*i, 1.19)
        d.put('bucket', 74, z-.46, 91)
        d.solid('dryingrack', 79, z, 98, 1.26)
        d.solid('kingdom/SM_Prop_Clothes_Rack_01_Preset_01', 71, 27+3*i, 90)
        d.put('seat', 63, z+3, 90, 1.34)
        d.beds(77, z, 15, FOLIAGE, 2.1)
    for x in (55, 61, 67):
        d.put('awning', x, 10, 0, 1.39)
        _stocked(d, x, 10, 0, 'basket', 'mug', BOOKS, 'lantern')
    d.solid('cart', 66, 38, -26, 1.27)
    d.stores((74, 31, 55, 'grain'), (56, 14, 29, 'wine'))
    d.fence((76, 34), (63, 48), 'rails')
    _flowerbed(d, (73, 34), (62, 45))
    _flowerbed(d, (54, 6), (74, 6))
    # Damaged harness and a repair service inside the western approach.
    d.booth(-72, 21, 94, 'timberroof', 'tools')
    d.solid('smashcart', -68, 28, 192, 1.04)
    d.stores((-73, 32, 56, 'timber'), (-66, 24, 8, 'cargo'))
    d.trail([(-68, 0), (-66, 17), (-63, 27), (-43, 26)])
    d.verge(SCREE, ((-77, 8), (-77, 34)), ((-53, 42), (-46, 51)), ((-37, 9), (-9, 7)))


def _last_light(d):
    # The public route loops back below the beacon tower. There is no path
    # or entrance into the restricted gallery on the opposite ridge.
    d.houses(('watch', -49, -65, 142, 1.66))
    d.plaza(-51, -52, 14)
    d.trail([(-52, -32), (-54, -50), (-47, -56), (-43, -46), (-30, -40)])
    for side in (-1, 1):
        x = -49+side*7
        y = d.solid('plinth', x, -61, 0, 1.63, sink=.33)
        d.put('coal', x, -61, 0, 2.42, level=y-.09)
        for i in range(4):
            d.put('adventure/SM_Env_Rock_05_Snow', x+side*(2+i*.93), -65+i, i*67,
                  1.74-i*.21, sink=.42)
    d.booth(-60, -51, 78, 'warshelter', 'tools')
    d.solid('board', -46, -50, -122, 1.45)
    d.fence((-59, -61), (-66, -47), 'timbers', 1.05)
    d.stores((-59, -43, 11, 'timber'), (-33, -58, -16, 'wine'))
    for i in range(5):
        x = -45+i*4
        y = d.solid('post', x, -36, 4*i, 1.56+i*.26)
        d.put('lantern', x, -36, 37*i, level=y-.06)
        d.beds(x, -36, 8, SCREE, 1.4)
    d.booth(-32, -49, 165, 'timberroof', 'mess')
    # Burden exchange and dry stores at the foot of the ascent.
    d.stalls((-62, -13, 111, 'wine'), (-65, -6, 167, 'grain'))
    d.solid('coach', -73, 8, -87, 1.19)
    for x in (-71, -68, -65):
        d.put('hitch', x, 15, 0, 1.07)
        d.put('straw', x, 18, -15, 1.07)
        d.put('tub', x, 13, 15, 1.09)
    d.verge(SCREE, ((-73, 8), (-68, 25)), ((-64, -36), (-73, -4)),
            ((-40, -65), (-22, -65)), ((-68, -34), (-66, -17)))
    d.r.bunting(*d.xy(-30, 0), 0, 1.06)


def _copyists_green(d):
    # The account read aloud and the unprompted copy have their own desks
    # on opposite sides of a public fountain. The empty court stays empty.
    d.plaza(34, -55, 20, 'sand')
    d.trail([(0, -54), (20, -54), (34, -47), (47, -53), (55, -36), (56, 0)], True)
    d.solid('fountain', 34, -56, 0, 1.61)
    d.put('rosette', 34, -56, 0, 1.39, sink=.383)
    for side in (-1, 1):
        x = 34+side*16
        d.booth(x, -54, -90*side, 'silk', 'office')
        d.put('gazebo', x-side*5, -65, 15*side, 1.66)
        _stocked(d, x-side*5, -65, 0, BOOKS, BOOKS, 'mug', 'lantern')
        for i in range(3):
            d.put('seat', 34+side*(7+i*.6), -52-3*i, 90, 1.27)
            d.r.planter(*d.xy(x+side*4, -57+i*3))
        d.trees(('cherry', x+side*6, -61, 1.57), ('plum', x, -44, 1.32))
        _flowerbed(d, (x+side*8, -57), (x+side*8, -44))
    d.arch('sunarch', 10, -54, 90, 1.83)
    d.beacons('lamp', (27, -47, -56), (41, -47, 56))
    d.solid('bell', 34, -71, 180, 1.59)
    # Leave room to pass behind the bell, clear of the stone footing.
    d.fence((17, -76), (49, -76))
    _flowerbed(d, (19, -68), (48, -68))
    _flowerbed(d, (53, -43), (66, -26))
    d.booth(-55, -34, 72, 'canopy', 'office')
    d.stalls((-64, -18, 83, 'produce'), (-63, -10, 134, 'wine'))
    d.put('awning', -20, -37, 182, 1.26)
    _stocked(d, -20, -37, 182, BOOKS, BOOKS, BOOKS, 'lantern')
    d.r.bunting(*d.xy(-55, 0), 0, 1.21)
    for i in range(4):
        d.r.planter(*d.xy(31+i*5, 7))


def _cartwrights_row(d):
    d.trail([(0, 60), (22, 60), (39, 64), (60, 54), (71, 33), (71, 0)])
    d.plaza(39, 61, 15, 'dirt')
    d.smithy(43, 55, 180)
    d.booth(48, 65, -134, 'warshelter', 'tools')
    d.booth(18, 68, 152, 'timberroof', 'office')
    d.beacons('lamp', (12, 56, -32))
    d.arch('portal', 11, 60, -90, 1.97)
    for i in range(4):
        x = 17+6*i
        d.solid(('cart', 'wreck', 'smashcart', 'wagon')[i], x, 65, 176+i*7, 1.18)
        d.put('straw', x, 64, 21*i)
        d.put('bucket', x+1.7, 64, 68)
        d.put(IRON, x+1.8, 67, 37*i, .87)
        d.stores((x, 72, 9*i, 'timber'))
    d.solid('dryingrack', 55, 56, -64)
    d.fence((36, 72), (52, 65), 'rails')
    d.verge(SCREE, ((9, 51), (23, 51)), ((31, 72), (12, 78)), ((66, 24), (67, 45)))
    # The orchard supplies packed lunches to the west shelter.
    d.trail([(-44, 36), (-38, 53), (-17, 52), (0, 56)])
    d.booth(-41, 50, 172, 'timberroof', 'mess')
    for x in (-50, -46, -42):
        d.solid('dryingrack', x, 64, 7, 1.26)
        d.stores((x, 67, -12, 'produce'))
    _flowerbed(d, (-36, 59), (-9, 61))
    _flowerbed(d, (-39, 73), (-13, 79))
    d.stalls((-66, 9, 139, 'produce'), (-73, 15, 67, 'grain'))
    d.solid('marketcart', -56, 11, 42, 1.17)


def _lantern_school(d):
    d.plaza(55, 26, 16, 'dirt')
    d.trail([(60, 0), (58, 16), (61, 25), (49, 28), (40, 19)])
    d.arch('sunarch', 59, 10, 0, 1.75)
    d.trees(('gold', 66, 28, 1.93), ('glow', 44, 11, 1.59), ('silver', 67, 12, 1.74))
    d.put('rosette', 66, 28, 13, 1.37, sink=.39)
    d.put('spire', 56, 24, 0, 1.61)
    d.desk(56, 24, 180)
    for i in range(3):
        for side in (-1, 1):
            x, z = 56+side*(2.8+i*.46), 29+i*2.2
            d.put('seat', x, z, -side*17, 1.39)
            d.put('lantern', x+side*1.66, z, 22*i)
            d.beds(x+side*2.23, z, 11, FOLIAGE)
    d.beacons('elven/SM_Prop_Lamp_Post_02', (60, 19, 70), (51, 19, 83))
    d.booth(72, 20, -63, 'canopy', 'office')
    d.booth(69, 36, -121, 'silk', 'mess')
    _flowerbed(d, (43, 6), (67, 6))
    _flowerbed(d, (74, 12), (77, 36))
    _flowerbed(d, (50, 35), (64, 38))
    d.r.planter(*d.xy(58, 24))
    # Wicks and shutters are made at the western entrance to the round.
    d.booth(-58, -28, 74, 'timberroof', 'tools')
    d.put('canopy', -49, -32, -14, 1.48)
    _stocked(d, -49, -32, -14, 'lantern', 'lantern', 'lantern', 'basket')
    d.solid('dryingrack', -35, 20, 36, 1.34)
    d.solid('dryingrack', -38, 17, 36, 1.34)
    d.put('tub', -31, 17, 29, 1.34)
    d.trail([(-52, 0), (-51, -23), (-49, -28), (-29, -23)])
    _flowerbed(d, (-49, -6), (-66, -8))
    _flowerbed(d, (-61, -18), (-62, -29))


def public_works(d):
    layouts = {'S3': _copper_court, 'S4': _return_tent, 'S5': _last_light,
               'S6': _copyists_green, 'S7': _cartwrights_row, 'S8': _lantern_school}
    layouts[d.code](d)
    for slug, name, x, z, _, role, _, greeting in RESIDENTS[d.code]:
        d.person(slug, name, x, z, role, greeting)
