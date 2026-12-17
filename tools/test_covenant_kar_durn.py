"""Check the four exits, named chambers and physical clearances at Kar Durn."""
from collections import defaultdict
import math
import unittest

import numpy as np

from covenant_continent import FULL, ORIGIN, SITES, Continent
from covenant_kar_durn import build
from covenant_models import LOCAL, lookup
from covenant_provinces import _District
from covenant_streets import Streets, samples


def plan(models, surface):
    zone = dict(origin=ORIGIN, paths=[], markers=[], imported_terrain=dict(identity=[]))
    scene = Streets(zone, surface, models)
    district = _District(scene, 'D3', SITES['D3'])
    build(district)
    return scene, district.data


class KarDurn(unittest.TestCase):
    def test_road_ends_and_hold_services(self):
        models = defaultdict(lambda: dict(bounds=[[-.2, 0, -.2], [.2, 1, .2]]))
        scene, data = plan(models, lambda x, z: 36.)
        x, z = SITES['D3']
        ends = {p for _, line, _ in data['roads'][:2] for p in (line[0], line[-1])}
        self.assertEqual(ends, {(x+228, z), (x-228, z), (x, z+228), (x, z-228)})
        for _, line, _ in data['roads'][2:]:
            self.assertTrue(all(math.dist(p, (x, z)) <= 224 for p in line))
        self.assertEqual(data['landmarks'][0][0], 'Kar Durn')
        self.assertLessEqual(len(data['landmarks']), 14)
        self.assertEqual(len({p[0] for p in data['people']}), 30)
        self.assertTrue({'d3-'+n for n in ('merrik', 'volda', 'thorek', 'berrit', 'molda', 'sten',
                                         'bromund', 'brynja', 'rurik', 'harek', 'aldrun')}
                        <= {p[0] for p in data['people']})
        self.assertTrue(5000 <= len(scene.entries) <= 7000)
        self.assertLessEqual(len(scene.layer['objects']), 1050)
        self.assertLessEqual(len(scene.layer['lights']), 36)

    @unittest.skipUnless((LOCAL/'assets.json').is_file() and (FULL/'terrain/metres.npy').is_file(),
                         'requires the full terrain and local Synty inventory')
    def test_native_size_mesh_bounds_and_external_roads(self):
        terrain = Continent(FULL/'terrain')
        scene, data = plan(lookup(), terrain)
        contacts = [entry[2:4] for entry in data['people']] + [entry[1:3] for entry in data['landmarks']]
        paths = [p for _, p, _ in data['roads']] + [p for _, p in data['walks']]
        paths.extend(p for _, p, _ in terrain.routes
                     if min(math.dist(a, SITES['D3']) for a in (p[0], p[-1])) <= 229)
        scene.lanes = np.array([q for line in paths for q in samples(line, .45)])
        scene.people = np.array(contacts)
        self.assertEqual(scene.audit(), dict(contacts=[], roads=[]))
        self.assertTrue(all(math.isclose(terrain(*p), terrain(*SITES['D3']), abs_tol=.05)
                            for p in contacts))


if __name__ == '__main__':
    unittest.main()
