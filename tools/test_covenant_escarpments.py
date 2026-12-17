"""Slope, shoreline, gameplay and scenery-budget checks for the cliff pass."""

import math
import unittest
from unittest.mock import patch

import numpy as np

import covenant_escarpments as cliffs
from covenant_continent import CODES, Continent, CURRENT_DRAFT, FULL, ORIGIN
from covenant_library import read
from covenant_models import lookup
from covenant_streets import Streets, shift


class _Cut:
    """A short east-facing cut with a wet edge at 1,088 m."""
    def __init__(self):
        self.mask = np.full((180,180), CODES.index('D1')+1, dtype=np.uint8)
        self.mask[:,136:] = 0
        self.samples = np.broadcast_to(np.arange(720, dtype=np.float32)*4,(720,720))

    def __call__(self, x,z):
        return x*2


class Clearances(unittest.TestCase):
    def test_footprint_protection_and_random_replay(self):
        models = {key: dict(bounds=[[-5,-2,-4],[5,13,4]])
                  for choices in cliffs.STRATA['D1'] for key in choices}
        zone = dict(origin=ORIGIN, imported_terrain=dict(identity='sample'), spawn=[600,0,1000],
                    paths=[dict(points=[[230,0,900],[230,0,1100]],kind='road',width_metres=6)],
                    markers=[dict(position=[300,0,1000],radius_metres=4)],
                    quest_areas=[dict(min=[390,0,990],max=[410,0,1010])],
                    spawn_groups=[dict(volume=dict(polygon=[[500,990],[500,1010],[510,1000]]))])
        # Clear rock, road shoulder, speaker, objective, camp, start, wildlife,
        # building, clear rock and the sea.
        positions = (100,242,300,400,500,600,700,800,1000,1200)
        candidates = [(x,1000,2.,1.,0.) for x in positions]
        copies = []
        for _ in range(2):
            r = Streets(zone, _Cut(), models)
            r.box('tower',800,1000,45,8,12,8)
            with patch.object(cliffs,'_candidates',return_value=candidates):
                report = cliffs.scatter(r, [[1,700,0,1000]])
            self.assertEqual(report['zones']['D1']['face'],2)
            self.assertFalse(r.wild)
            self.assertEqual(len(r.layer['objects']),1)
            self.assertEqual(r.trunks,[])
            self.assertNotIn('lights',r.layer)
            copies.append((report,r.entries,r.layer['instances']))
        self.assertEqual(*copies)


REALM = FULL/CURRENT_DRAFT


@unittest.skipUnless((REALM/'scenery/field-enemies.json').is_file() and
                     (FULL/'terrain/metres.npy').is_file(), 'requires the private continental draft')
class RealmSurvey(unittest.TestCase):
    def test_all_regions_grounding_and_field_exclusion(self):
        ground = Continent(FULL/'terrain')
        zone = read(REALM/'realm.zone.json')
        directory = REALM/'scenery'
        layer = read(directory/read(directory/'catalog.json')['regional_layer']['file'])
        field = read(directory/'field-enemies.json')
        r = Streets(zone,ground,lookup())
        r.layer['objects'] = layer['objects']
        before = len(layer['objects'])
        survey = cliffs.scatter(r,field)
        self.assertEqual(len(layer['objects']),before)
        self.assertFalse(r.trunks or r.layer.get('lights'))
        self.assertTrue(all(survey['zones'][code].get('face',0)>0 for code in CODES))
        self.assertLessEqual(survey['instances'],cliffs.LIMIT)
        self.assertTrue(all(r.models[key]['id'] in layer['assets'] for key in r.usage))
        copies = [record for _,record,_,_ in r.entries]+r.layer['instances']
        self.assertEqual(len(copies),survey['instances'])
        # Reconstruct the visual centre from the actual exported pivot and
        # yaw. Audit the entire model radius, even on a curve or overhang.
        blocked = cliffs._protected(r,field)
        empty_d1 = 0
        for slot,x,y,z,yaw,scale in copies:
            name = r.layer['assets'][slot]
            lo,hi = r.models[name]['bounds']
            x,z = x+r.x0,z+r.z0
            self.assertNotEqual(ground.mask[int(z/8),int(x/8)],0,name)
            cx,cz = shift(x,z,yaw, (lo[0]+hi[0])*scale/2,(lo[2]+hi[2])*scale/2)
            elevation = ground(cx,cz)
            self.assertLess(y+lo[1]*scale,elevation,name)
            self.assertGreater(y+hi[1]*scale,elevation,name)
            radius = math.hypot(hi[0]-lo[0],hi[2]-lo[2])*scale/2
            self.assertFalse(blocked[int((cz-radius)/4):int((cz+radius)/4)+1,
                                     int((cx-radius)/4):int((cx+radius)/4)+1].any(),name)
            empty_d1 += int(abs(x-5568)<64 and abs(z-5824)<64)
        self.assertGreater(empty_d1,0)


if __name__ == '__main__':
    unittest.main()
