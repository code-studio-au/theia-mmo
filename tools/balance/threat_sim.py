"""Standalone synthetic threat-event simulator, not World combat authority."""
from dataclasses import dataclass,field
from fractions import Fraction as F
import argparse, csv, itertools, unittest
from warrior_sim import targets

@dataclass
class Table:
    threat: dict=field(default_factory=dict)
    victim: str|None=None
    forced: str|None=None
    until: int=0
    eligible: set=field(default_factory=set)
    melee: set=field(default_factory=set)
    def add(self,actor,amount):
        if amount<0: raise ValueError("negative threat")
        if actor not in self.eligible: raise ValueError("ineligible actor")
        if amount: self.threat[actor]=self.threat.get(actor,F(0))+amount
    def select(self,t):
        live=self.eligible & self.threat.keys()
        if self.forced in self.eligible and t<self.until:
            self.victim=self.forced;return self.victim
        self.forced=None
        if self.victim not in live:
            self.victim=min(live,key=lambda a:(-self.threat[a],a)) if live else None
        elif self.victim is not None:
            old=self.threat[self.victim]
            qualify=[a for a in live if a!=self.victim and self.threat[a]*100>old*(110 if a in self.melee else 130)]
            if qualify:self.victim=min(qualify,key=lambda a:(-self.threat[a],a))
        return self.victim
    def taunt(self,actor,t,immune=False):
        if immune or actor not in self.eligible or actor==self.victim: return False
        self.threat[actor]=max(self.threat.get(actor,F(0)),max((v for k,v in self.threat.items() if k in self.eligible),default=F(0))+1)
        self.forced=actor;self.until=t+3;self.victim=actor
        return True
    def drop(self,actor,percentage):
        if not 0<=percentage<=100: raise ValueError("invalid drop")
        if actor in self.threat:self.threat[actor]*=F(100-percentage,100)
    def remove(self,actor):
        self.eligible.discard(actor);self.threat.pop(actor,None)
        if self.forced==actor:self.forced=None
        if self.victim==actor:self.victim=None

def damage_threat(table,actor,actual_loss,role=F(1),ability=F(1),talent=F(1)):
    if actual_loss<0: raise ValueError("negative loss")
    table.add(actor,F(actual_loss)*role*ability*talent)

def heal_threat(tables,healer,target,actual_restore):
    if actual_restore<0:raise ValueError("negative restoration")
    relevant=[m for m in tables if target in m.threat and target in m.eligible and healer in m.eligible]
    if relevant:
        each=F(actual_restore,2*len(relevant))
        for m in relevant:m.add(healer,each)

