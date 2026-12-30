"""Shaman provisional balance fixture, not runtime authority."""
from combat_outcomes import roll_site,level_roll
from typed_resistance import CATALOGUE_COMPONENTS,deliver
from action_scaling import component,weapon_ticks,weapon_ratio,record_auto
from dataclasses import dataclass,field
from collections import Counter
from fractions import Fraction as F
import random
from mage_sim import targets,maxmana,roundhalf
from threat_sim import heal_threat

# rank gates, effect budget seconds, mana fraction, resonance, cooldown seconds
DATA={
"Storm Spark":([1,12,28,48,68],2.5,.055,0,2),
"Stone Tap":([2,14,30,50,70],2.4,0,0,4),
"Soothing Current":([3,16,32,52,72],3,.08,0,3),
"Grounding Sign":([4,18,34,54,74],0,0,2,18),
"Break Chant":([6],0,.025,0,15),
"Surge Ring":([8,24,40,60,78],3,.08,0,10),
"Ritual Focus":([12],0,.03,0,25),
"Ancestor's Echo":([16,32,52,72],4,.08,0,10),
"Clear Currents":([20],0,.035,0,8),
"Convergent Pulse":([30,48,68],0,.035,2,12),
"Thunder Needle":([10,26,46,66],3.8,.06,0,4),
"Rain Circuit":([25,45,65],4,.085,0,14),
"Storm Thread":([40,60,76],0,.035,0,16),
"Chained Tempest":([60,76],4.8,.04,2,10),
"Skylance Rite":([80],6,.10,0,40),
"Stonebreaker":([10,26,46,66],3.8,.025,0,5),
"Earthen Guard":([25,45,65],0,0,2,20),
"Fault Strike":([40,60,76],3.5,.035,0,8),
"Stone Ring":([60,76],0,.075,0,30),
"Mountain's Answer":([80],5,.045,0,40),
"Restoring Current":([10,26,46,66],4,.062,0,3),
"Life Focus":([25,45,65],3,.10,0,18),
"Ancestral Shelter":([40,60,76],0,0,2,25),
"Mending Cascade":([60,76],3.7,.15,0,12),
"Spirit Confluence":([80],6,.19,0,60),
}
PATHS={"Stormcaller":{"Thunder Needle","Rain Circuit","Storm Thread","Chained Tempest","Skylance Rite"},
"Stoneward":{"Stonebreaker","Earthen Guard","Fault Strike","Stone Ring","Mountain's Answer"},
"Spiritweaver":{"Restoring Current","Life Focus","Ancestral Shelter","Mending Cascade","Spirit Confluence"}}
COMMON=set(DATA)-set.union(*PATHS.values())
ENERGY={"Storm Spark","Surge Ring","Thunder Needle","Rain Circuit","Chained Tempest","Skylance Rite"}
MATTER={"Stone Tap","Stonebreaker","Fault Strike","Mountain's Answer"}
HEALS={"Soothing Current","Ancestor's Echo","Restoring Current","Life Focus","Mending Cascade","Spirit Confluence"}
HOSTILE=ENERGY|MATTER|{"Break Chant","Storm Thread"}
ALLY=HEALS|{"Grounding Sign","Clear Currents"}
SELF=set(DATA)-HOSTILE-ALLY
POWER={"Stormcaller":.62,"Stoneward":.49,"Spiritweaver":.52}
HEAL_POWER={"Stormcaller":.48,"Stoneward":.48,"Spiritweaver":1.1}

