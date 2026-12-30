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

All ten class V1 active-family documents were reviewed. The creator subsequently
approved Rogue Stinging Vial as direct poison damage with its existing
debilitating follow-up effect (30 December 2026). No new periodic poison effect
or scaling source is introduced. Rogue Open Wound and Bleeding Edge are
physical wounds. Poison need not be magical; no new element or active ability
has been added.

Confirmed examples in the initial fixture: Mage Cinder Lance (fire-aspected),
Kindle and its consumed burning effect Burning Lattice (fire, based on the
approved burning rule), Druid Root Dart (nature), Shaman Storm Thread's
described lightning follow-up component (not a damaging application), Rogue
Open Wound (physical). Mage Rime Lance is explicitly frost-aspected; frost/ice uses the approved category.
Other catalogue descriptions use energy, radiant energy, Matter, Life/Form
or Mind/Form terminology, or describe damage without a type. A discipline
or resource category is not automatically a damage type. These need a
component-level mapping; no new resistance names or multi-type proportions
are invented in this pass.

The typed_resistance fixture uses the prior provisional fractional armour and
resistance caps (75% and 25%) solely for arithmetic checking. This pass connects
Rogue direct and periodic damage, Warrior core tank attacks, Druid Root Dart
and form attacks in the damage adapter, plus Mage Cinder Lance, Rime Lance and
Kindle ticks in the group simulator. The default encounter retains its original
20% enemy reduction; opt-in enemy_armour/enemy_resistances profiles replace
that reduction for mapped components, not stack with it. Unsupported components
retain the legacy 20% and are reported under unclassified raw/prevented
telemetry; this is a migration fixture, not final resistance coverage.

Stinging Vial retains the existing Guile cost, hit model, attack-power scaling
and follow-up effect. Resistance applies only to its direct poison damage,
not independently to the follow-up damage bonus. This does not lock a final
poison scaling or avoidance policy. The group profiles currently apply to all
enemies. Incoming player resistance, the Shaman lightning follow-up split,
remaining spell descriptions and other class adapters still require work.

Acceptance checks (P3-06, P6-04): matching poison resistance reduces Vial
damage alone, nonmatching armour/fire do not, the debuff remains, and a mixed
Warrior/Priest/Rogue/Mage roster exposes physical, fire, frost, poison and
unclassified prevention. A flat 20% typed profile preserves the historical
group outcome. Offline Python simulation only, not live combat. Regression evidence: 106 balance calibration tests passed, including 11 typed-resistance tests. The level-80 mixed group cleared in 55.25 seconds with either legacy or uniform 20% typed defence; a nonuniform 20% armour/25% fire/10% frost/15% poison profile cleared in 56.75 seconds (seed 0). These are single scripted cases, not a tuning target.
