"""Warlock solo, talent and matched group calibration."""
import itertools,statistics,unittest
from fractions import Fraction as F
from warlock_sim import Warlock,PATHS,COMMON,DATA,SELF,DOTS,Curse
from raid_encounter import simulate as raid
from rogue_calibration import enemy
from mage_sim import targets
from consumables import Consumables
from threat_sim import damage_threat,heal_threat

def solo(level,path,count=1,mode="none",seed=0,talents=None):
    p=Warlock(level,path,seed=seed,talents=talents)
    hp,ehp,ttk,raw=targets(level);health=float(hp)
    mobs=[enemy(i,ehp) for i in range(count)]
    supplies=Consumables(level,["warlock"],mode,potion_stock=3,mana_users={"warlock"})
    for e in mobs:
        e.table.remove("rogue");e.table.eligible.add("warlock");e.table.add("warlock",F(1));e.owner="warlock"
    def live():return [e for e in mobs if e.hp>1e-8]
    damage=0.
    def hit(e,n):
        nonlocal damage
        n=min(e.hp,n*.8*(1+supplies.output_bonus("warlock",t)))
        e.hp-=n;damage+=n;damage_threat(e.table,"warlock",F(str(n)),F(1));return n
    for t in range(1,721):
        if not live() or health<=0:break
        h,m=supplies.potion(t,"warlock",health,hp,p.mana,p.maximum);health+=h;p.gain(m)
        if h:heal_threat([e.table for e in live()],"warlock","warlock",F(str(h)))
        p.tick(t,health,hp,live(),hit)
        for e in live():
            if t>=e.next_hit and t>=p.controlled.get(e.id,0):
                n=.9*.25*hp/ttk/.7*2
                if count>1:p.minion_injure(t,.15*n)
                health=max(0,health-n+p.absorb(t,n));e.next_hit=t+8
    p.check();supplies.report()
    return dict(clear=not live(),time=t/4,hp=round(100*health/hp,2),mana=round(100*p.mana/p.maximum,2),charges=p.charges,damage=round(damage,2),minion_damage=round(p.summon_damage,2),absorbed=round(p.absorbed,2),uses=dict(p.uses))

def main():
    for path,count,mode in itertools.product(PATHS,(1,3),("none","full")):
        rows=[solo(l,path,count,mode) for l in range(1,81)]
        print("solo",path,count,mode,sum(r["clear"] for r in rows),len(rows),"median",statistics.median(r["time"] for r in rows),"L80",rows[-1],flush=True)
    for path in PATHS:
        rows=[solo(80,path,3,"full",talents=t) for t in itertools.product((0,1),repeat=4)]
        print("talents",path,sum(r["clear"] for r in rows),len(rows),flush=True)
    for size,scale,mode in itertools.product((5,10),(1,1.25),("none","full")):
        for path in (None,*PATHS):
            rows=[raid(l,size,scale,mode,True,s,mechanics="role",warlock_path=path) for l,s in itertools.product((20,40,80),range(2))]
            print("group",size,scale,mode,path,sum(r["cleared"] for r in rows),len(rows),"clean",sum(r["clean_clear"] for r in rows),"deaths",sum(r["deaths"] for r in rows),flush=True)
    for size,mode in itertools.product((5,10),("none","full")):
        for path in ("Mage",*PATHS,"Bonecaller","Plaguewright","Mortuary"):
            r=raid(80,size,1,mode,True,mechanics="role",warlock_path=path if path in PATHS else None,necro_path=path if path in ("Bonecaller","Plaguewright","Mortuary") else None)
            print("matched",size,mode,path,"DPS",round(r["actor_damage"]["mage0_0"]/r["time"],1),"minion",round((r["warlock_summon_damage"]+r["necro_summon_damage"])/r["time"],1),"mana",r["warlock_mana"] if path in PATHS else r["necro_mana"] if path!="Mage" else r["mage_mana"],"time",r["time"],"deaths",r["deaths"],flush=True)

