"""Standalone solo calibration slice; not the game's authoritative combat resolver."""
import argparse
import csv
import itertools
import math
import statistics
import unittest

# (rank gates, coefficient, cooldown seconds, cost, gain)
SKILLS = {
    "Slash": ([1,12,28,48,68],1,4,0,12),
    "Driving Cut": ([4,18,34,54,74],1.75,6,25,0),
    "Shield Drive": ([10,26,46,66],.9,5,0,0),
    "Splintering Blow": ([10,26,46,66],1.45,8,15,0),
    "Hammerfall": ([25,45,65],2.1,10,35,0),
    "Earthsplitter": ([80],2.75,45,45,0),
    "Twin Cut": ([10,26,46,66],1,4,0,14),
    "Running Edge": ([25,45,65],1.65,6,25,0),
    "Crosscut": ([40,60,76],1.3,8,15,0),
    "Steel Tempest": ([80],2.6,40,40,0),
}
ROTATIONS = {
    "Core": ["Driving Cut","Slash"],
    "Bastion": ["Driving Cut","Shield Drive","Slash"],
    "Breaker": ["Earthsplitter","Hammerfall","Splintering Blow","Driving Cut","Slash"],
    "Skirmisher": ["Steel Tempest","Running Edge","Crosscut","Twin Cut","Driving Cut","Slash"],
}
ALLOCATIONS = ["mixed","strength","agility","stamina","intellect","spirit","unspent"]
def targets(level):
    p=1+.07*(level-1)
    hp=math.floor(100*p**1.6+.5)
    enemy=math.floor(70*p**1.65+.5)
    ttk=8+10*(level-1)/79
    return hp, enemy, ttk, enemy/ttk/.8

def rank_base(level, skill):
    gates,w,*_=SKILLS[skill]
    gate=max(g for g in gates if g<=level)
    return math.floor(.45*targets(gate)[3]*w+.5)

def simulate(level, spec, allocation, talents=(0,0,0,0)):
    # Fixed conventional HP/AP reference budgets; differential elective allocation.
    # Mixed = half STR, half STA; no approved stat coefficients exist.
    hp,enemy,ttk,raw=targets(level)
    pool=2*(level-1)
    st=pool if allocation=="stamina" else pool/2 if allocation=="mixed" else 0
    strength=pool if allocation=="strength" else pool/2 if allocation=="mixed" else 0
    agi=pool if allocation=="agility" else 0
    maxhp=max(1,hp+5*(st-pool/2))
    ap=max(0,.15*raw*14+(strength-pool/2)*1+.5*agi)
    # AP differential is intentionally provisional, not a class conversion claim.
    weapon=.30*raw
    enemy_dps=.25*hp/ttk/.7
    hp=maxhp
    startenemy=enemy
    momentum=0
    gcd=0
    ready={}
    # All time in quarter-second steps; weapon speed approximations.
    speed=3.0 if spec=="Breaker" else 2.0
    auto=round(speed*4)
    off=8 if spec=="Skirmisher" else 99999
    incoming=8
    guard_until=-1; guard_pct=0
    last_hit=-999; used_cross=-999
    pending=[]
    enemy_hits=0; spent=0; gained=0; wasted=0
    lost=0; maxmomentum=0; actions=0; swings=0
    def gain(n):
        nonlocal momentum,gained,wasted,maxmomentum
        actual=min(100-momentum,n)
        momentum+=actual;gained+=actual;wasted+=n-actual
        maxmomentum=max(maxmomentum,momentum)
    def spend(n):
        nonlocal momentum,spent
        assert 0<=n<=momentum
        spent+=n;momentum-=n
    def hit(amount):
        nonlocal enemy
        enemy-=max(0,amount)*.8
    for t in range(1,481):
        # deterministic order: pending strikes then autos, abilities, incoming
        for due,dmg in pending[:]:
            if due==t:
                hit(dmg);pending.remove((due,dmg))
                last_hit=t
        if enemy<=0: break
        if t>=auto:
            fraction=.65 if spec=="Skirmisher" else 1
            hit((weapon+ap/14)*speed*fraction)
            gain(6);last_hit=t;swings+=1;auto+=round(speed*4)
        if t>=off and enemy>0:
            hit((weapon+ap/14)*2*.35);gain(3)
            last_hit=t;swings+=1;off+=8
        if enemy<=0: break
        if t>=gcd and not pending:
            # Basic defensive policy; actual guard ranks from design.
            if level>=3 and hp/maxhp<.55 and momentum>=20 and t>=ready.get("guard",0):
                rank=sum(level>=g for g in [3,16,32,52,72])-1
                guard_pct=[.15,.17,.19,.21,.23][rank]
                dur=5;cd=15
                if spec=="Bastion" and level>=20 and talents[0]==0: guard_pct+=.03
                if spec=="Bastion" and level>=35 and talents[1]==0: dur+=2;cd+=3
                spend(20);guard_until=t+dur*4;ready["guard"]=t+cd*4;gcd=t+6;actions+=1
            else:
                for skill in ROTATIONS[spec]:
                    gates,w,cd,cost,gen=SKILLS[skill]
                    if level<gates[0] or t<ready.get(skill,0): continue
                    bonus=1
                    if skill=="Crosscut" and (t-last_hit>16 or last_hit==used_cross): continue
                    if spec=="Breaker":
                        if skill=="Slash" and level>=20 and talents[0]==0: gen+=3
                        if skill=="Hammerfall":
                            if level>=35 and talents[1]==0: bonus*=1.2;cost+=6
                            if level>=55 and talents[2]==0: cost-=5
                    if spec=="Skirmisher":
                        if skill=="Twin Cut":
                            if level>=20 and talents[0]==0: gen+=3
                            if level>=35 and talents[1]==0: bonus*=1.15;gen-=3
                        if skill=="Running Edge" and level>=35 and talents[1]==1: cost-=5
                        if skill=="Crosscut" and level>=55:
                            if talents[2]==0: bonus*=1.15
                            else: cd-=2
                    if momentum<cost: continue
                    spend(cost)
                    dmg=(rank_base(level,skill)+w*(weapon+ap/14))*bonus
                    if skill=="Crosscut": used_cross=last_hit
                    if skill=="Steel Tempest":
                        pending.extend((t+2*i,dmg/4) for i in range(1,5))
                    else: hit(dmg);last_hit=t
                    gain(gen);ready[skill]=t+round(cd*4);gcd=t+6;actions+=1
                    break
        if enemy<=0: break
        if t>=incoming:
            enemy_hits+=1
            # 30% ordinary heavy armour; Bastion eligible deterministic 10th block.
            reduction=.7*(1-guard_pct if t<guard_until else 1)
            if spec=="Bastion" and enemy_hits%10==0: reduction*=.85;gain(5)
            damage=enemy_dps*2*max(.2,reduction)
            dealt=min(hp,damage);hp-=dealt;lost+=dealt;incoming+=8
            if hp<=0: break
    result="kill" if enemy<=0 else "death" if hp<=0 else "timeout"
    time=t/4
    assert 0<=momentum<=100 and gained-spent==momentum and hp>=0
    return dict(level=level,spec=spec,allocation=allocation,talents="".join(map(str,talents)),
                result=result,ttk=time,target_ttk=round(ttk,3),ratio=round(time/ttk,3),
                health_loss_pct=round(lost/maxhp*100,2),momentum=momentum,spent=spent,
                gained=gained,wasted=wasted,actions=actions,swings=swings,
                damage=round(min(startenemy,startenemy-enemy),3))

