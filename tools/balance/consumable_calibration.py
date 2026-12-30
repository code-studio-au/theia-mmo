"""Paired no-consumables / full-preparation calibration; reproducible group & early solo."""
import itertools, statistics, unittest
from collections import Counter
from mage_encounter import simulate, PATHS as MAGE_PATHS
from priest_sim import PATHS
from consumables import Consumables,MODES

def cases():
    return list(itertools.product((10,20,40,60,80),PATHS,MAGE_PATHS,(3,5),(1,1.5),(0,10)))

def run(mode,args):
    l,p,m,n,scale,rest=args
    return simulate(l,m,"mixed",n,scale,duo=True,priest=True,priest_path=p,
                    offensive=p=="Penitent",affliction=True,waves=5,rest=rest,consumables="full" if mode=="full_max" else mode,potion_stock=12 if mode=="full_max" else 3)

def summarize(mode,rows):
    for scale,rest in itertools.product((1,1.5),(0,10)):
        a=[r for r in rows if r["scale"]==scale and r["rest"]==rest]
        u=Counter()
        for r in a:u.update(r.get("consumables",{}).get("items_used",{}))
        print(mode,scale,rest,"clears",sum(r["cleared"] for r in a),len(a),
              "median mage/priest",round(statistics.median(r["mana_pct"] for r in a),2),round(statistics.median(r["priest_mana_pct"] for r in a),2),
              "items",dict(u),flush=True)
    for level in (10,20,40,60,80):
        a=[r for r in rows if r["level"]==level]
        print(mode,"level",level,"clears",sum(r["cleared"] for r in a),len(a),flush=True)

def main():
    data={}
    for mode in (*MODES,"full_max"):
        rows=[run(mode,args) for args in cases()]
        data[mode]=rows;summarize(mode,rows)
    for mode in (*MODES[1:],"full_max"):
        pairs=list(zip(data["none"],data[mode]))
        print("paired",mode,"rescued",sum(not a["cleared"] and b["cleared"] for a,b in pairs),
              "regressed",sum(a["cleared"] and not b["cleared"] for a,b in pairs),flush=True)
    for l,n,mode in itertools.product((1,5,10,20,40,60,80),(1,3),("none","full")):
        r=simulate(l,"Emberwright","mixed",n,consumables=mode)
        print("solo",l,n,mode,r["cleared"],r["time"],r["mage_hp_pct"],r["mana_pct"],flush=True)

def extra():
    rows=[run("full_max",args) for args in cases()]
    summarize("full_max",rows)
    for n in (1,3):
        a=[(simulate(l,"Emberwright","mixed",n),simulate(l,"Emberwright","mixed",n,consumables="full",potion_stock=12)) for l in range(1,81)]
        print("all levels solo",n,"no/full clears",sum(x["cleared"] for x,y in a),sum(y["cleared"] for x,y in a),"rescued",sum(not x["cleared"] and y["cleared"] for x,y in a),flush=True)
    a=[(simulate(l,"Emberwright","mixed",3,duo=True,priest=True,affliction=True,waves=5),simulate(l,"Emberwright","mixed",3,duo=True,priest=True,affliction=True,waves=5,consumables="full",potion_stock=12)) for l in range(1,81)]
    print("all levels group",sum(x["cleared"] for x,y in a),sum(y["cleared"] for x,y in a),"rescued",sum(not x["cleared"] and y["cleared"] for x,y in a),flush=True)

class Tests(unittest.TestCase):
    def test_shared_potion_cooldown_and_finite_supply(self):
        c=Consumables(20,{"mage"},"potions")
        hp,mp=c.potion(1,"mage",40,100,10,100)
        self.assertGreater(hp,0);self.assertEqual(mp,0)
        self.assertEqual(c.potion(360,"mage",100,100,10,100),(0,0))
        self.assertGreater(c.potion(361,"mage",100,100,10,100)[1],0)
        for t in (721,1081):c.potion(t,"mage",100,100,10,100)
        self.assertEqual(c.potion(1441,"mage",100,100,10,100),(0,0))
        self.assertEqual(c.report()["items_used"]["mana_potion"],3)
        self.assertEqual(c.potion(1441,"mage",0,100,0,100),(0,0))

    def test_recovery_cancel_and_no_early_ticks(self):
        c=Consumables(1,{"mage"},"full")
        c.begin_rest(10,"mage",50,100,50,100)
        self.assertEqual(c.recover(13,"mage",50,100,50,100),(0,0))
        self.assertTrue(all(x>0 for x in c.recover(14,"mage",50,100,50,100)))
        c.interrupt("mage")
        self.assertEqual(c.recover(18,"mage",50,100,50,100),(0,0))
        self.assertEqual(c.report()["items_used"]["food"],1)
        self.assertEqual(c.output_bonus("mage",0),.02)
        self.assertEqual(c.output_bonus("mage",4800),0)

    def test_buffs_nonstacking_and_tiers(self):
        c=Consumables(80,{"tank","mage"},"full")
        self.assertAlmostEqual(c.output_bonus("mage",0),.05)
        self.assertAlmostEqual(c.output_bonus("mage",2400),.02)
        self.assertEqual(c.output_bonus("mage",4800),0.)
        self.assertGreater(c.amount("health_potion"),Consumables(1,{"mage"},"full").amount("health_potion"))
        self.assertEqual(c.stock["tank"]["mana_potion"],0)

    def test_pair_and_early_level(self):
        kw=dict(duo=True,priest=True,waves=3,rest=10)
        a=simulate(80,"Emberwright","mixed",3,**kw)
        self.assertEqual(a,simulate(80,"Emberwright","mixed",3,consumables="none",**kw))
        b=simulate(80,"Emberwright","mixed",3,consumables="full",**kw)
        self.assertEqual(b,simulate(80,"Emberwright","mixed",3,consumables="full",**kw))
        self.assertGreater(b["consumables"]["items_used"]["meal"],0)
        r=simulate(1,"Emberwright","mixed",1,consumables="full")
        self.assertIn("meal",r["consumables"]["items_used"])
        self.assertNotIn("tonic",r["consumables"]["items_used"])

if __name__=="__main__":
    import sys
    if "--extra" in sys.argv:extra()
    else:main()
