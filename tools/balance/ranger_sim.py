"""Provisional Ranger active-family model; no runtime companion authority."""
from combat_outcomes import roll_site
from typed_resistance import deliver,CATALOGUE_COMPONENTS
from action_scaling import component,weapon_ticks,weapon_ratio,record_auto
from dataclasses import dataclass,field
from collections import Counter
import random
from mage_sim import targets,roundhalf

# rank gates, raw damage seconds, Focus cost/gain, cooldown and windup seconds
DATA={
"Measured Shot":([1,12,28,48,68],1.7,0,18,3,0),
"Piercing Arrow":([2,14,30,50,70],2.65,30,0,4,0),
"Trail Snare":([3],0,10,0,18,0),
"Pinning Shaft":([4,18,34,54,74],1.65,20,0,8,0),
"Field Remedy":([6],0,15,0,45,0),
"Forked Volley":([8,24,40,60,78],2.0,35,0,8,0),
"Spotter's Mark":([12],0,0,0,18,0),
"Sidearm Cut":([16,32,52,72],1.25,0,0,3,0),
"Fleet Step":([20],0,10,0,25,0),
"Deep Draw":([30,48,68],3.5,40,0,8,2),
"Horizon Shot":([10,26,46,66],3.3,30,0,6,1.5),
"Steady Breath":([25,45,65],0,0,0,20,0),
"Needle Volley":([40,60,76],2.7,40,0,10,0),
"Seamfinder":([60,76],3.4,35,0,10,0),
"Farwatch Release":([80],5.5,50,0,40,3),
"Call Companion":([10],0,0,0,30,0),
"Coordinated Fang":([25,45,65],3.0,30,0,8,0),
"Field Dressing":([40,60,76],0,20,0,15,0),
"Guard Command":([60],0,20,0,30,0),
"Pack Accord":([80],4.5,45,0,40,0),
"Thornline Trap":([10,26,46,66],2.5,25,0,12,0),
"Tripwire Bolt":([25,45,65],0,10,0,15,0),
"Ambush Volley":([40,60,76],2.7,30,0,10,0),
"Wilderness Screen":([60,76],0,20,0,25,0),
"Closing Ring":([80],4.5,45,0,40,0),
}
PATHS={
"Longsight":{"Horizon Shot","Steady Breath","Needle Volley","Seamfinder","Farwatch Release"},
"Beastwarden":{"Call Companion","Coordinated Fang","Field Dressing","Guard Command","Pack Accord"},
"Trailkeeper":{"Thornline Trap","Tripwire Bolt","Ambush Volley","Wilderness Screen","Closing Ring"},
}
COMMON=set(DATA)-set.union(*PATHS.values())
SELF={"Field Remedy","Fleet Step","Steady Breath","Call Companion","Field Dressing","Guard Command","Wilderness Screen"}
POWER={"Longsight":.64,"Beastwarden":.54,"Trailkeeper":.65}
AIMED={"Deep Draw","Horizon Shot","Farwatch Release"}
PET={"Coordinated Fang","Pack Accord"}

