# Catalogue-driven damage resistance — initial audit
Creator direction, 30 December 2026: implement damage resistance by the actual
damage types already defined in Theia's abilities, including poison wherever
authored, rather than treating every nonphysical component as generic magic.

This is an initial simulator fixture and audit, not an exhaustive mapping or
runtime implementation. The approved rules in CHARACTER_STATS_AND_MODIFIERS_V1
and UNIFIED_DAMAGE_MODEL_V1 already explicitly distinguish physical, fire,
frost/ice and poison/venom. Nature (Druid Root Dart) and lightning (Shaman
Storm Thread's follow-up) are also explicitly named in the class catalogues.
Armour applies to physical damage; the other supported types have independent
resistances. Mixed components resolve individually; periodic ticks reevaluate
current defender resistance. Poison need not be magical. Physical wounds are
not poison.

All ten class V1 active-family documents were reviewed. None explicitly names
a poison/venom damage component. Rogue Stinging Vial specifies damage and a
debilitating effect without assigning a damage type; leave its classification
open instead of inventing a poison tag. Rogue Open Wound is explicitly
physical. Poison resistance is supported as already approved, irrespective of
which future explicitly authored ability or item applies poison. No new active
abilities or elements have been added.

Confirmed examples in the initial fixture: Mage Cinder Lance (fire-aspected),
Kindle and its consumed burning effect Burning Lattice (fire, based on the
approved burning rule), Druid Root Dart (nature), Shaman Storm Thread's
described lightning follow-up component (not a damaging application), Rogue
Open Wound (physical). Frost/ice uses the approved resistance category.
Other catalogue descriptions use energy, radiant energy, Matter, Life/Form
or Mind/Form terminology, or describe damage without a type. A discipline
or resource category is not automatically a damage type. These need a
component-level mapping; no new resistance names or multi-type proportions
are invented in this pass.

The separate typed_resistance fixture uses the prior provisional fractional
armour/resistance caps (75% and 25%) solely for arithmetic checking.
It is not wired into group encounter or live combat yet. Tests cover
independent categories, mixed attacks, periodic defence changes, aliases,
unclassified inputs and prevention accounting. Next: classify each actual
damage component, connect direct and periodic delivery paths and validate
mixed rosters against independent enemy resistance profiles, preserving prior
baseline modes. No live deployment.
