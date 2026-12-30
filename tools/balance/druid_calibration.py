"""Druid solo and matched boss substitution fixtures."""
import itertools,statistics,unittest
from fractions import Fraction as F
from druid_sim import Druid,PATHS,DATA,HOSTILE,ALLY,FORM_ACTIONS,IRON,NATURAL
from raid_encounter import Mob,simulate as raid
from mage_sim import targets
from threat_sim import Table,damage_threat,heal_threat
from consumables import Consumables

def solo(level,path,count=1,mode="none",seed=0,talents=None):
    p=Druid(level,path,seed=seed,talents=talents)
    hp,ehp,ttk,raw=targets(level);health={"druid":float(hp)};maximum=health.copy()
    mobs=[Mob(i,float(ehp),12.+i*.5,Table({"druid":F(0)},"druid",eligible={"druid"},melee={"druid"}),float(ehp),"druid") for i in range(count)]
    supplies=Consumables(level,health,mode,potion_stock=12,mana_users=set(health))
    def live():return [e for e in mobs if e.hp>1e-8]
    damage=0.
    for t in range(1,721):
        if not live() or health["druid"]<=0:break
        def hit(e,n,m):
            nonlocal damage
            if e.hp<=0:return 0.
            n=min(e.hp,n*.8*(1+supplies.output_bonus("druid",t)))
            e.hp-=n;damage+=n;damage_threat(e.table,"druid",F(str(n)),F(1),m)
            return n
        h,m=supplies.potion(t,"druid",health["druid"],hp,p.mana,p.maximum)
        health["druid"]+=h;p.gain(m)
        if h:heal_threat([e.table for e in live()],"druid","druid",F(str(h)))
        p.consumable_heal_bonus=supplies.output_bonus("druid",t)
        p.tick(t,health,maximum,[e.table for e in live()],live(),hit)
        for e in live():
            if t>=e.next_hit and t>=p.controlled.get(e.id,0):
                raw_dmg=.25*hp/ttk/.7*2
                n=(.7 if p.form=="ironhide" else .8)*raw_dmg
                health["druid"]=max(0,health["druid"]-n+p.absorb(t,"druid",n,.2*raw_dmg))
                e.next_hit=t+8
    p.check()
    return dict(level=level,path=path,count=count,mode=mode,clear=not live(),time=t/4,hp=round(100*health["druid"]/hp,2),mana=round(100*p.mana/p.maximum,2),instinct=p.instinct,damage=round(damage,2),healing=round(p.healing,2),absorbed=round(p.absorbed,2),uses=dict(p.uses))

def main():
    for path,count,mode in itertools.product(PATHS,(1,3),("none","full")):
        rows=[solo(l,path,count,mode) for l in range(1,81)]
        print("solo",path,count,mode,"clears",sum(r["clear"] for r in rows),len(rows),"median time",statistics.median(r["time"] for r in rows),"L80",rows[-1],flush=True)
    for path in PATHS:
        rows=[solo(80,path,3,"full",talents=t) for t in itertools.product((0,1),repeat=4)]
        print("talent sweep",path,sum(r["clear"] for r in rows),len(rows),flush=True)
    for size,scale,mode in itertools.product((5,10),(1,1.25),("none","full")):
        for path in (None,*PATHS):
            rows=[raid(l,size,scale,mode,True,seed,mechanics="role",druid_path=path) for l,seed in itertools.product((20,40,80),range(2))]
            print("group",size,scale,mode,path,sum(r["cleared"] for r in rows),len(rows),"clean",sum(r["clean_clear"] for r in rows),"deaths",sum(r["deaths"] for r in rows),flush=True)
    for size,mode,path in itertools.product((5,10),("none","full"),(None,*PATHS,"Oathguard","Lightwarden","Dawnsworn","Cutthroat","Spiritweaver")):
        r=raid(80,size,1,mode,True,mechanics="role",druid_path=path if path in PATHS else None,paladin_role=path if path in ("Oathguard","Lightwarden","Dawnsworn") else None,rogue_path=path if path=="Cutthroat" else None,shaman_path=path if path=="Spiritweaver" else None)
        print("matched L80",size,mode,path,"time",r["time"],"deaths",r["deaths"],"damage",r["actor_damage"],"heal",r["healing"],"druid heal",r["druid_healing"],"druid absorb",r["druid_absorbed"],"druid mana",r["druid_mana"],"tank deaths",r["tank_deaths"],"tank aggro",r["tank_aggro_pct"],"swaps",r["swaps"],"pal heal",r["paladin_healing"],"shaman heal",r["shaman_healing"],flush=True)

