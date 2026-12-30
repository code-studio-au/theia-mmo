"""Quarter-second solo and Warrior/Mage duo prototype; deterministic, no engine changes."""
import argparse,csv,itertools,math,unittest
from dataclasses import dataclass,field
from fractions import Fraction as F
from mage_sim import DATA as CORE, PATHS, ALLOCATIONS, targets, maxmana, roundhalf
from mage_utility import DATA as EXTRA
from threat_sim import Table,damage_threat
from warrior_sim import rank_base
from priest_sim import Priest
from consumables import Consumables
from threat_sim import heal_threat
D={**CORE}
for a,(g,w,c,cd,cast) in EXTRA.items():D[a]=(g,w,c,cast,cd)
# Canonical numbers for the approved rank gates, before experimental cost discount.
COSTS={
"Arc Spark":[6,14,25,40,54],"Kindle":[13,31,54,83,111],"Rime Thread":[7,17,28,43,57],"Pattern Shield":[18,40,64,96,127],"Disrupt Pattern":[5],"Conflux Bolt":[24,49,74,105,133],"Unbind":[14],"Prism Burst":[42,71,107,143],"Quiet Study":[0],"Folded Ward":[54,80,108],"Cinder Lance":[25,48,77,106],"Heatwake":[66,107,148],"Burning Lattice":[57,81,100],"Furnace Pulse":[162,200],"Crown of Embers":[252],"Rime Lance":[21,40,64,88],"Shiver Field":[47,75,104],"Frost Lattice":[74,105,130],"Glacial Ward":[145,180],"Winter Pattern":[241],"Fracture Script":[21,40,64,88],"Mirrored Thread":[47,75,104],"Resonant Bolt":[74,105,130],"Pattern Cascade":[154,190],"Perfect Equation":[252]}
SPECS={p:set(a for a in names.split("|")) for p,names in zip(PATHS,["Cinder Lance|Heatwake|Burning Lattice|Furnace Pulse|Crown of Embers","Rime Lance|Shiver Field|Frost Lattice|Glacial Ward|Winter Pattern","Fracture Script|Mirrored Thread|Resonant Bolt|Pattern Cascade|Perfect Equation"])}
COMMON=set(D)-set.union(*SPECS.values())
@dataclass
class Mob:
    id:int
    hp:float
    x:float
    table:Table
    ward:float=0
    slow:float=0
    slow_end:int=0
    root:int=0
    distract:int=0
    next_hit:int=8
    next_cast:int=16
    cast_end:int=0
    lock:int=0
    pattern:int=0
    burn:list=field(default_factory=list)
    heat:list=field(default_factory=list)
