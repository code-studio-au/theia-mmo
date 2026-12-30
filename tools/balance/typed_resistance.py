"""Candidate component mitigation, based on UNIFIED_DAMAGE_MODEL_V1.

Classification v1: creator authorised the recommended school mapping.
School identifies mitigation, not spell discipline, scaling, or delivery.
"""
from dataclasses import dataclass
import math

DAMAGE_TYPES = frozenset(("physical", "fire", "frost", "poison", "nature", "lightning", "arcane", "radiant", "necrotic", "psychic", "shadow"))
ALIASES = {"ice": "frost", "venom": "poison"}

def canonical_type(name):
    name = ALIASES.get(name, name)
    if name not in DAMAGE_TYPES:
        raise ValueError(f"Unclassified damage type: {name!r}")
    return name

@dataclass(frozen=True)
class Component:
    damage_type: str
    amount: float

def mitigate(components, armour=0., resistances=None):
    """Return per-component (type, landed amount, prevented amount) tuples.

    Ratings here are already-converted fractions, not final rating curves.
    Caps match the existing numerical outcome fixture.
    """
    resistances = resistances or {}
    ratings = {}
    for name, value in resistances.items():
        kind = canonical_type(name)
        if kind == "physical" or kind in ratings or not math.isfinite(value) or not 0 <= value <= .25:
            raise ValueError("invalid typed resistance")
        ratings[kind] = value
    if not math.isfinite(armour) or not 0 <= armour <= .75:
        raise ValueError("invalid armour")
    rows = []
    for c in components:
        kind = canonical_type(c.damage_type)
        if not math.isfinite(c.amount) or c.amount < 0:
            raise ValueError("invalid component damage")
        reduction = armour if kind == "physical" else ratings.get(kind, 0.)
        prevented = c.amount * reduction
        rows.append((kind, c.amount - prevented, prevented))
    return tuple(rows)

# Explicit catalogue examples. No inference from an ability name alone.
# Burning Lattice is explicitly derived from Kindle; only the burning
# damage component is mapped, not an arbitrary whole hybrid ability.
CATALOGUE_COMPONENTS = {
    ("Mage", "Cinder Lance"): "fire",
    ("Mage", "Rime Lance"): "frost",
    ("Mage", "Winter Pattern"): "frost",
    ("Mage", "Kindle"): "fire",
    ("Mage", "Burning Lattice"): "fire",
    ("Druid", "Root Dart"): "nature",
    # Storm Thread is a mark: this is its described follow-up component,
    # not a new damaging event when the mark is applied.
    ("Shaman", "Storm Thread follow-up"): "lightning",
    ("Rogue", "Open Wound"): "physical",
    ("Rogue", "Bleeding Edge"): "physical",
    ("Rogue", "Stinging Vial"): "poison",
}


def deliver(hit, target, amount, kind, *args):
    """Use a typed sink when supplied; old two/three-argument sinks remain valid."""
    typed = getattr(hit, "typed", None)
    return typed(target, amount, kind, *args) if typed is not None else hit(target, amount, *args)


def exposed_armour(armour, exposure):
    """Reduce armour rating, not damage, using the existing A/(1+A) proxy."""
    if not 0 <= armour <= .75 or not 0 <= exposure <= 1:
        raise ValueError("invalid armour exposure")
    rating=armour/(1-armour)*(1-exposure)
    return rating/(1+rating)

# Explicit weapon/form delivery.
for cls, names in {
    "Warrior": ("Slash","Pommel Jolt","Driving Cut","Broad Sweep","Hewing Blow","Shield Drive",
                "Splintering Blow","Hammerfall","Crushing Arc","Earthsplitter","Twin Cut","Running Edge","Crosscut","Steel Tempest"),
    "Ranger": ("Measured Shot","Piercing Arrow","Pinning Shaft","Forked Volley","Sidearm Cut","Deep Draw",
               "Horizon Shot","Needle Volley","Seamfinder","Farwatch Release","Coordinated Fang","Pack Accord","Ambush Volley","Closing Ring"),
    "Rogue": ("Quick Cut","Needle Thrust","Twin Feint","Hampering Cut","Finishing Stroke","Duskwound",
              "Shadowed Edge","Nightfall Strike","Twin Rake","Crossing Blades","Relentless Cut","Final Cut"),
    "Druid": ("Wild Claw","Prowl Strike","Raking Claw","Pounce Cut","Wilderness Fury","Heavy Paw"),
    "Paladin": ("Oathstrike","Shield of Vows","Dawn Cleave","Daybreak Verdict"),
    "Shaman": ("Fault Strike","Mountain's Answer"),
}.items():
    CATALOGUE_COMPONENTS.update({(cls,name):"physical" for name in names})

# Component taxonomy recommended and authorised 30 December 2026.
# Generic un-aspected Energy is Arcane; thematic fire/frost/storm attacks
# receive their concrete schools; Matter-shaped impact is physical.
for cls, schools in {
    "Mage": {
        "arcane": ("Arc Spark","Conflux Bolt","Prism Burst","Fracture Script","Resonant Bolt","Pattern Cascade","Perfect Equation"),
        "fire": ("Heatwake","Furnace Pulse","Crown of Embers"),
        "frost": ("Rime Thread","Frost Lattice"),
    },
    "Necromancer": {
        "necrotic": ("Grave Dart","Wither","Grave Release","Rotting Sigil","Ashen Fever","Decay Ring","Lasting Ruin","Grave Bind","Stillness Rite"),
        "physical": ("Bone Splinter","Marrow Command","construct autoattack"),
    },
    "Paladin": {"radiant": ("Oathfire",)},
    "Priest": {
        "radiant": ("Lifeward Bolt","Binding Ray","Admonishing Ray","Piercing Litany","Final Reproof"),
        "psychic": ("Weight of Doubt",),
    },
    "Ranger": {"physical": ("Thornline Trap",)},
    "Rogue": {"physical": ("Shattering Trick","Snarecraft Finale")},
    "Shaman": {
        "lightning": ("Storm Spark","Surge Ring","Thunder Needle","Rain Circuit","Chained Tempest","Skylance Rite"),
        "physical": ("Stone Tap","Stonebreaker"),
    },
    "Warlock": {
        "fire": ("Cinder Hex",),
        "shadow": ("Lingering Brand","Pact Spark","Rend the Seal","Seal Rupture","Binding Command","Wasting Script",
                   "Double Inscription","Final Inscription","manifestation autoattack"),
        "psychic": ("Dread Thread",),
        "arcane": ("Ruin Bolt","Break the Knot","Concentrated Ruin","Ruin Ascendant"),
    },
}.items():
    for kind,names in schools.items():
        CATALOGUE_COMPONENTS.update({(cls,name):kind for name in names})

