"""Shaman solo and matched boss substitution fixtures."""
import itertools,statistics,unittest
from fractions import Fraction as F
from shaman_sim import Shaman,PATHS,DATA,HOSTILE,ALLY,SELF
from raid_encounter import Mob,simulate as raid
from mage_sim import targets
from threat_sim import Table,damage_threat,heal_threat
from consumables import Consumables

def solo(level,path,count=1,mode="none",seed=0,talents=None):
    p=Shaman(level,path,seed=seed,talents=talents)
    hp,ehp,ttk,raw=targets(level);health={"shaman":float(hp)};maximum=health.copy()
    mobs=[Mob(i,float(ehp),12.+i*.5,Table({"shaman":F(0)},"shaman",eligible={"shaman"},melee={"shaman"}),float(ehp),"shaman") for i in range(count)]
    supplies=Consumables(level,health,mode,potion_stock=12,mana_users=set(health))
    def live():return [e for e in mobs if e.hp>1e-8]
    damage=0.
    for t in range(1,721):
        if not live() or health["shaman"]<=0:break
        def hit(e,n):
            nonlocal damage
            if e.hp<=0:return 0.
            n=min(e.hp,n*.8*(1+supplies.output_bonus("shaman",t)))
            e.hp-=n;damage+=n;damage_threat(e.table,"shaman",F(str(n)),F(1))
            return n
        h,m=supplies.potion(t,"shaman",health["shaman"],hp,p.mana,p.maximum)
        health["shaman"]+=h;p.gain(m)
        if h:heal_threat([e.table for e in live()],"shaman","shaman",F(str(h)))
        p.consumable_heal_bonus=supplies.output_bonus("shaman",t)
        p.tick(t,health,maximum,[e.table for e in live()],live(),hit)
        for e in live():
            if t>=e.next_hit:
                raw_dmg=.25*hp/ttk/.7*2
                n=.8*raw_dmg
                health["shaman"]=max(0,health["shaman"]-n+p.absorb(t,"shaman",n,.2*raw_dmg))
                e.next_hit=t+8
    p.check()
    return dict(level=level,path=path,count=count,mode=mode,clear=not live(),time=t/4,hp=round(100*health["shaman"]/hp,2),mana=round(100*p.mana/p.maximum,2),resonance=p.resonance,damage=round(damage,2),healing=round(p.healing,2),absorbed=round(p.absorbed,2),uses=dict(p.uses))

def main():
    for path,count,mode in itertools.product(PATHS,(1,3),("none","full")):
        rows=[solo(l,path,count,mode) for l in range(1,81)]
        print("solo",path,count,mode,"clears",sum(r["clear"] for r in rows),len(rows),"median time",statistics.median(r["time"] for r in rows),"L80",rows[-1],flush=True)
    for path in PATHS:
        rows=[solo(80,path,3,"full",talents=t) for t in itertools.product((0,1),repeat=4)]
        print("talent sweep",path,sum(r["clear"] for r in rows),len(rows),flush=True)
    for size,scale,mode in itertools.product((5,10),(1,1.25),("none","full")):
        for path in (None,*PATHS):
            rows=[raid(l,size,scale,mode,True,seed,mechanics="role",shaman_path=path) for l,seed in itertools.product((20,40,80),range(2))]
            print("group",size,scale,mode,path,sum(r["cleared"] for r in rows),len(rows),"clean",sum(r["clean_clear"] for r in rows),"deaths",sum(r["deaths"] for r in rows),flush=True)
    for size,mode,path in itertools.product((5,10),("none","full"),(None,*PATHS,"Dawnsworn","Lightwarden","Cutthroat")):
        r=raid(80,size,1,mode,True,mechanics="role",shaman_path=path if path in PATHS else None,paladin_role=path if path in ("Dawnsworn","Lightwarden") else None,rogue_path=path if path=="Cutthroat" else None)
        print("matched L80",size,mode,path,"time",r["time"],"deaths",r["deaths"],"damage",r["actor_damage"],"heal",r["healing"],"shaman heal",r["shaman_healing"],"shaman absorb",r["shaman_absorbed"],"shaman mana",r["shaman_mana"],"paladin heal",r["paladin_healing"],"paladin absorb",r["paladin_absorbed"],"priest mana",r["priest_mana"],flush=True)

