"""Valecrown survey on the locally authored 16 km Covenant heightfield."""
from collections import deque
import math
import unittest

import numpy as np

from covenant_continent import CAMPAIGN, FULL, ORIGIN, ROYAL, SEVEN, Continent, translated
from covenant_library import LOCAL, read
from covenant_models import lookup
from covenant_royal_city import EXTRAS, build
from covenant_streets import Streets, samples


def reachable(streets):
    """Conservative 50 cm grid of foot access from the public index.

    Include the guard radius at corners and close the survey boundary. This
    checks connections to doors and residents beyond the sampled road axes.
    """
    x0, z0 = ROYAL[0]-230, ROYAL[1]-182
    width, height = 897, 897
    blocked = np.zeros((height, width), dtype=np.uint8)
    for _, x, z, yaw, w, d, low, _ in streets.solids:
        if low > streets.ground(x, z)+2.2:
            continue
        radius = math.hypot(w, d) + 1.
        i, j = max(0, int((x-x0-radius)*2)), max(0, int((z-z0-radius)*2))
        view = blocked[j:math.ceil((z-z0+radius)*2), i:math.ceil((x-x0+radius)*2)]
        a = x0-x + .5*(np.arange(view.shape[1])[None, :] + i)
        b = z0-z + .5*(np.arange(view.shape[0])[:, None] + j)
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        view[np.hypot(np.maximum(0, abs(c*a-s*b)-w), np.maximum(0, abs(s*a+c*b)-d)) < .65] = 1
    blocked[[0, -1], :] = 1
    blocked[:, [0, -1]] = 1
    cells = bytearray(blocked.tobytes())

    def index(x, z):
        return round((z-z0)*2)*width + round((x-x0)*2)

    start = index(*ROYAL)
    if cells[start]:
        raise AssertionError('The public index is obstructed')
    queue = deque([start])
    cells[start] = 2
    while queue:
        n = queue.popleft()
        for k in (n-1, n+1, n-width, n+width):
            if cells[k] == 0:
                cells[k] = 2
                queue.append(k)
    return lambda x, z: cells[index(x, z)] == 2


@unittest.skipUnless(all(f.is_file() for f in (
    FULL/'terrain/metres.npy', CAMPAIGN/'realm.zone.json', LOCAL/'assets.json', SEVEN/'map/overview.json',
)), 'requires the local full realm terrain, Seven Roads campaign and Synty inventory')
class RoyalCity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        terrain = Continent(FULL/'terrain')
        campaign = read(CAMPAIGN/'realm.zone.json')
        cls.zone = dict(origin=ORIGIN, imported_terrain=dict(identity=[]), paths=[], markers=[])
        cls.r = Streets(cls.zone, terrain, lookup())
        cls.seed = cls.r.seed.getstate()
        cls.city = build(cls.r, ROYAL)
        x, z = ROYAL
        cls.contacts = [(m['name'], *translated(m['position'][::2])) for m in campaign['markers']]
        cls.contacts = [p for p in cls.contacts if -228 < p[1]-x < 212 and -180 < p[2]-z < 264]
        cls.contacts.extend((name, a, b) for name, a, b, _ in cls.city['landmarks'])
        cls.contacts.extend((name, a, b) for _, name, a, b, _, _ in cls.city['people'])
        cls.r.people = np.asarray([(a, b) for _, a, b in cls.contacts])
        paths = [points for _, points, _ in cls.city['roads']]
        paths.extend(points for _, points in cls.city['walks'])
        paths.extend([translated(p[::2]) for p in road['points']] for road in campaign['paths']
                     if road['name'] in ('The royal circuit', 'The Crownway 4'))
        paths.append([(x+163, z), (x+175, z)])
        cls.r.lanes = np.asarray([p for line in paths for p in samples(line, .45)])

    def test_all_contacts_and_public_walks_are_clear(self):
        self.assertEqual(self.r.audit(), dict(contacts=[], roads=[]))
        access = reachable(self.r)
        self.assertEqual([name for name, x, z in self.contacts if not access(x, z)], [])
        x, z = ROYAL
        for a, b in [(3, 68), (-3, 65), (0, -148), (3, -156), (0, 245),
                     (60, -168), (-160, 0), (163, 0)]:
            self.assertTrue(access(x+a, z+b), (a, b))
        for side in (-1, 1):
            for b in (45, 60, 75):
                self.assertTrue(access(x+35*side, z+b))
            self.assertTrue(access(x+72*side, z+60))
            self.assertFalse(access(x+72*side, z+42))
            self.assertFalse(access(x+72*side, z+78))

    def test_staging_budget_and_unique_ids(self):
        catalogue = {a['id'] for a in read(CAMPAIGN/'scenery/catalog.json')['assets']}
        self.assertEqual({key for key in self.r.slots if self.r.models[key]['id'] not in catalogue},
                         set(EXTRAS.values()))
        self.assertLessEqual(len(self.r.entries), 6000)
        self.assertLessEqual(len(self.r.layer['objects']), 850)
        self.assertLessEqual(max(max(b['size']) for b in self.r.layer['objects']), 128)
        self.assertEqual(len(self.r.layer['lights']), 10)
        for collection in ('landmarks', 'people', 'roads', 'walks'):
            ids = [entry[0] for entry in self.city[collection]]
            self.assertEqual(len(ids), len(set(ids)), collection)
        old = read(SEVEN/'map/overview.json')['landmarks']
        self.assertFalse({m['name'] for m in old} & {p[0] for p in self.city['landmarks']})

    def test_rebasing_preserves_local_geometry_and_campaign_rng(self):
        self.assertEqual(self.seed, self.r.seed.getstate())
        x, z = ROYAL
        other = Streets(dict(self.zone, origin=[ORIGIN[0]+2, 0, ORIGIN[2]-2]),
                        self.r.ground, self.r.models)
        build(other, (x+2, z-2))
        self.assertEqual(other.layer, dict(self.r.layer, origin=other.zone['origin']))
        self.assertEqual(other.trunks, self.r.trunks)
        self.assertEqual(other.entries, self.r.entries)


if __name__ == '__main__':
    unittest.main()
