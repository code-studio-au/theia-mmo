"""Focused arithmetic, prevention and group opt-in regression tests."""
import math
import unittest
from damage_rules import *
from equipment_sim import generate,ATTRS
from action_scaling import factor

class Tests(unittest.TestCase):
    def test_curve_knee_and_monotonic_returns(self):
        for level in (1,10,40,80):
            for kind in DAMAGE_TYPES:
                k=rating_scale(level,kind)
                self.assertEqual(reduction(0,level,kind),0)
                self.assertAlmostEqual(reduction(1.5*k,level,kind),.6)
                values=[reduction(k*i/100,level,kind) for i in range(1001)]
                self.assertTrue(all(0<=a<=b<=.8 for a,b in zip(values,values[1:])))
                slopes=[b-a for a,b in zip(values,values[1:])]
                self.assertTrue(all(a+1e-12>=b for a,b in zip(slopes,slopes[1:])))
                for f in (0,.2,.59,.60,.61,.75,.799):
                    self.assertAlmostEqual(reduction(rating_for_fraction(f,level,kind),level,kind),f)
                self.assertLessEqual(reduction(1e300,level,kind),.8)
        self.assertGreater(reduction(180,20,"fire"),reduction(180,80,"fire"))
        self.assertGreater(reduction(180,20,"physical"),reduction(180,80,"physical"))

    def test_penetration_and_exposure_only_matching_school(self):
        parts=(DamagePart("physical",100),DamagePart("fire",100),DamagePart("frost",100))
        ratings={k:rating_for_fraction(.6,80,k) for k in ("physical","fire","frost")}
        old,_=resolve(parts,80,1000,ratings)
        new,_=resolve(parts,80,1000,ratings,{"fire":Penetration(.3,30)},exposure=.14)
        self.assertGreater(new[0].landed,old[0].landed)
        self.assertGreater(new[1].landed,old[1].landed)
        self.assertEqual(new[2],old[2])
        zero,_=resolve(parts,80,1000,ratings,{"fire":Penetration(.6,1e9)})
        self.assertEqual(zero[1].landed,100)

    def test_school_modifiers_dedup_group_and_cap(self):
        m=Modifier("talent-fire",("fire","elemental","periodic"),.1)
        self.assertAlmostEqual(outgoing_multiplier("fire",(m,m),"periodic"),1.1)
        self.assertAlmostEqual(outgoing_multiplier("frost",(m,)),1.1)
        self.assertEqual(outgoing_multiplier("shadow",(m,)),1)
        self.assertAlmostEqual(outgoing_multiplier("fire",(m,Modifier("gear",("fire",),.2))),1.3)
        self.assertEqual(outgoing_multiplier("fire",(Modifier("a",("all",),1),Modifier("b",("fire",),1))),2)
        self.assertAlmostEqual(outgoing_multiplier("fire",(Modifier("a",("all",),-.8),Modifier("b",("fire",),-.8))),.2)
        with self.assertRaises(ValueError):outgoing_multiplier("fire",(m,Modifier("talent-fire",("fire",),.2)))

    def test_periodic_snapshot_and_current_defence(self):
        m=Modifier("burn",("fire","elemental"),.1)
        tick=snapshot(DamagePart("fire",20,"periodic"),(m,m))
        self.assertAlmostEqual(tick.raw,22)
        first,_=resolve((tick,),80,1000)
        later,_=resolve((tick,),80,1000,{"fire":rating_for_fraction(.25,80,"fire")})
        self.assertAlmostEqual(first[0].landed,22)
        self.assertAlmostEqual(later[0].landed,16.5)
        with self.assertRaises(ValueError):resolve((tick,),80,1000,modifiers=(m,))
        with self.assertRaises(ValueError):snapshot(tick,(m,))

    def test_guard_block_barrier_floor_and_overkill(self):
        parts=(DamagePart("physical",100),DamagePart("fire",100))
        rows,pools=resolve(parts,80,25,{"physical":rating_for_fraction(.5,80,"physical")},
                           guards=(.5,.5),block=100,barriers=(Barrier("ward",1000),))
        self.assertAlmostEqual(sum(r.landed for r in rows),40)
        self.assertAlmostEqual(sum(r.health_lost for r in rows),25)
        self.assertAlmostEqual(sum(r.overkill for r in rows),15)
        self.assertAlmostEqual(pools["ward"],995)
        for row in rows:
            self.assertAlmostEqual(row.raw,row.rating_prevented+row.guard_prevented+row.blocked+row.absorbed+row.landed)
            self.assertGreaterEqual(row.landed,row.raw*.2-1e-10)
        # Physical periodic damage cannot use a direct-attack block.
        rows,_=resolve((snapshot(DamagePart("physical",100,"periodic")),),80,100,block=100)
        self.assertEqual(rows[0].blocked,0)

    def test_immunity_scope_boundaries_no_chain_or_catchup(self):
        i=Immunity()
        self.assertTrue(i.activate(8,20,{"fire"}))
        self.assertFalse(i.activate(9,12))
        self.assertFalse(i.activate(28,20))
        ward=Barrier("ward",100)
        parts=(DamagePart("fire",20,"periodic"),DamagePart("poison",20,"periodic"))
        hits=[]
        for t in (7,8,16,27,28,36):
            rows,pools=resolve(parts,80,1000,barriers=(ward,),immunity=i,t=t)
            hits.append(rows[0].immune)
            if 8<=t<28:
                self.assertEqual(rows[0].landed,0)
                self.assertEqual(rows[0].absorbed,0)
                self.assertAlmostEqual(pools["ward"],84)
            self.assertGreater(rows[1].landed,0)
        self.assertEqual(hits,[0,20,20,20,0,0])
        self.assertTrue(i.activate(8+IMMUNITY_COOLDOWN,12))
        with self.assertRaises(ValueError):i.activate(999,21)

    def test_invalid_inputs(self):
        for v in (-1,float("inf"),float("nan"),True):
            with self.assertRaises(ValueError):reduction(v,80,"fire")
        with self.assertRaises(ValueError):Penetration(.61)
        with self.assertRaises(ValueError):resolve((DamagePart("fire",100),),80,100,{"ice":1,"frost":2})
        with self.assertRaises(ValueError):resolve((DamagePart("fire",100),),80,100,barriers=(Barrier("a",10),Barrier("a",20)))
        with self.assertRaises(ValueError):rating_for_fraction(.8,80,"fire")

    def test_group_rated_profile_and_immune_accounting(self):
        from raid_encounter import simulate
        events={"cast":"fire","hazard":"frost","pulse":"poison","enrage":"lightning"}
        opts={"enemy":{"physical":100,"fire":80},"players":{"tank0":{"physical":1e8,"poison":1e8}},
              "modifiers":{"mage0_0":(Modifier("ember",("fire","elemental"),.1),)},
              "penetration":{"mage0_0":{"fire":Penetration(.1,5)}},
              "immunities":{"tank0":((8,20,DAMAGE_TYPES),(9,20,DAMAGE_TYPES),(28,20,DAMAGE_TYPES))}}
        r=simulate(80,5,mode="full",mechanics="role",rating_rules=opts,encounter_damage_types=events)
        self.assertTrue(r["rated_rules"])
        self.assertEqual(r["immune_activations"]["tank0"],1)
        self.assertEqual(r["immune_rejections"]["tank0"],2)
        self.assertGreater(r["immune_events"]["tank0"],0)
        for a,kinds in r["incoming_by_type"].items():
            for k,raw in kinds.items():
                ordinary=raw-r["immune_by_type"][a].get(k,0.)
                self.assertLessEqual(r["incoming_prevented"][a].get(k,0.),.8*ordinary+1e-6)
        self.assertEqual(r,simulate(80,5,mode="full",mechanics="role",rating_rules=opts,encounter_damage_types=events))

    def test_fixed_gear_elective_tradeoffs(self):
        for path in ("Breaker","Emberwright"):
            base=generate(80,path,elective_allocation="balanced")
            builds=[generate(80,path,elective_allocation=a) for a in ATTRS+("unspent","recommended")]
            self.assertTrue(all(x.items==base.items and x.armour_ratio==base.armour_ratio and x.resistance==base.resistance for x in builds))
            self.assertEqual(sum(dict(builds[5].elective).values()),0)
            self.assertGreater(builds[2].health_bonus,builds[0].health_bonus)
            self.assertTrue(all(factor(x,"physical")>0 for x in builds))
            if path=="Breaker":self.assertGreater(factor(builds[0],"physical"),factor(builds[2],"physical"))
            else:self.assertGreater(factor(builds[3],"magic"),factor(builds[2],"magic"))

    def test_energy_vulnerability_only_arcane_in_rated_mode(self):
        from warlock_sim import Warlock
        from rogue_calibration import enemy
        def case(ability,scoped,marked):
            p=Warlock(80,"Ruinweaver");e=enemy(0)
            if marked:p.vulnerable[e.id]=100
            def sink(e,n):return n
            sink.school_scoped=scoped
            return p.strike(1,e,100,sink,ability=ability)
        for ability in ("Ruin Bolt","Cinder Hex","Dread Thread","Pact Spark"):
            base=case(ability,True,False)
            self.assertAlmostEqual(case(ability,True,True),base*(1.12 if ability=="Ruin Bolt" else 1))
            self.assertAlmostEqual(case(ability,False,True),base*1.12)

    def test_flat_power_provenance_no_double_dip(self):
        separate=(PowerTerm(frozenset({"spell_power"}),80,.5),
                  PowerTerm(frozenset({"fire_bonus"}),20,.5))
        derived=PowerTerm(frozenset({"spell_power","fire_bonus"}),100,.5)
        self.assertEqual(rank_budget(100,separate),150)
        self.assertEqual(rank_budget(100,(derived,)),150)
        with self.assertRaises(ValueError):rank_budget(100,(derived,*separate))
        self.assertEqual(rank_budget(100,(PowerTerm(frozenset({"venom_bonus"}),0,1),)),100)
