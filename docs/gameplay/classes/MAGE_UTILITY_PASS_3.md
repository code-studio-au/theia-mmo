# Mage remaining ability coverage — pass 3, provisional

Reproduce from tools/balance: `python -m unittest mage_utility -q` (8 tests passed) and `python mage_utility.py --csv mage-utility-results.csv`. Isolated deterministic casts at rank gates and level 80, seven attribute allocations, sixteen passive choice combinations, 1/3/5 enemies and clustered/spread positions. 20,832 fixture rows completed. Combined Mana candidate from pass 2 applied to rank costs. These are single-cast cases with large target HP, not 20,832 full fights.

| Ability | Level 80 mixed, default talent choices, 5 clustered enemies | Result |
|---|---|---|
| Unbind | 12 Mana | Eligible ward removed; ineligible ward protected in test |
| Prism Burst | 122 Mana | 3 targets, 282.91 effective damage total |
| Folded Ward | 92 Mana | 12% ally reduction for 6 seconds |
| Heatwake | 126 Mana | 3 targets, 685.80 effective damage across 12 ticks |
| Furnace Pulse | 170 Mana | 4 targets, 657.67 effective damage |
| Crown of Embers | 214 Mana | 1 target, 361.28 damage; preparation consumed |
| Shiver Field | 88 Mana | 3 targets slowed, no damage |
| Winter Pattern | 205 Mana | 4 targets, 852.13 damage and slow |
| Mirrored Thread | 88 Mana | Eligible distraction, no forced player targeting; damage breaks it |
| Pattern Cascade | 162 Mana | 3 distinct chained targets, 417.16 effective damage |

All 25 Mage ability families have now been exercised across the separate pass 1 and pass 3 harnesses (15 + 10). Relevant passive tier choices for these abilities represented. Primary and secondary damage separate, explicit caps and range, cooldown/GCD gating, cost once; damage threat equals actual target HP loss, including periodic ticks. The focused checks do not qualify all 24 passive effects together, spell resistance/crit/avoidance, actual pathing, full timed control, interrupted casts, group threat or party healing. Heatwake ticks are evaluated on static target positions, not an asynchronous movement simulation. The simplified ward/mitigation floor is a fixture, not the shared engine pipeline. Crown preparation is supplied by the fixture; the integrated rotation must earn it. Mirrored Thread tracks distraction and break on damage only, not an AI targeting simulation. No arena, PvP, or engine verification. Exact numerical values remain provisional. Next combine these effects with the original caster rotations, run multi-target, sustained and group cases, compare damage/survival/control by role rather than enforcing identical kill times. No merge or deployment.
