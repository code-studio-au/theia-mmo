"""Candidate component mitigation, based on UNIFIED_DAMAGE_MODEL_V1.

This fixture does not invent a damage component for an untyped ability.
The initial confirmed resistance categories are physical, fire, frost and
poison; nature and lightning are explicitly named in the class catalogue.
Further catalogue terms require an explicit mapping before adoption.
"""
from dataclasses import dataclass
import math

DAMAGE_TYPES = frozenset(("physical", "fire", "frost", "poison", "nature", "lightning"))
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
