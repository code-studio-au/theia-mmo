# PvE group and solo pack follow-up V3 — executed regression

30 December 2026 · P3-06/P6-04 · Offline design candidate, not runtime
authority. Baseline: `b094be8d3eb0e32569cdd93831c784d629a1792d`,
[priorities V2](SOLO_PVE_BALANCE_PRIORITIES_V2.md). PvP deferred.

## Candidate changes

- Penitent remains a ranged damage/control path. In group use, when
  the lowest-health ally is below 45%, prefer Gentle Mend before
  Urgent Restoration only above 28% health and below 40% Mana.
  Below 45% Mana, prefer Lifeward Bolt to more expensive damage.
  Below 75% ally health, skip damage actions if they would leave
  insufficient Mana for one unlocked Gentle Mend. This reserves no
  artificial resource: it is a rotation affordability check.
  Interrupts retain existing eligibility and priority, and no
  healing/damage coefficients, cast times, Mana costs or talent gates
  are changed. Solo Priest rotation and other Priest paths are unchanged.
- Mage: in consecutive pulls or multi-enemy solo fixtures, avoid a
  fresh Kindle when target health is at most 1.5 times the estimated
  ordinary landed Arc Spark amount. This is a heuristic, not a
  guaranteed kill threshold. At level 48+ prefer the existing cheaper
  filler below 60% Mana rather than 45% when one opponent remains.
  No change to ordinary single-pull or level-outcome profiles, group
  rotations, damage, regeneration or cooldowns.
- Early packs only (levels 10–24 for these specialised paths): Ironhide
  considers existing guard at 92% rather than 82% health, Mortuary
  considers the existing ward at 75% rather than 70%. Warlocks
  consider existing Protective Circle at 75% rather than 55%, and
  Binder prioritises an available legal Bound Manifestation before
  curses when no active pet exists. These are timing/priority changes,
  not new protection, companion tanking, target switching or resource
  grants. Warlock solo policy is explicit, with the prior group
  default unchanged.
- Rejected broad Penitent damage gating: stronger damage loss for a
  smaller tank-death improvement. Rejected Mage pack shield/AoE
  threshold changes that worsened three-enemy packs. Rejected earlier
  wards for Bonecaller/Plaguewright because they worsened two-enemy
  cases, including recommended Plaguewright builds.

## Penitent and group guardrails

| Paired fixture | V2 | V3 |
|---|---:|---:|
| Hard Penitent, eight allocations × four seeds, clears | 29/32 | 32/32 |
| Hard Penitent, tank deaths | 17 | 3 |
| Hard Penitent, all deaths | 29 | 3 |
| Hard Penitent, median focal damage | 2,264.97 | 1,527.47 |
| Hard Penitent, median focal healing | 1,860.91 | 2,905.90 |
| Hard Penitent, median elapsed time | 77.00s | 78.25s |
| Full ordinary group matrix, clear/death-free | 1,440/1,440 | 1,440/1,440 |
| Full hard group matrix, clears | 237/240 | 237/240 |
| Full hard group matrix, total deaths | 141 | 135 |
| Full hard group matrix, tank deaths | 108 | 102 |

All eight seed-zero Penitent cases now clear without tank death,
including the two V2 regressions (Stamina and Spirit). The harder
Lightwarden unspent/Strength/Agility failures remain. The extended
hard Penitent panel is not independent of the seed-zero group matrix.
Three additional hard tank deaths across other seeds remain.
Damage median falls 32.6% in the focused hard panel: an explicit
support-versus-damage trade-off, not a free improvement. Every
Penitent case still deals damage. This change does not make Penitent
a designated healer or modify its damage coefficients; group
sustained damage and support budgets still require real gameplay
validation.

Additional larger mixed-roster panel using 10_ranged, 20_mixed and
40_stress, level 80, prepared/hard/movement, four seeds: all 36
cleared before and after, all 24 prepared/movement cases death-free.
Hard tank deaths 8→5; median overall elapsed 97.375→99.375s.
These are fixture results, not a live raid benchmark.

