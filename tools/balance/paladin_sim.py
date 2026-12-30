"""Paladin active-family candidate, not runtime combat authority."""
from combat_outcomes import roll_site,level_roll
from action_scaling import component,weapon_ticks,weapon_ratio,record_auto
from typed_resistance import CATALOGUE_COMPONENTS,deliver,deliver_hybrid
from dataclasses import dataclass,field
from fractions import Fraction as F
from collections import Counter
import unittest, random
from mage_sim import targets,maxmana,roundhalf
from threat_sim import heal_threat

# gates, budget seconds, rank-gate hybrid Mana fraction, Conviction cost, cast seconds, cd
DATA={
"Oathstrike":([1,12,28,48,68],1.65,0,0,0,4),
"Mending Touch":([2,14,30,50,70],3.0,.10,0,2,0),
"Warding Sign":([3,16,32,52,72],0,.10,0,0,18),
"Radiant Edge":([4,18,34,54,74],2.4,0,2,0,6),
"Call to Duty":([6],0,0,0,0,15),
"Sanctifying Pulse":([8,24,40,60,78],2.0,.16,0,0,12),
"Seal of Resolve":([12],0,.04,0,0,35),
"Judgment Mark":([16,32,52,72],0,0,0,0,12),
"Purifying Hand":([20],0,.07,0,0,8),
"Sacred Shelter":([30,48,68],0,0,2,0,20),
"Shield of Vows":([10,26,46,66],1.65,0,0,0,5),
"Intercession":([25,45,65],0,.07,0,0,25),
"Consecrated Guard":([40,60,76],0,.15,0,0,25),
"Vowkeeper":([60,76],0,0,3,0,35),
"Citadel Oath":([80],0,.17,0,0,90),
"Dawn Cleave":([10,26,46,66],3.0,0,3,0,8),
"Sunbrand":([25,45,65],0,.06,0,0,18),
"Oathfire":([40,60,76],2.8,0,3,0,12),
"Radiant Advance":([60,76],0,0,0,0,30),
"Daybreak Verdict":([80],4.2,0,4,0,40),
"Guiding Light":([10,26,46,66],3.6,.095,0,2.5,0),
"Mercy's Ward":([25,45,65],0,0,2,0,18),
"Circle of Care":([40,60,76],2.5,.17,0,2,12),
"Steadfast Mercy":([60,76],5.0,.15,0,0,12),
"Beacon of Sanctuary":([80],3.0,.22,0,0,90),
}
PATHS={
"Oathguard":{"Shield of Vows","Intercession","Consecrated Guard","Vowkeeper","Citadel Oath"},
"Dawnsworn":{"Dawn Cleave","Sunbrand","Oathfire","Radiant Advance","Daybreak Verdict"},
"Lightwarden":{"Guiding Light","Mercy's Ward","Circle of Care","Steadfast Mercy","Beacon of Sanctuary"},
}
COMMON=set(DATA)-set.union(*PATHS.values())
# Candidate weapon/power budgets by role, not a separate level multiplier.
WEAPON_PROFILE={"Oathguard":.72,"Dawnsworn":.76,"Lightwarden":.65}
HOSTILE={"Oathstrike","Radiant Edge","Call to Duty","Judgment Mark","Shield of Vows","Dawn Cleave","Sunbrand","Oathfire","Daybreak Verdict"}
HEALS={"Mending Touch","Sanctifying Pulse","Guiding Light","Circle of Care","Steadfast Mercy","Beacon of Sanctuary"}
def max_paladin_mana(level):return roundhalf(.75*maxmana(level))

