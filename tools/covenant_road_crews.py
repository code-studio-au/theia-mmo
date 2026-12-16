"""Working dialogue, casting and directions for the Seven Roads waysides."""
from collections import Counter
from hashlib import sha256
import math


# These are existing talkable characters. Distances and compass bearings come
# from the same global feet that go into the editor, including moved contacts.
GUIDES = {
    1: ('millhaven', '926234 e9c583 52311d', [
        ('vessa', 'Who needs a hand with the grain?', 'Ask Vessa by the Millhaven stalls.'),
        ('brenna', 'Who sends out the caravans?', "Brenna Holt knows every driver in Millhaven."),
        ('corin', "Where's the village bell?", "Corin rings it by the well in Millhaven.")]),
    2: ('stoneford', '395767 cbc2a2 54382a', [
        ('nera', 'Where do the wagons unload?', 'Look for Nera Holt by the Stoneford warehouses.'),
        ('joss', 'Who keeps the quarry tally?', "Joss Arden has it at Greyfall Quarry."),
        ('lorn', 'Where can I cross the river?', 'Find Lorn at the Stoneford bridge.')]),
    3: ('valecrown', '674461 d4b472 502f27', [
        ('lysa', 'Who can help me find a record?', 'Lysa tends the public index in Valecrown.'),
        ('netta', 'Where do the night bakers work?', 'Netta Reed bakes at the North Stores.'),
        ('iren', 'Where do I enter Valecrown?', 'Iren keeps the gate on the Crownway.')]),
    4: ('orndal', '774532 bfb09e 453022', [
        ('borin', 'Who calls the next shift?', 'Borin keeps the roll in Orndal.'),
        ('torven', 'Who knows the old workings?', 'Torven tends the tools at the Old Mine.'),
        ('dagna', 'Where can I find a smith?', 'Look for Dagna by the Orndal forge.')]),
    10: ('greenward', '466645 e9bc77 613c2c', [
        ('maerin', 'Who keeps the orchard?', 'Maerin works at the Orchard Press.'),
        ('nivelle', 'Is there a healer nearby?', 'Nivelle makes her rounds from Boughstead.'),
        ('talan', 'Where do the hunters meet?', 'Talan takes apprentices out from Boughstead.')]),
    11: ('canopy', '315d58 b8c698 492e24', [
        ('rhael', 'Where can I find the watch?', 'Captain Rhael is in Ridgewatch.'),
        ('thaelis', 'Where is the infirmary?', 'Ask for Thaelis in Ridgewatch.'),
        ('veyrien', 'Who knows the way across the ridge?', 'Veyrien keeps the trail at Slate Shelf.')]),
    14: ('treaty', '3c5368 dbb177 512f32', [
        ('merrin', 'Where is the pass warden?', 'Merrin Vale stands watch at Border Pass.'),
        ('isen', 'Who reads the treaty?', 'Isen Marr reads it at Parley Camp.'),
        ('pell', 'Who tends the road lamps?', 'Pell keeps the lamps at Border Pass.')]),
}

CLOTHING = {'host': 'Village steward', 'hand': 'Villager', 'guide': 'Village guide',
            'maker': 'Weapons merchant', 'scout': 'Ranger', 'guard': 'Guard'}


def _bearing(x, z, u, v):
    north_clockwise = math.atan2(u - x, z - v) / (math.pi / 4)
    direction = ('north', 'northeast', 'east', 'southeast', 'south', 'southwest',
                 'west', 'northwest')[round(north_clockwise) % 8]
    metres = round(math.hypot(u - x, v - z) / 10) * 10
    return f'About {metres:,} metres {direction} as the crow flies.'


def _directions(anchor, x, z, markers):
    key, question, reply = anchor
    u, _, v = markers['theia.covenant.' + key]
    return question, f'{reply} {_bearing(x, z, u, v)}'


def _person(site, i, line, markers):
    name, trade, outfit, welcome, question, response = line
    home, colours, guides = GUIDES[site['region']]
    x, z = site['seats'][i]
    # Streets.shift projects +Z toward the road. Character yaw zero faces -Z.
    # Put the greeter toward the lane, the crew toward each other.
    if i == 0:
        yaw = site['yaw'] + 180
    else:
        u, v = site['seats'][0]
        yaw = math.degrees(math.atan2(x-u, z-v))
    # Stable appearance independent of the order or number of stops. Use the
    # uncovered faces and the correct beard catalogue for each body preset.
    seed = sha256(name.encode()).digest()
    beard = seed[2] % 19 if outfit in ('host', 'hand', 'guide') else 0
    features = [1 + seed[0] % 19, 1 + seed[1] % 34, beard, seed[3] % 12, seed[4] % 4]
    dyes = colours.split()
    if seed[5] % 3 == 1:
        dyes[0], dyes[1] = dyes[1], dyes[0]
    elif seed[5] % 3 == 2:
        dyes[0], dyes[2] = dyes[2], dyes[0]
    directions = _directions(guides[(seed[6] + i) % len(guides)], x, z, markers)
    return dict(name=f'{name} - {trade}', site=home, xz=[x, z], yaw=round(yaw % 360, 2),
                look=CLOTHING[outfit], features=features, colours=dyes, welcome=welcome,
                choices=dict(work=[question, response], directions=directions))


def staff(waysides, markers, book, capital_people=()):
    """Name each stop, then assign workers and directions using the final site positions."""
    positions = {m['definition']: m['position'] for m in markers if 'definition' in m}
    appearances = Counter()
    people = {}
    jobs = []

    def add(key, person):
        if key in people or 'theia.covenant.' + key in positions:
            raise ValueError(f'Duplicate resident {key}')
        people[key] = person

    for site in waysides:
        kind = site['landmark']
        record = book['estates'][str(site['region'])].get(kind)
        if record is None:
            road = site['road']
            appearances[road, kind] += 1
            count = appearances[road, kind]
            record = book['roads'][road][kind if count == 1 else f'{kind}-{count}']
        site['title'] = record['title']
        if len(site['seats']) != len(record['crew']):
            raise ValueError(f"Staff count differs at {site['title']}")
        jobs.append((site, record['crew']))

    for site, crew in jobs:
        for i, line in enumerate(crew):
            person = _person(site, i, line, positions)
            # A conversation at a small stop should lead to a real nearby
            # workplace. At the estate itself the crew points out lost sites.
            x, z = person['xz']
            nearby = [place for place, roles in jobs
                      if place['region'] == site['region'] and place is not site and
                      (len(roles) == 3 if len(crew) == 1 else not roles)]
            if nearby:
                nearby.sort(key=lambda p: math.hypot(p['x']-x, p['z']-z))
                destination = nearby[i % len(nearby)]
                direction = _bearing(x, z, destination['x'], destination['z'])
                place = destination['title']
                if len(crew) == 1:
                    hint = ['Where can I find a work crew?', f'Try {place}. {direction}']
                else:
                    hint = ['Which ruins should I watch for?', f'{place}. {direction} The dead walk there.']
                person['choices']['trail'] = hint
            add('road-' + line[0].lower(), person)

    assignments = Counter()
    for district, x, z, yaw in capital_people:
        line = book['capital'][district][assignments[district]]
        assignments[district] += 1
        site = dict(region=3, seats=[(x, z)], yaw=yaw - 180)
        add('city-' + line[0].lower(), _person(site, 0, line, positions))
    return people
