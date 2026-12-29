# Linked progression curves — proposed v1

Status: numerical design baseline for review, 30 December 2026. Not production balance or runtime implementation. Extends [character stats](CHARACTER_STATS_AND_MODIFIERS_V1.md), [unified damage](UNIFIED_DAMAGE_MODEL_V1.md) and established XP/quest progression decisions. All numerical values in this document are proposed independent starting targets, not copied Classic values or live-game measurements.

## Reference encounter and targets

Reference: one ordinary equal-level enemy, one player with expected level-appropriate equipment, trained rank, automatic class growth plus role-appropriate elective allocation, reasonable rotation, no exceptional encounter effects. Use representative solo DPS profile as calibration, not an identical requirement on every role/class; compare healers/tanks separately and test all-in/off-stat/unspent allocations for viable ordinary progression. Target effective health loss 25% of player HP over the fight before self-healing and active defensive cooldowns (initial discussion range 20–35%). Later levels permit more complex fights rather than exponential time-to-kill. No global character-level multiplier on actual ability damage; these are level-based target outputs to calibrate ranks, stats, equipment, abilities and encounters against. Enemy attack speed, armour and resistance remain distinct parameters.

For level L in [1,80], n = L − 1 and p = 1 + 0.07n. Round HP and XP half up to whole units for table purposes; keep precision in target calculations:
- H_player = round(100 × p^1.60).
- H_enemy = round(70 × p^1.65).
- Reference fight duration T = 8 + 10n/79 seconds.
- Effective player DPS target = H_enemy / T, after the reference enemy's mitigation.
- Effective enemy DPS target = 0.25 × H_player / T, after reference player mitigation and before explicit self-healing/active defence. This is not raw damage; solve the raw enemy attack profile using actual reference mitigation, attack interval, hit outcomes and specials. Do not apply mitigation twice.
- For an ordinary enemy with 2 s attack interval and no special damage, effective damage/attack is approximately 2 × effective DPS (discrete opening/closing swing timing must be simulated). Example at level 20: target 9.30 incoming DPS, approximately 18.60 effective damage per swing. A fast archetype can have lighter hits; a slow one heavier hits; burst/magic, armour/health and behaviour vary intentionally. Budget special damage inside the total, not on top of full baseline swing DPS.
- HP targets are reference effective character/creature totals, not additive level grants. Fit initial health and Stamina coefficients plus gear to the target; do not grant H_player separately and also count all Stamina growth. Fit rank/weapon/power damage against the DPS targets without double-dipping. Gear outliers and specialisation choices can differ. Caps/mitigation obey proposed unified damage design.

## Experience

XP required to advance from L to L+1 (L=1..79) = round(500 × (1 + 0.08n)^2.20). Cumulative XP at level 1 is zero, C(L)=sum of all earlier level requirements. Level 80 has no next-level threshold. Candidate expected minutes per level = 8 + 0.85n (excluding optional detours and idle time; includes travel, objectives, ordinary combat and turn-ins). Total reference campaign ~54.18 hours; levels 1–20 ~4.96 hours. These playtime goals are provisional, not measured.

Quest rewards are budgeted against required XP, not a flat universal quest reward. First-pass baseline: 75% of required XP from main-story completion rewards and 25% from the ordinary enemy kills/required activities naturally on that route. No optional quest or additional grinding required; noncombat chapters can substitute main quest/objective XP for any missing kill budget, so no mandatory kill quota. Track main quest completions, unique required encounters, incidental kills, objective rewards (if any), optional XP and actual cumulative XP separately; don't count the same objective reward twice. For each zone/level band, allocate main rewards by estimated active quest time, effort, difficulty and story milestones. Use encounter kill XP budgets based on expected number and difficulty of unique kills; calibrate rewards so normal route reliably reaches each required level gate and level 20. Example at L1, 500 XP to L2: a 375 XP main-reward budget plus 125 XP required activity budget, not necessarily one quest or ten enemies. Final individual rewards must derive from actual quest inventory and objective routes.

