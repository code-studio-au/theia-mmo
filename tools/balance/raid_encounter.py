"""Exploratory five-player dungeon and multi-party boss fixture.
Uses real Priest/consumable/threat adapters; subset Warrior/Mage rotations.
No runtime party or boss authority, no final raid sizes.
"""
from dataclasses import dataclass,field
from fractions import Fraction as F
from collections import Counter
import itertools, statistics, unittest, random, math
from mage_encounter import D,COSTS
from mage_sim import targets,maxmana,roundhalf
from warrior_sim import rank_base
from priest_sim import Priest
from paladin_sim import Paladin,PATHS as PALADIN_PATHS
from rogue_sim import Rogue,PATHS as ROGUE_PATHS
from ranger_sim import Ranger,PATHS as RANGER_PATHS
from necromancer_sim import Necromancer,PATHS as NECRO_PATHS
from warlock_sim import Warlock,PATHS as WARLOCK_PATHS
from shaman_sim import Shaman,PATHS as SHAMAN_PATHS
from druid_sim import Druid,PATHS as DRUID_PATHS
from warrior_damage_group import WarriorDamage,PATHS as WARRIOR_DAMAGE_PATHS
from threat_sim import Table,damage_threat,heal_threat
from typed_resistance import Component,mitigate,CATALOGUE_COMPONENTS,canonical_type,exposed_armour
from damage_rules import (DamagePart,resolve as resolve_rated,reduction as reduction_from_rating,rating_for_fraction,school_values,
                          outgoing_multiplier,Penetration,Immunity,DAMAGE_TYPES,MAX_IMMUNITY)
from consumables import Consumables
from equipment_sim import generate,physical_reduction
from action_scaling import factor as action_factor,outcome as action_outcome

@dataclass
class Mob:
    id:int
    hp:float
    x:float
    table:Table
    maximum:float
    owner:str
    boss:bool=False
    next_hit:int=8
    next_cast:int=60
    cast_end:int=0
    lock:int=0
    kind:str="add"
    can_cast:bool=True

@dataclass
class Caster:
    path:str
    maximum:float
    mana:float
    ready:dict=field(default_factory=dict)
    dots:list=field(default_factory=list)
    gcd:int=0
    pending:tuple|None=None
    spent:float=0.
    gained:float=0.
    damage:float=0.
    casts:Counter=field(default_factory=Counter)
    minmana:float=100.
    def gain(self,n):
        d=min(n,self.maximum-self.mana)
        self.mana+=d;self.gained+=d
    def spend(self,n):
        self.mana-=n;self.spent+=n
        self.minmana=min(self.minmana,100*self.mana/self.maximum)

