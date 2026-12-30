"""Priest active-family balance fixture. Candidate numbers, not game authority."""
from combat_outcomes import roll_site,level_roll
from typed_resistance import CATALOGUE_COMPONENTS,deliver
from action_scaling import component
from dataclasses import dataclass, field
from fractions import Fraction as F
import random
import unittest
from mage_sim import targets, maxmana, roundhalf
from threat_sim import heal_threat

# Rank gates, raw budget seconds, Mana fraction at rank gate, cast seconds, cooldown.
DATA = {
    "Lifeward Bolt": ([1,12,28,48,68],1.8,.065,1.5,0),
    "Gentle Mend": ([2,14,30,50,70],3.4,.065,2.5,0),
    "Urgent Restoration": ([3,16,32,52,72],3.0,.13,1.5,0),
    "Protective Script": ([4,18,34,54,74],0,.10,0,18),
    "Cleanse Affliction": ([6],0,.07,0,8),
    "Lingering Renewal": ([8,24,40,60,78],4.0,.09,0,0),
    "Still Mind": ([12],0,.04,0,30),
    "Binding Ray": ([16,32,52,72],3.5,.12,3,8),
    "Repose": ([20],0,0,4,60),
    "Hearth Prayer": ([30,48,68],2.4,.20,2.5,12),
    "Deep Restoration": ([10,26,46,66],5.0,.10,3,0),
    "Shared Remedy": ([25,45,65],3.0,.16,2,12),
    "Measured Recovery": ([40,60,76],3.4,.09,1.5,8),
    "Restoring Rhythm": ([60,76],4.8,.20,4,30),
    "Life's Refuge": ([80],5.0,.28,0,90),
    "Sheltering Script": ([10,26,46,66],0,.13,0,20),
    "Living Aegis": ([25,45,65],0,.15,3,25),
    "Renewing Shelter": ([40,60,76],2.4,.15,0,25),
    "Hallowed Refuge": ([60,76],0,.18,0,40),
    "Sanctuary Unbroken": ([80],3.0,.28,0,90),
    "Admonishing Ray": ([10,26,46,66],2.3,.10,1.5,6),
    "Weight of Doubt": ([25,45,65],4.0,.12,0,12),
    "Rebuke Thought": ([40,60,76],0,.04,0,15),
    "Piercing Litany": ([60,76],3.5,.15,2,10),
    "Final Reproof": ([80],5.0,.24,2,45),
}
PATHS = {
    "Mender": {"Deep Restoration","Shared Remedy","Measured Recovery","Restoring Rhythm","Life's Refuge"},
    "Sanctuary": {"Sheltering Script","Living Aegis","Renewing Shelter","Hallowed Refuge","Sanctuary Unbroken"},
    "Penitent": {"Admonishing Ray","Weight of Doubt","Rebuke Thought","Piercing Litany","Final Reproof"},
}
COMMON = set(DATA)-set.union(*PATHS.values())
OFFENSE = {"Lifeward Bolt","Binding Ray","Admonishing Ray","Weight of Doubt","Rebuke Thought","Piercing Litany","Final Reproof"}