@dataclass
class Ranger:
    level:int
    path:str
    actor_id:str="ranger"
    seed:int=0
    talents:tuple|None=None
    x:float=0.
    focus:int=50
    gained:int=0
    spent:int=0
    ready:dict=field(default_factory=dict)
    uses:Counter=field(default_factory=Counter)
    marks:dict=field(default_factory=dict)
    slows:dict=field(default_factory=dict)
    trap:tuple|None=None
    sprung:tuple|None=None
    pending:tuple|None=None
    gcd:int=0
    next_auto:int=8
    next_pet:int=8
    breath:int=0
    speed:int=0
    screen:int=0
    guard:int=0
    pet_hp:float=0.
    pet_max:float=0.
    called:bool=False
    pet_damage:float=0.
    pet_received:float=0.
    pet_healed:float=0.
    owner_healed:float=0.
    interrupts:int=0
    interrupted:int=0
    misses:int=0
    rng:random.Random=field(init=False,repr=False)
    def __post_init__(self):
        if self.path not in PATHS:raise ValueError("invalid Ranger path")
        if self.talents is not None and (len(self.talents)!=4 or any(x not in (0,1) for x in self.talents)):raise ValueError("invalid talents")
        self.rng=random.Random(self.seed);self.pet_max=.5*targets(self.level)[0]
    def trait(self,p,i,c):return self.path==p and self.talents is not None and self.level>=(20,35,55,70)[i] and self.talents[i]==c
    def gate(self,a):return max((g for g in DATA[a][0] if g<=self.level),default=0) if a in COMMON|PATHS[self.path] else 0
    def gain(self,n):
        n=min(n,100-self.focus);self.focus+=n;self.gained+=n
    def cost_cd(self,a):
        _,_,cost,_,cd,_=DATA[a]
        for p,i,c,b,delta in [
            ("Longsight",1,0,"Horizon Shot",5),("Longsight",2,0,"Deep Draw",5),("Longsight",3,1,"Deep Draw",-5),
            ("Beastwarden",1,0,"Coordinated Fang",5),("Beastwarden",1,1,"Coordinated Fang",-5),
            ("Trailkeeper",0,0,"Thornline Trap",5),("Trailkeeper",1,0,"Thornline Trap",-5),("Trailkeeper",2,1,"Pinning Shaft",5)]:
            if a==b and self.trait(p,i,c):cost+=delta
        for p,i,c,b,delta in [("Beastwarden",3,0,"Coordinated Fang",-2),("Beastwarden",3,1,"Guard Command",5),
                               ("Trailkeeper",1,1,"Tripwire Bolt",-3),("Trailkeeper",3,0,"Ambush Volley",-2),("Trailkeeper",3,1,"Wilderness Screen",5)]:
            if a==b and self.trait(p,i,c):cd+=delta
        return cost,cd
    def amount(self,a):
        w=DATA[a][1];v=(roundhalf(.6*targets(self.gate(a))[3]*w)+.4*targets(self.level)[3]*w*component(self,"physical"))*POWER[self.path]
        for p,i,c,b in [("Longsight",1,0,"Horizon Shot"),("Longsight",2,0,"Deep Draw"),("Beastwarden",1,0,"Coordinated Fang"),
                        ("Trailkeeper",0,0,"Thornline Trap"),("Trailkeeper",2,0,"Ambush Volley")]:
            if a==b and self.trait(p,i,c):v*=1.15
        return v
    def target_ok(self,a,e,mobs):
        if e not in mobs or e.hp<=0:return False
        dist=abs(e.x-self.x)
        if a=="Sidearm Cut":return dist<=3
        reach=40 if a=="Horizon Shot" else 30
        if a=="Horizon Shot" and self.trait("Longsight",0,1):reach+=5
        return dist<=reach
    def strike(self,t,e,n,hit,pet=False,melee=False,kind="physical"):
        if e.hp<=0:return 0.
        r=roll_site(self,n,"physical")
        if not r.landed:self.misses+=1;return 0.
        n=r.amount
        if not pet and not melee:
            if t<self.marks.get(e.id,0):n*=1.1
            if abs(e.x-self.x)<=3:n*=.65
        actual=deliver(hit,e,n,kind)
        if pet:self.pet_damage+=actual
        return actual
    def eligible(self,t,a,e,mobs,in_combat,moving):
        if not self.gate(a) or t<self.gcd or self.pending or t<self.ready.get(a,0):return False
        if a in AIMED and moving:return False
        if a not in SELF and not self.target_ok(a,e,mobs):return False
        if a=="Call Companion" and (in_combat or self.called):return False
        if a in PET|{"Field Dressing","Guard Command"} and self.pet_hp<=0:return False
        if a=="Field Dressing" and self.pet_hp>=self.pet_max:return False
        if a=="Tripwire Bolt" and e.cast_end<=t:return False
        if a=="Seamfinder" and t>=self.marks.get(e.id,0):return False
        if a in {"Ambush Volley","Closing Ring"} and (not self.sprung or t>=self.sprung[1] or abs(e.x-self.sprung[0])>5):return False
        if a=="Closing Ring" and t>=self.marks.get(e.id,0):return False
        if a in {"Trail Snare","Thornline Trap"} and self.trap:return False
        return self.focus>=self.cost_cd(a)[0]
    def apply(self,t,a,e,mobs,hit,heal,allies=None,in_combat=True,moving=False):
        if not self.eligible(t,a,e,mobs,in_combat,moving):return False
        cost,cd=self.cost_cd(a);self.focus-=cost;self.spent+=cost;self.ready[a]=t+4*cd;self.gcd=t+6;self.uses[a]+=1
        if a in AIMED:self.pending=(a,e,t+int(DATA[a][5]*4));return True
        self.effect(t,a,e,mobs,hit,heal,allies)
        return True
    def effect(self,t,a,e,mobs,hit,heal,allies):
        if a=="Call Companion":self.called=True;self.pet_hp=self.pet_max;return
        if a=="Field Remedy":self.owner_healed+=heal(.12*targets(self.level)[0]*(1.15 if self.trait("Beastwarden",0,1) else 1));return
        if a=="Field Dressing":
            n=min(self.pet_max-self.pet_hp,.28*self.pet_max*(1.15 if self.trait("Beastwarden",2,1) else 1));self.pet_hp+=n;self.pet_healed+=n;return
        if a=="Guard Command":self.guard=t+(32 if self.trait("Beastwarden",3,1) else 24);return
        if a=="Fleet Step":self.speed=t+20;return
        if a=="Steady Breath":self.breath=t+40;return
        if a=="Spotter's Mark":self.marks[e.id]=t+(72 if self.trait("Beastwarden",2,0) else 60);return
        if a=="Wilderness Screen":
            self.screen=t+(24 if self.trait("Trailkeeper",3,1) else 16)
            ally=allies if allies is not None else self.actor_id
            for m in mobs:m.table.drop(ally,25)
            return
        if a in {"Trail Snare","Thornline Trap"}:self.trap=(e.x,t+32,a);return
        if a=="Tripwire Bolt":e.cast_end=0;e.lock=t+12;self.interrupts+=1;return
        n=self.amount(a)
        if a in AIMED and t<self.breath:
            n*=1.28 if self.trait("Longsight",1,1) else 1.18;self.breath=0
        if a=="Seamfinder":n*=1.24 if self.trait("Longsight",3,0) else 1.15
        if a in PET:
            if self.pet_hp<=0:return
            if a=="Pack Accord":
                self.strike(t,e,n*.5,hit);self.strike(t,e,n*.5,hit,True)
            else:self.strike(t,e,n,hit,True)
            return
        if a in {"Forked Volley","Needle Volley","Ambush Volley","Closing Ring"}:
            self.strike(t,e,n,hit)
            center=self.sprung[0] if a in {"Ambush Volley","Closing Ring"} else e.x
            for m in sorted(mobs,key=lambda z:z.id):
                if m is not e and m.hp>0 and abs(m.x-center)<=5:
                    self.strike(t,m,n*(.65 if a=="Needle Volley" and self.trait("Longsight",2,1) else .5),hit);break
            return
        landed=self.strike(t,e,n,hit,melee=a=="Sidearm Cut")
        if a=="Measured Shot" and landed>0:self.gain(18+(5 if self.trait("Longsight",0,0) or self.trait("Beastwarden",0,0) else 0))
        if a=="Pinning Shaft" and landed>0 and not e.boss:self.slows[e.id]=t+(28 if self.trait("Trailkeeper",2,1) else 20)
    def pet_injure(self,n):
        actual=min(self.pet_hp,max(0,n));self.pet_hp-=actual;self.pet_received+=actual
        return actual
    def protect(self,t,n,floor=0.):
        return self.pet_injure(min(.25*n,max(0.,n-floor))) if self.pet_hp>0 and t<self.guard else 0.
    def tick(self,t,hp,hmax,mobs,hit,heal,in_combat=True,moving=False,coordinated=True,ally=None):
        if hp<=0:return
        if t%4==0:self.gain(4 if in_combat else 7)
        if self.trap:
            x,end,a=self.trap
            if t>=end:self.trap=None
            else:
                nearby=[e for e in mobs if e.hp>0 and abs(e.x-x)<=2]
                if nearby:
                    e=min(nearby,key=lambda z:z.id);self.trap=None;self.sprung=(x,t+32)
                    if not e.boss:self.slows[e.id]=t+(32 if a=="Trail Snare" and self.trait("Trailkeeper",0,1) else 24)
                    if a=="Thornline Trap":self.strike(t,e,self.amount(a),hit,kind=CATALOGUE_COMPONENTS["Ranger",a])
        if self.pending:
            a,e,end=self.pending
            if moving or not self.target_ok(a,e,mobs):self.pending=None;self.interrupted+=1
            elif t>=end:self.pending=None;self.effect(t,a,e,mobs,hit,heal,ally)
        live=[e for e in mobs if e.hp>0 and abs(e.x-self.x)<=30]
        e=min(live,key=lambda z:(z.boss,z.hp,z.id),default=None)
        if e and in_combat and self.pet_hp>0 and t>=self.next_pet:
            self.next_pet=t+8;self.strike(t,e,.58*targets(self.level)[3]*component(self,"companion_physical"),hit,True)
        if e and in_combat and not moving and not self.pending and t>=self.next_auto:
            self.next_auto=t+weapon_ticks(self);record_auto(self,t,self.strike(t,e,.65*targets(self.level)[3]*POWER[self.path]*component(self,"physical")*weapon_ratio(self),hit)>0)
        if t<self.gcd or self.pending:return
        if not in_combat:
            self.apply(t,"Call Companion",None,mobs,hit,heal,in_combat=False);return
        if not e:return
        rot=[]
        def add(*names,target=e):rot.extend((a,target) for a in names)
        if hp/hmax<.55:add("Field Remedy",target=None)
        if self.path=="Beastwarden":
            if self.pet_hp<.65*self.pet_max:add("Field Dressing",target=None)
            if hp/hmax<.5:add("Guard Command",target=None)
            add("Pack Accord","Coordinated Fang")
        if self.path=="Trailkeeper":
            caster=next((m for m in live if m.cast_end>t),None)
            if caster and coordinated:add("Tripwire Bolt",target=caster)
            if hp/hmax<.4:add("Wilderness Screen",target=None)
            if e.hp>targets(self.level)[3]*5 and t>=self.marks.get(e.id,0):add("Spotter's Mark")
            add("Closing Ring","Ambush Volley","Thornline Trap")
        if e.hp>targets(self.level)[3]*5 and t>=self.marks.get(e.id,0):add("Spotter's Mark")
        if self.path=="Longsight":
            if self.focus>=40 and t>=self.breath:add("Steady Breath",target=None)
            add("Farwatch Release","Seamfinder")
            if len(live)>1:add("Needle Volley")
            add("Horizon Shot")
        if len(live)>1:add("Forked Volley")
        if abs(e.x-self.x)<=3:add("Sidearm Cut")
        add("Deep Draw","Piercing Arrow","Measured Shot")
        for a,target in rot:
            if self.apply(t,a,target,mobs,hit,heal,ally,in_combat,moving):break
    def check(self):
        assert 0<=self.focus<=100 and 50+self.gained-self.spent==self.focus
        assert 0<=self.pet_hp<=self.pet_max and self.pet_damage>=0

