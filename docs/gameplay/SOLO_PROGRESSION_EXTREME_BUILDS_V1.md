# Solo progression and elective attribute regression (V1)

Status: executed preliminary PvE design evidence (30 December 2026);
P3-06/P6-04. Complement to COMBAT_RATING_RULES_V1.md. No live runtime,
main-branch merge, deployment, or PvP work is implied.

## Scope and reproduction

Run from the repository root:

```sh
python tools/balance/solo_progression_calibration.py --workers 4 --output /tmp/theia-solo.json
python -m unittest discover -s tools/balance -p '*calibration.py'
```

The matrix uses standard level-matched equipment, with identical equipment
within each path/level comparison; class-assigned grants are already
included in the established reference budgets. Only the two elective
points per level change: all Strength, Agility, Stamina, Intellect, Spirit,
unspent, balanced or recommended. Stamina increases the health pool;
it is not a separate Defence/armour allocation. Armour does not change
when only elective points change. At level 1 the allocations are identical
because no elective points have been earned.

- Levels 10–80: all 30 specialisations, all 71 levels, all eight
  allocations, seed 0 and one ordinary melee enemy (17,040 runs).
- Levels 1–9: one representative core proxy per class, every level and
  allocation (720 runs). Mage/Warrior use their actual existing Core
  rotations; other eight adapters use their first path as a proxy.
  This does not certify the final pre-specialisation unlock implementation.
- Levels 10/20/40/60/80: all paths and builds, seed 1 with melee and
  caster profiles (2,400 runs). Mage and Warrior standalone rotations
  have deterministic outcomes, so 240 of the second-seed melee runs
  repeat deterministic scenarios, not independent random trials.
- Existing catalogue rank gates and fixed first talent choices are used;
  no talent permutations, racial differences, equipment quality sweep,
  level-differential enemies, consumables, party support or movement sweep.
- Eight class adapters use their existing class actions and resource
  ledgers, explicit combat outcomes, typed outgoing resolution, and a
  fixed 20% enemy rating reduction per school. Incoming reference enemy
  damage is independent of elective spending; class armour/wards and
  the 20% ordinary floor apply. Caster events use a fixed 10% resistance.
  No new generic regeneration, damage multipliers or free resource awards.
- Mage/Warrior keep the standalone approach, interrupts and rotation
  rules with opt-in equipment scaling. Their legacy incoming/caster
  schedules and deterministic mitigation differ from the eight-adapter
  fixture (the Warrior caster also melees; Mage uses its own approach
  and cast pressure); these are within-path comparisons, not an exact
  cross-class power ranking or a new typed damage authority.
- Each pull starts with full health and class resources as defined by the
  class fixture; independent levels are simulated, not XP/quest travel
  or a sustained chain of pulls. Timeout is 120 seconds.
  A clear requires an actual kill with no death; a very slow or near-death
  clear remains separately visible. The script exits nonzero for failures.

## Finding and correction

The initial 2,560-run milestone screening produced 2,538 kills, 11 deaths
and 11 timeouts. All eight level-1 Priest core cases died because the
group healing policy refused to cast damage below 94% health on Mender.
At level 80, Mender/Sanctuary/Penitent timed out on several low-mana or
Stamina builds and Spiritweaver died on Strength, Agility and unspent.

Introduce explicit opt-in solo rotation policies: Priest can continue
attacking while wounded, defers routine healing/warding until genuinely
needed, and prioritises the lower-cost Lifeward Bolt below 35% Mana;
Spiritweaver defers routine self-healing rather than spending every
available cast on topping up. Existing emergency and resource bounds
remain. Group modes retain their original thresholds and default
behaviour. No catalogue spell coefficients, cost, cooldown, mitigation
cap, allocation or enemy budget was changed. The repeated 2,560-run
screen cleared in full.

## Complete executed matrix

20,160 fixture runs: 20,160 kills, zero deaths and zero timeouts.
Each class completed 2,016 runs; each allocation completed 2,520.
All 130 calibration unit/integration tests passed, including four new
solo coverage, clear, healer regression and trade-off tests.

| Allocation | Kills / runs | Median melee TTK / target (seed 0) | Worst melee health (seed 0) |
|---|---:|---:|---:|
| Strength | 2,520 / 2,520 | 1.139 | 19.70% |
| Agility | 2,520 / 2,520 | 1.146 | 19.70% |
| Stamina | 2,520 / 2,520 | 1.168 | 42.86% |
| Intellect | 2,520 / 2,520 | 1.046 | 26.99% |
| Spirit | 2,520 / 2,520 | 1.187 | 26.99% |
| Unspent | 2,520 / 2,520 | 1.197 | 19.70% |
| Balanced | 2,520 / 2,520 | 1.057 | 40.59% |
| Recommended | 2,520 / 2,520 | 1.036 | 40.26% |

Representative level-80 ordinary melee runs (seed 0):

| Path | Allocation | Kill time | Minimum health | Minimum Mana |
|---|---|---:|---:|---:|
| Bastion | Strength | 16.25s | 75.81% | n/a |
| Bastion | Stamina | 20.00s | 79.10% | n/a |
| Bastion | Unspent | 20.00s | 68.90% | n/a |
| Breaker | Strength | 18.00s | 74.26% | n/a |
| Breaker | Stamina | 22.00s | 77.88% | n/a |
| Emberwright | Intellect | 16.25s | 82.42% | 32.79% |
| Emberwright | Stamina | 42.00s | 47.62% | 0.02% |
| Emberwright | Unspent | 42.00s | 24.86% | 0.02% |
| Mender | Unspent | 21.50s | 60.45% | 12.69% |
| Penitent | Unspent | 19.50s | 64.41% | 0.08% |
| Spiritweaver | Unspent | 50.00s | 54.30% | 0.13% |
| Spiritweaver | Intellect | 33.50s | 54.30% | 68.41% |
| Lightwarden | Unspent | 25.25s | 81.55% | 84.55% |

## Acceptance and remaining work

Provisional single-pull viability passed. Poor allocations are still
meaningfully punished in kill time, health and/or Mana; do not remove
those trade-offs. The previous hard five-player Lightwarden failures
remain group-endurance liabilities, not contradicted by a solo clear.

- 3 runs ended below 20% minimum health: level-78 Emberwright all
  Strength, all Agility and unspent; each reached 19.70% health and
  0.01% Mana, taking 45.25s. Rank gates and sustained pull endurance
  warrant scrutiny.
- 36 runs took over 3× target kill time. Worst ratio: level-10 Ironhide
  Spirit/unspent, 30.50s (3.337×), 26.99% health. Check early defensive
  class pacing, especially rank changes, without turning a tank into DPS.
- Follow-up PvE: consecutive pulls with explicit recovery/rest policy,
  rank-boundary stress, weak/outdated gear and level-differential enemies,
  varied elemental/mixed incoming sources and multi-target encounter
  fixtures. Validate class core gates, quest XP and actual runtime
  implementation separately. PvP remains explicitly deferred.

Follow-up completed: [five-family solo PvE stress matrix](SOLO_PVE_STRESS_MATRIX_V1.md)
covers all 30 specialisations and eight allocation policies at five
milestones (39,600 primary and 954 targeted follow-up runs). All ordinary
controls retain their clear status; remaining difficult-case failures
are explicitly retained in that report. PvP remains deferred.
