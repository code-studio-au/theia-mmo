"""Expanded weapon cadence and isolated explicit outcome validation."""
import argparse,json,random,statistics,unittest
from itertools import product
from concurrent.futures import ProcessPoolExecutor
from equipment_sim import WEAPON_PATHS,generate
from mixed_class_calibration import build
from raid_encounter import simulate,TANK_PATHS,HEAL_PATHS
from combat_outcomes import resolve
from action_calibration import case as action_case

SPEEDS=(1.5,2.,2.5,3.,3.5)
def timing_case(args):
    path,speed,seed=args
    tank=path if path in TANK_PATHS else "Bastion"
    healer=path if path in HEAL_PATHS else "Mender"
    ls=build(5,[tank],[healer],[path if path not in TANK_PATHS|HEAL_PATHS else "Cutthroat","Emberwright","Beastwarden"])
    actor="tank0" if path in TANK_PATHS else "priest0" if path in HEAL_PATHS else "mage0_0"
    eq={a:dict(weapon_speed=speed) if a==actor else {} for a in ls}
    r=simulate(80,5,lineup=ls,mechanics="role",mode="full",seed=seed,equipment=eq,action_scaling=True)
    t=r["weapon_telemetry"][actor];v=r["actor_state"][actor]
    return dict(path=path,speed=speed,seed=seed,cleared=r["cleared"],clean=r["clean_clear"],deaths=r["deaths"],time=r["time"],attempts=t["attempts"],landed=t["landed"],dps=v["damage"]/r["time"],mana=v["mana_pct"],off_attempts=t["off_attempts"])
def outcome_case(args):
    kind,hb,cb,mitigation,seed=args
    rng=random.Random(seed);n=10000;hits=crits=0;total=0.
    opts={"armour":mitigation} if kind in ("physical","periodic_physical") else {"resistance":mitigation} if kind in ("magic","periodic_magic") else {}
    for _ in range(n):
        r=resolve(kind,100,1000,rng.randrange(10000),rng.randrange(10000),hb,cb,**opts)
        hits+=r.landed;crits+=r.critical;total+=r.effective
    expected=(.95+hb if kind in ("physical","magic") else 1.)*(1+.5*(.10+cb) if kind in ("physical","magic","healing") else 1.)*100*(1-mitigation)
    return dict(kind=kind,hit_bonus=hb,crit_bonus=cb,mitigation=mitigation,seed=seed,attempts=n,hits=hits,criticals=crits,mean=total/n,expected=expected)
class Tests(unittest.TestCase):
    def test_exact_thresholds(self):
        self.assertTrue(resolve("physical",100,1000,9499,999).critical)
        self.assertFalse(resolve("physical",100,1000,9500,0).landed)
        self.assertFalse(resolve("magic",100,1000,0,1000).critical)
        self.assertEqual(sum(resolve("magic",100,1000,i).landed for i in range(10000)),9500)
    def test_prevention_order(self):
        r=resolve("magic",100,20,0,0,resistance=.25,shield=20)
        self.assertEqual((r.scaled,r.mitigated,r.absorbed,r.effective,r.excess),(150,37.5,20,20,72.5))
        self.assertFalse(resolve("physical",100,100,9500,0,armour=.5,shield=50).resource_eligible)
        self.assertEqual(resolve("physical",100,100,0,9999,armour=.75,shield=1000).effective,20)
    def test_periodic_and_heal(self):
        self.assertEqual(resolve("periodic_magic",100,1000,9999,0).effective,100)
        self.assertEqual(resolve("healing",100,20,9999,0).effective,20)
        self.assertFalse(resolve("healing",100,0,0,0).resource_eligible)
        with self.assertRaises(ValueError):resolve("magic",100,100,armour=.2)
    def test_speed_budget_and_frequency(self):
        for p in WEAPON_PATHS:
            self.assertEqual(generate(80,p,weapon_speed=1.5).weapon_dps,generate(80,p,weapon_speed=3.5).weapon_dps)
            a=timing_case((p,1.5,0));b=timing_case((p,3.5,0))
            if p=="Lightwarden":
                self.assertEqual((a["attempts"],b["attempts"]),(0,0));continue
            self.assertGreater(a["attempts"]/a["time"],0);self.assertGreater(b["attempts"],0)
            self.assertGreater(a["attempts"]/a["time"],b["attempts"]/b["time"],p)
    def test_anchor(self):
        for p in ("5_warrior","5_melee","5_control","5_summons","5_caster"):
            a=action_case((p,80,"standard",0,False,False));b=action_case((p,80,"standard",0,False,True))
            self.assertEqual(a["actor_state"],b["actor_state"])
            self.assertEqual(a["time"],b["time"])
    def test_expected_value(self):
        r=outcome_case(("magic",.04,.08,.25,0))
        self.assertLess(abs(r["mean"]-r["expected"]),1.0)
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--output",default="timing_outcome_results.json");ap.add_argument("--workers",type=int,default=4);a=ap.parse_args()
    attacks=[(k,h,c,m,s) for k in ("physical","magic","periodic_physical","periodic_magic","healing") for h,c in ((-.04,-.08),(0,0),(.04,.08)) for m in ((0,.3,.75) if k.endswith("physical") else (0,.1,.25) if k.endswith("magic") else (0,)) for s in range(2)]
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        timing=list(pool.map(timing_case,product(sorted(WEAPON_PATHS),SPEEDS,range(2)),chunksize=4));outcomes=list(pool.map(outcome_case,attacks,chunksize=2))
    with open(a.output,"w") as f:json.dump(dict(timing=timing,outcomes=outcomes),f,indent=2,sort_keys=True)
    print("timing",len(timing),sum(x["cleared"] for x in timing),sum(x["clean"] for x in timing),flush=True)
    print("outcomes",len(outcomes),sum(x["attempts"] for x in outcomes),"max expected error",max(abs(x["mean"]-x["expected"]) for x in outcomes),flush=True)
if __name__=="__main__":main()
