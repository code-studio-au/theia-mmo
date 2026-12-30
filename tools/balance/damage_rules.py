"""Theia candidate second-generation combat arithmetic; offline, not runtime authority."""
from dataclasses import dataclass, field
import math
from typed_resistance import DAMAGE_TYPES, canonical_type

FLOOR=.20
ELEMENTAL=frozenset(("fire","frost","lightning","nature"))
TICKS_PER_SECOND=4
IMMUNITY_COOLDOWN=90*TICKS_PER_SECOND
MAX_IMMUNITY=5*TICKS_PER_SECOND

def finite(value, low=0., high=math.inf):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not low<=value<=high:
        raise ValueError("invalid numeric input")
    return float(value)

def rating_scale(level,school):
    if type(level) is not int or not 1<=level<=80:raise ValueError("invalid defender level")
    return (40+8*level) if canonical_type(school)=="physical" else (20+2*level)

def reduction(rating,level,school):
    """Soft knee 60%, continuous slope, asymptotic 80% ordinary reduction."""
    x=finite(rating)/rating_scale(level,school)
    if x<=1.5:return x/(1+x)
    return .60+.20*(-math.expm1(-.8*(x-1.5)))

def rating_for_fraction(fraction,level,school):
    """Diagnostic inverse used to anchor former fixture baselines."""
    f=finite(fraction,0,.80)
    if f==.80:raise ValueError("80% is an asymptote, not a finite rating")
    x=f/(1-f) if f<=.6 else 1.5-math.log1p(-(f-.6)/.2)/.8
    return x*rating_scale(level,school)

def school_values(values):
    out={}
    for key,value in (values or {}).items():
        school=canonical_type(key)
        if school in out:raise ValueError("duplicate school")
        out[school]=finite(value)
    return out

@dataclass(frozen=True)
class Penetration:
    percent:float=0.
    flat:float=0.
    def __post_init__(self):
        finite(self.percent,0,.60);finite(self.flat)
    def apply(self,rating):
        return max(0.,finite(rating)*(1-self.percent)-self.flat)

@dataclass(frozen=True)
class Modifier:
    source_id:str
    tags:tuple
    bonus:float
    def __post_init__(self):
        if not isinstance(self.source_id,str) or not self.source_id:raise ValueError("missing modifier id")
        if not self.tags or any(tag not in DAMAGE_TYPES|{"all","elemental","direct","periodic","companion"} for tag in self.tags):
            raise ValueError("invalid modifier tag")
        finite(self.bonus,-.8,1.)

def outgoing_multiplier(kind,modifiers=(),delivery="direct",companion=False):
    """All matching tags form one additive bucket; a source ID counts once."""
    school=canonical_type(kind)
    if delivery not in ("direct","periodic","channel"):raise ValueError("invalid damage delivery")
    tags={"all",school}
    if delivery in ("direct","periodic"):tags.add(delivery)
    if school in ELEMENTAL:tags.add("elemental")
    if companion:tags.add("companion")
    unique={}
    for m in modifiers:
        if m.source_id in unique and m!=unique[m.source_id]:raise ValueError("conflicting modifier identity")
        unique[m.source_id]=m
    bonus=math.fsum(m.bonus for m in unique.values() if tags.intersection(m.tags))
    return 1+max(-.8,min(1.,bonus))

@dataclass(frozen=True)
class DamagePart:
    school:str
    raw:float
    delivery:str="direct"
    companion:bool=False
    source_resolved:bool=False
    def __post_init__(self):
        canonical_type(self.school);finite(self.raw)
        if self.delivery not in ("direct","periodic","channel"):raise ValueError("invalid delivery")

def snapshot(part,modifiers=()):
    """Return a raw-to-defender component; never apply source effects to a snapshot again."""
    if part.source_resolved:raise ValueError("snapshot already resolved at source")
    return DamagePart(canonical_type(part.school),part.raw*outgoing_multiplier(part.school,modifiers,part.delivery,part.companion),part.delivery,part.companion,True)

