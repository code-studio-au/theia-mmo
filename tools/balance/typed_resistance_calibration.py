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
        self.assertNotIn(("Rogue", "Stinging Vial"), m)
