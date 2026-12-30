# Equipment and attribute progression simulation — candidate pass 1

The extant [Stats Resources](STATS_RESOURCES.md) and [Equipment Foundation](EQUIPMENT_FOUNDATION.md) describe a bounded native development resource profile and validated main-hand equipment ownership, not final derived gear stats. [Classic Damage Resolution](CLASSIC_DAMAGE_RESOLUTION.md) separates starting amounts, outcomes and defender prevention. This pass stays in the Python balance fixtures; it does not amend runtime catalogues, item authority, loot, wire formats or existing character persistence. Reference the prior Warrior/Mage elective-allocation candidates; do not treat these values as verified Classic formulas.

## Model and decisions

- Character level 1–80, gear level at or below character level, four synthetic quality factors (worn 0.70, standard 1.00, fine 1.30, exceptional 1.60). Labels, slots, multipliers, item budget and quality levels are test candidates, not final item rarity names or equipment permissions. Eight abstract budget slots: head, chest, hands, legs, feet, main hand, off hand, accessory, weighted 12/20/8/16/8/22/8/6. The abstract off-hand lot does not imply a two-handed weapon may equip an offhand item.
- Total equipment stat points round((12+2*item level)*quality); integer slot and stat apportionment uses deterministic largest remainders. Elective allocation 2 points per character level after level one, following the existing solo fixture. Every item's attribute, precision, critical and resistance allocation sums to its budget; armour and weapon progression are separate fixed slot/quality baselines rather than purchased again with that budget.
- Five attributes (Strength, Agility, Stamina, Intellect, Spirit), four equal-budget distributions (balanced, offense, durability, endurance). Reference mixed allocations reflect role, with agility favoured for agility-oriented physical paths. Stamina differential gives 5 HP/point; Intellect gives 4 Mana/point for Mana users. Spirit changes passive fractional Mana regeneration by 0.00004/point/sec, bounded between -0.005 and +0.015 relative to class base. Other fractional recovery and rank-level costs remain unchanged. Finite consumable recovery uses existing absolute level-gate amounts; no refills.
- Reference weapon DPS is 0.30 times the existing raw DPS curve, scaled by item level and quality, with reported 90–110% damage range around DPS times sample weapon speed. Attack power reference 0.15*raw*14; 1 AP/primary physical attribute, 0.5 per other physical attribute (Agility-oriented mapping is a provisional extension). Spell power reference 0.8*raw, plus 0.35 per Intellect differential. Existing rotations retain their actual clocks and ability coefficients; the new gear effects are weighted sensitivity factors (55% fixed rank component, 45% stat component), not per-ability weapon damage rolls or native weapon-clock integration.
- Precision and critical rating affects expected output relative to a neutral reference (.95 hit probability, .10 crit, 1.5 crit multiplier); bounded differentials of +/-4 and +/-8 percentage points respectively. This is expected-value scaling on landed damage, not a new attack table, resource proc, hit-roll or crit-roll implementation. Existing class-specific hit/crit and resource mechanics remain unchanged.
- Armour rating ratio modifies existing role/form physical reduction via odds conversion (diminishing returns); capped at 75% before existing prevention/floor. Durability converts the same secondary rating points to generic nonphysical resistance, capped at 25%. Current group incoming damage distinguishes physical from nonphysical only; no verified per-school resistance, binary resist, block or PvP table. Damage and healing factors are separate; gear does not change ability ranks or fixed ward coefficients. Pet damage is affected through owner damage callback; per-pet inheritance needs a distinct pass.
- Standard balanced same-level gear is anchored exactly to every prior class-specific reference budget. Mandatory complete per-actor mappings prevent silently applying gear to only selected party members or multiplying again by legacy output/health proxies. Gear is set before combat and remains fixed throughout a dungeon route; no equip swaps, item durability, loot, set bonuses, actual class restrictions, enchants or quality currency. Specialisation identities are generated at levels 1–9 only for arithmetic continuity; gameplay specialisation unlock remains level 10.

## Results

38,400 builds validated for all 80 levels, 30 paths, four qualities and four point allocations (stat arithmetic and budget checks, not 38,400 played encounters). 352 group simulations, including 280 single bosses and 72 eight-stage dungeon routes. At level 80 each single-boss profile uses thirteen lineups and two seeds; levels 20/40 use six smaller lineups, three quality profiles and two seeds. Dungeon routes use six lineups, six profiles, two seeds and selective recovery.

| Level 80 single-boss profile | Cleared / 26 | Casualty-free | Median seconds |
|---|---:|---:|---:|
| Standard | 26 | 26 | 71.00 |
| Worn | 26 | 22 | 80.00 |
| Fine | 26 | 26 | 64.50 |
| Exceptional | 26 | 26 | 58.75 |
| Ten levels stale | 26 | 25 | 73.38 |
| Role-focused | 26 | 26 | 67.50 |
| All offense | 26 | 26 | 65.00 |
| All durability | 20 | 11 | 112.00 |

Role-focused selects durability for tanks, endurance for healers and offense for damage slots. Equal-budget all-durability is not a universal improvement: it makes encounters longer and reduces offensive and healing output. All-offense clears the standard stationary sample; this does not imply it dominates harder or different encounters. Per-role and mixed allocations warrant targeted pressure tests.

| Level 80 dungeon profile | Full clears / 12 | Casualty-free | Median seconds |
|---|---:|---:|---:|
| Standard | 12 | 12 | 263.50 |
| Worn | 11 | 6 | 285.12 |
| Fine | 12 | 12 | 246.00 |
| Role-focused | 12 | 12 | 259.38 |
| All offense | 12 | 12 | 255.88 |
| All durability | 7 | 4 | 317.62 |

At levels 20 and 40 all sampled boss quality runs cleared, with one death in the level-40 worn sample. Total 340/352 scenarios cleared, 317 casualty-free, 103 deaths; 66/72 dungeon routes cleared, 565/576 planned dungeon stages completed. All 50 standard single-boss comparisons and 12 standard dungeon comparisons matched the previous corresponding outcome, time, deaths and actor results exactly (including dungeon boundary state). Median duration includes failed attempts.

## Reproduce

From tools/balance:

```
python -m unittest mixed_class_calibration druid_calibration shaman_calibration warlock_calibration necromancer_calibration ranger_calibration rogue_calibration paladin_calibration paladin_sim raid_encounter mage_encounter priest_sim threat_sim priest_endurance consumable_calibration expedition_calibration dungeon_calibration equipment_calibration -q
python equipment_calibration.py --output equipment_results.json --workers 4
```

96 automated regression tests passed, including seven equipment tests. Generated results are not checked in. Next: targeted tank/healer gear pairings, hard encounters, mixed equipment levels and role-specific attribute tradeoffs; then replace weighted output with actual rank and per-action stat coefficients, attack outcomes, weapon speed/schools and companion inheritance. Keep candidate data provisional until verified against actual content and playtest telemetry. No live implementation or deployment.
