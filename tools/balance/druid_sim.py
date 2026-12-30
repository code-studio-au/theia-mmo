"""Druid form progression fixture, not runtime shape/health authority."""
from combat_outcomes import roll_site,level_roll
from typed_resistance import CATALOGUE_COMPONENTS,deliver
from action_scaling import component
from dataclasses import dataclass,field
from collections import Counter
from fractions import Fraction as F
import random
from mage_sim import targets,maxmana,roundhalf
from threat_sim import heal_threat

# rank gates, baseline effect seconds, Mana fraction, Instinct cost, cooldown seconds
DATA={
"Root Dart":([1,12,28,48,68],2.8,.045,0,2),
"Leaf Mend":([2,14,30,50,70],3.4,.075,0,3),
"Wild Shape":([3],0,.05,0,8),
"Wild Claw":([4,18,34,54,74],2.8,0,0,3),
"Vine Hold":([6,20,36,56,76],0,.035,0,15),
"Barkskin Ward":([8,24,40,60,78],0,.06,0,20),
"Life Bloom":([12,28,48,68],5,.075,0,10),
"Prowl Strike":([16,32,52,72],4.5,0,35,6),
"Cleanse Blight":([20],0,.035,0,8),
"Wild Renewal":([30,48,68],5,.09,0,15),
"Raking Claw":([10,26,46,66],3.5,0,0,4),
"Hunting Mark":([25,45,65],0,0,0,16),
"Pounce Cut":([40,60,76],5.5,0,40,8),
"Feral Rhythm":([60,76],0,0,30,25),
"Wilderness Fury":([80],7,0,60,40),
"Deep Bloom":([10,26,46,66],7,.08,0,10),
"Seed Ward":([25,45,65],0,.065,0,18),
"Grove Pulse":([40,60,76],3.5,.13,0,12),
"Living Canopy":([60,76],5,.16,0,20),
"Verdant Refuge":([80],7,.18,0,60),
"Ironhide Form":([10],0,.06,0,8),
"Heavy Paw":([25,45,65],3.5,0,0,5),
"Guarding Growl":([40],0,0,0,15),
"Stonebark":([60,76],0,0,30,20),
"Ancient Hide":([80],0,.06,0,60),
}
PATHS={"Wildheart":{"Raking Claw","Hunting Mark","Pounce Cut","Feral Rhythm","Wilderness Fury"},
"Grovekeeper":{"Deep Bloom","Seed Ward","Grove Pulse","Living Canopy","Verdant Refuge"},
"Ironhide":{"Ironhide Form","Heavy Paw","Guarding Growl","Stonebark","Ancient Hide"}}
COMMON=set(DATA)-set.union(*PATHS.values())
FORMS={"Wild Shape","Ironhide Form"}
MELEE={"Wild Claw","Prowl Strike","Raking Claw","Pounce Cut","Wilderness Fury","Heavy Paw"}
IRON={"Heavy Paw","Guarding Growl","Stonebark","Ancient Hide"}
HOSTILE=MELEE|{"Root Dart","Vine Hold","Hunting Mark","Guarding Growl"}
HEALS={"Leaf Mend","Life Bloom","Wild Renewal","Deep Bloom","Grove Pulse","Living Canopy","Verdant Refuge"}
ALLY=(HEALS-{"Wild Renewal"})|{"Seed Ward","Cleanse Blight"}
NATURAL=HEALS|{"Root Dart","Vine Hold","Seed Ward","Cleanse Blight"}
FORM_ACTIONS=MELEE|IRON|{"Hunting Mark","Feral Rhythm"}
POWER={"Wildheart":.46,"Grovekeeper":.62,"Ironhide":.34}
HEAL_POWER={"Wildheart":.48,"Grovekeeper":1.1,"Ironhide":.48}
@dataclass
class Druid:
    level:int
    path:str
    actor_id:str="druid"
    seed:int=0
    talents:tuple|None=None
    group:set|None=None
    positions:dict=field(default_factory=lambda:{"druid":12.})
    mana:float=field(init=False)
    maximum:float=field(init=False)
    gained:float=0.
    spent:float=0.
    instinct:int=0
    earned:int=0
    used:int=0
    discarded:int=0
    form:str="natural"
    form_until:int=0
    shift_ready:int=0
    ready:dict=field(default_factory=dict)
    uses:Counter=field(default_factory=Counter)
    wards:dict=field(default_factory=dict)
    guard:tuple=(0.,0)
    hot:dict=field(default_factory=dict)
    marks:dict=field(default_factory=dict)
    controlled:dict=field(default_factory=dict)
    afflictions:dict=field(default_factory=dict)
    pending:tuple|None=None
    refuge:tuple|None=None
    rhythm:int=0
    gcd:int=0
    next_auto:int=8
    healing:float=0.
    overhealing:float=0.
    absorbed:float=0.
    consumable_heal_bonus:float=0.
    rng:random.Random=field(init=False,repr=False)
    def __post_init__(self):
        if self.path not in PATHS:raise ValueError("invalid Druid path")
        if self.talents is not None and (len(self.talents)!=4 or any(i not in (0,1) for i in self.talents)):raise ValueError("invalid talents")
        self.maximum=self.mana=float(maxmana(self.level));self.rng=random.Random(self.seed)
    def trait(self,p,i,c):return self.path==p and self.talents is not None and self.level>=(20,35,55,70)[i] and self.talents[i]==c
    def gate(self,a):return max((g for g in DATA[a][0] if g<=self.level),default=0) if a in COMMON|PATHS[self.path] else 0
    def gain(self,n):
        n=max(0,min(n,self.maximum-self.mana));self.mana+=n;self.gained+=n
    def gain_instinct(self,n):
        n=min(n,100-self.instinct);self.instinct+=n;self.earned+=n
    def shift(self,t,form):
        self.discarded+=self.instinct;self.instinct=0;self.form=form;self.form_until=t+360 if form!="natural" else 0
        self.shift_ready=t+32;self.rhythm=0;self.next_auto=max(self.next_auto,t+8)
        # Preserve HP, cooldowns, Mana, existing ally effects; no form guard persists on exiting.
        self.guard=(0.,0)
    def expire_form(self,t):
        if self.form!="natural" and t>=self.form_until:
            ready=self.shift_ready;self.shift(t,"natural");self.shift_ready=ready
    def cost(self,a):
        _,_,m,i,cd=DATA[a]
        for p,k,c,b,d in [("Grovekeeper",0,1,"Leaf Mend",-.012),("Grovekeeper",1,0,"Deep Bloom",.015),("Grovekeeper",3,0,"Living Canopy",.025),("Grovekeeper",3,1,"Living Canopy",-.025),("Ironhide",0,0,"Barkskin Ward",.015)]:
            if a==b and self.trait(p,k,c):m+=d
        for p,k,c,b,d in [("Wildheart",2,0,"Pounce Cut",10),("Wildheart",2,1,"Pounce Cut",-10),("Wildheart",3,1,"Feral Rhythm",-10),("Ironhide",3,0,"Stonebark",10),("Ironhide",3,1,"Stonebark",-10)]:
            if a==b and self.trait(p,k,c):i+=d
        if a=="Feral Rhythm" and self.trait("Wildheart",3,0):cd+=3
        if a=="Barkskin Ward" and self.trait("Ironhide",2,0):cd+=3
        if a=="Guarding Growl" and self.trait("Ironhide",2,1):cd-=3
        return roundhalf(m*maxmana(self.gate(a))),i,cd
    def amount(self,a):
        w=DATA[a][1];n=roundhalf(.6*targets(self.gate(a))[3]*w)+.4*targets(self.level)[3]*w*component(self,"healing" if a in HEALS else "magic" if a=="Root Dart" else "physical")
        for p,i,c,b in [("Wildheart",0,0,"Raking Claw"),("Wildheart",2,0,"Pounce Cut"),("Grovekeeper",1,0,"Deep Bloom"),("Grovekeeper",2,0,"Life Bloom"),("Grovekeeper",2,1,"Grove Pulse"),("Grovekeeper",3,0,"Living Canopy")]:
            if a==b and self.trait(p,i,c):n*=1.15
        if self.path=="Ironhide" and a=="Wild Claw" and 10<=self.level<25:
            n*=1+.30*(25-self.level)/15
        return n*(HEAL_POWER[self.path]*(1+self.consumable_heal_bonus) if a in HEALS else (.70 if self.level<10 else POWER[self.path]))
    def x(self):return self.positions.get(self.actor_id,0.)
    def allies(self,health,maximum,radius=30,cap=3):
        return sorted((a for a,h in health.items() if h>0 and (self.group is None or a in self.group) and abs(self.positions.get(a,0)-self.x())<=radius),key=lambda a:(health[a]/maximum[a],a))[:cap]
    def heal(self,a,n,health,maximum,tables):
        if health.get(a,0)<=0:return 0.
        v=min(maximum[a]-health[a],n);health[a]+=v;self.healing+=v;self.overhealing+=n-v
        if v:heal_threat(tables,self.actor_id,a,F(str(v)))
        return v
    def protection(self,t,a):
        w=self.wards.get(a,(0.,0))
        return w[0] if t<w[1] else 0,self.guard[0] if a==self.actor_id and t<self.guard[1] else 0
    def absorb(self,t,a,n,floor):
        pool,pct=self.protection(t,a);g=min(max(0,n-floor),n*pct);w=min(max(0,n-floor-g),pool)
        if w:self.wards[a]=(pool-w,self.wards[a][1])
        self.absorbed+=g+w;return g+w
    def set_guard(self,t,pct,dur):
        if t>=self.guard[1] or pct>=self.guard[0]:self.guard=(pct,t+dur*4)
    def strike(self,t,a,e,n,hit,threat=F(1)):
        if e.hp<=0:return 0.
        r=roll_site(self,n,"magic" if a=="Root Dart" else "physical")
        if not r.landed:return 0.
        n=r.amount
        if a in {"Wild Claw","Raking Claw","Pounce Cut","Prowl Strike","Wilderness Fury"} and t<self.marks.get(e.id,0):n*=1.20 if self.trait("Wildheart",1,0) else 1.15
        return deliver(hit,e,n,CATALOGUE_COMPONENTS["Druid",a],threat)
    def apply(self,t,a,target,health,maximum,tables,mobs,hit,offensive=True):
        if not self.gate(a) or self.pending or t<self.gcd or t<self.ready.get(a,0):return False
        self.expire_form(t)
        if a in NATURAL and self.form!="natural" or a in FORM_ACTIONS and self.form=="natural" or a in IRON and self.form!="ironhide":return False
        if a in FORMS and t<self.shift_ready:return False
        if a in HOSTILE and (target not in mobs or target.hp<=0 or abs(target.x-self.x())>(3 if a in MELEE|{"Hunting Mark"} else 30) or a in MELEE and not offensive):return False
        if a in ALLY and (health.get(target,0)<=0 or abs(self.positions.get(target,0)-self.x())>30):return False
        if a=="Guarding Growl" and (not target.table.eligible or self.actor_id not in target.table.eligible or target.table.victim==self.actor_id):return False
        if a=="Cleanse Blight" and target not in self.afflictions:return False
        if a in ("Life Bloom","Deep Bloom") and (target,a) in self.hot:return False
        if a=="Verdant Refuge" and self.refuge:return False
        m,i,cd=self.cost(a)
        new_form="natural" if (a=="Wild Shape" and self.form!="natural" or a=="Ironhide Form" and self.form=="ironhide") else "ironhide" if a=="Ironhide Form" else "wild"
        if a in FORMS and new_form=="natural":m=0
        if self.mana<m or self.instinct<i:return False
        # Taunt must actually be accepted before recording a successful application.
        if a=="Guarding Growl" and not target.table.taunt(self.actor_id,t/4):return False
        self.mana-=m;self.spent+=m;self.instinct-=i;self.used+=i;self.ready[a]=t+4*cd;self.gcd=t+6;self.uses[a]+=1
        if a in FORMS:self.shift(t,new_form);return True
        if a=="Guarding Growl":target.owner=self.actor_id;return True
        if a=="Cleanse Blight":self.afflictions.pop(target);return True
        if a=="Vine Hold":
            if not target.boss:self.controlled[target.id]=t+8
            return True
        if a=="Hunting Mark":self.marks[target.id]=t+(60 if self.trait("Wildheart",1,1) else 44);return True
        if a=="Feral Rhythm":self.rhythm=t+(44 if self.trait("Wildheart",3,0) else 32);return True
        if a in ("Barkskin Ward","Stonebark","Ancient Hide"):
            pct={"Barkskin Ward":.18,"Stonebark":.27,"Ancient Hide":.38}[a]
            if a=="Barkskin Ward" and self.trait("Ironhide",0,0) or a=="Stonebark" and self.trait("Ironhide",3,0):pct+=.04
            self.set_guard(t,pct,10 if a=="Barkskin Ward" and self.trait("Ironhide",2,0) else 6 if a=="Barkskin Ward" else 8);return True
        if a=="Seed Ward":
            w=self.wards.get(target,(0.,0));n=targets(self.gate(a))[0]*(.23 if self.trait("Grovekeeper",1,1) else .20)
            if w[1]<=t or n>=w[0]:self.wards[target]=(n,t+32)
            return True
        n=self.amount(a)
        if a in ("Life Bloom","Deep Bloom"):
            self.hot[(target,a)]=(t+8,6 if a=="Deep Bloom" and self.trait("Grovekeeper",0,0) else 5,n/5);return True
        if a=="Living Canopy":self.pending=(t+4,4,n/4);return True
        if a=="Verdant Refuge":self.refuge=(self.x(),t+8,5,n/5);return True
        if a in HEALS:
            for x in self.allies(health,maximum,20) if a=="Grove Pulse" else [self.actor_id if a=="Wild Renewal" else target]:self.heal(x,n,health,maximum,tables)
            return True
        threat=F(3,2) if self.form=="ironhide" else F(1)
        if a=="Heavy Paw":threat=F(27,10) if self.trait("Ironhide",1,1) else F(23,10)
        actual=self.strike(t,a,target,n,hit,threat)
        if actual>0 and a in ("Wild Claw","Raking Claw","Heavy Paw"):
            b=20 if a=="Wild Claw" else 25
            if a=="Wild Claw" and (self.trait("Wildheart",0,1) or self.trait("Ironhide",0,1)) or a=="Heavy Paw" and self.trait("Ironhide",1,0):b+=5
            self.gain_instinct(b)
        return True
    def tick(self,t,health,maximum,tables,mobs,hit,offensive=True,allow_taunt=False,target_override=None,solo=False):
        if health.get(self.actor_id,0)<=0:return
        self.gain((.013+getattr(self,"gear_regen_delta",0))*self.maximum/4)
        self.expire_form(t)
        live=[e for e in mobs if e.hp>0 and abs(e.x-self.x())<=30]
        target=target_override if target_override in live else min(live,key=lambda e:(e.boss,e.hp,e.id),default=None)
        if self.form!="natural" and offensive and target and abs(target.x-self.x())<=3 and t>=self.next_auto:
            self.next_auto=t+(6 if t<self.rhythm else 8)
            raw=targets(self.level)[3]*((.55 if self.level<10 else {"wild":.48,"ironhide":.43}[self.form]))*component(self,"physical")
            roll=level_roll(self,raw,"physical",critical=False)
            if roll.landed:deliver(hit,target,roll.amount,"physical",F(3,2) if self.form=="ironhide" else F(1))
        for (x,a),(nxt,left,n) in list(self.hot.items()):
            if health.get(x,0)<=0:self.hot.pop((x,a));continue
            if t>=nxt:
                self.heal(x,n,health,maximum,tables)
                if left<=1:self.hot.pop((x,a))
                else:self.hot[(x,a)]=(nxt+8,left-1,n)
        if self.refuge:
            x,nxt,left,n=self.refuge
            if t>=nxt:
                nearby=sorted((a for a,h in health.items() if h>0 and (self.group is None or a in self.group) and abs(self.positions.get(a,0)-x)<=20),key=lambda a:(health[a]/maximum[a],a))[:3]
                for a in nearby:self.heal(a,n,health,maximum,tables)
                self.refuge=(x,nxt+8,left-1,n) if left>1 else None
        if self.pending:
            nxt,left,n=self.pending
            if t<nxt:return
            for x in self.allies(health,maximum,20):self.heal(x,n,health,maximum,tables)
            if left>1:self.pending=(nxt+4,left-1,n)
            else:self.pending=None;self.gcd=t+6
            return
        if t<self.gcd:return
        allies=self.allies(health,maximum,30,99);ally=allies[0] if allies else self.actor_id
        hp=health[ally]/maximum[ally];own=health[self.actor_id]/maximum[self.actor_id]
        hurt=sum(health[x]/maximum[x]<.85 for x in allies)
        tanking=self.path=="Ironhide" and self.group is not None and len(self.group)>1
        rot=[]
        def add(*names,e=target):rot.extend((a,e) for a in names)
        if self.path=="Ironhide" and self.form=="ironhide" and allow_taunt and target and target.owner==self.actor_id and target.table.victim!=self.actor_id:add("Guarding Growl")
        if self.path=="Grovekeeper":
            if hurt>=2:add("Verdant Refuge","Living Canopy","Grove Pulse",e=ally)
            if hp<.48:add("Leaf Mend","Seed Ward",e=ally)
            if hp<(.65 if solo else .85):add("Deep Bloom","Life Bloom","Leaf Mend",e=ally)
            if hp<(.75 if solo else .95):add("Deep Bloom","Life Bloom",e=ally)
        elif self.form=="natural" and own<.55 and (self.path!="Ironhide" or not tanking):add("Wild Renewal","Leaf Mend",e=self.actor_id)
        if self.path=="Wildheart" and self.form=="wild" and own<.35 and self.mana>.20*self.maximum:add("Wild Shape",e=None)
        if self.path=="Ironhide" and self.form=="ironhide" and not tanking and own<.40 and self.mana>.20*self.maximum:add("Ironhide Form",e=None)
        under_pressure=tanking and target is not None and target.table.victim==self.actor_id and own<.85
        if (own<(.92 if solo and self.path=="Ironhide" and len(live)>1 and self.level<25 else .82 if solo and self.path=="Ironhide" and len(live)>1 else .65) or under_pressure) and t>=self.guard[1]:
            if self.path=="Ironhide":
                if own<.45:add("Ancient Hide",e=None)
                add("Stonebark",e=None)
            add("Barkskin Ward",e=None)
        if self.path=="Ironhide" and self.form!="ironhide" and (tanking or own>.55):add("Ironhide Form",e=None)
        if self.path!="Grovekeeper" and self.form=="natural" and self.level>=4 and (own>.55 or tanking):add("Wild Shape",e=None)
        if self.form!="natural":
            if self.path=="Wildheart":
                if target and t>=self.marks.get(target.id,0):add("Hunting Mark")
                if offensive:add("Wilderness Fury","Pounce Cut","Feral Rhythm","Prowl Strike","Raking Claw","Wild Claw")
            else:
                if offensive:add("Heavy Paw","Prowl Strike","Wild Claw")
        else:
            if own<.4:add("Vine Hold")
            add("Root Dart")
            if self.path=="Grovekeeper" and hp<(.65 if solo else .97):add("Leaf Mend",e=ally)
        if not target and self.path!="Grovekeeper":return
        for a,e in rot:
            if self.apply(t,a,e,health,maximum,tables,mobs,hit,offensive):break
    def die(self):
        self.discarded+=self.instinct;self.instinct=0;self.form="natural";self.form_until=0
        self.hot.clear();self.guard=(0.,0);self.wards.clear();self.pending=None;self.refuge=None;self.controlled.clear();self.rhythm=0
    def check(self):
        assert 0<=self.instinct<=100 and self.earned-self.used-self.discarded==self.instinct
        assert 0<=self.mana<=self.maximum+1e-8 and abs(self.maximum+self.gained-self.spent-self.mana)<1e-6
        assert self.form!="natural" or self.instinct==0
