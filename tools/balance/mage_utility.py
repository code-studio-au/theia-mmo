"""Focused Mage area, ward, and capstone fixtures; not an integrated rotation."""
import argparse, csv, itertools, math, unittest
from dataclasses import dataclass, field
from mage_sim import targets, maxmana, roundhalf, ALLOCATIONS

# gate list, damage budget weight, rank-gate Mana fraction, cooldown, cast time
DATA={
 "Unbind":([12],0,.06,20,0),
 "Prism Burst":([16,32,52,72],1.45,.15,10,1.5),
 "Folded Ward":([30,48,68],0,.12,30,0),
 "Heatwake":([25,45,65],3.2,.17,12,1.5),
 "Furnace Pulse":([60,76],2.2,.20,18,1.5),
 "Crown of Embers":([80],4.2,.24,45,2.5),
 "Shiver Field":([25,45,65],0,.12,18,1),
 "Winter Pattern":([80],3.2,.23,45,2),
 "Mirrored Thread":([25,45,65],0,.12,25,1),
 "Pattern Cascade":([60,76],2,.19,15,2),
}
# Only the relevant talents alter these fixtures. None modify the target cap.
PATH={a:("Emberwright" if a in ("Heatwake","Furnace Pulse","Crown of Embers") else
         "Frostbinder" if a in ("Shiver Field","Winter Pattern") else
         "Arcanist" if a in ("Mirrored Thread","Pattern Cascade") else "Core") for a in DATA}
@dataclass
class Target:
    id:int
    x:float
    hp:float
    y:float=0
    ward:float=0
    ward_dispellable:bool=True
    alive:bool=True
    slow:float=0
    slow_until:float=0
    distract_until:float=0
    player:bool=False
    control_immune:bool=False
    threat:float=0
    damage:float=0
    def hit(self,raw,t):
        if not self.alive:return 0.
        landed=max(0,raw*.8)
        absorbed=min(self.ward,landed*.8) # ordinary floor, simplified target mitigation
        self.ward-=absorbed
        actual=min(self.hp,landed-absorbed)
        self.hp-=actual;self.damage+=actual;self.threat+=actual
        if actual>0:self.distract_until=0
        if self.hp<=1e-9:self.alive=False
        return actual

def distance(a,b):return math.hypot(a.x-b.x,a.y-b.y)
def area(ts,centre,radius,cap):
    return sorted((x for x in ts if x.alive and distance(x,centre)<=radius),key=lambda x:(distance(x,centre),x.id))[:cap]
def chain(ts,first):
    if not first.alive:return []
    chosen=[first]
    while len(chosen)<3:
        eligible=[x for x in ts if x.alive and x.id not in {y.id for y in chosen} and distance(x,chosen[-1])<=6]
        if not eligible:break
        chosen.append(min(eligible,key=lambda x:(distance(x,chosen[-1]),x.id)))
    return chosen

