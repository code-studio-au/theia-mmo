"""Isolated candidate attack-outcome fixture; never multiplies existing adapter rolls."""
from dataclasses import dataclass
import math

# Candidate only. Direct attacks use one landing roll and one conditional
# critical roll; periodic ticks have neither until explicitly authored.
CATEGORIES={"physical","magic","periodic_physical","periodic_magic","healing"}
@dataclass(frozen=True)
class Result:
    landed:bool
    critical:bool
    starting:float
    scaled:float
    mitigated:float
    absorbed:float
    effective:float
    excess:float
    resource_eligible:bool

def resolve(kind,amount,remaining,hit_roll=0,crit_roll=9999,hit_bonus=0.,crit_bonus=0.,armour=0.,resistance=0.,shield=0.):
    if kind not in CATEGORIES or any(not isinstance(x,(int,float)) or isinstance(x,bool) or not math.isfinite(x) or x<0 for x in (amount,remaining,armour,resistance,shield)):raise ValueError("invalid outcome amount")
    if any(type(r)!=int or not 0<=r<10000 for r in (hit_roll,crit_roll)):raise ValueError("invalid roll")
    if not -.04<=hit_bonus<=.04 or not -.08<=crit_bonus<=.08 or not 0<=armour<=.75 or not 0<=resistance<=.25:raise ValueError("invalid rating")
    physical=kind in ("physical","periodic_physical");magic=kind in ("magic","periodic_magic")
    if (armour and not physical) or (resistance and not magic) or (shield and kind=="healing"):raise ValueError("incompatible prevention")
    direct=kind in ("physical","magic")
    if direct and hit_roll>=round(10000*(.95+hit_bonus)):
        return Result(False,False,amount,0,0,0,0,0,False)
    critical=(direct or kind=="healing") and crit_roll<round(10000*(.10+crit_bonus))
    scaled=amount*(1.5 if critical else 1)
    floor=scaled*.20 if kind!="healing" else 0.
    reduced=max(floor,scaled*(1-armour-resistance))
    absorbed=min(shield,max(0.,reduced-floor))
    effective=min(remaining,reduced-absorbed)
    return Result(True,critical,amount,scaled,scaled-reduced,absorbed,effective,reduced-absorbed-effective,effective>0)

@dataclass(frozen=True)
class Roll:
    landed:bool
    critical:bool
    amount:float

def roll_site(owner,amount,kind,critical=True,legacy_crit=.05):
    """Replace an existing eligible site's roll; no mitigation/health applied here.

    The caller still owns target eligibility, actual damage, and resource awards.
    Explicit mode uses the candidate reference; legacy reproduces its RNG order.
    """
    if not getattr(owner,"explicit_outcomes",False):
        if kind!="healing" and owner.rng.random()<.05:return Roll(False,False,0.)
        crit=critical and owner.rng.random()<legacy_crit
        return Roll(True,crit,amount*(1.5 if crit else 1))
    gear=getattr(owner,"action_gear",None)
    hb=gear.hit_bonus if gear else 0.;cb=gear.crit_bonus if gear else 0.
    landing=owner.rng.randrange(10000) if kind!="healing" else 0
    # Only landed direct hits (or eligible heals) draw a critical roll.
    will_land=kind=="healing" or landing<round(10000*(.95+hb))
    crit_roll=owner.rng.randrange(10000) if will_land and critical else 9999
    r=resolve(kind,amount,max(1.,amount*2),landing,crit_roll,hb,cb)
    counts=getattr(owner,"outcome_counts",None)
    if counts is None:counts={};owner.outcome_counts=counts
    key="heal" if kind=="healing" else "direct" if critical else "landing_only"
    for label,inc in (("attempts",1),("landed",int(r.landed)),("criticals",int(r.critical))):
        counts[key+"_"+label]=counts.get(key+"_"+label,0)+inc
    return Roll(r.landed,r.critical,r.scaled)
