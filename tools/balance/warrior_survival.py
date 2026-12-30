"""Standalone survival stress pass; scripted pressure with no enemy deaths/healing."""
import argparse
import csv
import itertools
import math
import statistics
import unittest
from warrior_sim import targets, ALLOCATIONS

PROFILES=("physical","three_attackers","magic","burst","mixed")
SPECS=("Bastion","Breaker","Skirmisher")

def prevention(raw, school, reductions=(), block=False):
    """Candidate global floor; all ordinary defences combined, no immunity here."""
    factors=[.7 if school=="physical" else 1.0]
    factors.extend(reductions)
    if block: factors.append(.85)
    return raw*max(.2,math.prod(factors))

def simulate(level,spec,alloc,profile,talents=(0,0,0,0),duration=90,ally=False,defensives=True):
    refhp,_,ttk,_=targets(level)
    pool=2*(level-1)
    stamina=pool if alloc=="stamina" else pool/2 if alloc=="mixed" else 0
    maxhp=max(1,refhp+5*(stamina-pool/2))
    hp=maxhp
    ally_hp=float(refhp)
    mom=0; gained=0; spent=0; wasted=0
    ready={}; active={}; uses={}
    gcd=0; raw_in=0.; total_in=0.; prevented=0.; ally_in=0.; ally_raw=0.
    block_events=0; hits=0
    # Continuous attacker bank; more attackers stagger to generate multiple distinct events.
    # Base raw pressure corresponds to the reference physical DPS after 30% armour.
    base=.25*refhp/ttk/.7
    events={}
    def schedule(t,raw,school,source):
        events.setdefault(t,[]).append((raw,school,source))
    for t in range(1,duration*4+1):
        if profile=="burst":
            if t%32==0: schedule(t,base*8,"physical",0)
        elif profile=="three_attackers":
            for source,offset in enumerate((0,2,5)):
                if t%8==offset: schedule(t,base*2,"physical",source)
        elif t%8==0:
            school="magic" if profile=="magic" or (profile=="mixed" and t%16==0) else "physical"
            schedule(t,base*2,school,0)
    def gain(n):
        nonlocal mom,gained,wasted
        actual=min(100-mom,n);mom+=actual;gained+=actual;wasted+=n-actual
    def use(name,cost,cd,dur,pct,scope="all",group=False):
        nonlocal mom,spent,gcd
        if not defensives or mom<cost or t<gcd or t<ready.get(name,0): return False
        mom-=cost;spent+=cost;gcd=t+6
        ready[name]=t+round(cd*4)
        active[name]=(t+round(dur*4),pct,scope,group)
        uses[name]=uses.get(name,0)+1
        return True
    def rank(gates,values):
        return values[sum(level>=g for g in gates)-1]
    for t in range(1,duration*4+1):
        # Scripted landed attacks are independent of the enemy HP, but spend the GCD
        # when using Slash/Twin Cut; autos retain independent clock.
        if t%(12 if spec=="Breaker" else 8)==0: gain(6)
        if spec=="Skirmisher" and t%8==0: gain(3)
        low=hp/maxhp
        if t>=gcd:
            if level>=80 and spec=="Bastion" and low<.60 and use("Unbroken Bastion",40,120,5,.40): pass
            elif level>=30 and low<.65 and use("Last Stand",30,78 if spec=="Bastion" and level>=70 and talents[3]==0 else 90,6,rank([30,48,68],[.25,.28,.30])): pass
            elif level>=60 and spec=="Bastion" and (low<.70 or ally) and use("Hold the Line",25,60,6,.12 if level>=70 and talents[3]==1 else .10,group=True): pass
            elif level>=25 and spec=="Bastion" and ally and ally_hp>0 and use("Covering Stand",15,30,6,rank([25,45,65],[.12,.14,.16])*(1.2 if level>=35 and talents[1]==1 else 1),scope="ally",group=True): pass
            elif level>=40 and spec=="Bastion" and low<.80 and use("Rampart",20 if level>=55 and talents[2]==0 else 25,25,6,rank([40,60,76],[.10,.12,.14]),scope="block"): pass
            elif level>=12 and (low<.75 or ally) and use("Rally of Steel",20,60,11 if spec=="Bastion" and level>=55 and talents[2]==1 else 8,.08,scope="physical",group=True): pass
            elif level>=3 and low<.85 and use("Settling Guard",20,18 if spec=="Bastion" and level>=35 and talents[1]==0 else 15,7 if spec=="Bastion" and level>=35 and talents[1]==0 else 5,rank([3,16,32,52,72],[.15,.17,.19,.21,.23])+(.03 if spec=="Bastion" and level>=20 and talents[0]==0 else 0),scope="physical"): pass
            elif t>=ready.get("builder",0):
                n=14 if spec=="Skirmisher" and level>=10 else 12
                if spec=="Skirmisher" and level>=20 and talents[0]==0: n+=3
                if spec=="Skirmisher" and level>=35 and talents[1]==0: n-=3
                if spec=="Breaker" and level>=20 and talents[0]==0: n+=3
                gain(n);gcd=t+6;ready["builder"]=t+16
        for raw,school,_ in events.get(t,()):
            if hp<=0: break
            hits+=1
            block=False
            if school=="physical" and spec=="Bastion":
                # Deterministic quantile sequence, base 10%, Rampart adds chance.
                ramp=active.get("Rampart",(0,0,"",False))
                chance=.1+(ramp[1] if t<ramp[0] else 0)
                block=((hits*37)%100)/100<chance
                if block: block_events+=1;gain(5)
            reductions=[1-pct for end,pct,scope,group in active.values()
                        if t<end and scope in ("all",school)]
            damage=prevention(raw,school,reductions,block)
            assert damage>=raw*.2-1e-9 and damage<=raw+1e-9
            raw_in+=raw;total_in+=damage;prevented+=raw-damage
            hp=max(0,hp-damage)
        if ally and ally_hp>0 and t%8==0 and hp>0:
            raw=base*2
            reductions=[1-pct for end,pct,scope,group in active.values()
                        if group and t<end and scope in ("all","physical","ally")]
            damage=prevention(raw,"physical",reductions)
            ally_raw+=raw;ally_in+=damage;ally_hp=max(0,ally_hp-damage)
        if hp<=0: break
    assert 0<=mom<=100 and gained-spent==mom
    return dict(level=level,spec=spec,allocation=alloc,profile=profile,talents="".join(map(str,talents)),
                ally=ally,defensives=defensives,seconds=t/4,dead=hp<=0,hp_remaining_pct=round(100*hp/maxhp,2),
                actual_damage=round(total_in,2),raw_damage=round(raw_in,2),prevented_pct=round(100*prevented/raw_in,2) if raw_in else 0,
                ally_damage=round(ally_in,2),ally_raw=round(ally_raw,2),ally_dead=ally_hp<=0,blocks=block_events,
                gained=gained,spent=spent,momentum=mom,wasted=wasted,uses=";".join(f"{k}:{v}" for k,v in sorted(uses.items())))

