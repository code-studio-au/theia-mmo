# Warrior solo balance simulation — pass 1

30 December 2026. Isolated Python 3 standard-library prototype at [tools/balance/warrior_sim.py](../../../tools/balance/warrior_sim.py) (commit dda48ce99403367f457908bf021b667c0dfa693c), not runtime combat. Candidate inputs from WARRIOR_BALANCE_V1 and progression/equipment designs. Local run succeeded:
```sh
python -m unittest discover -s tools/balance -p warrior_sim.py -v
python tools/balance/warrior_sim.py --csv /tmp/warrior-results.csv
```
Six tests passed (reference targets, rank persistency, deterministic replay, bounded resource accounting, directional Strength comparison, level-one mixed kill). Executed 1,890 scenarios, 1,890 kills (1,869 unique input configurations; 21 default-talent max-level cases repeated). Levels 1–9 core and 10–80 three specs, seven allocations (mixed STR/STA, each of five single-stat, all unspent); all 16 max-level talent choice labels per spec/allocation were exercised, but only supported solo-relevant modifiers affect outcomes. Not full ability/talent validation.

| Path | Mixed median fight time / target | Max ratio |
|---|---:|---:|
| Core 1–9 | 1.36 | 1.507 |
| Bastion 10–80 | 1.07 | 1.246 |
| Breaker 10–80 | 1.05 | 1.313 |
| Skirmisher 10–80 | 0.87 | 1.094 |

Level 80 target 18 s, 25% health lost before active defences:
| Spec | Allocation | Seconds | Health lost |
|---|---|---:|---:|
| Bastion | mixed | 19.75 | 25.00% |
| Bastion | strength | 16.75 | 27.65% |
| Bastion | stamina | 20.00 | 20.90% |
| Bastion | unspent | 20.00 | 31.10% |
| Breaker | mixed | 18.00 | 22.22% |
| Breaker | strength | 17.75 | 27.65% |
| Breaker | stamina | 20.25 | 23.22% |
| Breaker | unspent | 20.25 | 34.56% |
| Skirmisher | mixed | 15.25 | 19.44% |
| Skirmisher | strength | 13.75 | 20.74% |
| Skirmisher | stamina | 17.25 | 18.58% |
| Skirmisher | unspent | 17.25 | 27.65% |

Initial finding: early core combat is materially slower than target, Skirmisher faster than target later; Bastion and Breaker mixed medians near target but rank bands vary. Strength increases damage relative to Stamina; Stamina yields more HP and lower fraction lost (not necessarily reduced mitigation percentage). Off-stat and unspent survived this narrow fixture. No conclusions on full game viability, PvP, group balance or invulnerability.

Limits: deterministic quarter-second time grid; fixed equal-level dummy, 20% enemy armour, 30% player armour, two-second enemy attacks, deterministic all-land/no-crit, illustrative differential AP (1 per STR / .5 per AGI) and HP (5 per STA); not approved stat conversions, no full race starting stats, item inventory, interpolation or real hit tables. Reference AP fixed to target budget with floor zero; off-stat allocs share the same DPS if not represented by the simplified model. Player HP baseline includes standard reference allocation, then differential only. Movement, interrupt, threat, party mitigation, area damage, typed resistance, full barriers/immunity, complete spec defensive and buff mechanics, effects such as Expose the Seam, Measured Flurry and unimplemented passive effects are NOT simulated. Guard uses simplified threshold policy; dual wield and four-hit capstone simplified; no actual client/world or simulation of other classes. No approved quantitative tolerances; median ratios are diagnostics.

Next: improve simulator to faithfully cover full Warrior kit, ability prerequisites and effects, calibration across rank gates and actual gear/attributes, then adjust early Slash/core pacing and examine dual wield/Skirmisher output, not blindly nerf or buff based on this narrow model. Run longer group/defence/resource/gear and random-seed cases and compare target envelopes before numerical lock or expanding to 9 classes. No gameplay code, merge or deployment.