def scenarios():
    for level in range(1,81):
        for spec in (["Core"] if level<10 else ["Bastion","Breaker","Skirmisher"]):
            for allocation in ALLOCATIONS:
                yield simulate(level,spec,allocation)
    for spec,alloc,talents in itertools.product(("Bastion","Breaker","Skirmisher"),ALLOCATIONS,itertools.product((0,1),repeat=4)):
        yield simulate(80,spec,alloc,talents)

class Tests(unittest.TestCase):
    def test_targets(self):
        self.assertEqual(targets(1)[:3],(100,70,8))
        self.assertEqual(targets(80)[:3],(2013,1548,18))
    def test_rank_fixed(self):
        self.assertEqual(rank_base(12,"Slash"),rank_base(27,"Slash"))
        self.assertNotEqual(rank_base(12,"Slash"),rank_base(28,"Slash"))
    def test_replay(self):
        self.assertEqual(simulate(80,"Breaker","strength"),simulate(80,"Breaker","strength"))
    def test_resources(self):
        for row in scenarios():
            self.assertTrue(0<=row["momentum"]<=100)
            self.assertEqual(row["gained"]-row["spent"],row["momentum"])
            self.assertTrue(0<=row["health_loss_pct"]<=100)
    def test_strength(self):
        self.assertLessEqual(simulate(80,"Breaker","strength")["ttk"],simulate(80,"Breaker","stamina")["ttk"])
    def test_mixed(self):
        self.assertEqual(simulate(1,"Core","mixed")["result"],"kill")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv",default="warrior-results.csv")
    args=parser.parse_args()
    rows=list(scenarios())
    with open(args.csv,"w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys());writer.writeheader();writer.writerows(rows)
    print("scenario_count",len(rows),"kills",sum(r["result"]=="kill" for r in rows))
    for spec in ROTATIONS:
        a=[r for r in rows if r["spec"]==spec and r["allocation"]=="mixed" and r["talents"]=="0000"]
        print(spec,"mixed median ttk ratio",round(statistics.median(r["ratio"] for r in a),2),"max",max(r["ratio"] for r in a),"deaths",sum(r["result"]=="death" for r in a))
    for spec in ("Bastion","Breaker","Skirmisher"):
        print(spec,[(a,simulate(80,spec,a)["ttk"],simulate(80,spec,a)["health_loss_pct"],simulate(80,spec,a)["result"]) for a in ALLOCATIONS])
if __name__=="__main__":
    main()
