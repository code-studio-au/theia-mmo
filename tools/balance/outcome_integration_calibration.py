"""Explicit existing-site roll adoption; old group mode remains the baseline."""
import argparse,json,random,statistics,unittest
from types import SimpleNamespace
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from combat_outcomes import roll_site
from raid_encounter import simulate
from mixed_class_calibration import LINEUPS
from equipment_calibration import specs
from dungeon_calibration import ROUTE,SELECTIVE
from action_calibration import case as prior_case
from necromancer_sim import Necromancer

PROFILES=("standard","worn","fine","role_focused","offense_all","durable_all")
def case(args):
    name,level,profile,seed,dungeon=args
    size,ls=LINEUPS[name]
    opts=dict(route=ROUTE,rest_plan=SELECTIVE,potion_stock=3) if dungeon else {}
    r=simulate(level,size,lineup=ls,mechanics="role",mode="full",seed=seed,equipment=specs(ls,profile,level),action_scaling=True,explicit_outcomes=True,**opts)
    return dict(name=name,profile=profile,dungeon=dungeon,**r)
class ScriptRNG:
    def __init__(self,*rolls):self.rolls=list(rolls);self.used=0
    def randrange(self,n):self.used+=1;return self.rolls.pop(0)
class Tests(unittest.TestCase):
    def test_one_roll_on_miss(self):
        a=SimpleNamespace(explicit_outcomes=True,rng=ScriptRNG(9500))
        r=roll_site(a,100,"physical")
        self.assertFalse(r.landed);self.assertEqual(r.amount,0);self.assertEqual(a.rng.used,1)
        self.assertEqual(a.outcome_counts["direct_criticals"],0)
    def test_one_conditional_crit_and_rating(self):
        a=SimpleNamespace(explicit_outcomes=True,rng=ScriptRNG(9700,1700),action_gear=SimpleNamespace(hit_bonus=.04,crit_bonus=.08))
        r=roll_site(a,100,"magic")
        self.assertTrue(r.landed);self.assertTrue(r.critical);self.assertEqual(r.amount,150);self.assertEqual(a.rng.used,2)
    def test_landing_only(self):
        a=SimpleNamespace(explicit_outcomes=True,rng=ScriptRNG(0))
        r=roll_site(a,1,"magic",critical=False)
        self.assertTrue(r.landed);self.assertFalse(r.critical);self.assertEqual(a.rng.used,1)
    def test_heal_never_misses(self):
        a=SimpleNamespace(explicit_outcomes=True,rng=ScriptRNG(0))
        r=roll_site(a,100,"healing")
        self.assertTrue(r.landed);self.assertTrue(r.critical);self.assertEqual(a.rng.used,1)
    def test_periodic_bypasses_roll(self):
        n=Necromancer(80,"Bonecaller","a",0);n.explicit_outcomes=True;n.rng=ScriptRNG()
        e=SimpleNamespace(hp=100,id=0)
        self.assertGreater(n.strike(0,e,10,lambda e,n:n,periodic=True),0)
        self.assertEqual(n.rng.used,0)
    def test_legacy_rng(self):
        x=random.Random(17);a=SimpleNamespace(rng=random.Random(17))
        for _ in range(100):
            landed=x.random()>=.05;crit=landed and x.random()<.05
            r=roll_site(a,100,"physical")
            self.assertEqual((r.landed,r.critical),(landed,crit))
        self.assertEqual(a.rng.getstate(),x.getstate())
    def test_group_and_telemetry(self):
        r=case(("5_summons",80,"standard",0,False))
        self.assertTrue(r["cleared"])
        for a,t in r["outcome_telemetry"].items():
            if r["actor_state"][a]["path"] in {"Binder","Bonecaller","Beastwarden"}:self.assertGreater(t["direct_attempts"],0)
            for key,n in t.items():
                if key.endswith("_landed"):self.assertLessEqual(n,t[key.replace("_landed","_attempts")])
                if key.endswith("_criticals"):self.assertLessEqual(n,t[key.replace("_criticals","_landed")])
    def test_mode_rejects_no_scaling(self):
        with self.assertRaises(ValueError):simulate(80,5,explicit_outcomes=True)
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--output",default="outcome_integration_results.json");ap.add_argument("--workers",type=int,default=4);a=ap.parse_args()
    small=[k for k,(n,_) in LINEUPS.items() if n==5]
    cases=list(product(LINEUPS,(80,),PROFILES,range(2),(False,)))+list(product(small,(20,40),("standard","worn","fine"),range(2),(False,)))+list(product(small,(80,),PROFILES,range(2),(True,)))
    with ProcessPoolExecutor(max_workers=a.workers) as pool:rows=list(pool.map(case,cases,chunksize=4))
    with open(a.output,"w") as f:json.dump(rows,f,indent=2,sort_keys=True)
    for dungeon,level,p in product((False,True),(20,40,80),PROFILES):
        rs=[x for x in rows if x["dungeon"]==dungeon and x["level"]==level and x["profile"]==p]
        if rs:print(dungeon,level,p,len(rs),sum(x["cleared"] for x in rs),sum(x["clean_clear"] for x in rs),round(statistics.median(x["time"] for x in rs),2),flush=True)
if __name__=="__main__":main()
