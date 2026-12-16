"""Covenant road survey and grading via the zone editor's normal brush transactions."""
from __future__ import annotations

import heapq
import json
import math
import subprocess

import numpy as np
from PIL import Image

from covenant_library import BUILD, ROOT, read, write

DRAFT = BUILD / 'covenant-fresh/draft-v17'
OLD = BUILD / 'covenant-fresh/covenant-settlements-r9'
BIN = ROOT / 'target/release'
SITES = {
    'millhaven': (1328, 3632), 'stoneford': (3484, 4678),
    'valecrown': (5890, 4878), 'valecrown_trail': (6110, 4598),
    'orndal': (1568, 1732), 'orndal_trail': (1968, 1932),
    'greenward': (1626, 6536), 'greenward_trail': (1986, 6436),
    'canopy': (3228, 6804), 'canopy_trail': (3428, 6584),
    'treaty': (3746, 3150), 'treaty_trail': (4006, 2910),
}
# Public approaches meet a surveyed junction before entering each built-up area.
LINKS = [
    ('The Crownway', (3750, 4670), (5764, 4878), 6.8),
    ('The Copper Road', (1300, 3508), (1568, 1820), 5.3),
    ('Upper haul road', (1652, 1732), (1918, 1932), 4.7),
    ('Embassy road', (3530, 4550), (3746, 3240), 5.5),
    ('East boundary track', (3830, 3150), (3958, 2910), 4.4),
    ('The Glade Road', (3360, 4770), (2090, 6380), 5.8),
    ('Press lane', (1710, 6536), (1938, 6436), 4.2),
    ('The Ridgewatch road', (2090, 6380), (3138, 6804), 5.1),
    ('Slate spur', (3312, 6804), (3380, 6584), 4.1),
    ('Salt and slate road', (1640, 2450), (3662, 3150), 4.6),
    ('The royal circuit', (5890, 4752), (6062, 4598), 5.8),
]
LANES = [
    ('Millhaven north road', [(1329,3598),(1323,3570),(1300,3508)]),
    ('Healer’s walk', [(1328,3611),(1314,3610),(1296,3608),(1272,3620)]),
    ('Well lane', [(1328,3648),(1325,3655),(1326,3687),(1330,3700)]),
    ('Mill lane', [(1325,3655),(1342,3663),(1348,3680),(1372,3697),(1406,3676)]),
    ('Old cattle drove', [(1326,3687),(1306,3713),(1283,3728),(1265,3730)]),
    ('West ferry road', [(3356.01,4648.93),(3371,4686),(3360,4770)]),
    ('Warehouse lane', [(3477,4668),(3483,4680),(3509,4681),(3530,4682)]),
    ('Reeve’s lane', [(3489,4668),(3489,4653),(3496,4633),(3530,4550)]),
    ('The Royal Avenue', [(5764,4878),(6010,4878)]),
    ('Archive steps', [(5890,4752),(5890,4990)]),
    ('West ward', [(5844,4827),(5844,4929),(5936,4929),(5936,4827),(5844,4827)]),
    ('North Stores lane', [(6062,4598),(6110,4598)]),
    ('The ore exchange', [(1568,1820),(1568,1685)]),
    ('The lamp road', [(1516,1732),(1652,1732)]),
    ('Orndal forecourt', [(1918,1932),(1968,1932),(1968,1892)]),
    ('The orchard walk', [(1583,6536),(1710,6536)]),
    ('Lower cottage lane', [(1626,6494),(1626,6577)]),
    ('East footpath', [(1938,6436),(1986,6436),(2028,6428),(2090,6380)]),
    ('The game hall', [(3138,6804),(3312,6804)]),
    ('Hearth lane', [(3228,6761),(3228,6848)]),
    ('Lookout path', [(3380,6584),(3428,6584)]),
    ('Gate of pledges', [(3662,3150),(3830,3150)]),
    ('Tribute court', [(3746,3240),(3746,3108)]),
    ('The truce line', [(3958,2910),(4006,2910)]),
]