class Tests(unittest.TestCase):
    def context(self,path="Spiritweaver",level=80):
        p=Shaman(level,path,group={"shaman","ally"},positions={"shaman":12.,"ally":12.})
        h={"shaman":200.,"ally":200.};maximum={a:1000. for a in h}
        mobs=[Mob(i,1e5,12.+i*.5,Table({"shaman":F(0)},"shaman",eligible={"shaman","ally"}),1e5,"shaman") for i in range(2)]
        def hit(e,n):
            actual=min(e.hp,n);e.hp-=actual;return actual
        return p,h,maximum,mobs,hit
    def test_families(self):
        seen=set()
        for path in PATHS:
            for a in DATA:
                p,h,m,mobs,hit=self.context(path)
                if not p.gate(a):continue
                p.resonance=p.earned=5;mobs[0].cast_end=100;p.afflictions["ally"]="test"
                target=mobs[0] if a in HOSTILE else "ally" if a in ALLY else None
                self.assertTrue(p.apply(1,a,target,h,m,[e.table for e in mobs],mobs,hit),a)
                if a=="Break Chant":self.assertEqual(mobs[0].cast_end,0)
                if a=="Clear Currents":self.assertFalse(p.afflictions)
                if a in ("Ritual Focus","Life Focus","Stone Ring"):self.assertIsNotNone(p.focus)
                if a=="Rain Circuit":self.assertIsNotNone(p.rain)
                if a=="Spirit Confluence":self.assertIsNotNone(p.pending)
                if a=="Grounding Sign":self.assertGreater(p.protection(2,"ally")[0],0)
                if a=="Convergent Pulse":self.assertGreater(p.pulse_until,2)
                if a=="Ancestor's Echo":self.assertIn("ally",p.hot)
                p.check();seen.add(a)
        self.assertEqual(seen,set(DATA))
    def test_resonance_alternation(self):
        p,*_=self.context()
        self.assertTrue(p.qualify(0,"Energy",5));self.assertEqual(p.resonance,0)
        p.qualify(1,"Energy",5);self.assertEqual(p.resonance,0)
        p.qualify(2,"Life",0);self.assertEqual(p.resonance,0)
        p.qualify(3,"Life",5);self.assertEqual(p.resonance,1)
        p.qualify(100,"Matter",5);self.assertEqual(p.resonance,1)
        for t in range(101,120):p.qualify(t,"Life" if t%2 else "Matter",10)
        self.assertEqual(p.resonance,5);p.check()
    def test_overheal_no_resonance(self):
        p,h,m,mobs,hit=self.context()
        h.update(m);p.qualify(0,"Energy",1)
        self.assertTrue(p.apply(1,"Soothing Current","ally",h,m,[e.table for e in mobs],mobs,hit));self.assertEqual(p.resonance,0)
        self.assertEqual(p.healing,0);self.assertGreater(p.overhealing,0);p.check()
    def test_focus_and_periodic_credit(self):
        p,h,m,mobs,hit=self.context()
        p.qualify(0,"Energy",1)
        self.assertTrue(p.apply(1,"Life Focus","ally",h,m,[e.table for e in mobs],mobs,hit))
        self.assertFalse(p.apply(7,"Ritual Focus",None,h,m,[],mobs,hit))
        p.gcd=1000
        for t in range(2,42):p.tick(t,h,m,[],mobs,hit)
        self.assertEqual(p.earned,1);self.assertGreater(p.healing,0);p.check()
    def test_range_and_movement(self):
        p,h,m,mobs,hit=self.context("Stoneward");p.positions["shaman"]=0
        self.assertFalse(p.apply(1,"Stonebreaker",mobs[0],h,m,[],mobs,hit))
        p.positions["shaman"]=12
        self.assertFalse(p.apply(1,"Stonebreaker",mobs[0],h,m,[],mobs,hit,False))
        self.assertFalse(p.uses);p.check()
    def test_bounded_wards(self):
        p,h,m,mobs,hit=self.context()
        p.resonance=p.earned=5
        self.assertTrue(p.apply(1,"Ancestral Shelter",None,h,m,[],mobs,hit))
        first=p.protection(2,"ally")[0];self.assertGreater(first,0)
        self.assertLessEqual(p.absorb(2,"ally",100,20),80);self.assertLess(p.protection(2,"ally")[0],first)
        p.die();self.assertEqual(p.protection(3,"ally"),(0,0));p.check()
    def test_group_substitution(self):
        for path in PATHS:
            r=raid(40,5,1,"full",True,0,mechanics="role",shaman_path=path)
            if path=="Spiritweaver":self.assertGreater(r["shaman_healing"],0)
            else:self.assertGreater(r["shaman_damage"],0)
            self.assertLessEqual(r["shaman_resonance"],5)
if __name__=="__main__":main()
