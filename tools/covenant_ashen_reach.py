"""Ashen Reach on the southeastern shoulder of the full Covenant heightfield."""
from hashlib import sha256
from io import BytesIO
import math
from random import Random
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageDraw

from covenant_campaign import add_choice, write
from covenant_continent import ARCHIVE_SHA, grade, pad
from covenant_library import read
from covenant_streets import samples
from covenant_wardrobe import expedition_appearance, resident_appearance
from import_heightfield import publish
from play_covenant import wayfarer

REGION = 21
PIER = (9344, 14816)
LOWER = (9384, 14778)
UPPER = (9384, 14692)
POST = (9540, 14484)
FORT = (10018, 13308)
LOOKOUT = (10264, 14170)
PIT = (10250, 13770)
FORK = (9760, 14312)
LANDING = [(9344, 14866), PIER, (9366, 14796), LOWER]
RIDGE = [UPPER, (9398, 14660), (9452, 14604), (9488, 14546), (9540, 14536), (9540, 14510), POST]
COMMON = [POST, (9540, 14442), (9596, 14436), (9644, 14412), (9700, 14356), FORK]
SCOUT = [FORK, (9796, 14306), (9840, 14298), (9876, 14308), (9932, 14324),
         (9964, 14324), (9980, 14300), (10036, 14244), (10092, 14220),
         (10148, 14244), (10204, 14188), LOOKOUT]
HAUL = [FORK, (9772, 14292), (9788, 14244), (9828, 14188), (9836, 14148),
        (9844, 14100), (9868, 14060), (9892, 14004), (9948, 13956), (10004, 13900),
        (10060, 13844), (10060, 13788), (10108, 13772), (10148, 13764),
        (10172, 13788), (10200, 13774), PIT]
ROADS = [('Ashen Landing', LANDING, 5), ('Ore lift approach', RIDGE, 6),
         ('Expedition trail', COMMON, 6), ('Lookout trail', SCOUT, 4),
         ('Quarry supply trail', HAUL, 6)]
RACES = ('orc', 'halfling', 'vaelari', 'vorrath')
# Outfit, hair, female, armour. A guard's equipment is visual only.
CREW = {
    'purser':     ('PIRT_CAPT_03', 'PIRT_CAPT_04', True, False),
    'lower':      ('VIKG_WARR_01', 'GOBL_BASE_07', False, False),
    'upper':      ('FANT_VILL_01', 'PIRT_CAPT_02', False, False),
    'captain':    ('GOBL_FIGT_08', 'GOBL_BASE_03', False, True),
    'watch':      ('GOBL_FIGT_06', 'GOBL_BASE_02', True, True),
    'scout':      ('ELVN_WARR_02', 'ELVN_WARR_02', True, True),
    'surveyor':   ('PIRT_CAPT_01', 'PIRT_CAPT_10', False, False),
    'south':      ('GOBL_FIGT_02', 'GOBL_BASE_06', True, True),
    'north':      ('ELVN_WARR_01', 'ELVN_WARR_03', False, True),
    'smith':      ('VIKG_WARR_02', 'GOBL_BASE_07', False, False),
    'pier':       ('GOBL_FIGT_02', 'GOBL_BASE_01', False, True),
    'dockhand':   ('PIRT_CAPT_02', 'PIRT_CAPT_06', False, False),
    'stevedore':  ('PIRT_CAPT_04', 'GOBL_BASE_08', True, False),
    'foreman':    ('VIKG_WARR_06', 'GOBL_BASE_04', True, False),
    'miner':      ('FANT_VILL_01', 'GOBL_BASE_05', False, False),
    'stonecut':   ('VIKG_WARR_01', 'ELVN_WARR_04', False, False),
    'hauler':     ('FANT_VILL_01', 'PIRT_CAPT_09', True, False),
}


