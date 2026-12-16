"""Write a local interactive field guide from checked homes, encounter notes and the in-game chart."""
import argparse
from collections import Counter
import csv
import json
from math import atan2
from pathlib import Path

from PIL import Image
from covenant_encounters import admitted_field
from covenant_library import read


def landscape(root):
    """Add the paths and regional fixtures used for the close-up ground plan."""
    zone = read(root/'realm.zone.json')
    scenery = root/'scenery'
    layer = read(scenery/read(scenery/'catalog.json')['regional_layer']['file'])
    x0, _, z0 = layer['origin']
    trees = {}
    for x, _, z, radius, _ in layer['trunks']:
        x, z = x + x0, z + z0
        cell = f'{int(x//128)},{int(z//128)}'
        trees.setdefault(cell, []).append([round(x, 2), round(z, 2), round(radius, 2)])
    boxes = []
    for box in layer['objects']:
        x, _, z = box['center']
        w, _, d = box['size']
        _, y, _, q = box['rotation']
        boxes.append([round(x + x0, 2), round(z + z0, 2), w, d, round(-2 * atan2(y, q), 5)])
    paths = [[path['kind'], path['width_metres'],
              [[round(x, 2), round(z, 2)] for x, _, z in path['points']], path['name']]
             for path in zone['paths'] if path['kind'] in ('stream', 'road')]
    # Omit the overview's enlarged flag and town symbols at walking distance.
    from covenant_atlas import _relief
    from covenant_ground import Ground
    relief, _, _ = _relief(Ground(Path(zone['imported_terrain']['package'])))
    relief.save(root/'field-relief.jpg', quality=94)
    return dict(trees=trees, boxes=boxes, paths=paths)


