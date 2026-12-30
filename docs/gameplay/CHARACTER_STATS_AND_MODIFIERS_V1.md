# Character stats and modifiers — proposed v1

Status: design only, not runtime implementation. Hybrid growth approved; numerical allocations below are provisional balance inputs. Complements the class ability and specialisation catalogues and the combat/XP progression decisions. Existing development fixtures are not final character progression.

## Attributes and level growth

Strength (physical force and class-appropriate attack power); Agility (precision, physical damage for appropriate weapon styles, critical rating and eligible parry); Stamina (health and endurance); Intellect (spell power and Mana capacity where applicable); Spirit (sustain, eligible Mana recovery and class-specific support scaling). No dodge statistic. Stamina increases survivability through health, not automatic armour or percentage mitigation. Actual mitigation comes from armour, resistance, eligible blocks/parries and defensive abilities; do not conflate health with mitigation. Each attribute should have a clearly documented purpose; not all attributes need to be equally valuable for every class.

Level 1 receives a separately tuned race/class baseline. On each level gained from 2 through 80, assign four attribute points automatically by class and grant two unrestricted points that may be allocated or banked by the player. At level 80 this adds 316 automatic and 158 elective points, or 474 total before starting attributes, equipment and effects.

| Class | Strength | Agility | Stamina | Intellect | Spirit |
|---|---:|---:|---:|---:|---:|
| Warrior | 2 | 1 | 1 | 0 | 0 |
| Paladin | 1 | 0 | 1 | 1 | 1 |
| Rogue | 1 | 2 | 1 | 0 | 0 |
| Ranger | 1 | 2 | 1 | 0 | 0 |
| Mage | 0 | 0 | 1 | 2 | 1 |
| Priest | 0 | 0 | 1 | 1 | 2 |
| Druid | 1 | 1 | 1 | 1 | 0 |
| Shaman | 1 | 0 | 1 | 1 | 1 |
| Warlock | 0 | 0 | 1 | 2 | 1 |
| Necromancer | 0 | 0 | 1 | 2 | 1 |

These are class foundations, not spec-specific extra points. Each class gains one Stamina per level; hybrid classes get a mixed baseline and class-appropriate coefficients to remain viable across specs. Identical growth distributions are intentional where appropriate: mechanics, spec and gear differentiate those classes. Druid form-specific coefficients and hybrid healing/physical baselines require particular validation; adjust distribution if any path fails. Race/class starting values, conversion coefficients, equipment curves, respec rules/costs and caps remain open. Do not retroactively add duplicate level grants; persist unspent and spent points and verify their sum against earned points. Server validates allocation, prohibits negative or excess spending, and makes repeated requests idempotent. Changing spec does not grant additional points.

## Stat layers and calculation

1. Base attributes = race/class starting values + automatic growth + allocated points.
2. Apply flat gear and active effect contributions, then explicitly scoped primary-attribute multipliers.
3. Derive health, Mana (where relevant), attack and spell power, armour, resistances, crit, parry/block (when eligible) and recovery from attributes, equipment and class/spec-specific coefficients, then apply explicitly scoped direct combat-stat bonuses. Avoid double-counting gear or an attribute through several equivalent pathways. Equipment and level-specific target mitigation follow the approved combat formulas; no extra blanket level multiplier on top of ability ranks and stats.
4. Resolve learned ability rank and base values, add appropriate weapon/power scaling, then apply ability-specific talent, buff and debuff modifiers in an explicitly ordered pipeline. Normalise resource cost, cooldown, duration and periodic tick behaviour at the appropriate stage; clamp nonnegative and bounded values; percentage points differ from multiplicative percentages. Calculate target-side armour/resistance, eligible defence, critical outcomes, absorption and final damage/healing using authoritative combat rules. Avoid applying the same modifier to both base and final outcomes.
5. Recalculate derived state on relevant changes; resource capacity changes must not create free healing or Mana through equipment swaps or spec changes. Preserve current pool within new maximum, without refill unless an explicit effect grants it. All outcomes and training/point state server authoritative; client previews use the same inputs and show limitations for target-dependent outcomes.

Specialisation choices modify existing ability families across learned ranks, not add new buttons or a separate stat budget. Examples: stronger Hammerfall with increased Momentum cost; longer guard with a modest cooldown increase. Record affected ability, scope, rank, trigger, value/unit, stacking rule, cap and trade-off. Use deterministic modifier IDs, explicit stacking groups and ordering. Tooltips show effective amounts and costs, duration, cooldown, tick interval/count and generation as applicable; selected passive benefits and drawbacks visible. Exact numeric coefficients remain provisional.

## Resources

Use the class catalogue's resource rules, not a universal attribute-to-resource-generation multiplier. Warrior Momentum, Ranger Focus, Rogue Guile, Paladin Mana/Conviction, Mage and Priest Mana, Shaman Mana/Resonance, Druid Mana/Instinct (form dependent), Warlock Pact Charges and Necromancer Grave Essence (with Mana where specified by their catalogue). Attribute effects on these resources must be explicit and scoped; do not let Intellect or Spirit arbitrarily improve Momentum or other secondary resource generation. Resource generation events, caps, spending, upkeep and decay obey the respective catalogue. Prevent negative costs, unlimited loops, unintended permanent buffs, periodic proc recursion and target-count resource exploits; bound cooldown reduction and resource refunds.

## Required simulation and regression matrix

