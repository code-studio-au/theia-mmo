"""Fixed-gear extreme elective build matrix; candidate, not actual solo playability."""
import argparse
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from equipment_sim import ATTRS,generate,PATHS,TANKS,HEALERS
from action_scaling import factor
from damage_rules import DAMAGE_TYPES,rating_for_fraction,Modifier,Penetration
from raid_encounter import simulate,TANK_PATHS,HEAL_PATHS,DAMAGE_PATHS
from warrior_sim import targets
from mage_sim import maxmana

BUILDS=ATTRS+("unspent","balanced","recommended")
EVENTS={"cast":"fire","hazard":"frost","pulse":"poison","enrage":"lightning"}
CLASS_PATHS={
"Warrior":("Bastion","Breaker","Skirmisher"),"Paladin":("Oathguard","Dawnsworn","Lightwarden"),
"Rogue":("Nightblade","Cutthroat","Saboteur"),"Ranger":("Longsight","Beastwarden","Trailkeeper"),
"Mage":("Emberwright","Frostbinder","Arcanist"),"Priest":("Mender","Sanctuary","Penitent"),
"Druid":("Wildheart","Ironhide","Grovekeeper"),"Shaman":("Stormcaller","Stoneward","Spiritweaver"),
"Warlock":("Binder","Hexwright","Ruinweaver"),"Necromancer":("Bonecaller","Plaguewright","Mortuary")}
# Order is STR, AGI, STA, INT, SPI; automatic grants already anchored in target
# level baselines. Keep an explicit conservation ledger without adding them twice.
AUTO={"Warrior":(2,1,1,0,0),"Paladin":(1,0,1,1,1),"Rogue":(1,2,1,0,0),
      "Ranger":(1,2,1,0,0),"Mage":(0,0,1,2,1),"Priest":(0,0,1,1,2),
      "Druid":(1,1,1,1,0),"Shaman":(1,0,1,1,1),"Warlock":(0,0,1,2,1),
      "Necromancer":(0,0,1,2,1)}
PATH_CLASS={p:c for c,paths in CLASS_PATHS.items() for p in paths}
def stat_sweep():
    assert set(PATH_CLASS)==PATHS==TANK_PATHS|HEAL_PATHS|DAMAGE_PATHS
    counts=Counter();risks=[]
    for level,path in product(range(1,81),sorted(PATHS)):
        base=generate(level,path,elective_allocation="balanced")
        hp,_,_,_=targets(level)
        for b in BUILDS:
            g=generate(level,path,elective_allocation=b)
            earned=2*(level-1);spent=sum(dict(g.elective).values());unspent=earned-spent
            assert spent==(0 if b=="unspent" else earned)
            assert all(v>=0 for _,v in g.elective)
            if b in ATTRS:assert dict(g.elective)=={b:earned}
            assert sum(AUTO[PATH_CLASS[path]])*(level-1)+spent+unspent==6*(level-1)
            assert g.items==base.items and g.armour_ratio==base.armour_ratio and g.resistance==base.resistance
            assert hp+g.health_bonus>0 and maxmana(level)+g.mana_bonus>0
            assert factor(g,"physical")>0 and factor(g,"magic")>=0
            # Rank base retains at least 60% in current action adapters; zero
            # spell power is an underpowered build, not zero raw spell damage.
            if factor(g,"magic")==0:risks.append((level,path,b,"zero bonus spell power"))
            counts["rows"]+=1
    return counts,risks

