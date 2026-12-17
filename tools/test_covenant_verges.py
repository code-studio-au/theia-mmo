"""Road, actor and land-use clearances of the full map verge pass."""
from collections import defaultdict
from copy import deepcopy
import json
import math
import unittest

import numpy as np

from covenant_continent import ORIGIN, CODES
from covenant_streets import Streets
from covenant_verges import PLANTS, QUOTA, _Space, decorate


class _Pad:
    def __init__(self):
        self.mask = np.zeros((2000, 2000), dtype=np.uint8)

    def __call__(self, x, z):
        return 36.


def fixture():
    ground = _Pad()
    paths = []
    markers = []
    areas = []
    for n, code in enumerate((*PLANTS, 'K2')):
        z = 1800+100*n
        ground.mask[(z-32)//8:(z+32)//8, 100:300] = CODES.index(code)+1
        paths.append(dict(kind='road', width_metres=6., points=[[900., 36., z], [2300., 36., z]]))
        markers.append(dict(position=[1060., 36., z+6]))
        areas.append(dict(min=[1200., 31., z-18], max=[1400., 39., z+18]))
    zone = dict(origin=ORIGIN, imported_terrain=dict(identity=[]), paths=paths,
                markers=markers, scenery=[], quest_areas=areas, spawn_groups=[])
    models = defaultdict(lambda: dict(id='sample', name='sample', bounds=[[-.5, 0, -.5], [.5, 1, .5]]))
    r = Streets(zone, ground, models)
    r.box('hall', 1500., 1806., 0, 12., 8., 16.)
    return r


class RetainedRoads(unittest.TestCase):
    def test_rotated_route_with_end_clearance(self):
        space = _Space()
        space.rect(43, 26, 3, 42, math.pi/4)
        self.assertFalse(space.clear(71, 54, 1))
        self.assertFalse(space.clear(40, 29, 1.5))
        self.assertTrue(space.clear(40, 29, 1))
        self.assertTrue(space.clear(75, 58, 1))

    def test_nonblocking_and_reproducible(self):
        scene = fixture()
        before = deepcopy((scene.zone, scene.layer['objects'], scene.solids, scene.trunks))
        state = scene.seed.getstate()
        report = decorate(scene)
        self.assertEqual(report, json.loads(json.dumps(report)))
        self.assertEqual(set(report), {'H1', 'H2', 'H3', 'D1', 'A1', 'A2', 'S2'})
        self.assertTrue(all(0 < row['instances'] <= QUOTA[code] for code, row in report.items()))
        self.assertLessEqual(sum(QUOTA.values()), 15000)
        self.assertLessEqual(len(scene.layer.get('lights', [])), 15)
        self.assertEqual(sum(p['instances'] for p in report.values()), len(scene.entries))
        self.assertEqual(state, scene.seed.getstate())
        self.assertEqual(before, (scene.zone, scene.layer['objects'], scene.solids, scene.trunks))
        for _, (_, x, _, z, _, _), _, solid in scene.entries:
            x += scene.x0
            z += scene.z0
            road = round(z/100)*100
            self.assertFalse(solid)
            self.assertLess(road, 2500)
            self.assertGreater(abs(z-road), 3.8)
            self.assertFalse(1200 <= x <= 1400)
            self.assertGreater(math.dist((x, z), (1060., road+6)), 4.)
            self.assertFalse(abs(x-1500.) < 6. and abs(z-1806.) < 8.)
        repeat = fixture()
        self.assertEqual(decorate(repeat), report)
        self.assertEqual(scene.entries, repeat.entries)


if __name__ == '__main__':
    unittest.main()
