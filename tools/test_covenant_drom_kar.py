"""Drom Kar plan invariants and a geometry check with the staged Synty models."""

from collections import defaultdict
from math import dist
from random import Random
import unittest

import numpy as np

from covenant_continent import SITES, radius
from covenant_drom_kar import build
from covenant_models import LOCAL, lookup
from covenant_provinces import _District
from covenant_streets import Streets, samples


def district(models):
    site = SITES['K3']
    zone = dict(origin=[8000, 0, 8000], paths=[], markers=[],
                imported_terrain=dict(identity='drom-kar-survey'))
    scene = Streets(zone, lambda x, z: 210.30139, models)
    scene.seed = Random('covenant-provinces-K3')
    plan = _District(scene, 'K3', site)
    build(plan)
    return plan


class DromKarTests(unittest.TestCase):
    def test_capital_and_quest_anchors(self):
        models = defaultdict(lambda: dict(bounds=[[-.4, 0., -.4], [.4, 2., .4]]))
        d = district(models)
        self.assertEqual('Drom Kar', d.data['landmarks'][0][0])
        self.assertLessEqual(len(d.data['landmarks']), 14)
        roles = {key: name for key, name, *_ in d.data['people']}
        self.assertEqual(len(roles), len(d.data['people']))
        self.assertTrue(27 <= len(roles) <= 32)
        for name in ('Kavren', 'Havra', 'Durnak', 'Odrava', 'Krodan Ironhand', 'Tovrek',
                     'First Elder Dromak', 'Urodan', 'Tarek Oss', 'Commander Varka',
                     'Korin', 'Vessa', 'Mavra', 'Trial Keeper Ordan', 'Quartermaster Keldra'):
            self.assertIn(name, roles.values())
        self.assertNotIn('Varokh', roles.values())
        exits = {p for _, line, _ in d.data['roads'][:2] for p in (line[0], line[-1])}
        n = radius('K3')
        self.assertEqual(exits, {d.xy(n, 0), d.xy(-n, 0), d.xy(0, n), d.xy(0, -n)})
        for name, points, _ in d.data['roads'][2:]:
            self.assertTrue(all(dist(p, d.center) <= 224 for p in points), name)

    @unittest.skipUnless((LOCAL/'landmarks.json').is_file(), 'Local staged scenery unavailable')
    def test_walks_cross_room_thresholds_and_clear_scenery(self):
        d = district(lookup())
        scene = d.r
        self.assertLessEqual(len(scene.layer['objects']), 1050)
        self.assertLessEqual(len(scene.layer.get('lights', [])), 36)
        self.assertLessEqual(len(scene.entries), 7000)
        scene.people = np.array([[u, v] for _, _, u, v, *_ in d.data['people']] +
                                [[u, v] for _, u, v, _ in d.data['landmarks']])
        walks = dict(d.data['walks'])
        scene.lanes = np.array([p for _, line, *_ in d.data['walks'] + d.data['roads']
                                for p in samples(line, .4)])
        self.assertEqual(scene.audit(), dict(contacts=[], roads=[]))
        # A route outside a solid building would also pass the lane audit.
        # Require these walks to start in daylight and actually go under a roof.
        for name in ('Hearing before Dromak', 'Divided household', 'Carrier hearth',
                     'Loomkeeper hearth', 'Letter writer hearth'):
            outside, *_, inside = walks[name]
            doors = [(x, z, w, depth) for label, x, z, _, w, depth, base, _ in scene.solids
                     if label == 'longhall rafters' and base > scene.ground(x, z)+3]
            self.assertTrue(any(abs(inside[0]-x) < w and abs(inside[1]-z) < depth
                                and abs(outside[1]-z) > depth for x, z, w, depth in doors), name)


if __name__ == '__main__':
    unittest.main()
