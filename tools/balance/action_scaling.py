"""Opt-in per-action candidate scaling. No live combat, new outcomes or catalogue ranks."""
from warrior_sim import targets

def factor(gear,kind):
    if gear is None:return 1.
    if kind not in ("physical","magic","healing","companion_physical","companion_magic"):raise ValueError("invalid action stat source")
    if gear.quality=="standard" and gear.allocation=="balanced" and gear.items[0].level==gear.level:return 1.
    raw=targets(gear.level)[3]
    if kind in ("physical","companion_physical"):return (gear.weapon_dps+gear.attack_power/14)/(.45*raw)
    return gear.spell_power/(.8*raw)

def component(owner,kind):
    return factor(getattr(owner,"action_gear",None),kind)

def outcome(gear):
    if gear is None:return 1.
    return (.95+gear.hit_bonus)/.95*(1+.5*(.10+gear.crit_bonus))/1.05

def warrior_stats(owner):
    raw=targets(owner.level)[3];g=getattr(owner,"action_gear",None)
    if g is None or factor(g,"physical")==1:return .30*raw,.15*raw*14
    return g.weapon_dps,g.attack_power
