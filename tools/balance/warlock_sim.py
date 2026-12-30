"""Provisional Warlock fixture; no runtime servant/curse authority."""
from combat_outcomes import roll_site
from typed_resistance import CATALOGUE_COMPONENTS,deliver
from action_scaling import component
from dataclasses import dataclass,field
from collections import Counter
import random
from mage_sim import targets,maxmana,roundhalf

# rank gates, seconds of baseline damage, Mana fraction, charges, cooldown seconds
DATA={
"Cinder Hex":([1,12,28,48,68],2.5,.045,0,2),
"Lingering Brand":([2,14,30,50,70],5,.055,0,10),
"Binding Knot":([3,16,32,52,72],0,.035,0,15),
"Pact Spark":([4,18,34,54,74],3,.025,1,4),
"Unravel":([6],0,.025,0,15),
"Dread Thread":([8,24,40,60,78],3,.045,0,10),
"Protective Circle":([12],0,.06,0,20),
"Rend the Seal":([16,32,52,72],3.4,.03,0,8),
"Quiet Bargain":([20],0,0,0,30),
"Seal Rupture":([30,48,68],5,0,2,10),
"Bound Manifestation":([10],0,.08,1,30),
"Binding Command":([25,45,65],4,0,1,8),
"Reinforce Bond":([40,60,76],0,.045,0,15),
"Recall Bond":([60],0,0,0,20),
"Grand Binding":([80],0,.05,2,45),
"Wasting Script":([10,26,46,66],6,.065,0,10),
"Double Inscription":([25,45,65],4,.05,0,10),
"Withering Pattern":([40,60,76],0,0,2,12),
"Quiet Decay":([60,76],0,.06,0,15),
"Final Inscription":([80],4,.04,2,40),
"Ruin Bolt":([10,26,46,66],3.4,.06,0,3),
"Break the Knot":([25,45,65],4,0,1,8),
"Fractured Seal":([40,60,76],0,.04,0,18),
"Concentrated Ruin":([60,76],7,.07,2,12),
"Ruin Ascendant":([80],3,.045,1,45),
}
PATHS={"Binder":{"Bound Manifestation","Binding Command","Reinforce Bond","Recall Bond","Grand Binding"},
"Hexwright":{"Wasting Script","Double Inscription","Withering Pattern","Quiet Decay","Final Inscription"},
"Ruinweaver":{"Ruin Bolt","Break the Knot","Fractured Seal","Concentrated Ruin","Ruin Ascendant"}}
COMMON=set(DATA)-set.union(*PATHS.values())
SELF={"Protective Circle","Quiet Bargain","Bound Manifestation","Reinforce Bond","Recall Bond","Grand Binding"}
DOTS={"Lingering Brand","Dread Thread","Wasting Script","Double Inscription"}
POWER={"Binder":.52,"Hexwright":.60,"Ruinweaver":.56}
@dataclass
class Curse:
    target:object
    name:str
    value:float
    left:int
    next_tick:int
    awards:int=0
    amplified:bool=False
