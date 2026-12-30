# Necromancer simulation pass 1 — provisional

The existing 25 active families and three paths (Bonecaller, Plaguewright and Mortuary) plus the 24 talent candidates are represented in this Python fixture. No runtime implementation.

- Mana pool follows the Mage baseline, with candidate 1.3% regeneration per second and rank-gated costs. Essence starts at zero, caps at 100, and is awarded once per Mortality Mark only after actual damage lands. Qualifying damage can be periodic or construct damage; no corpse or kill requirement.
- Candidate damage multipliers: Bonecaller 0.76, Plaguewright 0.73, Mortuary 0.76. Seeded 5% direct miss and 5% direct critical checks, quarter-second event resolution. Other class budgets unchanged.
- One primary construct plus up to two additional expendable phalanx constructs (maximum three total). Replacing a husk consumes it. Reclaim returns at most half paid Essence within an 8/10 cap; natural expiration only returns up to 4 if a construct dealt damage, never for killed constructs. Owner death clears constructs and periodic state in group fixture. Construct damage is credited once to the owner and owner threat. No independent pet AI, pet aggro, corpse access, or pathing.
- Own-target bounded periodic afflictions, up to three targets per family, no refresh stacking, one intensification per applied effect. Decay Ring ticks on capped area targets. Personal wards have finite pools, duration and no additive stacking. Hard control respects boss immunity. No movement/facing/LOS simulation; slow flags do not change travel. All direct actions are instant fixture transactions, not final cast timings.
- Minion health and healing are separate; synthetic pack/splash pressure is applied to living constructs. Neither allied heals nor consumables restore minion HP.

## Reproduction

From tools/balance:

```
python -m unittest necromancer_calibration ranger_calibration rogue_calibration paladin_calibration paladin_sim raid_encounter mage_encounter priest_sim threat_sim priest_endurance consumable_calibration -q
python necromancer_calibration.py
```

47 automated tests passed. Sweep includes 960 solo scenarios across levels 1–80, 48 talent combinations, 192 group scenarios including baseline, and 16 matched level-80 comparisons.

All paths defeated a single equal-level enemy at all 80 levels with and without preparation. No baseline three-enemy simultaneous fight cleared, even fully prepared, and none of the 48 talent configurations cleared that level-80 stress. In the stationary fixture, level-80 fully prepared Mortuary survived 55s versus Bonecaller and Plaguewright at 30.25s. These are head-on pressure tests, not real control or minion-tanking viability.

Necromancer substitutions (excluding baseline) cleared 57/72 unprepared and 68/72 fully prepared runs; 38 and 58 respectively were casualty-free. The prepared group still fails some harder cases.

### Matched level-80 boss DPS (seed 0)

| Path | 5-player unprepared | 5-player full | 10-player unprepared | 10-player full |
|---|---:|---:|---:|---:|
| Mage baseline | 79.7 | 90.9 | 69.2 | 73.3 |
| Bonecaller | 89.5 | 94.2 | 80.7 | 94.9 |
| Plaguewright | 94.4 | 92.1 | 83.7 | 100.8 |
| Mortuary | 80.0 | 81.0 | 75.8 | 85.8 |

Level-80 five-player prepared Bonecaller construct DPS is 31.1 of 94.2 (33%). In the unprepared ten-player matched encounter Bonecaller and Plaguewright end at 0.28% and 0.14% Mana. With full preparation that rises to 21.04% and 10.35%. Some unprepared paths incur deaths. DPS changes with encounter length, damage clipping and the seed; these are not player performance guarantees.

## Follow-up

Validate real constructs as separate targetable entities, minion threat transfer/ownership, aggro and navigation, timed casting/movement, gear, persistent injuries and multi-wave resource recovery. In particular, re-evaluate extended fight Plaguewright damage and Mortuary control utility once these systems exist. Retain these values as provisional; no changes to runtime or deployed game.

## Prepared failure isolation — follow-up rerun

Reproduced the 47-test regression suite successfully and reran all 72 fully prepared Necromancer substitutions. All four failures occur at level 80 and 1.25 encounter scaling; no failure occurs at the standard scale. In all four cases every tank died before the party wiped.

| Party size | Path | Seed | Boss health remaining | Player deaths |
|---:|---|---:|---:|---:|
| 5 | Mortuary | 0 | 2.41% | 5 |
| 5 | Mortuary | 1 | 2.55% | 5 |
| 10 | Bonecaller | 0 | 1.51% | 10 |
| 10 | Mortuary | 1 | 1.88% | 10 |

Matched prepared Mage-only baseline cleared all four level-80 1.25-scale size/seed comparisons, but incurred tank deaths in three of those four runs. Plaguewright cleared all four, with casualties in each. These results are evidence of limited pressure tolerance and a narrow clearance margin, not proof that Necromancer resource mechanics alone caused the failures. Retain the current provisional budgets rather than tuning every stress scenario to guarantee a clear; revisit Mortuary control and Bonecaller companion survivability after positioning, threat, casting and encounter mechanics are represented. No runtime or release changes.