@dataclass
class Immunity:
    start:int=-1
    end:int=-1
    next_ready:int=0
    schools:frozenset=field(default_factory=frozenset)
    def activate(self,t,duration,schools=DAMAGE_TYPES):
        if type(t) is not int or t<0 or type(duration) is not int or not 1<=duration<=MAX_IMMUNITY:raise ValueError("invalid immunity interval")
        kinds=frozenset(canonical_type(k) for k in schools)
        if not kinds:raise ValueError("empty immunity scope")
        if t<self.next_ready or t<self.end:return False
        self.start=t;self.end=t+duration;self.next_ready=t+IMMUNITY_COOLDOWN;self.schools=kinds
        return True
    def covers(self,t,school):
        return self.start<=t<self.end and canonical_type(school) in self.schools

@dataclass(frozen=True)
class Barrier:
    source_id:str
    capacity:float
    schools:frozenset=DAMAGE_TYPES
    priority:int=0
    def __post_init__(self):
        if not self.source_id or type(self.priority) is not int or not self.schools or not self.schools<=DAMAGE_TYPES:raise ValueError("invalid barrier")
        finite(self.capacity)

@dataclass(frozen=True)
class Breakdown:
    school:str
    raw:float
    immune:float
    rating_prevented:float
    guard_prevented:float
    blocked:float
    absorbed:float
    landed:float
    health_lost:float
    overkill:float

def resolve(parts,level,remaining,ratings=None,penetration=None,modifiers=(),guards=(),block=0.,barriers=(),immunity=None,t=0,exposure=0.):
    """One event: stable component order, one health debit budget, shared finite pools.
    Parts marked source_resolved already contain their source modifiers.
    """
    remaining=finite(remaining); ratings=school_values(ratings); penetration=penetration or {}
    mods=tuple(modifiers); block=finite(block);exposure=finite(exposure,0,1)
    pens={}
    for k,v in penetration.items():
        k=canonical_type(k)
        if k in pens or not isinstance(v,Penetration):raise ValueError("invalid penetration")
        pens[k]=v
    guard_factor=math.prod(1-finite(g,0,.8) for g in guards)
    bs=sorted(barriers,key=lambda b:(b.priority,b.source_id))
    pools={b.source_id:b.capacity for b in bs}
    if len(pools)!=len(bs):raise ValueError("duplicate barrier id")
    rows=[]
    for part in parts:
        school=canonical_type(part.school)
        raw=finite(part.raw)
        if part.source_resolved:
            if mods:raise ValueError("cannot reapply source modifiers to snapshot")
        else:raw=finite(raw*outgoing_multiplier(school,mods,part.delivery,part.companion))
        if immunity is not None and immunity.covers(t,school):
            rows.append(Breakdown(school,raw,raw,0.,0.,0.,0.,0.,0.,0.));continue
        floor=raw*FLOOR
        rating=ratings.get(school,0.)*(1-exposure if school=="physical" else 1)
        rating=pens.get(school,Penetration()).apply(rating)
        after=max(floor,raw*(1-reduction(rating,level,school)))
        guarded=max(floor,after*guard_factor)
        used_block=min(block,max(0.,guarded-floor)) if school=="physical" and part.delivery=="direct" else 0.
        block-=used_block
        value=guarded-used_block; absorbed=0.
        for b in bs:
            if school in b.schools:
                used=min(pools[b.source_id],max(0.,value-floor))
                pools[b.source_id]-=used;value-=used;absorbed+=used
        lost=min(remaining,value);remaining-=lost
        rows.append(Breakdown(school,raw,0.,raw-after,after-guarded,used_block,absorbed,value,lost,value-lost))
    return tuple(rows),pools

@dataclass(frozen=True)
class PowerTerm:
    """A coefficient's non-overlapping stat provenance (raw or derived)."""
    origins:frozenset
    value:float
    coefficient:float
    def __post_init__(self):
        if not self.origins or any(not isinstance(x,str) or not x for x in self.origins):
            raise ValueError("missing stat provenance")
        finite(self.value);finite(self.coefficient)

def rank_budget(base,terms):
    """Rank base plus each separately authored, non-duplicated power source."""
    total=finite(base);seen=set()
    for term in terms:
        if seen.intersection(term.origins):raise ValueError("overlapping power sources")
        seen.update(term.origins)
        total=finite(total+term.value*term.coefficient)
    return total
