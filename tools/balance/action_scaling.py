"""Opt-in per-action candidate scaling. No live combat, new outcomes or catalogue ranks."""
from warrior_sim import targets

def factor(gear,kind):
    if gear is None:return 1.
    if kind not in ("physical","magic","healing","companion_physical","companion_magic"):raise ValueError("invalid action stat source")
    if gear.quality=="standard" and gear.allocation=="balanced" and gear.items[0].level==gear.level and gear.elective_allocation in (None,"balanced"):return 1.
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


def weapon_ticks(owner,default=8):
    gear=getattr(owner,"action_gear",None)
    return round(gear.weapon_speed*4) if gear is not None else default

def weapon_ratio(owner,default=8):
    return weapon_ticks(owner,default)/default

def record_auto(owner,t,landed):
    owner.auto_attempts=getattr(owner,"auto_attempts",0)+1
    owner.auto_landed=getattr(owner,"auto_landed",0)+int(landed)
    owner.auto_last=t
