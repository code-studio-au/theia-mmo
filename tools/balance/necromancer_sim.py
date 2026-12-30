"""Provisional Necromancer active-family fixture, not runtime minion authority."""
from combat_outcomes import roll_site
from typed_resistance import CATALOGUE_COMPONENTS,deliver
from action_scaling import component
from dataclasses import dataclass,field
from collections import Counter
import random
from mage_sim import targets,maxmana,roundhalf

# rank gates, damage budget seconds, mana fraction, essence cost, cooldown seconds
DATA={
"Grave Dart":([1,12,28,48,68],2.4,.055,0,2),
"Mortality Mark":([2,14,30,50,70],0,.025,0,8),
"Bone Splinter":([3,16,32,52,72],2.6,0,20,4),
"Wither":([4,18,34,54,74],4.4,.065,0,10),
"Grave Ward":([6],0,0,20,20),
"Raise Husk":([8],0,.08,20,12),
"Reclaim Remains":([12,28,48,68],0,0,0,12),
"Pall of Ash":([16,32,52,72],0,.035,0,15),
"Sever Link":([20],0,.025,0,15),
"Grave Release":([30,48,68],3.5,0,25,8),
"Marrow Sentinel":([10,26,46,66],0,.09,25,12),
"Marrow Command":([25,45,65],3.5,0,20,8),
"Mend Frame":([40,60,76],0,.045,0,15),
"Bone Phalanx":([60,76],0,.09,30,30),
"Procession of Bone":([80],0,.05,20,45),
"Rotting Sigil":([10,26,46,66],5.0,.075,0,10),
"Ashen Fever":([25,45,65],4.0,.065,0,10),
"Blight Echo":([40,60,76],0,0,20,12),
"Decay Ring":([60,76],3.5,.09,0,18),
"Lasting Ruin":([80],4.6,.04,25,40),
"Ossuary Guard":([10,26,46,66],0,0,25,22),
"Grave Bind":([25,45,65],2.0,.04,0,8),
"Hollow Shell":([40,60,76],0,0,0,25),
"Pallkeeper":([60,76],0,.065,0,20),
"Stillness Rite":([80],3.4,.07,25,40),
}
PATHS={
"Bonecaller":{"Marrow Sentinel","Marrow Command","Mend Frame","Bone Phalanx","Procession of Bone"},
"Plaguewright":{"Rotting Sigil","Ashen Fever","Blight Echo","Decay Ring","Lasting Ruin"},
"Mortuary":{"Ossuary Guard","Grave Bind","Hollow Shell","Pallkeeper","Stillness Rite"},
}
COMMON=set(DATA)-set.union(*PATHS.values())
SELF={"Grave Ward","Raise Husk","Reclaim Remains","Marrow Sentinel","Mend Frame","Bone Phalanx","Procession of Bone","Ossuary Guard","Hollow Shell"}
DOTS={"Wither","Rotting Sigil","Ashen Fever"}
POWER={"Bonecaller":.76,"Plaguewright":.73,"Mortuary":.76}

@dataclass
class Construct:
    kind:str
    hp:float
    maximum:float
    expiry:int
    next_attack:int
    paid:int
    contributed:bool=False
@dataclass
class Dot:
    target:object
    name:str
    value:float
    remaining:int
    next_tick:int
    intensified:bool=False

