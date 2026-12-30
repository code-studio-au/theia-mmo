"""Regression fixture for catalogue-aligned damage resistance isolation."""
import unittest
from typed_resistance import Component, mitigate

class Tests(unittest.TestCase):
    def test_mixed_physical_fire(self):
        self.assertEqual(mitigate([Component("physical", 100), Component("fire", 100)], .5, {"fire": .25}),
                         (("physical", 50, 50), ("fire", 75, 25)))
    def test_poison_is_not_magic(self):
        self.assertEqual(mitigate([Component("venom", 100)], .75, {"fire": .25, "poison": .1}),
                         (("poison", 90, 10),))
    def test_each_type_independent(self):
        for kind in ("fire", "frost", "poison", "nature", "lightning"):
            rows = mitigate([Component(c, 100) for c in ("fire", "frost", "poison", "nature", "lightning")], .75, {kind: .25})
            self.assertEqual(sum(r[2] for r in rows), 25)
            self.assertEqual(next(r[1] for r in rows if r[0] == kind), 75)
    def test_ice_alias(self):
        self.assertEqual(mitigate([Component("ice", 100)], resistances={"frost": .2}), (("frost", 80, 20),))
    def test_periodic_rechecks_defence(self):
        c = [Component("fire", 20)]
        self.assertEqual(mitigate(c)[0][1], 20)
        self.assertEqual(mitigate(c, resistances={"fire": .25})[0][1], 15)
    def test_unclassified_fails(self):
        with self.assertRaises(ValueError):mitigate([Component("magic", 100)])
    def test_armour_not_resistance(self):
        with self.assertRaises(ValueError):mitigate([], resistances={"physical": .2})
    def test_alias_duplicate(self):
        with self.assertRaises(ValueError):mitigate([], resistances={"venom": .2, "poison": .2})

    def test_catalogue_examples(self):
        from typed_resistance import CATALOGUE_COMPONENTS as m
        self.assertEqual(m["Mage", "Cinder Lance"], "fire")
        self.assertEqual(m["Druid", "Root Dart"], "nature")
        self.assertEqual(m["Shaman", "Storm Thread follow-up"], "lightning")
        self.assertEqual(m["Rogue", "Open Wound"], "physical")
        self.assertEqual(m["Rogue", "Stinging Vial"], "poison")
        self.assertEqual(m["Mage", "Rime Lance"], "frost")

    def test_vial_direct_poison_and_debuff(self):
        from rogue_sim import Rogue
        from rogue_calibration import enemy
        def case(armour,resists):
            p=Rogue(80,"Saboteur");p.gain(100);e=enemy(0)
            kinds=[]
            def sink(*args):self.fail("typed sink not used")
            def typed(e,n,kind):
                kinds.append(kind)
                n=mitigate([Component(kind,n)],armour,resists)[0][1]
                e.hp-=n
                return n
            sink.typed=typed
            self.assertTrue(p.apply(1,"Stinging Vial",e,[e],sink))
            self.assertEqual(kinds,["poison"])
            self.assertEqual(p.vial[e.id],25)
            self.assertEqual(p.dots,[])
            self.assertEqual(p.guile,75)
            return e.maximum-e.hp
        base=case(0,{})
        self.assertGreater(base,0)
        self.assertAlmostEqual(case(.75,{"fire":.25}),base)
        self.assertAlmostEqual(case(.75,{"poison":.25}),base*.75)

    def test_group_typed_isolation_and_baseline(self):
        from raid_encounter import simulate
        lineup={"tank0":"Bastion","priest0":"Mender","mage0_0":"Saboteur",
                "mage0_1":"Frostbinder","mage0_2":"Emberwright"}
        def run(**kwargs):return simulate(80,5,mode="full",mechanics="role",lineup=lineup,**kwargs)
        old=run()
        same=run(enemy_armour=.2,enemy_resistances=dict.fromkeys(("fire","frost","poison","nature","lightning"),.2))
        self.assertEqual(old["actor_damage"],same["actor_damage"])
        self.assertEqual(old["time"],same["time"])
        self.assertEqual(old["deaths"],same["deaths"])
        row=run(enemy_armour=.5,enemy_resistances={"poison":.25,"fire":.1})
        for kind,ratio in {"physical":.5,"poison":.25,"fire":.1,"frost":0.,"unclassified":.2}.items():
            self.assertGreater(row["typed_raw"][kind],0)
            self.assertAlmostEqual(row["typed_prevented"][kind],row["typed_raw"][kind]*ratio)
