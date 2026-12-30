"""Necromancer solo, talent and matched group calibration."""
import itertools,statistics,unittest
from fractions import Fraction as F
from necromancer_sim import Necromancer,PATHS,COMMON,DATA,SELF,DOTS,Dot
from raid_encounter import simulate as raid
from rogue_calibration import enemy
from mage_sim import targets
from consumables import Consumables
from threat_sim import damage_threat,heal_threat

def solo(level,path,count=1,mode="none",seed=0,talents=None):
    p=Necromancer(level,path,seed=seed,talents=talents)
    hp,ehp,ttk,raw=targets(level);health=float(hp)
    mobs=[enemy(i,ehp) for i in range(count)]
    supplies=Consumables(level,["necromancer"],mode,potion_stock=3,mana_users={"necromancer"})
    for e in mobs:
        e.table.remove("rogue");e.table.eligible.add("necromancer");e.table.add("necromancer",F(1));e.owner="necromancer"
    def live():return [e for e in mobs if e.hp>1e-8]
    damage=0.
    def hit(e,n):
        nonlocal damage
        n=min(e.hp,n*.8*(1+supplies.output_bonus("necromancer",t)))
        e.hp-=n;damage+=n;damage_threat(e.table,"necromancer",F(str(n)),F(1));return n
    for t in range(1,721):
        if not live() or health<=0:break
        h,m=supplies.potion(t,"necromancer",health,hp,p.mana,p.maximum);health+=h;p.gain(m)
        if h:heal_threat([e.table for e in live()],"necromancer","necromancer",F(str(h)))
        p.tick(t,health,hp,live(),hit)
        for e in live():
            if t>=e.next_hit and t>=p.controlled.get(e.id,0):
                n=.9*.25*hp/ttk/.7*2
                if count>1:p.minion_injure(.12*n)
                health=max(0,health-n+p.absorb(t,n));e.next_hit=t+8
    p.check();supplies.report()
    return dict(clear=not live(),time=t/4,hp=round(100*health/hp,2),mana=round(100*p.mana/p.maximum,2),essence=p.essence,damage=round(damage,2),minion_damage=round(p.summon_damage,2),absorbed=round(p.absorbed,2),uses=dict(p.uses))

def main():
    for path,count,mode in itertools.product(PATHS,(1,3),("none","full")):
        rows=[solo(l,path,count,mode) for l in range(1,81)]
        print("solo",path,count,mode,sum(r["clear"] for r in rows),len(rows),"median",statistics.median(r["time"] for r in rows),"L80",rows[-1],flush=True)
    for path in PATHS:
        rows=[solo(80,path,3,"full",talents=t) for t in itertools.product((0,1),repeat=4)]
        print("talents",path,sum(r["clear"] for r in rows),len(rows),flush=True)
    for size,scale,mode in itertools.product((5,10),(1,1.25),("none","full")):
        for path in (None,*PATHS):
            rows=[raid(l,size,scale,mode,True,s,mechanics="role",necro_path=path) for l,s in itertools.product((20,40,80),range(2))]
            print("group",size,scale,mode,path,sum(r["cleared"] for r in rows),len(rows),"clean",sum(r["clean_clear"] for r in rows),"deaths",sum(r["deaths"] for r in rows),flush=True)
    for size,mode in itertools.product((5,10),("none","full")):
        for path in ("Mage",*PATHS):
            r=raid(80,size,1,mode,True,mechanics="role",necro_path=path if path in PATHS else None)
            print("matched",size,mode,path,"DPS",round(r["actor_damage"]["mage0_0"]/r["time"],1),"minion",round(r["necro_summon_damage"]/r["time"],1),"mana",r["necro_mana"],"time",r["time"],"deaths",r["deaths"],flush=True)

