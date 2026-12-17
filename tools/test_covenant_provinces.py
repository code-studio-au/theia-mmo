"""Check the province plans without exporting or changing a playable package."""
from collections import defaultdict, deque
from itertools import combinations
import math
import json
import unittest

import numpy as np

from covenant_continent import SITES, radius
from covenant_models import LOCAL, lookup
from covenant_provinces import CAMPAIGN, DISTRICTS, SHARED_CAST, build
from covenant_streets import HOUSES, Streets, samples


def streets(models, roads=()):
    zone = dict(origin=[8000, 0, 8000], imported_terrain=dict(identity='survey'),
                paths=list(roads), markers=[])
    return Streets(zone, lambda x, z: 36., models)


def reachable(scene, center, extent):
    """Conservative metre-grid check for enclosed courtyards on level terrain."""
    cx, cz = center
    x, z = np.ogrid[-extent:extent+1, -extent:extent+1]
    blocked = np.zeros((2*extent+1, 2*extent+1), dtype=bool)
    for _, a, b, yaw, w, d, low, high in scene.solids:
        if low > 38 or high < 36:
            continue
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        u, v = x+cx-a, z+cz-b
        blocked |= (abs(c*u-s*v) <= w+.55) & (abs(s*u+c*v) <= d+.55)
    if blocked[extent, extent]:
        return set()
    todo = deque([(0, 0)])
    seen = {center}
    while todo:
        a, b = todo.popleft()
        for i, j in ((a-1, b), (a+1, b), (a, b-1), (a, b+1)):
            if abs(i) > extent or abs(j) > extent or blocked[i+extent, j+extent]:
                continue
            point = cx+i, cz+j
            if point not in seen:
                todo.append((i, j))
                seen.add(point)
    return seen