def peninsula(archive):
    """Select one connected component at the original atlas resolution, before downsampling."""
    if sha256(archive.read_bytes()).hexdigest() != ARCHIVE_SHA:
        raise ValueError('Ashen Reach needs the reviewed Covenant v4 archive')
    with ZipFile(archive) as file:
        def mask(name):
            return np.asarray(Image.open(BytesIO(file.read('master/Covenant_'+name+'.png'))))
        unused = (mask('Land_Mask') > 0) & (mask('Zone_ID_Mask') == 0)
    scale = 4096/16000
    component = Image.fromarray(unused.astype('uint8')).copy()
    seed = tuple(round(v*scale) for v in POST)
    if component.getpixel(seed) != 1:
        raise ValueError('The expedition post has left unassigned land')
    ImageDraw.floodfill(component, seed, 2)
    return np.asarray(component) == 2


def prepare(g, land):
    ids = np.rint((np.arange(2000)*8+4)*4096/16000).astype(int)
    selected = land[ids[:, None], ids]
    if g.mask[selected].any() or not 3.4 < selected.sum()*64e-6 < 3.55:
        raise ValueError('Ashen Reach overlaps an existing district or has changed shape')
    g.mask[selected] = REGION
    # Cut only dry former wilderness. The old map, waterline and all neighbouring
    # samples remain bit-identical, including the original Seven Roads apron.
    g.samples = g.samples.copy()
    surface = g.samples
    pads = [(PIER, 19, 4.6), ((9344, 14865), 8, 1.32), (LOWER, 16, 6.0),
            (UPPER, 16, 208.), (POST, 57, 206.), (FORT, 49, 429.),
            (LOOKOUT, 15, 337.), (PIT, 42, 262.)]
    # Bench the cut in three courses, leaving its west mouth for the cart track.
    for radius, height in [(116, 287), (88, 277), (62, 269)]:
        pad(surface, PIT, radius, 14, height)
    for centre, radius, height in pads:
        pad(surface, centre, radius, 32, height)
    # Carry a constant grade through the fork. Finish each branch on the
    # apron itself, so a flat pad never overwrites the foot of a ramp.
    pad(surface, FORK, 16, 30, 231.)
    for (_, line, width), (start, end) in zip(ROADS, [(0, 11), (10, 51), (50, 10), (10, 10), (10, 36)]):
        path = [p for p in samples(line, 7) if math.dist(p, line[0]) >= start
                and math.dist(p, line[-1]) >= end]
        grade(g, path, width)


def terrain(g, base, folder, archive):
    land = peninsula(archive)
    prepare(g, land)
    # Constrain grading at the beach to the exact coastline, including inlets.
    old = np.load(base/'metres.npy', mmap_mode='r')
    ids = np.rint(np.arange(8001)*2*4096/16000).astype(int)
    for offset in range(0, len(ids), 128):
        rows = slice(offset, offset+128)
        np.copyto(g.samples[rows], old[rows], where=~land[ids[rows, None], ids])
    # Recheck the view over the quarry after the last earthwork.
    view = list(samples([LOOKOUT, FORT], 1))
    ray = np.linspace(g(*LOOKOUT)+1.65, g(*FORT)+12, len(view))
    gap = min(y-g(*p) for p, y in zip(view, ray))
    if gap <= 0:
        raise ValueError('The lookout lost sight of the garrison')
    root = folder/'terrain'
    root.mkdir()
    np.save(root/'metres.npy', g.samples)
    np.save(root/'regions.npy', g.mask)
    write(root/'routes.json', read(base/'routes.json') + ROADS)
    report = publish(root/'metres.npy', root/'heights', 'theia.terrain.covenant-full',
                     revision=2, spacing=2)
    report.update(archive=ARCHIVE_SHA, ashen_km2=float(land.sum()*(16/4096)**2),
                  lookout_clearance_m=round(float(gap), 2))
    write(root/'survey.json', report)
    return g.descriptor(root)