Every one of the 30 specialisations, across all levels 1–80 where available (core class progression before level 10). At each milestone and each rank boundary, exercise each of the five all-in allocations (all earned elective points into one attribute), an unspent pool, a balanced split, a role-recommended split, and mixed/optimised allocations. At level 80 all-in is +158 to one stat and zero elective points to the other four. Include all legal race/class starting combinations, different gear tiers, every valid passive choice combination, and representative buff/debuff and enemy archetype scenarios. Begin with fixed gear and identical deterministic enemy encounters; then run gear and talent interactions separately and use bounded search for exploitable allocations. No dodge tests as a combat feature.

For each class/spec compare:
- DPS, burst, time-to-kill and resource sustainability; damage per rank and actual incoming/outgoing damage against level-appropriate reference enemies.
- Max health, actual mitigation percentage, damage taken per second, effective health and time-to-death under physical and magical attacks; record these separately.
- Healing throughput, efficiency and sustained availability for healer paths; threat and group protection for tanks; companion/construct contribution for eligible paths.
- Verify rank transitions, target mitigation, resource caps, cooldown limits and no arithmetic overflow/underflow. Check deterministic server/UI agreement, allocation persistence and point conservation on level-up, respec, reconnect and gear changes.
- Simulate ordinary equal-level solo content at baseline gear, with role-appropriate rotation and reasonable recovery. Test late-band ranks before upgrades as well as fresh ranks. Verify no mandatory side quest/grinding required for the calibrated progression route. Use group role tests separately rather than expecting identical solo performance for all specs.

Intentional trade-offs: all-in Strength Warrior should have higher physical damage than a defensive allocation at comparable gear, but lower survival than a Stamina-focused alternative; zero elective Strength still receives automatic Strength and remains capable of ordinary solo progression, at a slower kill pace. Stamina-heavy build should have greater effective health, not necessarily higher percentage mitigation; gear and defensive talents can increase mitigation at a damage or efficiency cost. Apply the equivalent offensive/support/defensive tests to all classes. An all-in off-stat allocation may be inefficient, but a character must not become unable to progress through ordinary content solely because of elective allocation; no expectation of equal DPS, raid viability, or equal time-to-kill. Unspent points must also leave a playable baseline. Extreme optimisation must not trivialise appropriately tuned encounters, create invulnerability or unbounded output. Set quantitative acceptance envelopes for damage, survival, resource and levelling pacing from the linked level curves and playtests; no final thresholds claimed here. If extremes violate envelopes, adjust stat coefficients, baseline growth, rating conversion/caps or specific modifier stacking; preserve meaningful differences rather than forcing identical results.

Tests are required before numerical balance approval; these are test specifications, not executed regression results. Implement a deterministic headless simulation/report with reproducible fixtures, seed, rank/gear/talent inputs and per-level outputs; establish approved tolerances and use automated regression checks for subsequent formula changes. No changes to runtime or deployment as part of this document.

## Approved player-facing stat and modifier visibility

Decision approved 30 December 2026. Character screen exposes primary attributes and unspent points; relevant offensive statistics (attack/spell power, weapon damage, attack speed, critical chance/damage, penetration); defensive statistics (health, armour, physical mitigation, eligible parry/block chance/value, resistance by supported damage category); and class-appropriate resource capacities, generation and recovery. Include healing/support stats when applicable. Hide irrelevant class-specific entries. Attribute tooltips explain contributions and sources.

Character-wide modifiers must immediately update the applicable character-screen statistics after authoritative confirmation. Ability-specific modifiers must update the corresponding learned-rank tooltip in both the Ability Book and action bar, including damage/healing, resource cost/generation, cooldown, duration and periodic effects where relevant. Show before/after talent previews with benefits and drawbacks, including conditional effects and their triggers; do not present conditional or target-dependent outcomes as unconditional stats. All views use the same authoritative calculation inputs and refresh when equipment, attributes, ranks, effects or specialisation choices change. Add UI/stat parity regression coverage for each supported modifier type. Exact presentation, numeric tuning and implementation remain open.

## Approved damage resistance presentation and classification

Decision approved 30 December 2026. Display individual **Damage Resistances**, not a single magical resistance value. Armour addresses ordinary physical damage under the applicable damage-resolution rules. Fire resistance addresses fire-classified damage (including fire-classified periodic burning), Frost resistance addresses frost/ice-classified damage, and Poison resistance addresses poison/venom-classified damage, regardless of whether its source is magical. The creator authorised the recommended complete school classification on 30 December 2026. Display Fire, Frost, Lightning, Nature, Poison, Arcane, Radiant, Necrotic, Psychic and Shadow resistance separately; Physical remains armour. These are damage types, not new magic disciplines. See [classified ability catalogues and simulator evidence](TYPED_DAMAGE_RESISTANCE_AUDIT_V1.md). Coefficients, caps and exceptions remain provisional. Damage type is distinct from delivery (melee, ranged, spell, periodic) and from status-effect immunity or duration. Each damaging ability/effect declares its applicable damage type and resistance in its player-facing tooltip; mixed-type damage resolves each component against the appropriate defence, without unintended double mitigation. Display relevant resistance values and their sources on the character screen, applying the approved modifier visibility decision. Regression-test typed direct and periodic damage, resistance changes, physical versus nonphysical resolution and tooltip/authority agreement. No runtime or numeric changes are approved by this presentation decision.


The [candidate rating rules](COMBAT_RATING_RULES_V1.md) define per-school rating conversion, protection caps, school power/bonuses and penetration presentation. The fixed-gear elective matrix is a first executed regression pass, not proof of complete solo/PvP viability or an implemented character screen.