def roster(size):
    if size not in (5,10,20,40):raise ValueError("test sizes are 5, 10, 20, 40")
    groups=[];tanks=[];healers=[];mages=[]
    for g in range(size//5):
        group=[]
        # One tank per first two subgroups, two tanks total for larger fixtures.
        if g<2:
            a=f"tank{g}";tanks.append(a);group.append(a)
        a=f"priest{g}";healers.append(a);group.append(a)
        for j in range(5-len(group)):
            a=f"mage{g}_{j}";mages.append(a);group.append(a)
        groups.append(group)
    return groups,tanks,healers,mages

TANK_PATHS={"Bastion","Oathguard","Ironhide"}
HEAL_PATHS={"Mender","Sanctuary","Lightwarden","Spiritweaver","Grovekeeper"}
DAMAGE_PATHS=set(WARRIOR_DAMAGE_PATHS)|{"Emberwright","Frostbinder","Arcanist","Penitent","Dawnsworn","Stormcaller","Stoneward","Wildheart"}|set(ROGUE_PATHS)|set(RANGER_PATHS)|set(NECRO_PATHS)|set(WARLOCK_PATHS)

def simulate(level,size,scale=1.,mode="none",coordinated=True,seed=0,swap=True,mechanics="legacy",placement="spread",paladin_role=None,melee_downtime=0.,rogue_path=None,ranger_path=None,ranged_movement=0.,necro_path=None,warlock_path=None,shaman_path=None,druid_path=None,lineup=None,gear_health=1.,gear_output=1.,waves=1,rest_seconds=0,potion_stock=12,route=None,rest_plan=None,equipment=None,action_scaling=False,explicit_outcomes=False,enemy_armour=None,enemy_resistances=None,player_resistances=None,encounter_damage_types=None,rating_rules=None):
    rated=rating_rules is not None
    rules={} if rating_rules is None else dict(rating_rules)
    if set(rules)-{"enemy","players","modifiers","penetration","immunities"}:raise ValueError("unknown rating rules")
    if rated and any(x is not None for x in (enemy_armour,enemy_resistances,player_resistances)):
        raise ValueError("rating and fraction inputs are exclusive")
    rated_enemy=school_values(rules.get("enemy",{}))
    rated_players={a:school_values(v) for a,v in rules.get("players",{}).items()}
    rated_mods={a:tuple(v) for a,v in rules.get("modifiers",{}).items()}
    rated_pen={}
    for a,v in rules.get("penetration",{}).items():
        rated_pen[a]={}
        for k,p in v.items():
            k=canonical_type(k)
            if k in rated_pen[a] or not isinstance(p,Penetration):raise ValueError("invalid penetration")
            rated_pen[a][k]=p
    for mods in rated_mods.values():
        if any(set(m.tags)-DAMAGE_TYPES-{"all","elemental"} for m in mods):
            raise ValueError("group fixture accepts school-wide modifiers only")
        for k in DAMAGE_TYPES:outgoing_multiplier(k,mods)
    immunity_requests={}
    for a,requests in rules.get("immunities",{}).items():
        immunity_requests[a]={}
        for start,duration,kinds in requests:
            i=Immunity()
            i.activate(start,duration,kinds)
            if start<1:raise ValueError("group immunity begins at first tick or later")
            immunity_requests[a].setdefault(start,[]).append((duration,i.schools))
    typed_defence=rated or enemy_armour is not None or enemy_resistances is not None
    enemy_armour=0. if enemy_armour is None else enemy_armour
    enemy_resistances={} if enemy_resistances is None else dict(enemy_resistances)
    mitigate([],enemy_armour,enemy_resistances)
    typed_raw=Counter();typed_prevented=Counter()
    typed_incoming=rated or player_resistances is not None or encounter_damage_types is not None
    player_resistances={} if player_resistances is None else {a:dict(r) for a,r in player_resistances.items()}
    encounter_damage_types={} if encounter_damage_types is None else dict(encounter_damage_types)
    if set(encounter_damage_types)-{"cast","hazard","pulse","enrage"}:raise ValueError("unknown encounter damage event")
    encounter_damage_types={k:canonical_type(v) for k,v in encounter_damage_types.items()}
    if "physical" in encounter_damage_types.values():raise ValueError("spell event must have nonphysical damage type")
    if rated and set(encounter_damage_types)!={"cast","hazard","pulse","enrage"}:raise ValueError("rated profile requires schools for every encounter event")
    for r in player_resistances.values():mitigate([],resistances=r)
    incoming_by_type={};incoming_resisted={};incoming_prevented={}

    if explicit_outcomes and not action_scaling:raise ValueError("explicit outcomes require action scaling")
    if action_scaling and equipment is None:raise ValueError("action scaling requires equipment")
    if equipment is not None and not action_scaling and any("weapon_speed" in v for v in equipment.values()):raise ValueError("weapon speed override requires action scaling")
    if equipment is not None and (lineup is None or set(equipment)!=set(lineup) or gear_health!=1 or gear_output!=1):raise ValueError("equipment requires complete explicit lineup and no legacy gear multipliers")
    if route is not None:
        if size!=5 or mechanics!="role" or waves!=1 or not isinstance(route,(list,tuple)) or not 2<=len(route)<=10 or any(k not in ("pack","elite","miniboss","boss") for k in route):raise ValueError("invalid dungeon route")
        waves=len(route);route=tuple(route)
    if rest_plan is not None and (route is None or len(rest_plan)!=waves-1 or any(not isinstance(g,int) or not 0<=g<=120 for g in rest_plan)):raise ValueError("invalid dungeon rest plan")
    if not isinstance(waves,int) or not 1<=waves<=10 or not isinstance(rest_seconds,int) or not 0<=rest_seconds<=120:raise ValueError("invalid expedition profile")
    if lineup is not None and any(x is not None for x in (druid_path,shaman_path,warlock_path,necro_path,rogue_path,ranger_path,paladin_role)):raise ValueError("mixed lineup and single substitution are exclusive")
    if not (.5<=gear_health<=1.5 and .5<=gear_output<=1.5):raise ValueError("invalid gear proxy")
    if druid_path is not None and (druid_path not in DRUID_PATHS or any(x is not None for x in (shaman_path,warlock_path,necro_path,rogue_path,ranger_path,paladin_role))):raise ValueError("invalid Druid substitution")
    if shaman_path is not None and (shaman_path not in SHAMAN_PATHS or any(x is not None for x in (warlock_path,necro_path,rogue_path,ranger_path,paladin_role))):raise ValueError("invalid Shaman substitution")
    if warlock_path is not None and (warlock_path not in WARLOCK_PATHS or any(x is not None for x in (necro_path,rogue_path,ranger_path,paladin_role))):raise ValueError("invalid Warlock substitution")
    if necro_path is not None and (necro_path not in NECRO_PATHS or rogue_path is not None or ranger_path is not None or paladin_role is not None):raise ValueError("invalid Necromancer substitution")
    if ranger_path is not None and (ranger_path not in RANGER_PATHS or rogue_path is not None or paladin_role is not None):raise ValueError("invalid Ranger substitution")
    if not 0<=ranged_movement<20:raise ValueError("invalid ranged movement")
    if rogue_path is not None and (rogue_path not in ROGUE_PATHS or paladin_role is not None):raise ValueError("invalid Rogue substitution")
    if not 0<=melee_downtime<20:raise ValueError("invalid melee downtime")
    if paladin_role is not None and paladin_role not in PALADIN_PATHS:raise ValueError("invalid Paladin role")
    if mechanics not in ("legacy","role") or placement not in ("spread","stack"):raise ValueError("invalid mechanics fixture")
    rng=random.Random(seed)
    if level<10:raise ValueError("boss profiles start at specialization unlock")
    groups,tanks,healer_ids,mage_ids=roster(size)
    actors=set(tanks+healer_ids+mage_ids)
    if (set(player_resistances)|set(rated_players)|set(rated_mods)|set(rated_pen)|set(immunity_requests))-actors:raise ValueError("unknown resistance profile actor")
    immunity={a:Immunity() for a in actors}
    immune_amount=Counter();immune_events=Counter();immune_activations=Counter();immune_rejections=Counter()
    immune_by_type={a:Counter() for a in actors}
    incoming_by_type={a:Counter() for a in actors}
    incoming_resisted={a:Counter() for a in actors}
    incoming_prevented={a:Counter() for a in actors}
    hp,ehp,ttk,raw=targets(level)
    health={a:float(hp)*gear_health for a in actors};maximum=health.copy()
    positions={a:12. if a in tanks else -2. if a in healer_ids else 0. for a in actors}
    # Fixed formation used only by the hazard proxy; all healing targets assumed in range.
    non_tanks=sorted(actors-set(tanks))
    coords={a:(12.,3.*i) for i,a in enumerate(tanks)}
    for i,a in enumerate(non_tanks):
        coords[a]=(float((i%6)*5-12),float((i//6)*5-8)) if placement=="spread" else (float((i%3)-1),float((i//3)%3-1))
    pal_id=tanks[0] if paladin_role=="Oathguard" else healer_ids[0] if paladin_role=="Lightwarden" else mage_ids[0] if paladin_role=="Dawnsworn" else None
    druid_id=tanks[0] if druid_path=="Ironhide" else healer_ids[0] if druid_path=="Grovekeeper" else mage_ids[0] if druid_path else None
    if druid_path=="Wildheart":positions[druid_id]=12.;coords[druid_id]=(12.,6.)
    druids={druid_id:Druid(level,druid_path,druid_id,seed,group=next(set(g) for g in groups if druid_id in g),positions=positions)} if druid_id else {}
    shaman_id=healer_ids[0] if shaman_path=="Spiritweaver" else mage_ids[0] if shaman_path else None
    if shaman_path=="Stoneward":positions[shaman_id]=12.;coords[shaman_id]=(12.,6.)
    shamans={shaman_id:Shaman(level,shaman_path,shaman_id,seed,group=next(set(g) for g in groups if shaman_id in g),positions=positions)} if shaman_id else {}
    rogue_id=mage_ids[0] if rogue_path else None
    necro_id=mage_ids[0] if necro_path else None
    necros={necro_id:Necromancer(level,necro_path,necro_id,seed)} if necro_id else {}
    warlock_id=mage_ids[0] if warlock_path else None
    warlocks={warlock_id:Warlock(level,warlock_path,warlock_id,seed)} if warlock_id else {}
    ranger_id=mage_ids[0] if ranger_path else None
    rangers={ranger_id:Ranger(level,ranger_path,ranger_id,seed)} if ranger_id else {}
    rogues={rogue_id:Rogue(level,rogue_path,rogue_id,seed)} if rogue_id else {}
    if rogue_id:positions[rogue_id]=12.;coords[rogue_id]=(12.,6.)
    if pal_id:
        positions[pal_id]=12.
        if pal_id not in tanks:coords[pal_id]=(12.,6.)
    paladins={pal_id:Paladin(level,paladin_role,pal_id,seed,group=next(set(g) for g in groups if pal_id in g),positions=positions)} if pal_id else {}
    priests={a:Priest(level,seed+i,"Mender" if i%2==0 else "Sanctuary",
                      positions=positions,actor_id=a,group=set(groups[i])) for i,a in enumerate(healer_ids) if a!=pal_id and a!=shaman_id and a!=druid_id}
    casters={a:Caster(("Emberwright","Frostbinder","Arcanist")[i%3],maxmana(level),maxmana(level)) for i,a in enumerate(mage_ids) if a!=pal_id and a!=rogue_id and a!=ranger_id and a!=necro_id and a!=warlock_id and a!=shaman_id and a!=druid_id}
    # Legacy substitutions retain their original actor order and seed. Mixed lineups
    # give every slot a separate adapter, resource pool, cooldowns and ownership.
    warrior_damage={}
    if lineup is not None:
        if set(lineup)!=actors:raise ValueError("lineup must specify every roster slot exactly once")
        for slots,allowed in ((tanks,TANK_PATHS),(healer_ids,HEAL_PATHS),(mage_ids,DAMAGE_PATHS)):
            if any(lineup[a] not in allowed for a in slots):raise ValueError("specialisation incompatible with slot role")
        member_group={a:set(g) for g in groups for a in g}
        ordered=tanks+healer_ids+mage_ids
        melees={a for a in ordered if lineup[a] in (TANK_PATHS|{"Dawnsworn","Stoneward","Wildheart"}|set(ROGUE_PATHS)|WARRIOR_DAMAGE_PATHS)}
        for i,a in enumerate(a for a in mage_ids if a in melees):
            positions[a]=12.
            coords[a]=(12.,6.+i*5) if placement=="spread" else (12.,0.)
        warrior_damage={a:WarriorDamage(level,lineup[a],a,seed+i) for i,a in enumerate(ordered) if lineup[a] in WARRIOR_DAMAGE_PATHS}
        paladins={a:Paladin(level,lineup[a],a,seed+i,group=member_group[a],positions=positions) for i,a in enumerate(ordered) if lineup[a] in PALADIN_PATHS}
        druids={a:Druid(level,lineup[a],a,seed+i,group=member_group[a],positions=positions) for i,a in enumerate(ordered) if lineup[a] in DRUID_PATHS}
        shamans={a:Shaman(level,lineup[a],a,seed+i,group=member_group[a],positions=positions) for i,a in enumerate(ordered) if lineup[a] in SHAMAN_PATHS}
        rogues={a:Rogue(level,lineup[a],a,seed+i) for i,a in enumerate(ordered) if lineup[a] in ROGUE_PATHS}
        rangers={a:Ranger(level,lineup[a],a,seed+i) for i,a in enumerate(ordered) if lineup[a] in RANGER_PATHS}
        necros={a:Necromancer(level,lineup[a],a,seed+i) for i,a in enumerate(ordered) if lineup[a] in NECRO_PATHS}
        warlocks={a:Warlock(level,lineup[a],a,seed+i) for i,a in enumerate(ordered) if lineup[a] in WARLOCK_PATHS}
        priests={a:Priest(level,seed+i,lineup[a],positions=positions,actor_id=a,group=member_group[a]) for i,a in enumerate(ordered) if lineup[a] in {"Mender","Sanctuary","Penitent"}}
        casters={a:Caster(lineup[a],maxmana(level),maxmana(level)) for a in ordered if lineup[a] in {"Emberwright","Frostbinder","Arcanist"}}
    else:
        melees=set(tanks)|set(paladins)|set(rogues)|({druid_id} if druid_path=="Wildheart" else set())
    mana_actors={**casters,**priests,**paladins,**necros,**warlocks,**shamans,**druids}
    gear={}
    if equipment is not None:
        for a,path in lineup.items():
            g=generate(level,path,**equipment[a]);gear[a]=g
            health[a]=maximum[a]=max(1.,maximum[a]+g.health_bonus)
            if a in mana_actors:
                m=mana_actors[a];m.maximum=m.mana=max(1.,m.maximum+g.mana_bonus)
                m.gear_regen_delta=g.regen_delta
    if action_scaling:
        for a,m in {**mana_actors,**rogues,**rangers,**warrior_damage}.items():
            m.action_gear=gear[a]
            if hasattr(m,"next_auto") and "weapon_speed" in equipment[a]:m.next_auto=round(gear[a].weapon_speed*4)
    rolled_damage={**rogues,**rangers,**necros,**warlocks,**shamans,**druids,**warrior_damage}
    if explicit_outcomes:
        for m in {**rolled_damage,**priests,**paladins}.values():m.explicit_outcomes=True
    supplies=Consumables(level,actors,mode,potion_stock=potion_stock,mana_users=set(mana_actors))
    def healing_bonus(a,t):return (1+supplies.output_bonus(a,t))*gear_output*(gear[a].heal_factor if a in gear and not action_scaling else 1)-1
    mana_min={a:100. for a in mana_actors};mana_low=Counter()
    momentum={a:0 for a in tanks};tank_gcd={a:0 for a in tanks};tank_ready={a:{} for a in tanks}
    tank_guard={a:0 for a in tanks}
    tank_auto_ready={a:round(gear[a].weapon_speed*4) if action_scaling and a in gear else 8 for a in tanks}
    tank_auto_attempts=Counter();tank_auto_landed=Counter()
    damage=Counter();deaths=[];stacks=Counter();last_hit={a:-1000 for a in tanks}
    interrupts=0;failed_casts=0;swaps=0;phase=0;add_count=0;add_kills=0
    hazard_hits=0;hazard_avoids=0;hazards=[];boss_swings=0
    threat_ticks=Counter();incoming_total=0.;effective_damage=0.
    actor_incoming=Counter();actor_taken=Counter();actor_armour=Counter();actor_threat_ticks=Counter();min_health={a:health[a] for a in actors}
    # Fixed planned-roster budget, not scaled to surviving players or current actual DPS.
    nominal_seconds=65 if size==5 else 100 if size==10 else 120
    boss_hp=.8*raw*(len(mage_ids)*.75+len(tanks)*.55)*nominal_seconds*scale
    limit=(150 if size==5 else 220)*4
    def table(owner):
        alive={a for a in actors if health[a]>0}
        return Table({owner:F(0)} if owner in alive else {},owner if owner in alive else None,eligible=alive,melee=melees&alive)
    mobs=[]
    def spawn_wave(index,owner,start):
        nonlocal add_count
        kind=route[index] if route else "boss"
        if kind in ("miniboss","boss"):
            n=boss_hp*(.65 if kind=="miniboss" else 1.)
            b=Mob(-index,n,12.,table(owner),n,owner,True,next_hit=start+8,next_cast=start+60,kind=kind)
            mobs.append(b)
            return b
        # Ordinary packs have three melee and one caster; elites have a
        # stronger interruptible leader and two ordinary escorts.
        specs=[("ordinary",.85,False)]*3+[("ordinary",.85,True)] if kind=="pack" else [("elite",3.0,True),("ordinary",.85,False),("ordinary",.85,False)]
        for i,(type_,mult,casts) in enumerate(specs):
            add_count+=1;n=ehp*mult*scale
            mobs.append(Mob(add_count,n,12.+i*.5,table(owner),n,owner,next_hit=start+8+i*2,next_cast=start+24+i*2,kind=type_,can_cast=casts))
        # A dead sentinel disables boss-only attacks, phases, taunts and hazards.
        return Mob(-index,0.,12.,table(owner),1.,owner)
    boss=spawn_wave(0,tanks[0],0)
    for r in rogues.values():
        if r.path=="Nightblade":r.apply(0,"Conceal",None,mobs,lambda e,n:0,False)
    for r in rangers.values():
        r.apply(0,"Call Companion",None,mobs,lambda e,n:0,lambda n:0,in_combat=False)
    t=0
    def live():return [e for e in mobs if e.hp>1e-8]
    def alive():return sorted(a for a in actors if health[a]>0)
    def hit(e,v,actor,ability=F(1),kind=None,parts=None,exposure=0.):
        nonlocal add_kills
        if e.hp<=0 or health[actor]<=0:return 0
        raw_amount=v
        multiplier=(1. if typed_defence else .8)*gear_output*(((1 if explicit_outcomes and actor in rolled_damage else action_outcome(gear[actor])) if action_scaling else gear[actor].damage_factor) if actor in gear else 1)*(1+supplies.output_bonus(actor,t))*(rng.uniform(.95,1.05) if mechanics=="role" else 1)
        if rated:
            components=[]
            for k,n in parts if parts is not None else ((kind,raw_amount),):
                if k is None:raise ValueError("unclassified outgoing damage in rated encounter")
                components.append(DamagePart(k,n*multiplier))
            rows,_=resolve_rated(components,level,e.hp,rated_enemy,rated_pen.get(actor,{}),rated_mods.get(actor,()),exposure=exposure)
            v=sum(r.landed for r in rows)
            for r in rows:
                typed_raw[r.school]+=r.raw
                typed_prevented[r.school]+=r.rating_prevented
        elif typed_defence:
            armour=exposed_armour(enemy_armour,exposure) if exposure else enemy_armour
            v=0.
            for k,raw_component in parts if parts is not None else ((kind,raw_amount),):
                amount=raw_component*multiplier
                if k is None:raise ValueError("unclassified outgoing damage in typed encounter")
                landed=mitigate([Component(k,amount)],armour,enemy_resistances)[0][1]
                typed_raw[k or "unclassified"]+=amount
                typed_prevented[k or "unclassified"]+=amount-landed
                v+=landed
        else:v*=multiplier
        n=min(e.hp,v);e.hp-=n;damage[actor]+=n
        damage_threat(e.table,actor,F(str(n)),F(3,2) if actor in tanks else F(1),ability)
        if e.hp<=0 and not e.boss:add_kills+=1
        return n
    def typed_sink(actor):
        def sink(e,n,ability=F(1)):return hit(e,n,actor,ability)
        sink.typed=lambda e,n,kind,ability=F(1):hit(e,n,actor,ability,kind)
        if rated:sink.school_scoped=True
        if typed_defence:
            sink.mixed=lambda e,parts,ability=F(1):hit(e,sum(n for _,n in parts),actor,ability,parts=parts)
            sink.exposed=lambda e,n,exposure:hit(e,n,actor,kind="physical",exposure=exposure)
        return sink
    def kill(a):
        deaths.append((a,t/4))
        for e in mobs:e.table.remove(a)
        for p in priests.values():
            p.wards.pop(a,None);p.hot.pop(a,None)
            if p.actor_id==a:p.pending=None
        if a in casters:casters[a].pending=None
        if a in warlocks:warlocks[a].die()
        if a in shamans:shamans[a].die()
        if a in druids:druids[a].die()
        if a in warrior_damage:warrior_damage[a].die()
        if a in necros:
            necros[a].constructs.clear();necros[a].dots.clear();necros[a].ring=None
        for p in paladins.values():
            p.wards.pop(a,None);p.guards.pop(a,None)
            if a==p.actor_id:p.pending=None
    def injure(a,n,physical=True,event=None):
        nonlocal incoming_total,effective_damage
        if a not in health or health[a]<=0:return
        n*=rng.uniform(.90,1.10) if mechanics=="role" else 1
        incoming_total+=n;actor_incoming[a]+=n
        floor=.2*n
        reduction=.30 if (a in tanks or a in paladins or a in warrior_damage) and physical else .20 if (a in rogues or a in rangers or a in shamans) and physical else .10 if physical else 0.
        if a in druids and physical:reduction=.30 if druids[a].form=="ironhide" else .20
        if rated and physical:
            base_rating=rating_for_fraction(reduction,level,"physical")
            reduction=reduction_from_rating(base_rating*(gear[a].armour_ratio if a in gear else 1.),level,"physical")
        elif a in gear:reduction=physical_reduction(reduction,gear[a].armour_ratio) if physical else gear[a].resistance
        school="physical" if physical else encounter_damage_types.get(event)
        if rated and school is None:
            raise ValueError("rated encounter requires explicit incoming event school")
        if typed_incoming:
            label=school or "unclassified"
            incoming_by_type[a][label]+=n
            if rated and immunity[a].covers(t,school):
                immune_amount[a]+=n;immune_events[a]+=1;immune_by_type[a][label]+=n
                return
            if rated and school in rated_players.get(a,{}):
                reduction=reduction_from_rating(rated_players[a][school],level,school)
                if not physical:incoming_resisted[a][label]+=n*reduction
            elif rated and not physical:
                reduction=0.
            elif school and not physical:
                # Replace the old generic resistance, never add both.
                _,landed,prevented=mitigate([Component(school,n)],resistances=player_resistances.get(a,{}))[0]
                reduction=prevented/n if n else 0.
                incoming_resisted[a][label]+=prevented
        if a in tanks and t<tank_guard[a]:reduction=1-(1-reduction)*.8
        resolved=max(floor,n*(1-reduction));actor_armour[a]+=n-resolved
        active=[(max(0,p.wards.get(a,(0,0))[0]) if t<p.wards.get(a,(0,0))[1] else 0,
                 .12*resolved if t<p.shelter_until and a in p.group else 0,owner,p)
                for owner,p in priests.items() if health[owner]>0]
        # Pick one strongest eligible owner; no multiplying overlapping Priest wards.
        for owner,p in paladins.items():
            if health[owner]>0:
                pool,pct=p.protection(t,a);active.append((pool,pct*resolved,owner,p))
        for owner,p in shamans.items():
            if health[owner]>0:
                pool,pct=p.protection(t,a);active.append((pool,pct*resolved,owner,p))
        for owner,p in druids.items():
            if health[owner]>0:
                pool,pct=p.protection(t,a);active.append((pool,pct*resolved,owner,p))
        if active:
            _,_,_,p=max(active,key=lambda z:(z[0]+z[1],z[2]))
            resolved-=p.absorb(t,a,resolved,floor)
        if a in warlocks:
            r=warlocks[a]
            if not physical:r.minion_injure(t,.15*resolved)
            resolved-=r.absorb(t,resolved,floor if typed_incoming else 0.)
        if a in necros:
            r=necros[a]
            if not physical:r.minion_injure(.12*resolved)
            resolved-=r.absorb(t,resolved,floor if typed_incoming else 0.)
        if a in rangers:
            r=rangers[a]
            if not physical:r.pet_injure(.15*resolved) # abstract nearby companion splash
            resolved-=r.protect(t,resolved,floor if typed_incoming else 0.)
        if a in warrior_damage:resolved-=warrior_damage[a].protect(t,resolved,physical,floor)
        if typed_incoming:
            assert resolved>=floor-1e-8,"mitigation exceeded 80% ordinary damage cap"
            incoming_prevented[a][label]+=n-resolved
        actual=min(health[a],resolved);health[a]-=actual;effective_damage+=actual;actor_taken[a]+=actual;min_health[a]=min(min_health[a],health[a])
        for p in priests.values():p.injured[a]=t
        if a in priests:
            p=priests[a];p.hp=health[a]
            if actual and p.pending and p.pending[0]=="Repose":p.interrupt(t)
        if a in paladins:paladins[a].hp=health[a]
        if a in casters and actual and casters[a].pending and casters[a].pending[0]=="Quiet Study":
            casters[a].pending=None
        if health[a]<=0:kill(a)
    def summon():
        nonlocal add_count
        for i in range(max(1,size//5)):
            owners=[a for a in tanks if health[a]>0]
            owner=owners[-1] if owners else alive()[0]
            add_count+=1
            n=ehp*1.5*scale
            mobs.append(Mob(add_count,n,12.+i*.5,table(owner),n,owner,next_hit=t+8,next_cast=t+24))
    def rank(a):return sum(level>=g for g in D[a][0])-1
    def amount(a,actor=None):
        g,w,*_=D[a];return roundhalf(.6*targets(g[rank(a)])[3]*w)+.4*w*raw*action_factor(gear.get(actor) if action_scaling else None,"magic")
    def mage_effect(a,m,name,target):
        nonlocal interrupts
        if name=="Quiet Study":return
        if target.hp<=0:return
        if name=="Disrupt Pattern":
            if target.cast_end>t:
                target.cast_end=0;target.lock=t+12;interrupts+=1
        elif name=="Kindle":
            m.dots=[d for d in m.dots if d[1] is not target]
            m.dots.extend((t+8*i,target,amount(name,a)/5) for i in range(1,6))
        elif name=="Prism Burst":
            candidates=sorted(live(),key=lambda e:(abs(e.x-target.x),e.id))[:3]
            for i,e in enumerate(candidates):hit(e,amount(name,a)*(1 if i==0 else .7),a,kind=CATALOGUE_COMPONENTS["Mage",name])
        else:hit(target,amount(name,a),a,kind=CATALOGUE_COMPONENTS["Mage",name])

    adapters={**mana_actors,**rogues,**rangers,**warrior_damage}
    def snapshot():
        return {a:dict(health=health[a],mana=mana_actors[a].mana if a in mana_actors else None,
                       secondary={k:v for k in ("instinct","resonance","conviction","focus","guile","essence","charges","momentum") if isinstance(v:=getattr(adapters.get(a),k,None),(int,float))} if a in adapters else {"momentum":momentum[a]},
                       cooldowns=dict(getattr(adapters.get(a),"ready",tank_ready.get(a,{}))),
                       potion_ready=supplies.ready.get(a,0),stock=dict(supplies.stock[a])) for a in sorted(actors)}
    wave_results=[];wave_start=0;wave_initial=snapshot() if waves>1 else None
    rest_until=None;resting=False;completed=0
    gaps=tuple(rest_plan) if rest_plan is not None else (rest_seconds,)*(waves-1)
    wave_mob_start=0
    wave_deaths=0;wave_failed_casts=0
    def wave_record(index,cleared,end_tick):
        current=mobs[wave_mob_start:]
        return dict(wave=index,kind=route[index-1] if route else "boss",cleared=cleared,
                    start_tick=wave_start,end_tick=end_tick,start=wave_initial,end=snapshot(),
                    enemies=len(current),enemies_defeated=sum(e.hp<=1e-8 for e in current),
                    remaining_pct=round(100*sum(e.hp for e in current)/max(1,sum(e.maximum for e in current)),2),
                    deaths=len(deaths)-wave_deaths,failed_casts=failed_casts-wave_failed_casts)
    max_t=limit if waves==1 else waves*limit+sum(gaps)*4+waves
    for t in range(1,max_t+1):
        for a,by_tick in immunity_requests.items():
            for duration,kinds in by_tick.get(t,()):
                if health[a]>0 and immunity[a].activate(t,duration,kinds):immune_activations[a]+=1
                else:immune_rejections[a]+=1
        if not alive():break
        if waves==1:
            if not live():break
        elif not live():
            if rest_until is None:
                completed+=1
                wave_results.append(wave_record(completed,True,t-1))
                if completed==waves:break
                rest_until=t-1+gaps[completed-1]*4
                if gaps[completed-1]:
                    for a in alive():
                        m=mana_actors.get(a)
                        supplies.begin_rest(t-1,a,health[a],maximum[a],m.mana if m else None,m.maximum if m else None)
            if t<=rest_until:
                resting=True
            else:
                supplies.end_rest();rest_until=None;resting=False
                owner=next((a for a in tanks if health[a]>0),alive()[0])
                wave_start=t-1;wave_initial=snapshot()
                wave_mob_start=len(mobs);wave_deaths=len(deaths);wave_failed_casts=failed_casts
                boss=spawn_wave(completed,owner,wave_start)
                phase=0;hazards=[];boss_swings=0;stacks.clear()
                for a in tanks:last_hit[a]=-1000
        if waves>1 and not resting and t-wave_start>limit:break
        if boss.hp>0:
            newphase=2 if boss.hp/boss.maximum<=.35 else 1 if boss.hp/boss.maximum<=.70 else 0
            while phase<newphase:
                phase+=1;summon()
        # Consumables and caster Mana pools are independent per player.
        for a in alive():
            m=mana_actors.get(a)
            h,r=(supplies.recover if resting else supplies.potion)(t,a,health[a],maximum[a],m.mana if m else None,m.maximum if m else None)
            health[a]+=h
            if h:heal_threat([e.table for e in live()],a,a,F(str(h)))
            if m:m.gain(r)
        for a in tanks:
            if resting and a not in adapters and t%4==0:momentum[a]=max(0,momentum[a]-5)
            if not live():continue
            if health[a]<=0:continue
            if t-last_hit[a]>=48:stacks[a]=0
            r=tank_ready[a]
            if a in paladins:
                p=paladins[a]
                if coordinated and swap and boss.hp>0 and boss.table.victim in tanks and boss.table.victim!=a and stacks[boss.table.victim]>=3 and stacks[a]==0:
                    if p.start(t,"Call to Duty",boss,health,live()):
                        p.effect(t,"Call to Duty",boss,health,maximum,[e.table for e in live()],live(),lambda e,n,m:hit(e,n,a,m))
                        swaps+=1;boss.owner=a
                continue
            if a in druids:
                p=druids[a]
                if coordinated and swap and boss.hp>0 and boss.table.victim in tanks and boss.table.victim!=a and stacks[boss.table.victim]>=3 and stacks[a]==0:
                    if p.apply(t,"Guarding Growl",boss,health,maximum,[e.table for e in live()],live(),lambda e,n,m:hit(e,n,a,m)):swaps+=1
                owned=[e for e in live() if e.owner==a]
                if not owned:owned=[e for e in live() if not e.boss] or live()
                # An off-tank may attack for threat but cannot taunt the boss outside the explicit swap gate.
                target=max(owned,key=lambda e:(e.table.victim!=a,max(e.table.threat.values(),default=0)-e.table.threat.get(a,0),-e.id))
                p.consumable_heal_bonus=healing_bonus(a,t)
                other=target.table.victim
                hold=coordinated and target.boss and other in tanks and other!=a and target.table.threat.get(a,0)>=F(9,10)*target.table.threat.get(other,0)
                p.tick(t,health,maximum,[e.table for e in live()],live(),typed_sink(a),allow_taunt=coordinated,target_override=target,offensive=not hold)
                continue
            # Swap at 3 stacks, or pick up loose adds, without replacing threat logic.
            if coordinated and swap and boss.hp>0 and boss.table.victim in tanks and boss.table.victim!=a:
                if stacks[boss.table.victim]>=3 and stacks[a]==0 and t>=r.get("Challenge",0):
                    if boss.table.taunt(a,t/4):
                        swaps+=1;r["Challenge"]=t+60;boss.owner=a
            owned=[e for e in live() if e.owner==a]
            if not owned:
                owned=[e for e in live() if not e.boss] or live()
            target=max(owned,key=lambda e:(e.table.victim!=a,max(e.table.threat.values(),default=0)-e.table.threat.get(a,0),-e.id))
            speed=round(gear[a].weapon_speed*4) if action_scaling and a in gear else 8
            if (t%8==0 if speed==8 else t>=tank_auto_ready[a]):
                actual=hit(target,.9*raw*action_factor(gear.get(a) if action_scaling else None,"physical")*(speed/8),a,kind="physical")
                tank_auto_attempts[a]+=1;tank_auto_landed[a]+=int(actual>0);tank_auto_ready[a]=t+speed
                if actual>0:momentum[a]=min(100,momentum[a]+6)
            if t<tank_gcd[a] or target.hp<=0:continue
            if coordinated and target.table.victim!=a and target.owner==a and t>=r.get("Challenge",0):
                if target.table.taunt(a,t/4):r["Challenge"]=t+60;tank_gcd[a]=t+6;continue
            if health[a]/maximum[a]<.70 and momentum[a]>=20 and t>=r.get("Guard",0):
                momentum[a]-=20;tank_guard[a]=t+20;r["Guard"]=t+60
            elif len(owned)>1 and momentum[a]>=25 and t>=r.get("Sweep",0):
                for i,e in enumerate(sorted(owned,key=lambda e:(e.id!=target.id,e.id))[:3]):hit(e,raw*1.6*(1 if i==0 else .65)*action_factor(gear.get(a) if action_scaling else None,"physical"),a,kind="physical")
                momentum[a]-=25;r["Sweep"]=t+32
            elif t>=r.get("Shield",0):
                hit(target,rank_base(level,"Shield Drive")+.45*raw*action_factor(gear.get(a) if action_scaling else None,"physical"),a,F(2),kind="physical")
                momentum[a]=min(100,momentum[a]+6);r["Shield"]=t+20
            else:
                hit(target,rank_base(level,"Slash")+.45*raw*action_factor(gear.get(a) if action_scaling else None,"physical"),a,kind="physical");momentum[a]=min(100,momentum[a]+6)
            tank_gcd[a]=t+6
        for a,m in casters.items():
            if health[a]<=0:continue
            m.gain((.015+getattr(m,"gear_regen_delta",0))*m.maximum/4)
            for when,e,n in m.dots:
                if when==t and e.hp>0:hit(e,n,a,kind=CATALOGUE_COMPONENTS["Mage","Kindle"])
            m.dots=[d for d in m.dots if d[0]>t and d[1].hp>0]
            if m.pending:
                name,e,end=m.pending
                if name=="Quiet Study" and (end-t)%4==0:m.gain(.05*m.maximum)
                if t>=end:mage_effect(a,m,name,e);m.pending=None
            if not live() or m.pending or t<m.gcd or t<8:continue
            target=min(live(),key=lambda e:(e.boss,e.hp,e.id))
            caster=next((e for e in live() if e.cast_end>t),None)
            rot=[]
            if coordinated and caster:rot.append("Disrupt Pattern")
            if m.mana/m.maximum<.30 and all(e.table.victim!=a for e in live()):rot.append("Quiet Study")
            if len(live())>=2:rot.append("Prism Burst")
            if not any(e is target for _,e,_ in m.dots):rot.append("Kindle")
            rot += (["Cinder Lance"] if m.path=="Emberwright" else ["Rime Lance"] if m.path=="Frostbinder" else ["Fracture Script"])
            rot += ["Arc Spark","Conflux Bolt"] if m.mana/m.maximum<.4 else ["Conflux Bolt","Arc Spark"]
            for name in rot:
                k=rank(name)
                if k<0 or t<m.ready.get(name,0):continue
                _,_,_,cast,cd=D[name]
                cost=roundhalf(COSTS[name][k]*.85*(.75 if name=="Arc Spark" else 1))
                if cost>m.mana:continue
                m.spend(cost);m.casts[name]+=1;m.gcd=t+6;m.ready[name]=t+round(cd*4)
                e=caster if name=="Disrupt Pattern" else target
                if cast:m.pending=(name,e,t+round(cast*4))
                else:mage_effect(a,m,name,e)
                break
        for a,p in priests.items():
            if health[a]<=0:continue
            p.hp=health[a];p.consumable_heal_bonus=healing_bonus(a,t)
            p.tick(t,health,maximum,[e.table for e in live()],live(),typed_sink(a),offensive=p.path=="Penitent",regen=.01+getattr(p,"gear_regen_delta",0))
            p.hp=health[a]
        for a,p in paladins.items():
            if health[a]<=0:continue
            p.hp=health[a];p.consumable_heal_bonus=healing_bonus(a,t)
            p.tick(t,health,maximum,[e.table for e in live()],live(),typed_sink(a),offensive=not (p.path=="Dawnsworn" and t%80<round(melee_downtime*4)),allow_taunt=coordinated and a in tanks)
            p.hp=health[a]
        for a,r in warrior_damage.items():
            if resting and health[a]>0:r.rest(t)
            elif health[a]>0:r.tick(t,health[a],maximum[a],live(),typed_sink(a),offensive=not (t%80<round(melee_downtime*4)),coordinated=coordinated)
        for a,r in rogues.items():
            if health[a]<=0:continue
            r.tick(t,health[a],maximum[a],live(),typed_sink(a),in_combat=not resting,offensive=not (t%80<round(melee_downtime*4)),coordinated=coordinated)
        for a,r in rangers.items():
            if health[a]<=0:continue
            def ranger_heal(n):
                n=min(n*gear_output*(gear[a].heal_factor if a in gear else 1),maximum[a]-health[a]);health[a]+=n
                heal_threat([e.table for e in live()],a,a,F(str(n)))
                return n
            # Owner-attributed companion threat, separate companion damage/health.
            r.tick(t,health[a],maximum[a],live(),typed_sink(a),ranger_heal,
                   in_combat=not resting,moving=t%80<round(ranged_movement*4),coordinated=coordinated)
        for a,r in necros.items():
            if health[a]>0:r.tick(t,health[a],maximum[a],live(),typed_sink(a),coordinated=coordinated)
        for a,r in warlocks.items():
            if health[a]>0:r.tick(t,health[a],maximum[a],live(),typed_sink(a),coordinated=coordinated)
        for a,r in shamans.items():
            if health[a]>0:
                r.consumable_heal_bonus=healing_bonus(a,t)
                r.tick(t,health,maximum,[e.table for e in live()],live(),typed_sink(a),offensive=not (r.path=="Stoneward" and t%80<round(melee_downtime*4)),coordinated=coordinated)
        for a,r in druids.items():
            if health[a]>0 and (a not in tanks or resting):
                r.consumable_heal_bonus=healing_bonus(a,t)
                r.tick(t,health,maximum,[e.table for e in live()],live(),typed_sink(a),offensive=not (r.path=="Wildheart" and t%80<round(melee_downtime*4)))
        # Resolve enemy attacks against the current threat-table victim.
        for e in live():
            victim=e.table.select(t/4)
            if victim is None:continue
            if any(health[a]>0 and t<r.controlled.get(e.id,0) for a,r in {**rogues,**necros,**warlocks,**druids,**warrior_damage}.items()):continue
            threat_ticks["tank" if victim in tanks else "other"]+=1;actor_threat_ticks[victim]+=1
            if t>=e.next_hit:
                if e.boss:
                    boss_swings+=1
                    if victim in tanks:last_hit[victim]=t;stacks[victim]+=1
                    if mechanics=="role" and size==5:
                        # Single-tank dungeon: periodic heavy strike, no accumulating swap penalty.
                        n=.13*hp*scale*(1+.08*phase)*(1.6 if boss_swings%6==0 else 1)
                    else:n=.13*hp*scale*(1+.08*phase)*(1+.12*max(0,stacks[victim]-1))
                else:n={"ordinary":.045,"elite":.11}.get(e.kind,.065)*hp*scale
                injure(victim,n)
                e.next_hit=t+8
            if e.cast_end and t>=e.cast_end:
                failed_casts+=1
                for a in alive():injure(a,({"ordinary":.035,"elite":.075}.get(e.kind,.055))*hp*scale*(1+.10*phase),False,"cast")
                e.cast_end=0
            elif e.can_cast and not e.cast_end and t>=max(e.next_cast,e.lock):
                e.cast_end=t+12;e.next_cast=t+(60 if e.boss else 80)
        if mechanics=="role" and boss.hp>0:
            if (t-wave_start)%64==0:
                candidates=[a for a in alive() if a not in tanks] or alive()
                if candidates:
                    marked=rng.choice(candidates);hazards.append((t+12,coords[marked]))
            for when,(x,y) in hazards:
                if when!=t:continue
                for a in alive():
                    ax,ay=coords[a]
                    if math.hypot(ax-x,ay-y)>4:continue
                    if rng.random()<(.85 if coordinated else .35):
                        hazard_avoids+=1
                        # A movement response may cancel ordinary casts, no refund.
                        if a in warlocks:warlocks[a].cancel()
                        if a in shamans:shamans[a].pending=None
                        if a in druids:druids[a].pending=None
                        if a in warrior_damage:warrior_damage[a].cancel()
                        if a in casters:casters[a].pending=None
                        if a in paladins:paladins[a].pending=None
                        if a in priests:
                            p=priests[a]
                            if p.pending and p.pending[0]=="Living Aegis":p.wards.pop(p.pending[1],None)
                            p.pending=None
                    else:
                        hazard_hits+=1;injure(a,.16*hp*scale*(1+.10*phase),False,"hazard")
            hazards=[h for h in hazards if h[0]>t]
        if boss.hp>0 and (t-wave_start)%48==0:
            for a in alive():injure(a,.065*hp*scale*(1+.15*phase),False,"pulse")
        if boss.hp>0 and t-wave_start>limit*.8 and (t-wave_start)%16==0:
            # Enrage pressure: finite encounter clock, no invulnerable phase.
            for a in alive():injure(a,.04*hp*scale,False,"enrage")
        for a,p in mana_actors.items():
            fraction=100*p.mana/p.maximum
            mana_min[a]=min(mana_min[a],fraction)
            if health[a]>0 and fraction<10:mana_low[a]+=1
    if waves>1 and completed<waves and rest_until is None:
        cleared=not live()
        completed+=int(cleared)
        wave_results.append(wave_record(len(wave_results)+1,cleared,t))
    complete=not live() if waves==1 else completed==waves
    for a,m in casters.items():
        assert abs(m.maximum+m.gained-m.spent-m.mana)<1e-5 and 0<=m.mana<=m.maximum+1e-8
    for a,p in priests.items():
        assert abs(p.maximum+p.gained-p.spent-p.mana)<1e-5 and 0<=p.mana<=p.maximum+1e-8
    for p in paladins.values():p.check()
    for r in rogues.values():r.check()
    for r in rangers.values():r.check()
    for r in necros.values():r.check()
    for r in warlocks.values():r.check()
    for r in shamans.values():r.check()
    for r in druids.values():r.check()
    for r in warrior_damage.values():r.check()
    assert all(0<=v<=maximum[a]+1e-8 for a,v in health.items())
    assert all(0<=v<=100 for v in momentum.values())
    def mana(xs):
        vals=[100*x.mana/x.maximum for x in xs]
        return round(statistics.median(vals),2) if vals else None
    # Actor-level evidence for mixed runs (no aggregation hides resource starvation).
    adapters={**mana_actors,**rogues,**rangers,**warrior_damage}
    final_lineup=dict(lineup) if lineup is not None else {a:adapters[a].path if a in adapters else "Bastion" for a in sorted(actors)}
    actor_state={a:{"path":final_lineup[a],"alive":health[a]>0,"health_pct":round(100*health[a]/maximum[a],2),
                    "mana_pct":round(100*mana_actors[a].mana/mana_actors[a].maximum,2) if a in mana_actors else None,
                    "min_mana_pct":round(mana_min[a],2) if a in mana_actors else None,"low_mana_seconds":mana_low[a]/4 if a in mana_actors else None,
                    "secondary":{k:v for k in ("instinct","resonance","conviction","focus","guile","essence","charges","momentum") if isinstance(v:=getattr(adapters.get(a),k,None),(int,float))},
                    "companion_damage":round(getattr(adapters.get(a),"summon_damage",getattr(adapters.get(a),"pet_damage",0)),2),
                    "damage":round(damage[a],2),
                    "healing":round(getattr(adapters.get(a),"healing",0),2),
                    "absorbed":round(getattr(adapters.get(a),"absorbed",0),2),
                    "actions":dict(getattr(adapters.get(a),"uses",getattr(adapters.get(a),"casts",{})))} for a in sorted(actors)}
    return dict(rated_rules=rated,immune_amount=dict(immune_amount),immune_by_type={a:dict(v) for a,v in sorted(immune_by_type.items())},immune_events=dict(immune_events),immune_activations=dict(immune_activations),immune_rejections=dict(immune_rejections),typed_incoming=typed_incoming,incoming_by_type={a:dict(v) for a,v in sorted(incoming_by_type.items())},incoming_resisted={a:dict(v) for a,v in sorted(incoming_resisted.items())},incoming_prevented={a:dict(v) for a,v in sorted(incoming_prevented.items())},typed_defence=typed_defence,typed_raw=dict(typed_raw),typed_prevented=dict(typed_prevented),explicit_outcomes=explicit_outcomes,outcome_telemetry={a:dict(getattr(adapters.get(a),"outcome_counts",{})) for a in sorted(actors)},weapon_telemetry={a:dict(attempts=getattr(adapters.get(a),"auto_attempts",tank_auto_attempts[a]),landed=getattr(adapters.get(a),"auto_landed",tank_auto_landed[a]),off_attempts=getattr(adapters.get(a),"off_attempts",0)) for a in sorted(actors)},action_scaling=action_scaling,role_telemetry={a:dict(incoming=round(actor_incoming[a],2),taken=round(actor_taken[a],2),prevention=round(actor_armour[a],2),min_health_pct=round(100*min_health[a]/maximum[a],2),target_ticks=actor_threat_ticks[a]) for a in sorted(actors)},equipment={a:g.report() for a,g in gear.items()},route=route,rest_plan=gaps,waves_requested=waves,waves_completed=completed if waves>1 else int(complete),wave_results=wave_results,rest_seconds=rest_seconds,level=level,size=size,scale=scale,mode=mode,coordinated=coordinated,swap=swap,gear_health=gear_health,gear_output=gear_output,actor_state=actor_state,
                mechanics=mechanics,placement=placement,seed=seed,hazard_hits=hazard_hits,hazard_avoids=hazard_avoids,cleared=complete,clean_clear=complete and not deaths,time=t/4,boss_remaining_pct=round(100*boss.hp/boss.maximum,2),
                deaths=len(deaths),death_order=deaths,tank_deaths=sum(a in tanks for a,_ in deaths),
                mage_mana=mana(casters.values()),priest_mana=mana([p for a,p in mana_actors.items() if a in healer_ids]),
                druid_path=druid_path,druid_damage=round(damage[druid_id],2) if druid_id else 0,
                druid_healing=round(druids[druid_id].healing,2) if druid_id else 0,druid_absorbed=round(druids[druid_id].absorbed,2) if druid_id else 0,
                druid_mana=round(100*druids[druid_id].mana/druids[druid_id].maximum,2) if druid_id else None,druid_instinct=druids[druid_id].instinct if druid_id else None,druid_uses=dict(druids[druid_id].uses) if druid_id else {},
                shaman_path=shaman_path,shaman_damage=round(damage[shaman_id],2) if shaman_id else 0,
                shaman_healing=round(shamans[shaman_id].healing,2) if shaman_id else 0,shaman_absorbed=round(shamans[shaman_id].absorbed,2) if shaman_id else 0,
                shaman_mana=round(100*shamans[shaman_id].mana/shamans[shaman_id].maximum,2) if shaman_id else None,shaman_resonance=shamans[shaman_id].resonance if shaman_id else None,shaman_uses=dict(shamans[shaman_id].uses) if shaman_id else {},
                warlock_path=warlock_path,warlock_damage=round(damage[warlock_id],2) if warlock_id else 0,
                warlock_summon_damage=round(warlocks[warlock_id].summon_damage,2) if warlock_id else 0,
                warlock_mana=round(100*warlocks[warlock_id].mana/warlocks[warlock_id].maximum,2) if warlock_id else None,
                warlock_charges=warlocks[warlock_id].charges if warlock_id else None,warlock_uses=dict(warlocks[warlock_id].uses) if warlock_id else {},
                paladin_role=paladin_role,necro_path=necro_path,necro_damage=round(damage[necro_id],2) if necro_id else 0,
                necro_summon_damage=round(necros[necro_id].summon_damage,2) if necro_id else 0,
                necro_mana=round(100*necros[necro_id].mana/necros[necro_id].maximum,2) if necro_id else None,
                necro_essence=necros[necro_id].essence if necro_id else None,necro_uses=dict(necros[necro_id].uses) if necro_id else {},
                ranger_path=ranger_path,ranger_damage=round(damage[ranger_id],2) if ranger_id else 0,
                ranger_pet_damage=round(rangers[ranger_id].pet_damage,2) if ranger_id else 0,
                ranger_focus=rangers[ranger_id].focus if ranger_id else None,ranger_uses=dict(rangers[ranger_id].uses) if ranger_id else {},
                ranger_pet_hp=rangers[ranger_id].pet_hp if ranger_id else None,rogue_path=rogue_path,rogue_damage=round(damage[rogue_id],2) if rogue_id else 0,
                rogue_guile=rogues[rogue_id].guile if rogue_id else None,rogue_uses=dict(rogues[rogue_id].uses) if rogue_id else {},
                rogue_alive=health[rogue_id]>0 if rogue_id else None,melee_downtime=melee_downtime,paladin_mana=mana(paladins.values()) if paladins else None,
                paladin_conviction=next(iter(paladins.values())).conviction if paladins else None,
                paladin_uses=dict(next(iter(paladins.values())).uses) if paladins else {},
                paladin_damage=round(damage[pal_id],2) if pal_id else 0,
                paladin_healing=round(paladins[pal_id].healing,2) if pal_id else 0,
                paladin_absorbed=round(paladins[pal_id].absorbed,2) if pal_id else 0,
                paladin_alive=health[pal_id]>0 if pal_id else None,
                healing=round(sum(p.healing for p in [*priests.values(),*paladins.values(),*shamans.values(),*druids.values()]),2),
                overhealing=round(sum(p.overhealing for p in [*priests.values(),*paladins.values(),*shamans.values(),*druids.values()]),2),
                absorbed=round(sum(p.absorbed for p in [*priests.values(),*paladins.values(),*shamans.values(),*druids.values()]),2),
                interrupts=interrupts+sum(r.interrupts for r in [*rogues.values(),*rangers.values(),*necros.values(),*shamans.values(),*warrior_damage.values()]),failed_casts=failed_casts,swaps=swaps,adds=add_count,adds_killed=add_kills,
                tank_aggro_pct=round(100*threat_ticks["tank"]/max(1,sum(threat_ticks.values())),2),
                damage=round(sum(damage.values()),2),actor_damage={a:round(damage[a],2) for a in sorted(actors)},supplies=supplies.report())

def scenarios():
    for l,size,scale,mode,coord in itertools.product((20,40,80),(5,10,20),(1,1.25),("none","full"),(False,True)):
        yield simulate(l,size,scale,mode,coord)

def main():
    rows=list(scenarios())
    for size,scale,mode,coord in itertools.product((5,10,20),(1,1.25),("none","full"),(False,True)):
        a=[r for r in rows if (r["size"],r["scale"],r["mode"],r["coordinated"])==(size,scale,mode,coord)]
        print(size,scale,mode,coord,"clear",sum(r["cleared"] for r in a),len(a),
              "clean",sum(r["clean_clear"] for r in a),"median boss remaining",statistics.median(r["boss_remaining_pct"] for r in a),"deaths",sum(r["deaths"] for r in a),flush=True)
    for size in (5,10,20,40):
        print("level80",size,simulate(80,size,1,"full",True),flush=True)

def placement_scenarios():
    for size,scale,mode,coord,placement,seed in itertools.product(
            (5,10,20),(1,1.25),("none","full"),(False,True),("stack","spread"),range(3)):
        yield simulate(80,size,scale,mode,coord,seed,mechanics="role",placement=placement)

def placement_main():
    rows=list(placement_scenarios())
    for size,scale,mode,coord,placement in itertools.product((5,10,20),(1,1.25),("none","full"),(False,True),("stack","spread")):
        a=[r for r in rows if (r["size"],r["scale"],r["mode"],r["coordinated"],r["placement"])==(size,scale,mode,coord,placement)]
        print(size,scale,mode,coord,placement,"clear",sum(r["cleared"] for r in a),len(a),
              "clean",sum(r["clean_clear"] for r in a),"deaths",sum(r["deaths"] for r in a),
              "hazard hits/avoids",sum(r["hazard_hits"] for r in a),sum(r["hazard_avoids"] for r in a),flush=True)

class Tests(unittest.TestCase):
    def test_roster(self):
        for n in (5,10,20,40):
            g,t,h,m=roster(n);self.assertTrue(all(len(x)==5 for x in g))
            self.assertEqual(sum(map(len,(t,h,m))),n)
    def test_replay(self):
        a=simulate(20,5,1,"full")
        self.assertEqual(a,simulate(20,5,1,"full"))
        self.assertGreater(a["damage"],0)
        self.assertLessEqual(a["adds_killed"],a["adds"])
    def test_seeded_dungeon(self):
        kw=dict(mechanics="role",placement="stack")
        a=simulate(80,5,1,"full",True,0,**kw)
        self.assertEqual(a,simulate(80,5,1,"full",True,0,**kw))
        self.assertNotEqual(a,simulate(80,5,1,"full",True,1,**kw))
        self.assertEqual(a["swaps"],0)
        self.assertGreater(a["hazard_avoids"]+a["hazard_hits"],0)
    def test_subgroup_heal_threat_identity(self):
        p=Priest(80,actor_id="p",positions={"p":0,"a":0,"b":0,"c":0},group={"p","a"})
        health={x:1. for x in p.positions};maximum={x:1000. for x in health}
        table=Table({"a":F(100)},"a",eligible=set(health))
        p.effect(1,"Hearth Prayer","a",health,maximum,[table],[],None)
        self.assertGreater(health["a"],1)
        self.assertEqual(health["b"],1)
        self.assertGreater(table.threat["p"],0)

if __name__=="__main__":
    import sys
    if "--placement" in sys.argv:placement_main()
    else:main()

