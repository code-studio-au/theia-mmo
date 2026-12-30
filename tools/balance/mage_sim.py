"""Standalone caster balance slice. Not engine authority; see Mage design draft."""
import argparse,csv,itertools,math,statistics,unittest
from dataclasses import dataclass
from warrior_sim import targets,ALLOCATIONS

# gates, total budget seconds, cost fraction at rank gate, cast, cd
DATA={
"Arc Spark":([1,12,28,48,68],1.5,.06,1.5,0),
"Kindle":([2,14,30,50,70],3.6,.12,0,0),
"Rime Thread":([3,16,32,52,72],.8,.06,0,6),
"Pattern Shield":([4,18,34,54,74],0,.13,0,24),
"Disrupt Pattern":([6],0,.03,0,15),
"Conflux Bolt":([8,24,40,60,78],2.75,.13,2.5,0),
"Quiet Study":([20],0,0,4,60),
"Prism Burst":([16,32,52,72],1.45,.15,1.5,10),
"Cinder Lance":([10,26,46,66],2.35,.12,2,6),
"Burning Lattice":([40,60,76],.7,.10,0,10),
"Crown of Embers":([80],4.2,.24,2.5,45),
"Rime Lance":([10,26,46,66],1.75,.10,1.5,5),
"Frost Lattice":([40,60,76],1.4,.13,1,15),
"Glacial Ward":([60,76],0,.18,0,45),
"Fracture Script":([10,26,46,66],1.8,.10,1.5,5),
"Mirrored Thread":([25,45,65],0,.12,1,25),
"Resonant Bolt":([40,60,76],2,.13,2,8),
"Perfect Equation":([80],4.4,.24,2.5,45),
}
PATHS=("Emberwright","Frostbinder","Arcanist")
def roundhalf(v):return math.floor(v+.5)
def maxmana(l):return 100+12*(l-1)
def rank(l,a):return sum(l>=g for g in DATA[a][0])-1
def gate(l,a):return DATA[a][0][rank(l,a)]
def base(l,a,sp): 
    w=DATA[a][1]
    return roundhalf(.60*targets(gate(l,a))[3]*w)+.50*w*sp
def cost(l,a):return roundhalf(maxmana(gate(l,a))*DATA[a][2])
@dataclass
class Burn:
    next_tick:int
    remaining:int
    amount:float
    def consume(self):
        raw=.85*self.remaining*self.amount
        self.remaining=0
        return raw