class ProvinceTests(unittest.TestCase):
    def assert_clear_roofs(self, scene):
        # Trees beside the inn, a winding house and a relief tent once
        # reached through their roofs while passing the public route checks.
        buildings = HOUSES | {CAMPAIGN, 'watch', 'lodge', 'cabin', 'platform', 'warshelter',
                              'canopy', 'silk', 'hayshed', 'tent'}
        stems = np.array([(x+scene.x0, z+scene.z0) for x, _, z, *_ in scene.trunks])
        for name, x, z, yaw, w, d, *_ in scene.solids:
            if name in buildings:
                u, v = (stems-[x, z]).T
                c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
                inside = (abs(c*u-s*v) < w) & (abs(s*u+c*v) < d)
                self.assertFalse(inside.any(), (name, x, z, stems[inside]))

    def test_road_ends_match_terrain_gates_and_people_are_unique(self):
        self.assertEqual(set(SITES), set(DISTRICTS))
        # Small placeholders let CI check plan connectivity without licensed models.
        models = defaultdict(lambda: dict(bounds=[[-.2, 0., -.2], [.2, 1., .2]]))
        scene = streets(models)
        state = scene.seed.getstate()
        ids, places, roads = set(), set(), set()
        for code, center in SITES.items():
            data = build(scene, code, center)
            x, z = center
            n = radius(code)
            exits = {(x-n, z), (x+n, z), (x, z-n), (x, z+n)}
            paths = data['roads']
            self.assertEqual({end for _, line, _ in paths[:2] for end in (line[0], line[-1])},
                             exits, code)
            for name, line, width in paths:
                self.assertNotIn(name, roads)
                roads.add(name)
                self.assertTrue(all(math.dist(center, point) <= n for point in line), code)
                self.assertGreaterEqual(width, 4.)
                self.assertTrue(all(a != b for a, b in zip(line, line[1:])))
            self.assertTrue(data['walks'], code)
            for name, u, v, text in data['landmarks']:
                self.assertNotIn(name, places)
                self.assertLess(math.dist((u, v), center), n, name)
                self.assertTrue(text)
                places.add(name)
            for slug, name, u, v, role, greeting in data['people']:
                self.assertNotIn(slug, ids)
                self.assertLess(math.dist((u, v), center), n, name)
                self.assertTrue(name and role and greeting)
                ids.add(slug)
            for a, b in combinations(data['people'], 2):
                self.assertGreater(math.dist(a[2:4], b[2:4]), 2.)
        self.assertEqual((len(roads), len(places), len(ids)), (68, 60, 176))
        self.assertEqual(state, scene.seed.getstate())

    def test_shared_contact_continuity_and_sidekick_cast(self):
        from covenant_residents import dress

        shifts = dict(S3='tally brake axle drover', S4='roll aid spotter shelter',
                      S5='surveyor registrar guide warden', S6='copy reader keeper post',
                      S7='recorder convoy hay steward', S8='scribe observer scout kitchen')
        models = defaultdict(lambda: dict(bounds=[[-.2, 0., -.2], [.2, 1., .2]]))
        markers = []
        lines = set()
        for code, old in shifts.items():
            people = build(streets(models), code, SITES[code])['people']
            self.assertEqual([p[0] for p in people[:4]], [code.lower()+'-'+s for s in old.split()])
            self.assertEqual(len(people), 12)
            for slug, name, _, _, role, text in people[4:]:
                self.assertEqual(role, SHARED_CAST[slug][1])
                self.assertLessEqual(len(name.encode()), 64)
                self.assertLessEqual(len(text.encode()), 512)
                self.assertNotIn(text, lines)
                lines.add(text)
                markers.append(dict(kind='npc', name=name, definition='theia.covenant.'+slug))
        self.assertEqual(len({m['name'] for m in markers}), 48)
        self.assertEqual({m['definition'].split('.')[-1] for m in markers}, set(SHARED_CAST))
        dress(dict(markers=markers), SHARED_CAST)
        looks = [m['npc']['appearance'] for m in markers]
        self.assertEqual({a['schema'] for a in looks}, {4})
        self.assertEqual(len({a['race'] for a in looks}), 4)
        self.assertEqual(len({json.dumps(a, sort_keys=True) for a in looks}), len(looks))

    @unittest.skipUnless((LOCAL/'landmarks.json').is_file(), 'Local staged scenery is unavailable')
    def test_staged_roads_contacts_and_public_access(self):
        models = lookup()
        instances = boxes = lights = 0
        outlying = np.zeros(3, dtype=int)
        used_assets = set()
        for code, center in SITES.items():
            with self.subTest(code=code):
                # The Iron Spur curls back inside the S4 clearing. A tree here
                # previously passed the district check but blocked that approach.
                x, z = center
                spur = dict(kind='road', points=[[x-90, 36., z-62], [x-40, 36., z-85],
                                                  [x, 36., z-100]])
                scene = streets(models, [spur] if code == 'S4' else [])
                data = build(scene, code, center)
                counts = (len(scene.entries), len(scene.layer['objects']),
                          len(scene.layer.get('lights', [])))
                instances += counts[0]
                boxes += counts[1]
                lights += counts[2]
                used_assets.update(entry[0] for entry in scene.entries)
                if code not in ('A3', 'K3', 'D3'):
                    outlying += counts
                    self.assertGreaterEqual(counts[0], 1600)
                    self.assertGreaterEqual(counts[2], 6)
                    self.assert_clear_roofs(scene)
                points = [[u, v] for _, _, u, v, _, _ in data['people']]
                points += [[u, v] for _, u, v, _ in data['landmarks']]
                scene.people = np.asarray(points)
                lines = data['roads'] + data['walks']
                scene.lanes = np.asarray(list(scene.lanes) + [
                    point for _, line, *_ in lines for point in samples(line, .5)])
                self.assertEqual(scene.audit(), dict(contacts=[], roads=[]))
                open_ground = reachable(scene, center, radius(code))
                self.assertFalse(set(map(tuple, points)) - open_ground)
        # Bound the six new public spaces independently of the capital builds.
        self.assertLessEqual(outlying[0], 20517 + 4000)
        self.assertLessEqual(outlying[1], 942 + 140)
        self.assertLessEqual(outlying[2], 100 + 14)
        self.assertLess(len(used_assets), 400)
        self.assertLessEqual(instances, 49000)
        self.assertLessEqual(boxes, 3630)
        self.assertLessEqual(lights, 244)


if __name__ == '__main__':
    unittest.main()