def expedition(folder, zone, ground):
    """Compile two local playtest handoffs without allocating story register numbers or XP."""
    files = folder/'gameplay'
    data = {key: read(files/(key+'.json')) for key in ('dialogue', 'quest', 'quest_areas', 'items', 'rewards', 'documents')}
    plan = read(folder/'campaign-bindings.json')
    dialogue = data['dialogue']
    book = data['quest']
    areas = data['quest_areas']
    people = {}

    def person(key, name, x, z, yaw, race, text, role='guard'):
        npc = 'theia.people.ashen-'+key
        if key in CREW:
            if race not in RACES:
                raise ValueError(f'{name} must be a Dominion visitor')
            style = expedition_appearance(race, *CREW[key])
        else:
            if race != 'human':
                raise ValueError(f'Unexpected Covenant guard race for {name}')
            style = resident_appearance(race, key, name, role, role == 'captain')
        zone['markers'].append(dict(id=660000+len(people), name=name, definition=npc,
            kind='npc', yaw_degrees=yaw, radius_metres=1., position=ground.feet(x, z),
            npc=dict(appearance=style)))
        start = npc+'.welcome'
        node = dict(id=start, text=text, choices=[])
        people[key] = dict(schema=1, id=npc+'.dialogue', npc=npc, name=name, start=start, nodes=[node])
        dialogue['contacts'].append(people[key])

    person('purser', 'Expedition Purser', 9346, 14816, 90, 'halfling',
           'Our quarry has sent three loads down the road. None reached my pier. Take the track up the beach to the ore lift. The captain keeps a table inside the south gate.')
    person('lower', 'Landing Winch Keeper', *LOWER, 180, 'orc',
           'Two bells for the top station. Keep your pack inside the cage.')
    person('upper', 'Plateau Winch Keeper', *UPPER, 0, 'halfling',
           'The camp is along the road to the northeast. One bell takes you down to the pier.')
    up, down = 'theia.ashen.lift.up', 'theia.ashen.lift.down'
    for who, action, text in [('lower', up, 'Ride the ore lift to the plateau.'),
                              ('upper', down, 'Ride the ore lift down to the landing.')]:
        add_choice(people[who], action, text, 'Stand clear of the cable.', None)
    dialogue.update(schema=3, lift_pairs=[[up, down]])
    person('captain', 'Dominion Expedition Captain', 9542, 14484, 90, 'orc',
           'Three missed loads. We can see the Covenant watchtower from the east lookout. We need to know what passes through its gates.')
    person('watch', 'Dominion Outrider', 9535, 14451, 270, 'vorrath',
           'The trail forks beyond our north gate. Follow the lanterns east for the lookout. Ore carts mark the northern branch.')
    person('scout', 'Dominion Spotter', 10266, 14170, 90, 'vaelari',
           'Keep low. The tower is north and a little west. Each time the watch changes they lower the pennant over the gate.')
    person('surveyor', 'Expedition Surveyor', 10252, 13770, 90, 'halfling',
           'Those grooves at the old scale are fresh. Someone has been hauling stone out of here.')
    person('pier', 'Dominion Pier Guard', 9341, 14827, 270, 'vorrath',
           'Keep the lane open for the wagons. The purser is up the beach by the table.')
    person('dockhand', 'Cutter Dockhand', 9347, 14847, 90, 'halfling',
           'I put fresh slings on the cutter at dawn. Still waiting for a block to lift.')
    person('stevedore', 'Dominion Stevedore', 9341, 14858, 270, 'orc',
           'Full crates go by the canvas. Those by the water are going back empty.')
    person('south', 'Dominion South Gate Guard', 9537, 14514, 180, 'orc',
           'Straight ahead for the captain. Keep the road clear for the lift crew.')
    person('north', 'Dominion North Gate Guard', 9543, 14452, 0, 'vaelari',
           'Lanterns to the lookout. Carts to our quarry. No orders to cross the valley.')
    person('smith', 'Expedition Smith', 9533, 14484, 90, 'vorrath',
           'I sharpen a dozen picks before breakfast. The crews are cutting as much stone as ever.')
    person('foreman', 'Dominion Quarry Forewoman', 10255, 13774, 90, 'orc',
           'The Dominion owns this quarry. Every block we cut for the pier bears two notches. Check the tally before you sign for a load.')
    person('miner', 'Quarry Miner', 10231, 13765, 180, 'vorrath',
           'We cut along the old seams. The blocks below them were here long before we were.')
    person('stonecut', 'Quarry Stonecutter', 10244, 13757, 180, 'vaelari',
           'Two notches go on the narrow end. Even under a tarp you can tell which way the load went.')
    person('hauler', 'Quarry Hauler', 10238, 13775, 0, 'halfling',
           'The last driver had a fresh order slipped under the strap. He took the east track.')
    for key, name, dx, dz, role, speech in [
        ('gate', 'Covenant Gate Sentry', -4, 29, 'guard', 'Keep the cart lane clear. The next patrol is due.'),
        ('relief', 'Covenant Relief Guard', 4, 29, 'soldier', 'We change at the bell, even when the quarry road is quiet.'),
        ('warden', 'Covenant Watch Captain', 0, 6, 'captain', 'Record the time each team leaves and returns. Every wagon must come through the south gate.'),
        ('stores', 'Covenant Stores Guard', 17, -7, 'guard', 'Count the rations for the next watch. The road patrol takes two days of food.'),
        ('patrol', 'Covenant Patrol Leader', -5, 38, 'soldier', 'Road detail, form up outside the arch. No stragglers.')]:
        person(key, name, FORT[0]+dx, FORT[1]+dz, 180, 'human', speech, role)

    def area(oid, title, point):
        x, y, z = ground.feet(*point)
        key = oid+'.area'
        bounds = dict(name=title, min=[x-6, y-5, z-6], max=[x+6, y+5, z+6], map_objectives=[oid])
        zone['quest_areas'].append(dict(id=670000+len(zone['quest_areas']), definition=key, **bounds))
        areas['areas'].append(dict(id=key, **bounds))
        return key

    def visit(oid, point, label):
        return dict(kind='reach_area', id=oid, label=label, area=area(oid, label, point))

    def speak(oid, who, label, reply):
        add_choice(people[who], oid+'.say', label, reply, oid)
        return dict(kind='npc_interaction', id=oid, label=label,
                    npc=people[who]['npc'], interaction=oid+'.say')

    scout = 'theia.ashen.watch'
    quarry = 'theia.ashen.quarry'
    def quest(key, title, description, steps, needs):
        stages = []
        for i, task in enumerate(steps, 1):
            sid = f'{key}.s{i}'
            if stages:
                stages[-1]['next'] = sid
            stages.append(dict(id=sid, objectives=[task], next=None, completion=dict(kind='all')))
        book['quests'].append(dict(id=key, title=title, description=description, version=1,
            giver=people['purser']['npc'], turn_in=people['captain']['npc'], alliance='dominion',
            prerequisites=needs, experience=0, stages=stages, start_stage=stages[0]['id'],
            repeat_policy='once', credit_scope='character'))

    quest(scout, 'A Watch Without Wagons',
          'Ride the ore lift and report to the captain. Scout the Covenant garrison from the eastern lookout. Stay outside the fort and compare the patrols with the missing shipments.', [
        speak(scout+'.brief', 'captain', 'Ask the captain about the missing stone.',
              'A loaded cart leaves at every change of watch. Take the east fork and check the gate with our spotter. Count the wagons as well as the patrols.'),
        visit(scout+'.ridge', LOOKOUT, 'Reach the eastern lookout'),
        speak(scout+'.observe', 'scout', 'Watch the garrison gate through the spyglass.',
              'The pennant drops. Six guards march out, six come in. No wagons. That makes three changes without a load. The quarry wheel is still turning.'),
        speak(scout+'.report', 'captain', 'Report the watch changes and the empty road.',
              'So the guard is keeping its hours. Where is the stone going? I’ll send a surveyor. When you return, speak to the purser at the pier about the quarry.')
    ], [])
    evidence = quarry+'.slip'
    pickup = (10266, 13752)
    title = 'Countermarked Haul Slip'
    item = quarry+'.item'
    area(evidence, title, pickup)
    data['items']['items'].append(dict(id=item, name=title, maximum_stack=1))
    data['rewards']['rewards'].append(dict(id=quarry+'.ground', name=title,
        scope='once_per_character', ground=dict(position=ground.feet(*pickup), quest=quarry, area=title),
        quest_required=True, grants=[dict(item=item, count=1)]))
    quest(quarry, 'The Second Haul',
          'Our quarry crew has sent word. Take the ore lift back up. Follow the ore carts at the north fork. Compare the tally at the scales with the dispatch slip by the broken cart. Bring the slip to the captain.', [
        visit(quarry+'.trail', (10060, 13844), 'Trace the cart ruts on the northern supply trail'),
        speak(quarry+'.tally', 'surveyor', 'Copy the quarry tally from the scales.',
              'Three loads of foundation stone, each marked with a double notch. I found the dispatch case by the broken cart northeast of here. Match those notches to the slips.'),
        dict(kind='possess_item', id=evidence, item=item, required=1, consume_on_turn_in=True,
             label='Recover the double-notched haul slip by the broken cart')
    ], [scout])
    document = quarry+'.dispatch'
    data['documents']['documents'].append(dict(id=document, item=item, title=title, pages=[
        'Dominion quarry\nThree loads of foundation stone. Double notch on each block.\n\nStrike Ashen Landing from the delivery list. Turn east at the broken arch. Charge all three to the second depot.',
        'The same hand has signed for six more loads on the reverse. The two other quarry stamps are unfamiliar. Beside each one someone has cut the same double notch.']))
    book['quests'][-1]['stages'][-1]['objectives'].append(dict(kind='read_document',
        id=quarry+'.read', document=document, label='Read the haul slip in your backpack'))
    book['schema'] = 7
    plan['expeditions'] = {race: dict(appearance=wayfarer(race), order=[scout, quarry]) for race in RACES}
    for key, value in data.items():
        if 'revision' in value:
            value['revision'] += 1
        write(files/(key+'.json'), value)
    write(folder/'campaign-bindings.json', plan)
    return len(people)