@dataclass
class Paladin:
    level:int
    path:str
    actor_id:str="paladin"
    seed:int=0
    talents:tuple|None=None
    group:set|None=None
    positions:dict=field(default_factory=lambda:{"paladin":12.,"tank":12.,"mage":0.,"priest":-2.})
    mana:float=field(init=False)
    maximum:float=field(init=False)
    hp:float=field(init=False)
    maxhp:float=field(init=False)
    rng:random.Random=field(init=False,repr=False)
    conviction:int=0
    gained:float=0.
    spent:float=0.
    conviction_gained:int=0
    conviction_spent:int=0
    healing:float=0.
    overhealing:float=0.
    absorbed:float=0.
    resisted:int=0
    cleanses:int=0
    ready:dict=field(default_factory=dict)
    uses:Counter=field(default_factory=Counter)
    wards:dict=field(default_factory=dict)
    guards:dict=field(default_factory=dict)
    credited:set=field(default_factory=set)
    marks:dict=field(default_factory=dict)
    brands:dict=field(default_factory=dict)
    hot:list=field(default_factory=list)
    afflictions:dict=field(default_factory=dict)
    pending:tuple|None=None
    gcd:int=0
    seal:int=0
    advance:int=0
    advance_damage:bool=False
    advance_damage_until:int=0
    next_auto:int=8
    consumable_heal_bonus:float=0.
    def __post_init__(self):
        if self.path not in PATHS:raise ValueError("invalid path")
        if self.talents is not None and (len(self.talents)!=4 or any(x not in (0,1) for x in self.talents)):raise ValueError("invalid talents")
        self.maximum=self.mana=max_paladin_mana(self.level)
        self.maxhp=self.hp=targets(self.level)[0]
        self.rng=random.Random(self.seed)
    def trait(self,p,i,c):return self.path==p and self.talents is not None and self.level>=(20,35,55,70)[i] and self.talents[i]==c
    def gate(self,a):
        return max((g for g in DATA[a][0] if g<=self.level),default=0) if a in COMMON|PATHS[self.path] else 0
    def gain(self,n):
        n=min(n,self.maximum-self.mana);self.mana+=n;self.gained+=n
    def charge(self,n=1):
        n=min(n,5-self.conviction);self.conviction+=n;self.conviction_gained+=n
    def amount(self,a):
        w=DATA[a][1];v=roundhalf(.6*targets(self.gate(a))[3]*w)+.4*targets(self.level)[3]*w*component(self,"healing" if a in HEALS else "physical" if a in {"Oathstrike","Shield of Vows","Dawn Cleave"} else "magic")
        if (a=="Mending Touch" and self.trait("Lightwarden",0,1) or a=="Guiding Light" and self.trait("Lightwarden",1,0) or a=="Circle of Care" and self.trait("Lightwarden",2,0) or a=="Steadfast Mercy" and self.trait("Lightwarden",3,0) or a=="Oathfire" and self.trait("Dawnsworn",2,0)):v*=1.15
        return v*(1+self.consumable_heal_bonus) if a in HEALS else v
    def costs(self,a):
        _,_,f,c,cast,cd=DATA[a]
        if a=="Guiding Light" and self.trait("Lightwarden",0,0) or a=="Consecrated Guard" and self.trait("Oathguard",2,0):f*=.85
        if a=="Guiding Light" and self.trait("Lightwarden",1,0) or a=="Steadfast Mercy" and self.trait("Lightwarden",3,1) or a=="Sunbrand" and self.trait("Dawnsworn",1,0):f*=1.10
        if a=="Sacred Shelter" and self.trait("Oathguard",1,0) or a=="Oathfire" and self.trait("Dawnsworn",2,0):c+=1
        if a=="Dawn Cleave" and self.trait("Dawnsworn",0,1) or a=="Radiant Edge" and self.trait("Dawnsworn",2,1) or a=="Mercy's Ward" and self.trait("Lightwarden",2,1):c=max(1,c-1)
        if a=="Vowkeeper" and self.trait("Oathguard",3,0):cd+=5
        if a=="Intercession" and self.trait("Oathguard",3,1):cd-=3
        if a=="Circle of Care" and self.trait("Lightwarden",2,0):cd+=3
        return roundhalf(max_paladin_mana(self.gate(a))*f),c,cast,cd
    def start(self,t,a,target,health,mobs):
        if not self.gate(a) or self.pending or t<self.gcd or t<self.ready.get(a,0):return False
        if a in HOSTILE:
            if target not in mobs or target.hp<=0 or abs(target.x-self.positions[self.actor_id])>(20 if a in ("Call to Duty","Judgment Mark","Sunbrand") else 3):return False
            if a=="Daybreak Verdict" and max(self.marks.get(target.id,0),self.brands.get(target.id,0))<=t:return False
            if a=="Call to Duty" and target.table.victim==self.actor_id:return False
        elif health.get(target,0)<=0:return False
        if a=="Purifying Hand" and not self.afflictions.get(target):return False
        m,c,cast,cd=self.costs(a)
        if self.mana<m or self.conviction<c:return False
        self.mana-=m;self.spent+=m;self.conviction-=c;self.conviction_spent+=c
        self.uses[a]+=1;self.ready[a]=t+round(cd*4);self.gcd=t+6
        if cast:self.pending=(a,target,t+round(cast*4))
        return True
    def interrupt(self,t):
        if t<self.seal:
            self.seal=0;self.resisted+=1;return False
        self.pending=None;return True
    def absorb(self,t,actor,amount,floor):
        # Each non-spender protection activation may earn only one charge.
        room=max(0,amount-floor);saved=0.
        g=self.guards.get(actor)
        if g and g[1]>t:
            pct,end,token,earn=g;n=min(room,amount*pct);saved+=n
            if n>0 and earn and token not in self.credited:self.charge();self.credited.add(token)
        w=self.wards.get(actor)
        if w and w[1]>t:
            pool,end,token,earn=w;n=min(pool,room-saved);saved+=n
            self.wards[actor]=(pool-n,end,token,earn)
            if n>0 and earn and token not in self.credited:self.charge();self.credited.add(token)
        self.absorbed+=saved
        return saved
    def protection(self,t,actor):
        w=self.wards.get(actor);g=self.guards.get(actor)
        return (w[0] if w and t<w[1] else 0,g[0] if g and t<g[1] else 0)
    def effect(self,t,a,target,health,maximum,tables,mobs,hit):
        selected=sorted((x for x in health if health[x]>0 and (self.group is None or x in self.group)),key=lambda x:(health[x]/maximum[x],x))[:3]
        def heal(x,v,critical=True):
            if health.get(x,0)<=0:return 0
            if critical:v=roll_site(self,v,"healing").amount
            actual=min(maximum[x]-health[x],v);health[x]+=actual
            self.healing+=actual;self.overhealing+=v-actual
            heal_threat(tables,self.actor_id,x,F(str(actual)))
            return actual
        def ward(x,pct,dur,earn=True):
            if health.get(x,0)<=0:return
            n=targets(self.gate(a))[0]*pct
            if a=="Warding Sign" and self.trait("Oathguard",0,1) or a=="Mercy's Ward" and self.trait("Lightwarden",1,1):n*=1.15
            if a=="Warding Sign" and self.trait("Oathguard",2,1):dur+=2
            old=self.wards.get(x)
            if not old or old[1]<=t or old[0]<=n:self.wards[x]=(n,t+4*dur,(a,t),earn)
        def guard(x,pct,dur,earn=True):
            if health.get(x,0)<=0:return
            old=self.guards.get(x)
            if not old or old[1]<=t or old[0]<=pct:self.guards[x]=(pct,t+4*dur,(a,t),earn)
        if a in HOSTILE:
            if target.hp<=0:return
            if a=="Call to Duty":target.table.taunt(self.actor_id,t/4)
            elif a=="Judgment Mark":self.marks[target.id]=t+4*(14 if self.trait("Dawnsworn",1,1) else 12)
            elif a=="Sunbrand":self.brands[target.id]=t+48
            else:
                v=self.amount(a)*WEAPON_PROFILE[self.path]
                if a=="Oathstrike" and self.marks.get(target.id,0)>t:v*=1.15
                if self.brands.get(target.id,0)>t:v*=1.18 if self.trait("Dawnsworn",1,0) else 1.15
                if self.advance_damage and t<self.advance_damage_until:
                    v*=1.25 if self.trait("Dawnsworn",3,0) else 1.20;self.advance_damage=False
                if a=="Oathfire":
                    for i,e in enumerate(sorted((e for e in mobs if e.hp>0 and abs(e.x-target.x)<=4),key=lambda e:(abs(e.x-target.x),e.id))[:3]):
                        school=CATALOGUE_COMPONENTS["Paladin",a]
                        roll=level_roll(self,v*(1 if i==0 else .65),"physical" if school=="physical" else "magic")
                        if roll.landed:deliver(hit,e,roll.amount,school,F(1))
                else:
                    roll=level_roll(self,v,"physical" if a=="Radiant Edge" or CATALOGUE_COMPONENTS["Paladin",a]=="physical" else "magic")
                    if not roll.landed:return
                    v=roll.amount
                    n=deliver_hybrid(hit,target,v,"Paladin",a,F(1)) if a=="Radiant Edge" else deliver(hit,target,v,CATALOGUE_COMPONENTS["Paladin",a],F(23,10) if a=="Shield of Vows" and self.trait("Oathguard",0,0) else F(2) if a=="Shield of Vows" else F(1))
                    if n>0 and a in ("Oathstrike","Shield of Vows"):self.charge(2 if a=="Oathstrike" and self.trait("Dawnsworn",0,0) else 1)
        elif a=="Warding Sign":ward(target,.15,8)
        elif a=="Consecrated Guard":ward(self.actor_id,.25,10)
        elif a=="Mercy's Ward":ward(target,.20,8,False)
        elif a=="Sacred Shelter":guard(self.actor_id,.25 if self.trait("Oathguard",1,0) else .20,6,False)
        elif a=="Intercession":guard(target,.18 if self.trait("Oathguard",1,1) else .15,6)
        elif a=="Vowkeeper":
            guard(self.actor_id,.29 if self.trait("Oathguard",3,0) else .25,8,False)
            for e in sorted((e for e in mobs if e.hp>0 and abs(e.x-self.positions[self.actor_id])<=6),key=lambda e:e.id)[:3]:
                e.table.add(self.actor_id,F(roundhalf(targets(self.gate(a))[3])))
        elif a=="Citadel Oath":
            for x in selected:guard(x,.15,6)
        elif a=="Seal of Resolve":self.seal=t+24
        elif a=="Purifying Hand":self.afflictions.pop(target,None);self.cleanses+=1
        elif a=="Radiant Advance":self.advance=t+(24 if self.trait("Dawnsworn",3,1) else 16);self.advance_damage=True;self.advance_damage_until=t+16
        elif a=="Steadfast Mercy":
            # One charge per successful periodic activation, not per tick.
            self.hot=[v for v in self.hot if v[1]!=target]
            self.hot.extend((t+8*i,target,self.amount(a)/5,(a,t)) for i in range(1,7 if self.trait("Lightwarden",3,1) else 6))
        elif a in HEALS:
            targets_=selected if a in ("Sanctifying Pulse","Circle of Care","Beacon of Sanctuary") else [target]
            total=sum(heal(x,self.amount(a)) for x in targets_)
            if total>0:self.charge()
            if a=="Beacon of Sanctuary":
                for x in targets_:guard(x,.15,6,False)
    def tick(self,t,health,maximum,tables,mobs,hit,offensive=True,allow_taunt=False):
        if health.get(self.actor_id,0)<=0:return
        self.gain((.01+getattr(self,"gear_regen_delta",0))*self.maximum/4)
        for when,x,v,token in self.hot:
            if when==t and health.get(x,0)>0:
                n=min(maximum[x]-health[x],v);health[x]+=n;self.healing+=n;self.overhealing+=v-n
                heal_threat(tables,self.actor_id,x,F(str(n)))
                if n>0 and token not in self.credited:self.charge();self.credited.add(token)
        self.hot=[h for h in self.hot if h[0]>t and health.get(h[1],0)>0]
        if self.pending and t>=self.pending[2]:
            a,x,end=self.pending;self.pending=None
            self.effect(t,a,x,health,maximum,tables,mobs,hit)
        near=[e for e in mobs if e.hp>0 and abs(e.x-self.positions[self.actor_id])<=3]
        target=min(near,key=lambda e:((getattr(e,"owner",self.actor_id)!=self.actor_id) if self.path=="Oathguard" else getattr(e,"boss",False),e.table.victim==self.actor_id if self.path=="Oathguard" else False,e.hp,e.id),default=None)
        if offensive and target and t>=self.next_auto:
            roll=level_roll(self,.9*targets(self.level)[3]*WEAPON_PROFILE[self.path]*(1.5 if self.path=="Dawnsworn" else 1)*component(self,"physical")*weapon_ratio(self,12 if self.path=="Dawnsworn" else 8),"physical",critical=False)
            n=deliver(hit,target,roll.amount,"physical",F(1)) if roll.landed else 0.
            record_auto(self,t,n>0)
            if n>0:self.charge()
            self.next_auto=t+weapon_ticks(self,12 if self.path=="Dawnsworn" else 8)
        if self.pending or t<self.gcd:return
        alive=[x for x in health if health[x]>0];ally=min(alive,key=lambda x:(health[x]/maximum[x],x))
        ratio=health[ally]/maximum[ally];own=health[self.actor_id]/maximum[self.actor_id];injured=sum(health[x]/maximum[x]<.75 for x in alive if self.group is None or x in self.group)
        rot=[]
        def add(names,x=ally):rot.extend((a,x) for a in names)
        if allow_taunt:
            loose=next((e for e in near if getattr(e,"owner",self.actor_id)==self.actor_id and e.table.victim!=self.actor_id),None)
            if loose:add(["Call to Duty"],loose)
        if self.path=="Oathguard":
            if own<.7:add(["Vowkeeper","Sacred Shelter","Consecrated Guard","Warding Sign"],self.actor_id)
            if injured>=2:add(["Citadel Oath"],self.actor_id)
            if ratio<.7 and ally!=self.actor_id:add(["Intercession"])
        if self.path=="Lightwarden":
            if injured>=2:add(["Beacon of Sanctuary","Circle of Care","Sanctifying Pulse"])
            if ratio<.60 and self.protection(t,ally)[0]<=0:add(["Mercy's Ward","Warding Sign"])
            if ratio<.8 and not any(h[1]==ally for h in self.hot):add(["Steadfast Mercy"])
            if ratio<.85:add(["Guiding Light","Mending Touch"])
        elif ratio<.35:add(["Mending Touch"])
        if self.path=="Dawnsworn" and own<.65:add(["Sacred Shelter"],self.actor_id)
        for x in alive:
            if self.afflictions.get(x):add(["Purifying Hand"],x)
        if offensive and target:
            if self.path=="Dawnsworn":
                long=target.hp>targets(self.level)[3]*4
                if long and self.brands.get(target.id,0)<=t:add(["Sunbrand"],target)
                if long and self.brands.get(target.id,0)<=t and self.marks.get(target.id,0)<=t:add(["Judgment Mark"],target)
                if long:add(["Radiant Advance"],self.actor_id)
                if len(near)>1:add(["Oathfire"],target)
                add(["Daybreak Verdict","Dawn Cleave"],target)
            if self.path=="Oathguard":add(["Shield of Vows"],target)
            add(["Radiant Edge","Oathstrike"],target)
        for a,x in rot:
            if self.start(t,a,x,health,mobs):
                if not DATA[a][4]:self.effect(t,a,x,health,maximum,tables,mobs,hit)
                break
    def check(self):
        assert abs(self.maximum+self.gained-self.spent-self.mana)<1e-6
        assert 0<=self.mana<=self.maximum and 0<=self.conviction<=5
        assert self.conviction_gained-self.conviction_spent==self.conviction