@dataclass
class Shaman:
    level:int
    path:str
    actor_id:str="shaman"
    seed:int=0
    talents:tuple|None=None
    group:set|None=None
    positions:dict=field(default_factory=lambda:{"shaman":12.})
    mana:float=field(init=False)
    maximum:float=field(init=False)
    gained:float=0.
    spent:float=0.
    resonance:int=0
    earned:int=0
    used:int=0
    last_category:str|None=None
    last_working:int=-1000
    ready:dict=field(default_factory=dict)
    uses:Counter=field(default_factory=Counter)
    wards:dict=field(default_factory=dict)
    guards:dict=field(default_factory=dict)
    marks:dict=field(default_factory=dict)
    slows:dict=field(default_factory=dict)
    afflictions:dict=field(default_factory=dict)
    hot:dict=field(default_factory=dict)
    focus:tuple|None=None
    rain:tuple|None=None
    pulse_until:int=0
    pending:tuple|None=None
    gcd:int=0
    next_auto:int=8
    healing:float=0.
    overhealing:float=0.
    absorbed:float=0.
    interrupts:int=0
    consumable_heal_bonus:float=0.
    rng:random.Random=field(init=False,repr=False)
    def __post_init__(self):
        if self.path not in PATHS:raise ValueError("invalid Shaman path")
        if self.talents is not None and (len(self.talents)!=4 or any(x not in (0,1) for x in self.talents)):raise ValueError("invalid talents")
        self.maximum=self.mana=float(maxmana(self.level));self.rng=random.Random(self.seed)
    def trait(self,p,i,c):return self.path==p and self.talents is not None and self.level>=(20,35,55,70)[i] and self.talents[i]==c
    def gate(self,a):return max((g for g in DATA[a][0] if g<=self.level),default=0) if a in COMMON|PATHS[self.path] else 0
    def gain(self,n):
        n=max(0,min(n,self.maximum-self.mana));self.mana+=n;self.gained+=n
    def qualify(self,t,cat,actual):
        if actual<=0:return False
        if self.last_category and self.last_category!=cat and t-self.last_working<=48 and self.resonance<5:
            self.resonance+=1;self.earned+=1
        self.last_category=cat;self.last_working=t;return True
    def cost(self,a):
        _,_,m,r,cd=DATA[a]
        for p,i,c,b,d in [("Stormcaller",0,1,"Storm Spark",-.012),("Stormcaller",1,1,"Surge Ring",.015),("Spiritweaver",1,0,"Restoring Current",.015)]:
            if a==b and self.trait(p,i,c):m+=d
        for p,i,c,b,d in [("Stormcaller",3,0,"Chained Tempest",1),("Stormcaller",3,1,"Chained Tempest",-1),("Stoneward",1,1,"Earthen Guard",-1),("Spiritweaver",2,1,"Ancestral Shelter",1),("Spiritweaver",3,1,"Ancestral Shelter",-1)]:
            if a==b and self.trait(p,i,c):r=max(1,r+d)
        for p,i,c,b,d in [("Stormcaller",1,0,"Rain Circuit",3),("Stoneward",2,1,"Fault Strike",3),("Stoneward",3,0,"Stonebreaker",-1),("Stoneward",3,1,"Stone Ring",3),("Spiritweaver",2,0,"Restoring Current",-1)]:
            if a==b and self.trait(p,i,c):cd+=d
        return roundhalf(m*maxmana(self.gate(a))),r,cd
    def amount(self,a):
        w=DATA[a][1];n=(roundhalf(.6*targets(self.gate(a))[3]*w)+.4*targets(self.level)[3]*w*component(self,"healing" if a in HEALS else "physical" if a in {"Stone Tap","Stonebreaker","Fault Strike","Mountain's Answer"} else "magic"))
        for p,i,c,b in [("Stormcaller",0,0,"Thunder Needle"),("Stormcaller",1,1,"Surge Ring"),("Stormcaller",3,0,"Chained Tempest"),("Stoneward",0,0,"Stonebreaker"),("Stoneward",1,0,"Stone Tap"),("Stoneward",2,0,"Fault Strike"),("Spiritweaver",0,0,"Soothing Current"),("Spiritweaver",1,0,"Restoring Current"),("Spiritweaver",1,1,"Life Focus"),("Spiritweaver",3,0,"Mending Cascade")]:
            if a==b and self.trait(p,i,c):n*=1.15
        return n*(HEAL_POWER[self.path]*(1+self.consumable_heal_bonus) if a in HEALS else POWER[self.path])
    def x(self):return self.positions.get(self.actor_id,0.)
    def allies(self,health,maximum,radius=30,cap=3):
        return sorted((a for a,h in health.items() if h>0 and (self.group is None or a in self.group) and abs(self.positions.get(a,0)-self.x())<=radius),key=lambda a:(health[a]/maximum[a],a))[:cap]
    def heal(self,a,n,health,maximum,tables):
        if health.get(a,0)<=0:return 0.
        v=min(maximum[a]-health[a],n);health[a]+=v;self.healing+=v;self.overhealing+=n-v
        if v:heal_threat(tables,self.actor_id,a,F(str(v)))
        return v
    def strike(self,t,a,e,n,hit,periodic=False):
        if e.hp<=0:return 0.
        if not periodic:
            r=roll_site(self,n,"physical" if a in {"Stone Tap","Stonebreaker","Fault Strike","Mountain's Answer"} else "magic")
            if not r.landed:return 0.
            n=r.amount
        kind=CATALOGUE_COMPONENTS["Shaman",a]
        if a in ENERGY and t<self.marks.get(e.id,0):
            amplified=n*(1.20 if self.trait("Stormcaller",2,1) else 1.15)
            multi=getattr(hit,"mixed",None)
            if multi is not None:
                return multi(e,((kind,n),("lightning",amplified-n)))
            n=amplified
        return deliver(hit,e,n,kind)
    def protection(self,t,a):
        w=self.wards.get(a,(0,0));g=self.guards.get(a,(0,0))
        return (w[0] if t<w[1] else 0,g[0] if t<g[1] else 0)
    def absorb(self,t,a,n,floor):
        pool,pct=self.protection(t,a);guard=min(max(0,n-floor),n*pct)
        ward=min(max(0,n-floor-guard),pool)
        if ward:self.wards[a]=(pool-ward,self.wards[a][1])
        self.absorbed+=guard+ward;return guard+ward
    def set_ward(self,t,a,n,dur):
        w=self.wards.get(a,(0,0))
        if t>=w[1] or n>=w[0]:self.wards[a]=(n,t+dur*4)
    def set_guard(self,t,a,pct,dur):
        g=self.guards.get(a,(0,0))
        if t>=g[1] or pct>=g[0]:self.guards[a]=(pct,t+dur*4)
    def bonus(self,t):
        return (1.25 if t<self.pulse_until else 1)*(1.15 if self.focus and self.focus[0]=="ritual" and t<self.focus[1] else 1)
    def consume_bonus(self):
        if self.focus and self.focus[0]=="ritual":self.focus=None
        self.pulse_until=0
    def resolve(self,t,cat,actual):
        if self.qualify(t,cat,actual):self.consume_bonus()
    def apply(self,t,a,target,health,maximum,tables,mobs,hit,offensive=True):
        if not self.gate(a) or self.pending or t<self.gcd or t<self.ready.get(a,0):return False
        if a in HOSTILE and (target not in mobs or target.hp<=0 or abs(target.x-self.x())>(3 if a in MATTER else 30) or (a in MATTER and not offensive)):return False
        if a in ALLY and (health.get(target,0)<=0 or abs(self.positions.get(target,0)-self.x())>30):return False
        if a=="Break Chant" and target.cast_end<=t:return False
        if a=="Clear Currents" and target not in self.afflictions:return False
        if a in ("Ritual Focus","Life Focus","Stone Ring") and self.focus and t<self.focus[1]:return False
        if a=="Ancestor's Echo" and target in self.hot:return False
        if a=="Convergent Pulse" and t<self.pulse_until:return False
        m,r,cd=self.cost(a)
        if self.mana<m or self.resonance<r:return False
        self.mana-=m;self.spent+=m;self.resonance-=r;self.used+=r;self.ready[a]=t+4*cd;self.gcd=t+6;self.uses[a]+=1
        if a=="Break Chant":target.cast_end=0;target.lock=t+12;self.interrupts+=1;return True
        if a=="Clear Currents":self.afflictions.pop(target);return True
        if a=="Ritual Focus":self.focus=("ritual",t+48,0,0,False);return True
        if a=="Convergent Pulse":self.pulse_until=t+32;return True
        if a=="Grounding Sign":self.set_ward(t,target,targets(self.gate(a))[0]*(.18 if self.trait("Stoneward",0,1) else .15),8);return True
        if a=="Earthen Guard":self.set_guard(t,self.actor_id,.24,8);return True
        if a=="Stone Ring":
            self.focus=("stone",t+(48 if self.trait("Stoneward",3,1) else 40),0,0,False)
            for x in self.allies(health,maximum,15):self.set_guard(t,x,.15,12 if self.trait("Stoneward",3,1) else 10)
            return True
        if a=="Ancestral Shelter":
            for x in self.allies(health,maximum,20):self.set_ward(t,x,targets(self.gate(a))[0]*(.22 if self.trait("Spiritweaver",2,1) else .18),8)
            return True
        if a=="Storm Thread":self.marks[target.id]=t+(56 if self.trait("Stormcaller",2,0) else 44);return True
        n=self.amount(a)*self.bonus(t)
        if a in ("Ancestor's Echo","Life Focus","Spirit Confluence","Rain Circuit"):self.consume_bonus()
        if a=="Ancestor's Echo":
            self.hot[target]=(t+8,6 if self.trait("Spiritweaver",0,1) else 5,n/5,False);return True
        if a=="Life Focus":self.focus=("life",t+40,t+8,n/5,False);return True
        if a=="Spirit Confluence":self.pending=(t+12,n);return True
        if a=="Rain Circuit":self.rain=(target.x,t+8,6 if self.trait("Stormcaller",1,0) else 5,n/5,False);return True
        if a in HEALS:
            chosen=self.allies(health,maximum,20) if a=="Mending Cascade" else [target]
            actual=sum(self.heal(x,n,health,maximum,tables) for x in chosen);self.resolve(t,"Life",actual);return True
        if a=="Thunder Needle":n*=1+.03*self.resonance
        if a in ("Surge Ring","Chained Tempest"):
            chosen=sorted((e for e in mobs if e.hp>0 and abs(e.x-target.x)<=6),key=lambda e:(e is not target,e.id))[:3]
            actual=sum(self.strike(t,a,e,n*(1 if e is target else .6),hit) for e in chosen)
        else:actual=self.strike(t,a,target,n,hit)
        if a=="Fault Strike" and actual and not target.boss:self.slows[target.id]=t+(32 if self.trait("Stoneward",2,1) else 20)
        if a=="Mountain's Answer" and actual:self.set_guard(t,self.actor_id,.2,6)
        self.resolve(t,"Energy" if a in ENERGY else "Matter",actual);return True
    def tick(self,t,health,maximum,tables,mobs,hit,offensive=True,coordinated=True,solo=False):
        if health.get(self.actor_id,0)<=0:return
        self.gain((.013+getattr(self,"gear_regen_delta",0))*self.maximum/4)
        live=[e for e in mobs if e.hp>0 and abs(e.x-self.x())<=30]
        target=min(live,key=lambda e:(e.boss,e.hp,e.id),default=None)
        if self.path=="Stoneward" and offensive and target and abs(target.x-self.x())<=3 and t>=self.next_auto:
            self.next_auto=t+weapon_ticks(self)
            roll=level_roll(self,targets(self.level)[3]*.60*component(self,"physical")*weapon_ratio(self),"physical",critical=False)
            record_auto(self,t,roll.landed and deliver(hit,target,roll.amount,"physical")>0)
        for x,(nxt,left,n,credited) in list(self.hot.items()):
            if health.get(x,0)<=0:self.hot.pop(x);continue
            if t>=nxt:
                actual=self.heal(x,n,health,maximum,tables)
                if actual and not credited:self.qualify(t,"Life",actual);credited=True
                if left<=1:self.hot.pop(x)
                else:self.hot[x]=(nxt+8,left-1,n,credited)
        if self.focus:
            kind,end,nxt,n,credited=self.focus
            if t>end:self.focus=None
            elif kind=="life" and t>=nxt:
                actual=sum(self.heal(x,n,health,maximum,tables) for x in self.allies(health,maximum,20))
                if actual and not credited:self.qualify(t,"Life",actual);credited=True
                self.focus=(kind,end,nxt+8,n,credited)
        if self.rain:
            x,nxt,left,n,credited=self.rain
            if t>=nxt:
                actual=sum(self.strike(t,"Rain Circuit",e,n,hit,True) for e in sorted((e for e in live if abs(e.x-x)<=6),key=lambda e:e.id)[:3])
                if actual and not credited:self.qualify(t,"Energy",actual);credited=True
                self.rain=(x,nxt+8,left-1,n,credited) if left>1 else None
        if self.pending:
            end,n=self.pending
            if t<end:return
            self.pending=None;self.gcd=t+6
            self.qualify(t,"Life",sum(self.heal(x,n,health,maximum,tables) for x in self.allies(health,maximum,20)));return
        if t<self.gcd:return
        allies=self.allies(health,maximum,30,99);ally=allies[0] if allies else self.actor_id
        hp=health[ally]/maximum[ally];own=health[self.actor_id]/maximum[self.actor_id]
        group_hurt=sum(health[x]/maximum[x]<.85 for x in allies)
        rot=[]
        def add(*names,e=target):rot.extend((a,e) for a in names)
        casting=next((e for e in live if e.cast_end>t),None)
        if coordinated and casting and hp>.45:add("Break Chant",e=casting)
        if self.path=="Spiritweaver":
            if group_hurt>=2:
                add("Spirit Confluence","Mending Cascade","Life Focus",e=ally);add("Ancestral Shelter",e=None)
            if hp<(.40 if solo else .65):add("Restoring Current","Soothing Current",e=ally)
            if hp<(.55 if solo else .85):add("Ancestor's Echo","Restoring Current","Soothing Current",e=ally)
        elif own<.45:add("Soothing Current",e=self.actor_id)
        if hp<.45 and self.path=="Spiritweaver" or own<.5:
            add("Grounding Sign",e=ally if self.path=="Spiritweaver" else self.actor_id)
        if self.path=="Stoneward" and own<.65:add("Earthen Guard",e=None)
        if self.path=="Stoneward" and group_hurt>=2:add("Stone Ring",e=None)
        if self.path=="Spiritweaver" and hp<(.50 if solo else .98) and self.last_category=="Energy":add("Restoring Current","Soothing Current",e=ally)
        if self.path!="Spiritweaver" and self.last_category!="Life" and (own<.85 or self.path=="Stormcaller" and hp<.72):add("Soothing Current",e=self.actor_id if own<.85 else ally)
        if not target:return
        if self.path=="Stormcaller":
            if t>=self.marks.get(target.id,0):add("Storm Thread")
            if len(live)>1:add("Rain Circuit","Chained Tempest","Surge Ring")
            add("Skylance Rite","Thunder Needle")
        if self.path=="Stoneward" and offensive:
            if self.last_category=="Matter":add("Storm Spark")
            add("Mountain's Answer","Stonebreaker","Fault Strike","Stone Tap")
        if self.path=="Spiritweaver" and hp>.88 and self.last_category=="Life":add("Storm Spark")
        if solo and self.mana/self.maximum<.40:add("Stone Tap")
        if self.resonance>=3:add("Convergent Pulse",e=None)
        if len(live)>1:add("Surge Ring")
        if self.path=="Stoneward" and offensive and self.last_category!="Matter":add("Stone Tap")
        add("Storm Spark")
        if self.path=="Spiritweaver" and hp<(.50 if solo else .95):add("Restoring Current","Soothing Current",e=ally)
        for a,e in rot:
            if self.apply(t,a,e,health,maximum,tables,mobs,hit,offensive):break
    def die(self):
        self.hot.clear();self.wards.clear();self.guards.clear();self.pending=None;self.focus=None;self.rain=None;self.pulse_until=0
    def check(self):
        assert 0<=self.resonance<=5 and self.earned-self.used==self.resonance
        assert 0<=self.mana<=self.maximum+1e-8 and abs(self.maximum+self.gained-self.spent-self.mana)<1e-6