@dataclass
class Priest:
    level: int
    seed: int = 0
    path: str = "Mender"
    talents: tuple | None = None
    positions: dict = field(default_factory=lambda: {"tank":12,"mage":0,"priest":-2})
    actor_id: str = "priest"
    group: set | None = None
    mana: float = field(init=False)
    maximum: float = field(init=False)
    hp: float = field(init=False)
    maxhp: float = field(init=False)
    rng: random.Random = field(init=False,repr=False)
    ready: dict = field(default_factory=dict)
    uses: dict = field(default_factory=dict)
    hot: dict = field(default_factory=dict)
    wards: dict = field(default_factory=dict)
    echoes: list = field(default_factory=list)
    dots: list = field(default_factory=list)
    marks: dict = field(default_factory=dict)
    afflictions: dict = field(default_factory=dict)
    injured: dict = field(default_factory=dict)
    pending: tuple | None = None
    gcd: int = 0
    still_until: int = 0
    guarded_until: int = 0
    shelter_until: int = 0
    shelter_targets: set | None = None
    healing: float = 0
    overhealing: float = 0
    absorbed: float = 0
    spent: float = 0
    gained: float = 0
    crits: int = 0
    interrupts: int = 0
    cleanses: int = 0
    resisted: int = 0
    hostile_interrupts: int = 0
    consumable_heal_bonus: float = 0.

    def __post_init__(self):
        if self.path not in PATHS:raise ValueError("invalid Priest path")
        if self.talents is not None and (len(self.talents)!=4 or any(t not in (0,1) for t in self.talents)):raise ValueError("invalid talent choices")
        self.maximum = self.mana = maxmana(self.level)
        self.maxhp = self.hp = targets(self.level)[0]
        self.rng = random.Random(self.seed)

    def gate(self,a):
        if a not in COMMON|PATHS[self.path]:return 0
        return max((g for g in DATA[a][0] if g<=self.level),default=0)

    def gain(self,n):
        n=min(n,self.maximum-self.mana)
        self.mana+=n
        self.gained+=n

    def trait(self,path,tier,choice):
        return self.path==path and self.talents is not None and self.level>=(20,35,55,70)[tier] and self.talents[tier]==choice

    def amount(self,a):
        w=DATA[a][1]
        v=roundhalf(.6*targets(self.gate(a))[3]*w)+.4*targets(self.level)[3]*w*component(self,"magic" if a in OFFENSE else "healing")
        if (a=="Urgent Restoration" and self.trait("Mender",0,1) or
            a=="Deep Restoration" and self.trait("Mender",1,0) or
            a=="Restoring Rhythm" and self.trait("Mender",3,0) or
            a=="Renewing Shelter" and self.trait("Sanctuary",2,1) or
            a=="Admonishing Ray" and self.trait("Penitent",0,0) or
            a=="Weight of Doubt" and self.trait("Penitent",2,0)):v*=1.15
        return v*(1+self.consumable_heal_bonus) if a not in OFFENSE else v

    def cost(self,a):
        factor=.80 if a=="Lifeward Bolt" and self.gate(a)>=48 else 1.
        if (a=="Gentle Mend" and self.trait("Mender",0,0) or
            a=="Hearth Prayer" and self.trait("Mender",2,1) or
            a=="Binding Ray" and self.trait("Penitent",0,1)):factor*=.85
        if (a=="Urgent Restoration" and self.trait("Mender",0,1) or
            a=="Restoring Rhythm" and self.trait("Mender",3,0) or
            a=="Sheltering Script" and self.trait("Sanctuary",0,0) or
            a=="Admonishing Ray" and self.trait("Penitent",0,0)):factor*=1.10
        return roundhalf(maxmana(self.gate(a))*DATA[a][2]*factor)

    def absorb(self,t,actor,amount,floor):
        # All wards share a combined floor with Mage and Warrior prevention.
        room=max(0,amount-floor)
        radius=15+(2 if self.trait("Sanctuary",3,1) else 0)
        area=min(room,.12*amount) if t<self.shelter_until and (self.shelter_targets is None or actor in self.shelter_targets) and (self.group is None or actor in self.group) and abs(self.positions[actor]-self.positions[self.actor_id])<=radius else 0
        pool,end=self.wards.get(actor,(0,0))
        n=min(pool,room-area) if t<end else 0
        if n:self.wards[actor]=(pool-n,end)
        self.absorbed+=n+area
        return n+area

    def hurt(self,n):
        self.hp=max(0,self.hp-n)
        if n>0 and self.pending and self.pending[0]=="Repose":
            self.pending=None
            self.interrupts+=1

    def interrupt(self,t):
        if not self.pending:return False
        if t<self.guarded_until:
            self.guarded_until=0
            self.resisted+=1
            return False
        if self.pending[0]=="Living Aegis":
            self.wards.pop(self.pending[1],None)
        self.pending=None
        self.interrupts+=1
        return True

    def start(self,t,a,target,health,mobs):
        """Enforce rank/path, resource, GCD and target before committing a cast."""
        g=self.gate(a)
        if not g or self.pending or t<self.gcd or t<self.ready.get(a,0):return False
        if a in OFFENSE:
            if target not in mobs or target.hp<=0:return False
            if a=="Rebuke Thought" and target.cast_end<=t:return False
            if a=="Final Reproof" and self.marks.get(target.id,0)<=t+8:return False
        elif target not in health or health[target]<=0:return False
        if a=="Cleanse Affliction" and not self.afflictions.get(target):return False
        c=self.cost(a)
        if self.mana<c:return False
        self.mana-=c;self.spent+=c
        self.uses[a]=self.uses.get(a,0)+1
        _,_,_,cast,cd=DATA[a]
        if a=="Deep Restoration" and self.trait("Mender",1,0):cast+=.5
        if a=="Measured Recovery" and self.trait("Mender",3,1):cd-=2
        if a=="Hallowed Refuge" and self.trait("Sanctuary",3,0):cd+=5
        if a=="Rebuke Thought" and self.trait("Penitent",2,1):cd-=3
        if a=="Piercing Litany" and self.trait("Penitent",3,1):cd-=2
        self.ready[a]=t+round(cd*4);self.gcd=t+6
        if cast and a!="Repose" and t<self.still_until:
            self.still_until=0;self.guarded_until=t+round(cast*4)+1
        if a=="Binding Ray":self.channel_landed=level_roll(self,1,"magic",critical=False).landed
        if cast:self.pending=(a,target,t+round(cast*4))
        return True

    def effect(self,t,a,target,health,maximum,tables,mobs,hit):
        def restore(actor,potential,direct):
            if health.get(actor,0)<=0:return
            if direct:
                r=roll_site(self,potential,"healing");potential=r.amount;self.crits+=int(r.critical)
            actual=min(maximum[actor]-health[actor],potential)
            health[actor]+=actual;self.healing+=actual;self.overhealing+=potential-actual
            heal_threat(tables,self.actor_id,actor,F(str(actual)))
        def ward(actor,fraction,duration=8):
            if health.get(actor,0)<=0:return
            if (a=="Sheltering Script" and self.trait("Sanctuary",0,0) or
                a=="Living Aegis" and self.trait("Sanctuary",1,0) or
                a=="Renewing Shelter" and self.trait("Sanctuary",2,0)):fraction*=1.15
            if a=="Protective Script" and self.trait("Sanctuary",0,1):duration+=2
            pool=targets(self.gate(a))[0]*fraction
            old,end=self.wards.get(actor,(0,0))
            if end<=t or pool>=old:self.wards[actor]=(pool,t+4*duration)
        alive=sorted((x for x in health if health[x]>0 and (self.group is None or x in self.group)),key=lambda k:(health[k]/maximum[k],k))
        if a in OFFENSE:
            if target.hp<=0:return
            if a=="Rebuke Thought":
                if target.cast_end>t:
                    target.cast_end=0;target.lock=t+12;self.hostile_interrupts+=1
            elif a=="Weight of Doubt":
                if not level_roll(self,1,"magic",critical=False).landed:return
                self.dots=[d for d in self.dots if d[1] is not target]
                n=6 if self.trait("Penitent",1,0) else 5
                self.dots.extend((t+8*i,target,self.amount(a)/5) for i in range(1,n+1))
                self.marks[target.id]=t+8*n
            elif a=="Final Reproof":
                if self.marks.get(target.id,0)>t:
                    self.marks.pop(target.id,None)
                    for i,e in enumerate(sorted((e for e in mobs if e.hp>0 and abs(e.x-target.x)<=5),key=lambda e:(abs(e.x-target.x),e.id))[:3]):
                        roll=level_roll(self,self.amount(a)*(1 if i==0 else .65),"magic")
                        if roll.landed:deliver(hit,e,roll.amount,CATALOGUE_COMPONENTS["Priest",a])
            else:
                roll=level_roll(self,self.amount(a)*(1+(.30 if self.trait("Penitent",3,0) else .25) if a=="Piercing Litany" and self.marks.get(target.id,0)>t else 1),"magic")
                if roll.landed:deliver(hit,target,roll.amount,CATALOGUE_COMPONENTS["Priest",a])
        elif a=="Cleanse Affliction":self.afflictions.pop(target,None);self.cleanses+=1
        elif a=="Still Mind":self.still_until=t+24+(8 if self.trait("Penitent",1,1) else 0)
        elif a=="Protective Script":ward(target,.15)
        elif a=="Sheltering Script":ward(target,.24)
        elif a=="Living Aegis":ward(target,.26,3)
        elif a=="Renewing Shelter":
            ward(target,.18,6)
            self.echoes.append((t+24,target,self.amount(a)))
        elif a=="Hallowed Refuge":
            self.shelter_until=t+24+(8 if self.trait("Sanctuary",3,0) else 0)
            self.shelter_targets=set(alive[:3]) if self.group is not None else None
        elif a=="Sanctuary Unbroken":
            for x in alive[:3]:ward(x,.20);restore(x,self.amount(a),True)
        elif a=="Lingering Renewal":
            self.hot[target]=[(t+i*8,self.amount(a)/5) for i in range(1,7 if self.trait("Sanctuary",1,1) else 6)]
        elif a=="Shared Remedy":
            for x in [target]+[x for x in alive if x!=target][:2]:
                restore(x,self.amount(a)*(1 if x==target else .6*(1.15 if self.trait("Mender",1,1) else 1)),True)
        elif a in ("Hearth Prayer","Life's Refuge"):
            for x in alive[:3]:restore(x,self.amount(a),True)
        elif a=="Measured Recovery":
            restore(target,self.amount(a)*(1+(.30 if self.trait("Mender",2,0) else .25) if t-self.injured.get(target,-100)<=16 else 1),True)
        elif a in ("Gentle Mend","Urgent Restoration","Deep Restoration"):
            restore(target,self.amount(a),True)

    def tick(self,t,health,maximum,tables,mobs=(),hit=None,offensive=False,allow_cast=True,regen=.01,solo=False):
        if self.hp<=0:return
        self.gain(regen*self.maximum/4)
        def restore(actor,potential):
            if health.get(actor,0)<=0:return
            actual=min(maximum[actor]-health[actor],potential)
            health[actor]+=actual;self.healing+=actual;self.overhealing+=potential-actual
            heal_threat(tables,self.actor_id,actor,F(str(actual)))
        for actor,queue in list(self.hot.items()):
            for tick,n in queue:
                if tick==t:restore(actor,n)
            self.hot[actor]=[(tick,n) for tick,n in queue if tick>t]
        for tick,actor,n in self.echoes:
            if tick==t:restore(actor,n)
        self.echoes=[e for e in self.echoes if e[0]>t]
        for tick,target,n in self.dots:
            if tick==t and hit and target.hp>0:deliver(hit,target,n,CATALOGUE_COMPONENTS["Priest","Weight of Doubt"])
        self.dots=[d for d in self.dots if d[0]>t and d[1].hp>0]
        for actor,queue in list(self.afflictions.items()):
            for tick,n in queue:
                if tick==t and health[actor]>0:
                    loss=n-self.absorb(t,actor,n,.2*n)
                    health[actor]=max(0,health[actor]-loss)
                    if actor==self.actor_id and loss>0 and self.pending and self.pending[0]=="Repose":
                        self.pending=None;self.interrupts+=1
                    self.injured[actor]=t
            self.afflictions[actor]=[(tick,n) for tick,n in queue if tick>t]
        if health.get(self.actor_id,0)<=0:
            self.pending=None;return
        if self.pending:
            a,actor,end=self.pending
            if a=="Repose" and (end-t)%4==0:self.gain(.05*self.maximum)
            elif a=="Restoring Rhythm" and (end-t)%4==0:
                for x in sorted((x for x in health if health[x]>0 and (self.group is None or x in self.group)),key=lambda k:(health[k]/maximum[k],k))[:3]:
                    restore(x,self.amount(a)/4)
            elif a=="Binding Ray" and (end-t)%4==0 and hit and actor.hp>0 and getattr(self,"channel_landed",True):deliver(hit,actor,self.amount(a)/3,CATALOGUE_COMPONENTS["Priest",a])
            elif t==end and a not in ("Living Aegis","Repose","Restoring Rhythm","Binding Ray"):
                self.effect(t,a,actor,health,maximum,tables,mobs,hit)
            if t>=end:self.pending=None
        if self.pending or t<self.gcd or not allow_cast:return
        alive=[a for a in health if health[a]>0]
        if not alive:return
        actor=min(alive,key=lambda a:(health[a]/maximum[a],a))
        ratio=health[actor]/maximum[actor]; injured=sum(health[a]/maximum[a]<.75 for a in alive if self.group is None or a in self.group)
        target=min((e for e in mobs if e.hp>0 and abs(e.x-self.positions[self.actor_id])<=25),key=lambda e:(e.hp,e.id),default=None)
        caster=next((e for e in mobs if e.hp>0 and e.cast_end>t and abs(e.x-self.positions[self.actor_id])<=20),None)
        rot=[]
        def add(names,who=actor):rot.extend((a,who) for a in names)
        if caster and caster.table.victim==self.actor_id and not self.still_until>t:
            add(["Still Mind"],self.actor_id)
        penitent_group=not solo and self.path=="Penitent" and offensive
        if ratio<.45:
            if injured>=2:add(["Life's Refuge","Sanctuary Unbroken"])
            if (solo or penitent_group) and ratio>.28 and self.mana/self.maximum<.40:add(["Gentle Mend"])
            add(["Urgent Restoration"])
        for x in alive:
            if self.afflictions.get(x):add(["Cleanse Affliction"],x)
        if injured>=2:add(["Shared Remedy","Hearth Prayer","Restoring Rhythm","Hallowed Refuge"])
        if ratio<(.45 if solo else .80) and not self.wards.get(actor,(0,0))[0]>0:
            add(["Renewing Shelter","Sheltering Script","Living Aegis","Protective Script"])
        if ratio<(.40 if solo else .65):add(["Measured Recovery","Deep Restoration"])
        if ratio<(.55 if solo else .85) and not self.hot.get(actor):add(["Lingering Renewal"])
        if ratio<(.50 if solo else .85):add(["Gentle Mend","Urgent Restoration"])
        if ratio>.70 and self.mana/self.maximum<(.65 if solo else .45) and (not solo or target is None):add(["Repose"],self.actor_id)
        if offensive and target is not None and (solo or self.path=="Penitent" or ratio>.94):
            if caster:add(["Rebuke Thought"],caster)
            if (solo or penitent_group) and self.mana/self.maximum<.45:add(["Lifeward Bolt"],target)
            if self.path=="Penitent" and self.marks.get(target.id,0)<=t:add(["Weight of Doubt"],target)
            add(["Final Reproof","Piercing Litany","Admonishing Ray","Binding Ray","Lifeward Bolt"],target)
        for a,who in rot:
            # When an ally is injured, retain one legal economical heal's Mana.
            # Interrupts retain their ordinary priority; no damage coefficient changes.
            if (penitent_group and a in OFFENSE and a!="Rebuke Thought" and ratio<.75
                and self.gate(a) and self.gate("Gentle Mend")
                and self.mana-self.cost(a)<self.cost("Gentle Mend")):continue
            if self.start(t,a,who,health,mobs):
                if not DATA[a][3] or a=="Living Aegis":self.effect(t,a,who,health,maximum,tables,mobs,hit)
                break

