"""Ranger solo and matched party calibration; static-distance pressure proxy."""
import itertools,statistics,unittest
from fractions import Fraction as F
from ranger_sim import Ranger,PATHS,COMMON,DATA,SELF,AIMED
from raid_encounter import simulate as raid
from rogue_calibration import enemy
from mage_sim import targets
from consumables import Consumables
from threat_sim import damage_threat,heal_threat

def solo(level,path,count=1,mode="none",seed=0,talents=None,close=False):
    p=Ranger(level,path,seed=seed,talents=talents)
    hp,ehp,ttk,raw=targets(level);health=float(hp)
    mobs=[enemy(i,ehp) for i in range(count)]
    for e in mobs:e.x=2 if close else 12
    supplies=Consumables(level,["ranger"],mode,potion_stock=3,mana_users=set())
    for e in mobs:
        e.table.remove("rogue");e.table.eligible.add("ranger");e.table.add("ranger",F(1));e.owner="ranger"
    def live():return [e for e in mobs if e.hp>1e-8]
    damage=0.
    def hit(e,n):
        nonlocal damage
        n=min(e.hp,n*.8*(1+supplies.output_bonus("ranger",t)))
        e.hp-=n;damage+=n;damage_threat(e.table,"ranger",F(str(n)),F(1));return n
    def heal(n):
        nonlocal health
        n=min(n,hp-health);health+=n
        heal_threat([e.table for e in live()],"ranger","ranger",F(str(n)));return n
    t=0
    p.apply(t,"Call Companion",None,mobs,hit,heal,in_combat=False)
    for t in range(1,721):
        if not live() or health<=0:break
        h,_=supplies.potion(t,"ranger",health,hp);health+=h
        p.tick(t,health,hp,live(),hit,heal)
        for e in live():
            if t>=e.next_hit:
                raw_dmg=.25*hp/ttk/.7*2
                n=.8*raw_dmg
                if count>1:p.pet_injure(.12*n)
                n-=p.protect(t,n)
                health=max(0,health-n);e.next_hit=t+8
    p.check();supplies.report()
    return dict(clear=not live(),time=t/4,hp=round(100*health/hp,2),focus=p.focus,damage=round(damage,2),pet_damage=round(p.pet_damage,2),pet_hp=round(p.pet_hp,2),uses=dict(p.uses))

def main():
    for path,count,mode in itertools.product(PATHS,(1,3),("none","full")):
        rows=[solo(l,path,count,mode) for l in range(1,81)]
        print("solo",path,count,mode,sum(r["clear"] for r in rows),len(rows),"median",statistics.median(r["time"] for r in rows),"L80",rows[-1],flush=True)
    for path in PATHS:
        rows=[solo(80,path,3,"full",talents=t) for t in itertools.product((0,1),repeat=4)]
        print("talents",path,sum(r["clear"] for r in rows),len(rows),flush=True)
        for count,mode in itertools.product((1,3),("none","full")):
            r=solo(80,path,count,mode,close=True)
            print("close",path,count,mode,r["clear"],r["time"],r["hp"],flush=True)
    for size,scale,mode in itertools.product((5,10),(1,1.25),("none","full")):
        for path in (None,*PATHS):
            rows=[raid(l,size,scale,mode,True,s,mechanics="role",ranger_path=path) for l,s in itertools.product((20,40,80),range(2))]
            print("group",size,scale,mode,path,sum(r["cleared"] for r in rows),len(rows),"clean",sum(r["clean_clear"] for r in rows),"deaths",sum(r["deaths"] for r in rows),flush=True)
    for size,d in itertools.product((5,10),(0,3,5)):
        for path in ("Mage",*PATHS):
            r=raid(80,size,1,"full",True,mechanics="role",ranger_path=path if path in PATHS else None,ranged_movement=d)
            print("matched",size,d,path,"DPS",round(r["actor_damage"]["mage0_0"]/r["time"],1),"pet",round(r["ranger_pet_damage"]/r["time"],1),"time",r["time"],"deaths",r["deaths"],flush=True)

