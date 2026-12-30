"""Opt-in PvE stress inputs and typed telemetry; no live balance authority."""
from dataclasses import dataclass,field
from collections import Counter
from types import SimpleNamespace
from random import Random
from combat_outcomes import level_roll
from damage_rules import DAMAGE_TYPES,DamagePart,rating_for_fraction,resolve
from warrior_sim import targets

SCHOOLS=tuple(sorted(DAMAGE_TYPES-{"physical"}))

@dataclass
class Stress:
    level:int
    gear:object
    name:str
    enemy_level:int
    pulls:int=1
    rest:int=0
    count:int=1
    hp_factor:float=1.
    incoming_parts:tuple=(("physical",1.),)
    enemy_resist:str|None=None
    player_resist:str|None=None
    raw:Counter=field(default_factory=Counter)
    prevented:Counter=field(default_factory=Counter)
    outgoing_raw:Counter=field(default_factory=Counter)
    outgoing_prevented:Counter=field(default_factory=Counter)

    def set_seed(self,seed):
        delta=self.enemy_level-self.level
        self.player_outcomes=SimpleNamespace(rng=Random(seed),explicit_outcomes=True,action_gear=self.gear,enemy_level_delta=delta,force_level_outcomes=self.name=="level_same")
        self.enemy_outcomes=SimpleNamespace(rng=Random(seed+7919),explicit_outcomes=True,enemy_level_delta=-delta,force_level_outcomes=self.name=="level_same")
        self.adapter_outcomes=Counter()
    def attack(self,school,n,critical=True):
        return level_roll(self.player_outcomes,n,"physical" if school=="physical" else "magic",critical=critical)
    def hostile_raw(self,school,n):
        return level_roll(self.enemy_outcomes,n,"physical" if school=="physical" else "magic").amount

    @property
    def enemy_hp(self):return targets(self.enemy_level)[1]*self.hp_factor
    @property
    def pressure(self):
        hp,_,ttk,_=targets(self.enemy_level)
        return .25*hp/ttk/.7*self.hp_factor

    def outgoing(self,school,n,exposure=0.,remaining=1e30):
        rating=rating_for_fraction(.45 if school==self.enemy_resist else .20,self.enemy_level,school)
        rows,_=resolve([DamagePart(school,n)],self.enemy_level,remaining,{school:rating},exposure=exposure)
        r=rows[0];self.outgoing_raw[school]+=r.raw;self.outgoing_prevented[school]+=r.rating_prevented
        return r.landed

    def incoming(self,school,n,armour):
        fraction=armour if school=="physical" else .10
        if school==self.player_resist:fraction=.45
        rating=rating_for_fraction(fraction,self.level,school)
        if school=="physical":rating*=self.gear.armour_ratio
        elif self.gear.resistance:
            rating+=rating_for_fraction(self.gear.resistance,self.level,school)
        rows,_=resolve([DamagePart(school,n)],self.level,1e30,{school:rating})
        r=rows[0];self.raw[school]+=r.raw;self.prevented[school]+=r.rating_prevented
        assert .2*n-1e-7<=r.landed<=n+1e-7
        return r.landed

    def report(self):
        return dict(incoming_raw=dict(self.raw),rating_prevented=dict(self.prevented),
                    outgoing_raw=dict(self.outgoing_raw),outgoing_prevented=dict(self.outgoing_prevented),
                    player_outcomes=dict(Counter(getattr(self.player_outcomes,"outcome_counts",{}))+self.adapter_outcomes),
                    enemy_outcomes=dict(getattr(self.enemy_outcomes,"outcome_counts",{})))