class Tests(unittest.TestCase):
    def test_families(self):
        seen=set()
        for path in PATHS:
            for a in COMMON|PATHS[path]:
                p=Necromancer(80,path);p.gain_essence(100);e=enemy(0);e.cast_end=100
                if a!="Raise Husk":p.new_construct(0,"husk",20,30);p.constructs[0].hp*=.5
                if a!="Mortality Mark":p.marks[0]=100
                if a in ("Ashen Fever","Blight Echo","Lasting Ruin"):
                    p.dots.append(Dot(e,"Rotting Sigil",10,5,8))
                    if a=="Lasting Ruin":p.dots.append(Dot(e,"Wither",10,5,8))
                def hit(e,n):n=min(e.hp,n);e.hp-=n;return n
                self.assertTrue(p.apply(1,a,None if a in SELF else e,[e],hit),a)
                if a=="Mortality Mark":self.assertGreater(p.marks[0],1);self.assertNotIn(0,p.resolved)
                elif a in ("Grave Ward","Ossuary Guard","Hollow Shell"):self.assertGreater(p.absorb(2,100),0)
                elif a=="Raise Husk":self.assertEqual(p.constructs[0].kind,"husk")
                elif a=="Marrow Sentinel":self.assertEqual(p.constructs[0].kind,"sentinel")
                elif a=="Bone Phalanx":self.assertEqual(len(p.constructs),3)
                elif a=="Reclaim Remains":self.assertFalse(p.constructs)
                elif a=="Procession of Bone":self.assertGreater(p.procession,1)
                elif a=="Mend Frame":self.assertGreater(p.summon_healed,0)
                elif a in DOTS:self.assertTrue(any(d.name==a for d in p.dots))
                elif a=="Blight Echo":self.assertTrue(p.dots[0].intensified)
                elif a=="Decay Ring":self.assertIsNotNone(p.ring);p.tick(9,100,100,[e],hit);self.assertLess(e.hp,e.maximum)
                elif a in ("Pall of Ash","Pallkeeper"):self.assertGreater(p.slows[0],1)
                elif a=="Sever Link":self.assertEqual(e.cast_end,0)
                else:self.assertLess(e.hp,e.maximum,a)
                p.check();seen.add(a)
        self.assertEqual(seen,set(DATA))
    def test_mark_and_missed_actions(self):
        p=Necromancer(80,"Bonecaller",seed=31);e=enemy(0)
        self.assertTrue(p.apply(0,"Mortality Mark",e,[e],lambda _,n:n))
        self.assertEqual(p.essence,0);self.assertFalse(p.apply(1,"Mortality Mark",e,[e],lambda _,n:n))
        p.strike(7,e,100,lambda _,n:n);self.assertEqual(p.essence,0)
        p.strike(8,e,100,lambda _,n:n,periodic=True);self.assertEqual(p.essence,25)
        p.strike(9,e,100,lambda _,n:n,periodic=True);self.assertEqual(p.essence,25)
        p.check()
    def test_construct_caps_and_reclaim(self):
        p=Necromancer(80,"Bonecaller");p.gain_essence(100);e=enemy(0)
        hit=lambda _,n:n
        self.assertTrue(p.apply(0,"Raise Husk",None,[e],hit))
        self.assertTrue(p.apply(8,"Bone Phalanx",None,[e],hit));self.assertEqual(len(p.constructs),3)
        self.assertFalse(p.apply(200,"Bone Phalanx",None,[e],hit))
        before=p.essence;self.assertTrue(p.apply(200,"Reclaim Remains",None,[e],hit))
        self.assertLessEqual(p.essence-before,10);self.assertEqual(len(p.constructs),2)
        p.minion_injure(1e8);self.assertFalse(p.constructs);self.assertFalse(p.apply(300,"Reclaim Remains",None,[e],hit));p.check()
    def test_control_and_dot_ownership(self):
        p=Necromancer(80,"Plaguewright");e=enemy(0,boss=True)
        self.assertFalse(p.apply(0,"Ashen Fever",e,[e],lambda _,n:n))
        self.assertFalse(p.apply(0,"Blight Echo",e,[e],lambda _,n:n))
        q=Necromancer(80,"Mortuary");q.gain_essence(100)
        self.assertTrue(q.apply(0,"Stillness Rite",e,[e],lambda _,n:n));self.assertFalse(q.controlled);q.check()
    def test_group(self):
        for path in PATHS:
            r=raid(80,5,1,"full",True,mechanics="role",necro_path=path)
            self.assertTrue(r["cleared"]);self.assertGreater(r["necro_damage"],0)
            if path=="Bonecaller":self.assertGreater(r["necro_summon_damage"],0)
            else:self.assertEqual(r["necro_summon_damage"],0)
    def test_replay(self):
        self.assertEqual(solo(80,"Plaguewright"),solo(80,"Plaguewright"))
if __name__=="__main__":main()
