"""Reproducible mixed-roster typed damage sensitivity matrix (offline only)."""
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
from itertools import product
from mixed_class_calibration import LINEUPS
from raid_encounter import simulate
from typed_resistance import DAMAGE_TYPES
import argparse

TYPES={k for k in DAMAGE_TYPES if k!="physical"}
EVENTS={"cast":"fire","hazard":"frost","pulse":"poison","enrage":"lightning"}
UNIFORM={"enemy_armour":.2,"enemy_resistances":dict.fromkeys(TYPES,.2)}
PROFILE={"fire":.25,"frost":.1,"poison":.15,"lightning":.2,"nature":.05,"arcane":.18,"radiant":.12,"necrotic":.22,"psychic":.08,"shadow":.16}
# Fixture schools are explicitly supplied, not canonical monster ability types.
def case(args):
    name,level,seed=args
    size,lineup=LINEUPS[name]
    common=dict(level=level,size=size,mode="full",mechanics="role",lineup=lineup,seed=seed)
    legacy=simulate(**common)
    uniform=simulate(**common,**UNIFORM)
    keys=("cleared","deaths","time","actor_damage")
    equivalent=all(legacy[k]==uniform[k] for k in keys)
    profiles={a:dict(PROFILE) for a in lineup}
    typed=simulate(**common,enemy_armour=.35,
                   enemy_resistances=PROFILE,
                   player_resistances=profiles,encounter_damage_types=EVENTS)
    for k,raw in typed["typed_raw"].items():
        if k not in DAMAGE_TYPES:raise AssertionError((name,level,seed,k,"unknown outgoing school"))
    for a,kinds in typed["incoming_by_type"].items():
        for k,raw in kinds.items():
            if typed["incoming_prevented"][a][k]>raw*.8+1e-6:
                raise AssertionError((name,level,seed,a,k,"ordinary damage cap"))
            if k in TYPES and abs(typed["incoming_resisted"][a][k]-raw*profiles[a][k])>1e-6:
                raise AssertionError((name,level,seed,a,k,"resistance isolation"))
    return name,level,seed,equivalent,legacy["cleared"],typed["cleared"],legacy["deaths"],typed["deaths"],typed["typed_raw"]

def main():
    p=argparse.ArgumentParser();p.add_argument("--workers",type=int,default=4);opts=p.parse_args()
    jobs=[(name,l,seed) for name,(size,_) in LINEUPS.items()
          for l,seed in product((20,40,80) if size<=10 else (80,),range(2))]
    if opts.workers==1:rows=list(map(case,jobs))
    else:
        with ProcessPoolExecutor(max_workers=opts.workers) as pool:rows=list(pool.map(case,jobs))
    raw=Counter()
    for row in rows:raw.update(row[-1])
    missed=[r[:3] for r in rows if not r[3]]
    print("roster cases:",len(rows),"simulated encounters:",len(rows)*3)
    print("uniform equivalent:",len(rows)-len(missed),"/",len(rows),"mismatches:",missed)
    print("legacy/typed clears:",sum(r[4] for r in rows),sum(r[5] for r in rows))
    print("legacy/typed deaths:",sum(r[6] for r in rows),sum(r[7] for r in rows))
    print("pre-overkill typed raw shares:",{k:round(100*v/sum(raw.values()),2) for k,v in sorted(raw.items())})
    if missed:raise SystemExit("baseline difference")
    if set(raw)!=DAMAGE_TYPES:raise SystemExit("missing or unknown damage school in matrix")

if __name__=="__main__":main()
