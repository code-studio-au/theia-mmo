"""Survey the 42 outlying estates and chart pedestrian spurs from public roads."""
import heapq
import math
import re

import numpy as np

from covenant_field import navigable
from covenant_ground import SITES
from covenant_streets import samples
from covenant_wilds import _exclusions, _reserve

# Short approaches in sight of the road, then longer tracks beyond the tree line.
PLANS = {
    1: 'grange salvage barrows presshouse muster abbey',
    2: 'salvage quarry abbey grange muster barrows',
    3: 'grange muster abbey presshouse quarry barrows',
    4: 'quarry salvage barrows grange muster abbey',
    10: 'presshouse muster barrows grange salvage abbey',
    11: 'presshouse salvage abbey quarry muster barrows',
    14: 'quarry muster abbey grange salvage barrows',
}


def survey(scene):
    """Rank buildable ground and continuous walkable tracks as one decision.

    The estate faces the final bend. End the guide at the gate so travellers
    can enter a yard without paving over the well, stalls or courtyard.
    """
    ground, zone = scene.ground, scene.zone
    shape = ground.samples.shape
    free = _exclusions(shape, dict(zone, paths=[p for p in zone['paths'] if p['kind'] != 'road']),
                       SITES, scene.clearings)
    main = np.full(shape, 76., dtype=np.float32)
    for p in scene.roads:
        for a, b in zip(p['points'], p['points'][1:]):
            _reserve(main, a[::2], b[::2], p['width_metres']*.5)
    dz, dx = np.gradient(ground.samples, 2.)
    grade = np.hypot(dx, dz)
    del dz, dx
    nav = navigable(ground)
    valid = nav & (ground.samples > 7) & (grade < .53)
    reserve = np.full(shape, 76., dtype=np.float32)
    roadside = scene.lanes[::14]
    rows = []
    for road in scene.roads:
        line = np.array(list(samples([v[::2] for v in road['points']], 8.)))
        for a, b in zip(line, line[1:]):
            u, v = a
            if free[round(v/2), round(u/2)] > 6:
                rows.append((u, v, math.atan2(*(b-a)), re.sub(r' [0-9]+$', '', road['name'])))
    candidates = {(r, inland): [] for r in PLANS for inland in (True, False)}
    rng = np.random.default_rng(231107)
    for u, v, angle, name in rows:
        for sign in (-1, 1):
            for distance in (54, 64, 73, 196, 220, 263, 296, 338, 380, 436, 512):
                heading = angle + sign*math.pi/2 + rng.uniform(-.33, .33)
                x, z = u+math.sin(heading)*distance, v+math.cos(heading)*distance
                i, j = round(x/2), round(z/2)
                if not (25 < j < shape[0]-25 and 25 < i < shape[1]-25):
                    continue
                region = int(ground.mask[int(z//8), int(x//8)])
                if (not region or not valid[j, i] or free[j, i] < 39 or main[j, i] < 42 or
                        np.any(ground.mask[int(z//8)-5:int(z//8)+6, int(x//8)-5:int(x//8)+6] != region)):
                    continue
                footprint = ground.samples[j-14:j+15:2, i-14:i+15:2]
                relief = float(np.ptp(footprint))
                if relief > 23 or float(grade[j-14:j+15, i-14:i+15].max()) > .6:
                    continue
                inland = distance > 150
                if inland and np.min((roadside[:, 0]-x)**2 + (roadside[:, 1]-z)**2) < 158**2:
                    continue
                span = distance-22
                # S-shaped swales follow the ground. The last stretch lines up
                # with the gates and the long sightline through each yard.
                t = np.linspace(0, 1, math.ceil(span/9)+1)
                curve = math.copysign(distance*.048, sign)*np.sin(t*2*math.pi)*np.sin(t*math.pi)
                a = u+(x-u)*t*span/distance + math.cos(heading)*curve
                b = v+(z-v)*t*span/distance - math.sin(heading)*curve
                road = list(zip(a.tolist(), b.tolist()))
                lane = np.asarray(list(samples(road, 1.5)))
                ii, jj = np.rint(lane.T / 2).astype(int)
                if (not np.all(valid[jj, ii]) or free[jj, ii].min() < 5 or
                        np.any(main[jj[10:], ii[10:]] < 4) or
                        not np.all(ground.mask[jj//4, ii//4] != 0)):
                    continue
                score = relief + 4*float(grade[jj, ii].max()) + rng.uniform(0, .6)
                if inland:
                    score -= distance/220.
                candidates[region, inland].append((score, x, z, name, math.degrees(heading)+180,
                                                   road, ii, jj, relief))
    # Where a ridge blocks a direct track, search saddle-to-saddle on a
    # six-metre grid. Walk each chosen route at finer spacing below.
    for rid in (4, 11, 14):
        peaks = [p for p in _passes(rid, ground, rows, valid, grade, free, main)
                 if np.min((roadside[:, 0]-p[1])**2 + (roadside[:, 1]-p[2])**2) > 149**2]
        candidates[rid, True].extend(peaks)
    sites = {}
    for rid, plan in PLANS.items():
        roles = plan.split()
        # Allocate the rarer long approaches first. Spread choices along
        # different parts of each route and avoid crossings between spurs.
        for inland in (True, False):
            options = candidates[rid, inland]
            for kind in roles[3:] if inland else roles[:3]:
                ranked = []
                for option in options:
                    score, x, z, name, yaw, road, ii, jj, relief = option
                    distance = min((math.hypot(x-p['x'], z-p['z']) for p in sites.values()), default=2000.)
                    if (distance < 115 or reserve[round(z/2), round(x/2)] < 42 or
                            np.any(reserve[jj, ii] < 6)):
                        continue
                    factor = 1.5 if kind in ('grange', 'presshouse', 'muster') else .7
                    ranked.append((factor*score-min(distance, 830)/162, option))
                if not ranked:
                    raise ValueError(f'No safe {kind} site in {rid}, {len(options)} surveyed')
                _, (_, x, z, name, yaw, road, ii, jj, relief) = min(ranked, key=lambda item: item[0])
                sites[rid, kind] = dict(big=True, region=rid, x=round(x, 2), z=round(z, 2),
                    yaw=round(yaw % 360, 2), road=name, landmark=kind, inland=inland,
                    track=[[round(a, 2), round(b, 2)] for a, b in road], relief=round(relief, 2))
                _reserve(reserve, (x, z), (x, z), 43)
                for a, b in zip(road, road[1:]):
                    _reserve(reserve, a, b, 6)
    return [sites[rid, kind] for rid, plan in PLANS.items() for kind in plan.split()]


def connect(scene, sites):
    for i, site in enumerate(sites):
        line = site['track']
        width = 3.4 if site['inland'] else 4.2
        road = dict(id=230000+i, name=site['title']+' track', kind='road',
                    points=[scene.ground.feet(x, z) for x, z in line], width_metres=width)
        scene.zone['paths'].append(road)
        scene.roads.append(road)
        scene.lanes = np.vstack((scene.lanes, list(samples(line, .55))))
        scene.path(line, 4, blend=.72)


def _passes(rid, ground, rows, valid, grade, free, main):
    positions = {}
    heap = []
    for x, z, _, road in rows:
        j, i = round(z/6), round(x/6)
        if ground.mask[int(z/8), int(x/8)] != rid or (j, i) in positions:
            continue
        positions[j, i] = (0., None, (x, z, road))
        heapq.heappush(heap, (0., j, i))
    moves = [(a, b, 6*math.hypot(a, b)) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b]
    results = []
    while heap:
        cost, j, i = heapq.heappop(heap)
        best, _, start = positions[j, i]
        if cost > best or cost > 1380:
            continue
        for a, b, step in moves:
            cell = j+a, i+b
            k, l = (j+a)*3, (i+b)*3
            if (not valid[k, l] or free[k, l] < 6 or ground.mask[k//4, l//4] != rid or
                    (cell in positions and positions[cell][0] <= cost+step)):
                continue
            score = cost+step*(1+24*float(grade[k, l])**2)
            if cell not in positions or positions[cell][0] > score:
                positions[cell] = (score, (j, i), start)
                heapq.heappush(heap, (score, *cell))
        if (i % 2 or j % 2 or free[j*3, i*3] < 40 or main[j*3, i*3] < 48 or
                math.hypot(i*6-start[0], j*6-start[1]) < 160):
            continue
        k, l = j*3, i*3
        if (np.any(ground.mask[k//4-5:k//4+6, l//4-5:l//4+6] != rid) or
                grade[k-14:k+15, l-14:l+15].max() > .6):
            continue
        relief = float(np.ptp(ground.samples[k-14:k+15, l-14:l+15]))
        if relief > 23:
            continue
        path, cell = [], (j, i)
        while positions[cell][1] is not None:
            path.append([cell[1]*6., cell[0]*6.])
            cell = positions[cell][1]
        # First 22 m inside a site align with the courtyard, then follow
        # the switchbacks. Average adjacent steps to round diagonal corners.
        raw = np.array(path[3:]+[start[:2]])
        if len(raw) < 4:
            continue
        raw[1:-1] = (raw[:-2]+2*raw[1:-1]+raw[2:])/4
        road = raw[::-1].tolist()
        if len(road) > 64:
            road = road[::2] + ([] if len(road)%2 else [road[-1]])
        if len(road) > 64:
            continue
        lane = np.array(list(samples(road, 1.5)))
        ii, jj = np.rint(lane.T/2).astype(int)
        if (not valid[jj, ii].all() or free[jj, ii].min() < 5 or main[jj[10:], ii[10:]].min() < 4):
            continue
        yaw = math.degrees(math.atan2(road[-1][0]-i*6, road[-1][1]-j*6))
        results.append((relief + cost/500, i*6., j*6., start[2], yaw, road, ii, jj, relief))
    return results


def grade_yards(scene, out, sites):
    """Bake surveyed pads after the original streets and quest heights are fixed."""
    import json
    import subprocess
    from covenant_ground import BIN, Ground, editor
    from covenant_library import write
    draft = out/'yard-base.zone.json'
    write(draft, dict(scene.zone, scenery=[]))
    sculpt = out/'yards.zone.json'
    strokes = []
    for site in sites:
        x, z = site['x'], site['z']
        # Leave the perimeter as a feathered bank. The centre carries all
        # houses, fences and jobs. Looser ground breaks up the silhouette.
        height, edge = scene.ground(x, z), 16
        if site['region'] == 4 and site['landmark'] in ('grange', 'abbey'):
            # The Orndal switchbacks approach from above. Terrace these two
            # yards at the gate contour and taper into the hillside gradually.
            gate = min(site['track'], key=lambda p: abs(math.dist(p, (x, z))-30))
            height, edge = scene.ground(*gate), 40
        strokes.append(dict(op='brush', brush=dict(centre=[x, z], radius_metres=28,
                       operation=dict(kind='flatten_area', height=round(height, 3),
                                      edge_metres=edge))))
    editor(draft, strokes, sculpt)
    result = json.loads(subprocess.check_output([BIN/'examples/bake_sculpt', sculpt, out/'yards']))
    write(out/'yards.json', result)
    scene.ground = Ground(out/'yards')
    terrain = scene.zone['imported_terrain']
    terrain.update(package=str(out/'yards'), identity=result['identity'])
    terrain['regions']['map']['terrain_identity'] = result['identity']
    scene.layer['terrain_identity'] = result['identity']


def plant_around(scene, baseline):
    """Cut just the new yards and tracks from the already surveyed tree stands."""
    from covenant_wilds import scatter
    ground, zone, clearings = baseline
    edge = np.full(ground.samples.shape, 76., dtype=np.float32)
    for x, z, radius in scene.clearings[len(clearings):]:
        _reserve(edge, (x, z), (x, z), radius)
    for path in scene.zone['paths'][len(zone['paths']):]:
        for a, b in zip(path['points'], path['points'][1:]):
            _reserve(edge, a[::2], b[::2], path['width_metres']*.5+2.5)

    def plant(key, x, z, yaw, scale, *args, **kwargs):
        margin = edge[round(z/2), round(x/2)]
        if margin < 1:
            return
        if margin < 30:
            low, high = scene.models[key]['bounds']
            radius = .5*scale*max(high[0]-low[0], high[2]-low[2])
            if margin < min(26, radius+1):
                return
        scene.put(key, x, z, yaw, scale, *args, **kwargs)
    scatter(ground, zone, SITES, clearings, plant)


if __name__ == '__main__':
    import argparse
    from pathlib import Path
    from covenant_ground import Ground
    from covenant_library import read, write
    from covenant_streets import Streets

    parser = argparse.ArgumentParser(description='Survey new sites against a pre-expansion draft')
    parser.add_argument('draft', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    baseline = read(args.draft/'realm.zone.json')
    streets = Streets(baseline, Ground(Path(baseline['imported_terrain']['package'])), {})
    streets.clearings = read(args.draft/'clearings.json') + [[5890, 4878, 230]]
    write(args.output, survey(streets))