def case(args):
    path,level,allocation,seed,profile=args
    ls={"tank0":"Bastion","priest0":"Mender","mage0_0":"Emberwright","mage0_1":"Cutthroat","mage0_2":"Beastwarden"}
    actor="tank0" if path in TANK_PATHS else "priest0" if path in HEAL_PATHS else "mage0_0"
    ls[actor]=path
    eq={a:dict(allocation="balanced",elective_allocation=allocation if a==actor else "balanced") for a in ls}
    # Fixed level-calibrated enemy armour / resistance, no elective stat changes
    # to defence. Physical player baselines retain legacy role/equipment rule.
    enemy={k:rating_for_fraction(.2,level,k) for k in DAMAGE_TYPES}
    players={a:{k:rating_for_fraction(.10,level,k) for k in DAMAGE_TYPES if k!="physical"} for a in ls}
    row=simulate(level,5,scale=1.25 if profile=="hard" else 1.,mode="full",mechanics="role",seed=seed,lineup=ls,equipment=eq,action_scaling=True,
                 explicit_outcomes=True,rating_rules={"enemy":enemy,"players":players},encounter_damage_types=EVENTS)
    data=row["actor_state"][actor];telemetry=row["role_telemetry"][actor]
    for a,kinds in row["incoming_by_type"].items():
        for k,raw in kinds.items():
            assert row["incoming_prevented"][a].get(k,0.)<=raw*.8+1e-6,(path,level,allocation,a,k)
    assert set(row["typed_raw"])<=DAMAGE_TYPES
    return dict(path=path,level=level,allocation=allocation,seed=seed,profile=profile,clear=row["cleared"],
                deaths=row["deaths"],tank_deaths=row["tank_deaths"],alive=data["alive"],
                dps=data["damage"]/max(.25,row["time"]),healing=data["healing"],min_hp=telemetry["min_health_pct"],
                time=row["time"],mana=data["min_mana_pct"],damage=data["damage"],
                threat_ticks=telemetry["target_ticks"])

def main():
    p=argparse.ArgumentParser();p.add_argument("--workers",type=int,default=4);a=p.parse_args()
    counts,risks=stat_sweep()
    print("fixed-gear stat rows:",counts["rows"],"zero bonus spell-power rows:",len(risks),flush=True)
    jobs=[(path,l,b,seed,"standard") for path,l,b in product(sorted(PATHS),(10,20,40,60,80),BUILDS) for seed in (range(2) if l==80 else range(1))]
    jobs.extend((path,80,b,0,"hard") for path,b in product(sorted(PATHS),BUILDS))
    if a.workers==1:rows=list(map(case,jobs))
    else:
        with ProcessPoolExecutor(max_workers=a.workers) as pool:rows=list(pool.map(case,jobs,chunksize=4))
    print("group rows:",len(rows),"specs:",len({r["path"] for r in rows}),"clears:",sum(r["clear"] for r in rows),"deaths:",sum(r["deaths"] for r in rows),"tank deaths:",sum(r["tank_deaths"] for r in rows))
    for b in BUILDS:
        rs=[r for r in rows if r["allocation"]==b]
        print(b,len(rs),"clears",sum(r["clear"] for r in rs),"deaths",sum(r["deaths"] for r in rs),"focal deaths",sum(not r["alive"] for r in rs),flush=True)
    for profile in ("standard","hard"):
        rs=[r for r in rows if r["profile"]==profile]
        print(profile,len(rs),"clears",sum(r["clear"] for r in rs),"deaths",sum(r["deaths"] for r in rs))
    failed=[(r["path"],r["level"],r["allocation"],r["seed"],r["profile"]) for r in rows if not r["clear"]]
    print("failed cases:",failed)
    index={(r["path"],r["level"],r["seed"],r["allocation"]):r for r in rows if r["profile"]=="standard"}
    ratios=[(r["dps"]/index[r["path"],r["level"],r["seed"],"balanced"]["dps"],r["path"],r["level"],r["allocation"])
            for r in index.values() if r["path"] in DAMAGE_PATHS and index[r["path"],r["level"],r["seed"],"balanced"]["dps"]>0]
    print("focal DPS-to-balanced ratio extrema:",min(ratios),max(ratios))
    for path in ("Bastion","Breaker","Emberwright"):
        for b in ("strength","stamina","intellect","unspent","balanced"):
            r=index[path,80,0,b]
            print(path,b,"DPS",round(r["dps"],2),"min HP%",r["min_hp"],"time",r["time"],"clear",r["clear"])

if __name__=="__main__":main()