class Tests(unittest.TestCase):
    def test_families(self):
        seen=set()
        for path in PATHS:
            for a in COMMON|PATHS[path]:
                p=Ranger(80,path);p.gain(100);e=enemy(0);e.cast_end=100;e.table.eligible.add("ranger");e.table.add("ranger",F(100))
                if a!="Call Companion":p.called=True;p.pet_hp=p.pet_max/2
                p.marks[0]=100;p.sprung=(12,100);p.breath=100
                if a=="Sidearm Cut":e.x=2
                def hit(e,n):n=min(e.hp,n);e.hp-=n;return n
                self.assertTrue(p.apply(1,a,None if a in SELF else e,[e],hit,lambda n:n,in_combat=a!="Call Companion"),a)
                if a in AIMED:p.tick(p.pending[2],100,100,[e],hit,lambda n:n)
                if a=="Call Companion":self.assertEqual(p.pet_hp,p.pet_max)
                elif a=="Field Remedy":self.assertGreater(p.owner_healed,0)
                elif a=="Field Dressing":self.assertGreater(p.pet_healed,0)
                elif a=="Guard Command":self.assertGreater(p.guard,1)
                elif a=="Fleet Step":self.assertGreater(p.speed,1)
                elif a=="Steady Breath":self.assertGreater(p.breath,1)
                elif a=="Spotter's Mark":self.assertGreater(p.marks[0],1)
                elif a in ("Thornline Trap","Trail Snare"):
                    p.tick(2,100,100,[e],hit,lambda n:n);self.assertIsNone(p.trap);self.assertGreater(p.slows[0],2)
                elif a=="Wilderness Screen":self.assertEqual(e.table.threat["ranger"],75)
                elif a=="Tripwire Bolt":self.assertEqual(e.cast_end,0)
                else:self.assertLess(e.hp,e.maximum,a)
                p.check();seen.add(a)
        self.assertEqual(seen,set(DATA))
    def test_companion_lifecycle(self):
        p=Ranger(80,"Beastwarden");e=enemy(0);hit=lambda e,n:n;heal=lambda n:n
        self.assertTrue(p.apply(0,"Call Companion",None,[e],hit,heal,in_combat=False))
        p.pet_injure(p.pet_max);self.assertFalse(p.apply(200,"Call Companion",None,[e],hit,heal))
        self.assertFalse(p.apply(200,"Coordinated Fang",e,[e],hit,heal))
        self.assertFalse(p.apply(200,"Field Dressing",None,[e],hit,heal))
        p.check()
    def test_focus_and_interrupt(self):
        p=Ranger(80,"Longsight",seed=31);e=enemy(0)
        self.assertTrue(p.apply(0,"Measured Shot",e,[e],lambda e,n:n,lambda n:n));self.assertEqual(p.focus,50)
        self.assertTrue(p.apply(8,"Deep Draw",e,[e],lambda e,n:n,lambda n:n))
        p.tick(9,100,100,[e],lambda e,n:n,lambda n:n,moving=True)
        self.assertIsNone(p.pending);self.assertEqual(p.interrupted,1);self.assertLess(p.focus,50);p.check()
    def test_group(self):
        for path in PATHS:
            r=raid(80,5,1,"full",True,mechanics="role",ranger_path=path)
            self.assertTrue(r["cleared"]);self.assertGreater(r["ranger_damage"],0)
            if path=="Beastwarden":self.assertGreater(r["ranger_pet_damage"],0)
            else:self.assertEqual(r["ranger_pet_damage"],0)
    def test_range_and_control(self):
        p=Ranger(80,"Trailkeeper");e=enemy(0,boss=True);e.x=50
        self.assertFalse(p.apply(0,"Measured Shot",e,[e],lambda e,n:n,lambda n:n))
        e.x=12
        self.assertTrue(p.apply(0,"Thornline Trap",e,[e],lambda e,n:n,lambda n:n))
        p.tick(1,100,100,[e],lambda e,n:n,lambda n:n);self.assertFalse(p.slows)

if __name__=="__main__":main()