class Tests(unittest.TestCase):
    def test_all_25_active_effects(self):
        from types import SimpleNamespace
        from threat_sim import Table
        covered=set()
        for path,extra in PATHS.items():
            for a in sorted(COMMON|extra):
                p=Paladin(80,path)
                p.charge(5)
                health={"paladin":500.,"tank":500.,"mage":500.}
                maximum={x:3000. for x in health}
                table=Table({"tank":F(100)},"tank",eligible=set(health),melee={"paladin","tank"})
                mob=SimpleNamespace(id=0,hp=10000.,x=12.,table=table)
                mobs=[mob]
                p.afflictions["tank"]=[1]
                p.marks[0]=100
                p.brands[0]=100
                def hit(e,n,m):
                    d=min(e.hp,n);e.hp-=d;return d
                who=mob if a in HOSTILE else "tank"
                self.assertTrue(p.start(1,a,who,health,mobs),a)
                if not DATA[a][4]:p.effect(1,a,who,health,maximum,[table],mobs,hit)
                p.gcd=1000
                for t in range(2,51):p.tick(t,health,maximum,[table],mobs,hit,offensive=False)
                if a=="Call to Duty":self.assertEqual(table.victim,"paladin")
                elif a=="Judgment Mark":self.assertGreater(p.marks[0],1)
                elif a=="Sunbrand":self.assertEqual(p.brands[0],49)
                elif a in HOSTILE:self.assertLess(mob.hp,10000.,a)
                elif a=="Purifying Hand":self.assertFalse(p.afflictions.get("tank"))
                elif a=="Seal of Resolve":self.assertGreater(p.seal,1)
                elif a=="Radiant Advance":self.assertGreater(p.advance,1)
                elif a in HEALS:self.assertGreater(p.healing,0,a)
                elif a in ("Warding Sign","Mercy's Ward","Consecrated Guard"):self.assertTrue(p.wards)
                else:self.assertTrue(p.guards,a)
                p.check();covered.add(a)
        self.assertEqual(covered,set(DATA));self.assertEqual(len(covered),25)
    def test_resource_and_failed_actions(self):
        p=Paladin(20,"Oathguard")
        self.assertFalse(p.gate("Dawn Cleave"))
        self.assertFalse(p.gate("Consecrated Guard"))
        self.assertFalse(p.start(1,"Sacred Shelter","paladin",{"paladin":1},[]))
        p.mana=0;p.maximum=0
        self.assertFalse(p.start(1,"Mending Touch","paladin",{"paladin":1},[]))
        self.assertEqual(p.conviction,0);self.assertEqual(p.spent,0)
    def test_overheal_and_ward_credit(self):
        from threat_sim import Table
        p=Paladin(20,"Oathguard")
        health={"paladin":100.,"tank":100.};table=Table({"tank":F(100)},"tank",eligible=set(health))
        p.effect(1,"Mending Touch","tank",health,health.copy(),[table],[],None)
        self.assertEqual(p.conviction,0);self.assertNotIn("paladin",table.threat)
        p.effect(1,"Warding Sign","tank",health,health.copy(),[table],[],None)
        self.assertEqual(p.conviction,0)
        self.assertEqual(p.absorb(2,"tank",10,10),0)
        self.assertGreater(p.absorb(3,"tank",10,2),0);self.assertEqual(p.conviction,1)
        p.absorb(4,"tank",10,2);self.assertEqual(p.conviction,1);p.check()
    def test_capped_conviction_and_control(self):
        p=Paladin(80,"Dawnsworn");p.charge(20);self.assertEqual(p.conviction,5)
        p.effect(1,"Seal of Resolve","paladin",{"paladin":1},{"paladin":1},[],[],None)
        self.assertFalse(p.interrupt(2));self.assertTrue(p.interrupt(3));p.check()

