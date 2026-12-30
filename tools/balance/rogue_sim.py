"""Rogue active-family prototype; not runtime combat authority."""
from combat_outcomes import roll_site
from typed_resistance import CATALOGUE_COMPONENTS,deliver
from action_scaling import component,weapon_ticks,weapon_ratio,record_auto
from dataclasses import dataclass,field
from collections import Counter
from fractions import Fraction as F
import random,unittest
from mage_sim import targets,roundhalf

# gates, total raw damage budget seconds, Guile cost, Guile gain, cooldown seconds
DATA={
"Quick Cut":([1,12,28,48,68],1.65,0,22,4),
"Conceal":([2],0,0,0,12),
"Needle Thrust":([3,16,32,52,72],2.4,30,0,5),
"Bleeding Edge":([4,18,34,54,74],3.6,30,0,8),
"Distracting Tap":([6],0,0,0,15),
"Twin Feint":([8,24,40,60,78],2.0,0,24,8),
"Smoke Screen":([12],0,15,0,30),
"Hampering Cut":([16,32,52,72],1.8,20,0,8),
"Break Pursuit":([20],0,10,0,30),
"Finishing Stroke":([30,48,68],3.4,45,0,8),
"Duskwound":([10,26,46,66],3.2,0,0,15),
"Silent Mark":([25,45,65],0,0,0,15),
"Veiled Passage":([40],0,0,0,45),
"Shadowed Edge":([60,76],3.6,40,0,10),
"Nightfall Strike":([80],4.5,40,0,40),
"Twin Rake":([10,26,46,66],2.25,0,30,6),
"Open Wound":([25,45,65],3.0,20,0,6),
"Crossing Blades":([40,60,76],3.5,40,0,8),
"Relentless Cut":([60,76],3.2,35,0,10),
"Final Cut":([80],4.5,45,0,40),
"Tripline":([10,26,46,66],0,0,0,18),
"Stinging Vial":([25,45,65],2.2,25,0,10),
"Unsettle":([40],0,15,0,25),
"Shattering Trick":([60,76],3.1,30,0,10),
"Snarecraft Finale":([80],4.0,40,0,40),
}
PATHS={
"Nightblade":{"Duskwound","Silent Mark","Veiled Passage","Shadowed Edge","Nightfall Strike"},
"Cutthroat":{"Twin Rake","Open Wound","Crossing Blades","Relentless Cut","Final Cut"},
"Saboteur":{"Tripline","Stinging Vial","Unsettle","Shattering Trick","Snarecraft Finale"},
}
COMMON=set(DATA)-set.union(*PATHS.values())
SELF={"Conceal","Veiled Passage","Smoke Screen","Break Pursuit"}
BUILDERS={"Quick Cut","Twin Feint","Twin Rake"}
POWER={"Nightblade":.80,"Cutthroat":.70,"Saboteur":.80}

@dataclass
class Wound:
    target:object
    name:str
    tick:float
    remaining:int
    next_tick:int
    total_ticks:int

