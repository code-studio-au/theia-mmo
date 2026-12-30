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


## Typed resistance pass 2 — ability inventory and two-way fixtures (30 Dec 2026)

P3-06 / P6-04. The ten V1 catalogues have 250 named active families. The
machine-checked inventory in typed_resistance.py separates 61 classified
damage-bearing families, 59 with unresolved damage-component classifications,
and 130 non-damaging activations (including marks, healing, summons and utility).
Storm Thread is a non-damaging mark with a separately classified lightning
follow-up component. An inventory test rejects omitted, overlapping and unknown
families. These are classification counts, not claims of live implementation.

The group adapter now routes Breaker/Skirmisher weapon attacks, Ranger shots
and pet attacks, Paladin weapon strikes, and Shaman plain melee/auto attacks.
Ranger Thornline Trap and magic-enhanced melee with no specified split remain
unclassified; the Mage's explicitly chilling Winter Pattern is frost in the
catalogue, but not exercised by the reduced group rotation. Shaman Storm Thread
uses the existing 15% (or talented 20%) damage uplift as a lightning component:
the underlying Energy damage retains its original unresolved school, one roll
and one output multiplier apply to both components, and health and threat are
committed once. Warrior Expose the Seam reduces actual armour rating in typed
mode, not an assumed 20% armour or an unconditional damage bonus.

### Incoming defence

Optional per-actor player_resistances maps resistance fractions by school.
Optional encounter_damage_types maps cast/hazard/pulse/enrage fixture events to
explicit nonphysical schools; physical swings still use original armour and
equipment. Unknown events are explicitly unclassified and retain the old
generic mitigation. For a typed event, matching player resistance replaces
generic gear resistance rather than stacking with it. Typed profiles use the
existing provisional maximum 25% school resistance. Guards and the selected
group ward resolve after resistance; ordinary damage cannot fall below 20% of
the original incoming amount (before remaining-health clipping). Personal
Necromancer and Warlock wards and Ranger protection receive that same floor in
opt-in mode, so unused shield capacity is not consumed. Explicit temporary
invulnerability and the proposed diminishing-return curve are not implemented
by this fixture. Existing behaviour is unchanged when the new profiles are
omitted.

Incoming raw, resistance-only prevention and combined prevention are exposed by
actor and type. Damage profiles in the regression are synthetic test inputs,
not a decision that the final encounter's pulse is poison or its hazard frost.

### Unresolved design mapping

Do not equate a magic discipline (Energy, Matter, Life/Form, Mind/Form) with a
school without an authored attack classification. The remaining 59 ability
families need explicit school decisions, including whether radiant energy is
its own school or a component of another, how Matter-enhanced weapon strikes
split, and whether curse/decay effects are poison or a distinct school. No
extra named school or arbitrary hybrid ratio has been created. In particular,
Stinging Vial remains direct poison plus its original debuff; rot, blight,
ashen fever, curse and thorn trap are not automatically poison. Companion
damage from Necromancer and Warlock remains unclassified.

The next design gate is to settle these ambiguous families (including the
fire/frost-themed Mage and lightning-themed Shaman abilities whose tooltips
only say Energy), then make all typed adapter paths strict rather than retaining
migration fallback. No live runtime, final tuning or deployment is implied.

### Reproducible regression evidence

- `cd tools/balance && python -m unittest discover -p '*calibration.py'`:
  112 tests passed, including 17 typed-resistance unit/integration tests.
- `python typed_group_calibration.py --workers 4`: 66 roster/level/seed
  combinations, 198 encounters, 66/66 identical uniform-defence baseline
  comparisons (clear, deaths, time and actor damage). Both original and
  nonuniform bidirectional profiles clear 66/66 and record four total deaths.
  Incoming resistance and 80% ordinary mitigation cap assertions passed.
- Nonuniform enemy raw damage (before mitigation and overkill clipping):
  physical 46.29%, fire 4.51%, frost 0.85%, poison 0.16%, nature 2.90%,
  lightning 0.16%, unclassified 45.14%. This is migration coverage, not
  complete resistance balance or a claim about the eventual distribution.

The matrix runs level 20/40/80 for five- and ten-player fixtures, plus level 80
for twenty- and forty-player fixtures, with two seeds per case. No Rust runtime
or live multiplayer tests were performed; modifications are Python/docs only.