def simulate(L,path,alloc,count=1,scale=1.,duo=False,spread=False,talents=(0,0,0,0),lead=2.,adaptive=True,priest=False,seed=0,priest_path="Mender",offensive=False,priest_mana=1.,mage_mana=1.,initial_hp=(1.,1.,1.),affliction=False,waves=1,rest=0.,priest_talents=None,consumables="none",potion_stock=3):
    if waves<1 or rest<0:raise ValueError("invalid endurance scenario")
    if priest and not duo:raise ValueError("Priest requires party")
    if any(not 0<=x<=1 for x in (priest_mana,mage_mana,*initial_hp)):
        raise ValueError("invalid initial fraction")
    healer=Priest(L,seed,priest_path,priest_talents) if priest else None
    if healer:
        healer.mana*=priest_mana;healer.hp*=initial_hp[2]
    priest_initial=healer.mana if healer else 0.
    hp,ehp,ttk,raw=targets(L);pool=2*(L-1)
    intel=pool if alloc=="intellect" else pool/2 if alloc=="mixed" else 0
    sta=pool if alloc=="stamina" else pool/4 if alloc=="mixed" else 0
    spirit=pool if alloc=="spirit" else pool/4 if alloc=="mixed" else 0
    maxhp=max(1,hp+5*(sta-pool/4));mh=maxhp*initial_hp[1];th=hp*initial_hp[0]
    maxm=max(1,maxmana(L)+4*(intel-pool/2));mana=maxm*mage_mana;mage_initial=mana;sp=max(0,.8*raw+.35*(intel-pool/2))
    regen=max(.005,min(.03,.015+.00004*(spirit-pool/4)))
    actors={"mage","tank"} if duo else {"mage"}
    if healer:actors.add("priest")
    supplies=Consumables(L,actors,consumables,potion_stock) if consumables!="none" else None
    def spawn(wave,now):
        return [Mob(wave*3000+i,ehp*scale,12+i*(6 if spread else 1.5),Table({"tank" if duo else "mage":F(0)},"tank" if duo else "mage",eligible=set(actors),melee={"tank"} if duo else set()),ward=ehp*.12 if i==0 and L>=12 and count>1 else 0,next_hit=now+8,next_cast=now+16) for i in range(count)]
    mobs=spawn(0,0)
    completed=0;report=[];resume=None
    gcd=0;ready={};pending=None;resonant=0;cinders=[];shield=0;shieldend=0;wardend=0;wardpct=0
    mom=0;tgcd=0;tr={};tank_x=12;uses={};mage_dmg=tank_dmg=priest_dmg=0;mage_ticks=tank_ticks=priest_ticks=0;interrupts=ticks=0;minmana=mana;spent=gained=0.;t=0
    incoming=.25*hp/ttk/.7*scale
    def live():return [e for e in mobs if e.hp>1e-8]
    def rk(a):return sum(L>=g for g in D[a][0])-1
    def val(a):
        g,w,*_=D[a];return roundhalf(.6*targets(g[rk(a)])[3]*w)+.5*w*sp
    def gain(n):
        nonlocal mana,gained
        d=min(maxm-mana,n);mana+=d;gained+=d
    def use_supplies(resting=False,begin=False):
        nonlocal th,mh
        if not supplies:return
        for a in supplies.actors:
            h,hmax,m,mmax=(th,hp,None,None) if a=="tank" else (mh,maxhp,mana,maxm) if a=="mage" else (healer.hp,healer.maxhp,healer.mana,healer.maximum)
            if begin:supplies.begin_rest(t,a,h,hmax,m,mmax);continue
            restore,resource=supplies.recover(t,a,h,hmax,m,mmax) if resting else supplies.potion(t,a,h,hmax,m,mmax)
            if a=="tank":th+=restore
            elif a=="mage":mh+=restore;gain(resource)
            else:healer.hp+=restore;healer.gain(resource)
            if restore and not resting:
                heal_threat([e.table for e in live()],a,a,F(str(restore)))
    def hit(e,v,actor="mage"):
        nonlocal mage_dmg,tank_dmg,priest_dmg
        if e.hp<=0:return
        v*=.8*(1+supplies.output_bonus(actor,t) if supplies else 1);absorb=min(e.ward,v*.8);e.ward-=absorb
        n=min(e.hp,v-absorb);e.hp-=n;e.root=e.distract=0
        damage_threat(e.table,actor,F(str(n)),F(3,2) if actor=="tank" else F(1))
        if actor=="mage":mage_dmg+=n
        elif actor=="tank":tank_dmg+=n
        else:priest_dmg+=n
    def aoe(e,rad,cap):
        return sorted((x for x in live() if abs(x.x-e.x)<=rad),key=lambda x:(abs(x.x-e.x),x.id))[:cap]
    def risk(e):
        ts=e.table.threat;return (e.table.victim!="tank",max(ts.get("mage",0),ts.get("priest",0))-ts.get("tank",0),-e.hp)
    def take(actor,n):
        nonlocal mh,th,shield,pending
        floor=.2*n
        if healer:healer.injured[actor]=t
        if actor=="tank":
            n*=max(.2,.7*(1-wardpct if t<wardend else 1))
            th=max(0,th-n+(healer.absorb(t,actor,n,floor) if healer else 0))
        elif actor=="priest":
            n*=.9;healer.hurt(n-healer.absorb(t,actor,n,floor))
        else:
            n*=.9;absorb=min(shield,max(0,n-n*.2/.9)) if t<shieldend else 0
            shield-=absorb;remaining=n-absorb
            mh=max(0,mh-remaining+(healer.absorb(t,actor,remaining,floor) if healer else 0))
            if pending and pending[0]=="Quiet Study":pending=None
    def effect(a,e):
        nonlocal shield,shieldend,wardend,wardpct,cinders,resonant,interrupts
        if a=="Quiet Study":return
        if a=="Pattern Shield":
            shield=targets(D[a][0][rk(a)])[0]*(.12+.01*rk(a))*(1.15 if path=="Frostbinder" and L>=20 and talents[0]==1 else 1);shieldend=t+32;return
        if a=="Glacial Ward":
            shield=max(shield if t<shieldend else 0,targets(D[a][0][rk(a)])[0]*[.22,.25][rk(a)]*(1.2 if L>=70 and talents[3]==0 else 1));shieldend=t+32;return
        if a=="Folded Ward":
            wardpct=[.08,.10,.12][rk(a)];wardend=t+24;return
        if e.hp<=0:return
        v=val(a)
        if a=="Unbind":e.ward=0
        elif a=="Disrupt Pattern":
            if e.cast_end>t:e.cast_end=0;e.lock=t+12;interrupts+=1
        elif a=="Kindle":
            n=6 if path=="Emberwright" and L>=20 and talents[0]==1 else 5
            e.burn=[(t+8*i,v/5*(1.15 if path=="Emberwright" and L>=55 and talents[2]==1 else 1)) for i in range(1,n+1)]
        elif a=="Burning Lattice":
            if e.burn:
                hit(e,v*(1.15 if L>=55 and talents[2]==0 else 1)+.85*sum(n for _,n in e.burn));e.burn=[]
        elif a=="Rime Thread":
            hit(e,v);e.slow=[.25,.27,.29,.31,.33][rk(a)];e.slow_end=t+4*(6 if path=="Frostbinder" and L>=70 and talents[3]==1 else 4)
        elif a=="Shiver Field":
            for x in aoe(e,5,3):x.slow=[.35,.37,.39][rk(a)];x.slow_end=t+4*(6+(2 if L>=35 and talents[1]==1 else 0))
        elif a=="Mirrored Thread":e.distract=t+round(4*([3,3.5,4][rk(a)]+(1 if L>=35 and talents[1]==1 else 0)))
        elif a=="Frost Lattice":
            hit(e,v*(1.15 if L>=55 and talents[2]==0 else 1));e.root=t+round(4*[2,2.5,3][rk(a)])
        elif a=="Rime Lance":hit(e,v*(1+.2*(1.15 if L>=20 and talents[0]==0 else 1) if t<e.slow_end else 1))
        elif a in ("Prism Burst","Furnace Pulse","Winter Pattern","Heatwake"):
            rad=6 if a in ("Furnace Pulse","Winter Pattern") or (a=="Heatwake" and L>=70 and talents[3]==1) else 5
            centre=Mob(-1,1,0,e.table) if a=="Furnace Pulse" else e
            sel=aoe(centre,rad,4 if a in ("Furnace Pulse","Winter Pattern") else 3)
            if a=="Furnace Pulse" and L>=70 and talents[3]==0:v*=1.15
            if a=="Heatwake" and L>=35 and talents[1]==0:v*=1.15
            for i,x in enumerate(sel):
                n=v*(1 if i==0 else .7)
                if a=="Heatwake":x.heat.extend((t+8*j,n/4) for j in range(1,5))
                else:hit(x,n)
                if a=="Winter Pattern":x.slow=.4;x.slow_end=t+20
        elif a=="Pattern Cascade":
            chosen=[e]
            while len(chosen)<3:
                near=[x for x in live() if x not in chosen and abs(x.x-chosen[-1].x)<=6]
                if not near:break
                chosen.append(min(near,key=lambda x:(abs(x.x-chosen[-1].x),x.id)))
            for i,x in enumerate(chosen):hit(x,v*(1 if i==0 else .65*(1.15 if L>=70 and talents[3]==0 else 1)))
        elif a=="Cinder Lance":
            hit(e,v*(1.15 if L>=20 and talents[0]==0 else 1));cinders=[x for x in cinders if t-x<=80]+[t]
        elif a=="Crown of Embers":
            if len([x for x in cinders if t-x<=80])>=2:hit(e,v);cinders=[]
        elif a=="Fracture Script":
            hit(e,v*(1.15 if L>=20 and talents[0]==0 else 1));e.pattern=t+32
        elif a=="Resonant Bolt":
            hit(e,v*(1+(.30 if L>=55 and talents[2]==0 else .25) if t<e.pattern else 1));e.pattern=0;resonant=t+60
        elif a=="Perfect Equation":
            if t<e.pattern and t<resonant:hit(e,v);e.pattern=resonant=0
        else:hit(e,v)
    for t in range(1,721*waves+round(rest*4)*max(0,waves-1)):
        if mh<=0 or (duo and th<=0) or (healer and healer.hp<=0):break
        if not live():
            if waves==1:break
            if resume is None:
                completed+=1
                report.append(dict(wave=completed,seconds=t/4,mage_mana=round(100*mana/maxm,2),priest_mana=round(100*healer.mana/healer.maximum,2) if healer else None,tank_hp=round(100*th/hp,2)))
                if completed==waves:break
                resume=t+round(rest*4)
                if rest:
                    use_supplies(resting=True,begin=True)
                    # No new actions or passive health regen during recovery.
                    # Cancel casts without refunds; existing Priest ticks continue.
                    pending=None
                    if healer:
                        if healer.pending and healer.pending[0]=="Living Aegis":
                            healer.wards.pop(healer.pending[1],None)
                        healer.pending=None
            if t<resume:
                gain(.04*maxm/4)
                use_supplies(resting=True)
                if healer:
                    health={"tank":th,"mage":mh,"priest":healer.hp}
                    if supplies:
                        for actor,queue in healer.afflictions.items():
                            if any(when==t for when,n in queue):supplies.interrupt(actor)
                    healer.tick(t,health,{"tank":hp,"mage":maxhp,"priest":healer.maxhp},[],allow_cast=False,regen=.04)
                    th,mh,healer.hp=health["tank"],health["mage"],health["priest"]
                continue
            if supplies and rest:use_supplies(resting=True)
            mobs=spawn(completed,t);resume=None
            if supplies:supplies.end_rest()
        gain(regen*maxm/4)
        use_supplies()
        if healer and supplies:healer.consumable_heal_bonus=supplies.output_bonus("priest",t)
        for e in live():
            for attr in ("burn","heat"):
                queue=getattr(e,attr)
                for when,n in queue:
                    if when==t:hit(e,n);ticks+=1
                setattr(e,attr,[(when,n) for when,n in queue if when>t])
        if not live():
            if waves==1:break
            continue
        if pending:
            a,e,end=pending
            if a=="Quiet Study" and (end-t)%4==0:gain(.05*maxm)
            if t>=end:effect(a,e);pending=None
        if not live():
            if waves==1:break
            continue
        # Bastion fixture: actual ability gates, threat, Momentum and cooldowns, simplified rotation.
        if duo:
            sel=live();target=max(sel,key=risk) if adaptive else sel[0]
            if t%8==0:
                hit(target,.45*raw*2,"tank");mom=min(100,mom+6)
            if t>=tgcd and live():
                target=max(live(),key=risk) if adaptive else live()[0]
                if L>=10 and adaptive and target.table.victim!="tank" and t>=tr.get("Challenge",0):
                    target.table.taunt("tank",t/4);tr["Challenge"]=t+60;tgcd=t+6
                elif L>=60 and adaptive and len(live())>=2 and mom>=25 and t>=tr.get("Hold",0):
                    for x in aoe(target,6,3):x.table.add("tank",F(str(round(rank_base(L,"Shield Drive")+.9*.45*raw))))
                    mom-=25;tr["Hold"]=t+240;tgcd=t+6
                elif L>=8 and adaptive and len(live())>=2 and mom>=25 and t>=tr.get("Sweep",0):
                    for i,x in enumerate(aoe(target,6,3)):hit(x,raw*1.6*(1 if i==0 else .65),"tank")
                    mom-=25;tr["Sweep"]=t+32;tgcd=t+6
                elif L>=10 and t>=tr.get("Shield",0):
                    before=target.table.threat.get("tank",F(0));hit(target,rank_base(L,"Shield Drive")+.9*.45*raw,"tank")
                    target.table.add("tank",target.table.threat.get("tank",F(0))-before);mom=min(100,mom+6);tr["Shield"]=t+20;tgcd=t+6
                else:hit(target,rank_base(L,"Slash")+.45*raw,"tank");mom=min(100,mom+6);tgcd=t+6
        if not live():
            if waves==1:break
            continue
        # Enemy closes on actual aggro target; caster profile every third mob.
        for e in live():
            victim=e.table.select(t/4)
            if victim=="tank":tank_ticks+=1
            elif victim=="priest":priest_ticks+=1
            else:mage_ticks+=1
            if t<e.distract:continue
            if e.id%3==2:
                if e.cast_end and t>=e.cast_end:
                    take(victim,incoming*3);e.cast_end=0
                    if healer and affliction:
                        healer.afflictions[victim]=[(t+8*i,incoming*.4) for i in range(1,4)]
                        if victim=="priest":healer.interrupt(t)
                elif not e.cast_end and t>=max(e.next_cast,e.lock):e.cast_end=t+8;e.next_cast=t+32
            else:
                dest=tank_x if victim=="tank" else -2 if victim=="priest" else 0
                if t>=e.root:
                    step=1*(1-e.slow if t<e.slow_end else 1)
                    e.x+=max(-step,min(step,dest-e.x))
                if abs(e.x-dest)<=3 and t>=e.next_hit and t>=e.root:take(victim,incoming*2);e.next_hit=t+8
        if mh<=0 or (duo and th<=0) or (healer and healer.hp<=0):break
        if not live():
            if waves==1:break
            continue
        if healer:
            for a in list(healer.wards):
                if t>=healer.wards[a][1]:healer.wards.pop(a)
            health={"tank":th,"mage":mh,"priest":healer.hp}
            healer.tick(t,health,{"tank":hp,"mage":maxhp,"priest":healer.maxhp},[e.table for e in live()],live(),lambda e,n:hit(e,n,"priest"),offensive)
            th,mh,healer.hp=health["tank"],health["mage"],health["priest"]
            if min(th,mh,healer.hp)<=0:break
            if not live():
                if waves==1:break
                continue
        if pending or t<gcd or (duo and t<lead*4):continue
        target=min(live(),key=lambda x:(x.hp,x.id));rot=[]
        if duo and th/hp<.65:rot+=["Folded Ward"]
        if mh/maxhp<.85 and (shield<=0 or t>=shieldend):rot+=(["Glacial Ward"] if path=="Frostbinder" else [])+["Pattern Shield"]
        caster=next((e for e in live() if e.cast_end>t and abs(e.x)<=20),None)
        if caster:rot+=["Disrupt Pattern"]
        if target.ward>0:rot+=["Unbind"]
        if mana/maxm<.30 and all(abs(x.x)>3 or x.table.victim=="tank" for x in live()):rot+=["Quiet Study"]
        if len(live())>=2:
            if path=="Emberwright":
                if len([x for x in live() if abs(x.x)<=6])>=2:rot+=["Furnace Pulse"]
                if not any(x.heat for x in live()):rot+=["Heatwake"]
            elif path=="Frostbinder":rot+=["Winter Pattern","Shiver Field"]
            elif path=="Arcanist":rot+=["Pattern Cascade"]
            rot+=["Prism Burst"]
        if not target.burn:rot+=["Kindle"]
        if t>=target.slow_end and abs(target.x)>3:rot+=["Rime Thread"]
        if path=="Emberwright":
            if len([x for x in cinders if t-x<=70])>=2:rot+=["Crown of Embers"]
            if len(target.burn)>=2:rot+=["Burning Lattice"]
            rot+=["Cinder Lance"]
        elif path=="Frostbinder":
            if abs(target.x)>3 and t>=target.root:rot+=["Frost Lattice"]
            if t<target.slow_end:rot+=["Rime Lance"]
        elif path=="Arcanist":
            if t+10<target.pattern and t+10<resonant:rot+=["Perfect Equation"]
            if t+8<target.pattern:rot+=["Resonant Bolt"]
            if abs(target.x)>3 and mh/maxhp<.8:rot+=["Mirrored Thread"]
            rot+=["Fracture Script"]
        rot+=(["Arc Spark","Conflux Bolt"] if mana/maxm<.4 else ["Conflux Bolt","Arc Spark"])
        for a in rot:
            if a not in COMMON|SPECS.get(path,set()) or rk(a)<0 or t<ready.get(a,0):continue
            e=caster if a=="Disrupt Pattern" else target
            if a not in ("Pattern Shield","Glacial Ward","Quiet Study","Furnace Pulse","Folded Ward") and abs(e.x)>(20 if a in ("Disrupt Pattern","Prism Burst","Heatwake","Shiver Field","Winter Pattern","Mirrored Thread") else 25):continue
            _,_,_,cast,cd=D[a];c=COSTS[a][rk(a)]*.85
            if a=="Arc Spark":c*=.75*(.85 if path=="Emberwright" and L>=35 and talents[1]==1 else 1)
            if a=="Cinder Lance" and L>=20 and talents[0]==0:c*=1.1
            if a=="Rime Thread" and path=="Frostbinder" and L>=35 and talents[1]==0:c*=.85
            if a=="Conflux Bolt" and path=="Arcanist" and L>=35 and talents[1]==0:c*=.85
            if a=="Burning Lattice" and L>=55 and talents[2]==0:cd+=3
            if a=="Furnace Pulse" and L>=70 and talents[3]==0:cd+=3
            if a=="Shiver Field" and L>=35 and talents[1]==1:cd+=3
            if a=="Frost Lattice" and L>=55 and talents[2]==1:cd-=3
            if a=="Glacial Ward" and L>=70 and talents[3]==0:cd+=5
            if a=="Disrupt Pattern" and path=="Arcanist" and L>=20 and talents[0]==1:cd-=3
            if a=="Mirrored Thread" and L>=35 and talents[1]==1:cd+=4
            if a=="Unbind" and path=="Arcanist" and L>=55 and talents[2]==1:cd-=4
            if a=="Pattern Cascade" and L>=70 and talents[3]==0:cd+=3
            if a=="Fracture Script" and L>=70 and talents[3]==1:cd-=1
            c=roundhalf(c)
            if mana<c:continue
            mana-=c;spent+=c;minmana=min(minmana,mana);gcd=t+6;ready[a]=t+round(cd*4);uses[a]=uses.get(a,0)+1
            if cast:pending=(a,e,t+round(cast*4))
            else:effect(a,e)
            break
    assert abs(mage_initial+gained-spent-mana)<1e-5 and mana>=0
    result=dict(level=L,path=path,allocation=alloc,count=count,scale=scale,duo=duo,spread=spread,lead=lead,adaptive=adaptive,cleared=not live(),mage_alive=mh>0,tank_alive=th>0,time=t/4,mana_pct=round(mana/maxm*100,2),mage_hp_pct=round(mh/maxhp*100,2),tank_hp_pct=round(th/hp*100,2),tank_aggro_pct=round(100*tank_ticks/max(1,tank_ticks+mage_ticks+priest_ticks),2),mage_damage=round(mage_dmg,2),tank_damage=round(tank_dmg,2),ticks=ticks,interrupts=interrupts,uses=";".join(sorted(uses)))
    if supplies:result["consumables"]=supplies.report()
    if waves>1:
        result.update(cleared=completed==waves,waves_cleared=completed,wave_report=report,rest=rest,min_mage_mana=round(100*minmana/maxm,2))
    if healer:
        assert abs(priest_initial+healer.gained-healer.spent-healer.mana)<1e-5
        result.update(priest_path=priest_path,priest_damage=round(priest_dmg,2),cleanses=healer.cleanses,priest_interrupts=healer.hostile_interrupts,priest_spent=round(healer.spent,2),priest_gained=round(healer.gained,2),priest_alive=healer.hp>0,priest_hp_pct=round(100*healer.hp/healer.maxhp,2),priest_mana_pct=round(100*healer.mana/healer.maximum,2),healing=round(healer.healing,2),overhealing=round(healer.overhealing,2),priest_absorbed=round(healer.absorbed,2),priest_aggro_pct=round(100*priest_ticks/max(1,tank_ticks+mage_ticks+priest_ticks),2),heal_crits=healer.crits,priest_uses=dict(healer.uses))
    return result
