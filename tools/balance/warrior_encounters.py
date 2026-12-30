"""Integrate Bastion area-threat rotations with finite HP; isolated calibration."""
import argparse,csv,itertools,math,unittest
from fractions import Fraction as F
from dataclasses import dataclass
from warrior_sim import targets, rank_base
from threat_sim import Table, damage_threat, heal_threat

@dataclass
class Mob:
    hp:int
    angle:int
    table:Table

def arc_targets(mobs,primary,arc=120,cap=3):
    def angle(m): return abs((m.angle-primary.angle+180)%360-180)
    return sorted((m for m in mobs if m.hp>0 and angle(m)<=arc/2),
                  key=lambda m:(angle(m),m.angle))[:cap]

def sweep_base(level):
    gate=max(x for x in (8,24,40,60,78) if x<=level)
    return math.floor(.45*targets(gate)[3]*1.15+.5)

def simulate(level,count,role,burst,spread,adaptive,area=True):
    hp,e_hp,ttk,raw=targets(level)
    weapon=.30*raw;ap=.15*raw*14
    actors={"tank","melee","ranged","healer"}
    angles={1:[0],3:[-40,0,40],5:[-80,-40,0,40,80]}[count]
    mobs=[Mob(e_hp,a,Table({"tank":F(0)},"tank",eligible=set(actors),melee={"tank","melee"})) for a in angles]
    hpmax={a:hp for a in actors};health=hpmax.copy()
    mom=0;spent=0;gained=0;wasted=0;ready={};gcd=0;auto=8
    tank_ticks=0;other_ticks=0;healer_ticks=0;switches=0
    uses={};direct_damage=0;aoe_hits=0;healing=0
    role=F(str(role));previous={id(m):"tank" for m in mobs}
    def gain(n):
        nonlocal mom,gained,wasted
        g=min(n,100-mom);mom+=g;gained+=g;wasted+=n-g
    def hit(m,actor,amount,ability=F(1),talent=F(1)):
        nonlocal direct_damage
        if m.hp<=0 or health[actor]<=0:return
        loss=min(m.hp,max(0,round(amount*.8)));m.hp-=loss
        damage_threat(m.table,actor,loss,role if actor=="tank" else F(1),ability,talent)
        if actor=="tank":direct_damage+=loss
    def use(name,cost,cd):
        nonlocal gcd,mom,spent
        if mom<cost or t<gcd or t<ready.get(name,0):return False
        mom-=cost;spent+=cost;gcd=t+6;ready[name]=t+cd*4;uses[name]=uses.get(name,0)+1
        return True
    def priority(live):
        if not adaptive:return live[0]
        def risk(m):
            th=m.table.threat
            highest=max((v for a,v in th.items() if a!="tank"),default=F(0))
            return (m.table.victim!="tank",highest-th.get("tank",0),-m.hp)
        return max(live,key=risk)
    for t in range(1,481):
        live=[m for m in mobs if m.hp>0]
        if not live or health["tank"]<=0:break
        target=priority(live)
        if t>=auto:
            hit(target,"tank",(weapon+ap/14)*2);gain(6);auto+=8
        live=[m for m in mobs if m.hp>0]
        if not live:break
        target=priority(live)
        if t>=gcd:
            loose=[m for m in live if m.table.victim!="tank"]
            if loose and use("Challenge",0,15):
                # Scripted eligible enemies; use only when victim differs.
                priority(loose).table.taunt("tank",t/4)
            elif area and level>=60 and len(live)>=2 and use("Hold the Line",25,60):
                for m in arc_targets(live,target,360,3):
                    if m.table.victim is not None:m.table.add("tank",F(round(rank_base(level,"Shield Drive")+.9*(weapon+ap/14))))
            elif area and len(live)>=2 and use("Broad Sweep",25,8):
                selected=arc_targets(live,target)
                for m in selected:
                    hit(m,"tank",(sweep_base(level)+1.15*(weapon+ap/14))*(1 if m is target else .65))
                aoe_hits+=len(selected)
            elif use("Shield Drive",0,5):
                hit(target,"tank",rank_base(level,"Shield Drive")+.9*(weapon+ap/14),F(2),F(115,100) if level>=20 else F(1))
            elif use("Driving Cut",25,6):
                hit(target,"tank",rank_base(level,"Driving Cut")+1.75*(weapon+ap/14))
            elif use("Slash",0,4):
                hit(target,"tank",rank_base(level,"Slash")+(weapon+ap/14));gain(12)
        live=[m for m in mobs if m.hp>0]
        if not live:break
        if t>=12 and t%4==0:
            hit(live[0],"ranged",raw*1.05*(2 if burst and 32<=t<52 else 1))
            live=[m for m in mobs if m.hp>0]
            if live:hit(live[-1] if spread else live[0],"melee",raw*1.1*(2 if burst and 32<=t<52 else 1))
        live=[m for m in mobs if m.hp>0]
        if not live:break
        if health["healer"]>0 and t%4==0:
            healed=max((a for a in actors if health[a]>0),key=lambda a:(hpmax[a]-health[a],a))
            restore=min(hpmax[healed]-health[healed],round(raw*.65))
            health[healed]+=restore;healing+=restore
            heal_threat([m.table for m in live],"healer",healed,restore)
        for m in live:
            victim=m.table.select(t/4)
            if victim!=previous[id(m)]:switches+=1;previous[id(m)]=victim
            if victim=="tank":tank_ticks+=1
            elif victim is not None:other_ticks+=1
            if victim=="healer":healer_ticks+=1
            if victim is not None and t%8==0:
                effective=.25*hp/ttk*2*(1 if victim=="tank" else 1.25)
                health[victim]=max(0,health[victim]-round(effective))
                if health[victim]==0:
                    for mm in live:mm.table.remove(victim)
    assert 0<=mom<=100 and gained-spent==mom
    total=tank_ticks+other_ticks
    return dict(level=level,enemies=count,role=float(role),burst=burst,spread=spread,adaptive=adaptive,area=area,
                killed=sum(m.hp<=0 for m in mobs),tank_alive=health["tank"]>0,healer_alive=health["healer"]>0,
                seconds=t/4,tank_pct=round(100*tank_ticks/total,2) if total else 0,
                healer_seconds=healer_ticks/4,switches=switches,aoe_hits=aoe_hits,damage=direct_damage,
                restored=healing,momentum=mom,gained=gained,spent=spent,uses=";".join(f"{k}:{v}" for k,v in sorted(uses.items())))

