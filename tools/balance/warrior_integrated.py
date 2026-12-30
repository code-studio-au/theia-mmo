"""Isolated integrated Warrior reference encounter prototype (not server runtime)."""
import argparse,csv,itertools,math,random,statistics,unittest
from dataclasses import dataclass
from fractions import Fraction as F
from warrior_sim import ROTATIONS,ALLOCATIONS,targets
from warrior_utility import DATA,Enemy,rank,amount,damage,cleave_targets
from threat_sim import Table,damage_threat,heal_threat
from warrior_survival import prevention

@dataclass
class Unit(Enemy):
    table:Table|None=None
    next_swing:int=8

def simulate(level,spec,alloc,profile,talents=(0,0,0,0),seed=None,early=1.,tempo=1.,tank_role=1.5,breaker_reduction=0,setup_min_seconds=0.,skirmisher_cadence=1.,pack_count=3,pack_scale=1.):
    """Quarter-second reference simulation; seed enables candidate 5% miss/10% crit."""
    refhp,ehp,ttk,raw=targets(level)
    pool=2*(level-1)
    strength=pool if alloc=="strength" else pool/2 if alloc=="mixed" else 0
    sta=pool if alloc=="stamina" else pool/2 if alloc=="mixed" else 0
    agi=pool if alloc=="agility" else 0
    hpmax=max(1,round(refhp+5*(sta-pool/2)))
    ap=max(0,.15*raw*14+strength-pool/2+.5*agi);weapon=.30*raw
    group=profile in ("group","group_burst")
    actors={"tank","melee","ranged","healer"} if group else {"tank"}
    maximum={a:hpmax if a=="tank" else refhp for a in actors};health=maximum.copy()
    angles=({2:[-25,25],3:[-40,0,40]}[pack_count] if profile=="pack" else [-40,0,40] if group else [0])
    enemies=[Unit(max(1,round(ehp*(pack_scale if profile=="pack" else 1))),a,table=Table({"tank":F(0)},"tank",eligible=set(actors),melee=actors&{"tank","melee"})) for a in angles]
    distance=12. if profile=="approach" else 0.
    incoming=.25*refhp/ttk/.7*(pack_scale if profile=="pack" else 1)
    mom=0;gained=0;spent=0;wasted=0;gcd=0;ready={};uses={};effects={}
    autos=0.;offautos=0.;last_hit=-999;used_cross=-999
    speed=3. if spec=="Breaker" else 2.
    last_victim={id(e):"tank" for e in enemies}
    sprint=flurry=0;flurry_speed=0.;pending=[]
    interrupted=casts=aoe=player_damage=healing=tank_ticks=other_ticks=blocks=misses=crits=switches=0
    raw_in=resolved_in=0.
    role=F(str(tank_role)) if spec=="Bastion" else F(1)
    rng=random.Random(seed) if seed is not None else None
    def gain(n):
        nonlocal mom,gained,wasted
        a=min(100-mom,n);mom+=a;gained+=a;wasted+=n-a
    def use(name,cost,cd):
        nonlocal mom,spent,gcd
        if t<gcd or t<ready.get(name,0) or mom<cost:return False
        mom-=cost;spent+=cost;ready[name]=t+round(cd*4);gcd=t+6
        uses[name]=uses.get(name,0)+1;return True
    def protect(name,cost,cd,dur,pct,scope="all",target="tank"):
        if not use(name,cost,cd):return False
        effects[name]=(t+dur*4,pct,scope,target);return True
    def rv(gates,values):return values[sum(level>=g for g in gates)-1]
    def hit(e,actor,base,ability=F(1),talent=F(1),can_crit=True):
        nonlocal last_hit,player_damage,misses,crits
        if e.hp<=0 or health[actor]<=0:return False
        if rng and rng.random()<.05:misses+=1;return False
        if rng and can_crit and rng.random()<.10:base*=1.5;crits+=1
        loss=min(e.hp,max(1,round(damage(e,t,base))))
        e.hp-=loss
        damage_threat(e.table,actor,int(loss),role if actor=="tank" else F(1),ability,talent)
        if actor=="tank":last_hit=t;player_damage+=loss
        return True
    def injure(e,victim,rawhit,school):
        nonlocal blocks,raw_in,resolved_in
        if not victim or health[victim]<=0:return
        reductions=[1-pct for end,pct,scope,target in effects.values()
                    if t<end and scope in ("all",school) and target in (victim,"group")]
        # Pure survival helper; regular 30% physical armor applies to tank only.
        block=False
        if victim=="tank" and spec=="Bastion" and school=="physical":
            ramp=effects.get("Rampart",(0,0,"",""))
            chance=.1+(ramp[1] if t<ramp[0] else 0)
            block=(rng.random() if rng else ((t//8)*37+e.angle)%100/100)<chance
            if block:blocks+=1;gain(5)
        if victim=="tank":
            out=prevention(rawhit,school,reductions,block)
            raw_in+=rawhit;resolved_in+=out
        else:out=rawhit*max(.2,(.85 if school=="physical" else 1)*math.prod(reductions))
        loss=min(health[victim],max(1,round(out)))
        health[victim]-=loss
        if health[victim]<=0:
            for mob in enemies:mob.table.remove(victim)
    def choose(live):
        if not group:return min(live,key=lambda e:(abs(e.angle),e.angle))
        def risk(e):
            th=e.table.threat
            high=max((v for a,v in th.items() if a!="tank"),default=F(0))
            return (e.table.victim!="tank",high-th.get("tank",0),-e.hp)
        return max(live,key=risk)
    for t in range(1,481):
        live=[e for e in enemies if e.hp>0]
        if not live or health["tank"]<=0:break
        target=choose(live)
        # Keep an actual approach delay; no forced facing or teleport.
        if distance>3:
            dur=5+(2 if spec=="Skirmisher" and level>=20 and talents[0]==1 else 0)
            cd=25-(5 if spec=="Skirmisher" and level>=70 and talents[3]==1 else 0)
            if level>=20 and use("Press Forward",0,cd):sprint=t+dur*4
            distance=max(3.,distance-(1.2 if t<sprint else 1));continue
        for e in live:
            if profile in ("caster","group_burst") and not e.cast_end and t>=e.next_cast and t>=e.lockout:
                e.cast_end=t+8;e.next_cast=t+32
        # Autoattack cadence changes only the clock.
        cadence=(1+flurry_speed if t<flurry else 1)*(skirmisher_cadence if spec=="Skirmisher" else 1)
        autos+=.25*cadence
        if spec=="Skirmisher":offautos+=.25*cadence
        for due,e,rawhit in pending[:]:
            if due==t:hit(e,"tank",rawhit*tempo);pending.remove((due,e,rawhit))
        if autos>=speed:
            if hit(target,"tank",(weapon+ap/14)*speed*(.65 if spec=="Skirmisher" else 1)*(tempo if spec=="Skirmisher" else 1)):gain(6)
            autos-=speed
        if spec=="Skirmisher" and offautos>=2:
            if hit(target,"tank",(weapon+ap/14)*2*.35*tempo):gain(3)
            offautos-=2
        live=[e for e in enemies if e.hp>0]
        if not live:break
        target=choose(live);low=health["tank"]/hpmax
        allylow=min((health[a]/maximum[a],a) for a in actors-{"tank"} if health[a]>0) if group and any(health[a]>0 for a in actors-{"tank"}) else (1,None)
        casting=[e for e in live if e.cast_end>t];loose=[e for e in live if e.table.victim!="tank"]
        if t>=gcd and not pending:
            if group and level>=6 and loose and use("Challenge",0,15):choose(loose).table.taunt("tank",t/4)
            elif level>=2 and casting and use("Pommel Jolt",5,12):
                e=casting[0]
                if hit(e,"tank",amount(level,"Pommel Jolt",weapon,ap)):
                    e.cast_end=0;e.lockout=t+12;interrupted+=1
            elif level>=80 and spec=="Bastion" and low<.50 and protect("Unbroken Bastion",40,120,5,.40):pass
            elif level>=30 and low<.65 and protect("Last Stand",30,78 if spec=="Bastion" and level>=70 and talents[3]==0 else 90,6,rv([30,48,68],[.25,.28,.30])):pass
            elif spec=="Bastion" and level>=60 and len(live)>=2 and use("Hold the Line",25,60):
                effects["Hold the Line"]=(t+24,.12 if level>=70 and talents[3]==1 else .10,"all","group")
                for e in cleave_targets(live,target,360,3):e.table.add("tank",F(round(amount(level,"Shield Drive",weapon,ap))))
            elif spec=="Bastion" and level>=25 and allylow[0]<.85 and protect("Covering Stand",15,30,6,rv([25,45,65],[.12,.14,.16])*(1.2 if level>=35 and talents[1]==1 else 1),target=allylow[1]):pass
            elif spec=="Bastion" and level>=40 and low<.8 and protect("Rampart",20 if level>=55 and talents[2]==0 else 25,25,6,rv([40,60,76],[.10,.12,.14]),"block"):pass
            elif level>=12 and (low<.8 or allylow[0]<.8) and protect("Rally of Steel",20,60,11 if spec=="Bastion" and level>=55 and talents[2]==1 else 8,.08,"physical","group"):pass
            elif level>=3 and low<.7 and protect("Settling Guard",20,18 if spec=="Bastion" and level>=35 and talents[1]==0 else 15,7 if spec=="Bastion" and level>=35 and talents[1]==0 else 5,rv([3,16,32,52,72],[.15,.17,.19,.21,.23])+(.03 if spec=="Bastion" and level>=20 and talents[0]==0 else 0),"physical"):pass
            elif spec=="Breaker" and ((level>=60 and len(live)>1 and t>=ready.get("Crushing Arc",0)) or (level>=80 and len(live)==1 and t>=ready.get("Earthsplitter",0))):
                # Reserve for a ready heavy finisher instead of indefinitely spending on setup.
                name="Crushing Arc" if len(live)>1 else "Earthsplitter"
                cost=max(1,(30-(5 if level>=70 and talents[3]==1 else 0) if name=="Crushing Arc" else 45)-breaker_reduction)
                if use(name,cost,12 if name=="Crushing Arc" else 45):
                    dmg=amount(level,name,weapon,ap)
                    if name=="Crushing Arc":
                        selected=cleave_targets(live,target,150,4)
                        for e in selected:hit(e,"tank",dmg*(1 if e is target else .65))
                        aoe+=len(selected)
                    elif hit(target,"tank",dmg):target.stagger_until=t+4
                elif use("Slash",0,4):
                    if hit(target,"tank",amount(level,"Slash",weapon,ap)):gain(12+(3 if level>=20 and talents[0]==0 else 0))
            elif spec=="Breaker" and level>=40 and t>=target.expose_until and target.hp/(ehp/ttk)>=setup_min_seconds and use("Expose the Seam",max(1,15-breaker_reduction),27 if level>=70 and talents[3]==0 else 24):
                target.expose=[.10,.12,.14][rank(level,"Expose the Seam")];target.expose_until=t+4*(13 if level>=70 and talents[3]==0 else 10)
            elif level>=16 and t>=target.vuln_until and (spec!="Breaker" or target.hp/(ehp/ttk)>=setup_min_seconds) and use("Hewing Blow",20,15):
                if hit(target,"tank",amount(level,"Hewing Blow",weapon,ap)):
                    target.vuln=[.04,.05,.06,.07][rank(level,"Hewing Blow")];target.vuln_until=t+32
            elif spec=="Skirmisher" and level>=60 and t>=flurry and use("Measured Flurry",20,40 if level>=70 and talents[3]==0 else 35):
                flurry=t+4*(8 if level>=70 and talents[3]==0 else 6);flurry_speed=[.12,.15][rank(level,"Measured Flurry")]
            else:
                rotation=ROTATIONS[spec][:]
                if len(live)>1:
                    if spec=="Breaker":rotation.insert(0,"Crushing Arc")
                    rotation.insert(1 if spec=="Breaker" else 0,"Broad Sweep")
                for skill in rotation:
                    if level<DATA[skill][0][0]:continue
                    _,w,cd,cost,gen=DATA[skill];bonus=1.
                    if skill=="Crosscut" and (t-last_hit>16 or last_hit==used_cross):continue
                    if spec=="Breaker":
                        if skill=="Slash" and level>=20 and talents[0]==0:gen+=3
                        if skill=="Hammerfall":
                            if level>=35 and talents[1]==0:bonus*=1.2;cost+=6
                            if level>=55 and talents[2]==0:cost-=5
                        if skill=="Broad Sweep" and level>=55 and talents[2]==1:cd-=2
                        if skill=="Crushing Arc" and level>=70 and talents[3]==1:cost-=5
                    if spec=="Skirmisher":
                        if skill=="Twin Cut":
                            if level>=20 and talents[0]==0:gen+=3
                            if level>=35 and talents[1]==0:bonus*=1.15;gen-=3
                        if skill=="Running Edge" and level>=35 and talents[1]==1:cost-=5
                        if skill=="Crosscut" and level>=55:
                            if talents[2]==0:bonus*=1.15
                            else:cd-=2
                    if spec=="Breaker" and skill in ("Hammerfall","Splintering Blow","Crushing Arc","Earthsplitter"):cost=max(1,cost-breaker_reduction)
                    if not use(skill,cost,cd):continue
                    dmg=amount(level,skill,weapon,ap)*bonus
                    if skill=="Slash" and rank(level,"Slash")==0:dmg*=early
                    if spec=="Skirmisher" and skill=="Twin Cut":dmg*=tempo
                    if skill=="Crosscut":used_cross=last_hit
                    landed=False
                    if skill=="Steel Tempest":pending.extend((t+2*i,target,dmg/4) for i in range(1,5))
                    elif skill in ("Broad Sweep","Crushing Arc"):
                        arc=150 if skill=="Crushing Arc" else 120+(30 if spec=="Breaker" and level>=35 and talents[1]==1 else 0)
                        selected=cleave_targets(live,target,arc,4 if skill=="Crushing Arc" else 3)
                        for e in selected:
                            secondary=.65*(1.15 if skill=="Broad Sweep" and spec=="Breaker" and level>=20 and talents[0]==1 else 1)
                            landed=hit(e,"tank",dmg*(1 if e is target else secondary)) or landed
                        aoe+=len(selected)
                    elif skill=="Twin Cut":
                        landed=hit(target,"tank",dmg*.65)
                        landed=hit(target,"tank",dmg*.35) or landed
                    else:
                        landed=hit(target,"tank",dmg,F(2) if skill=="Shield Drive" else F(1),F(115,100) if skill=="Shield Drive" and level>=20 and talents[0]==1 else F(1))
                        if skill=="Earthsplitter" and landed:target.stagger_until=t+4
                    if landed:gain(gen)
                    break
        live=[e for e in enemies if e.hp>0]
        if not live:break
        # Scripted companions generate real event loss/restore in same encounter.
        if group and t>=12 and t%4==0:
            for actor,dps in (("ranged",1.05),("melee",1.1)):
                live=[e for e in enemies if e.hp>0]
                if live and health[actor]>0:hit(live[0] if actor=="ranged" else live[-1],actor,raw*dps*(2 if profile=="group_burst" and 32<=t<52 else 1))
        live=[e for e in enemies if e.hp>0]
        if not live:break
        if group and health["healer"]>0 and t%4==0:
            healed=max((a for a in actors if health[a]>0),key=lambda a:(maximum[a]-health[a],a))
            restore=min(maximum[healed]-health[healed],round(raw*.65));health[healed]+=restore;healing+=restore
            heal_threat([e.table for e in live],"healer",healed,restore)
        for e in live:
            victim=e.table.select(t/4)
            if victim!=last_victim[id(e)]:switches+=1;last_victim[id(e)]=victim
            if victim=="tank":tank_ticks+=1
            elif victim:other_ticks+=1
            if e.cast_end and t>=e.cast_end:
                injure(e,victim,incoming*3,"magic");casts+=1;e.cast_end=0
            if t>=e.next_swing and t>=e.stagger_until:
                injure(e,victim,incoming*2,"physical");e.next_swing=t+8
    assert 0<=mom<=100 and gained-spent==mom
    assert raw_in==0 or .2-1e-9<=resolved_in/raw_in<=1+1e-9
    result="kill" if all(e.hp<=0 for e in enemies) else "death" if health["tank"]<=0 else "timeout"
    total=tank_ticks+other_ticks
    return dict(level=level,spec=spec,allocation=alloc,profile=profile,talents="".join(map(str,talents)),seed=seed,result=result,
                seconds=t/4,ratio=round(t/4/ttk,3),hp_lost_pct=round(100*(hpmax-health["tank"])/hpmax,2),
                tank_pct=round(100*tank_ticks/total,2) if total else 0,prevented_pct=round(100*(1-resolved_in/raw_in),2) if raw_in else 0,
                interrupted=interrupted,casts=casts,blocks=blocks,aoe=aoe,misses=misses,crits=crits,switches=switches,damage=player_damage,
                healing=healing,gained=gained,spent=spent,momentum=mom,uses=";".join(f"{k}:{v}" for k,v in sorted(uses.items())))

def scenarios():
    for level in range(1,81):
        for spec,alloc,profile in itertools.product(("Core",) if level<10 else ("Bastion","Breaker","Skirmisher"),ALLOCATIONS,("solo","caster","pack","approach")):
            yield simulate(level,spec,alloc,profile)
        if level>=10:
            for alloc,profile in itertools.product(ALLOCATIONS,("group","group_burst")):yield simulate(level,"Bastion",alloc,profile)
    for spec,alloc,talents in itertools.product(("Bastion","Breaker","Skirmisher"),ALLOCATIONS,itertools.product((0,1),repeat=4)):
        for profile in ("solo","pack","group_burst") if spec=="Bastion" else ("solo","pack"):
            yield simulate(80,spec,alloc,profile,talents)
    for level,spec,alloc,seed in itertools.product((1,10,20,40,60,80),("Bastion","Breaker","Skirmisher"),ALLOCATIONS,range(5)):
        if level<10 and spec!="Bastion":continue
        yield simulate(level,"Core" if level<10 else spec,alloc,"caster",seed=seed)

class Tests(unittest.TestCase):
    def test_replay(self):self.assertEqual(simulate(80,"Bastion","mixed","group_burst",seed=4),simulate(80,"Bastion","mixed","group_burst",seed=4))
    def test_rank(self):self.assertEqual(rank(27,"Slash"),1)
    def test_group(self):
        r=simulate(80,"Bastion","mixed","group_burst")
        self.assertGreater(r["healing"],0);self.assertTrue(any(simulate(l,"Bastion","mixed","group")["aoe"]>0 for l in (20,40,60,80)))
    def test_seed(self):
        r=simulate(80,"Breaker","mixed","caster",seed=2);self.assertGreater(r["misses"]+r["crits"],0)
    def test_resources(self):
        used=set()
        for r in scenarios():
            self.assertEqual(r["gained"]-r["spent"],r["momentum"])
            used.update(x.split(":")[0] for x in r["uses"].split(";") if x)
        print("covered",len(used),sorted(used))
        self.assertEqual(len(used),25)
def main():
    p=argparse.ArgumentParser();p.add_argument("--csv",default="integrated-results.csv");a=p.parse_args()
    rows=list(scenarios())
    with open(a.csv,"w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    print("cases",len(rows),"kills",sum(r["result"]=="kill" for r in rows))
    for profile in sorted(set(r["profile"] for r in rows)):
        sub=[r for r in rows if r["profile"]==profile];print(profile,len(sub),sum(r["result"]=="kill" for r in sub))
    for spec in ("Core","Bastion","Breaker","Skirmisher"):
        sub=[r for r in rows if r["spec"]==spec and r["profile"]=="solo" and r["allocation"]=="mixed" and r["talents"]=="0000"]
        print(spec,"median ratio",statistics.median(r["ratio"] for r in sub))
    for spec in ("Bastion","Breaker","Skirmisher"):
        for profile in ("solo","pack","group_burst") if spec=="Bastion" else ("solo","pack"):
            r=simulate(80,spec,"mixed",profile);print(spec,profile,r["result"],r["seconds"],r["hp_lost_pct"],r["tank_pct"],r["uses"])
if __name__=="__main__":
    main()