def simulate(l,path,alloc,profile="melee",talents=(0,0,0,0),pulls=1, tuning=None, gear=None, stress=None,solo_policy=False):
    tuning=tuning or {}
    refhp,ehp,ttk,raw=targets(l);pool=2*(l-1)
    # Reference mixed: half elective Intellect, quarter each Stamina/Spirit.
    intel=pool if alloc=="intellect" else pool/2 if alloc=="mixed" else 0
    sta=pool if alloc=="stamina" else pool/4 if alloc=="mixed" else 0
    spirit=pool if alloc=="spirit" else pool/4 if alloc=="mixed" else 0
    hpmax=max(1,refhp+5*(sta-pool/4));hp=hpmax
    mmax=max(1,maxmana(l)+4*(intel-pool/2));mana=mmax
    sp=max(0,.8*raw+.35*(intel-pool/2))
    regen=max(.005,min(.03,tuning.get("regen",.01)+.00004*(spirit-pool/4)))
    if gear is not None:
        assert gear.level==l and (path=="Core" or gear.path==path)
        hpmax=hp=max(1,refhp+gear.health_bonus)
        mmax=mana=max(1,maxmana(l)+gear.mana_bonus)
        sp=gear.spell_power
        regen=max(.005,min(.03,tuning.get("regen",.01)+gear.regen_delta))
    incoming=stress.pressure if stress else .25*refhp/ttk/.7
    if stress:pulls=stress.pulls
    spent=restored=0.;overcap=0.;mana_min=mana
    ticks=interrupts=casts=oom=consumed=0
    uses={};ready={};gcd=0;globaltime=0;alltime=0.;killtimes=[];lowest_hp=hp
    shield=0.;shield_until=0
    for pull in range(pulls):
        hp0=hp;enemy=float(stress.enemy_hp if stress else ehp);distance=20. if profile=="melee" else 12.
        background=[float(stress.enemy_hp)]*(stress.count-1) if stress else []
        remaining=1+len(background)
        others_distance=distance
        slow_until=root_until=0;slow=0.
        if not stress:shield=0.;shield_until=0
        burn=None;pattern=0;resonant=0;cinders=[]
        casting=None;finish=0;enemy_cast=0;enemy_lock=0;enemy_next=globaltime+12;enemy_swing=globaltime+8
        result="timeout"
        def gain(value):
            nonlocal mana,restored,overcap
            a=min(mmax-mana,value);mana+=a;restored+=a;overcap+=value-a
        def dmg(rawhit,ability,periodic=False):
            nonlocal enemy,root_until
            if stress:
                from typed_resistance import CATALOGUE_COMPONENTS
                school=CATALOGUE_COMPONENTS["Mage",ability]
                if not periodic:rawhit=stress.attack(school,rawhit).amount
                if rawhit<=0:return False
                enemy-=stress.outgoing(school,rawhit)
            else:enemy-=max(0,rawhit)*.8
            if rawhit>0 and t<root_until:root_until=t
            return rawhit>0
        def finished():
            nonlocal enemy,remaining,burn,casting,pattern,resonant,root_until,slow_until,distance,cinders
            if enemy>0:return False
            remaining-=1
            if remaining==0:return True
            # One selected target; other enemies approach and attack concurrently.
            # Target-specific DoT, root and pattern are not transferred.
            enemy=background.pop(0);distance=others_distance
            burn=None;casting=None;pattern=resonant=root_until=slow_until=0;cinders=[]
            return False
        def hurt(rawhit,school):
            nonlocal hp,shield,casting,finish,lowest_hp
            if stress:rawhit=stress.hostile_raw(school,rawhit)
            if rawhit<=0:return
            floor=rawhit*.2
            if stress:rawhit=stress.incoming(school,rawhit,.10)
            else:rawhit*=.9 if school=="physical" else 1
            # 20% ordinary positive floor from pre-prevention raw (before armour).
            absorb=min(shield,max(0,rawhit-floor)) if t<shield_until else 0
            shield-=absorb;hp=max(0,hp-(rawhit-absorb));lowest_hp=min(lowest_hp,hp)
            # Quiet Study interrupt policy; ordinary spells not cancelled by generic damage.
            if casting and casting[0]=="Quiet Study":casting=None;finish=0
        def effect(a,value):
            nonlocal slow_until,slow,root_until,shield,shield_until,burn,pattern,resonant,cinders,enemy_cast,enemy_lock,interrupts,consumed,remaining,background
            if a=="Kindle":
                if stress and not stress.attack("fire",1,critical=False).landed:return
                count=6 if path=="Emberwright" and l>=20 and talents[0]==1 else 5
                per=value/5*(1.15 if path=="Emberwright" and l>=55 and talents[2]==1 else 1)
                burn=Burn(t+8,count,per)
            elif a=="Burning Lattice":
                if burn and burn.remaining:
                    rem=burn.consume();consumed+=1
                    direct=value*(1.15 if l>=55 and talents[2]==0 else 1)
                    if stress and (stress.enemy_level!=l or stress.name=="level_same"):dmg(direct,a);dmg(rem,a,periodic=True)
                    else:dmg(direct+rem,a)
            elif a=="Prism Burst":
                dmg(value,a)
                # Existing area fixture: up to three clustered targets,
                # 70% secondary damage. Each has its own remaining health.
                if stress and abs(distance-others_distance)<=5:
                    background=[h-stress.outgoing("arcane",stress.attack("arcane",value*.7).amount) if i<2 else h for i,h in enumerate(background)]
                    background=[h for h in background if h>0]
                    remaining=1+len(background)
            elif a=="Rime Thread":
                if not dmg(value,a):return
                slow=[.25,.27,.29,.31,.33][rank(l,a)];slow_until=t+4*(6 if path=="Frostbinder" and l>=70 and talents[3]==1 else 4)
            elif a=="Pattern Shield":
                shield=targets(gate(l,a))[0]*[.12,.13,.14,.15,.16][rank(l,a)]*(1.15 if path=="Frostbinder" and l>=20 and talents[0]==1 else 1);shield_until=t+32
            elif a=="Glacial Ward":
                shield=max(shield if t<shield_until else 0,targets(gate(l,a))[0]*[.22,.25][rank(l,a)]*(1.2 if l>=70 and talents[3]==0 else 1));shield_until=t+32
            elif a=="Disrupt Pattern":
                if enemy_cast>t:enemy_cast=0;enemy_lock=t+12;interrupts+=1
            elif a=="Frost Lattice":
                if not dmg(value*(1.15 if l>=55 and talents[2]==0 else 1),a):return
                root_until=t+round(4*[2,2.5,3][rank(l,a)])
            elif a=="Mirrored Thread":
                root_until=t+round(4*([3,3.5,4][rank(l,a)]+(1 if l>=35 and talents[1]==1 else 0)))
            elif a=="Cinder Lance":
                if not dmg(value*(1.15 if l>=20 and talents[0]==0 else 1),a):return
                cinders=[i for i in cinders if t-i<=80]+[t]
            elif a=="Crown of Embers":dmg(value,a);cinders=[]
            elif a=="Fracture Script":dmg(value*(1.15 if l>=20 and talents[0]==0 else 1),a);pattern=t+32
            elif a=="Resonant Bolt":
                if dmg(value*(1+(.30 if l>=55 and talents[2]==0 else .25) if t<pattern else 1),a):pattern=0;resonant=t+60
            elif a=="Perfect Equation":dmg(value,a);pattern=resonant=0
            elif a=="Rime Lance":dmg(value*((1+.20*(1.15 if l>=20 and talents[0]==0 else 1)) if t<slow_until else 1),a)
            else:dmg(value,a)
        for elapsed in range(1,481):
            t=globaltime+elapsed
            if hp<=0:result="death";break
            gain(regen*mmax/4)
            if burn and burn.remaining and t>=burn.next_tick:
                dmg(burn.amount,"Kindle",periodic=True);burn.remaining-=1;burn.next_tick+=8;ticks+=1
            if finished():result="kill";break
            if casting:
                a,value=casting
                if a=="Quiet Study" and (finish-t)%4==0 and t<=finish:gain(.05*mmax)
                if t>=finish:
                    if a!="Quiet Study":effect(a,value)
                    casts+=1;casting=None
            if finished():result="kill";break
            if profile=="caster":
                if not enemy_cast and t>=enemy_next and t>=enemy_lock:enemy_cast=t+8;enemy_next=t+32
            elif t>=root_until:distance=max(2.,distance-(1-slow if t<slow_until else 1))
            if stress:others_distance=max(2.,others_distance-1)
            if casting is None and t>=gcd:
                rotation=[]
                if profile=="caster" and enemy_cast>t:rotation.append("Disrupt Pattern")
                if l>=4 and (distance<=3 or enemy_cast) and hp/hpmax<(.65 if solo_policy and mana/mmax<.45 else .85) and (shield<=0 or t>=shield_until):rotation+=["Glacial Ward","Pattern Shield"] if path=="Frostbinder" else ["Pattern Shield"]
                if mana/mmax<(.45 if solo_policy else .3) and (distance>3 or t<root_until) and not enemy_cast and (not solo_policy or remaining==1):rotation.append("Quiet Study")
                if stress and remaining>1 and distance<=20 and abs(distance-others_distance)<=5 and (not solo_policy or mana/mmax>.40):rotation.append("Prism Burst")
                # Avoid spending on a long periodic effect when an endurance/pack
                # target is nearly dead. Preserve single-pull outcome controls.
                pressured_solo=solo_policy and stress and (stress.pulls>1 or stress.count>1)
                if (not burn or not burn.remaining) and (not pressured_solo or enemy>base(l,"Arc Spark",sp)*.8*1.5):rotation.append("Kindle")
                if solo_policy and mana/mmax<(.60 if pressured_solo and l>=48 and remaining==1 else .45):rotation.append("Arc Spark")
                if profile=="melee" and distance>3 and t>=slow_until:rotation.append("Rime Thread")
                if path=="Emberwright":
                    if len([i for i in cinders if t-i<=80])>=2:rotation.append("Crown of Embers")
                    if burn and burn.remaining>=2:rotation.append("Burning Lattice")
                    rotation.append("Cinder Lance")
                elif path=="Frostbinder":
                    if profile=="melee" and distance>3 and t>=root_until:rotation.append("Frost Lattice")
                    if t<slow_until:rotation.append("Rime Lance")
                elif path=="Arcanist":
                    if t<pattern and t<resonant:rotation.append("Perfect Equation")
                    if t<pattern:rotation.append("Resonant Bolt")
                    if profile=="melee" and distance>3 and hp/hpmax<.8:rotation.append("Mirrored Thread")
                    rotation.append("Fracture Script")
                rotation+=["Arc Spark","Conflux Bolt"] if mana/mmax<tuning.get("filler_threshold",0) else ["Conflux Bolt","Arc Spark"]
                affordable=False
                for a in rotation:
                    if l<DATA[a][0][0] or t<ready.get(a,0):continue
                    _,w,_,cast,cd=DATA[a];c=cost(l,a)
                    if path=="Emberwright":
                        if a=="Cinder Lance" and l>=20 and talents[0]==0:c=roundhalf(c*1.1)
                        if a=="Arc Spark" and l>=35 and talents[1]==1:c=max(1,roundhalf(c*.85))
                        if a=="Burning Lattice" and l>=55 and talents[2]==0:cd+=3
                    if path=="Frostbinder":
                        if a=="Rime Thread" and l>=35 and talents[1]==0:c=max(1,roundhalf(c*.85))
                        if a=="Frost Lattice" and l>=55 and talents[2]==1:cd-=3
                        if a=="Glacial Ward" and l>=70 and talents[3]==0:cd+=5
                    if path=="Arcanist":
                        if a=="Disrupt Pattern" and l>=20 and talents[0]==1:cd-=3
                        if a=="Conflux Bolt" and l>=35 and talents[1]==0:c=max(1,roundhalf(c*.85))
                        if a=="Mirrored Thread" and l>=35 and talents[1]==1:cd+=4
                        if a=="Fracture Script" and l>=70 and talents[3]==1:cd-=1
                    c=roundhalf(c*tuning.get("cost_factor",1))
                    if a=="Arc Spark":
                        # Late-rank repeatable filler; group calibration already has its own .75 factor.
                        c=roundhalf(c*(.75 if solo_policy and gate(l,a)>=48 else 1)*tuning.get("filler_cost_factor",1))
                    if mana<c:continue
                    affordable=True;mana-=c;spent+=c;mana_min=min(mana_min,mana);ready[a]=t+round(cd*4);gcd=t+6
                    uses[a]=uses.get(a,0)+1
                    value=base(l,a,sp)*tuning.get("damage",{}).get(path,1)
                    if cast:casting=(a,value);finish=t+round(cast*4)
                    else:effect(a,value);casts+=1
                    break
                if not affordable:oom+=1
            if finished():result="kill";break
            if enemy_cast and t>=enemy_cast:enemy_cast=0;hurt(incoming*3,"magic")
            if stress and t>=enemy_swing:
                attackers=(int(distance<=3 and t>=root_until)+(remaining-1)*int(others_distance<=3))
                for _ in range(attackers):
                    for school,share in stress.incoming_parts:
                        if hp>0:hurt(incoming*2*share,school)
                if attackers:enemy_swing=t+8
            elif not stress and profile=="melee" and distance<=3 and t>=enemy_swing and t>=root_until:
                hurt(incoming*2,"physical");enemy_swing=t+8
        globaltime+=elapsed;alltime+=elapsed/4
        if result!="kill":break
        killtimes.append(elapsed/4)
        if pull<pulls-1: # explicit out-of-combat ten-second recovery fixture
            if stress:
                hp=min(hpmax,hp+hpmax*.025*stress.rest)
                # Use an actual four-second Quiet Study during a sufficiently long rest.
                # Same 5% per second, 60s cooldown and GCD as the combat channel.
                if solo_policy and l>=20 and mana/mmax<.70:
                    start=max(globaltime,ready.get("Quiet Study",0),gcd)
                    if start+16<=globaltime+stress.rest*4:
                        ready["Quiet Study"]=start+240;gcd=start+6;uses["Quiet Study"]=uses.get("Quiet Study",0)+1
                        gain(.20*mmax)
                gain(regen*mmax*stress.rest);globaltime+=stress.rest*4
            else:hp=min(hpmax,hp+hpmax*.25);gain(.4*mmax);globaltime+=40
    assert 0<=mana<=mmax+1e-6 and abs(mmax-mana-spent+restored)<1e-5
    return dict(level=l,path=path,allocation=alloc,profile=profile,talents="".join(map(str,talents)),pulls=pulls,kills=len(killtimes),result=result,
                time=round(alltime,2),first_ttk=killtimes[0] if killtimes else 0,ratio=round(killtimes[0]/ttk,3) if killtimes else None,
                hp_end_pct=round(hp/hpmax*100,2),mana_end_pct=round(mana/mmax*100,2),mana_min_pct=round(mana_min/mmax*100,2),hp_min_pct=round(lowest_hp/hpmax*100,2),
                oom_steps=oom,ticks=ticks,consumed=consumed,casts=casts,interrupts=interrupts,uses=";".join(f"{k}:{v}" for k,v in sorted(uses.items())))

