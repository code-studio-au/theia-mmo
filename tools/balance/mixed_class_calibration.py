"""Mixed class composition/gear sensitivity harness; first pass, not runtime balance."""
from concurrent.futures import ProcessPoolExecutor
from collections import Counter,defaultdict
from itertools import product
import argparse,json,statistics,unittest
from raid_encounter import simulate,roster,TANK_PATHS,HEAL_PATHS,DAMAGE_PATHS

def lineup(size,tanks,healers,damage):
    _,ts,hs,ds=roster(size)
    if (len(tanks),len(healers),len(damage))!=(len(ts),len(hs),len(ds)):raise ValueError("incorrect roster length")
    return dict(zip(ts+hs+ds,tanks+healers+damage))
def cycle(seq,count):return [seq[i%len(seq)] for i in range(count)]
def build(size,tanks,heals,dps):
    _,ts,hs,ds=roster(size)
    return lineup(size,cycle(tanks,len(ts)),cycle(heals,len(hs)),cycle(dps,len(ds)))

# Five-player roles; ten/twenty-player tank swaps, class diversity and duplicates.
# Forty is a stress size, not a final raid-size design lock.
LINEUPS={
"5_baseline":(5,build(5,["Bastion"],["Mender"],["Emberwright","Frostbinder","Arcanist"])),
"5_melee":(5,build(5,["Oathguard"],["Grovekeeper"],["Wildheart","Cutthroat","Stoneward"])),
"5_warrior":(5,build(5,["Bastion"],["Mender"],["Breaker","Skirmisher","Emberwright"])),
"5_summons":(5,build(5,["Ironhide"],["Spiritweaver"],["Binder","Bonecaller","Beastwarden"])),
"5_caster":(5,build(5,["Bastion"],["Lightwarden"],["Hexwright","Plaguewright","Ruinweaver"])),
"5_control":(5,build(5,["Ironhide"],["Sanctuary"],["Nightblade","Saboteur","Trailkeeper"])),
"10_baseline":(10,build(10,["Bastion"],["Mender","Sanctuary"],["Emberwright","Frostbinder","Arcanist"])),
"10_mixed":(10,build(10,["Ironhide","Oathguard"],["Grovekeeper","Spiritweaver"],["Wildheart","Cutthroat","Binder","Bonecaller","Beastwarden","Stormcaller"])),
"10_ranged":(10,build(10,["Bastion","Oathguard"],["Lightwarden","Sanctuary"],["Longsight","Mortuary","Penitent","Dawnsworn","Ruinweaver","Frostbinder"])),
"10_duplicates":(10,build(10,["Ironhide"],["Grovekeeper"],["Binder","Binder","Bonecaller","Bonecaller","Beastwarden","Beastwarden"])),
"20_mixed":(20,build(20,["Bastion","Ironhide"],["Mender","Lightwarden","Grovekeeper","Spiritweaver"],["Wildheart","Stormcaller","Cutthroat","Hexwright","Bonecaller","Longsight","Dawnsworn","Penitent","Arcanist","Ruinweaver","Plaguewright","Stoneward","Saboteur","Mortuary"])),
"20_duplicates":(20,build(20,["Oathguard"],["Sanctuary","Grovekeeper"],["Nightblade","Trailkeeper","Hexwright","Hexwright","Bonecaller","Binder","Frostbinder"])),
"40_stress":(40,build(40,["Bastion","Ironhide"],["Mender","Sanctuary","Lightwarden","Grovekeeper","Spiritweaver"],["Emberwright","Cutthroat","Longsight","Binder","Bonecaller","Stormcaller","Wildheart","Dawnsworn","Penitent","Mortuary","Hexwright","Beastwarden","Stoneward"]))
}
PROFILES={
"prepared":dict(mode="full"),
"unprepared":dict(mode="none"),
"hard":dict(mode="full",scale=1.25),
"movement":dict(mode="full",melee_downtime=3.,ranged_movement=3.),
"undergear":dict(mode="full",gear_health=.90,gear_output=.90),
"overgear":dict(mode="full",gear_health=1.10,gear_output=1.10),
"uncoordinated":dict(mode="full",coordinated=False,placement="stack"),
"uncoordinated_spread":dict(mode="full",coordinated=False,placement="spread"),
"stacked_coordinated":dict(mode="full",placement="stack"),
}
def case(name,level,profile,seed):
    size,ls=LINEUPS[name];r=simulate(level,size,mechanics="role",seed=seed,lineup=ls,**PROFILES[profile])
    _,ts,hs,ds=roster(size)
    row={k:r[k] for k in ("cleared","clean_clear","time","deaths","tank_deaths","boss_remaining_pct","swaps","tank_aggro_pct","hazard_hits","hazard_avoids","healing","absorbed","supplies","actor_state")}
    row.update(name=name,level=level,profile=profile,seed=seed,size=size,
               healers_low_mana=sum(r["actor_state"][a]["low_mana_seconds"] for a in hs),
               tank_actors=ts,healer_actors=hs,damage_actors=ds)
    return row