@dataclass
class Fixture:
    level:int
    allocation:str="mixed"
    talents:tuple=(0,0,0,0)
    mana:float=field(init=False)
    max_mana:float=field(init=False)
    sp:float=field(init=False)
    ready:dict=field(default_factory=dict)
    gcd:float=0.
    casting_until:float=0.
    cinders:list=field(default_factory=list)
    ally_reduction:float=0.
    ally_until:float=0.
    ticks:int=0
    def __post_init__(self):
        pool=2*(self.level-1)
        intel=pool if self.allocation=="intellect" else pool/2 if self.allocation=="mixed" else 0
        self.max_mana=self.mana=max(1,maxmana(self.level)+4*(intel-pool/2))
        self.sp=max(0,.8*targets(self.level)[3]+.35*(intel-pool/2))
    def rank(self,a):return sum(self.level>=g for g in DATA[a][0])-1
    def cast(self,a,ts,first,t=0,ally_distance=10):
        gates,w,frac,cd,cast=DATA[a];rank=self.rank(a)
        if rank<0 or t<max(self.gcd,self.casting_until,self.ready.get(a,0)):return False,[]
        L=self.level;T=self.talents;gate=gates[rank]
        caster=Target(-1,0,1)
        range_limit=25 if a in ("Unbind","Crown of Embers") else 20
        if a=="Folded Ward":
            if ally_distance>20:return False,[]
        elif a!="Furnace Pulse" and (not first.alive or distance(caster,first)>range_limit):return False,[]
        if a=="Crown of Embers" and len([x for x in self.cinders if 0<=t-x<=20])<2:return False,[]
        if a=="Unbind" and L>=55 and T[2]==1:cd-=4
        if a=="Furnace Pulse" and L>=70 and T[3]==0:cd+=3
        if a=="Shiver Field" and L>=35 and T[1]==1:cd+=3
        if a=="Mirrored Thread" and L>=35 and T[1]==1:cd+=4
        if a=="Pattern Cascade" and L>=70 and T[3]==0:cd+=3
        # Combined Mana candidate from pass 2; exact rank base cost is defined in design.
        rank_costs={
          "Unbind":[14],"Prism Burst":[42,71,107,143],"Folded Ward":[54,80,108],
          "Heatwake":[66,107,148],"Furnace Pulse":[162,200],"Crown of Embers":[252],
          "Shiver Field":[47,75,104],"Winter Pattern":[241],"Mirrored Thread":[47,75,104],
          "Pattern Cascade":[154,190]}
        cost=roundhalf(rank_costs[a][rank]*.85)
        if self.mana<cost:return False,[]
        self.mana-=cost;self.gcd=t+1.5;self.casting_until=t+cast;self.ready[a]=t+cd;t+=cast
        raw=roundhalf(.60*targets(gate)[3]*w)+.5*w*self.sp
        selected=[]
        if a=="Unbind":
            if first.ward_dispellable:first.ward=0
        elif a=="Folded Ward":
            self.ally_reduction=[.08,.10,.12][rank];self.ally_until=t+6
        elif a=="Mirrored Thread":
            if not first.player and not first.control_immune:
                first.distract_until=t+[3,3.5,4][rank]+(1 if L>=35 and T[1]==1 else 0)
        elif a=="Crown of Embers":
            first.hit(raw,t);selected=[first];self.cinders=[]
        elif a=="Pattern Cascade":
            selected=chain(ts,first)
            for i,x in enumerate(selected):x.hit(raw*(1 if i==0 else .65*(1.15 if L>=70 and T[3]==0 else 1)),t)
        else:
            radius=6 if a in ("Furnace Pulse","Winter Pattern") else 5
            if a=="Heatwake" and L>=70 and T[3]==1:radius+=1
            cap=4 if a in ("Furnace Pulse","Winter Pattern") else 3
            selected=area(ts,caster if a=="Furnace Pulse" else first,radius,cap)
            if a=="Heatwake":
                if L>=35 and T[1]==0:raw*=1.15
                for k in range(1,5):
                    for i,x in enumerate(selected):
                        if x.alive and distance(x,first)<=radius:
                            x.hit(raw/4*(1 if i==0 else .7),t+2*k);self.ticks+=1
            elif a=="Shiver Field":
                for x in selected:
                    if not x.control_immune:
                        x.slow=[.35,.37,.39][rank];x.slow_until=t+6+(2 if L>=35 and T[1]==1 else 0)
            else:
                if a=="Furnace Pulse" and L>=70 and T[3]==0:raw*=1.15
                for i,x in enumerate(selected):
                    x.hit(raw*(1 if i==0 else .7),t)
                    if a=="Winter Pattern" and x.alive and not x.control_immune:
                        x.slow=.4;x.slow_until=t+5
        return True,[x.id for x in selected]
    def ally_hit(self,raw,t):
        return raw*(1-self.ally_reduction) if t<self.ally_until else raw