def stations(r):
    from covenant_port_city import FLEET, SEA
    # Level shore end overlaps the prepared beach by four metres.
    for z in (14871, 14881, 14891):
        r.put('jetty', 9344, z, level=.92)
        for x in (9341.5, 9346.5):
            r.put('post', x, z+4, scale=1.4, level=-.45)
    r.box('Ashen pier', 9344, 14881, 0, 5.6, 1.32, 30, 0)
    r.put(FLEET['cutter'], 9351, 14889, 0, 1.3, pivot=True, level=SEA-1.22*1.3)
    r.box('Cutter hull', 9351, 14889, 0, 5.6, 7, 16, -.08)
    r.put('skiff', 9334, 14883, 12, level=.3)
    r.put('canvas', 9354, 14817, 75, 1.3, solid=True)
    r.put('table', 9348, 14817, 90, solid=True)
    r.put('sign', 9340, 14822, 3)
    for x, z in [(9335, 14817), (9336, 14813), (9349, 14823), (9374, 14785)]:
        r.put('cargo', x, z, 32, solid=True)
        r.put('cask', x-1, z+2, 20)
    for (x, z), direction in [(LOWER, -1), (UPPER, 1)]:
        r.put('hoist', x+11, z+direction*3, 90, .95, solid=True)
        r.put('derrick', x-6, z+direction*5, scale=1.4, solid=True)
        r.put('brace', x, z+direction*3, 0, 2)
        for side in (-1, 1):
            r.box('Cage jamb', x+side*3.2, z+direction*3, 0, .45, 6.2, .65)
        for step in range(4):
            r.put('track', x, z+direction*(3+step*3), sink=.07)
        r.put('orecart', x, z+direction*5, scale=1.4, solid=True)
        r.put('coal', x+3, z-direction*2)
        r.paint(x, z, 15, 'rock')