def scenarios():
    for l in range(1,81):
        for p,a,profile in itertools.product(("Core",) if l<10 else PATHS,ALLOCATIONS,("melee","caster")):
            yield simulate(l,p,a,profile)
    for p,a,ts in itertools.product(PATHS,ALLOCATIONS,itertools.product((0,1),repeat=4)):
        yield simulate(80,p,a,"melee",ts,pulls=3)

class Tests(unittest.TestCase):
    def test_rank(self):self.assertEqual(cost(12,"Arc Spark"),cost(27,"Arc Spark"))
    def test_burn_consumption(self):
        b=Burn(8,3,10);self.assertEqual(b.consume(),25.5);self.assertEqual(b.consume(),0)
    def test_replay(self):self.assertEqual(simulate(80,"Emberwright","mixed"),simulate(80,"Emberwright","mixed"))
    def test_resources(self):
        for r in scenarios():self.assertTrue(0<=r["mana_end_pct"]<=100)
    def test_cast_delay(self):self.assertGreaterEqual(simulate(1,"Core","mixed")["first_ttk"],1.5)
def main():
    p=argparse.ArgumentParser();p.add_argument("--csv",default="mage-results.csv");a=p.parse_args()
    rows=list(scenarios())
    with open(a.csv,"w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    print("cases",len(rows),"complete",sum(r["kills"]==r["pulls"] for r in rows))
    for p in ("Core",)+PATHS:
        sub=[r for r in rows if r["pulls"]==1 and r["path"]==p and r["allocation"]=="mixed" and r["profile"]=="melee" and r["ratio"] is not None]
        print(p,"mixed median ratio",round(statistics.median(r["ratio"] for r in sub),3))
    for p in PATHS:
        print(p,simulate(80,p,"mixed"),"repeated",simulate(80,p,"mixed",pulls=3))
    print("repeat",sum(r["kills"]==3 for r in rows if r["pulls"]==3),sum(r["pulls"]==3 for r in rows))
    print("used",sorted(set(x.split(":")[0] for r in rows for x in r["uses"].split(";") if x)))
if __name__=="__main__":main()