class Tests(unittest.TestCase):
    def context(self,path="Wildheart",level=80):
        p=Druid(level,path,group={"druid","ally"},positions={"druid":12.,"ally":12.})
        h={"druid":200.,"ally":200.};maximum={a:1000. for a in h}
        mobs=[Mob(i,1e5,12.+i*.5,Table({"ally":F(100)},"ally",eligible={"druid","ally"},melee={"druid"}),1e5,"ally") for i in range(2)]
        def hit(e,n,m):
            actual=min(e.hp,n);e.hp-=actual;return actual
        return p,h,maximum,mobs,hit
    def test_families(self):
        seen=set()
        for path in PATHS:
            for a in DATA:
                p,h,m,mobs,hit=self.context(path)
                if not p.gate(a):continue
                if a in FORM_ACTIONS:
                    p.form="ironhide" if a in IRON else "wild";p.form_until=100
                    p.gain_instinct(100)
                p.afflictions["ally"]="synthetic"
                target=mobs[0] if a in HOSTILE else "ally" if a in ALLY else None
                self.assertTrue(p.apply(1,a,target,h,m,[e.table for e in mobs],mobs,hit),a)
                if a=="Wild Shape":self.assertEqual(p.form,"wild")
                if a=="Ironhide Form":self.assertEqual(p.form,"ironhide")
                if a=="Guarding Growl":self.assertEqual(mobs[0].table.victim,"druid")
                if a=="Cleanse Blight":self.assertFalse(p.afflictions)
                if a=="Vine Hold":self.assertGreater(p.controlled[0],1)
                if a in ("Life Bloom","Deep Bloom"):self.assertIn(("ally",a),p.hot)
                if a=="Living Canopy":self.assertIsNotNone(p.pending)
                if a=="Verdant Refuge":self.assertIsNotNone(p.refuge)
                if a=="Seed Ward":self.assertGreater(p.protection(2,"ally")[0],0)
                p.check();seen.add(a)
        self.assertEqual(seen,set(DATA))
    def test_form_gates_and_conservation(self):
        p,h,m,mobs,hit=self.context()
        self.assertFalse(p.apply(0,"Wild Claw",mobs[0],h,m,[],mobs,hit))
        self.assertTrue(p.apply(0,"Wild Shape",None,h,m,[],mobs,hit))
        self.assertFalse(p.apply(6,"Leaf Mend","ally",h,m,[],mobs,hit))
        self.assertFalse(p.apply(6,"Wild Shape",None,h,m,[],mobs,hit))
        p.gain_instinct(50);mana=p.mana;hp=h.copy()
        self.assertTrue(p.apply(32,"Wild Shape",None,h,m,[],mobs,hit))
        self.assertEqual(p.instinct,0);self.assertEqual(p.discarded,50);self.assertEqual(p.mana,mana);self.assertEqual(h,hp);p.check()
    def test_failed_landed_gain_and_cap(self):
        p,h,m,mobs,hit=self.context();p.form="wild";p.form_until=1000
        self.assertTrue(p.apply(0,"Wild Claw",mobs[0],h,m,[],mobs,lambda e,n,m:0))
        self.assertEqual(p.instinct,0)
        self.assertTrue(p.apply(12,"Wild Claw",mobs[0],h,m,[],mobs,hit))
        self.assertEqual(p.instinct,20)
        p.gain_instinct(100);self.assertEqual(p.instinct,100);p.die();p.check()
    def test_range_and_movement(self):
        p,h,m,mobs,hit=self.context();p.form="wild";p.form_until=100
        p.positions["druid"]=0;self.assertFalse(p.apply(0,"Wild Claw",mobs[0],h,m,[],mobs,hit))
        p.positions["druid"]=12;self.assertFalse(p.apply(0,"Wild Claw",mobs[0],h,m,[],mobs,hit,False))
        self.assertFalse(p.uses);p.check()
    def test_ironhide_taunt_and_defense(self):
        p,h,m,mobs,hit=self.context("Ironhide");self.assertFalse(p.apply(0,"Guarding Growl",mobs[0],h,m,[],mobs,hit))
        self.assertTrue(p.apply(0,"Ironhide Form",None,h,m,[],mobs,hit))
        self.assertTrue(p.apply(6,"Guarding Growl",mobs[0],h,m,[],mobs,hit));self.assertEqual(mobs[0].table.victim,"druid")
        p.gain_instinct(30);self.assertTrue(p.apply(12,"Stonebark",None,h,m,[],mobs,hit));self.assertGreater(p.absorb(13,"druid",100,20),0);p.check()
    def test_hots_and_bounded_channel(self):
        p,h,m,mobs,hit=self.context("Grovekeeper")
        self.assertTrue(p.apply(0,"Deep Bloom","ally",h,m,[],mobs,hit))
        self.assertTrue(p.apply(6,"Living Canopy","ally",h,m,[],mobs,hit));p.gcd=1000
        for t in range(7,20):p.tick(t,h,m,[],mobs,hit)
        self.assertGreater(p.healing,0)
        p.pending=None;p.die();self.assertFalse(p.hot);self.assertIsNone(p.refuge);p.check()
    def test_form_expiry(self):
        p,h,m,mobs,hit=self.context();self.assertTrue(p.apply(0,"Wild Shape",None,h,m,[],mobs,hit))
        p.gain_instinct(20);p.expire_form(360)
        self.assertEqual(p.form,"natural");self.assertEqual(p.instinct,0);p.check()
    def test_early_level_and_coordinated_swap(self):
        self.assertTrue(solo(3,"Ironhide")["clear"])
        r=raid(80,10,1,"full",True,0,mechanics="role",druid_path="Ironhide")
        self.assertTrue(r["cleared"]);self.assertGreater(r["swaps"],0);self.assertEqual(r["tank_deaths"],0)
    def test_group_substitutions(self):
        for p in PATHS:
            r=raid(40,5,1,"full",True,0,mechanics="role",druid_path=p)
            if p=="Grovekeeper":self.assertGreater(r["druid_healing"],0)
            else:self.assertGreater(r["druid_damage"],0)
if __name__=="__main__":main()