def outposts(r):
    # The expedition has two open gates. The isolated stone garrison has one
    # southern gate and a central tower silhouetted against the north ridge.
    x, z = POST
    for side in (-1, 1):
        r.put('gate', x, z+side*36, 90-90*side)
        for dx in (-6, 6):
            r.box('Gatepost', x+dx, z+side*36, 0, 2.3, 9, 2.5)
        for offset in range(-32, 33, 4):
            if abs(offset) >= 8:
                r.put('timbers', x+offset, z+side*36, 0, 1, solid=True)
            r.put('timbers', x+side*36, z+offset, 90, 1, solid=True)
        for dx in (-34, 34):
            r.put('goblintower', x+dx, z+side*34, 45, 2.1, solid=True)
        for dz in (-19, 0, 19):
            r.put('goblintent', x+side*25, z+dz, -side*90, 2, solid=True)
            r.put('cargo', x+side*20, z+dz+5, 90, solid=True)
            r.put('firewood', x+side*20, z+dz-4, 105)
        r.put('warshelter', x-12, z+side*20, 90, 1.3, solid=True)
        r.put('coal', x+side*4, z+16)
    r.put('table', x+5, z, 90, 1.4, solid=True)
    r.put('board', x+7, z-3, 35, solid=True)
    r.put('forgepit', x-10, z, scale=1.4, solid=True)
    r.put('goblinlean', x+12, z-10, -45, 2.1, solid=True)
    r.put('wagon', x+11, z+21, 45, solid=True)
    r.paint(x, z, 32)
    x, z = FORT
    for side in (-1, 1):
        for dx in (-32, 32):
            r.put('bastion', x+dx, z+side*32, 0, 2, solid=True)
        for offset in range(-25, 26, 10):
            r.put('ashlar', x+side*32, z+offset, 90, 2, solid=True)
            if side == -1 or abs(offset) > 5:
                r.put('ashlar', x+offset, z+side*32, 0, 2, solid=True)
        r.put('bastion', x+side*8, z+32, 0, 1.75, solid=True)
        r.put('cabin', x+side*19, z-15, 90*side, 1.6, solid=True)
        r.put('platform', x+side*21, z+19, 0, 1.8, solid=True)
        r.put('sentinel', x+side*6, z+21, 0, 1.7, solid=True)
        r.put('cargo', x+side*20, z-3, 0, 1.4, solid=True)
    r.put('tower', x, z-12, 0, 2.1, solid=True)
    r.put('passage', x, z+32, 0, 2.4)
    r.put('board', x+4, z+7, 90, solid=True)
    r.put('cart', x-15, z+7, 30, solid=True)
    r.path([(x, z-2), (x, z+46)], 8)
    r.path([(x-25, z), (x+25, z)], 6)
    r.paint(x, z, 21, 'rock')


