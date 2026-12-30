"""Breaker/Skirmisher raid adapter using existing Warrior candidate coefficients."""
from dataclasses import dataclass,field
from collections import Counter
import random
from action_scaling import component,warrior_stats,record_auto
from combat_outcomes import roll_site
from typed_resistance import deliver
from warrior_utility import DATA,rank,amount
from warrior_sim import ROTATIONS,targets

PATHS={"Breaker","Skirmisher"}
CANDIDATE_POWER={"Breaker":1.,"Skirmisher":1.}
@dataclass
class WarriorDamage:
    level:int
    path:str
    actor_id:str
    seed:int=0
    x:float=12.
    momentum:int=0
    earned:int=0
    spent:int=0
    lost:int=0
    wasted:int=0
    ready:dict=field(default_factory=dict)
    uses:Counter=field(default_factory=Counter)
    marks:dict=field(default_factory=dict)
    expose:dict=field(default_factory=dict)
    controlled:dict=field(default_factory=dict)
    pending:list=field(default_factory=list)
    gcd:int=0
    main_clock:float=0.
    off_clock:float=0.
    last_hit:int=-1000
    last_cross:int=-1000
    flurry_until:int=0
    guard:tuple=(0.,0,False)
    interrupts:int=0
    absorbed:float=0.
    rng:random.Random=field(init=False,repr=False)
    def __post_init__(self):
        if self.path not in PATHS:raise ValueError("invalid Warrior damage path")
        self.rng=random.Random(self.seed)
    def gain(self,n):
        actual=min(100-self.momentum,n);self.momentum+=actual;self.earned+=actual;self.wasted+=n-actual
    def use(self,t,a,cost,cd):
        if t<self.gcd or t<self.ready.get(a,0) or self.momentum<cost:return False
        self.momentum-=cost;self.spent+=cost;self.ready[a]=t+cd*4;self.gcd=t+6;self.uses[a]+=1
        return True
    def damage_amount(self,a):
        raw=targets(self.level)[3]
        return amount(self.level,a,*warrior_stats(self))*(1.75 if a=="Slash" and rank(self.level,a)==0 else 1)
    def strike(self,t,e,n,hit):
        if e.hp<=0 or abs(e.x-self.x)>3:return 0.
        r=roll_site(self,n,"physical",legacy_crit=.10)
        if not r.landed:return 0.
        n=r.amount
        # The common resolver already applies 20% baseline armour; exposure
        # changes armour rating, not a second blanket damage reduction.
        v,end=self.expose.get(e.id,(0,0));exposure=v if t<end else 0
        exposed=getattr(hit,"exposed",None)
        if exposed is None:n*=1.25/(1+.25*(1-exposure)) if exposure else 1
        v,end=self.marks.get(e.id,(0,0));n*=1+v if t<end else 1
        actual=exposed(e,n*CANDIDATE_POWER[self.path],exposure) if exposed else deliver(hit,e,n*CANDIDATE_POWER[self.path],"physical")
        if actual>0:self.last_hit=t
        return actual
    def protect(self,t,n,physical,floor):
        pct,end,physical_only=self.guard
        v=min(max(0,n-floor),n*pct) if t<end and (physical or not physical_only) else 0.
        self.absorbed+=v;return v
    def cancel(self):self.pending.clear()
    def die(self):
        self.lost+=self.momentum;self.momentum=0;self.pending.clear();self.guard=(0.,0,False);self.flurry_until=0;self.controlled.clear()
    def rest(self,t):
        # Candidate out-of-combat Momentum fades by 5/second, not a reset.
        if t%4==0:
            n=min(5,self.momentum);self.momentum-=n;self.lost+=n
        self.cancel()
    def tick(self,t,health,hmax,mobs,hit,offensive=True,coordinated=True):
        if health<=0:return
        live=[e for e in mobs if e.hp>0 and abs(e.x-self.x)<=3]
        target=min(live,key=lambda e:(e.boss,e.hp,e.id),default=None)
        if not offensive or not target:
            self.cancel();return
        for due,e,n in self.pending[:]:
            if t>=due:self.strike(t,e,n,hit);self.pending.remove((due,e,n))
        raw=targets(self.level)[3];speed=getattr(getattr(self,"action_gear",None),"weapon_speed",3 if self.path=="Breaker" else 2)
        cadence=(.85 if self.path=="Skirmisher" else 1)*(1+([.12,.15][rank(self.level,"Measured Flurry")] if t<self.flurry_until else 0))
        self.main_clock+=.25*cadence
        if self.path=="Skirmisher":self.off_clock+=.25*cadence
        if self.main_clock>=speed:
            self.main_clock-=speed
            n=self.strike(t,target,.45*raw*speed*(.65 if self.path=="Skirmisher" else 1)*component(self,"physical"),hit);record_auto(self,t,n>0)
            if n>0:self.gain(6)
        if self.path=="Skirmisher" and self.off_clock>=2:
            self.off_clock-=2
            n=self.strike(t,target,.45*raw*2*.35*component(self,"physical"),hit);self.off_attempts=getattr(self,"off_attempts",0)+1
            if n>0:self.gain(3)
        live=[e for e in live if e.hp>0]
        if not live or self.pending or t<self.gcd:return
        target=min(live,key=lambda e:(e.boss,e.hp,e.id));low=health/hmax
        casting=next((e for e in live if e.cast_end>t),None)
        if coordinated and casting and self.level>=2 and self.use(t,"Pommel Jolt",5,12):
            if self.strike(t,casting,self.damage_amount("Pommel Jolt"),hit):
                casting.cast_end=0;casting.lock=t+12;self.interrupts+=1
            return
        if self.level>=30 and low<.45 and self.use(t,"Last Stand",30,90):
            r=sum(self.level>=g for g in (30,48,68))-1;self.guard=((.25,.28,.30)[r],t+24,False);return
        if low<.65 and self.level>=3 and t>=self.guard[1] and self.use(t,"Settling Guard",20,15):
            r=sum(self.level>=g for g in (3,16,32,52,72))-1;self.guard=((.15,.17,.19,.21,.23)[r],t+20,True);return
        if self.path=="Skirmisher" and self.level>=60 and t>=self.flurry_until and self.use(t,"Measured Flurry",20,35):
            self.flurry_until=t+24;return
        if self.path=="Breaker":
            finisher="Crushing Arc" if len(live)>1 and self.level>=60 else "Earthsplitter" if self.level>=80 else None
            if finisher and t>=self.ready.get(finisher,0):
                _,_,cd,cost,_=DATA[finisher]
                if self.use(t,finisher,max(1,cost-5),cd):
                    n=self.damage_amount(finisher)
                    for e in ([target] if finisher=="Earthsplitter" else sorted(live,key=lambda e:(e is not target,e.id))[:4]):
                        actual=self.strike(t,e,n*(1 if e is target else .65),hit)
                        if finisher=="Earthsplitter" and actual and not e.boss:self.controlled[e.id]=t+4
                    return
                # Build rather than spending the reserved finishing resource.
                if self.use(t,"Slash",0,4):
                    if self.strike(t,target,self.damage_amount("Slash"),hit)>0:self.gain(12)
                return
            if self.level>=40 and t>=self.expose.get(target.id,(0,0))[1] and target.hp/raw>=12 and self.use(t,"Expose the Seam",10,24):
                self.expose[target.id]=((.10,.12,.14)[rank(self.level,"Expose the Seam")],t+40);return
        if self.level>=16 and t>=self.marks.get(target.id,(0,0))[1] and (self.path!="Breaker" or target.hp/raw>=12) and self.use(t,"Hewing Blow",20,15):
            if self.strike(t,target,self.damage_amount("Hewing Blow"),hit)>0:self.marks[target.id]=((.04,.05,.06,.07)[rank(self.level,"Hewing Blow")],t+32)
            return
        rotation=ROTATIONS[self.path][:]
        if len(live)>1:rotation.insert(0,"Broad Sweep")
        for a in rotation:
            if rank(self.level,a)<0:continue
            if a=="Crosscut" and (t-self.last_hit>16 or self.last_hit==self.last_cross):continue
            _,_,cd,cost,gen=DATA[a]
            if self.path=="Breaker" and a in {"Splintering Blow","Hammerfall","Crushing Arc","Earthsplitter"}:cost=max(1,cost-5)
            if not self.use(t,a,cost,cd):continue
            n=self.damage_amount(a);actual=0.
            if a=="Steel Tempest":self.pending.extend((t+2*i,target,n/4) for i in range(1,5))
            elif a=="Broad Sweep":
                actual=sum(self.strike(t,e,n*(1 if e is target else .65),hit) for e in sorted(live,key=lambda e:(e is not target,e.id))[:3])
            elif a=="Twin Cut":
                actual=self.strike(t,target,n*.65,hit)+self.strike(t,target,n*.35,hit)
            else:
                if a=="Crosscut":self.last_cross=self.last_hit
                actual=self.strike(t,target,n,hit)
            if actual>0:self.gain(gen)
            break
    def check(self):
        assert 0<=self.momentum<=100 and self.earned-self.spent-self.lost==self.momentum
