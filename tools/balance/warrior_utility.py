"""Expanded Warrior solo/pack rotation fixture; no engine dependency."""
import argparse,csv,itertools,math,statistics,unittest
from dataclasses import dataclass
from warrior_sim import SKILLS,ROTATIONS,ALLOCATIONS,targets

DATA=SKILLS|{
 "Pommel Jolt":([2],.35,12,5,0),
 "Hewing Blow":([16,32,52,72],.70,15,20,0),
 "Broad Sweep":([8,24,40,60,78],1.15,8,25,0),
 "Expose the Seam":([40,60,76],0,24,15,0),
 "Crushing Arc":([60,76],1.65,12,30,0),
 "Measured Flurry":([60,76],0,35,20,0),
 "Press Forward":([20],0,25,0,0),
}
@dataclass
class Enemy:
    hp:float
    angle:int
    vuln_until:int=0
    vuln:float=0.
    expose_until:int=0
    expose:float=0.
    lockout:int=0
    cast_end:int=0
    next_cast:int=12
    stagger_until:int=0

def rank(level,skill):
    return sum(level>=g for g in DATA[skill][0])-1

def amount(level,skill,weapon,ap):
    gates,w,*_=DATA[skill]
    gate=gates[rank(level,skill)]
    return math.floor(.45*targets(gate)[3]*w+.5)+w*(weapon+ap/14)

def mitigation(enemy,t):
    # Reference A/K=.25 means 20% armor; exposure modifies rating only.
    a=.25*(1-enemy.expose if t<enemy.expose_until else 1)
    return 1/(1+a)

def damage(enemy,t,raw):
    return raw*mitigation(enemy,t)*(1+enemy.vuln if t<enemy.vuln_until else 1)

def cleave_targets(enemies,primary,arc,cap):
    def delta(e):return abs((e.angle-primary.angle+180)%360-180)
    return sorted((e for e in enemies if e.hp>0 and delta(e)<=arc/2),key=lambda e:(delta(e),e.angle))[:cap]

