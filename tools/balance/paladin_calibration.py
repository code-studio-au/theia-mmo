"""Paladin solo and matched boss substitution fixtures."""
import itertools,statistics,unittest
from fractions import Fraction as F
from paladin_sim import Paladin,PATHS
from raid_encounter import Mob,simulate as raid
from mage_sim import targets
from threat_sim import Table,damage_threat,heal_threat
from consumables import Consumables

def solo(level,path,count=1,mode="none",seed=0,talents=None):
    p=Paladin(level,path,seed=seed,talents=talents)
    hp,ehp,ttk,raw=targets(level);health={"paladin":float(hp)};maximum=health.copy()
    mobs=[Mob(i,float(ehp),12.+i*.5,Table({"paladin":F(0)},"paladin",eligible={"paladin"},melee={"paladin"}),float(ehp),"paladin") for i in range(count)]
    supplies=Consumables(level,health,mode,potion_stock=12,mana_users=set(health))
    def live():return [e for e in mobs if e.hp>1e-8]
    damage=0.
    for t in range(1,721):
        if not live() or health["paladin"]<=0:break
        def hit(e,n,m):
            nonlocal damage
            if e.hp<=0:return 0.
            n=min(e.hp,n*.8*(1+supplies.output_bonus("paladin",t)))
            e.hp-=n;damage+=n;damage_threat(e.table,"paladin",F(str(n)),F(1),m)
            return n
        h,m=supplies.potion(t,"paladin",health["paladin"],hp,p.mana,p.maximum)
        health["paladin"]+=h;p.gain(m)
        if h:heal_threat([e.table for e in live()],"paladin","paladin",F(str(h)))
        p.hp=health["paladin"];p.consumable_heal_bonus=supplies.output_bonus("paladin",t)
        p.tick(t,health,maximum,[e.table for e in live()],live(),hit)
        for e in live():
            if t>=e.next_hit:
                raw_dmg=.25*hp/ttk/.7*2
                n=.7*raw_dmg
                health["paladin"]=max(0,health["paladin"]-n+p.absorb(t,"paladin",n,.2*raw_dmg))
                e.next_hit=t+8
        p.hp=health["paladin"]
    p.check()
    return dict(level=level,path=path,count=count,mode=mode,clear=not live(),time=t/4,hp=round(100*health["paladin"]/hp,2),mana=round(100*p.mana/p.maximum,2),conviction=p.conviction,damage=round(damage,2),healing=round(p.healing,2),absorbed=round(p.absorbed,2),uses=dict(p.uses))

def main():
    for path,count,mode in itertools.product(PATHS,(1,3),("none","full")):
        rows=[solo(l,path,count,mode) for l in range(1,81)]
        print("solo",path,count,mode,"clears",sum(r["clear"] for r in rows),len(rows),"median time",statistics.median(r["time"] for r in rows),"L80",rows[-1],flush=True)
    for path in PATHS:
        rows=[solo(80,path,3,"full",talents=t) for t in itertools.product((0,1),repeat=4)]
        print("talent sweep",path,sum(r["clear"] for r in rows),len(rows),flush=True)
    for size,scale,mode in itertools.product((5,10),(1,1.25),("none","full")):
        for path in (None,*PATHS):
            rows=[raid(l,size,scale,mode,True,seed,mechanics="role",paladin_role=path) for l,seed in itertools.product((20,40,80),range(2))]
            print("group",size,scale,mode,path,sum(r["cleared"] for r in rows),len(rows),"clean",sum(r["clean_clear"] for r in rows),"deaths",sum(r["deaths"] for r in rows),flush=True)
    for size,path in itertools.product((5,10),(None,*PATHS)):
        r=raid(80,size,1,"full",True,mechanics="role",paladin_role=path)
        print("matched L80",size,path,"time",r["time"],"deaths",r["deaths"],"damage",r["actor_damage"],"heal",r["healing"],"pal heal",r["paladin_healing"],"pal absorb",r["paladin_absorbed"],"mana",r["paladin_mana"],flush=True)

class Tests(unittest.TestCase):
    def test_solo_replay(self):
        r=solo(80,"Dawnsworn")
        self.assertTrue(r["clear"]);self.assertEqual(r,solo(80,"Dawnsworn"))
    def test_group_substitutions(self):
        for path in PATHS:
            r=raid(80,5,1,"full",True,mechanics="role",paladin_role=path)
            self.assertGreater(r["paladin_damage"],0)
            self.assertLessEqual(r["paladin_conviction"],5)
            if path=="Lightwarden":self.assertGreater(r["paladin_healing"],0)

if __name__=="__main__":main()
