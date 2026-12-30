# Warrior tuning sensitivity — pass 6

30 Dec 2026. Integrated simulator optional parameters added (032795f25f1db32d9d82771c11ef7bf72a0bfb27), sweep script tools/balance/warrior_tune.py (d92c0197009dc996aca74869c93017114cefa42f). Baseline defaults unchanged; no ability catalogue or runtime coefficient altered. Three focused tests passed: previous max-level baseline TTK reproduced, early Slash direction, weakened two-enemy pack direction. Run python -m unittest discover -s tools/balance -p warrior_tune.py -v; in tools/balance run python warrior_tune.py to write CSV tables.

1,680 sensitivity executions + 6,216 combined baseline/candidate executions = 7,896, repeated configurations across sweeps. For individual sensitivities, sample levels and mixed/Strength/Stamina/unspent; compare mixed median ordinary solo TTK ratio. Combined run covers every level and all seven elective allocations solo/caster, default talent label, all eligible specs. All combined ordinary/caster cases cleared both baseline and candidate. This is a broader same-model comparison, not independent engine validation.

Candidate set (not locked):
- Slash rank I direct damage ×1.75 (a rank-local candidate, not level multiplier or multiplied again by rank; rank II and later unaffected). Core 1–9 baseline median TTK ratio 1.402 → 1.015; 1.5× gave 1.142, 2× gave 0.97. Candidate still needs rank-I/II transition and level-10/11 checks with real game ability data.
- Breaker: 5 fewer Momentum for Splintering Blow, Hammerfall, Crushing Arc, Earthsplitter and Expose the Seam (minimum 1); prefer setup debuffs only when estimated target survival is >=12 seconds. This latter is a test rotation policy, not a player restriction. The level80 mixed candidate TTK 18.0 vs baseline 21.0; sampled mixed median 1.076. No unconditional passive bonus to other specs or duplicate talent discount; verify cost floor/tier interaction in full matrix.
- Skirmisher: candidate .85× reference autoattack cadence (clock only; no AP/weapon coefficient double scaling), retains faster dual-wield character. Level80 mixed 17.75 vs 15.75. Median ratio 1.017 in full comparison. Alternative 0.9× has similar median but quicker end level; baseline is already fairly close across levels, so review spec identity and discrete timing before adopting.

| Path | Baseline mixed median ratio | Combined candidate | Max-level (core L9) baseline / candidate |
|---|---:|---:|---:|
|Core|1.402|1.015|11.75s / 10.0s|
|Bastion|1.100|1.097|18.0s / 18.0s|
|Breaker|1.182|1.095|21.0s / 18.0s|
|Skirmisher|0.964|1.017|15.75s / 17.75s|

No final tolerance or factor approval. Do not enforce equal spec DPS; these values are reference solo pacing targets with role tradeoffs. Candidate tuning still requires all passive sets, seeded randomness and group threat/survivability validation, rank transition review and full gear/coefficients.

## Multiple enemies
Pack experiments scale each enemy HP and incoming output together relative to ordinary same-level enemy; do not globally weaken ordinary enemies.
| Pack | Clears / 60 |
|---|---:|
| 2 × 50% | 60 |
| 2 × 65% | 60 |
| 2 × 80% | 60 |
| 2 × 100% | 48 |
| 3 × 50% | 60 |
| 3 × 65% | 57 |
| 3 × 80% | 25 |
| 3 × 100% | 0 |

Tested at levels 10/20/40/60/80, three paths and four allocations using baseline ability numbers. Suggest encounter budget: multiple weak enemies can be designed as intentional solo encounters (initial reference 2×65–80% or 3×50%); three ordinary full-strength enemies dangerous/groupable, not expected solo farm. Target tier/articulation, XP budgets and reward/respawn structure require separate encounter authoring approval. Do not change all enemy HP/damage globally just to satisfy three-enemy benchmark.

Next: review/approve candidate as provisional rather than implement; extend reference harness with class plug-in ability definitions and test same rank/role/resource contracts for next class. Before numeric lock, full talent/gear/role/seeded, repeated-pull/recovery, rank-band gates and expanded encounter checks. Existing stat coefficients, equipment, enemy/XP targets and runtime unchanged.
