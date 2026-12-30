"""Factorial role equipment comparisons; equal budget unless marked mixed-quality."""
import argparse,json,statistics,unittest
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from raid_encounter import simulate,TANK_PATHS,HEAL_PATHS,DAMAGE_PATHS
from mixed_class_calibration import build
from dungeon_calibration import ROUTE,SELECTIVE
from equipment_sim import generate

TANK_BUILDS=("balanced","guard","durability","offense")
HEAL_BUILDS=("balanced","sustain","endurance","offense")
DPS_BUILDS=("balanced","offense","durability","hybrid","sustain")
PARTY_DPS=("Emberwright","Cutthroat","Beastwarden")
HYBRIDS={"Dawnsworn","Stoneward","Wildheart","Penitent","Stormcaller","Mortuary"}
def role_case(args):
    tank,healer,tb,hb,profile,seed=args
    ls=build(5,[tank],[healer],PARTY_DPS)
    eq={a:dict(allocation=tb if a=="tank0" else hb if a=="priest0" else "balanced") for a in ls}
    opts=dict(scale=1.25) if profile=="hard" else dict(route=ROUTE,rest_plan=SELECTIVE,potion_stock=3) if profile=="dungeon" else {}
    if profile=="mixed_quality":eq["tank0"]["quality"]="worn";eq["priest0"]["quality"]="fine"
    r=simulate(80,5,lineup=ls,mechanics="role",mode="full",seed=seed,equipment=eq,**opts)
    t=r["role_telemetry"]["tank0"];h=r["actor_state"]["priest0"]
    return dict(tank=tank,healer=healer,tb=tb,hb=hb,profile=profile,seed=seed,
                cleared=r["cleared"],clean=r["clean_clear"],deaths=r["deaths"],tank_deaths=r["tank_deaths"],
                time=r["time"],tank_aggro_pct=r["tank_aggro_pct"],tank_min_hp=t["min_health_pct"],
                tank_prevention=t["prevention"],tank_incoming=t["incoming"],tank_taken=t["taken"],
                healer_mana=h["mana_pct"],healer_low=h["low_mana_seconds"],healing=h["healing"],
                healer_absorbed=h["absorbed"],waves=r["waves_completed"])
def damage_case(args):
    path,allocation,profile,seed=args
    ls=build(5,["Bastion"],["Mender"],[path,"Emberwright","Beastwarden"])
    actor="mage0_0"
    eq={a:dict(allocation=allocation if a==actor else "balanced") for a in ls}
    opts=dict(melee_downtime=3.,ranged_movement=3.) if profile=="movement" else dict(scale=1.25) if profile=="hard" else {}
    r=simulate(80,5,lineup=ls,mechanics="role",mode="full",seed=seed,equipment=eq,**opts)
    a=r["actor_state"][actor];t=r["role_telemetry"][actor]
    return dict(path=path,allocation=allocation,profile=profile,seed=seed,cleared=r["cleared"],clean=r["clean_clear"],deaths=r["deaths"],
                time=r["time"],dps=a["damage"]/max(.25,r["time"]),damage=a["damage"],healing=a["healing"],absorbed=a["absorbed"],
                mana=a["mana_pct"],alive=a["alive"],target_ticks=t["target_ticks"],min_hp=t["min_health_pct"],companion=a["companion_damage"])
def cases():
    pairs=product(sorted(TANK_PATHS),sorted(HEAL_PATHS))
    for t,h in pairs:
        for tb,hb,p,seed in product(TANK_BUILDS,HEAL_BUILDS,("standard","hard"),range(2)):
            yield t,h,tb,hb,p,seed
        # Compare candidate recovery and mixed grades on a smaller paired sample.
        for tb,hb,p,seed in product(("balanced","guard"),("balanced","sustain"),("dungeon","mixed_quality"),range(2)):
            yield t,h,tb,hb,p,seed
def damage_cases():
    for p in sorted(DAMAGE_PATHS):
        for b,profile,seed in product(DPS_BUILDS if p in HYBRIDS else ("balanced","offense","durability"),("standard","hard","movement"),range(2)):
            yield p,b,profile,seed
class Tests(unittest.TestCase):
    def test_candidate_budgets(self):
        for p,b in product(TANK_PATHS|HEAL_PATHS|DAMAGE_PATHS,("guard","sustain","hybrid")):
            g=generate(80,p,allocation=b)
            self.assertEqual(sum(i.budget for i in g.items),172)
            self.assertTrue(all(sum(v for _,v in i.attributes)+i.precision+i.critical+i.resistance==i.budget for i in g.items))
    def test_tank_telemetry(self):
        r=role_case(("Bastion","Mender","guard","sustain","standard",0))
        self.assertTrue(r["cleared"]);self.assertGreater(r["tank_prevention"],0)
        self.assertLessEqual(r["tank_taken"],r["tank_incoming"]);self.assertLessEqual(r["tank_min_hp"],100)
    def test_independent_damage_case(self):
        a=damage_case(("Breaker","balanced","standard",0));b=damage_case(("Breaker","offense","standard",0))
        self.assertEqual(a["path"],b["path"]);self.assertGreater(a["dps"],0)
    def test_mixed_quality(self):
        r=role_case(("Ironhide","Grovekeeper","guard","sustain","mixed_quality",0))
        self.assertGreater(r["healing"],0)
    def test_full_role_coverage(self):
        self.assertEqual({r[0] for r in cases()},TANK_PATHS)
        self.assertEqual({r[1] for r in cases()},HEAL_PATHS)
        self.assertEqual({r[0] for r in damage_cases()},DAMAGE_PATHS)
def summary(rows,keys):
    groups=defaultdict(list)
    for r in rows:groups[tuple(r[k] for k in keys)].append(r)
    for k,v in sorted(groups.items()):
        print(*k,len(v),"clears",sum(x["cleared"] for x in v),"clean",sum(x["clean"] for x in v),"deaths",sum(x["deaths"] for x in v),"time",round(statistics.median(x["time"] for x in v),2),flush=True)
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--output",default="role_gear_results.json");ap.add_argument("--workers",type=int,default=4);a=ap.parse_args()
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        roles=list(pool.map(role_case,cases(),chunksize=4));damage=list(pool.map(damage_case,damage_cases(),chunksize=4))
    with open(a.output,"w") as f:json.dump(dict(roles=roles,damage=damage),f,indent=2,sort_keys=True)
    summary(roles,("profile","tb","hb"));summary(damage,("profile","allocation"))
if __name__=="__main__":main()