def destinations(root, zone, mask, landmarks, enemies):
    """Match each surveyed seat to the NPC standing there in the published zone."""
    path = root/'waysides.json'
    if not path.exists():
        return [], []
    people = {(round(x, 2), round(z, 2)): row['name']
              for row in zone.get('markers', []) if row['kind'] == 'npc'
              for x, _, z in [row['position']]}
    pins = {p['name']:p for p in landmarks}
    patrols = Counter(row['group'] for row in enemies)
    spawns = {g['id']:g for g in zone.get('spawn_groups', [])}
    sites = []
    for row in read(path):
        x, z = row['x'], row['z']
        region = mask.getpixel((int(x//8), int(z//8)))
        if region != row.get('region', region):
            raise ValueError(f'Wrong region at {x}, {z} in the field guide')
        crew = []
        for u, v in row.get('seats', []):
            name = people.get((round(u, 2), round(v, 2)))
            if name is None:
                raise ValueError(f'Missing resident at {u}, {v} in the field guide')
            crew.append([u, v, name])
        title = row.get('title', row['landmark'].replace('-', ' ').title())
        guards = [[patrols[g], spawns[g]['name']] for g in row.get('groups', []) if patrols[g]]
        sites.append(dict(x=x, z=z, region=region, road=row['road'], landmark=row['landmark'],
                          title=title, description=pins.get(title, {}).get('description', ''),
                          big=row.get('big', False), inland=row.get('inland', False),
                          crew=crew, guards=guards, view=row.get('view')))
    from covenant_capital import PEOPLE, WARD_VIEWS, at
    wards = []
    for district in dict.fromkeys(name for name, *_ in PEOPLE):
        if district not in pins:
            continue
        pin = pins[district]
        x, z = pin['xz']
        region = mask.getpixel((int(x//8), int(z//8)))
        seats = [at(u, v) for name, u, v, _ in PEOPLE if name == district]
        crew = [[u, v, people[u, v]] for u, v in seats]
        wards.append(dict(x=x, z=z, region=region, ward=True, title=district, view=WARD_VIEWS[district][0],
                          description=pin['description'], crew=crew, guards=[]))
    return sites, wards


def add_patrols(zone, camps, points, population, first_enemy):
    """Enrich the checked roster with idle limits and measured excursions."""
    groups = {g['id']: g for g in zone.get('spawn_groups', [])}
    for camp in camps:
        posts = [groups.get(camp['group'] + i) for i in range(1, 5)]
        if all(posts):
            camp['posts'] = [dict(group=g['id'], polygon=g['volume']['polygon'],
                                  radius=g['roam_radius_metres']) for g in posts]
    radii = population.get('field', {}).get('enemy_patrol_radii_metres', [])
    if not radii:
        return
    # The CSV is grouped by region. Join it to export order by identity.
    measured = {(p['group'], round(p['feet'][0], 2), round(p['feet'][2], 2)): radius
                for p, radius in zip(population['enemy_spawns'][first_enemy:], radii, strict=True)}
    for p in points:
        if not p[5]:
            continue
        group = groups.get(p[6])
        if p[8]:
            p.append(measured[p[6], p[0], p[1]])
        elif 100000 <= p[6] < 120000 and group and group['target_alive'] == 1:
            # Single scouts use the group system. Include them in the solo filter.
            p[8] = 1
            p.extend([group['roam_radius_metres'], 'limit'])


def field_map(root):
    overview = read(root/'map/overview.json')
    # Seven Roads uses metre coordinates measured from the north-west corner.
    if overview['bounds'][0] != [0, 0] or overview['north_positive_z']:
        raise ValueError('The Covenant field guide expects a north-west origin at (0, 0)')
    camps = read(root/'encounters.json')
    counts = read(root/'region-review.json')
    zones = {r['name']:r['id'] for r in overview['regions']}
    with (root/'encounter-roster.csv').open(encoding='utf8') as stream:
        points = [[float(p['x']),float(p['z']),zones[p['region']],p['species'],p['name'],
                   int(p['level']),int(p['group']),int(p['boss']),int(p.get('field', 0))]
                  for p in csv.DictReader(stream)]
    with Image.open(root/'map/regions.png') as chart:
        mask = chart.getchannel(0)
    if [n * 8 for n in mask.size] != overview['bounds'][1]:
        raise ValueError('Field guide region pixels must span eight metres')
    package = root/'playtest'
    population = read(package/'population-export.json')['population_export']
    zone = read(package/'zone.json') if (package/'zone.json').exists() else {}
    enemies, animals = admitted_field(package, zone, population)
    first_enemy = len(population['enemy_spawns']) - len(enemies)
    first_animal = len(population['wildlife']) - len(animals)
    actual = Counter((p['group'], round(p['feet'][0], 2), round(p['feet'][2], 2), int(i >= first_enemy))
                     for i, p in enumerate(population['enemy_spawns']))
    if Counter((p[6], p[0], p[1], p[8]) for p in points) != actual:
        raise ValueError('Field guide requires the matching enemy roster')
    if Counter((p[6], p[2], p[4]) for p in points if p[7]) != Counter(
            (c['group'], c['region'], c['boss']) for c in camps):
        raise ValueError('Field guide requires one matching leader for every camp')
    for i, animal in enumerate(population['wildlife']):
        x,_,z = animal['feet']
        region = mask.getpixel((int(x//8),int(z//8)))
        points.append([round(x,2),round(z,2),region,animal['kind'].lower(),animal['kind'],
                       0,0,0,int(i >= first_animal)])
    totals = Counter((str(p[2]), bool(p[5])) for p in points if p[8])
    for rid, row in counts.items():
        if (totals[rid, True] != row.get('field_enemies', 0) or
                totals[rid, False] != row.get('field_animals', 0)):
            raise ValueError(f'Field guide counts disagree with the regional review in {rid}')
    add_patrols(zone, camps, points, population, first_enemy)
    hubs = []
    for pin in overview['landmarks']:
        if pin['major']:
            x,z = pin['xz']
            hubs.append([x,z,mask.getpixel((int(x//8),int(z//8))),pin['name']])
    sites, wards = destinations(root, zone, mask, overview['landmarks'], population['enemy_spawns'])
    payload = json.dumps(dict(bounds=overview['bounds'],points=points,hubs=hubs,
                              camps=camps,zones=counts,sites=sites,wards=wards,
                              plan=landscape(root)),
                         separators=(',',':')).replace('<',r'\u003c')
    page = Path(__file__).with_suffix('.html').read_text(encoding='utf8')
    (root/'field-guide.html').write_text(page.replace('/*FIELD_DATA*/',payload),encoding='utf8')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('realm',type=Path)
    field_map(parser.parse_args().realm)
