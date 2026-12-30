"""Provisional equipment/stat budget for balance tests, never runtime authority."""
from dataclasses import dataclass,asdict
from warrior_sim import targets
from mage_sim import maxmana

ATTRS=("strength","agility","stamina","intellect","spirit")
QUALITIES={"worn":.70,"standard":1.,"fine":1.30,"exceptional":1.60}
# All slot weights sum to 100. These are abstract budget lots, not inventory schema.
SLOTS={"head":12,"chest":20,"hands":8,"legs":16,"feet":8,"main_hand":22,"off_hand":8,"accessory":6}
PHYSICAL={"Bastion","Breaker","Skirmisher","Dawnsworn","Oathguard","Nightblade","Cutthroat","Saboteur","Longsight","Beastwarden","Trailkeeper","Wildheart","Ironhide","Stoneward"}
AGILE={"Nightblade","Cutthroat","Saboteur","Longsight","Beastwarden","Trailkeeper","Wildheart","Skirmisher"}
WEAPON_PATHS={"Bastion","Breaker","Skirmisher","Oathguard","Dawnsworn","Lightwarden","Nightblade","Cutthroat","Saboteur","Longsight","Beastwarden","Trailkeeper","Stoneward"}
TANKS={"Bastion","Oathguard","Ironhide"}
HEALERS={"Mender","Sanctuary","Lightwarden","Spiritweaver","Grovekeeper"}
PATHS=PHYSICAL|HEALERS|{"Emberwright","Frostbinder","Arcanist","Penitent","Bonecaller","Plaguewright","Mortuary","Binder","Hexwright","Ruinweaver","Stormcaller"}
BUILDS=("balanced","offense","durability","endurance","guard","sustain","hybrid")
def split(path,build):
    primary="agility" if path in AGILE else "strength" if path in PHYSICAL else "intellect"
    if build=="guard":return {primary:.35,"stamina":.65}
    if build=="sustain":return {"intellect":.45,"stamina":.15,"spirit":.40}
    if build=="hybrid":
        v={"intellect":.30,"stamina":.15,"spirit":.10};v[primary]=v.get(primary,0)+.45;return v
    if build=="offense":return {primary:.80,"stamina":.20}
    if build=="durability":return {primary:.15,"stamina":.70,"spirit":.15}
    if build=="endurance":return {primary:.25,"stamina":.20,"spirit":.55}
    if path in TANKS:return {primary:.50,"stamina":.50}
    if path in PHYSICAL:return {primary:.65,"stamina":.35}
    return {"intellect":.50,"stamina":.25,"spirit":.25}
def distribute(total,weights):
    # Largest-remainder apportionment, stable tie-break; no rounding budget creation.
    vals={k:int(total*v/sum(weights.values())) for k,v in weights.items()}
    for k in sorted(weights,key=lambda k:(-(total*weights[k]/sum(weights.values())-vals[k]),k))[:total-sum(vals.values())]:vals[k]+=1
    return vals

@dataclass(frozen=True)
class Item:
    slot:str
    level:int
    quality:str
    budget:int
    attributes:tuple
    precision:int
    critical:int
    armour:float
    resistance:float
    weapon_dps:float=0.
    weapon_speed:float=0.
    weapon_min:float=0.
    weapon_max:float=0.

@dataclass(frozen=True)
class Build:
    path:str
    level:int
    quality:str
    allocation:str
    items:tuple
    elective:tuple
    health_bonus:float
    mana_bonus:float
    damage_factor:float
    heal_factor:float
    regen_delta:float
    armour_ratio:float
    resistance:float
    weapon_dps:float
    weapon_speed:float
    attack_power:float
    spell_power:float
    hit_bonus:float
    crit_bonus:float
    elective_allocation:str|None=None
    def report(self):return asdict(self)