class Tests(unittest.TestCase):
    def test_catalogue(self):
        seen=set()
        for path in PATHS:
            for a in COMMON|PATHS[path]:
                p=Warlock(80,path);p.gain_charge(1,5);e,e2=enemy(0),enemy(1);e.ward=5
                if a!="Bound Manifestation":p.pet_hp=50;p.pet_max=100;p.pet_until=100
                p.marks[e.id]=100
                if a in ("Withering Pattern","Quiet Decay","Final Inscription","Double Inscription"):
                    p.add_curse(0,e,"Lingering Brand",20)
                if a=="Quiet Bargain":p.spent=.5*p.maximum;p.mana-=p.spent
                def hit(e,n):
                    actual=min(e.hp,n);e.hp-=actual;return actual
                self.assertTrue(p.apply(1,a,None if a in SELF else e,[e,e2],hit),a)
                if a in DOTS:self.assertTrue(any(d.name==a for d in p.curses))
                if a=="Unravel":self.assertEqual(e.ward,0)
                if a=="Bound Manifestation":self.assertGreater(p.pet_hp,0)
                if a=="Reinforce Bond":self.assertGreater(p.pet_hp,50)
                if a=="Recall Bond":self.assertEqual(p.pet_hp,0)
                if a=="Grand Binding":self.assertGreater(p.empowered,1)
                if a=="Withering Pattern":self.assertTrue(p.curses[0].amplified)
                if a=="Quiet Decay":self.assertTrue(any(d.target is e2 for d in p.curses))
                if a=="Final Inscription":self.assertFalse(p.curses)
                if a in ("Quiet Bargain","Concentrated Ruin"):self.assertIsNotNone(p.pending)
                p.check();seen.add(a)
        self.assertEqual(seen,set(DATA))
    def test_brand_gain_and_cap(self):
        p=Warlock(80,"Hexwright");e=enemy(0,1e9);hit=lambda e,n:n
        self.assertTrue(p.apply(1,"Lingering Brand",e,[e],hit))
        self.assertEqual(p.charges,0)
        p.gcd=1000
        for t in range(2,50):p.tick(t,100,100,[e],hit)
        self.assertEqual(p.charges,2);self.assertEqual(p.earned,2)
        p.gain_charge(50,20);self.assertEqual(p.charges,5)
        p.tick(110,100,100,[e],hit);self.assertEqual(p.charges,4);p.check()
    def test_pet_lifecycle(self):
        p=Warlock(80,"Binder");e=enemy(0);hit=lambda e,n:n
        p.gain_charge(0,5);self.assertTrue(p.apply(0,"Bound Manifestation",None,[e],hit))
        self.assertFalse(p.apply(121,"Bound Manifestation",None,[e],hit))
        p.minion_injure(130,1e9);self.assertFalse(p.apply(131,"Bound Manifestation",None,[e],hit))
        self.assertTrue(p.apply(210,"Bound Manifestation",None,[e],hit));p.die();p.check()
    def test_binding_award_once(self):
        p=Warlock(80,"Binder");e=enemy(0,1e9);p.gain_charge(0,1)
        self.assertTrue(p.apply(0,"Bound Manifestation",None,[e],lambda e,n:n))
        p.gcd=1000
        for t in range(1,100):p.tick(t,100,100,[e],lambda e,n:n)
        self.assertEqual(p.earned,2);self.assertGreater(p.pet_landed,3);p.check()
    def test_propagation_cannot_generate_charges(self):
        p=Warlock(80,"Hexwright");mobs=[enemy(i,1e9) for i in range(3)]
        p.add_curse(0,mobs[0],"Lingering Brand",100,awards=2)
        self.assertTrue(p.apply(1,"Quiet Decay",mobs[0],mobs,lambda e,n:n))
        self.assertEqual(len(p.curses),3);self.assertEqual(sum(c.awards for c in p.curses),2);p.check()
    def test_cast_cancellation(self):
        p=Warlock(80,"Ruinweaver");e=enemy(0);p.gain_charge(0,5)
        self.assertTrue(p.apply(0,"Concentrated Ruin",e,[e],lambda e,n:n))
        p.cancel();self.assertIsNone(p.pending);self.assertEqual(p.charges,3)
        p.mana-=.5*p.maximum;p.spent+=.5*p.maximum
        self.assertTrue(p.apply(10,"Quiet Bargain",None,[e],lambda e,n:n))
        p.absorb(11,100);self.assertIsNone(p.pending);p.check()
    def test_boss_control_and_curse_caps(self):
        p=Warlock(80,"Hexwright");mobs=[enemy(i) for i in range(4)];mobs[0].boss=True
        self.assertTrue(p.apply(0,"Binding Knot",mobs[0],mobs,lambda e,n:n));self.assertFalse(p.controlled)
        for e in mobs[:3]:self.assertTrue(p.add_curse(1,e,"Lingering Brand",5))
        self.assertFalse(p.add_curse(1,mobs[3],"Lingering Brand",5));self.assertFalse(p.add_curse(1,mobs[0],"Lingering Brand",5));p.check()
    def test_group_substitution(self):
        for path in PATHS:
            r=raid(40,5,1,"full",True,0,mechanics="role",warlock_path=path)
            self.assertGreater(r["warlock_damage"],0)
            self.assertEqual(r["actor_damage"]["mage0_0"],r["warlock_damage"])
if __name__=="__main__":main()
