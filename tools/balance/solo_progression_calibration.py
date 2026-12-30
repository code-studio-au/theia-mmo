"""PvE single-mob progression using actual class rotation fixtures and fixed equipment."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
from itertools import product
import json
import unittest
from equipment_sim import generate
from extreme_build_calibration import CLASS_PATHS,PATH_CLASS,BUILDS
from damage_rules import DamagePart,DAMAGE_TYPES,rating_for_fraction,resolve
from raid_encounter import Mob
from threat_sim import Table,damage_threat
from warrior_sim import targets
from mage_sim import simulate as mage
from warrior_utility import simulate as warrior
from rogue_sim import Rogue
from ranger_sim import Ranger
from necromancer_sim import Necromancer
from warlock_sim import Warlock
from druid_sim import Druid
from shaman_sim import Shaman
from paladin_sim import Paladin
from priest_sim import Priest

ADAPTERS={"Rogue":Rogue,"Ranger":Ranger,"Necromancer":Necromancer,"Warlock":Warlock,
          "Druid":Druid,"Shaman":Shaman,"Paladin":Paladin,"Priest":Priest}
TALENTS=(0,0,0,0)
MILESTONES=(10,20,40,60,80)

def case(job):
    path,l,b,seed,profile=job
    cls=PATH_CLASS[path];g=generate(l,path,elective_allocation=b)
    refhp,ehp,ttk,_=targets(l)
    r=dict(path=path,cls=cls,level=l,allocation=b,seed=seed,profile=profile,core_proxy=l<10)
    if cls=="Mage":
        x=mage(l,path if l>=10 else "Core",b,profile="caster" if profile=="caster" else "melee",talents=TALENTS,gear=g,solo_policy=True)
        result,seconds,hp,mana=x["result"],x["time"],x["hp_min_pct"],x["mana_min_pct"]
    elif cls=="Warrior":
        x=warrior(l,path if l>=10 else "Core",b,"caster" if profile=="caster" else "solo",TALENTS,gear=g)
        result,seconds,hp,mana=x["result"],x["seconds"],100-x["hp_lost_pct"],None
    else:
        result,seconds,hp,mana=adapter_case(cls,path,l,seed,profile,g)
    return dict(r,result=result,seconds=seconds,ratio=round(seconds/ttk,3),min_hp=round(hp,2),min_mana=mana)

def adapter_case(cls,path,l,seed,profile,g,stress=None):
    a="solo";refhp,ehp,ttk,_=targets(l)
    hmax=max(1.,refhp+g.health_bonus);health={a:hmax};maximum={a:hmax}
    melee=cls in ("Rogue","Paladin","Druid") or path=="Stoneward"
    pos={a:12. if melee else 0.}
    def spawn(start,offset):
        hp=stress.enemy_hp if stress else ehp
        return [Mob(offset+i,float(hp),12.,Table({a:F(0)},a,eligible={a},melee={a} if melee else set()),
                    float(hp),a,next_hit=start+8,next_cast=start+12,can_cast=profile=="caster")
                for i in range(stress.count if stress else 1)]
    mobs=spawn(0,0);tables=[e.table for e in mobs]
    options=dict(actor_id=a,seed=seed,talents=TALENTS)
    if cls in ("Druid","Shaman","Paladin","Priest"):options.update(group={a},positions=pos)
    p=ADAPTERS[cls](l,path=path,**options)
    p.action_gear=g;p.explicit_outcomes=True
    if stress:
        p.enemy_level_delta=stress.enemy_level-l;p.force_level_outcomes=stress.name=="level_same"
    if hasattr(p,"maximum"):
        p.maximum=p.mana=max(1.,p.maximum+g.mana_bonus)
        p.gear_regen_delta=g.regen_delta
    if hasattr(p,"hp"):p.hp=hmax;p.maxhp=hmax
    low=hmax;minmana=100. if hasattr(p,"mana") else None
    enemy_ratings={k:rating_for_fraction(.2,l,k) for k in DAMAGE_TYPES}
    def mixed(target,parts,ability=F(1)):
        if target.hp<=0 or health[a]<=0:return 0.
        if stress:n=sum(stress.outgoing(k,v) for k,v in parts)
        else:
            rows,_=resolve([DamagePart(k,n) for k,n in parts],l,target.hp,enemy_ratings)
            n=sum(row.landed for row in rows)
        n=min(n,target.hp)
        target.hp=max(0.,target.hp-n);damage_threat(target.table,a,F(str(n)),ability=ability)
        return n
    def hit(target,n,ability=F(1)):
        raise AssertionError((cls,path,"untyped outgoing damage"))
    hit.typed=lambda target,n,k,ability=F(1):mixed(target,[(k,n)],ability)
    hit.mixed=mixed;hit.school_scoped=True
    def heal(n):
        actual=min(hmax-health[a],n);health[a]+=actual;return actual
    if cls=="Ranger":p.apply(0,"Call Companion",None,mobs,hit,heal,in_combat=False)
    if cls=="Rogue" and path=="Nightblade":p.apply(0,"Conceal",None,mobs,hit,False)
    raw=stress.pressure if stress else .25*refhp/ttk/.7
    def hurt(t,n,physical,school=None):
        if stress:n=stress.hostile_raw(school,n)
        if n<=0:return
        reduction=(.30 if cls=="Paladin" or cls=="Druid" and p.form=="ironhide" else .20 if cls in ("Rogue","Ranger","Shaman","Druid") else .10) if physical else .10
        floor=.2*n;after=stress.incoming(school,n,reduction) if stress else n*(1-reduction)
        if cls=="Ranger":after-=p.protect(t,after,floor)
        elif cls in ("Necromancer","Warlock"):after-=p.absorb(t,after,floor)
        elif cls in ("Druid","Shaman","Paladin","Priest"):after-=p.absorb(t,a,after,floor)
        assert after>=floor-1e-6,(path,l,after,floor)
        health[a]=max(0.,health[a]-after)
        if cls=="Priest":p.hurt(after)
    def tick(t,in_combat=True):
        if cls=="Rogue":p.tick(t,health[a],hmax,mobs,hit,in_combat=in_combat)
        elif cls=="Ranger":p.tick(t,health[a],hmax,mobs,hit,heal,in_combat=in_combat)
        elif cls=="Necromancer":p.tick(t,health[a],hmax,mobs,hit,solo=True)
        elif cls=="Warlock":p.tick(t,health[a],hmax,mobs,hit,solo=True)
        elif cls=="Priest":
            p.hp=health[a];p.tick(t,health,maximum,tables,mobs,hit,offensive=True,regen=.01+g.regen_delta,solo=True);p.hp=health[a]
        elif cls=="Shaman":
            if in_combat and path!="Stoneward" and p.mana/p.maximum<.40:
                # Enter existing Stone Tap range at a bounded movement rate;
                # incoming pressure is not reduced by approach.
                pos[a]=min(12.,pos[a]+.75)
            p.tick(t,health,maximum,tables,mobs,hit,offensive=True,solo=True)
        elif cls=="Druid":p.tick(t,health,maximum,tables,mobs,hit,offensive=True,solo=True)
        else:p.tick(t,health,maximum,tables,mobs,hit,offensive=True)
    kills=0;clock=0;combat=0;result="timeout"
    for pull in range(stress.pulls if stress else 1):
        if pull:
            mobs=spawn(clock,pull*10);tables=[e.table for e in mobs]
        for elapsed in range(1,481):
            t=clock+elapsed
            if all(e.hp<=1e-8 for e in mobs) or health[a]<=0:break
            for e in mobs:
                if e.hp>0 and e.can_cast and not e.cast_end and t>=e.next_cast and t>=e.lock:
                    e.cast_end=t+8;e.next_cast=t+32
            tick(t)
            if minmana is not None:minmana=min(minmana,100*p.mana/p.maximum)
            for e in mobs:
                if e.hp<=1e-8 or health[a]<=0:continue
                if stress and t<getattr(p,"controlled",{}).get(e.id,0):continue
                if e.can_cast:
                    if e.cast_end and t>=e.cast_end:e.cast_end=0;hurt(t,raw*3,False,"fire")
                elif t>=e.next_hit:
                    e.next_hit=t+8
                    if stress:
                        for school,share in stress.incoming_parts:
                            if health[a]>0:hurt(t,raw*2*share,school=="physical",school)
                    else:hurt(t,raw*2,True)
            low=min(low,health[a])
        clock+=elapsed;combat+=elapsed
        result="kill" if all(e.hp<=1e-8 for e in mobs) else "death" if health[a]<=0 else "timeout"
        if result!="kill":break
        kills+=1
        if stress and pull<stress.pulls-1:
            # No replacement actor, full reset, external healer, or replenished pet.
            # Allow existing periodic/self-recovery and normal out-of-combat resource clocks.
            mobs=[];tables=[]
            for t in range(clock+1,clock+stress.rest*4+1):
                health[a]=min(hmax,health[a]+hmax*.025/4);tick(t,False)
                if minmana is not None:minmana=min(minmana,100*p.mana/p.maximum)
            clock+=stress.rest*4
    if hasattr(p,"check"):p.check()
    elif hasattr(p,"mana"):
        assert 0<=p.mana<=p.maximum+1e-6
        assert abs(p.maximum+p.gained-p.spent-p.mana)<1e-5
    if stress:stress.adapter_outcomes.update(getattr(p,"outcome_counts",{}))
    row=(result,combat/4,100*low/hmax,None if minmana is None else round(minmana,2))
    return (*row,kills,100*health[a]/hmax,None if minmana is None else 100*p.mana/p.maximum) if stress else row

def jobs(quick=False):
    for cls,paths in CLASS_PATHS.items():
        for l,b in product((1,9) if quick else range(1,10),BUILDS):
            yield paths[0],l,b,0,"melee"
        for path,l,b in product(paths,MILESTONES if quick else range(10,81),BUILDS):
            yield path,l,b,0,"melee"
        for path,l,b in product(paths,MILESTONES,BUILDS):
            yield path,l,b,1,"caster"
            if not quick:yield path,l,b,1,"melee"

def main():
    p=argparse.ArgumentParser();p.add_argument("--workers",type=int,default=4);p.add_argument("--quick",action="store_true");p.add_argument("--output");a=p.parse_args()
    work=list(jobs(a.quick))
    if a.workers==1:rows=list(map(case,work))
    else:
        with ProcessPoolExecutor(max_workers=a.workers) as pool:rows=list(pool.map(case,work,chunksize=32))
    if a.output:
        with open(a.output,"w") as f:json.dump(rows,f)
    print("total",len(rows),Counter(r["result"] for r in rows))
    for cls in CLASS_PATHS:
        rs=[r for r in rows if r["cls"]==cls];print(cls,len(rs),dict(Counter(r["result"] for r in rs)),flush=True)
    for b in BUILDS:
        rs=[r for r in rows if r["allocation"]==b];print(b,len(rs),dict(Counter(r["result"] for r in rs)),flush=True)
    failed=[r for r in rows if r["result"]!="kill"]
    print("failure breakdown",Counter((r["path"],r["profile"],r["result"]) for r in failed))
    print("watchlist: low health (<20%)",sum(r["min_hp"]<20 for r in rows),"slow (>3x target)",sum(r["ratio"]>3 for r in rows))
    if failed:raise SystemExit(1)

class Tests(unittest.TestCase):
    def test_matrix_coverage(self):
        rows=list(jobs())
        self.assertEqual(len(rows),20160)
        self.assertEqual(len(set(rows)),len(rows))
        self.assertEqual(sum(l<10 for _,l,_,_,_ in rows),720)
        self.assertEqual(sum(l>=10 and seed==0 for _,l,_,seed,_ in rows),17040)
        self.assertEqual({p for p,l,_,_,_ in rows if l>=10},set(PATH_CLASS))

    def test_all_specs_unspent_level80(self):
        for path in PATH_CLASS:
            with self.subTest(path=path):
                r=case((path,80,"unspent",0,"melee"))
                self.assertEqual(r["result"],"kill")
                self.assertGreater(r["min_hp"],0)

    def test_healer_solo_policy_regressions(self):
        for path,l,b in [("Mender",1,"unspent"),*product(("Mender","Sanctuary","Penitent","Spiritweaver"),(80,),("strength","agility","stamina","unspent"))]:
            with self.subTest(path=path,level=l,allocation=b):
                self.assertEqual(case((path,l,b,0,"melee"))["result"],"kill")

    def test_tradeoffs_not_equalised(self):
        for path in ("Bastion","Breaker"):
            strength=case((path,80,"strength",0,"melee"))
            stamina=case((path,80,"stamina",0,"melee"))
            self.assertLess(strength["seconds"],stamina["seconds"])
            self.assertGreater(stamina["min_hp"],strength["min_hp"])
        intellect=case(("Emberwright",80,"intellect",0,"melee"))
        unspent=case(("Emberwright",80,"unspent",0,"melee"))
        self.assertLess(intellect["seconds"],unspent["seconds"])
        self.assertGreater(intellect["min_mana"],unspent["min_mana"])

if __name__=="__main__":main()
