# Warlock simulation pass 1 — provisional

Python fixture only; existing 25 active ability families, Binder, Hexwright and Ruinweaver, and 24 proposed talent modifiers. No runtime changes or release. Uses the same level curves, enemy budgets, consumable, threat and encounter fixtures; other class budgets are unchanged.

- Mana follows Mage's pool with candidate 1.1% regeneration/sec, rank-gated costs at 1.12 times the initial Warlock cost proposal, and a three-second Quiet Bargain channel restoring 22% of maximum Mana only on completion. Damage or movement cancellation loses the channel; no refund for interrupted Concentrated Ruin (two-second cast).
- Pact Charges start at zero, cap at five, and decay one at a time after 15 seconds without an accepted gain. Lingering Brand awards at most twice per application on actual damage ticks (one charge each; candidate talents may award two per qualifying tick within cap). Propagated curses cannot generate charges. Binder earns one additional charge at the third landed automatic manifestation attack, once per summon; no death/kill requirement.
- One temporary primary manifestation with independent HP, 40-second life and 30-second summon cooldown. Death or Recall Bond locks resummoning for 20 seconds; no free replacement of a living manifestation. Recall is dismissal only in this fixture. Owner death clears companion, curses, marks, control and resource charges. Owner-attributed companion damage and threat are counted once. No independent companion threat, AI, or navigation.
- Owned periodic effects have no duplicate family/target stacks, up to three targets per family; amplification once per maintained effect, propagation to at most two other eligible targets, no copied charge awards. Cinder Hex establishes a bounded mark consumed by Rend the Seal. Final Inscription consumes an owned periodic effect for partial remaining damage. Fractured Seal models personal energy vulnerability only, not group amplification. Binding Knot respects boss immunity; slows do not model movement. Unravel tested using an artificial eligible enemy ward, not a raid dispel mechanic.
- Candidate damage multipliers Binder 0.52, Hexwright 0.60, Ruinweaver 0.56. Seeded 5% direct miss and critical checks, quarter-second events. Most actions remain instant fixture transactions; no actual movement/range/LOS, itemization or PvP implementation.

## Reproduce

From tools/balance:

```
python -m unittest warlock_calibration necromancer_calibration ranger_calibration rogue_calibration paladin_calibration paladin_sim raid_encounter mage_encounter priest_sim threat_sim priest_endurance consumable_calibration -q
python warlock_calibration.py
```

55 automated tests passed. Sweep: 960 solo encounters, 48 level-80 talent combinations, 192 group scenarios including baseline, 28 matched level-80 comparisons including Mage and Necromancer.

All three paths clear single equal-level enemies at every level 1–80 with and without preparation. None of the simultaneous three-enemy stress runs or 48 prepared level-80 talent combinations clear; these head-on stationary pressure tests omit separation and companion tanking.

Warlock substitutions cleared 58/72 unprepared (39 casualty-free) and 71/72 prepared (60 casualty-free). The remaining prepared failure was ten-player level 80, 125% difficulty, Hexwright, seed 0, with 2.72% boss health remaining. Retain losses; do not guarantee group victory.

### Matched level-80 boss DPS, seed 0

| Path | Five-player unprepared | Five-player prepared | Ten-player unprepared | Ten-player prepared |
|---|---:|---:|---:|---:|
| Mage baseline | 79.7 | 90.9 | 69.2 | 73.3 |
| Binder | 91.0 | 96.9 | 85.2 | 89.7 |
| Hexwright | 88.4 | 98.0 | 73.7 | 88.5 |
| Ruinweaver | 76.7 | 79.4 | 64.8 | 78.4 |
| Bonecaller | 89.5 | 94.2 | 80.7 | 94.9 |
| Plaguewright | 94.4 | 92.1 | 83.7 | 100.8 |
| Mortuary | 80.0 | 81.0 | 75.8 | 85.8 |

Binder's manifestation contributes 30.5 of 96.9 DPS (~31%) in the prepared five-player comparison. In the unprepared ten-player case, Binder, Hexwright and Ruinweaver end at 34.93%, 1.86% and 4.11% Mana; prepared results 38.4%, 5.79% and 4.66%. Binder retains more Mana: investigate companion maintenance under realistic movement and targeting. Ruinweaver's sustained output is lower and its burst needs a dedicated short vulnerability-window benchmark. Direct comparisons depend on enemy length, clipping, seed and stationary encounter fixture.

## Next

Revisit separate companion threat, movement/LOS/range, enemy and ally dispels, interruption, burst windows, equipment, debuff ownership/stacking across Warlocks, and multi-wave resource persistence. Retain all coefficients as provisional; no class implementation, merge or deployment implied.