def workings(r):
    rng = Random(739)
    x, z = PIT
    for radius in (46, 66, 93):
        for angle in range(-158, 150, 14):
            # The cart road descends through a gap on the west face.
            u, v = x+radius*math.cos(math.radians(angle)), z+radius*math.sin(math.radians(angle))
            key = rng.choice(['crag', 'shelf', 'boulder'])
            r.put(key, u, v, 90-angle, rng.uniform(.8, 1.4), sink=2, solid='rock')
            r.paint(u, v, 22, 'rock')
    for dx, dz in [(-16, -21), (26, 7), (-14, 25)]:
        r.put('ruinarch', x+dx, z+dz, rng.randrange(180), 2.7, solid=True)
        for _ in range(9):
            r.put('rubble', x+dx+rng.uniform(-8, 8), z+dz+rng.uniform(-6, 6),
                  rng.randrange(180), rng.uniform(1, 2))
    r.put('hoist', x+3, z-29, 90, 1.2, solid=True)
    r.put('derrick', x+23, z-17, 35, 1.5, solid=True)
    r.put('smashcart', x+16, z-22, 10, 1.2, solid=True)
    r.put('workbench', x+5, z, 90, 1.4, solid=True)
    r.put('orecart', x-8, z+8, 90, 1.4, solid=True)
    for dx in range(-35, 11, 3):
        r.put('track', x+dx, z+8, 90, sink=.07)
    for dx, dz in [(12, -24), (-26, 19), (26, 15), (30, -13)]:
        r.put('scree', x+dx, z+dz, 15, 1.3, solid='rock')
    r.paint(x, z, 32, 'rock', .96)
    r.path([PIT, (10266, 13752)], 4)
    x, z = LOOKOUT
    r.put('tent', x+6, z+5, 45, 1.7, solid=True)
    r.put('table', x+5, z, 0, solid=True)
    for dx in (-6, -3, 0, 3, 6):
        r.put('rails', x+dx, z-6, 0, 1.18, solid=True)
    r.put('lantern', x-4, z+4, scale=2)
    r.put('firepit', x, z+5)
    r.paint(x, z, 12)


