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