# Existing single damage budgets are partitioned, not duplicated.
HYBRID_FAMILIES = {("Paladin","Radiant Edge"):(("physical",.60),("radiant",.40))}
# These amplify or copy existing periodic damage, preserving the source type.
# Final Inscription adds a shadow base and consumes an additional amount of
# the selected curse's original school; its base is listed above.
INHERITED_FAMILIES = {"Necromancer": ("Blight Echo",),
                      "Warlock": ("Withering Pattern","Quiet Decay")}
UNRESOLVED_DAMAGE = {}

def deliver_hybrid(hit,target,amount,cls,name,*args):
    parts=HYBRID_FAMILIES[cls,name]
    multi=getattr(hit,"mixed",None)
    if multi is not None:
        first=amount*parts[0][1]
        return multi(target,((parts[0][0],first),(parts[1][0],amount-first)),*args)
    return hit(target,amount,*args)

# No direct damage on activation; some grant damage modifiers, summon
# separately resolved entities, or provide healing/utility.
NON_DAMAGE_FAMILIES = {
    "Druid": ("Leaf Mend","Wild Shape","Vine Hold","Barkskin Ward","Life Bloom","Cleanse Blight","Wild Renewal","Hunting Mark",
              "Feral Rhythm","Deep Bloom","Seed Ward","Grove Pulse","Living Canopy","Verdant Refuge","Ironhide Form",
              "Guarding Growl","Stonebark","Ancient Hide"),
    "Mage": ("Pattern Shield","Disrupt Pattern","Unbind","Quiet Study","Folded Ward","Shiver Field","Glacial Ward","Mirrored Thread"),
    "Necromancer": ("Mortality Mark","Grave Ward","Raise Husk","Reclaim Remains","Pall of Ash","Sever Link","Marrow Sentinel",
                    "Mend Frame","Bone Phalanx","Procession of Bone","Ossuary Guard","Hollow Shell","Pallkeeper"),
    "Paladin": ("Mending Touch","Warding Sign","Call to Duty","Sanctifying Pulse","Seal of Resolve","Judgment Mark","Purifying Hand",
                "Sacred Shelter","Intercession","Consecrated Guard","Vowkeeper","Citadel Oath","Sunbrand","Radiant Advance",
                "Guiding Light","Mercy's Ward","Circle of Care","Steadfast Mercy","Beacon of Sanctuary"),
    "Priest": ("Gentle Mend","Urgent Restoration","Protective Script","Cleanse Affliction","Lingering Renewal","Still Mind",
               "Repose","Hearth Prayer","Deep Restoration","Shared Remedy","Measured Recovery","Restoring Rhythm","Life's Refuge",
               "Sheltering Script","Living Aegis","Renewing Shelter","Hallowed Refuge","Sanctuary Unbroken","Rebuke Thought"),
    "Ranger": ("Trail Snare","Field Remedy","Spotter's Mark","Fleet Step","Steady Breath","Call Companion","Field Dressing",
               "Guard Command","Tripwire Bolt","Wilderness Screen"),
    "Rogue": ("Conceal","Distracting Tap","Smoke Screen","Break Pursuit","Silent Mark","Veiled Passage","Tripline","Unsettle"),
    "Shaman": ("Soothing Current","Grounding Sign","Break Chant","Ritual Focus","Ancestor's Echo","Clear Currents","Convergent Pulse",
               "Storm Thread","Earthen Guard","Stone Ring","Restoring Current","Life Focus","Ancestral Shelter","Mending Cascade","Spirit Confluence"),
    "Warlock": ("Binding Knot","Unravel","Protective Circle","Quiet Bargain","Bound Manifestation","Reinforce Bond","Recall Bond",
                "Grand Binding","Fractured Seal"),
    "Warrior": ("Settling Guard","Challenge","Rally of Steel","Press Forward","Last Stand","Covering Stand","Rampart","Hold the Line",
                "Unbroken Bastion","Expose the Seam","Measured Flurry"),
}


def catalogue_label(cls,name):
    """Presentation projection for authored active-family catalogue rows."""
    key=(cls,name)
    if key in HYBRID_FAMILIES:
        return "60% physical / 40% radiant (candidate split)"
    if name in INHERITED_FAMILIES.get(cls,()):
        return "Inherits original periodic effect type"
    if key==("Warlock","Final Inscription"):
        return "Shadow + consumed curse type"
    if key==("Shaman","Storm Thread"):
        return "Lightning follow-up bonus; no application damage"
    if key in CATALOGUE_COMPONENTS:
        return CATALOGUE_COMPONENTS[key].capitalize()
    if name in NON_DAMAGE_FAMILIES.get(cls,()):
        return "—"
    raise ValueError(f"unknown authored family: {key}")