def wilderness(r):
    # Reserve a clear visual corridor across the valley as well as both walking routes.
    clear = Image.new('L', (2000, 2000))
    draw = ImageDraw.Draw(clear)
    for _, line, _ in [*ROADS, ('Sightline', [LOOKOUT, FORT], 0)]:
        draw.line([(x//8, z//8) for x, z in line], 1, width=6)
    for (x, z), size in [(POST, 67), (FORT, 61), (PIT, 124), (LOOKOUT, 30),
                         (PIER, 38), (LOWER, 48), (UPPER, 48)]:
        draw.ellipse(((x-size)//8, (z-size)//8, (x+size)//8, (z+size)//8), 1)
    rng = Random(30719)
    g = r.ground
    for row, col in np.argwhere((g.mask == REGION) & ~np.asarray(clear, dtype=bool)):
        if rng.random() > .28:
            continue
        x, z = int(col)*8+rng.randint(1, 7), int(row)*8+rng.randint(1, 7)
        y = g(x, z)
        if y < 2:
            continue
        spread = max(abs(g(x+4, z)-g(x-4, z)), abs(g(x, z+4)-g(x, z-4)))
        yaw, size = rng.randrange(360), rng.uniform(.72, 1.6)
        # Keep the northern saddle open for navigation. A dense stand on
        # this rock lip produces a degenerate contour in the full-world bake.
        saddle = 9968 <= x <= 10128 and z <= 12944
        if spread > 4:
            if rng.random() < .018 and not saddle:
                r.put('crag', x, z, yaw, size, sink=4., solid='rock')
            continue
        if rng.random() < .38:
            tree = rng.choice(['pine', 'birch', 'pine'])
            if saddle:
                r.put('shrub', x, z, yaw, size)
            else:
                r.put(tree, x, z, yaw, size, solid='timber', sink=.3)
        else:
            r.put(rng.choice(['shrub', 'fern', 'grasses', 'rubble', 'stump']), x, z, yaw, size, sink=.05)


def install(r, folder, markers, walks, roads):
    zone = r.zone
    before = sum(r.usage.values())
    residents = expedition(folder, zone, r.ground)
    for name, line, width in ROADS:
        roads(zone, r.ground, name, line, width)
        r.path(line, width, 'dirt', .95)
        walks.append([name, line])
    walks.extend([["Ashen pier", [[9344, 1.32, 14894], [9344, 1.32, 14866]]],
                  ['Quarry dispatch case', [PIT, (10266, 13752)]],
                  ['Garrison gate', [(10018, 13350), (10018, 13314)]]])
    for name, site, text in [
        ('Ashen Reach', POST, 'Dominion expedition outpost. The north gate leads to the fork. Head east for the lookout or north for the quarry.'),
        ('Ashen Landing', PIER, 'The purser meets each cutter on the beach. The lower lift is northeast of the pier.'),
        ('Ore lift', UPPER, 'Speak to the winch keeper to descend to the landing. The plateau road leads northeast to camp.'),
        ('Eastern lookout', LOOKOUT, 'The spotter watches the Covenant gate across the valley.'),
        ('Ancient quarry', PIT, 'The Dominion works these ancient terraces. Follow the ore carts through the west cut to the scales.'),
        ('Covenant garrison', FORT, 'A watchtower above the quarry road. The expedition scouts this post from the eastern lookout.')]:
        markers.append(dict(name=name, major=site==POST, xz=list(site), description=text))
    r.wild = True
    stations(r)
    outposts(r)
    workings(r)
    wilderness(r)
    r.put('sign', FORK[0]+4, FORK[1]+6, 30, 1.5)
    for x, z in SCOUT[1:-1]:
        r.put('lamp', x, z+6, 0, 1.4)
    for x, z in HAUL[2:-2:2]:
        r.put('orecart', x-7, z, 25, 1.5, sink=.15, solid=True)
    return dict(residents=residents, instances=sum(r.usage.values())-before)