def fixture(level,count,tank_multiplier,burst=False,spread=False,talent=True,taunt=True):
    # Fixed 60s event stream of already-resolved synthetic damage/healing amounts.
    # Dummy targets never die; not an encounter-DPS or HP simulation.
    d=round(targets(level)[1]/targets(level)[2],2)
    d=max(1,round(d))
    actors={"tank","melee","ranged","healer"}
    tables=[Table(eligible=set(actors),melee={"tank","melee"}) for _ in range(count)]
    # Tank opens on first mob; body pull may establish a zero entry on others.
    for m in tables:
        m.threat["tank"]=F(0);m.victim="tank"
    tank_seconds=0;off_seconds=0;healer_seconds=0;switches=0;taunts=0;minimum=None
    role=F(str(tank_multiplier))
    next_taunt=0
    for t in range(60):
        prior=[m.victim for m in tables]
        for i,m in enumerate(tables):
            # Assumed threat events, NOT modeled Warrior rotation:
            # tank delivers 80% reference DPS budget pooled across enemies.
            base=round(d*.8/count)
            special=(t%5==0 and i==0)
            damage_threat(m,"tank",base,role,F(2) if special else F(1),F(115,100) if special and talent and level>=20 else F(1))
            if t%60==0 and count>1 and level>=60:
                # one bounded flat pulse per NPC; not multiplied as damage
                m.add("tank",F(round(d*.5)))
            if t>=3:
                melee_target=1 if spread and count>1 else 0
                if i==melee_target:
                    damage_threat(m,"melee",round(d*1.1*(2 if burst and 8<=t<13 else 1)))
                if i==0:
                    damage_threat(m,"ranged",round(d*1.05*(2 if burst and 8<=t<13 else 1)))
        if t>=2:
            heal_threat(tables,"healer","tank",round(d*.75))
        for m in tables: m.select(t)
        if taunt and level>=6 and t>=next_taunt:
            for m in tables:
                if m.victim!="tank" and m.taunt("tank",t):
                    next_taunt=t+15;taunts+=1;break
        for m,before in zip(tables,prior):
            if m.victim!=before:switches+=1
            if m.victim=="tank":tank_seconds+=1
            else:off_seconds+=1
            if m.victim=="healer":healer_seconds+=1
            if m.threat.get("tank",0)>0:
                margin=m.threat["tank"]/max(m.threat.values())
                minimum=margin if minimum is None else min(minimum,margin)
    return dict(level=level,enemies=count,tank_multiplier=tank_multiplier,burst=burst,spread=spread,
                holding_threat=talent,taunt=taunt,tank_pct=round(100*tank_seconds/(60*count),2),
                off_tank_seconds=off_seconds,healer_seconds=healer_seconds,switches=switches,taunts=taunts,
                min_tank_to_highest_pct=round(float(minimum or 0)*100,2))

class Tests(unittest.TestCase):
    def table(self):return Table({"tank":F(100),"melee":F(110),"ranged":F(130)},"tank",eligible={"tank","melee","ranged","healer","pet"},melee={"tank","melee"})
    def test_thresholds(self):
        t=self.table();self.assertEqual(t.select(0),"tank");t.add("melee",F(1));self.assertEqual(t.select(0),"melee")
        t=self.table();t.add("ranged",F(1));self.assertEqual(t.select(0),"ranged")
    def test_reach(self):
        t=self.table();t.melee.add("ranged");self.assertEqual(t.select(0),"ranged")
    def test_heal_split(self):
        a,b=self.table(),self.table();heal_threat([a,b],"healer","tank",100)
        self.assertEqual(a.threat["healer"]+b.threat["healer"],50)
        heal_threat([a,b],"healer","tank",0);self.assertEqual(a.threat["healer"],25)
    def test_taunt(self):
        t=self.table();self.assertFalse(t.taunt("tank",0));self.assertTrue(t.taunt("melee",0))
        self.assertEqual(t.threat["melee"],131);t.add("ranged",F(200))
        self.assertEqual(t.select(2),"melee");self.assertEqual(t.select(3),"ranged")
        self.assertFalse(t.taunt("tank",4,immune=True))
    def test_drop_and_remove(self):
        t=self.table();t.drop("ranged",50);self.assertEqual(t.threat["ranged"],65);t.remove("tank");self.assertEqual(t.select(0),"melee")
    def test_contributions(self):
        t=self.table();damage_threat(t,"pet",100,F(3,2),F(2),F(115,100))
        self.assertEqual(t.threat["pet"],345);self.assertEqual(t.threat["tank"],100)
    def test_replay(self):
        self.assertEqual(fixture(80,3,1.75,True,True),fixture(80,3,1.75,True,True))

def main():
    p=argparse.ArgumentParser();p.add_argument("--csv",default="threat-results.csv");a=p.parse_args()
    rows=[fixture(*args) for args in itertools.product((10,20,40,60,80),(1,3),(1.0,1.3,1.5,1.75,2.0),(False,True),(False,True),(False,True),(False,True))]
    with open(a.csv,"w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    print("cases",len(rows))
    for count in (1,3):
        for multiplier in (1.0,1.3,1.5,1.75,2.0):
            print(fixture(80,count,multiplier,True,True))
if __name__=="__main__":main()
