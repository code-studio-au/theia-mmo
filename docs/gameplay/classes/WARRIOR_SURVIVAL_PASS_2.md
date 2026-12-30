# Warrior defensive stress simulation — pass 2

30 Dec 2026. Script tools/balance/warrior_survival.py commit a85efd3d7ed812316414c1d44827bc6d9ee184c9, imports first solo simulation's target curves. Independent from engine.

Executed:
```
python -m unittest discover -s tools/balance -p warrior_survival.py -v
python tools/balance/warrior_survival.py --csv /tmp/survival-results.csv
```
Six tests passed: combined floor, school selection, determinism, stamina direction, group protection, resource conservation and actual coverage of all seven defensive ability names. 10,250 executions including 10,018 deaths under deliberately continuous 90-second pressure; repeated default/some irrelevant talent combinations, not 10,250 independent real combat encounters. Damage never stops when player attacks. Death here is expected; measure time to death/censor at 90s rather than kill success. Level 1–80 core/specs, seven allocations, five profiles; all 16 max-level passive choice labels and group-protection enabled/disabled controls at eligible milestone levels. Provisional HP coefficients and armour as pass 1. 

| L80 spec/profile | All strength seconds | Mixed seconds | All stamina seconds |
|---|---:|---:|---:|
| Bastion physical | 70 | 84 | 90+ |
| Bastion three physical attackers | 25.25 | 33.25 | 38 |
| Bastion magic | 46 | 56 | 66 |
| Bastion burst | 72 | 88 | 90+ |
| Bastion mixed damage | 56 | 68 | 80 |
| Breaker physical | 66 | 82 | 90+ |
| Breaker three attackers | 24 | 28.5 | 34 |
| Breaker magic | 44 | 54 | 64 |
| Skirmisher physical | 66 | 82 | 90+ |
| Skirmisher three attackers | 24 | 28.5 | 33.25 |
| Skirmisher magic | 44 | 54 | 64 |

90+ = alive at test cutoff, not exact time to death. Stamina reliably improves these sample survival cases without becoming invulnerability. Bastion is marginally tougher at same allocation against ordinary pressure; its tank identity still needs scrutiny under role-aware group/threat/gear scenarios. Magic bypasses ordinary armour in this fixture; no typed resistance budget yet. At L80 stamina Bastion with ally and defensive policy, all seven abilities used (Covering Stand 3, Hold the Line 2, Last Stand 1, Rally 2, Rampart 3, Settling Guard 4, Unbroken Bastion 1). Tank survived 90s at 9.78% HP; ally received ~65.3% of raw incoming damage compared with 70% without active protection. Ally still died under sustained unhealed pressure in both cases. Comparing total incoming resolved damage across different exposure durations is misleading; use prevention percentage and survival. Raw damage versus resolved includes overkill, not literal actual health loss; HP is separately clamped.

Limitations: static continuous scripted enemy pressure, no enemy death, healing, actual attack avoidance/crit, real weapon/gear conversion or threat, range, LOS, target eligibility, recovery between combat, teleport, group composition or crowd control. 30% armour fixed, zero magical resistance, deterministic blocks, scripted builder/auto cadence while attacked, 80% combined prevention cap, no actual runtime, no immunity effect, no crowd burst telegraphs or cast interruptions. Only defensive and builder-relevant passive choices evaluated, not all Warrior abilities. Mixed/burst pressure and three full-strength attackers intentionally harsher than equal-level solo encounter. Actual balance envelopes not locked; do not tune solely to survival time in this intentionally unkillable-enemy benchmark. Full active/utility/rotation expansion and seeded encounter simulation remain outstanding; combine with solo pass for subsequent tuning and validate class specs before moving on.