def scenarios():
    for level in range(1,81):
        for spec,alloc,profile in itertools.product(("Core",) if level<10 else SPECS,ALLOCATIONS,PROFILES):
            yield simulate(level,spec,alloc,profile)
    for spec,alloc,profile,talents in itertools.product(SPECS,ALLOCATIONS,PROFILES,itertools.product((0,1),repeat=4)):
        yield simulate(80,spec,alloc,profile,talents)
    for level,profile,talents in itertools.product((25,35,60,70,80),PROFILES,itertools.product((0,1),repeat=4)):
        for enabled in (True,False):
            yield simulate(level,"Bastion","stamina",profile,talents,ally=True,defensives=enabled)

class Tests(unittest.TestCase):
    def test_floor(self):
        self.assertEqual(prevention(100,"physical",[.1,.1],True),20)
    def test_school(self):
        self.assertEqual(prevention(100,"magic"),100)
        self.assertEqual(prevention(100,"physical"),70)
    def test_determinism(self):
        self.assertEqual(simulate(80,"Bastion","stamina","mixed"),simulate(80,"Bastion","stamina","mixed"))
    def test_stamina(self):
        self.assertGreater(simulate(80,"Breaker","stamina","magic")["seconds"],simulate(80,"Breaker","strength","magic")["seconds"])
    def test_ally_protection(self):
        a=simulate(80,"Bastion","stamina","physical",ally=True,defensives=True)
        b=simulate(80,"Bastion","stamina","physical",ally=True,defensives=False)
        self.assertGreater(a["prevented_pct"],b["prevented_pct"])
        self.assertLess(a["ally_damage"]/a["ally_raw"],b["ally_damage"]/b["ally_raw"])
    def test_resources_and_coverage(self):
        used=set()
        for r in scenarios():
            self.assertEqual(r["gained"]-r["spent"],r["momentum"])
            used.update(item.split(":")[0] for item in r["uses"].split(";") if item)
        self.assertEqual(used,{"Unbroken Bastion","Last Stand","Hold the Line","Covering Stand","Rampart","Rally of Steel","Settling Guard"})

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv",default="survival-results.csv")
    args=parser.parse_args()
    rows=list(scenarios())
    with open(args.csv,"w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys());writer.writeheader();writer.writerows(rows)
    print("cases",len(rows),"deaths",sum(r["dead"] for r in rows))
    for spec in SPECS:
        for profile in PROFILES:
            print(spec,profile,[(a,simulate(80,spec,a,profile)["seconds"],simulate(80,spec,a,profile)["dead"],simulate(80,spec,a,profile)["prevented_pct"]) for a in ("strength","mixed","stamina")])
    for enabled in (True,False):
        r=simulate(80,"Bastion","stamina","physical",ally=True,defensives=enabled)
        print("ally case",enabled,r)
if __name__=="__main__":
    main()