class Tests(unittest.TestCase):
    def test_arc(self):
        mobs=[Mob(10,a,Table()) for a in (-80,-40,0,40,80)]
        self.assertEqual([m.angle for m in arc_targets(mobs,mobs[2])],[0,-40,40])
        mobs[1].hp=0;self.assertEqual(len(arc_targets(mobs,mobs[2])),2)
    def test_rank(self):self.assertEqual(sweep_base(24),sweep_base(39))
    def test_determinism(self):self.assertEqual(simulate(80,3,1.5,True,True,True),simulate(80,3,1.5,True,True,True))
    def test_coverage(self):
        r=simulate(80,5,1.5,True,True,True)
        self.assertGreater(r["aoe_hits"],0);self.assertIn("Hold the Line",r["uses"])
        self.assertEqual(r["gained"]-r["spent"],r["momentum"])

def main():
    p=argparse.ArgumentParser();p.add_argument("--csv",default="warrior-encounters.csv");a=p.parse_args()
    rows=[simulate(*x) for x in itertools.product((10,20,40,60,80),(1,3,5),(1.3,1.5,1.75),(False,True),(False,True),(False,True),(False,True))]
    with open(a.csv,"w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    print("cases",len(rows),"clears",sum(r["killed"]==r["enemies"] for r in rows),"tank deaths",sum(not r["tank_alive"] for r in rows))
    for c,r,adapt,area in itertools.product((1,3,5),(1.3,1.5,1.75),(False,True),(False,True)):
        if c==1 and (not adapt or not area):continue
        x=simulate(80,c,r,True,True,adapt,area)
        print(c,r,adapt,area,x["tank_pct"],x["killed"],x["seconds"],x["uses"])
if __name__=="__main__":main()
