"""Reproducible Priest active-path and continuous-wave calibration matrix."""
import itertools, statistics, unittest
from mage_encounter import simulate, PATHS as MAGE_PATHS
from priest_sim import PATHS

def scenarios():
    for l,p,m,n,scale,rest in itertools.product(
        (10,20,40,60,80),PATHS,MAGE_PATHS,(3,5),(1,1.5),(0,10)
    ):
        yield simulate(l,m,"mixed",n,scale,duo=True,priest=True,priest_path=p,
                       offensive=p=="Penitent",affliction=True,waves=5,rest=rest)

def main():
    rows=list(scenarios())
    for p,scale,rest in itertools.product(PATHS,(1,1.5),(0,10)):
        a=[r for r in rows if r["priest_path"]==p and r["scale"]==scale and r["rest"]==rest]
        cleared=sum(r["cleared"] for r in a)
        print(p,scale,rest,"clear",cleared,len(a),"median waves",statistics.median(r["waves_cleared"] for r in a),
              "median mage/priest mana",statistics.median(r["mana_pct"] for r in a),statistics.median(r["priest_mana_pct"] for r in a))
    for p in PATHS:
        a=[simulate(80,"Emberwright","mixed",5,duo=True,priest=True,priest_path=p,
                    priest_talents=talents,offensive=p=="Penitent",affliction=True,waves=3)
           for talents in itertools.product((0,1),repeat=4)]
        print("talent sweep",p,sum(r["cleared"] for r in a),len(a))

class Tests(unittest.TestCase):
    def test_continuous(self):
        kw=dict(duo=True,priest=True,waves=5,rest=0,affliction=True)
        r=simulate(80,"Emberwright","mixed",3,**kw)
        self.assertEqual(r,simulate(80,"Emberwright","mixed",3,**kw))
        self.assertTrue(r["cleared"])
        self.assertEqual(r["waves_cleared"],5)
        self.assertEqual(len(r["wave_report"]),5)
        self.assertLess(r["wave_report"][1]["mage_mana"],r["wave_report"][0]["mage_mana"])
        self.assertLess(r["mana_pct"],10)

if __name__=="__main__":main()
