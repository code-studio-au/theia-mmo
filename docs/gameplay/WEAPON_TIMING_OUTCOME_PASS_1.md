# Expanded weapon timing and explicit outcome fixture — provisional pass 1

Continues ACTION_STAT_SCALING_PASS_1. No runtime, content data or release changes.

## Expanded timing

The opt-in action-scaling fixture accepts quarter-second main-hand periods between 1.5 and 3.5 seconds for Bastion, Breaker, Skirmisher, Oathguard, Dawnsworn, Lightwarden, Nightblade, Cutthroat, Saboteur, Longsight, Beastwarden, Trailkeeper and Stoneward. All comparisons preserve average candidate weapon DPS, AP, quality and point budget. The main-hand hit amount is proportionate to interval; normalised ability components remain unchanged. Default cadence stays as before, including Dawnsworn's initial swing and Bastion's legacy modulo-eight clock. Modified Bastion uses next-ready scheduling. Other timed adapters use next-ready on an eligible contact, not accumulated queued swings. Warrior main-hand elapsed clock remains as in the previous pass; Skirmisher offhand stays independent and unchanged. Ranger companion and Druid form clocks are not gear weapon clocks. Auto attempt/landed counts exclude specials; Skirmisher offhand attempt counts are separate.

130 five-player boss encounters: 13 eligible paths × 5 speeds × two seeds. One actor's speed changes at a time; party roles/other gear fixed. All cleared casualty-free. Lightwarden remains out of melee range in its healer formation, with zero auto attempts at every speed, so timing sensitivity for that path is not verified in melee.

| Main-hand seconds | Median attempts/second (12 active paths × two seeds) | Median effective DPS |
|---:|---:|---:|
| 1.5 | 0.646 | 94.29 |
| 2.0 | 0.482 | 91.30 |
| 2.5 | 0.387 | 92.56 |
| 3.0 | 0.321 | 93.96 |
| 3.5 | 0.273 | 89.90 |

Faster weapons provide more contact opportunities, which can affect Momentum and Conviction. These pooled DPS medians include individual active actions and fight clipping; they are not evidence for final weapon-speed bonuses. No item legality, dual-wield inventory schema, ranged projectile travel, movement/facing or per-weapon resource normalisation has been adopted.

## Isolated explicit outcome arithmetic

The new combat_outcomes.py is deliberately **not** inserted into existing damage callbacks: they already have some hit/crit rules and expected-value gear modifiers. Wiring both would double-count outcomes. This is an independent candidate numerical fixture, not exact verified Classic probabilities or approved attack eligibility.

- Direct physical and magical attacks use one landing roll at 95% + bounded gear bonus (±4 percentage points), followed only on landing by a 10% critical chance + bounded bonus (±8 points), with 1.5× critical magnitude. Periodic physical/magical events skip both rolls. Healing skips landing but may crit in this candidate. No dodge, parry, block, glancing, crushing, school-specific immunities, or PvP table implied.
- Landing and critical precede prevention. Physical armour is a supplied bounded fraction (0–75%); magical resistance a separate supplied fraction (0–25%). Reject incompatible prevention, never consume shield on a miss. Shield consumption respects existing 20% positive damage floor, then effective health loss/healing clips to available capacity; overkill/overhealing is separately reported. Effective >0 is necessary but not sufficient for action-specific resource eligibility.
- Integer basis-point rolls distinguish threshold boundaries. 78 combinations across categories, bounded bonuses, mitigation and two seeds; 10,000 trials each (780,000 numerical draws, not combat encounters). Largest absolute sample-mean deviation from analytic expectation was 0.555 damage/healing units at starting amount 100. Exact threshold, miss, overkill, prevention and periodic/healing checks passed.

113 automated regression tests passed. The preceding 62 standard-equipment cases were also regenerated and compared for exact actor state, elapsed time, deaths and dungeon boundary records. Values remain provisional. Next map per-action eligibility and resistance school from authored catalogues, use a single outcome resolver at existing roll sites, remove expected-value modifiers from adopted actions, and validate equivalent baseline/seeded group results. No deployment.

## Reproduce
From tools/balance:
```
python -m unittest mixed_class_calibration druid_calibration shaman_calibration warlock_calibration necromancer_calibration ranger_calibration rogue_calibration paladin_calibration paladin_sim raid_encounter mage_encounter priest_sim threat_sim priest_endurance consumable_calibration expedition_calibration dungeon_calibration equipment_calibration role_gear_calibration action_calibration timing_outcome_calibration -q
python timing_outcome_calibration.py --output timing_outcome_results.json --workers 4
```
Generated JSON is not checked in.
