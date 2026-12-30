"""Five independent solo PvE stress families across every specialisation."""
import argparse,json,unittest
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from solo_progression_calibration import ADAPTERS,adapter_case,mage,warrior,TALENTS,MILESTONES
from extreme_build_calibration import PATH_CLASS,BUILDS
from equipment_sim import generate
from solo_stress_rules import Stress,SCHOOLS

TYPES=("physical",)+SCHOOLS
PROFILES=("control","chain","rest10","worn","outdated","fine","lower3","higher3",
          "pack2","pack3","mixed")+tuple(f"{school}:{match}" for school,match in product(TYPES,("matched","wrong")))
FAMILY={p:("control" if p=="control" else "endurance" if p in ("chain","rest10") else
           "equipment" if p in ("worn","outdated","fine") else "level" if p in ("lower3","higher3") else
           "pack" if p in ("pack2","pack3") else "typed") for p in PROFILES}
FAMILY.update(rest20="endurance",rest40="endurance",level_same="level")

def configure(path,l,b,profile):
    gear=generate(l,path,quality=profile if profile in ("worn","fine") else "standard",
                  item_level=max(1,l-10) if profile=="outdated" else l,elective_allocation=b)
    enemy_level=l+3 if profile=="higher3" else l-3 if profile=="lower3" else l
    stress=Stress(l,gear,profile,enemy_level)
    if profile in ("chain","rest10","rest20","rest40"):
        stress.pulls=3;stress.rest=int(profile[4:]) if profile.startswith("rest") else 0
    if profile in ("pack2","pack3"):
        stress.count=2 if profile=="pack2" else 3
        stress.hp_factor=1. if profile=="pack2" else .60
    if profile=="mixed":
        stress.incoming_parts=(("physical",.4),("fire",.3),("poison",.3))
        stress.player_resist="fire";stress.enemy_resist="poison"
    elif ":" in profile:
        school,match=profile.split(":")
        stress.incoming_parts=((school,1.),);stress.enemy_resist=school
        stress.player_resist=school if match=="matched" else "frost" if school=="fire" else "fire"
    return stress

def case(job):
    path,l,b,seed,profile=job
    cls=PATH_CLASS[path];s=configure(path,l,b,profile);s.set_seed(seed);g=s.gear
    if cls=="Mage":
        x=mage(l,path,b,talents=TALENTS,gear=g,stress=s,solo_policy=True)
        result,seconds,hp,mana,kills,end_hp,end_mana=(x[k] for k in ("result","time","hp_min_pct","mana_min_pct","kills","hp_end_pct","mana_end_pct"))
    elif cls=="Warrior":
        x=warrior(l,path,b,"solo",TALENTS,gear=g,stress=s)
        result,seconds,hp,kills,end_hp=(x[k] for k in ("result","seconds","hp_min_pct","kills","hp_end_pct"))
        mana=end_mana=None
    else:
        result,seconds,hp,mana,kills,end_hp,end_mana=adapter_case(cls,path,l,seed,"melee",g,stress=s)
    assert 0<=hp<=100+1e-6 and 0<=end_hp<=100+1e-6
    if mana is not None:assert 0<=mana<=100+1e-6 and 0<=end_mana<=100+1e-6
    assert 0<=kills<=s.pulls and (result=="kill")== (kills==s.pulls)
    for school,raw in s.raw.items():assert 0<=s.prevented[school]<=raw*.8+1e-6
    for school,raw in s.outgoing_raw.items():assert 0<=s.outgoing_prevented[school]<=raw*.8+1e-6
    return dict(path=path,cls=cls,level=l,allocation=b,seed=seed,profile=profile,family=FAMILY[profile],
                enemy_level=s.enemy_level,enemy_count=s.count,pulls=s.pulls,kills=kills,result=result,
                seconds=seconds,min_hp=round(hp,2),min_mana=mana,end_hp=round(end_hp,2),
                end_mana=None if end_mana is None else round(end_mana,2),**s.report())

def jobs(quick=False):
    for path,l,b,profile in product(sorted(PATH_CLASS),(10,80) if quick else MILESTONES,("unspent","recommended") if quick else BUILDS,PROFILES):
        # Rating curves are defined only up to level 80; test the upper-end +3 pairing at 77.
        yield path,77 if l==80 and profile=="higher3" else l,b,0,profile