Across all eight 1–20 campaigns (existing 234 main / 135 optional quests), initial target is 34,006 cumulative XP at level 20 (from zero). Comparable play time and effort, not identical quest counts. Reconcile each route against sequential minimum levels and regional handoffs; use actual quest-binding registry when available. Allocate integer rewards deterministically within each milestone budget, preserve stable quest IDs, track over/under-run; no changes to actual quest requirements or rewards in this pass. Optional branches remain genuinely optional and reward extra progress, equipment, lore or convenience; monitor overlevelling and avoid trivialising later content. Design and test level-difference XP factors for kills and quests, eligibility/contribution and anti-repeat exploit rules before implementation (not decided here). Level 1–20 quest journal cap five and usual one-to-three pacing remain unchanged. Later 20–40 race routes and shared 40–80 campaign require their own route budgets.

## Full numerical target table

DPS columns are effective target output against reference defences, not raw weapon/swing or ability rank amounts. Next XP is the delta for the current level; cumulative is XP upon reaching that level. Times are minutes per level (XP/leveling) and seconds per encounter. Rounding display only, formulas govern.

| Level | Player HP | Enemy HP | Fight sec | Player DPS | Enemy DPS | Next XP | Cumulative XP | Min/level |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 100 | 70 | 8.0 | 8.75 | 3.13 | 500 | 0 | 8.0 |
| 2 | 111 | 78 | 8.1 | 9.60 | 3.41 | 592 | 500 | 8.8 |
| 3 | 123 | 87 | 8.3 | 10.54 | 3.73 | 693 | 1092 | 9.7 |
| 4 | 136 | 96 | 8.4 | 11.46 | 4.06 | 803 | 1785 | 10.6 |
| 5 | 148 | 105 | 8.5 | 12.34 | 4.35 | 921 | 2588 | 11.4 |
| 6 | 162 | 115 | 8.6 | 13.32 | 4.69 | 1048 | 3509 | 12.3 |
| 7 | 175 | 125 | 8.8 | 14.27 | 4.99 | 1185 | 4557 | 13.1 |
| 8 | 189 | 135 | 8.9 | 15.19 | 5.32 | 1330 | 5742 | 13.9 |
| 9 | 204 | 146 | 9.0 | 16.20 | 5.66 | 1485 | 7072 | 14.8 |
| 10 | 219 | 157 | 9.1 | 17.18 | 5.99 | 1649 | 8557 | 15.6 |
| 11 | 234 | 168 | 9.3 | 18.13 | 6.31 | 1822 | 10206 | 16.5 |
| 12 | 249 | 180 | 9.4 | 19.16 | 6.63 | 2005 | 12028 | 17.4 |
| 13 | 265 | 191 | 9.5 | 20.07 | 6.96 | 2198 | 14033 | 18.2 |
| 14 | 282 | 204 | 9.6 | 21.15 | 7.31 | 2400 | 16231 | 19.0 |
| 15 | 298 | 216 | 9.8 | 22.10 | 7.62 | 2612 | 18631 | 19.9 |
| 16 | 315 | 229 | 9.9 | 23.13 | 7.96 | 2833 | 21243 | 20.8 |
| 17 | 333 | 242 | 10.0 | 24.14 | 8.30 | 3065 | 24076 | 21.6 |
| 18 | 351 | 255 | 10.2 | 25.12 | 8.64 | 3307 | 27141 | 22.4 |
| 19 | 369 | 269 | 10.3 | 26.17 | 8.98 | 3558 | 30448 | 23.3 |
| 20 | 387 | 283 | 10.4 | 27.20 | 9.30 | 3820 | 34006 | 24.1 |
| 21 | 406 | 297 | 10.5 | 28.20 | 9.64 | 4092 | 37826 | 25.0 |
| 22 | 425 | 311 | 10.7 | 29.18 | 9.97 | 4374 | 41918 | 25.8 |
| 23 | 444 | 326 | 10.8 | 30.23 | 10.29 | 4666 | 46292 | 26.7 |
| 24 | 464 | 341 | 10.9 | 31.25 | 10.63 | 4969 | 50958 | 27.6 |
| 25 | 484 | 356 | 11.0 | 32.25 | 10.96 | 5282 | 55927 | 28.4 |
| 26 | 505 | 372 | 11.2 | 33.32 | 11.31 | 5606 | 61209 | 29.3 |
| 27 | 525 | 387 | 11.3 | 34.27 | 11.62 | 5940 | 66815 | 30.1 |
| 28 | 546 | 403 | 11.4 | 35.30 | 11.96 | 6285 | 72755 | 30.9 |
| 29 | 568 | 419 | 11.5 | 36.29 | 12.30 | 6640 | 79040 | 31.8 |
| 30 | 589 | 436 | 11.7 | 37.36 | 12.62 | 7006 | 85680 | 32.6 |
| 31 | 611 | 453 | 11.8 | 38.40 | 12.95 | 7383 | 92686 | 33.5 |
| 32 | 633 | 470 | 11.9 | 39.42 | 13.27 | 7770 | 100069 | 34.3 |
| 33 | 656 | 487 | 12.1 | 40.41 | 13.61 | 8169 | 107839 | 35.2 |
| 34 | 679 | 504 | 12.2 | 41.39 | 13.94 | 8578 | 116008 | 36.0 |
| 35 | 702 | 522 | 12.3 | 42.43 | 14.26 | 8998 | 124586 | 36.9 |
| 36 | 725 | 540 | 12.4 | 43.44 | 14.58 | 9430 | 133584 | 37.8 |
| 37 | 749 | 558 | 12.6 | 44.44 | 14.91 | 9872 | 143014 | 38.6 |
| 38 | 773 | 577 | 12.7 | 45.49 | 15.24 | 10325 | 152886 | 39.5 |
| 39 | 797 | 595 | 12.8 | 46.45 | 15.55 | 10790 | 163211 | 40.3 |
| 40 | 822 | 614 | 12.9 | 47.46 | 15.89 | 11265 | 174001 | 41.1 |
| 41 | 847 | 633 | 13.1 | 48.46 | 16.21 | 11752 | 185266 | 42.0 |
| 42 | 872 | 653 | 13.2 | 49.51 | 16.53 | 12250 | 197018 | 42.9 |
| 43 | 897 | 672 | 13.3 | 50.46 | 16.84 | 12760 | 209268 | 43.7 |
| 44 | 923 | 692 | 13.4 | 51.48 | 17.17 | 13280 | 222028 | 44.5 |
| 45 | 949 | 712 | 13.6 | 52.47 | 17.48 | 13813 | 235308 | 45.4 |
| 46 | 975 | 733 | 13.7 | 53.52 | 17.80 | 14356 | 249121 | 46.3 |
| 47 | 1001 | 753 | 13.8 | 54.48 | 18.10 | 14911 | 263477 | 47.1 |
| 48 | 1028 | 774 | 13.9 | 55.49 | 18.42 | 15478 | 278388 | 47.9 |
| 49 | 1055 | 795 | 14.1 | 56.48 | 18.74 | 16056 | 293866 | 48.8 |
| 50 | 1082 | 816 | 14.2 | 57.45 | 19.05 | 16645 | 309922 | 49.6 |
| 51 | 1110 | 837 | 14.3 | 58.41 | 19.37 | 17247 | 326567 | 50.5 |
| 52 | 1137 | 859 | 14.5 | 59.42 | 19.66 | 17860 | 343814 | 51.4 |
| 53 | 1165 | 881 | 14.6 | 60.42 | 19.97 | 18484 | 361674 | 52.2 |
| 54 | 1194 | 903 | 14.7 | 61.39 | 20.29 | 19120 | 380158 | 53.0 |
| 55 | 1222 | 925 | 14.8 | 62.35 | 20.59 | 19769 | 399278 | 53.9 |
| 56 | 1251 | 947 | 15.0 | 63.29 | 20.90 | 20428 | 419047 | 54.8 |
| 57 | 1280 | 970 | 15.1 | 64.29 | 21.21 | 21100 | 439475 | 55.6 |
| 58 | 1309 | 993 | 15.2 | 65.26 | 21.51 | 21784 | 460575 | 56.4 |
| 59 | 1339 | 1016 | 15.3 | 66.22 | 21.82 | 22479 | 482359 | 57.3 |
| 60 | 1368 | 1039 | 15.5 | 67.17 | 22.11 | 23187 | 504838 | 58.1 |
| 61 | 1398 | 1063 | 15.6 | 68.16 | 22.41 | 23906 | 528025 | 59.0 |
| 62 | 1429 | 1087 | 15.7 | 69.14 | 22.72 | 24638 | 551931 | 59.9 |
| 63 | 1459 | 1111 | 15.8 | 70.10 | 23.02 | 25381 | 576569 | 60.7 |
| 64 | 1490 | 1135 | 16.0 | 71.05 | 23.32 | 26137 | 601950 | 61.5 |
| 65 | 1521 | 1159 | 16.1 | 71.98 | 23.62 | 26904 | 628087 | 62.4 |
| 66 | 1552 | 1184 | 16.2 | 72.96 | 23.91 | 27684 | 654991 | 63.3 |
| 67 | 1583 | 1208 | 16.4 | 73.86 | 24.20 | 28476 | 682675 | 64.1 |
| 68 | 1615 | 1233 | 16.5 | 74.81 | 24.50 | 29280 | 711151 | 64.9 |
| 69 | 1647 | 1258 | 16.6 | 75.75 | 24.79 | 30097 | 740431 | 65.8 |
| 70 | 1679 | 1284 | 16.7 | 76.73 | 25.08 | 30925 | 770528 | 66.7 |
| 71 | 1711 | 1309 | 16.9 | 77.64 | 25.37 | 31766 | 801453 | 67.5 |
| 72 | 1744 | 1335 | 17.0 | 78.59 | 25.67 | 32620 | 833219 | 68.3 |
| 73 | 1777 | 1361 | 17.1 | 79.53 | 25.96 | 33485 | 865839 | 69.2 |
| 74 | 1810 | 1387 | 17.2 | 80.45 | 26.25 | 34363 | 899324 | 70.0 |
| 75 | 1843 | 1413 | 17.4 | 81.36 | 26.53 | 35254 | 933687 | 70.9 |
| 76 | 1877 | 1440 | 17.5 | 82.32 | 26.82 | 36156 | 968941 | 71.8 |
| 77 | 1911 | 1466 | 17.6 | 83.20 | 27.11 | 37072 | 1005097 | 72.6 |
| 78 | 1944 | 1493 | 17.7 | 84.13 | 27.39 | 38000 | 1042169 | 73.5 |
| 79 | 1979 | 1520 | 17.9 | 85.04 | 27.68 | 38940 | 1080169 | 74.3 |
| 80 | 2013 | 1548 | 18.0 | 86.00 | 27.96 | — | 1119109 | — |

## Calibration and acceptance

Generation check: all 80 rows calculated, positive health/DPS, strictly increasing health, DPS and cumulative XP; 79 nonzero next-level requirements; L80 terminal; reference continuous fight loss = 25% by definition. No actual rotation or damage simulation has been executed; targets are self-consistent arithmetic, not evidence of balance. Discrete swing timing, mitigation rating conversion, crit/variance and role sustain require simulation.

Next design pass: equipment budgets (weapons, armour, attributes, rarity) and per-ability rank coefficients, damage/healing, resource costs, cooldowns and periodic budgets. Calibrate together to the level target rather than separately multiplying power growth. Use distinct expected gear tiers; establish starting stat baselines and five-attribute conversions before numerical ability assignments. Build deterministic headless combat and XP route fixtures, record assumptions and exact gear/rotation, compare 30 specs at every relevant rank gate, all-in/off-stat/unspent allocations, including buffs/mitigation/DoTs/companions and PvP-specific scenarios separately. Measure time-to-kill, incoming damage, EHP, resource sustain, healer throughput, party defensive role, and XP/time across eight racial routes. Derive tolerances from test results; do not declare a target passed because the equation was constructed to match it. No game engine changes, merges, deployments or verified live balancing here.