def scenarios():
    for L in (10,20,40,60,80):
        for p,a,(n,s),spread in itertools.product(PATHS,ALLOCATIONS,[(1,1),(2,.8),(3,.5),(3,1)],(False,True)):
            yield simulate(L,p,a,n,s,spread=spread)
        for p,a,n,spread,lead,adapt in itertools.product(PATHS,ALLOCATIONS,(2,3,5),(False,True),(0,2),(False,True)):
            yield simulate(L,p,a,n,1,True,spread,lead=lead,adaptive=adapt)
class Tests(unittest.TestCase):
    def test_determinism(self):self.assertEqual(simulate(80,"Arcanist","mixed"),simulate(80,"Arcanist","mixed"))
    def test_party(self):
        a=simulate(80,"Emberwright","mixed",5,duo=True,priest=True)
        self.assertEqual(a,simulate(80,"Emberwright","mixed",5,duo=True,priest=True))
        self.assertTrue(a["cleared"])
        self.assertGreater(a["healing"],0)
        self.assertGreaterEqual(a["priest_mana_pct"],0)
        self.assertLessEqual(a["priest_mana_pct"],100)
    def test_duo(self):
        r=simulate(80,"Emberwright","mixed",3,1,True);self.assertGreater(r["tank_damage"],0);self.assertGreater(r["mage_damage"],0);self.assertTrue(0<=r["tank_aggro_pct"]<=100)
def main():
    rows=list(scenarios())
    with open("mage-encounter-results.csv","w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    print("rows",len(rows))
    for duo in (False,True):
        r=[x for x in rows if x["duo"]==duo];print("duo",duo,"clear",sum(x["cleared"] for x in r),len(r))
    for p in PATHS:
        print(p,simulate(80,p,"mixed",3,1,True,False),flush=True)
if __name__=="__main__":main()
