# Five-player dungeon sequence simulation — provisional pass 1

This extends the persistent expedition fixture into a generic dungeon route (not a named canonical Theia dungeon, map, or runtime implementation). All existing class coefficients, resource budgets and role adapters remain unchanged.

## Encounter route

| Stage | Encounter |
|---:|---|
| 1 | Ordinary pack |
| 2 | Elite group |
| 3 | Ordinary pack |
| 4 | Miniboss |
| 5 | Ordinary pack |
| 6 | Elite group |
| 7 | Ordinary pack |
| 8 | Final boss |

Normal packs contain three melee enemies and one interruptible caster, each with 85% of the equal-level solo enemy HP. An elite group has one leader with three times solo enemy HP and two ordinary melee escorts. Ordinary swings are 4.5% of baseline player HP; elite swings are 11%, before mitigation, scale and existing variance. Ordinary and elite caster bursts use 3.5% and 7.5% of baseline HP respectively. The miniboss has 65% of the existing group boss HP budget, with the same provisional boss mechanics. The final boss preserves the previous full budget. Boss adds and phases remain the existing fixture. These are explicit candidate enemy profiles, not a final tuning decision.

Stage state records enemy type through stage labels, number spawned/defeated (including summoned adds), remaining enemy HP percentage, deaths, failed casts, elapsed ticks and per-actor start/end health, Mana, secondary resources, cooldowns and remaining consumables. Enemy IDs are unique; only encounter-local state resets. The dormant boss sentinel prevents boss-only mechanics during packs; only designated casters initiate spells. No resurrection, replenishment or health/Mana reset between stages. With a rest plan, the existing timed recovery model applies; short rest may consume a recovery item before its full duration. The aggregate legacy adds counter includes initial nonboss enemies for dungeon routes; use stage counts for encounter reporting.

## Calibration

Six existing five-player lineups (baseline, melee, Warrior, summons, caster, control), two seeds each. At level 80 test eight profiles; levels 20 and 40 test the prepared full-rest profile. All use finite per-character stocks of three eligible potions of each type, plus the existing food/drink/buff quantities when prepared.

Selective recovery uses 20 seconds before the miniboss, after the miniboss, and before the final boss (60 seconds total). Short rest uses ten seconds between every stage (70 seconds total); full rest uses twenty seconds each time (140 seconds total). The chain profile schedules zero rest. No player movement between packs is simulated; these times are explicit rest intervals, not travel estimates.

| Level | Profile | Full clears | Casualty-free | Stages cleared (of 96) | Deaths | Median route time (s) |
|---:|---|---:|---:|---:|---:|---:|
| 20 | Full rest | 12/12 | 12 | 96 | 0 | 301.8 |
| 40 | Full rest | 12/12 | 12 | 96 | 0 | 315.5 |
| 80 | Chain | 6/12 | 3 | 90 | 33 | 215.1 |
| 80 | Short rest | 12/12 | 11 | 96 | 1 | 272.4 |
| 80 | Full rest | 12/12 | 12 | 96 | 0 | 340.8 |
| 80 | Selective | 12/12 | 12 | 96 | 0 | 263.5 |
| 80 | Unprepared | 8/12 | 3 | 92 | 27 | 362.1 |
| 80 | 125% difficulty | 8/12 | 3 | 92 | 27 | 391.9 |
| 80 | Movement | 12/12 | 12 | 96 | 0 | 348.1 |
| 80 | Undergear | 12/12 | 11 | 96 | 1 | 363.6 |

Total: 106/120 completed routes, 91 casualty-free, 946/960 planned stages cleared, 89 player deaths. All 14 failed routes fail at the final boss. The median includes failures, so route-time comparisons with failed profiles are not comparisons of successful clear speed.

Prepared selective rest cleared the same sample without casualties as full rest while reducing median elapsed route time by 77.3 seconds (22.7%). Across those 12 runs, selective rest consumed 96 drinks and 26 food versus full rest's 150 drinks and 38 food; potion use was 70 versus 67. However median final healer Mana was only 4.39% for selective vs 7.20% for full rest; these successes are not proof of robust endurance. Chain groups tend to arrive exhausted. Do not tune final boss difficulty down based only on accumulated pressure in this small sample.

## Verification

From tools/balance:

```
python -m unittest mixed_class_calibration druid_calibration shaman_calibration warlock_calibration necromancer_calibration ranger_calibration rogue_calibration paladin_calibration paladin_sim raid_encounter mage_encounter priest_sim threat_sim priest_endurance consumable_calibration expedition_calibration dungeon_calibration -q
python dungeon_calibration.py --output dungeon_results.json --workers 4
```

89 automated regression tests passed, including six new route checks. The previous 274 mixed single-encounter matrix results were regenerated and compared exactly equal. Generated JSON is not checked in. The enemy roles, rest intervals, static positioning and limited movement are simulation assumptions; no actual world geometry, group travel, patrols, line of sight, affixes, itemization, resurrection or runtime AI. Next: test altered pack shapes and healer/tank combinations, shorter/longer boss patterns and gear scaling; more seeds, then compare actual playtest telemetry. No gameplay values have been locked and nothing has been deployed.
