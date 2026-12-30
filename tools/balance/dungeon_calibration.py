"""Five-player mixed dungeon route endurance fixture; not a live dungeon."""
import argparse,json,statistics,unittest
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from mixed_class_calibration import LINEUPS
from raid_encounter import simulate

ROUTE=("pack","elite","pack","miniboss","pack","elite","pack","boss")
SELECTIVE=(0,0,20,20,0,0,20)
PARTIES={k:l for k,(size,l) in LINEUPS.items() if size==5}
PROFILES={
    "chain":dict(mode="full",rest_seconds=0),
    "short_rest":dict(mode="full",rest_seconds=10),
    "full_rest":dict(mode="full",rest_seconds=20),
    "selective":dict(mode="full",rest_plan=SELECTIVE),
    "unprepared":dict(mode="none",rest_seconds=20),
    "hard":dict(mode="full",rest_seconds=20,scale=1.25),
    "movement":dict(mode="full",rest_seconds=20,melee_downtime=3,ranged_movement=3),
    "undergear":dict(mode="full",rest_seconds=20,gear_health=.90,gear_output=.90),
}

def case(args):
    name,level,profile,seed=args
    r=simulate(level,5,mechanics="role",lineup=PARTIES[name],route=ROUTE,potion_stock=3,seed=seed,**PROFILES[profile])
    return dict(name=name,profile=profile,**r)

class Tests(unittest.TestCase):
    def sim(self,**kwargs):
        return simulate(80,5,lineup=PARTIES["5_warrior"],mode="full",mechanics="role",route=ROUTE,potion_stock=3,**kwargs)
    def test_route_order_and_distinct_enemies(self):
        r=self.sim(rest_seconds=20)
        self.assertTrue(r["cleared"])
        self.assertEqual([w["kind"] for w in r["wave_results"]],list(ROUTE))
        self.assertEqual([w["enemies"] for w in r["wave_results"]],[4,3,4,3,4,3,4,3])
        self.assertTrue(all(w["enemies"]==w["enemies_defeated"] for w in r["wave_results"]))
    def test_no_reset(self):
        r=self.sim()
        self.assertGreaterEqual(len(r["wave_results"]),2)
        for old,new in zip(r["wave_results"],r["wave_results"][1:]):
            self.assertEqual(old["end"],new["start"])
    def test_selective_gaps_and_no_refills(self):
        r=self.sim(rest_plan=SELECTIVE)
        self.assertTrue(r["cleared"])
        for i,(old,new) in enumerate(zip(r["wave_results"],r["wave_results"][1:])):
            self.assertEqual(new["start_tick"]-old["end_tick"],SELECTIVE[i]*4)
            for a,v in old["end"].items():
                n=new["start"][a]
                self.assertTrue(all(n["stock"].get(k,0)<=count for k,count in v["stock"].items()))
                if v["health"]<=0:self.assertEqual(n["health"],0)
    def test_boss_not_required_to_clear_pack(self):
        r=self.sim(rest_seconds=10)
        self.assertEqual(r["wave_results"][0]["enemies_defeated"],4)
        self.assertEqual(r["wave_results"][0]["remaining_pct"],0)
        self.assertEqual(r["wave_results"][1]["enemies"],3)
    def test_invalid_route(self):
        for args in (dict(route=("pack","unknown")),dict(route=("pack","boss"),rest_plan=(1,2)),dict(route=("pack","boss"),rest_plan=(-1,)),dict(route=("pack","boss"),waves=3)):
            with self.assertRaises(ValueError):simulate(80,5,mechanics="role",**args)
    def test_reproducible(self):
        self.assertEqual(self.sim(rest_plan=SELECTIVE),self.sim(rest_plan=SELECTIVE))

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--output",default="dungeon_results.json");ap.add_argument("--workers",type=int,default=4);args=ap.parse_args()
    cases=list(product(PARTIES,(80,),PROFILES,range(2)))+list(product(PARTIES,(20,40),("full_rest",),range(2)))
    if args.workers==1:rows=list(map(case,cases))
    else:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:rows=list(pool.map(case,cases))
    with open(args.output,"w") as f:json.dump(rows,f,indent=2,sort_keys=True)
    for level in (20,40,80):
        for profile in PROFILES:
            rs=[r for r in rows if r["profile"]==profile and r["level"]==level]
            if not rs:continue
            print(level,profile,len(rs),"routes",sum(r["cleared"] for r in rs),"complete",sum(r["clean_clear"] for r in rs),"clean",sum(r["waves_completed"] for r in rs),"stages",sum(r["deaths"] for r in rs),"deaths",round(statistics.median(r["time"] for r in rs),1),"median seconds",flush=True)
if __name__=="__main__":main()