@dataclass
class Rogue:
    level:int
    path:str
    actor_id:str="rogue"
    seed:int=0
    talents:tuple|None=None
    x:float=12.
    rng:random.Random=field(init=False,repr=False)
    guile:int=0
    gained:int=0
    spent:int=0
    missed:int=0
    crits:int=0
    interrupts:int=0
    ready:dict=field(default_factory=dict)
    uses:Counter=field(default_factory=Counter)
    dots:list=field(default_factory=list)
    marks:dict=field(default_factory=dict)
    slow:dict=field(default_factory=dict)
    trapped:dict=field(default_factory=dict)
    trap:tuple|None=None
    vial:dict=field(default_factory=dict)
    controlled:dict=field(default_factory=dict)
    opener:dict=field(default_factory=dict)
    finisher:dict=field(default_factory=dict)
    stealth_until:int=0
    smoke_until:int=0
    speed_until:int=0
    snared_until:int=0
    gcd:int=0
    next_auto:int=8
    def __post_init__(self):
        if self.path not in PATHS:raise ValueError("invalid Rogue path")
        if self.talents is not None and (len(self.talents)!=4 or any(x not in (0,1) for x in self.talents)):raise ValueError("invalid talents")
        self.rng=random.Random(self.seed)
    def trait(self,p,i,c):return self.path==p and self.talents is not None and self.level>=(20,35,55,70)[i] and self.talents[i]==c
    def gate(self,a):return max((g for g in DATA[a][0] if g<=self.level),default=0) if a in COMMON|PATHS[self.path] else 0
    def gain(self,n):
        n=min(n,100-self.guile);self.guile+=n;self.gained+=n
    def amount(self,a):
        w=DATA[a][1];v=(roundhalf(.6*targets(self.gate(a))[3]*w)+.4*targets(self.level)[3]*w*component(self,"physical"))*POWER[self.path]
        bonus=(a=="Duskwound" and self.trait("Nightblade",0,0) or a=="Needle Thrust" and self.trait("Nightblade",2,0) or
               a=="Bleeding Edge" and self.trait("Cutthroat",0,0) or a=="Twin Rake" and self.trait("Cutthroat",1,1) or
               a=="Crossing Blades" and self.trait("Cutthroat",2,0) or a=="Relentless Cut" and self.trait("Cutthroat",3,0) or
               a=="Stinging Vial" and self.trait("Saboteur",1,0) or a=="Hampering Cut" and self.trait("Saboteur",2,0) or
               a=="Shattering Trick" and self.trait("Saboteur",3,0))
        return v*1.15 if bonus else v
    def cost_cd(self,a):
        _,_,cost,_,cd=DATA[a]
        if (a=="Needle Thrust" and self.trait("Nightblade",2,0) or a=="Shadowed Edge" and self.trait("Nightblade",3,0) or
            a=="Bleeding Edge" and self.trait("Cutthroat",0,0) or a=="Crossing Blades" and self.trait("Cutthroat",2,0) or
            a=="Stinging Vial" and self.trait("Saboteur",1,0)):cost+=5
        if (a=="Shadowed Edge" and self.trait("Nightblade",3,1) or a=="Crossing Blades" and self.trait("Cutthroat",2,1) or
            a=="Finishing Stroke" and self.trait("Cutthroat",3,1) or a=="Stinging Vial" and self.trait("Saboteur",1,1)):cost-=5
        if a=="Duskwound" and self.trait("Nightblade",0,0) or a=="Shattering Trick" and self.trait("Saboteur",3,0):cd+=3
        if a=="Veiled Passage" and self.trait("Nightblade",2,1) or a=="Unsettle" and self.trait("Saboteur",2,1):cd-=5
        if a=="Distracting Tap" and self.trait("Saboteur",0,1):cd-=3
        return cost,cd
    def apply(self,t,a,target,mobs,hit,in_combat=True):
        """Commit a valid active action; return False on rejected eligibility."""
        if not self.gate(a) or t<self.gcd or t<self.ready.get(a,0):return False
        if a in ("Conceal","Veiled Passage") and in_combat:return False
        if a not in SELF:
            if target not in mobs or target.hp<=0 or abs(target.x-self.x)>(20 if a in ("Silent Mark","Tripline") else 3):return False
            if a=="Duskwound" and t>=self.stealth_until:return False
            if a=="Distracting Tap" and target.cast_end<=t:return False
            if a=="Unsettle" and (getattr(target,"boss",False) or t<self.controlled.get(target.id,0)):return False
            if a=="Shadowed Edge" and t>=self.marks.get(target.id,0):return False
            if a=="Nightfall Strike" and (t>=self.opener.get(target.id,0) or t>=self.marks.get(target.id,0)):return False
            if a in ("Shattering Trick","Snarecraft Finale") and t>=self.trapped.get(target.id,0):return False
            if a=="Final Cut" and (not any(w.target is target and w.name=="Open Wound" for w in self.dots) or t>=self.finisher.get(target.id,0)):return False
        cost,cd=self.cost_cd(a)
        if self.guile<cost:return False
        self.guile-=cost;self.spent+=cost;self.uses[a]+=1;self.gcd=t+6;self.ready[a]=t+round(cd*4)
        if a in ("Conceal","Veiled Passage"):self.stealth_until=t+40;return True
        if a=="Smoke Screen":
            self.smoke_until=t+16
            for e in mobs:e.table.drop(self.actor_id,30)
            return True
        if a=="Break Pursuit":self.snared_until=0;self.speed_until=t+(24 if self.trait("Saboteur",3,1) else 16);return True
        if a=="Silent Mark":
            self.marks[target.id]=t+(56 if self.trait("Nightblade",1,1) else 48);return True
        if a=="Tripline":
            self.trap=(target.x,t+24);return True
        if a=="Distracting Tap":
            target.cast_end=0;target.lock=t+12;self.interrupts+=1;self.stealth_until=0;return True
        if a=="Unsettle":
            self.controlled[target.id]=t+8;target.cast_end=0;self.stealth_until=0;return True
        self.stealth_until=0
        def strike(v):
            if target.hp<=0:return 0.
            r=roll_site(self,v,"physical")
            if not r.landed:self.missed+=1;return 0.
            v=r.amount;self.crits+=int(r.critical)
            if t<self.vial.get(target.id,0):
                v*=1.10;self.vial.pop(target.id,None)
            return deliver(hit,target,v,CATALOGUE_COMPONENTS.get(("Rogue",a),None if a in ("Shattering Trick","Snarecraft Finale") else "physical"))
        v=self.amount(a)
        if a in ("Duskwound","Shadowed Edge") and t<self.marks.get(target.id,0):
            v*=1.25 if a=="Duskwound" and self.trait("Nightblade",1,0) or a=="Shadowed Edge" and self.trait("Nightblade",3,0) else 1.20
        if a in ("Bleeding Edge","Open Wound"):
            # A landed application is required; use a zero-damage hit check, no direct extra hit.
            if not roll_site(self,1,"physical",critical=False).landed:self.missed+=1;return True
            existing=[w for w in self.dots if w.target is target and w.name==a]
            cap=2 if a=="Open Wound" else 1
            if len(existing)>=cap:self.dots.remove(min(existing,key=lambda w:(w.remaining,w.next_tick)))
            n=6 if a=="Open Wound" and self.trait("Cutthroat",1,0) else 5
            self.dots.append(Wound(target,a,v/5,n,t+8,n));return True
        landed=0.
        if a in ("Twin Feint","Twin Rake","Crossing Blades"):
            for i in range(2):
                n=strike(v/2);landed+=n
                if n>0 and a in BUILDERS:
                    self.gain(DATA[a][3]//2)
            if landed>0 and a=="Twin Rake" and self.trait("Cutthroat",0,1):self.gain(6)
        else:
            landed=strike(v)
            if landed>0 and a=="Quick Cut":self.gain(DATA[a][3]+5 if self.trait("Nightblade",0,1) else DATA[a][3])
        if landed>0:
            if a=="Duskwound":self.opener[target.id]=t+48
            if a=="Hampering Cut":self.slow[target.id]=t+24
            if a=="Stinging Vial":self.vial[target.id]=t+24
            if a in ("Finishing Stroke","Crossing Blades","Relentless Cut"):self.finisher[target.id]=t+40
            if a=="Relentless Cut":
                for w in self.dots:
                    if w.target is target and w.name=="Open Wound":w.remaining=w.total_ticks
        return True
    def tick(self,t,hp,hmax,mobs,hit,in_combat=True,offensive=True,coordinated=True):
        if hp<=0:return
        if not in_combat and t%4==0:self.gain(5)
        for w in list(self.dots):
            if w.target.hp<=0 or w.remaining<=0:self.dots.remove(w);continue
            if t==w.next_tick:
                deliver(hit,w.target,w.tick,CATALOGUE_COMPONENTS["Rogue",w.name]);w.remaining-=1;w.next_tick+=8
                if w.remaining<=0:self.dots.remove(w)
        if self.trap:
            x,end=self.trap
            if t>=end:self.trap=None
            else:
                targets_=[e for e in mobs if e.hp>0 and abs(e.x-x)<=2]
                if targets_:
                    e=min(targets_,key=lambda e:e.id);self.trapped[e.id]=t+(40 if self.trait("Saboteur",0,0) else 32)
                    self.slow[e.id]=self.trapped[e.id];self.trap=None
        near=[e for e in mobs if e.hp>0 and abs(e.x-self.x)<=3]
        target=min(near,key=lambda e:(getattr(e,"boss",False),e.hp,e.id),default=None)
        if offensive and target and t>=self.next_auto and t>=self.stealth_until:
            self.next_auto=t+weapon_ticks(self)
            if not roll_site(self,1,"physical",critical=False).landed:self.missed+=1;record_auto(self,t,False)
            else:record_auto(self,t,deliver(hit,target,.85*targets(self.level)[3]*POWER[self.path]*component(self,"physical")*weapon_ratio(self),"physical")>0)
        if t<self.gcd:return
        if not in_combat:
            if self.apply(t,"Conceal",None,mobs,hit,False):return
            if self.apply(t,"Veiled Passage",None,mobs,hit,False):return
        if not target or not offensive:return
        rot=[]
        caster=next((e for e in near if e.cast_end>t),None)
        if caster and coordinated:rot.append(("Distracting Tap",caster))
        if hp/hmax<.45:rot.append(("Smoke Screen",None))
        if self.snared_until>t:rot.append(("Break Pursuit",None))
        long=target.hp>targets(self.level)[3]*4
        def add(names,e=target):rot.extend((a,e) for a in names)
        if self.path=="Nightblade":
            if long and t>=self.marks.get(target.id,0):add(["Silent Mark"])
            if t<self.stealth_until:add(["Duskwound"])
            add(["Nightfall Strike","Shadowed Edge"])
        elif self.path=="Cutthroat":
            if long and sum(w.target is target and w.name=="Open Wound" for w in self.dots)<2:add(["Open Wound"])
            add(["Final Cut"])
            if any(w.target is target and w.name=="Open Wound" and w.remaining<=2 for w in self.dots):add(["Relentless Cut"])
            add(["Crossing Blades","Twin Rake"])
        else:
            if t>=self.trapped.get(target.id,0) and self.trap is None:add(["Tripline"])
            add(["Snarecraft Finale","Shattering Trick","Stinging Vial"])
            if coordinated and not getattr(target,"boss",False) and hp/hmax<.6:add(["Unsettle"])
        if long and not any(w.target is target and w.name=="Bleeding Edge" for w in self.dots):add(["Bleeding Edge"])
        add(["Finishing Stroke","Needle Thrust","Twin Feint","Quick Cut"])
        for a,e in rot:
            if self.apply(t,a,e,mobs,hit,in_combat):break
    def check(self):
        assert 0<=self.guile<=100 and self.gained-self.spent==self.guile

