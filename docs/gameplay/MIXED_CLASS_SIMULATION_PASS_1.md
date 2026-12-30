# Mixed class simulation pass 1 — provisional

The individual class fixture previously supported one substitution at a time. An optional slot-to-path lineup now composes existing adapters in the same battle (including duplicates), keeping each actor's resource ledger, cooldowns, wards, periodic effects, companion ownership and seed independent. The legacy single-substitution interface remains available. All 71 prior regression tests and six new mixed-fixture tests pass.

## Scope and assumptions

- 12 explicit lineups across exploratory 5, 10, 20 and 40 player sizes. One tank in five-player fixtures, two tanks in larger fixtures, one healer per party. The sizes are testing envelopes, not final raid-size decisions.
- 28 integrated specialisation paths across all ten class identities; Warrior Breaker/Skirmisher are not yet integrated into this group adapter. Warrior Bastion and Mage group rotations remain existing subsets, not the complete catalogues. Priest Penitent can exercise its offensive path in a damage slot. No race/class availability enforcement, production party authority or runtime combat implementation.
- Melee/ranged positions use the existing static range/hazard proxies. The movement sensitivity profile uses three seconds per twenty seconds for supported melee adapters and Ranger ranged movement; other casters only have their existing hazard cancellation logic. No full spatial combat, facing, navigation or pathing.
- Gear proxy changes player HP and damage/healing output by ±10% while preserving enemy budgets, level curves, Mana pools and actual ability gates. This is a sensitivity test, not itemization, gear stat allocation, armour/resistance progression or loot tables. Personal ward amounts remain level-based.
- Finite consumables use the existing shared family cooldown. Actor-level results report damage, healing where tracked, absorbed damage, alive state, resource counters, companion damage attributed once to owner, minimum Mana and living time below 10% Mana. This tests in-fight endurance only; no multi-pull persistence, rest, resurrection, or full expedition recovery.
- Class-specific budgets are unchanged. Mixed actor seeds derive from roster slot index, so cross-profile comparisons use the same lineup/seed, not a claim of identical RNG draws after different decisions.

## Reproduction

From tools/balance:

```
python -m unittest mixed_class_calibration druid_calibration shaman_calibration warlock_calibration necromancer_calibration ranger_calibration rogue_calibration paladin_calibration paladin_sim raid_encounter mage_encounter priest_sim threat_sim priest_endurance consumable_calibration -q
python mixed_class_calibration.py --output mixed_class_results.json --workers 4
```

77 tests passed. Matrix covers 252 encounters: 24 runs per level-80 profile (12 lineups, two seeds), plus 18 each at levels 20 and 40 using smaller prepared lineups. Output JSON is generated, not a checked-in artifact.

## Level-80 profile results

| Profile | Clear | Casualty-free | Total player deaths | Median encounter seconds | Median healer time below 10% Mana |
|---|---:|---:|---:|---:|---:|
| Prepared, normal | 24/24 | 24 | 0 | 73.50 | 27.8% |
| Unprepared, normal | 24/24 | 20 | 6 | 77.62 | 47.9% |
| Prepared, 125% boss scale | 20/24 | 11 | 44 | 95.62 | 50.4% |
| Prepared, movement proxy | 24/24 | 24 | 0 | 75.75 | 30.7% |
| Prepared, undergear proxy | 24/24 | 20 | 5 | 82.75 | 35.9% |
| Prepared, overgear proxy | 24/24 | 24 | 0 | 67.00 | 18.9% |
| Coordinated, stacked | 24/24 | 22 | 3 | 73.38 | 31.0% |
| Uncoordinated, spread | 22/24 | 10 | 37 | 73.38 | 33.2% |
| Uncoordinated, stacked | 22/24 | 9 | 46 | 73.38 | 35.6% |

Mana statistic is the median across scenarios of summed living healer-seconds below threshold divided by healer count and encounter elapsed time; not a measure of inability to cast every action. Deaths may include all members of a wiped group. Median time includes failures and is not a success-only speed ranking.

Level 20: 18/18 clears, 14 casualty-free. Level 40: 18/18 clears, all casualty-free. Total 244/252 clears, 196 casualty-free. Both 10-player baseline seeds fail under uncoordinated play with either placement; spread reduces residual boss HP and deaths across the larger matrix. Hard prepared failures occur in the baseline or all-caster five-player roster and one ten-player baseline seed. All four of the sampled 20-player and both sampled 40-player hard runs clear; investigate whether raid size or role mix makes those fixtures comparatively lenient, not evidence that large raid encounters are ready.

## Conclusions and next step

Standard prepared compositions are reliably viable in this small stationary sample. Coordination, placement and preparation materially change results without engineering universal wins. Longer and undergeared encounters leave healers low on Mana; even standard prepared large groups can exhaust reserves. Validate more seeds and specific encounter profiles before adjusting class budgets. Next add Warrior damage adapters, repeated pulls/boss waves with persistent resources and finite supplies, more realistic equipment and separate spatial/encounter mechanics, and broader composition coverage. No changes to live gameplay, server combat or release.