## Solo guardrails (same scenarios/seeds as V2)

| Family | Runs | V2 clears | V3 clears |
|---|---:|---:|---:|
| Single-pull control | 1,200 | 1,200 | 1,200 |
| Consecutive pulls | 2,400 | 2,009 | 2,017 |
| Equipment | 3,600 | 3,599 | 3,599 |
| Level difference | 2,400 | 2,400 | 2,400 |
| Multi-target | 2,400 | 1,998 | 2,009 |
| Typed | 27,600 | 27,600 | 27,600 |
| Total | 39,600 | 38,806 | 38,825 |

19 previously failing primary cases clear and no previously passing
case fails. Final failures: 759 deaths, 16 timeouts. All 13,200
matching-school prevention checks pass. Every ordinary solo case
clears (20,160/20,160), no sub-20% health watchlist cases and 20
above 3× target TTK, unchanged. All 19,200 fixed-gear point
projections pass. The independent paired level-outcome panel remains
7,199/7,200, with the same single +3-level failure as V2.

| Specific primary failure count | V2 | V3 |
|---|---:|---:|
| Mage chain | 83 | 77 |
| Mage 10s rest | 56 | 54 |
| Mage double enemy | 74 | 73 |
| Mage three weak enemies | 47 | 47 |
| Ironhide double enemy | 11 | 6 |
| Binder double enemy | 16 | 15 |

Primary gains: Emberwright 6, Ironhide 5, Hexwright 4, Frostbinder 2,
Arcanist 1, Binder 1. A separate 480-case Mage watchlist improves
220→229 clears, and a 320-case two-seed early pack panel improves
176→193 clears. The latter includes only five paths (Binder,
Bonecaller, Ironhide, Mortuary, Plaguewright) at levels 10/20 and
eight allocations. Primary recommended level-80 zero-rest Mage
cases now clear, primary recommended level-10 Ironhide pack2 clears
on both tested seeds. Recommended level-10 Binder and Bonecaller
pack2 remain failures on at least one seed. Mortuary improves in
second-seed early pack replays despite unchanged primary counts.

488 stochastic failure replays: 52 clear, 420 die, 16 time out.
102 failed ten-second rest scenarios: 61 clear at 20 seconds and
all 102 clear at 40 seconds. Deterministic same-level repeats are
not independent stochastic trials. Deliberate difficulty from
extreme allocations and multiple enemies remains.

## Reproduce

Run from repository root, Python standard library only. For paired
watchlist baseline, run the same new harness against the pinned V2
Python modules; retain identical case generation and seeds.

```sh
python tools/balance/group_pack_followup_calibration.py --output /tmp/theia-watch.json
python tools/balance/solo_progression_calibration.py --output /tmp/theia-solo-v3.json
python tools/balance/solo_stress_calibration.py --output /tmp/theia-stress-v3.json
python tools/balance/solo_stress_calibration.py --level-sweep --output /tmp/theia-level-v3.json
python tools/balance/solo_stress_calibration.py --replay-failures /tmp/theia-stress-v3.json
python tools/balance/solo_stress_calibration.py --recovery-followup /tmp/theia-stress-v3.json
python tools/balance/extreme_build_calibration.py
python -m unittest discover -s tools/balance -p '*calibration.py'
python -m unittest discover -s tools/balance -p '*_sim.py'
```

Larger mixed-roster panel: call `mixed_class_calibration.case` over
the Cartesian product of the three named lineups, level 80, the
three named profiles and seeds 0–3, using the same V2/V3 modules.

No Rust/runtime/production files changed; no native deployment,
actual player movement, minion-targeting or live playtest was
performed. Remaining priorities: early Binder/Bonecaller pack
viability, hard Lightwarden groups, high-level extreme Mage
endurance, Penitent damage/support budget, live variance and
class implementation. PvP remains explicitly out of scope.