def generate(level,path,quality="standard",allocation="balanced",item_level=None,weapon_speed=None,elective_allocation=None):
    if type(level)!=int or not 1<=level<=80 or path not in PATHS or quality not in QUALITIES or allocation not in BUILDS:raise ValueError("invalid gear build")
    ilvl=level if item_level is None else item_level
    if type(ilvl)!=int or not 1<=ilvl<=level:raise ValueError("item level outside character gate")
    hp,_,_,raw=targets(level)
    _,_,_,item_raw=targets(ilvl)
    base_budget=12+2*ilvl
    total=round(base_budget*QUALITIES[quality])
    slot_points=distribute(total,SLOTS)
    rating_scale=20+2*level
    # Neutral weapon speed matches the existing Warrior clocks; other adapters use average DPS only.
    if weapon_speed is not None and (path not in WEAPON_PATHS or not isinstance(weapon_speed,(int,float)) or isinstance(weapon_speed,bool) or not 1.5<=weapon_speed<=3.5 or weapon_speed*4!=round(weapon_speed*4)):raise ValueError("unsupported candidate weapon speed")
    speed=3. if path in {"Breaker","Dawnsworn"} else 2.
    if weapon_speed is not None:speed=float(weapon_speed)
    items=[]
    for slot,points in slot_points.items():
        frac=SLOTS[slot]/100
        sec=round(points*.20)
        primary=distribute(points-sec,split(path,allocation))
        if allocation=="durability":precision=critical=0;resist=sec
        elif allocation=="guard":resist=sec//2;precision=sec-resist;critical=0
        else:precision=sec//2;critical=sec-precision;resist=0
        # Durability build invests the same secondary budget in resistance instead.
        arm=(40+8*ilvl)*frac*QUALITIES[quality] if slot not in ("main_hand","accessory") else 0.
        weapon=.30*item_raw*QUALITIES[quality] if slot=="main_hand" else 0.
        items.append(Item(slot,ilvl,quality,points,tuple(sorted(primary.items())),precision,critical,arm,resist,weapon,speed if weapon else 0.,.9*weapon*speed,1.1*weapon*speed))
    points=2*(level-1)
    if elective_allocation is None:elective=distribute(points,split(path,allocation))
    elif elective_allocation=="unspent":elective={}
    elif elective_allocation in ATTRS:elective={elective_allocation:points}
    elif elective_allocation in ("balanced","recommended"):
        recommended="guard" if path in TANKS else "sustain" if path in HEALERS else "offense"
        elective=distribute(points,split(path,"balanced" if elective_allocation=="balanced" else recommended))
    else:raise ValueError("unknown elective allocation")
    def aggregate(items,elective):
        stats={k:elective.get(k,0)+sum(dict(i.attributes).get(k,0) for i in items) for k in ATTRS}
        return stats,sum(i.precision for i in items),sum(i.critical for i in items),sum(i.armour for i in items),sum(i.resistance for i in items)
    st,pr,cr,arm,res=aggregate(items,elective)
    # Anchor to the exact standard balanced case to preserve prior reference budgets.
    ref_slots=distribute(12+2*level,SLOTS)
    ref_items=[]
    for slot,points in ref_slots.items():
        sec=round(points*.20);frac=SLOTS[slot]/100
        ref_items.append(Item(slot,level,"standard",points,tuple(sorted(distribute(points-sec,split(path,"balanced")).items())),sec//2,sec-sec//2,(40+8*level)*frac if slot not in ("main_hand","accessory") else 0.,0.))
    ref,rpr,rcr,rarm,rres=aggregate(ref_items,distribute(2*(level-1),split(path,"balanced")))
    delta={k:st[k]-ref[k] for k in ATTRS}
    # Existing Warrior candidate: 1 AP/STR, .5 AP/AGI; Rogue/Ranger AGI treated as primary AP candidate.
    ap=max(0,.15*raw*14+delta["strength"]*(.5 if path in AGILE else 1)+delta["agility"]*(1 if path in AGILE else .5))
    sp=max(0,.8*raw+.35*delta["intellect"])
    weapon=sum(i.weapon_dps for i in items)
    # Differential expected hit/critical only; no extra rolls or proc/resource awards.
    hb=max(-.04,min(.04,(pr-rpr)/rating_scale*.10))
    cb=max(-.08,min(.08,(cr-rcr)/rating_scale*.20))
    outcome=(.95+hb)/.95*(1+.5*(.10+cb))/1.05
    # Explicit rank-base + stat contribution sensitivity, not full ability coefficient adoption.
    physical=(weapon+ap/14)/(.45*raw)
    magic=sp/(.8*raw)
    damage=(.55+.45*(physical if path in PHYSICAL else magic))*outcome
    if quality=="standard" and allocation=="balanced" and ilvl==level and elective_allocation in (None,"balanced"):damage=1.
    healing=.55+.45*magic
    resistance=max(0,min(.25,.6*(res-rres)/rating_scale))
    return Build(path,level,quality,allocation,tuple(items),tuple(sorted(elective.items())),
                 5*delta["stamina"],4*delta["intellect"],damage,healing,
                 max(-.005,min(.015,.00004*delta["spirit"])),arm/rarm,resistance,weapon,speed,ap,sp,hb,cb,elective_allocation)

def physical_reduction(old,ratio):
    # Invert baseline rating fraction; scale rating, never stack a second reduction.
    if not 0<=old<1 or ratio<0:raise ValueError("invalid rating")
    if ratio==1:return old
    odds=old/(1-old)*ratio
    return min(.75,odds/(1+odds))
