"""Provisional Mage resource/rotation sensitivity. No engine changes."""
import csv,itertools,statistics,argparse
from mage_sim import simulate,PATHS,ALLOCATIONS
CANDIDATES={
    "baseline":{},
    "cost85":{"cost_factor":.85},
    "regen15":{"regen":.015},
    "filler":{"filler_threshold":.4,"filler_cost_factor":.75},
    "combined":{"cost_factor":.85,"regen":.015,"filler_threshold":.4,"filler_cost_factor":.75},
    "combined_stronger":{"cost_factor":.75,"regen":.018,"filler_threshold":.45,"filler_cost_factor":.65},
}
def run(cfg):
    for p,a,t in itertools.product(PATHS,ALLOCATIONS,itertools.product((0,1),repeat=4)):
        yield simulate(80,p,a,"melee",t,pulls=3,tuning=cfg)
def main():
    for name,cfg in CANDIDATES.items():
        rows=list(run(cfg))
        print(name, sum(r["kills"]==3 for r in rows),len(rows),[(p, sum(r["kills"]==3 for r in rows if r["path"]==p)) for p in PATHS],[(a, sum(r["kills"]==3 for r in rows if r["allocation"]==a)) for a in ALLOCATIONS],flush=True)
        print([(p,simulate(80,p,"mixed",tuning=cfg)["first_ttk"],simulate(80,p,"mixed",pulls=3,tuning=cfg)["mana_end_pct"]) for p in PATHS],flush=True)
if __name__=="__main__":main()
