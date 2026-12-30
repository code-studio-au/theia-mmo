"""Candidate per-action gear scaling and Warrior main-hand timing sensitivity."""
import argparse,json,statistics,unittest
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from equipment_sim import generate
from action_scaling import factor,warrior_stats
from raid_encounter import simulate
from mixed_class_calibration import LINEUPS
from equipment_calibration import specs
from dungeon_calibration import ROUTE,SELECTIVE
from paladin_sim import Paladin
from shaman_sim import Shaman
from druid_sim import Druid
from warrior_damage_group import WarriorDamage
PROFILES=("standard","worn","fine","role_focused","offense_all","durable_all")
def case(args):
    name,level,profile,seed,dungeon,action=args
    size,ls=LINEUPS[name]
    opts=dict(route=ROUTE,rest_plan=SELECTIVE,potion_stock=3) if dungeon else {}
    r=simulate(level,size,lineup=ls,mechanics="role",mode="full",seed=seed,equipment=specs(ls,profile,level),action_scaling=action,**opts)
    return dict(name=name,profile=profile,dungeon=dungeon,**r)
def speed_case(args):
    speed,seed=args
    size,ls=LINEUPS["5_warrior"];eq={a:dict(weapon_speed=speed) if p in ("Breaker","Skirmisher") else {} for a,p in ls.items()}
    r=simulate(80,size,lineup=ls,mechanics="role",mode="full",seed=seed,equipment=eq,action_scaling=True)
    return dict(speed=speed,seed=seed,cleared=r["cleared"],clean=r["clean_clear"],time=r["time"],paths={v["path"]:dict(dps=v["damage"]/r["time"],uses=v["actions"]) for v in r["actor_state"].values() if v["path"] in ("Breaker","Skirmisher")})
class Tests(unittest.TestCase):
    def test_standard_baseline(self):
        for name in LINEUPS:
            a=case((name,80,"standard",0,False,False));b=case((name,80,"standard",0,False,True))
            for k in ("actor_state","time","cleared","deaths","role_telemetry"):self.assertEqual(a[k],b[k],name)
    def test_hybrid_components(self):
        g=generate(80,"Dawnsworn",allocation="hybrid")
        self.assertNotEqual(factor(g,"physical"),factor(g,"healing"))
        p=Paladin(80,"Dawnsworn","a",0);base=p.amount("Oathstrike");heal=p.amount("Mending Touch");p.action_gear=g
        self.assertNotEqual(p.amount("Oathstrike")/base,p.amount("Mending Touch")/heal)
        s=Shaman(80,"Stoneward","a",0);s.action_gear=generate(80,"Stoneward",allocation="hybrid")
        self.assertNotEqual(factor(s.action_gear,"magic"),factor(s.action_gear,"physical"))
    def test_weapon_speed_same_dps(self):
        a=generate(80,"Breaker",weapon_speed=1.5);b=generate(80,"Breaker",weapon_speed=3.5)
        self.assertEqual(a.weapon_dps,b.weapon_dps)
        self.assertEqual(a.attack_power,b.attack_power)
        self.assertGreater(b.items[5].weapon_max,a.items[5].weapon_max)
        w=WarriorDamage(80,"Breaker","a");w.action_gear=a;n=w.damage_amount("Slash");w.action_gear=b
        self.assertEqual(n,w.damage_amount("Slash"))
    def test_speed_changes_rotation(self):
        a=speed_case((1.5,0));b=speed_case((3.5,0))
        self.assertNotEqual(a["paths"],b["paths"])
    def test_dungeon_anchor(self):
        a=case(("5_warrior",80,"standard",0,True,False));b=case(("5_warrior",80,"standard",0,True,True))
        self.assertEqual(a["wave_results"],b["wave_results"])
    def test_invalid_speed(self):
        with self.assertRaises(ValueError):generate(80,"Mender",weapon_speed=3)
        with self.assertRaises(ValueError):generate(80,"Breaker",weapon_speed=0)
        with self.assertRaises(ValueError):simulate(80,5,action_scaling=True)
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--output",default="action_results.json");ap.add_argument("--workers",type=int,default=4);a=ap.parse_args()
    cases=list(product(LINEUPS,(80,),PROFILES,range(2),(False,),(True,)))
    cases+=list(product([k for k,(n,_) in LINEUPS.items() if n==5],(20,40),("standard","worn","fine"),range(2),(False,),(True,)))
    cases+=list(product([k for k,(n,_) in LINEUPS.items() if n==5],(80,),PROFILES,range(2),(True,),(True,)))
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        rows=list(pool.map(case,cases,chunksize=4));speeds=list(pool.map(speed_case,product((1.5,2.,2.5,3.,3.5),range(2))))
    with open(a.output,"w") as f:json.dump(dict(group=rows,speeds=speeds),f,indent=2,sort_keys=True)
    for dungeon,level,profile in product((False,True),(20,40,80),PROFILES):
        rs=[x for x in rows if x["dungeon"]==dungeon and x["level"]==level and x["profile"]==profile]
        if rs:print(dungeon,level,profile,len(rs),sum(x["cleared"] for x in rs),sum(x["clean_clear"] for x in rs),round(statistics.median(x["time"] for x in rs),2),flush=True)
    for s in speeds:print("speed",s["speed"],s["seed"],s["cleared"],{k:round(v["dps"],2) for k,v in s["paths"].items()},flush=True)
if __name__=="__main__":main()
