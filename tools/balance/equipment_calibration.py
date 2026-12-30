"""Explicit gear/loadout sensitivity across progression and group encounters."""
import argparse,json,statistics,unittest
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from equipment_sim import generate,physical_reduction,PATHS,QUALITIES,BUILDS,SLOTS,TANKS,HEALERS
from mixed_class_calibration import LINEUPS
from dungeon_calibration import ROUTE,SELECTIVE
from raid_encounter import simulate,TANK_PATHS,HEAL_PATHS,DAMAGE_PATHS
PROFILES=("standard","worn","fine","exceptional","stale","role_focused","offense_all","durable_all")
def specs(lineup,profile,level):
    if profile in QUALITIES:return {a:dict(quality=profile) for a in lineup}
    if profile=="stale":return {a:dict(item_level=max(1,level-10)) for a in lineup}
    if profile=="role_focused":return {a:dict(allocation="durability" if p in TANKS else "endurance" if p in HEALERS else "offense") for a,p in lineup.items()}
    return {a:dict(allocation="offense" if profile=="offense_all" else "durability") for a in lineup}
def case(args):
    name,level,profile,seed,route=args
    size,ls=LINEUPS[name]
    opts=dict(route=ROUTE,rest_plan=SELECTIVE,potion_stock=3) if route else {}
    r=simulate(level,size,lineup=ls,mechanics="role",mode="full",seed=seed,equipment=specs(ls,profile,level),**opts)
    return dict(name=name,profile=profile,dungeon=route,**r)
class Tests(unittest.TestCase):
    def test_all_paths_and_progression(self):
        self.assertEqual(PATHS,TANK_PATHS|HEAL_PATHS|DAMAGE_PATHS)
        for l in range(1,81):
            for p in PATHS:
                g=generate(l,p)
                self.assertEqual((g.damage_factor,g.heal_factor,g.armour_ratio,g.health_bonus,g.mana_bonus,g.regen_delta,g.resistance),(1,1,1,0,0,0,0))
    def test_budget_and_bounds(self):
        for l,p,q,b in product((1,10,40,80),PATHS,QUALITIES,BUILDS):
            g=generate(l,p,q,b)
            self.assertEqual({i.slot for i in g.items},set(SLOTS))
            self.assertEqual(sum(i.budget for i in g.items),round((12+2*l)*QUALITIES[q]))
            self.assertEqual(sum(v for _,v in g.elective),2*(l-1))
            for i in g.items:self.assertEqual(sum(v for _,v in i.attributes)+i.precision+i.critical+i.resistance,i.budget)
            self.assertTrue(0<=g.resistance<=.25 and -.005<=g.regen_delta<=.015 and g.damage_factor>0)
    def test_worn_and_fine(self):
        for p in PATHS:
            lo=generate(80,p,"worn");hi=generate(80,p,"fine")
            self.assertLess(lo.weapon_dps,hi.weapon_dps);self.assertLess(lo.armour_ratio,hi.armour_ratio)
            self.assertLess(lo.damage_factor,hi.damage_factor)
    def test_role_and_rating_tradeoffs(self):
        base=generate(80,"Bastion");tank=generate(80,"Bastion",allocation="durability")
        self.assertGreater(tank.health_bonus,base.health_bonus);self.assertLess(tank.damage_factor,base.damage_factor)
        self.assertGreater(tank.resistance,0)
        self.assertEqual(physical_reduction(.3,1),.3);self.assertLess(physical_reduction(.3,.7),.3)
        self.assertGreater(physical_reduction(.3,1.6),.3)
    def test_legacy_standard_matches(self):
        n,ls=LINEUPS["5_summons"];opts=dict(level=80,size=n,lineup=ls,mechanics="role",mode="full")
        a=simulate(**opts);b=simulate(**opts,equipment=specs(ls,"standard",80))
        self.assertEqual({k:v for k,v in a.items() if k!="equipment"},{k:v for k,v in b.items() if k!="equipment"})
    def test_group_and_dungeon(self):
        r=case(("5_baseline",80,"fine",0,True));self.assertTrue(r["cleared"])
        self.assertEqual(len(r["equipment"]),5)
        self.assertEqual(len(r["wave_results"]),8)
    def test_invalid(self):
        for kw in (dict(level=0,path="Bastion"),dict(level=10,path="Bastion",item_level=11),dict(level=20,path="unknown")):
            with self.assertRaises(ValueError):generate(**kw)
        n,ls=LINEUPS["5_baseline"]
        with self.assertRaises(ValueError):simulate(80,n,lineup=ls,equipment={},mechanics="role")
def progression_check():
    count=0
    for l,p,q,b in product(range(1,81),PATHS,QUALITIES,BUILDS):
        g=generate(l,p,q,b)
        assert sum(i.budget for i in g.items)==round((12+2*l)*QUALITIES[q])
        assert sum(v for _,v in g.elective)==2*(l-1)
        assert all(sum(v for _,v in i.attributes)+i.precision+i.critical+i.resistance==i.budget for i in g.items)
        count+=1
    return count

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--output",default="equipment_results.json");ap.add_argument("--workers",type=int,default=4);args=ap.parse_args()
    print("stat builds validated:",progression_check(),flush=True)
    cases=list(product(LINEUPS,(80,),PROFILES,range(2),(False,)))
    cases+=list(product([k for k,(n,_) in LINEUPS.items() if n==5],(20,40),("standard","worn","fine"),range(2),(False,)))
    cases+=list(product([k for k,(n,_) in LINEUPS.items() if n==5],(80,),("standard","worn","fine","role_focused","offense_all","durable_all"),range(2),(True,)))
    if args.workers==1:rows=list(map(case,cases))
    else:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:rows=list(pool.map(case,cases))
    with open(args.output,"w") as f:json.dump(rows,f,indent=2,sort_keys=True)
    for dungeon,level in product((False,True),(20,40,80)):
        for profile in PROFILES:
            rs=[r for r in rows if r["dungeon"]==dungeon and r["level"]==level and r["profile"]==profile]
            if rs:print("dungeon" if dungeon else "boss",level,profile,len(rs),sum(r["cleared"] for r in rs),"complete",sum(r["clean_clear"] for r in rs),"clean",sum(r["deaths"] for r in rs),"deaths",round(statistics.median(r["time"] for r in rs),2),"median time",flush=True)
if __name__=="__main__":main()