def simulate(level,spec,alloc,profile,talents=(0,0,0,0),expanded=True,gear=None,stress=None):
    refhp,ehp,ttk,raw=targets(level)
    pool=2*(level-1)
    strength=pool if alloc=="strength" else pool/2 if alloc=="mixed" else 0
    sta=pool if alloc=="stamina" else pool/2 if alloc=="mixed" else 0
    agi=pool if alloc=="agility" else 0
    hpmax=max(1,refhp+5*(sta-pool/2));hp=hpmax
    ap=max(0,.15*raw*14+strength-pool/2+.5*agi)
    weapon=.30*raw
    if gear is not None:
        assert gear.level==level and (spec=="Core" or gear.path==spec)
        hpmax=hp=max(1,refhp+gear.health_bonus)
        ap=gear.attack_power;weapon=gear.weapon_dps
    def spawn(start):
        angles=([-40,0,40][:stress.count] if stress else [-40,0,40] if profile=="pack" else [0])
        return [Enemy(stress.enemy_hp if stress else ehp,a,next_cast=start+12) for a in angles]
    enemies=spawn(0)
    distance=12.0 if profile=="approach" else 0.
    incoming=.25*refhp/ttk
    low=hp;clock=0;combat=0;kills=0;decayed=0
    mom=0;gained=0;spent=0;wasted=0;ready={};gcd=0;uses={}
    autos=0.;offautos=0.;last_hit=-999;used_cross=-999
    speed=gear.weapon_speed if gear is not None and spec!="Core" else 3. if spec=="Breaker" else 2.
    sprint=0;flurry=0;flurry_speed=0.;guard=0;guard_pct=0.
    interrupted=0;casts=0;aoe=0;total_damage=0.;pending=[]
    arrival=0 if distance==0 else None
    def gain(n):
        nonlocal mom,gained,wasted
        a=min(100-mom,n);mom+=a;gained+=a;wasted+=n-a
    def use(name,cost,cd):
        nonlocal mom,spent,gcd
        if t<gcd or t<ready.get(name,0) or mom<cost:return False
        mom-=cost;spent+=cost;ready[name]=t+round(cd*4);gcd=t+6
        uses[name]=uses.get(name,0)+1;return True
    def hit(e,raw):
        nonlocal total_damage,last_hit
        if e.hp<=0:return 0.
        if stress:
            raw=stress.attack("physical",raw).amount
            if raw<=0:return 0.
            landed=stress.outgoing("physical",raw*(1+e.vuln if t<e.vuln_until else 1),
                                   exposure=e.expose if t<e.expose_until else 0.)
        else:landed=damage(e,t,raw)
        loss=min(e.hp,landed);e.hp-=loss;total_damage+=loss;last_hit=t;return loss
    for pull in range(stress.pulls if stress else 1):
        if pull:enemies=spawn(clock)
        for t in range(clock+1,clock+481):
            live=[e for e in enemies if e.hp>0]
            if not live or hp<=0:break
            target=min(live,key=lambda e:(abs(e.angle),e.angle))
            # Movement and haste alter scheduler only, never normalized damage coefficient.
            if distance>3:
                duration=5+(2 if spec=="Skirmisher" and level>=20 and talents[0]==1 else 0)
                cd=25-(5 if spec=="Skirmisher" and level>=70 and talents[3]==1 else 0)
                if expanded and level>=20 and use("Press Forward",0,cd):sprint=t+duration*4
                distance=max(3.,distance-1.*(1.2 if t<sprint else 1))
                if distance==3:arrival=t/4
                continue
            cadence=1+flurry_speed if t<flurry else 1.
            autos+=.25*cadence
            if spec=="Skirmisher":offautos+=.25*cadence
            for e in live:
                if profile=="caster" and not e.cast_end and t>=e.next_cast and t>=e.lockout:
                    e.cast_end=t+8;e.next_cast=t+32
            for due,e,rawhit in pending[:]:
                if due==t:hit(e,rawhit);pending.remove((due,e,rawhit))
            live=[e for e in live if e.hp>0]
            if not live:break
            target=min(live,key=lambda e:(abs(e.angle),e.angle))
            if autos>=speed:
                if hit(target,(weapon+ap/14)*speed*(.65 if spec=="Skirmisher" else 1)):gain(6)
                autos-=speed
            if target.hp>0 and spec=="Skirmisher" and offautos>=2:
                if hit(target,(weapon+ap/14)*2*.35):gain(3)
                offautos-=2
            live=[e for e in live if e.hp>0]
            if not live:break
            target=min(live,key=lambda e:(abs(e.angle),e.angle))
            if t>=gcd and not pending:
                casting=[e for e in live if e.cast_end>t]
                if expanded and level>=2 and casting and use("Pommel Jolt",5,12):
                    e=casting[0];hit(e,amount(level,"Pommel Jolt",weapon,ap));e.cast_end=0;e.lockout=t+12;interrupted+=1
                elif level>=3 and hp/hpmax<.55 and use("Settling Guard",20,15):
                    guard=t+20;guard_pct=[.15,.17,.19,.21,.23][sum(level>=g for g in [3,16,32,52,72])-1]
                elif expanded and spec=="Breaker" and level>=40 and t>=target.expose_until and use("Expose the Seam",15,27 if level>=70 and talents[3]==0 else 24):
                    target.expose=[.10,.12,.14][rank(level,"Expose the Seam")];target.expose_until=t+4*(13 if level>=70 and talents[3]==0 else 10)
                elif expanded and level>=16 and t>=target.vuln_until and use("Hewing Blow",20,15):
                    if hit(target,amount(level,"Hewing Blow",weapon,ap)):target.vuln=[.04,.05,.06,.07][rank(level,"Hewing Blow")];target.vuln_until=t+32
                elif expanded and spec=="Skirmisher" and level>=60 and t>=flurry and use("Measured Flurry",20,40 if level>=70 and talents[3]==0 else 35):
                    flurry=t+4*(8 if level>=70 and talents[3]==0 else 6);flurry_speed=[.12,.15][rank(level,"Measured Flurry")]
                else:
                    rotation=ROTATIONS[spec][:]
                    if expanded and len(live)>1:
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
                        if not use(skill,cost,cd):continue
                        dmg=amount(level,skill,weapon,ap)*bonus
                        if skill=="Crosscut":used_cross=last_hit
                        landed=True
                        if skill=="Steel Tempest":pending.extend((t+2*i,target,dmg/4) for i in range(1,5))
                        elif skill in ("Broad Sweep","Crushing Arc"):
                            arc=150 if skill=="Crushing Arc" else 120+(30 if spec=="Breaker" and level>=35 and talents[1]==1 else 0)
                            selected=cleave_targets(live,target,arc,4 if skill=="Crushing Arc" else 3)
                            landed=False
                            for e in selected:
                                secondary=.65*(1.15 if skill=="Broad Sweep" and spec=="Breaker" and level>=20 and talents[0]==1 else 1)
                                landed=bool(hit(e,dmg*(1 if e is target else secondary))) or landed
                            aoe+=len(selected)
                        else:
                            landed=bool(hit(target,dmg))
                            if landed and skill=="Earthsplitter":target.stagger_until=t+4
                        if landed:gain(gen)
                        break
            for e in live:
                if e.hp<=0:continue
                if e.cast_end and t>=e.cast_end:
                    hp=max(0,hp-incoming*3/.7);casts+=1;e.cast_end=0
                if (t-clock)%8==0 and t>=e.stagger_until:
                    if stress:
                        for school,share in stress.incoming_parts:
                            if hp<=0:break
                            rawhit=stress.hostile_raw(school,stress.pressure*2*share)
                            if rawhit<=0:continue
                            landed=stress.incoming(school,rawhit,.30)
                            if school=="physical" and t<guard:landed=max(.2*rawhit,landed*(1-guard_pct))
                            hp=max(0,hp-landed)
                    else:hp=max(0,hp-incoming*2*(1-guard_pct if t<guard else 1))
                low=min(low,hp)
        combat+=t-clock;clock=t
        result="kill" if all(e.hp<=0 for e in enemies) else "death" if hp<=0 else "timeout"
        if result!="kill":break
        kills+=1
        if stress and pull<stress.pulls-1:
            pending.clear()
            hp=min(hpmax,hp+hpmax*.025*stress.rest)
            n=min(mom,5*stress.rest);mom-=n;decayed+=n
            clock+=stress.rest*4
    assert 0<=mom<=100 and gained-spent-decayed==mom
    result="kill" if all(e.hp<=0 for e in enemies) else "death" if hp<=0 else "timeout"
    return dict(level=level,spec=spec,allocation=alloc,profile=profile,talents="".join(map(str,talents)),expanded=expanded,
                result=result,seconds=combat/4,ratio=round(combat/4/ttk,3),kills=kills,hp_min_pct=round(100*low/hpmax,2),hp_end_pct=round(100*hp/hpmax,2),hp_lost_pct=round(100*(hpmax-hp)/hpmax,2),
                interrupted=interrupted,casts=casts,arrival=arrival,aoe_hits=aoe,damage=round(total_damage,2),
                gained=gained,spent=spent,momentum=mom,uses=";".join(f"{k}:{v}" for k,v in sorted(uses.items())))

