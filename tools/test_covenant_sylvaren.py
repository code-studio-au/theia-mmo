"""Regression checks for Sylvaren's public routes and canopy stair geometry."""
from collections import defaultdict
from math import atan2, cos, dist, sin
from random import Random
import unittest

import numpy as np

from covenant_continent import SITES, radius
from covenant_models import LOCAL, lookup
from covenant_provinces import _District
from covenant_streets import samples
from covenant_sylvaren import ARRIVAL, build
from test_covenant_provinces import reachable, streets


def survey(models):
    scene = streets(models)
    scene.seed = Random('covenant-provinces-A3')
    district = _District(scene, 'A3', SITES['A3'])
    build(district)
    return scene, district


class Sylvaren(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        placeholder = defaultdict(lambda: dict(bounds=[[-.2, 0., -.2], [.2, 1., .2]]))
        cls.scene, cls.district = survey(placeholder)

    def test_civic_continuity(self):
        d = self.district
        landmarks = [name for name, *_ in d.data['landmarks']]
        self.assertEqual(landmarks[0], 'Sylvaren')
        self.assertTrue({'Canopy Nursery', 'Guest Hall', 'Timber Yard', 'The Old Crossing',
                         'The Lower Houses', 'Water Gate', 'Seralyth’s Court'} <= set(landmarks))
        self.assertLessEqual(len(landmarks), 14)
        names = {slug: name for slug, name, *_ in d.data['people']}
        self.assertEqual(len(names), len(d.data['people']))
        for name in ('Aelwen', 'Nimarel', 'Calenor', 'Ilyen', 'Lethiel', 'Yllareth',
                     'Ithrel', 'Serinel', 'Faelith', 'Orielan', 'Nelari', 'Sireth',
                     'Avariel', 'Neris', 'Edrin', 'Rennel'):
            self.assertEqual(names['a3-'+name.lower()], name)
        self.assertIn('Queen Seralyth', names.values())
        self.assertIn('Caelith Rowan', names.values())
        for name, line, width, height in d.data['waters']:
            self.assertGreater(height, 36.)
            self.assertLess(height, 36.25)
            self.assertTrue(all(dist(d.center, pt) < d.radius for pt in line), name)
            self.assertGreater(width, 0.)

    def test_high_leaf_walk(self):
        d = self.district
        name, points = d.data['elevated_walks'][0]
        self.assertEqual(name, 'High Leaf Walk')
        self.assertEqual(points[0][1], 36.)
        self.assertEqual(points[-1][1], 36.)
        self.assertEqual(points[2][1], 42.4)
        # Measure both ends of the actual upper surface, including the
        # rotation of the half-thickness about the centre of the support.
        flights = [o for o in self.scene.layer['objects'] if abs(o['rotation'][2]) > 0.]
        self.assertEqual(len(flights), 2)
        for obj in flights:
            x, y, z = obj['center']
            q = obj['rotation']
            tilt = 2*atan2(q[2], q[3])
            width, h, depth = obj['size']
            self.assertAlmostEqual(z+self.scene.z0, points[2][2])
            self.assertEqual(depth, 6.25)
            for side in (-1, 1):
                u = x + self.scene.x0 - d.center[0] + side*width/2*cos(tilt) - h/2*sin(tilt)
                v = y + side*width/2*sin(tilt) + h/2*cos(tilt)
                if abs(u) < 90:
                    self.assertAlmostEqual(abs(u), 81.25)
                    self.assertAlmostEqual(v, points[2][1])
                else:
                    self.assertAlmostEqual(abs(u), 106.25)
                    self.assertAlmostEqual(v, points[0][1])

    @unittest.skipUnless((LOCAL / 'landmarks.json').is_file(), 'requires local staged scenery')
    def test_licensed_geometry(self):
        scene, d = survey(lookup())
        self.assertLessEqual(len(scene.entries), 7000)
        self.assertLessEqual(len(scene.layer['objects']), 1050)
        self.assertLessEqual(len(scene.layer['lights']), 36)
        points = [(x, z) for _, _, x, z, *_ in d.data['people']]
        points.extend((x, z) for _, x, z, _ in d.data['landmarks'])
        points.append(d.xy(*ARRIVAL))
        scene.people = np.asarray(points)
        scene.lanes = np.asarray([p for _, line, *_ in d.data['roads']+d.data['walks']
                                  for p in samples(line, .5)])
        self.assertEqual(scene.audit(), dict(contacts=[], roads=[]))
        self.assertFalse(set(points) - reachable(scene, d.center, radius('A3')))


if __name__ == '__main__':
    unittest.main()