class Ground:
    def __init__(self, folder):
        self.samples = np.empty((4097, 3649), dtype=np.float32)
        self.mask = np.asarray(Image.open(DRAFT/'map/regions.png'))[:, :, 0]
        for tz in range(64):
            for tx in range(57):
                data = (folder/f'tile_{tx}_{tz}.height').read_bytes()
                self.samples[tz*64:tz*64+65, tx*64:tx*64+65] = np.frombuffer(
                    data, dtype='<f4', offset=24).reshape(65, 65)

    def __call__(self, x, z):
        i, j = int(x/2), int(z/2)
        u, v = x/2-i, z/2-j
        a, b, c, d = (float(self.samples[j+dz, i+dx]) for dz in (0, 1) for dx in (0, 1))
        return a + (b-a)*u + (c-a)*v if u+v <= 1 else d + (c-d)*(1-u) + (b-d)*(1-v)

    def feet(self, x, z):
        return [x, round(self(x, z), 5), z]

    def survey(self, start, end):
        # Least-cost cart route. Steep cross slopes, tight turns, coastline and water cost more.
        heights = self.samples[::5, ::5].astype(float)
        dz, dx = np.gradient(heights, 10.)
        cost = 1 + 18*(dx**2 + dz**2)
        cost[(heights < 6) | (self.mask[np.arange(820)[:,None]*10//8,
                                        np.arange(730)*10//8] == 0)] = 90.
        a, b = (tuple(round(i/10) for i in p) for p in (start, end))
        options = [(x,z,math.hypot(x,z)) for x in (-1,0,1) for z in (-1,0,1) if x or z]
        queue, parent, seen = [(0.,0.,a)], {a: None}, {a: 0.}
        while queue:
            _, score, current = heapq.heappop(queue)
            if current == b:
                break
            if score > seen[current]:
                continue
            x, z = current
            for u, v, span in options:
                i, j = node = x+u, z+v
                if not (0 < i < 729 and 0 < j < 819):
                    continue
                step = abs(float(heights[z,x]-heights[j,i]))/(10*span)
                value = score + span * (float(cost[j,i]) + 32*step**2)
                if value < seen.get(node, math.inf):
                    seen[node], parent[node] = value, current
                    heapq.heappush(queue, (value+math.dist(node,b),value,node))
        route = []
        while b:
            route.append([10*i for i in b])
            b = parent[b]
        line = np.array(route[::-1], dtype=float)
        line[0], line[-1] = start, end
        for _ in range(6):
            line[1:-1] = (line[2:] + 2*line[1:-1] + line[:-2]) / 4.
        return np.round(line, 2).tolist()


def editor(source, edits, out, library=None):
    commands = out.with_suffix('.commands.jsonl')
    with commands.open('w') as f:
        for n, start in enumerate(range(0, len(edits), 256)):
            f.write(json.dumps(dict(command='apply', expected_revision=n, edits=edits[start:start+256]),
                               separators=(',', ':'), allow_nan=False) + '\n')
    args = [BIN/'theia-zone-editor', '--headless', '--zone', source, '--output', out]
    if edits:
        args.extend(['--commands', commands])
    if library:
        args.extend(['--scenery-library', library])
    subprocess.run(args, check=True)


def build_ground(out):
    base = read(DRAFT/'base.zone.json')
    if (any(base.get(k) for k in ('objects', 'scenery', 'markers', 'paths', 'spawn_groups',
                                  'plants', 'quest_areas', 'test_players'))
            or base['imported_terrain'].get('journal')):
        raise ValueError('Start from the vacant Covenant terrain snapshot')
    base['name'] = 'Covenant • The Seven Roads'
    terrain = base['imported_terrain']
    terrain['style']['grass_cover'] = True
    terrain['regions']['biomes'].update({'11': 'alpine', '14': 'meadow'})
    for region in terrain['regions']['map']['names']:
        if region['id'] == 4:
            region['name'] = 'Orndal'
    write(out/'blank.zone.json', base)
    pre = Ground(DRAFT/'terrain')
    stamps = []
    def grade(x, z, radius, edge, level=None):
        level = round(pre(x,z) if level is None else level, 3)
        stamps.append(dict(op='brush', brush=dict(centre=[x,z],radius_metres=radius,
                      operation=dict(kind='flatten_area',height=level,edge_metres=edge))))
    # The rim of each cut returns to the imported slopes. Leave the freight crossing and
    # quest supports untouched. Recess the working end of the adit into the mountain.
    for key, (x,z) in SITES.items():
        if key in ('millhaven','stoneford'):
            continue
        large = key == 'valecrown'
        trail = key.endswith('_trail')
        grade(x,z, 122 if large else 34 if trail else 69, 56 if large else 39 if trail else 58)
    grade(1968,1890,17,24,pre(1968,1932))
    grade(1968,1907,12,13,pre(1968,1932))
    from covenant_encounters import grade_camps
    grade_camps(grade)
    for x,z,r in [(1283,3598,13),(1403,3695,15),(1294,3751,14),(1155,3580,18),
                  (3480,4697,14),(3469,4643,11),(3517,4640,12),(3551,4685,9),
                  (3578,4708,8),(3605,4744,9),(3401,4686,13),(3464,4715,8)]:
        grade(x,z,r,12)
    # A pair of shallow irrigation ponds outside the village.
    for x,z,r in [(1167,3660,18),(1186,3669,14),(1465,3629,20)]:
        grade(x,z,r,12,42.9)
    editor(out/'blank.zone.json', stamps, out/'sculpt.zone.json')
    result = json.loads(subprocess.check_output([BIN/'examples/bake_sculpt',
                        out/'sculpt.zone.json',out/'terrain']))
    write(out/'sculpt.json', result)
    terrain.update(package=str((out/'terrain').resolve()), identity=result['identity'])
    terrain['regions']['map']['terrain_identity'] = result['identity']
    ground = Ground(out/'terrain')
    prev = read(DRAFT/'covenant.zone.json')
    for key in ('markers','paths','quest_areas','spawn_groups'):
        base[key] = prev[key]
    # Keep gameplay anchors, rebuild all paths on actual surface (the river is above the bed).
    for marker in base['markers']:
        x,_,z = marker['position']
        marker['position'] = ground.feet(x,z)
    for path in base['paths']:
        if path['kind'] == 'road':
            path['points'] = [ground.feet(x,z) for x,_,z in path['points']]
    survey = [(name, ground.survey(a,b),w) for name,a,b,w in LINKS]
    # Join the salt road to the actual winding mountain route.
    branch = min(survey[1][1], key=lambda p:math.dist(p,(1640,2450)))
    survey[9] = (LINKS[9][0],ground.survey(branch,LINKS[9][2]),LINKS[9][3])
    for name, points, width in survey + [(n,p,4.5) for n,p in LANES]:
        for i in range(0,len(points)-1,60):
            base['paths'].append(dict(id=10000+len(base['paths']),name=name if i==0 else f'{name} {1+i//60}',
                width_metres=width,kind='road',points=[ground.feet(x,z) for x,z in points[i:i+61]]))
    write(out/'graded.zone.json', base)
    print(result,flush=True)
    return base, ground