def do_case(x):return case(*x)
def scenarios():
    # Standard level 80 matrix; level 20 and 40 progression for the smaller fixtures.
    for name in LINEUPS:
        for profile,seed in product(PROFILES,range(2)):
            yield name,80,profile,seed
    for name,(size,_) in LINEUPS.items():
        if size<=10:
            for level,seed in product((20,40),range(2)):
                yield name,level,"prepared",seed
def summary(rows):
    groups=defaultdict(list)
    for r in rows:groups[r["level"],r["size"],r["profile"]].append(r)
    for key,rs in sorted(groups.items()):
        print(*key,"clears",sum(r["cleared"] for r in rs),"/",len(rs),"clean",sum(r["clean_clear"] for r in rs),"deaths",sum(r["deaths"] for r in rs),"median time",round(statistics.median(r["time"] for r in rs),2),"healer low mana seconds",round(statistics.median(r["healers_low_mana"] for r in rs),2))
    for name,(size,_) in LINEUPS.items():
        rs=[r for r in rows if r["name"]==name and r["level"]==80 and r["profile"]=="prepared"]
        if rs:print(name,"prepared",sum(r["cleared"] for r in rs),"/",len(rs),"deaths",sum(r["deaths"] for r in rs),"swaps",[r["swaps"] for r in rs])
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--output",default="mixed_class_results.json");ap.add_argument("--workers",type=int,default=4);args=ap.parse_args()
    cases=list(scenarios())
    if args.workers==1:rows=[do_case(c) for c in cases]
    else:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:rows=list(pool.map(do_case,cases))
    with open(args.output,"w") as f:json.dump(rows,f,indent=2,sort_keys=True)
    summary(rows)

class Tests(unittest.TestCase):
    def test_every_integrated_path_covered(self):
        paths={p for _,ls in LINEUPS.values() for p in ls.values()}
        self.assertEqual(paths,TANK_PATHS|HEAL_PATHS|DAMAGE_PATHS)
    def test_mixed_and_duplicate_states(self):
        r=case("10_duplicates",80,"prepared",0)
        self.assertEqual(len(r["actor_state"]),10)
        binders=[a for a in r["actor_state"].values() if a["path"]=="Binder"]
        self.assertEqual(len(binders),2)
        for a in binders:self.assertGreater(a["companion_damage"],0)
        self.assertNotEqual(binders[0]["actions"],{})
        self.assertTrue(all(0<=a["mana_pct"]<=100 for a in binders))
        self.assertIsNot(binders[0]["actions"],binders[1]["actions"])
    def test_repeatable(self):
        self.assertEqual(case("5_summons",40,"prepared",0),case("5_summons",40,"prepared",0))
    def test_invalid_role_and_slot(self):
        size,ls=LINEUPS["5_baseline"];invalid=dict(ls,tank0="Binder")
        with self.assertRaises(ValueError):simulate(80,size,lineup=invalid)
        invalid=dict(ls);invalid.pop("tank0")
        with self.assertRaises(ValueError):simulate(80,size,lineup=invalid)
        with self.assertRaises(ValueError):simulate(80,size,lineup=ls,rogue_path="Cutthroat")
    def test_mixed_healers_and_tanks(self):
        r=case("10_mixed",80,"prepared",0)
        self.assertEqual(len(r["actor_state"]),10)
        self.assertTrue(all(r["actor_state"][a]["healing"]>0 for a in r["healer_actors"]))
        self.assertGreater(r["swaps"],0)
    def test_gear_proxy(self):
        lo=case("5_baseline",80,"undergear",0);hi=case("5_baseline",80,"overgear",0)
        self.assertLess(hi["time"],lo["time"])
        self.assertGreaterEqual(lo["deaths"],hi["deaths"])
if __name__=="__main__":main()
