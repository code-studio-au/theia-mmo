"""Local checks for Tidehold's authored plan. A native controller walk is a separate check."""
import unittest
from hashlib import sha256

import numpy as np

from covenant_continent import Continent, FULL, PORT, links
from covenant_library import LOCAL, ROOT
from covenant_models import lookup
from covenant_port_city import BOATS, CACHE, CONTACTS, DECK, ENTRY, FLEET, SHIPS, build, extras
from covenant_streets import Streets, samples


class PortSurvey(unittest.TestCase):
    def test_highway_meets_the_west_gate(self):
        end, = [end for name, start, end, width in links() if name == 'Tidehold harbour road']
        self.assertEqual(end, (PORT[0]+ENTRY[0], PORT[1]+ENTRY[1]))


@unittest.skipUnless((CACHE / 'fleet.json').is_file() and (LOCAL / 'landmarks.json').is_file()
                     and (FULL / 'terrain/metres.npy').is_file(), 'requires local full realm and fleet')
class Tidehold(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        ground = Continent(FULL / 'terrain')
        zone = dict(origin=[PORT[0], 0, PORT[1]], imported_terrain={'identity': [0]*32}, markers=[], paths=[])
        cls.streets = Streets(zone, ground, lookup() | extras())
        cls.report = build(cls.streets, PORT)

    def test_fleet_integrity(self):
        for key in (*FLEET.values(), *BOATS.values()):
            self.assertGreater(self.streets.usage[key], 0)
            asset = self.streets.models[key]
            payload = (ROOT / asset['root'] / asset['file']).read_bytes()
            self.assertEqual(sha256(payload).hexdigest(), asset['sha256'])
        for name in SHIPS:
            ship = self.streets.models[FLEET[name]]
            self.assertLess(ship['source']['fbx_rest_position_error'], .0001)
            lo, hi = ship['bounds']
            self.assertGreater(hi[1]-lo[1], 18)
            self.assertLess(hi[2]-lo[2], 42)  # A double-translated sail would reach 95 m.

    def test_regional_allowance(self):
        r = self.streets
        self.assertLessEqual(len(r.entries), 14000)
        self.assertLessEqual(len(r.layer['objects']), 1500)
        self.assertLessEqual(len(r.layer['lights']), 160)
        self.assertLessEqual(max(max(o['size']) for o in r.layer['objects']), 128)
        self.assertEqual(len({tuple(row) for _, row, _, _ in r.entries}), len(r.entries))
        for field, limit in (('roads', 30), ('landmarks', 18), ('people', 40)):
            keys = [v[0] for v in self.report[field]]
            self.assertEqual(len(keys), len(set(keys)))
            self.assertLessEqual(len(keys), limit)

    def test_public_clearance_and_supported_routes(self):
        # Rotate each sampled centre into the actual box's frame. Include
        # tree stems, exclude lintels, and test deck support independently.
        body = np.array([row[1:] for row in self.streets.solids])
        x, z, angle, w, d, low, high = body.T
        c, s = np.cos(np.radians(angle)), np.sin(np.radians(angle))
        blocks = (low < DECK+2.25) & (high > DECK+.22)
        floors = np.isclose(high, DECK, atol=.002)

        def check(name, u, v, gap):
            dx, dz = u-x, v-z
            a = np.maximum(0, abs(c*dx-s*dz)-w)
            b = np.maximum(0, abs(s*dx+c*dz)-d)
            squared = a*a + b*b
            self.assertGreaterEqual(squared[blocks].min(), gap*gap, (name, u, v))
            if abs(self.streets.ground(u, v)-DECK) > .01:
                self.assertLess(squared[floors].min(), .001, (name, u, v))

        for key in ('roads', 'walks'):
            for name, line, *_ in self.report[key]:
                for u, v in samples(line, .45):
                    check(name, u, v, 1.20)
        for slug, name, u, v, role, text in self.report['people']:
            self.assertTrue(slug.startswith('s1-'))
            self.assertAlmostEqual(self.streets.ground(u, v), DECK, places=3)
            check(name, u, v, 1.50)
        for name, (x_offset, z_offset) in CONTACTS.items():
            check(name, PORT[0]+x_offset, PORT[1]+z_offset, 1.50)


if __name__ == '__main__':
    unittest.main()