class Tests(unittest.TestCase):
    def test_ward_floor(self):
        p=Priest(20)
        p.wards["tank"]=(100,8)
        self.assertEqual(p.absorb(1,"tank",70,20),50)
        self.assertEqual(p.absorb(8,"tank",70,20),0)

    def test_effective_heal_and_threat(self):
        from threat_sim import Table
        p=Priest(20)
        health={"tank":99,"priest":100};maximum={"tank":100,"priest":100}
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

    def test_all_active_families(self):
        from types import SimpleNamespace
        from threat_sim import Table
        covered=set()
        for path,extra in PATHS.items():
            for a in sorted(COMMON|extra):
                p=Priest(80,0,path)
                health={"tank":500,"mage":500,"priest":500}
                maximum={x:2000 for x in health}
                table=Table({"tank":F(100)},"tank",eligible=set(health))
                mob=SimpleNamespace(id=0,hp=10000,x=0,cast_end=100,lock=0)
                mobs=[mob]
                def hit(e,n):e.hp-=min(e.hp,n)
                p.afflictions["tank"]=[(80,100)]
                p.marks[0]=100
                if a=="Repose":p.mana=p.maximum/2
                who=mob if a in OFFENSE else "tank"
                self.assertTrue(p.start(1,a,who,health,mobs),a)
                if not DATA[a][3] or a=="Living Aegis":p.effect(1,a,who,health,maximum,[table],mobs,hit)
                p.gcd=1000
                for t in range(2,50):p.tick(t,health,maximum,[table],mobs,hit)
                if a=="Still Mind":self.assertGreater(p.still_until,1)
                elif a=="Rebuke Thought":self.assertEqual(mob.cast_end,0)
                elif a=="Cleanse Affliction":self.assertFalse(p.afflictions.get("tank"))
                elif a=="Repose":self.assertGreater(p.mana,p.maximum/2)
                elif a=="Hallowed Refuge":self.assertGreater(p.shelter_until,1)
                elif a in OFFENSE:self.assertLess(mob.hp,10000,a)
                elif a in ("Protective Script","Sheltering Script","Living Aegis"):self.assertGreater(p.wards["tank"][0],0)
                elif a=="Sanctuary Unbroken":self.assertGreater(p.healing,0);self.assertEqual(len(p.wards),3)
                else:self.assertGreater(p.healing,0,a)
                covered.add(a)
        self.assertEqual(covered,set(DATA))
        self.assertEqual(len(covered),25)

    def test_rank_path_and_no_failed_spend(self):
        p=Priest(9,path="Sanctuary")
        self.assertFalse(p.gate("Sheltering Script"))
        self.assertFalse(p.gate("Deep Restoration"))
        self.assertTrue(p.gate("Gentle Mend"))
        p.mana=0
        self.assertFalse(p.start(1,"Gentle Mend","tank",{"tank":1},[]))
        self.assertEqual(p.spent,0)

    def test_still_mind_one_interrupt(self):
        p=Priest(20)
        health={"tank":500,"priest":500}
        self.assertTrue(p.start(1,"Still Mind","priest",health,[]))
        p.effect(1,"Still Mind","priest",health,health,[],[],None)
        self.assertTrue(p.start(7,"Gentle Mend","tank",health,[]))
        self.assertFalse(p.interrupt(8))
        self.assertTrue(p.interrupt(9))
        self.assertEqual(p.resisted,1)

    def test_talent_candidates(self):
        p=Priest(80,path="Mender",talents=(0,0,0,1))
        q=Priest(80)
        self.assertLess(p.cost("Gentle Mend"),q.cost("Gentle Mend"))
        self.assertGreater(p.amount("Deep Restoration"),q.amount("Deep Restoration"))
        self.assertTrue(p.start(1,"Deep Restoration","tank",{"tank":500},[]))
        self.assertEqual(p.pending[2],15)
        s=Priest(80,path="Sanctuary",talents=(0,0,0,1))
        s.positions["tank"]=14 # distance 16: only wider talent reaches
        s.shelter_until=20
        self.assertGreater(s.absorb(1,"tank",70,20),0)

