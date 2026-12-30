"""Repeated boss-fixture endurance with persistent actors, cooldowns and stock."""
import argparse,json,statistics,unittest
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from mixed_class_calibration import LINEUPS
from raid_encounter import simulate
from warrior_damage_group import WarriorDamage

PROFILES={
    "chain":dict(mode="full",rest_seconds=0),
    "rest":dict(mode="full",rest_seconds=20),
    "unprepared":dict(mode="none",rest_seconds=20),
    "hard":dict(mode="full",rest_seconds=20,scale=1.25),
    "movement":dict(mode="full",rest_seconds=20,melee_downtime=3,ranged_movement=3),
}
def case(args):
    name,profile,seed=args
    size,lineup=LINEUPS[name]
    r=simulate(80,size,lineup=lineup,mechanics="role",waves=3,potion_stock=3,seed=seed,**PROFILES[profile])
    return dict(name=name,profile=profile,**r)

class Tests(unittest.TestCase):
    def run_group(self,**kwargs):
        size,lineup=LINEUPS["5_warrior"]
        return simulate(80,size,lineup=lineup,mechanics="role",mode="full",potion_stock=3,**kwargs)
    def test_no_reset(self):
        r=self.run_group(waves=3,gear_health=1.2,gear_output=1.2)
        self.assertGreaterEqual(r["waves_completed"],1)
        self.assertGreaterEqual(len(r["wave_results"]),2)
        for a,b in zip(r["wave_results"],r["wave_results"][1:]):
            self.assertEqual(a["end"],b["start"])
            self.assertEqual(a["end_tick"],b["start_tick"])
    def test_rest_and_finite_stock(self):
        r=self.run_group(waves=3,rest_seconds=20)
        self.assertEqual(r["waves_completed"],3)
        for a,b in zip(r["wave_results"],r["wave_results"][1:]):
            self.assertEqual(b["start_tick"]-a["end_tick"],80)
            for actor,old in a["end"].items():
                new=b["start"][actor]
                self.assertTrue(all(new["stock"].get(k,0)<=v for k,v in old["stock"].items()))
                self.assertEqual(old["potion_ready"],new["potion_ready"])
                if old["health"]==0:self.assertEqual(new["health"],0)
        self.assertGreater(r["supplies"]["items_used"].get("food",0)+r["supplies"]["items_used"].get("drink",0),0)
    def test_first_wave_matches_single(self):
        one=self.run_group()
        multi=self.run_group(waves=3)
        self.assertEqual(one["cleared"],multi["wave_results"][0]["cleared"])
        self.assertEqual(one["time"],(multi["wave_results"][0]["end_tick"]+1)/4)
        for a,row in one["actor_state"].items():
            self.assertAlmostEqual(row["health_pct"],100*multi["wave_results"][0]["end"][a]["health"]/(multi["wave_results"][0]["start"][a]["health"]),places=2)
    def test_warrior_ledgers(self):
        w=WarriorDamage(80,"Breaker","a")
        w.gain(120);self.assertEqual(w.momentum,100)
        self.assertTrue(w.use(0,"Slash",20,4));self.assertFalse(w.use(1,"Slash",20,4))
        w.rest(4);self.assertEqual(w.momentum,75)
        w.die();w.check();self.assertEqual(w.momentum,0)
    def test_invalid_wave_profile(self):
        with self.assertRaises(ValueError):self.run_group(waves=0)
        with self.assertRaises(ValueError):self.run_group(rest_seconds=-1)
    def test_repeatable(self):
        self.assertEqual(self.run_group(waves=2,rest_seconds=20),self.run_group(waves=2,rest_seconds=20))

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--output",default="expedition_results.json");ap.add_argument("--workers",type=int,default=4);args=ap.parse_args()
    cases=list(product([k for k,(size,_) in LINEUPS.items() if size<=10],PROFILES,range(2)))
    if args.workers==1:rows=list(map(case,cases))
    else:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:rows=list(pool.map(case,cases))
    with open(args.output,"w") as f:json.dump(rows,f,indent=2,sort_keys=True)
    for p in PROFILES:
        rs=[r for r in rows if r["profile"]==p]
        print(p,len(rs),"expeditions",sum(r["cleared"] for r in rs),"complete",sum(r["clean_clear"] for r in rs),"clean",sum(r["waves_completed"] for r in rs),"waves",sum(r["deaths"] for r in rs),"deaths")
if __name__=="__main__":main()