def fixture(a,L,allocation,talents,count,layout):
    f=Fixture(L,allocation,talents)
    ts=[Target(i, (2 if a=="Furnace Pulse" else 10)+i*(1 if layout=="cluster" else 7),targets(L)[1]*3,ward=30 if i==0 and a=="Unbind" else 0) for i in range(count)]
    f.cinders=[-10,-3];before=f.mana
    ok,selected=f.cast(a,ts,ts[0])
    assert ok and 0<=f.mana<before
    assert len(selected)==len(set(selected))
    assert all(abs(x.threat-x.damage)<1e-8 for x in ts)
    assert all(x.hp>=0 for x in ts)
    if a in ("Prism Burst","Heatwake","Shiver Field","Pattern Cascade"):assert len(selected)<=3
    if a in ("Furnace Pulse","Winter Pattern"):assert len(selected)<=4
    if a=="Unbind":assert ts[0].ward==0
    if a=="Folded Ward":assert f.ally_hit(100,1)<100 and f.ally_hit(100,7)==100
    if a=="Heatwake":assert f.ticks==4*len(selected)
    if a=="Mirrored Thread":assert ts[0].distract_until>0
    if a=="Crown of Embers":assert not f.cinders
    return dict(ability=a,level=L,path=PATH[a],allocation=allocation,talents="".join(map(str,talents)),enemy_count=count,layout=layout,selected=len(selected),damage=round(sum(x.damage for x in ts),2),mana_cost=before-f.mana,ticks=f.ticks,threat=round(sum(x.threat for x in ts),2))

class Tests(unittest.TestCase):
    def test_cap_and_separation(self):
        for a in ("Prism Burst","Heatwake","Furnace Pulse","Winter Pattern","Pattern Cascade"):
            r=fixture(a,80,"mixed",(0,0,0,0),5,"cluster")
            self.assertIn(r["selected"],(3,4))
            self.assertLess(fixture(a,80,"mixed",(0,0,0,0),5,"spread")["selected"],r["selected"])
    def test_crown(self):
        f=Fixture(80);x=Target(0,10,10000);m=f.mana
        self.assertFalse(f.cast("Crown of Embers",[x],x)[0]);self.assertEqual(f.mana,m)
        f.cinders=[-21,-3];self.assertFalse(f.cast("Crown of Embers",[x],x)[0])
        f.cinders=[-10,-3];self.assertTrue(f.cast("Crown of Embers",[x],x)[0]);self.assertFalse(f.cinders)
    def test_dispel(self):
        f=Fixture(80);x=Target(0,10,1000,ward=50,ward_dispellable=False);f.cast("Unbind",[x],x);self.assertEqual(x.ward,50)
    def test_distraction(self):
        f=Fixture(80);x=Target(1,10,1000,player=True);f.cast("Mirrored Thread",[x],x);self.assertEqual(x.distract_until,0)
        f=Fixture(80);x=Target(1,10,1000);f.cast("Mirrored Thread",[x],x);self.assertGreater(x.distract_until,1);x.hit(10,2);self.assertEqual(x.distract_until,0)
    def test_range_and_mana(self):
        f=Fixture(80);x=Target(1,26,1000);m=f.mana;self.assertFalse(f.cast("Prism Burst",[x],x)[0]);self.assertEqual(f.mana,m)
        x.x=10;f.mana=0;self.assertFalse(f.cast("Prism Burst",[x],x)[0])
    def test_cooldown(self):
        f=Fixture(80);x=Target(1,10,10000);self.assertTrue(f.cast("Prism Burst",[x],x)[0]);self.assertFalse(f.cast("Prism Burst",[x],x,2)[0])
    def test_chain_distinct_and_dead(self):
        ts=[Target(i,10+i*5,1000) for i in range(4)];ts[1].alive=False
        self.assertEqual([x.id for x in chain(ts,ts[0])],[0])
    def test_ward_floor(self):
        x=Target(1,10,1000,ward=1000);self.assertAlmostEqual(x.hit(100,0),16);self.assertGreater(x.ward,0)
def main():
    p=argparse.ArgumentParser();p.add_argument("--csv",default="mage-utility-results.csv");arg=p.parse_args()
    rows=[]
    for a,(g,*_) in DATA.items():
        for L,allocation,t,n,layout in itertools.product(sorted(set(g+[80])),ALLOCATIONS,itertools.product((0,1),repeat=4),(1,3,5),("cluster","spread")):
            rows.append(fixture(a,L,allocation,t,n,layout))
    with open(arg.csv,"w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    print("scenarios",len(rows),"abilities",len(set(r["ability"] for r in rows)))
    for a in DATA:
        r=fixture(a,80,"mixed",(0,0,0,0),5,"cluster")
        print(a,r["selected"],r["damage"],r["mana_cost"],r["ticks"])
if __name__=="__main__":main()
