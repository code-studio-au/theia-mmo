# Role equipment optimisation — provisional pass 1

Builds on EQUIPMENT_STAT_SIMULATION_PASS_1. Adds equal-budget guard (35% primary/65% Stamina, half secondary budget resistance/half precision), sustain (45% Intellect/15% Stamina/40% Spirit), and hybrid (45% primary/30% Intellect/15% Stamina/10% Spirit, merging overlapping attributes). These are synthetic test distributions, not item recommendations or locked progression. Existing four builds and coefficients are unchanged.

## Scope

All level 80 with two seeds. The 1,200 tank/healer scenarios cover all 15 tank/healer pairings with fixed Emberwright/Cutthroat/Beastwarden damage slots. Standard and 125% difficulty use four tank and four healer distributions independently; a smaller matrix compares dungeon and mixed-quality scenarios (worn tank, fine healer). The 468 damage-slot scenarios change just one DPS slot (all 22 paths) with fixed baseline roster: Bastion, Mender, Emberwright and Beastwarden in the remaining slots. Six hybrid damage paths additionally test hybrid and sustain. Standard, movement and 125% difficulty profiles. Telemetry includes effective incoming damage, pre-ward mitigation, minimum HP sampled after each hit, target ticks, resource and healing metrics. Aggregate prevention includes existing tank guard effects, not just armour. The simulation does not rank classes by harm alone, and no equipment budgets or class coefficients are retuned.

| Profile | Runs | Cleared | Clean |
|---|---:|---:|---:|
| Tank/healer standard | 480 | 480 | 480 |
| Tank/healer hard | 480 | 475 | 355 |
| Tank/healer dungeon | 120 | 120 | 119 |
| Tank/healer mixed grade | 120 | 120 | 120 |
| DPS standard | 156 | 156 | 156 |
| DPS hard | 156 | 140 | 46 |
| DPS movement | 156 | 156 | 156 |

Total 1,647 of 1,668 clears, 1,432 casualty-free. 387 player deaths, not 387 wipes. All 30 specialisations exercised.

### Hard tank/healer comparisons

Marginal results aggregate over all opposing role builds, pairings and seeds; not matched recommendations for every path.

| Tank allocation | Clear/120 | Tank deaths | Median minimum tank HP % | Median tank aggro % |
|---|---:|---:|---:|---:|
| Balanced | 120 | 36 | 26.45 | 94.66 |
| Guard | 119 | 21 | 35.61 | 96.44 |
| Durability | 120 | 20 | 36.52 | 95.92 |
| Offense | 116 | 48 | 9.86 | 94.62 |

| Healer allocation | Clear/120 | Player deaths | Median final Mana % |
|---|---:|---:|---:|
| Balanced | 120 | 22 | 2.27 |
| Sustain | 120 | 22 | 3.40 |
| Endurance | 115 | 132 | 4.47 |
| Offense | 120 | 2 | 7.64 |

Durability/guard increase tank safety at equal budget; offense sacrifices tank health. Healer offense increases Intellect and therefore throughput and maximum Mana in this candidate model. Excessive Spirit investment leaves insufficient Intellect, reduces output and increases deaths. Do not conclude Spirit is inherently weak or lock healer offense as optimal: healing crit, actual per-action coefficients, varied damage timelines and independent recovery policies are missing.

Damage-slot hard clears: balanced 43/44, offense 43/44, durability 30/44. Selected hybrid paths clear 12/12 on hybrid and sustain, but those samples are not comparable to all-path allocation totals; standard median effective DPS for balanced/offense/durability is 91.30/99.99/73.10. Movement runs all clear; static ranges still do not capture actual movement mechanics.

## Reproduce

From tools/balance:
```
python -m unittest mixed_class_calibration druid_calibration shaman_calibration warlock_calibration necromancer_calibration ranger_calibration rogue_calibration paladin_calibration paladin_sim raid_encounter mage_encounter priest_sim threat_sim priest_endurance consumable_calibration expedition_calibration dungeon_calibration equipment_calibration role_gear_calibration -q
python role_gear_calibration.py --output role_gear_results.json --workers 4
```

101 regression tests passed. Next implement opt-in rank-level stat scaling and weapon timing; distinguish healing, physical, magic and companion action components rather than blanket multipliers. All results provisional; no live deployment.