def main():
    p=argparse.ArgumentParser();p.add_argument("--quick",action="store_true");p.add_argument("--workers",type=int,default=4);p.add_argument("--output");p.add_argument("--replay-failures",help="JSON from a full run; replay stochastic failures at seed 1");p.add_argument("--recovery-followup",help="JSON from full run; test 20/40-second rest for failed rest10 cases");p.add_argument("--level-sweep",action="store_true",help="paired -3/0/+3 outcomes at identical character levels, two distinct seeds per build");a=p.parse_args()
    if a.level_sweep:
        # Keep the same seed within each -3/0/+3 comparison, but vary it
        # across paths, levels, builds and replicates to avoid correlated
        # short-fight RNG prefixes masquerading as independent trials.
        work=[(path,l,b,10000+2*i+rep,profile)
              for i,(path,l,b) in enumerate(product(sorted(PATH_CLASS),(10,20,40,60,77),BUILDS))
              for rep,profile in product((0,1),("lower3","level_same","higher3"))]
    elif a.recovery_followup:
        with open(a.recovery_followup) as f:prior=json.load(f)
        work=[(r["path"],r["level"],r["allocation"],r["seed"],profile) for r in prior
              if r["profile"]=="rest10" and r["result"]!="kill" for profile in ("rest20","rest40")]
    elif a.replay_failures:
        with open(a.replay_failures) as f:prior=json.load(f)
        work=[(r["path"],r["level"],r["allocation"],1,r["profile"]) for r in prior
              if r["result"]!="kill" and (r["cls"] not in ("Mage","Warrior") or r["profile"] in ("lower3","higher3"))]
    else:work=list(jobs(a.quick))
    with ProcessPoolExecutor(max_workers=a.workers) as pool:rows=list(pool.map(case,work,chunksize=16))
    if a.output:
        with open(a.output,"w") as f:json.dump(rows,f)
    print("runs",len(rows),Counter(r["result"] for r in rows))
    for profile in (*PROFILES,"rest20","rest40","level_same"):
        rs=[r for r in rows if r["profile"]==profile]
        if rs:print(profile,len(rs),dict(Counter(r["result"] for r in rs)),flush=True)
    if not (a.replay_failures or a.recovery_followup or a.level_sweep):
        index={(r["path"],r["level"],r["allocation"],r["profile"]):r for r in rows}
        pairs=0
        for r in rows:
            if not r["profile"].endswith(":matched"):continue
            wrong=index[r["path"],r["level"],r["allocation"],r["profile"].replace(":matched",":wrong")]
            school=r["profile"].split(":")[0]
            if r["incoming_raw"].get(school,0)>0 and wrong["incoming_raw"].get(school,0)>0:
                assert r["rating_prevented"][school]/r["incoming_raw"][school]>wrong["rating_prevented"][school]/wrong["incoming_raw"][school]
                pairs+=1
        print("actual paired matching-school checks",pairs)
    print("control failures:",[(r["path"],r["level"],r["allocation"],r["result"]) for r in rows if r["profile"]=="control" and r["result"]!="kill"])
    if any(r["profile"]=="control" and r["result"]!="kill" for r in rows):raise SystemExit(1)

class Tests(unittest.TestCase):
    def test_matrix(self):
        rows=list(jobs());self.assertEqual(len(rows),30*5*8*len(PROFILES));self.assertEqual(len(set(rows)),len(rows))
        for path in PATH_CLASS:
            self.assertEqual({FAMILY[p] for x,_,_,_,p in rows if x==path},set(FAMILY.values()))
    def test_typed_matching(self):
        for school in TYPES:
            matching=configure("Bastion",40,"balanced",school+":matched")
            wrong=configure("Bastion",40,"balanced",school+":wrong")
            self.assertLess(matching.incoming(school,100,.30),wrong.incoming(school,100,.30))
            self.assertAlmostEqual(matching.outgoing(school,100),55.)
        s=configure("Emberwright",40,"balanced","mixed")
        self.assertAlmostEqual(s.incoming("poison",30,.10),27.)
        self.assertAlmostEqual(s.incoming("fire",30,.10),16.5)
    def test_every_path_control_and_chain(self):
        for path in PATH_CLASS:
            with self.subTest(path=path):
                for profile in ("control","rest10"):
                    r=case((path,20,"recommended",0,profile))
                    self.assertEqual(r["result"],"kill")
    def test_gear_and_enemy_are_independent(self):
        basic=configure("Breaker",40,"unspent","control")
        gear=configure("Breaker",40,"unspent","outdated")
        harder=configure("Breaker",40,"unspent","higher3")
        self.assertLess(gear.gear.weapon_dps,basic.gear.weapon_dps)
        self.assertEqual(gear.enemy_hp,basic.enemy_hp)
        self.assertEqual(harder.gear,basic.gear)
        self.assertGreater(harder.enemy_hp,basic.enemy_hp)
    def test_packs_not_single_pulls(self):
        for path in ("Bastion","Emberwright","Longsight"):
            a=case((path,40,"recommended",0,"control"));b=case((path,40,"recommended",0,"pack2"))
            self.assertEqual(b["enemy_count"],2)
            self.assertGreater(sum(b["outgoing_raw"].values()),sum(a["outgoing_raw"].values()))

if __name__=="__main__":main()