def scenarios():
    for level in range(1,81):
        for spec,alloc,profile in itertools.product(("Core",) if level<10 else ("Bastion","Breaker","Skirmisher"),ALLOCATIONS,("solo","caster","pack","approach")):
            yield simulate(level,spec,alloc,profile)
    for spec,alloc,profile,talents in itertools.product(("Bastion","Breaker","Skirmisher"),ALLOCATIONS,("solo","caster","pack","approach"),itertools.product((0,1),repeat=4)):
        yield simulate(80,spec,alloc,profile,talents)

class Tests(unittest.TestCase):
    def test_expose_vulnerability_once(self):
        e=Enemy(100,0,vuln_until=10,vuln=.1,expose_until=10,expose=.2)
        self.assertAlmostEqual(damage(e,0,100),100/1.2*1.1)
        self.assertEqual(damage(e,10,100),80)
    def test_aoe_cap(self):
        mobs=[Enemy(100,a) for a in (-80,-30,0,30,80)]
        self.assertEqual(len(cleave_targets(mobs,mobs[2],120,3)),3)
    def test_movement(self):
        self.assertLess(simulate(80,"Skirmisher","mixed","approach")["arrival"],simulate(80,"Skirmisher","mixed","approach",expanded=False)["arrival"])
    def test_interrupt(self):
        self.assertGreater(simulate(20,"Bastion","mixed","caster")["interrupted"],0)
    def test_coverage(self):
        used=set()
        for row in scenarios():
            used.update(x.split(":")[0] for x in row["uses"].split(";") if x)
        self.assertTrue({"Pommel Jolt","Hewing Blow","Press Forward","Expose the Seam","Crushing Arc","Measured Flurry","Broad Sweep"}<=used,used)
    def test_replay(self):
        self.assertEqual(simulate(80,"Breaker","mixed","pack"),simulate(80,"Breaker","mixed","pack"))

def main():
    p=argparse.ArgumentParser();p.add_argument("--csv",default="utility-results.csv");a=p.parse_args()
    rows=list(scenarios())
    with open(a.csv,"w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    print("cases",len(rows),"kills",sum(r["result"]=="kill" for r in rows))
    for profile in ("solo","caster","pack","approach"):
        sub=[r for r in rows if r["profile"]==profile]
        print(profile,len(sub),"kills",sum(r["result"]=="kill" for r in sub),"interrupts",sum(r["interrupted"] for r in sub))
    for spec in ("Core","Bastion","Breaker","Skirmisher"):
        sub=[r for r in rows if r["spec"]==spec and r["profile"]=="solo" and r["allocation"]=="mixed" and r["talents"]=="0000"]
        print(spec,"solo median ratio",statistics.median(r["ratio"] for r in sub))
    for spec in ("Bastion","Breaker","Skirmisher"):
        for profile in ("solo","caster","pack","approach"):
            r=simulate(80,spec,"mixed",profile);b=simulate(80,spec,"mixed",profile,expanded=False)
            print(spec,profile,r["seconds"],r["result"],"subset",b["seconds"],b["result"],r["uses"])
if __name__=="__main__":
    main()