@dataclass
class Necromancer:
    level:int
    path:str
    actor_id:str="necromancer"
    seed:int=0
    talents:tuple|None=None
    x:float=0.
    mana:float=field(init=False)
    maximum:float=field(init=False)
    gained:float=0.
    spent:float=0.
    essence:int=0
    essence_gained:int=0
    essence_spent:int=0
    ready:dict=field(default_factory=dict)
    uses:Counter=field(default_factory=Counter)
    marks:dict=field(default_factory=dict)
    resolved:set=field(default_factory=set)
    dots:list=field(default_factory=list)
    constructs:list=field(default_factory=list)
    slows:dict=field(default_factory=dict)
    controlled:dict=field(default_factory=dict)
    ring:tuple|None=None
    ward:tuple=(0.,0)
    absorbed:float=0.
    summon_damage:float=0.
    summon_healed:float=0.
    procession:int=0
    gcd:int=0
    interrupts:int=0
    misses:int=0
    rng:random.Random=field(init=False,repr=False)
    def __post_init__(self):
        if self.path not in PATHS:raise ValueError("invalid Necromancer path")
        if self.talents is not None and (len(self.talents)!=4 or any(x not in (0,1) for x in self.talents)):raise ValueError("invalid talents")
        self.maximum=self.mana=float(maxmana(self.level));self.rng=random.Random(self.seed)
    def trait(self,p,i,c):return self.path==p and self.talents is not None and self.level>=(20,35,55,70)[i] and self.talents[i]==c
    def gate(self,a):return max((g for g in DATA[a][0] if g<=self.level),default=0) if a in COMMON|PATHS[self.path] else 0
    def gain(self,n):
        n=min(n,self.maximum-self.mana);self.mana+=n;self.gained+=n
    def gain_essence(self,n):
        n=min(n,100-self.essence);self.essence+=n;self.essence_gained+=n
    def cost_cd(self,a):
        _,_,m,e,cd=DATA[a]
        for p,i,c,b,delta in [("Bonecaller",3,1,"Mend Frame",-.01),("Plaguewright",1,0,"Ashen Fever",.015),("Plaguewright",1,1,"Ashen Fever",-.015)]:
            if a==b and self.trait(p,i,c):m+=delta
        for p,i,c,b,delta in [("Bonecaller",1,0,"Marrow Command",5),("Bonecaller",1,1,"Marrow Command",-5),
          ("Plaguewright",2,0,"Blight Echo",5),("Plaguewright",2,1,"Blight Echo",-5),
          ("Mortuary",0,0,"Ossuary Guard",5),("Mortuary",1,0,"Ossuary Guard",-5)]:
            if a==b and self.trait(p,i,c):e+=delta
        for p,i,c,b,delta in [("Bonecaller",2,0,"Marrow Command",-2),("Bonecaller",3,0,"Bone Phalanx",5),
          ("Plaguewright",3,1,"Decay Ring",5),("Mortuary",1,1,"Grave Bind",3),("Mortuary",2,0,"Hollow Shell",5),("Mortuary",2,1,"Sever Link",-3)]:
            if a==b and self.trait(p,i,c):cd+=delta
        return roundhalf(m*maxmana(self.gate(a))),e,cd
    def amount(self,a):
        w=DATA[a][1];v=(roundhalf(.6*targets(self.gate(a))[3]*w)+.4*targets(self.level)[3]*w*component(self,"magic"))*POWER[self.path]
        for p,i,c,b in [("Bonecaller",1,0,"Marrow Command"),("Plaguewright",0,0,"Rotting Sigil"),("Plaguewright",1,0,"Ashen Fever")]:
            if a==b and self.trait(p,i,c):v*=1.15
        return v
    def strike(self,t,e,n,hit,summon=False,periodic=False,ability=None):
        if e.hp<=0:return 0.
        if not periodic:
            r=roll_site(self,n,"magic")
            if not r.landed:self.misses+=1;return 0.
            n=r.amount
        actual=deliver(hit,e,n,CATALOGUE_COMPONENTS["Necromancer",ability]) if ability else hit(e,n)
        if actual>0 and t<self.marks.get(e.id,0) and e.id not in self.resolved:
            self.resolved.add(e.id);self.gain_essence(30 if self.trait("Bonecaller",0,0) else 25)
        if summon:self.summon_damage+=actual
        return actual
    def expendable(self):return next((c for c in self.constructs if c.kind in ("husk","phalanx")),None)
    def primary(self):return next((c for c in self.constructs if c.kind!="phalanx"),None)
    def new_construct(self,t,kind,paid,duration):
        hp=targets(self.level)[0]*({"husk":.25,"sentinel":.5,"phalanx":.18}[kind])
        self.constructs.append(Construct(kind,hp,hp,t+duration*4,t+8,paid))
    def set_ward(self,t,n):
        if t<self.ward[1]:n=max(n,self.ward[0])
        self.ward=(n,t+32)
    def absorb(self,t,n,floor=0.):
        if t>=self.ward[1]:return 0.
        n=min(n*.8,self.ward[0],max(0.,n-floor));self.ward=(self.ward[0]-n,self.ward[1]);self.absorbed+=n;return n
    def minion_injure(self,n):
        for c in self.constructs:c.hp=max(0,c.hp-n)
        self.constructs=[c for c in self.constructs if c.hp>0]
    def apply(self,t,a,e,mobs,hit):
        if not self.gate(a) or t<self.gcd or t<self.ready.get(a,0):return False
        if a not in SELF and (e not in mobs or e.hp<=0 or abs(e.x-self.x)>30):return False
        if a=="Mortality Mark" and t<self.marks.get(e.id,0):return False
        if a in ("Grave Release","Lasting Ruin") and t>=self.marks.get(e.id,0):return False
        owned=[d for d in self.dots if d.target is e]
        if a=="Ashen Fever" and not any(d.name=="Rotting Sigil" for d in owned):return False
        if a=="Blight Echo" and not any(not d.intensified for d in owned):return False
        if a=="Lasting Ruin" and len(owned)<2:return False
        if a=="Sever Link" and e.cast_end<=t:return False
        if a=="Raise Husk" and self.primary():return False
        if a=="Marrow Sentinel" and (not self.primary() or self.primary().kind!="husk"):return False
        if a in ("Reclaim Remains","Hollow Shell") and not self.expendable():return False
        if a=="Marrow Command" and not self.constructs:return False
        if a=="Mend Frame" and not any(c.hp<c.maximum for c in self.constructs):return False
        if a=="Bone Phalanx" and (len(self.constructs)>=3 or not self.primary()):return False
        if a=="Procession of Bone" and not self.constructs:return False
        mana,ess,cd=self.cost_cd(a)
        if self.mana<mana or self.essence<ess:return False
        self.mana-=mana;self.spent+=mana;self.essence-=ess;self.essence_spent+=ess;self.gcd=t+6;self.ready[a]=t+4*cd;self.uses[a]+=1
        if a=="Mortality Mark":self.marks[e.id]=t+32;self.resolved.discard(e.id);return True
        if a=="Raise Husk":self.new_construct(t,"husk",ess,30);return True
        if a=="Marrow Sentinel":
            self.constructs.remove(self.primary());self.new_construct(t,"sentinel",ess,36);return True
        if a=="Bone Phalanx":
            slots=3-len(self.constructs);duration=20 if self.trait("Bonecaller",3,0) else 15
            for _ in range(slots):self.new_construct(t,"phalanx",ess//slots,duration)
            return True
        if a=="Reclaim Remains":
            c=self.expendable();self.constructs.remove(c);self.gain_essence(min(c.paid//2,10 if self.trait("Bonecaller",0,1) else 8));return True
        if a=="Procession of Bone":self.procession=t+40;return True
        if a=="Mend Frame":
            c=min(self.constructs,key=lambda c:c.hp/c.maximum);n=min(c.maximum-c.hp,.30*c.maximum*(1.15 if self.trait("Bonecaller",2,1) else 1));c.hp+=n;self.summon_healed+=n;return True
        if a in ("Grave Ward","Ossuary Guard","Hollow Shell"):
            if a=="Hollow Shell":self.constructs.remove(self.expendable())
            pct={"Grave Ward":.13,"Ossuary Guard":.19,"Hollow Shell":.17}[a]
            # Early finite ward budget: no additional charges, duration or resource awards.
            if a in ("Grave Ward","Ossuary Guard") and 10<=self.level<25:pct+=.05*(25-self.level)/15
            n=targets(self.level)[0]*pct
            if (a=="Grave Ward" and self.trait("Mortuary",3,0) or a=="Ossuary Guard" and self.trait("Mortuary",0,0) or a=="Hollow Shell" and self.trait("Mortuary",2,0)):n*=1.15
            self.set_ward(t,n);return True
        if a=="Sever Link":e.cast_end=0;e.lock=t+12;self.interrupts+=1;return True
        if a in ("Pall of Ash","Pallkeeper","Stillness Rite"):
            radius=7 if a=="Pallkeeper" and self.trait("Mortuary",3,1) else 5
            for m in sorted((m for m in mobs if m.hp>0 and abs(m.x-e.x)<=radius),key=lambda m:(m is not e,m.id))[:3]:
                if not m.boss:
                    self.slows[m.id]=t+(28 if a=="Pall of Ash" and self.trait("Mortuary",0,1) else 20)
                    if a!="Pall of Ash":self.controlled[m.id]=t+8
                if a=="Stillness Rite":self.strike(t,m,self.amount(a)*(1 if m is e else .5),hit,ability=a)
            return True
        if a in DOTS:
            if not roll_site(self,1,"magic",critical=False).landed:self.misses+=1;return True
            self.dots=[d for d in self.dots if not (d.target is e and d.name==a)]
            # One effect per owner, family, target; bounded at three targets per family.
            same=[d for d in self.dots if d.name==a]
            if len(same)>=3:self.dots.remove(min(same,key=lambda d:d.remaining))
            n=6 if a=="Wither" and self.trait("Plaguewright",0,1) else 5
            self.dots.append(Dot(e,a,self.amount(a)/5,n,t+8));return True
        if a=="Blight Echo":
            d=max((d for d in owned if not d.intensified),key=lambda d:d.remaining*d.value)
            d.value*=1.4 if self.trait("Plaguewright",2,0) else 1.25;d.intensified=True;return True
        if a=="Decay Ring":
            self.ring=(e.x,t+8,6 if self.trait("Plaguewright",3,1) else 5,self.amount(a)/5);return True
        n=self.amount(a)
        if a=="Marrow Command":
            c=max(self.constructs,key=lambda c:c.hp)
            actual=self.strike(t,e,n*(1.2 if t<self.procession else 1),hit,True,ability=a);c.contributed|=actual>0;return True
        if a=="Lasting Ruin":n*=1+.10*min(3,len(owned))
        actual=self.strike(t,e,n,hit,ability=a)
        if a=="Grave Bind" and actual>0 and not e.boss:self.slows[e.id]=t+(28 if self.trait("Mortuary",1,1) else 20)
        return True
    def tick(self,t,hp,hmax,mobs,hit,coordinated=True,solo=False):
        if hp<=0:return
        self.gain((.013+getattr(self,"gear_regen_delta",0))*self.maximum/4)
        live=[e for e in mobs if e.hp>0 and abs(e.x-self.x)<=30]
        target=min(live,key=lambda e:(e.boss,e.hp,e.id),default=None)
        for c in list(self.constructs):
            if c.hp<=0:self.constructs.remove(c);continue
            if t>=c.expiry:
                self.constructs.remove(c)
                if c.contributed:self.gain_essence(min(4,c.paid//4))
                continue
            if target and t>=c.next_attack:
                c.next_attack=t+8
                n=targets(self.level)[3]*{"husk":.43,"sentinel":.78,"phalanx":.35}[c.kind]*POWER[self.path]*component(self,"companion_magic")
                actual=self.strike(t,target,n*(1.2 if t<self.procession else 1),hit,True,ability="construct autoattack");c.contributed|=actual>0
        for d in list(self.dots):
            if d.target.hp<=0 or d.remaining<=0:self.dots.remove(d);continue
            if t==d.next_tick:
                self.strike(t,d.target,d.value,hit,periodic=True,ability=d.name);d.remaining-=1;d.next_tick+=8
                if d.remaining<=0:self.dots.remove(d)
        if self.ring:
            x,next_tick,left,n=self.ring
            if t==next_tick:
                radius=7 if self.trait("Plaguewright",3,0) else 5
                for e in sorted((e for e in live if abs(e.x-x)<=radius),key=lambda e:e.id)[:3]:self.strike(t,e,n,hit,periodic=True,ability="Decay Ring")
                self.ring=(x,t+8,left-1,n) if left>1 else None
        if not target or t<self.gcd:return
        rot=[]
        def add(*names,e=target):rot.extend((a,e) for a in names)
        casting=next((e for e in live if e.cast_end>t),None)
        if coordinated and casting:add("Sever Link",e=casting)
        if solo and len(live)>1 and self.level<=24 and self.path=="Bonecaller" and not self.primary() and hp/hmax>.35:
            add("Raise Husk",e=None)
        if hp/hmax<(.75 if solo and len(live)>1 and self.level<=24 and self.path=="Mortuary" else .55) and (t>=self.ward[1] or self.ward[0]<=0):
            add("Ossuary Guard","Hollow Shell","Grave Ward",e=None)
        if t>=self.marks.get(target.id,0):add("Mortality Mark")
        if not self.primary() and (self.path=="Bonecaller" or hp/hmax<.65):add("Raise Husk",e=None)
        if self.path=="Bonecaller":
            if self.primary() and self.primary().kind=="husk":add("Marrow Sentinel",e=None)
            if any(c.hp<c.maximum*.6 for c in self.constructs):add("Mend Frame",e=None)
            add("Bone Phalanx","Procession of Bone",e=None);add("Marrow Command")
        if self.path=="Plaguewright":
            if len(live)>1:add("Decay Ring")
            add("Lasting Ruin","Blight Echo")
            for a in ("Rotting Sigil","Ashen Fever"):
                if not any(d.target is target and d.name==a for d in self.dots):add(a)
        if self.path=="Mortuary" and len(live)>1:add("Stillness Rite","Pallkeeper","Grave Bind")
        if target.hp>targets(self.level)[3]*4 and not any(d.target is target and d.name=="Wither" for d in self.dots):add("Wither")
        add("Grave Release","Bone Splinter","Grave Dart")
        for a,e in rot:
            if self.apply(t,a,e,mobs,hit):break
    def check(self):
        assert 0<=self.essence<=100 and self.essence_gained-self.essence_spent==self.essence
        assert 0<=self.mana<=self.maximum+1e-9 and abs(self.maximum+self.gained-self.spent-self.mana)<1e-6
        assert len(self.constructs)<=3 and sum(c.kind!="phalanx" for c in self.constructs)<=1
        assert all(0<c.hp<=c.maximum for c in self.constructs)

