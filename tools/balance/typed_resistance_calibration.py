"""Regression fixture for catalogue-aligned damage resistance isolation."""
import unittest
from typed_resistance import Component, mitigate, DAMAGE_TYPES

class Tests(unittest.TestCase):
    def test_mixed_physical_fire(self):
        self.assertEqual(mitigate([Component("physical", 100), Component("fire", 100)], .5, {"fire": .25}),
                         (("physical", 50, 50), ("fire", 75, 25)))
    def test_poison_is_not_magic(self):
        self.assertEqual(mitigate([Component("venom", 100)], .75, {"fire": .25, "poison": .1}),
                         (("poison", 90, 10),))
    def test_each_type_independent(self):
        for kind in sorted(DAMAGE_TYPES-{"physical"}):
            rows = mitigate([Component(c, 100) for c in sorted(DAMAGE_TYPES-{"physical"})], .75, {kind: .25})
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
        same=run(enemy_armour=.2,enemy_resistances=dict.fromkeys(DAMAGE_TYPES-{"physical"},.2))
        self.assertEqual(old["actor_damage"],same["actor_damage"])
        self.assertEqual(old["time"],same["time"])
        self.assertEqual(old["deaths"],same["deaths"])
        row=run(enemy_armour=.5,enemy_resistances={"poison":.25,"fire":.1})
        for kind,ratio in {"physical":.5,"poison":.25,"fire":.1,"frost":0.,"arcane":0.}.items():
            self.assertGreater(row["typed_raw"][kind],0)
            self.assertAlmostEqual(row["typed_prevented"][kind],row["typed_raw"][kind]*ratio)

    def test_catalogue_every_family_accounted_for(self):
        from pathlib import Path
        from typed_resistance import CATALOGUE_COMPONENTS,UNRESOLVED_DAMAGE,NON_DAMAGE_FAMILIES,HYBRID_FAMILIES,INHERITED_FAMILIES,catalogue_label
        root=Path(__file__).resolve().parents[2]/"docs/gameplay/classes"
        self.assertEqual(len(NON_DAMAGE_FAMILIES),10)
        total=0
        for cls,no in NON_DAMAGE_FAMILIES.items():
            p=root/(cls.upper()+"_V1.md")
            rows=[line.split("|") for line in p.read_text().splitlines()
                  if line.startswith("| ") and line.split("|")[1].strip().isdigit()]
            authored={row[2].strip() for row in rows}
            self.assertEqual(len(rows),len(authored),cls)
            for row in rows:
                self.assertEqual(len(row),9)
                self.assertEqual(row[-2].strip(),catalogue_label(cls,row[2].strip()))
            mapped={n for c,n in CATALOGUE_COMPONENTS if c==cls and n not in {"Storm Thread follow-up","construct autoattack","manifestation autoattack"}}
            hybrid={n for c,n in HYBRID_FAMILIES if c==cls}
            inherited=set(INHERITED_FAMILIES.get(cls,()))
            pending=set(UNRESOLVED_DAMAGE.get(cls,()))
            self.assertEqual(len(authored),len(mapped)+len(hybrid)+len(inherited)+len(no),cls)
            self.assertEqual(authored,mapped|hybrid|inherited|set(no),cls)
            self.assertFalse(pending,cls)
            total+=len(authored)
        self.assertEqual(total,250)

    def test_storm_thread_mixed_component(self):
        from shaman_sim import Shaman
        from rogue_calibration import enemy
        def run(marked):
            p=Shaman(80,"Stormcaller")
            e=enemy(0)
            if marked:p.marks[e.id]=100
            events=[]
            def sink(e,n):self.fail("untyped sink")
            def typed(e,n,kind):events.append(((kind,n),));return n
            def mixed(e,parts):events.append(parts);return sum(n for _,n in parts)
            sink.typed=typed;sink.mixed=mixed
            total=p.strike(1,"Thunder Needle",e,100,sink)
            self.assertEqual(len(events),1)
            return total,events[0]
        base,components=run(False)
        self.assertEqual(components,(("lightning",base),))
        total,components=run(True)
        self.assertAlmostEqual(total,base*1.15)
        self.assertEqual(components[0],("lightning",base))
        self.assertEqual(components[1][0],"lightning")
        self.assertAlmostEqual(components[1][1],base*.15)

    def test_exposure_changes_rating_not_raw_damage(self):
        from typed_resistance import exposed_armour
        self.assertEqual(exposed_armour(0,.14),0)
        self.assertAlmostEqual(1-exposed_armour(.2,.14),1/(1+.25*(1-.14)))
        self.assertLess(exposed_armour(.75,.14),.75)

    def test_incoming_profiles_isolate_and_cap(self):
        from raid_encounter import simulate
        lineup={"tank0":"Bastion","priest0":"Mender","mage0_0":"Stormcaller",
                "mage0_1":"Saboteur","mage0_2":"Frostbinder"}
        r=simulate(80,5,mode="full",mechanics="role",lineup=lineup,coordinated=False,
                   enemy_armour=.2,enemy_resistances={"lightning":.25},
                   player_resistances={"mage0_0":{"poison":.15,"fire":.25}},
                   encounter_damage_types={"cast":"fire","hazard":"frost","pulse":"poison","enrage":"lightning"})
        self.assertGreater(r["typed_raw"]["lightning"],0)
        self.assertAlmostEqual(r["typed_prevented"]["lightning"],r["typed_raw"]["lightning"]*.25)
        seen=set()
        for a,kinds in r["incoming_by_type"].items():
            for k,raw in kinds.items():
                seen.add(k)
                if k!="physical":
                    ratio={"poison":.15,"fire":.25}.get(k,0) if a=="mage0_0" else 0
                    self.assertAlmostEqual(r["incoming_resisted"][a][k],raw*ratio)
                self.assertLessEqual(r["incoming_prevented"][a][k],raw*.8+1e-6)
        self.assertTrue({"physical","poison","fire","frost"}<=seen,seen)

    def test_personal_absorbs_respect_original_floor(self):
        from warlock_sim import Warlock
        from necromancer_sim import Necromancer
        from ranger_sim import Ranger
        for p in (Warlock(80,"Binder"),Necromancer(80,"Bonecaller")):
            p.ward=(100,100)
            self.assertEqual(p.absorb(1,25,20),5)
            self.assertEqual(p.ward[0],95)
        p=Ranger(80,"Beastwarden");p.guard=100;p.pet_hp=100
        self.assertEqual(p.protect(1,25,20),5)
        self.assertEqual(p.pet_hp,95)

    def test_invalid_incoming_profiles(self):
        from raid_encounter import simulate
        for kwargs in ({"player_resistances":{"missing":{"fire":.1}}},
                       {"player_resistances":{"tank0":{"fire":.5}}},
                       {"encounter_damage_types":{"cast":"magic"}},
                       {"encounter_damage_types":{"hazard":"physical"}},
                       {"encounter_damage_types":{"unknown":"fire"}}):
            with self.assertRaises(ValueError):simulate(80,5,**kwargs)

    def test_radiant_edge_budget(self):
        from typed_resistance import deliver_hybrid
        events=[]
        def sink(e,n,*args):self.fail("expected mixed resolver")
        def mixed(e,parts,*args):
            events.append(parts)
            return sum(x[1] for x in parts)
        sink.mixed=mixed
        self.assertEqual(deliver_hybrid(sink,None,100,"Paladin","Radiant Edge"),100)
        self.assertEqual(events,[(("physical",60),("radiant",40))])
        rows=mitigate([Component(k,v) for k,v in events[0]],.5,{"radiant":.25})
        self.assertEqual(sum(r[1] for r in rows),60)

    def test_consumed_curse_retains_school(self):
        from warlock_sim import Warlock,Curse
        from rogue_calibration import enemy
        p=Warlock(80,"Hexwright");e=enemy(0)
        p.gain_charge(0,5)
        p.curses.append(Curse(e,"Dread Thread",20,3,12))
        events=[]
        def sink(e,n):self.fail("expected mixed damage")
        def mixed(e,parts):
            events.append(parts);return sum(n for _,n in parts)
        sink.mixed=mixed
        self.assertTrue(p.apply(1,"Final Inscription",e,[e],sink))
        self.assertEqual(len(events),1)
        self.assertEqual([k for k,n in events[0]],["shadow","psychic"])
        self.assertAlmostEqual(events[0][1][1],42)
        self.assertFalse(p.curses)

    def test_new_schools_distinct(self):
        from typed_resistance import CATALOGUE_COMPONENTS as m
        self.assertEqual(m["Mage","Arc Spark"],"arcane")
        self.assertEqual(m["Necromancer","Rotting Sigil"],"necrotic")
        self.assertEqual(m["Warlock","Dread Thread"],"psychic")
        self.assertEqual(m["Warlock","Lingering Brand"],"shadow")
        self.assertEqual(m["Priest","Lifeward Bolt"],"radiant")
        self.assertEqual(m["Ranger","Thornline Trap"],"physical")
        self.assertEqual(m["Necromancer","Bone Splinter"],"physical")
        self.assertEqual(m["Rogue","Stinging Vial"],"poison")