@dataclass
class Warlock:
    level:int
    path:str
    actor_id:str="warlock"
    seed:int=0
    talents:tuple|None=None
    x:float=0.
    mana:float=field(init=False)
    maximum:float=field(init=False)
    gained:float=0.
    spent:float=0.
    charges:int=0
    earned:int=0
    used:int=0
    expired:int=0
    last_gain:int=0
    ready:dict=field(default_factory=dict)
    uses:Counter=field(default_factory=Counter)
    curses:list=field(default_factory=list)
    marks:dict=field(default_factory=dict)
    vulnerable:dict=field(default_factory=dict)
    controlled:dict=field(default_factory=dict)
    slows:dict=field(default_factory=dict)
    pending:tuple|None=None
    ward:tuple=(0.,0)
    absorbed:float=0.
    pet_hp:float=0.
    pet_max:float=0.
    pet_until:int=0
    pet_next:int=0
    pet_landed:int=0
    pet_lock:int=0
    empowered:int=0
    summon_damage:float=0.
    summon_healed:float=0.
    gcd:int=0
    interrupts:int=0
    cancelled:int=0
    rng:random.Random=field(init=False,repr=False)
    def __post_init__(self):
        if self.path not in PATHS:raise ValueError("invalid Warlock path")
        if self.talents is not None and (len(self.talents)!=4 or any(i not in (0,1) for i in self.talents)):raise ValueError("invalid talents")
        self.maximum=self.mana=float(maxmana(self.level));self.rng=random.Random(self.seed)
    def trait(self,p,i,c):return self.path==p and self.talents is not None and self.level>=(20,35,55,70)[i] and self.talents[i]==c
    def gate(self,a):return max((g for g in DATA[a][0] if g<=self.level),default=0) if a in COMMON|PATHS[self.path] else 0
    def gain(self,n):
        n=max(0,min(n,self.maximum-self.mana));self.mana+=n;self.gained+=n
    def gain_charge(self,t,n):
        n=min(n,5-self.charges);self.charges+=n;self.earned+=n
        if n:self.last_gain=t
    def cost(self,a):
        _,_,m,c,cd=DATA[a]
        for p,i,k,b,d in [("Binder",3,0,"Reinforce Bond",-.015),("Hexwright",0,0,"Wasting Script",.015),("Hexwright",1,1,"Cinder Hex",-.01),("Hexwright",3,1,"Wasting Script",-.015),("Ruinweaver",0,0,"Ruin Bolt",.015),("Ruinweaver",0,1,"Pact Spark",-.01),("Ruinweaver",3,1,"Concentrated Ruin",-.02)]:
            if a==b and self.trait(p,i,k):m+=d
        for p,i,k,b,d in [("Binder",1,0,"Binding Command",1),("Binder",1,1,"Binding Command",-1),("Hexwright",2,0,"Withering Pattern",1),("Hexwright",2,1,"Withering Pattern",-1),("Ruinweaver",3,0,"Concentrated Ruin",1)]:
            if a==b and self.trait(p,i,k):c=max(1,c+d)
        if a=="Binding Command" and self.trait("Binder",2,0):cd-=2
        if a=="Protective Circle" and self.trait("Binder",3,1):cd+=3
        if a=="Fractured Seal" and self.trait("Ruinweaver",2,0):cd+=3
        return roundhalf(1.12*m*maxmana(self.gate(a))),c,cd
    def amount(self,a):
        w=DATA[a][1];n=(roundhalf(.6*targets(self.gate(a))[3]*w)+.4*targets(self.level)[3]*w*component(self,"magic"))*POWER[self.path]
        for p,i,k,b in [("Binder",1,0,"Binding Command"),("Hexwright",0,0,"Wasting Script"),("Ruinweaver",0,0,"Ruin Bolt"),("Ruinweaver",1,0,"Break the Knot"),("Ruinweaver",2,1,"Rend the Seal"),("Ruinweaver",3,0,"Concentrated Ruin")]:
            if a==b and self.trait(p,i,k):n*=1.18
        return n
    def strike(self,t,e,n,hit,periodic=False,pet=False,ability=None,inherited=None):
        original=n
        if e.hp<=0:return 0.
        if not periodic:
            r=roll_site(self,n,"magic")
            if not r.landed:return 0.
            n=r.amount
        kind=CATALOGUE_COMPONENTS["Warlock",ability] if ability else None
        if not pet and t<self.vulnerable.get(e.id,0) and (not getattr(hit,"school_scoped",False) or kind=="arcane"):n*=1.12
        multi=getattr(hit,"mixed",None)
        if inherited is not None and original>0 and multi is not None:
            school,amount=inherited
            second=n*(amount/original)
            actual=multi(e,((kind,n-second),(school,second)))
        else:actual=deliver(hit,e,n,kind) if kind else hit(e,n)
        if pet:self.summon_damage+=actual
        return actual
    def minion_injure(self,t,n):
        if not self.pet_hp:return
        self.pet_hp=max(0,self.pet_hp-n)
        if not self.pet_hp:self.pet_lock=max(self.pet_lock,t+80)
    def cancel(self):
        if self.pending:self.pending=None;self.cancelled+=1
    def absorb(self,t,n,floor=0.):
        actual=min(n*.8,self.ward[0],max(0.,n-floor)) if t<self.ward[1] else 0.
        self.ward=(self.ward[0]-actual,self.ward[1]);self.absorbed+=actual
        if n-actual>0 and self.pending and self.pending[0]=="Quiet Bargain":self.cancel()
        return actual
    def die(self):
        self.pet_hp=0;self.curses.clear();self.marks.clear();self.vulnerable.clear();self.controlled.clear();self.slows.clear();self.ward=(0.,0);self.cancel()
        self.expired+=self.charges;self.charges=0
    def add_curse(self,t,e,a,n,ticks=5,awards=0):
        if any(d.target is e and d.name==a for d in self.curses):return False
        same=[d for d in self.curses if d.name==a]
        if len(same)>=3:return False
        self.curses.append(Curse(e,a,n/5,ticks,t+8,awards));return True
    def apply(self,t,a,e,mobs,hit):
        if not self.gate(a) or self.pending or t<self.gcd or t<self.ready.get(a,0):return False
        if a not in SELF and (e not in mobs or e.hp<=0 or abs(e.x-self.x)>30):return False
        own=[d for d in self.curses if d.target is e];marked=e is not None and t<self.marks.get(e.id,0)
        if a in ("Seal Rupture","Break the Knot","Rend the Seal","Fractured Seal") and not marked:return False
        if a in DOTS and (any(d.name==a for d in own) or sum(d.name==a for d in self.curses)>=3):return False
        if a=="Double Inscription" and not own:return False
        if a=="Withering Pattern" and not any(not d.amplified for d in own):return False
        if a in ("Quiet Decay","Final Inscription") and not own:return False
        if a=="Quiet Decay":
            d=max(own,key=lambda d:d.left*d.value)
            if sum(c.name==d.name for c in self.curses)>=3 or not any(m.hp>0 and m is not e and abs(m.x-e.x)<=8 and not any(c.target is m and c.name==d.name for c in self.curses) for m in mobs):return False
        if a=="Unravel" and getattr(e,"ward",0)<=0:return False
        pet=self.pet_hp>0 and t<self.pet_until
        if a=="Bound Manifestation" and (pet or t<self.pet_lock):return False
        if a in ("Binding Command","Reinforce Bond","Recall Bond","Grand Binding") and not pet:return False
        if a=="Reinforce Bond" and self.pet_hp>=self.pet_max:return False
        if a=="Quiet Bargain" and self.mana>.7*self.maximum:return False
        m,c,cd=self.cost(a)
        if a=="Ruin Ascendant":c=self.charges
        if self.mana<m or self.charges<c or (a=="Ruin Ascendant" and c<2):return False
        self.mana-=m;self.spent+=m;self.charges-=c;self.used+=c;self.ready[a]=t+4*cd;self.gcd=t+6;self.uses[a]+=1
        if a=="Quiet Bargain":self.pending=(a,None,t+12,0);return True
        if a=="Concentrated Ruin":self.pending=(a,e,t+8,self.amount(a));return True
        if a=="Bound Manifestation":
            self.pet_max=targets(self.level)[0]*.55;self.pet_hp=self.pet_max;self.pet_until=t+160;self.pet_next=t+8;self.pet_landed=0;return True
        if a=="Recall Bond":self.pet_hp=0;self.pet_lock=t+80;return True
        if a=="Reinforce Bond":
            n=min(self.pet_max-self.pet_hp,self.pet_max*(.38 if self.trait("Binder",2,1) else .32));self.pet_hp+=n;self.summon_healed+=n;return True
        if a=="Grand Binding":self.empowered=t+48;return True
        if a=="Protective Circle":
            self.ward=(targets(self.level)[0]*(.18 if self.trait("Binder",0,1) else .15),t+(44 if self.trait("Binder",3,1) else 32));return True
        if a=="Binding Knot":
            if not e.boss:self.controlled[e.id]=t+8;self.slows[e.id]=t+24
            return True
        if a=="Unravel":e.ward=0;return True
        if a=="Fractured Seal":self.vulnerable[e.id]=t+(40 if self.trait("Ruinweaver",2,0) else 28);return True
        if a in DOTS:
            if roll_site(self,1,"magic",critical=False).landed:
                ticks=6 if (a=="Lingering Brand" and self.trait("Hexwright",0,1) or a=="Double Inscription" and self.trait("Hexwright",1,0)) else 5
                self.add_curse(t,e,a,self.amount(a),ticks,2 if a=="Lingering Brand" else 0)
            return True
        if a=="Withering Pattern":
            d=max((d for d in own if not d.amplified),key=lambda d:d.value*d.left);d.value*=1.4 if self.trait("Hexwright",2,0) else 1.25;d.amplified=True;return True
        if a=="Quiet Decay":
            d=max(own,key=lambda d:d.left*d.value)
            for target in sorted((m for m in mobs if m.hp>0 and m is not e and abs(m.x-e.x)<=8 and not any(c.target is m and c.name==d.name for c in self.curses)),key=lambda m:m.id)[:2]:
                self.add_curse(t,target,d.name,d.value*5*.65,min(d.left+int(self.trait("Hexwright",3,0)),5))
            return True
        n=self.amount(a);inherited=None
        if a=="Rend the Seal":self.marks.pop(e.id,None)
        if a=="Final Inscription":
            d=max(own,key=lambda d:d.left*d.value);bonus=d.value*d.left*.7
            n+=bonus;inherited=(CATALOGUE_COMPONENTS["Warlock",d.name],bonus);self.curses.remove(d)
        if a=="Ruin Ascendant":n*=c/2
        actual=self.strike(t,e,n,hit,pet=a=="Binding Command",ability=a,inherited=inherited)
        if a=="Cinder Hex" and actual>0:self.marks[e.id]=t+40
        return True
    def tick(self,t,hp,hmax,mobs,hit,coordinated=True,solo=False):
        if hp<=0:return
        self.gain((.011+getattr(self,"gear_regen_delta",0))*self.maximum/4)
        if self.charges and t-self.last_gain>=60:
            self.charges-=1;self.expired+=1;self.last_gain=t
        live=[e for e in mobs if e.hp>0 and abs(e.x-self.x)<=30]
        target=min(live,key=lambda e:(e.boss,e.hp,e.id),default=None)
        if self.pet_hp and t>=self.pet_until:self.pet_hp=0
        if self.pet_hp and target and t>=self.pet_next:
            self.pet_next=t+8;actual=self.strike(t,target,targets(self.level)[3]*.90*POWER[self.path]*(1.35 if t<self.empowered else 1)*component(self,"companion_magic"),hit,pet=True,ability="manifestation autoattack")
            if actual>0:
                self.pet_landed+=1
                if self.pet_landed==3:self.gain_charge(t,1)
        for d in list(self.curses):
            if d.target.hp<=0 or not d.left:self.curses.remove(d);continue
            if t>=d.next_tick:
                n=self.strike(t,d.target,d.value,hit,periodic=True,ability=d.name);d.left-=1;d.next_tick+=8
                if n>0 and d.awards:
                    d.awards-=1;self.gain_charge(t,2 if self.trait("Binder",0,0) or self.trait("Ruinweaver",1,1) else 1)
                if not d.left:self.curses.remove(d)
        if self.pending:
            a,e,end,n=self.pending
            if t<end:return
            self.pending=None
            if a=="Quiet Bargain":self.gain(.22*self.maximum)
            elif e in live:self.strike(t,e,n,hit,ability=a)
            self.gcd=t+6;return
        if not target or t<self.gcd:return
        rot=[]
        def add(*ns,e=target):rot.extend((a,e) for a in ns)
        early_pack=solo and self.level<25 and len(live)>1
        if hp/hmax<(.75 if early_pack else .55) and (t>=self.ward[1] or not self.ward[0]):add("Protective Circle",e=None)
        if hp/hmax<.45 and not target.boss:add("Binding Knot")
        if self.mana<.25*self.maximum and (target.boss or hp/hmax>.8):add("Quiet Bargain",e=None)
        if early_pack and self.path=="Binder" and not self.pet_hp:add("Bound Manifestation",e=None)
        if target.hp>targets(self.level)[3]*3:add("Lingering Brand")
        if t>=self.marks.get(target.id,0):add("Cinder Hex")
        if self.path=="Binder":
            if not self.pet_hp:add("Bound Manifestation",e=None)
            if self.pet_hp<.6*self.pet_max:add("Reinforce Bond",e=None)
            add("Grand Binding",e=None);add("Binding Command")
        if self.path=="Hexwright":
            if target.hp>targets(self.level)[3]*4:add("Wasting Script","Double Inscription","Withering Pattern")
            if len(live)>1:add("Quiet Decay")
            add("Final Inscription")
        if self.path=="Ruinweaver":add("Fractured Seal","Ruin Ascendant","Concentrated Ruin","Break the Knot","Ruin Bolt")
        if target.hp>targets(self.level)[3]*4:add("Dread Thread")
        add("Seal Rupture","Pact Spark","Rend the Seal","Cinder Hex")
        for a,e in rot:
            if self.apply(t,a,e,mobs,hit):break
    def check(self):
        assert 0<=self.charges<=5 and self.earned-self.used-self.expired==self.charges
        assert 0<=self.mana<=self.maximum+1e-8 and abs(self.maximum+self.gained-self.spent-self.mana)<1e-6
        assert 0<=self.pet_hp<=self.pet_max
        assert all(sum(d.name==a for d in self.curses)<=3 for a in DOTS)
        assert len({(d.target.id,d.name) for d in self.curses})==len(self.curses)
