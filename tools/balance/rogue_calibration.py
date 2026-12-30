"""Rogue solo and matched party calibration; provisional static-range fixtures."""
import itertools,statistics,unittest
from fractions import Fraction as F
from rogue_sim import Rogue,PATHS,COMMON,DATA,Wound,SELF
from raid_encounter import Mob,simulate as raid
from mage_sim import targets
from consumables import Consumables
from threat_sim import Table,damage_threat

def enemy(i,hp=10000,boss=False):
    return Mob(i,float(hp),12.,Table({"rogue":F(0)},"rogue",eligible={"rogue"},melee={"rogue"}),float(hp),"rogue",boss)

def solo(level,path,count=1,mode="none",seed=0,talents=None):
    p=Rogue(level,path,seed=seed,talents=talents)
    hp,ehp,ttk,raw=targets(level);health=float(hp)
    mobs=[enemy(i,ehp) for i in range(count)]
    supplies=Consumables(level,["rogue"],mode,potion_stock=3,mana_users=set())
    def live():return [e for e in mobs if e.hp>1e-8]
    damage=0.
    def hit(e,n):
        nonlocal damage
        n=min(e.hp,n*.8*(1+supplies.output_bonus("rogue",t)))
        e.hp-=n;damage+=n;damage_threat(e.table,"rogue",F(str(n)),F(1))
        return n
    t=0
    if path=="Nightblade":p.apply(t,"Conceal",None,mobs,hit,False)
    for t in range(1,721):
        if not live() or health<=0:break
        h,_=supplies.potion(t,"rogue",health,hp);health+=h
        p.tick(t,health,hp,live(),hit)
        for e in live():
            if t>=e.next_hit and t>=p.controlled.get(e.id,0):
                health=max(0,health-.8*.25*hp/ttk/.7*2)
                e.next_hit=t+8
    p.check();supplies.report()
    return dict(clear=not live(),time=t/4,hp=round(100*health/hp,2),guile=p.guile,damage=round(damage,2),uses=dict(p.uses))

def main():
    for path,count,mode in itertools.product(PATHS,(1,3),("none","full")):
        rows=[solo(l,path,count,mode) for l in range(1,81)]
        print("solo",path,count,mode,sum(r["clear"] for r in rows),len(rows),"median",statistics.median(r["time"] for r in rows),"L80",rows[-1],flush=True)
    for path in PATHS:
        rows=[solo(80,path,3,"full",talents=t) for t in itertools.product((0,1),repeat=4)]
        print("talents",path,sum(r["clear"] for r in rows),len(rows),flush=True)
    for size,scale,mode in itertools.product((5,10),(1,1.25),("none","full")):
        for path in (None,*PATHS):
            rows=[raid(l,size,scale,mode,True,s,mechanics="role",rogue_path=path) for l,s in itertools.product((20,40,80),range(2))]
            print("group",size,scale,mode,path,sum(r["cleared"] for r in rows),len(rows),"clean",sum(r["clean_clear"] for r in rows),"deaths",sum(r["deaths"] for r in rows),flush=True)
    for size,d in itertools.product((5,10),(0,3,5)):
        for path in ("Mage","Dawnsworn",*PATHS):
            r=raid(80,size,1,"full",True,mechanics="role",rogue_path=path if path in PATHS else None,paladin_role=path if path=="Dawnsworn" else None,melee_downtime=d)
            print("matched",size,d,path,"DPS",round(r["actor_damage"]["mage0_0"]/r["time"],1),"time",r["time"],"deaths",r["deaths"],flush=True)

class Tests(unittest.TestCase):
    def test_all_families(self):
        seen=set()
        for path in PATHS:
            for a in COMMON|PATHS[path]:
                p=Rogue(80,path);e=enemy(0);p.gain(100)
                p.marks[0]=p.opener[0]=p.finisher[0]=p.trapped[0]=100
                p.stealth_until=100;e.cast_end=100;p.snared_until=100
                if a in ("Final Cut","Relentless Cut"):p.dots.append(Wound(e,"Open Wound",10,1,9,5))
                def hit(e,n):n=min(e.hp,n);e.hp-=n;return n
                self.assertTrue(p.apply(1,a,None if a in SELF else e,[e],hit,a not in ("Conceal","Veiled Passage")),a)
                if a in ("Conceal","Veiled Passage"):self.assertGreater(p.stealth_until,1)
                elif a=="Smoke Screen":self.assertGreater(p.smoke_until,1)
                elif a=="Break Pursuit":self.assertEqual(p.snared_until,0)
                elif a=="Distracting Tap":self.assertEqual(e.cast_end,0)
                elif a=="Silent Mark":self.assertGreater(p.marks[0],1)
                elif a=="Tripline":
                    p.tick(2,100,100,[e],hit,offensive=False);self.assertIsNone(p.trap);self.assertGreater(p.trapped[0],2)
                elif a=="Unsettle":self.assertGreater(p.controlled[0],1)
                elif a in ("Bleeding Edge","Open Wound"):self.assertTrue(any(w.name==a for w in p.dots))
                else:self.assertLess(e.hp,e.maximum,a)
                p.check();seen.add(a)
        self.assertEqual(seen,set(DATA))
    def test_guile_and_eligibility(self):
        e=enemy(0);p=Rogue(80,"Cutthroat",seed=31)
        self.assertTrue(p.apply(1,"Quick Cut",e,[e],lambda _,n:n))
        self.assertEqual(p.guile,0);self.assertEqual(p.missed,1)
        self.assertFalse(p.apply(100,"Conceal",None,[e],lambda _,n:n))
        p.gain(200);self.assertEqual(p.guile,100);p.check()
        for t in (100,125,150):
            self.assertTrue(p.apply(t,"Open Wound",e,[e],lambda _,n:n));p.gain(100)
        self.assertEqual(len(p.dots),2);p.check()
    def test_boss_control_and_replay(self):
        p=Rogue(80,"Saboteur");e=enemy(0,boss=True);p.gain(100)
        self.assertFalse(p.apply(1,"Unsettle",e,[e],lambda _,n:n))
        self.assertEqual(solo(80,"Saboteur"),solo(80,"Saboteur"))
    def test_group_substitutions(self):
        for path in PATHS:
            r=raid(80,5,1,"full",True,mechanics="role",rogue_path=path)
            self.assertTrue(r["cleared"]);self.assertGreater(r["rogue_damage"],0);self.assertLessEqual(r["rogue_guile"],100)

if __name__=="__main__":main()
