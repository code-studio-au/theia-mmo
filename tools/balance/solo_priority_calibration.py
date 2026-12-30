"""Regression checks for the five follow-up PvE balance priorities."""
import unittest
from itertools import product
from types import SimpleNamespace
from combat_outcomes import chances,resolve,roll_site,level_roll
from extreme_build_calibration import PATH_CLASS
from solo_stress_calibration import case,configure
from mage_sim import simulate as mage
from priest_sim import Priest
from equipment_sim import generate
from druid_sim import Druid
from necromancer_sim import Necromancer
from warrior_sim import targets

class ScriptRNG:
    def __init__(self,*rolls):self.rolls=list(rolls);self.used=0
    def randrange(self,n):self.used+=1;return self.rolls.pop(0)

class Tests(unittest.TestCase):
    def test_level_chances(self):
        for kind in ("physical","magic"):
            self.assertEqual(chances(level_delta=0,kind=kind),(.95,.10))
            self.assertAlmostEqual(chances(level_delta=3,kind=kind)[0],.89)
            self.assertAlmostEqual(chances(level_delta=3,kind=kind)[1],.07)
            self.assertAlmostEqual(chances(level_delta=-3,kind=kind)[0],.99)
            self.assertAlmostEqual(chances(level_delta=-3,kind=kind)[1],.13)
        self.assertEqual(chances(level_delta=3,kind="healing"),(.95,.10))
        self.assertEqual(chances(level_delta=79),chances(level_delta=5))
        self.assertFalse(resolve("magic",100,100,hit_roll=9000,level_delta=3).landed)
        self.assertTrue(resolve("magic",100,100,hit_roll=9000,level_delta=0).landed)
        self.assertTrue(resolve("periodic_magic",100,100,hit_roll=9999,crit_roll=0,level_delta=3).landed)
        self.assertFalse(resolve("periodic_magic",100,100,crit_roll=0,level_delta=3).critical)

    def test_only_one_landing_roll_on_miss_and_heal_unaffected(self):
        owner=SimpleNamespace(explicit_outcomes=True,enemy_level_delta=3,rng=ScriptRNG(9000))
        self.assertFalse(roll_site(owner,100,"magic").landed);self.assertEqual(owner.rng.used,1)
        owner.rng=ScriptRNG(800)
        self.assertTrue(roll_site(owner,100,"healing").critical);self.assertEqual(owner.rng.used,1)
        owner.enemy_level_delta=0;owner.rng=ScriptRNG()
        self.assertEqual(level_roll(owner,100,"physical").amount,100);self.assertEqual(owner.rng.used,0)

    def test_all_paths_real_level_outcomes(self):
        for path,profile in product(PATH_CLASS,("lower3","level_same","higher3")):
            with self.subTest(path=path,profile=profile):
                r=case((path,77,"recommended",0,profile))
                self.assertEqual(r["result"],"kill")
                for k in ("player_outcomes","enemy_outcomes"):
                    self.assertGreater(sum(n for name,n in r[k].items() if name.endswith("_attempts")),0)
                self.assertEqual(r,case((path,77,"recommended",0,profile)))

    def test_mage_late_filler_and_finite_recovery(self):
        for path in ("Emberwright","Frostbinder","Arcanist"):
            with self.subTest(path=path):
                self.assertEqual(case((path,80,"unspent",0,"worn"))["result"],"kill")
                self.assertEqual(case((path,80,"recommended",0,"rest10"))["result"],"kill")
                stress=configure(path,80,"recommended","rest10");stress.set_seed(0)
                r=mage(80,path,"recommended",gear=stress.gear,stress=stress,solo_policy=True)
                # Recovery still uses the ability's actual 60s cooldown.
                uses=dict(x.split(":") for x in r["uses"].split(";"))
                self.assertLessEqual(int(uses.get("Quiet Study",0)),1+int((r["time"]+20)//60))

    def test_ironhide_rank_bounded_and_not_dps_equalised(self):
        # At the early rank, the tank remains below the DPS path on the same action.
        tank=Druid(10,"Ironhide");dps=Druid(10,"Wildheart")
        self.assertLess(tank.amount("Wild Claw"),dps.amount("Wild Claw"))
        self.assertEqual(case(("Ironhide",10,"unspent",0,"control"))["result"],"kill")

    def test_necro_ward_is_finite(self):
        n=Necromancer(10,"Mortuary");n.gain_essence(25)
        self.assertTrue(n.apply(0,"Ossuary Guard",None,[],None))
        self.assertAlmostEqual(n.ward[0],targets(10)[0]*.24)
        self.assertEqual(n.essence,0)
        cap=n.ward[0];absorbed=sum(n.absorb(t,100,20) for t in (1,2,3,4))
        self.assertLessEqual(absorbed,cap+1e-8);n.check()
        self.assertEqual(case(("Mortuary",10,"recommended",0,"pack2"))["result"],"kill")

    def test_late_priest_filler(self):
        self.assertLess(Priest(80).cost("Lifeward Bolt"),round((100+12*67)*.065))
        for f,l in (("worn",80),("higher3",77),("radiant:wrong",80)):
            self.assertEqual(case(("Mender",l,"unspent",0,f))["result"],"kill")

    def test_healer_sustain(self):
        for path in ("Mender","Sanctuary","Penitent","Grovekeeper","Spiritweaver","Lightwarden"):
            with self.subTest(path=path):
                self.assertEqual(case((path,80,"recommended",0,"rest10"))["result"],"kill")
        for path in ("Stormcaller","Spiritweaver"):
            self.assertEqual(case((path,80,"unspent",0,"rest10"))["result"],"kill")
