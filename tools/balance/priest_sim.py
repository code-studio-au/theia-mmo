"""First-pass Mender healing adapter for the quarter-second party fixture.
Provisional numerical candidates; not runtime authority.
"""
from dataclasses import dataclass, field
from fractions import Fraction as F
import random
from mage_sim import targets, maxmana, roundhalf
from threat_sim import heal_threat

# gates, healing budget in rank-gate raw DPS seconds, Mana fraction, cast seconds, cooldown
DATA = {
    "Gentle Mend": ([2,14,30,50,70], 3.4,.065,2.5,0),
    "Urgent Restoration": ([3,16,32,52,72],3.0,.13,1.5,0),
    "Protective Script": ([4,18,34,54,74],0,.10,0,18),
    "Lingering Renewal": ([8,24,40,60,78],4.0,.09,0,0),
    "Deep Restoration": ([10,26,46,66],5.0,.10,3,0),
    "Repose": ([20],0,0,4,60),
    "Hearth Prayer": ([30,48,68],2.4,.20,2.5,12),
}

@dataclass
class Priest:
    level: int
    seed: int = 0
    mana: float = field(init=False)
    maximum: float = field(init=False)
    hp: float = field(init=False)
    maxhp: float = field(init=False)
    rng: random.Random = field(init=False,repr=False)
    ready: dict = field(default_factory=dict)
    uses: dict = field(default_factory=dict)
    hot: dict = field(default_factory=dict)
    wards: dict = field(default_factory=dict)
    pending: tuple | None = None
    gcd: int = 0
    healing: float = 0
    overhealing: float = 0
    absorbed: float = 0
    spent: float = 0
    gained: float = 0
    crits: int = 0
    interrupts: int = 0

    def __post_init__(self):
        self.maximum = self.mana = maxmana(self.level)
        self.maxhp = self.hp = targets(self.level)[0]
        self.rng = random.Random(self.seed)

    def gate(self,a):
        return max((g for g in DATA[a][0] if g<=self.level),default=0)

    def gain(self,n):
        n=min(n,self.maximum-self.mana)
        self.mana+=n
        self.gained+=n

    def amount(self,a):
        w=DATA[a][1]
        return roundhalf(.6*targets(self.gate(a))[3]*w)+.4*targets(self.level)[3]*w

    def absorb(self,t,actor,amount,floor):
        pool,end=self.wards.get(actor,(0,0))
        if t>=end:return 0
        # Respect floor: ward prevents at most 80% of already resolved incoming damage.
        n=min(pool,max(0,amount-floor))
        self.wards[actor]=(pool-n,end)
        self.absorbed+=n
        return n

    def hurt(self,n):
        self.hp=max(0,self.hp-n)
        if n>0 and self.pending and self.pending[0]=="Repose":
            self.pending=None
            self.interrupts+=1

    def tick(self,t,health,maximum,tables):
        if self.hp<=0:return
        self.gain(.01*self.maximum/4)
        def restore(actor,potential,direct):
            if health[actor]<=0:return
            if direct and self.rng.random()<.05:
                potential*=1.5
                self.crits+=1
            actual=min(maximum[actor]-health[actor],potential)
            health[actor]+=actual
            self.healing+=actual
            self.overhealing+=potential-actual
            heal_threat(tables,"priest",actor,F(str(actual)))
        for actor,queue in list(self.hot.items()):
            for tick,n in queue:
                if tick==t:restore(actor,n,False)
            self.hot[actor]=[(tick,n) for tick,n in queue if tick>t]
        if self.pending:
            a,actor,end=self.pending
            if a=="Repose":
                if (end-t)%4==0:self.gain(.05*self.maximum)
            elif t==end:
                if a=="Hearth Prayer":
                    for member in sorted(health,key=lambda k:(health[k]/maximum[k],k))[:3]:
                        restore(member,self.amount(a),True)
                else:restore(actor,self.amount(a),True)
            if t>=end:self.pending=None
        if self.pending or t<self.gcd:return
        alive=[a for a in health if health[a]>0]
        if not alive:return
        actor=min(alive,key=lambda a:(health[a]/maximum[a],a))
        ratio=health[actor]/maximum[actor]
        rot=[]
        if ratio<.45:rot+=["Urgent Restoration"]
        if sum(health[a]/maximum[a]<.75 for a in alive)>=2:rot+=["Hearth Prayer"]
        if ratio<.75 and not self.wards.get(actor,(0,0))[0]>0:rot+=["Protective Script"]
        if ratio<.65:rot+=["Deep Restoration"]
        if ratio<.85 and not self.hot.get(actor):rot+=["Lingering Renewal"]
        if ratio<.85:rot+=["Gentle Mend","Urgent Restoration"]
        if ratio>.7 and self.mana/self.maximum<.45:rot+=["Repose"]
        for a in rot:
            g=self.gate(a)
            if not g or t<self.ready.get(a,0):continue
            _,_,frac,cast,cd=DATA[a]
            cost=roundhalf(maxmana(g)*frac)
            if self.mana<cost:continue
            self.mana-=cost;self.spent+=cost
            self.uses[a]=self.uses.get(a,0)+1
            self.gcd=t+6;self.ready[a]=t+round(cd*4)
            if cast:self.pending=(a,actor,t+round(cast*4))
            elif a=="Protective Script":
                self.wards[actor]=(.15*targets(g)[0],t+32)
            elif a=="Lingering Renewal":
                self.hot[actor]=[(t+i*8,self.amount(a)/5) for i in range(1,6)]
            break

import unittest

class Tests(unittest.TestCase):
    def test_ward_floor(self):
        p=Priest(20)
        p.wards["tank"]=(100,8)
        self.assertEqual(p.absorb(1,"tank",70,20),50)
        self.assertEqual(p.absorb(8,"tank",70,20),0)

    def test_effective_heal_and_threat(self):
        from threat_sim import Table
        p=Priest(20)
        health={"tank":99,"priest":100}
        maximum={"tank":100,"priest":100}
        table=Table({"tank":F(100)},"tank",eligible={"tank","priest"})
        p.pending=("Gentle Mend","tank",1)
        p.tick(1,health,maximum,[table])
        self.assertEqual(p.healing,1)
        self.assertGreater(p.overhealing,0)
        self.assertEqual(table.threat["priest"],F(1,2))
        self.assertEqual(health["tank"],100)

    def test_repose_interrupt(self):
        p=Priest(20)
        p.pending=("Repose","priest",16)
        p.hurt(10)
        self.assertIsNone(p.pending)
        self.assertEqual(p.interrupts,1)
