# Shaman simulation pass 1 — provisional

Uses the existing 25 active families, Stormcaller, Stoneward and Spiritweaver, and 24 talent candidates. Python fixture, no runtime/production changes.

- Mana uses the Mage pool and provisional 1.3% regeneration per second. Resonance starts at zero, cap five. The first qualifying working establishes the category; a different qualifying Energy, Matter or Life working within twelve seconds earns one charge. Failed hits, overhealing, autoattacks, and repeating the same category do not earn charges. Periodic activations can qualify at most once on actual output. Utility-only casts and spent wards do not earn charges. Mana and charge ledgers are independent.
- Candidate damage budgets Stormcaller 0.62, Stoneward 0.49, Spiritweaver 0.52; Stoneward weapon autoattack 0.60 baseline damage-seconds per two seconds, inhibited during movement downtime. Heal budgets 0.48 for damage paths and 1.10 for healing path; Restoring Current costs 6.2% of rank-gated Mana pool. Other class budgets unchanged.
- One owned temporary ritual/life/stone focus: no concurrent replacement while active. Ritual Focus and Convergent Pulse provisionally amplify one valid subsequent working; delayed working snapshots consume the bonus at activation and do not consume a newly placed focus on later ticks. Life Focus ticks on up to three injured-priority nearby party members; Stone Ring gives bounded group guards. Rain Circuit and chain damage cap at three. No duplicate HoTs on the same ally. Ward/guard benefits are bounded, with strongest eligible owner selected across group mitigation systems and a damage floor.
- Spirit Confluence has a three-second channel, cancelled on simulated movement; most other abilities remain instant fixture transactions. Owner death clears ongoing effects. Break Chant requires a live interruptible cast; Clear Currents uses a synthetic eligible affliction, not fully integrated raid debuffs. Fault Strike applies a slow flag only to non-bosses. Group healing targets the Shaman's party, not the whole raid. No real LOS, facing, pathing, focus actor, movement simulation, equipment, or PvP authority.

## Reproduce

From tools/balance:

```
python -m unittest shaman_calibration warlock_calibration necromancer_calibration ranger_calibration rogue_calibration paladin_calibration paladin_sim raid_encounter mage_encounter priest_sim threat_sim priest_endurance consumable_calibration -q
python shaman_calibration.py
```

62 automated tests passed. Sweep: 960 solo scenarios, 48 level-80 talent combinations, 192 group scenarios including baseline, and 28 matched level-80 comparisons (Mage/Priest, Paladin and Rogue references).

Single equal-level enemies defeated at every level 1–80 by each path with and without preparation. Against simultaneous three-enemy pressure, unprepared/prepared clears respectively: Stormcaller 30/80 and 66/80, Stoneward 69/80 and 78/80, Spiritweaver 8/80 and 38/80. Level-80 prepared talent combinations cleared 16/16 Stormcaller, 16/16 Stoneward, 0/16 Spiritweaver. Solo fixture is stationary and assumes medium-armour mitigation; not directly comparable to light-armour fixtures without considering different mitigation and recovery.

Shaman group substitutions cleared 56/72 unprepared (43 casualty-free) and 70/72 prepared (59 casualty-free). Both prepared wipes were level 80, 10-player, Spiritweaver, 125% scaling; seeds 0 and 1 finished with 1.19% and 10.87% boss health remaining. Preserve genuine failure risk rather than guarantee success.

### Matched level-80 boss DPS (seed 0)

| Damage path | 5 unprepared | 5 prepared | 10 unprepared | 10 prepared |
|---|---:|---:|---:|---:|
| Mage baseline | 79.7 | 90.9 | 69.2 | 73.3 |
| Stormcaller | 71.1 | 99.5 | 70.1 | 86.3 |
| Stoneward | 92.1 | 96.8 | 97.5 | 94.5 |
| Dawnsworn | 95.8 | 97.2 | 85.9 | 99.6 |
| Cutthroat | 108.0 | 111.2 | 112.6 | 104.0 |

Stoneward five-player prepared DPS falls from 96.8 to 94.0 with three seconds of melee downtime per 20 seconds; ranged casts partially offset lost uptime. More realistic movement/pressure may change that.

Spiritweaver's matched five-player prepared run clears without casualties, restoring 8,834.96 effective health and dealing 25.0 DPS; the Priest baseline restores 7,829.66, dealing zero DPS in this fixture. These totals reflect encounter damage and duration; they are not intrinsic throughput ratings. In the ten-player prepared case Spiritweaver restores 6,155.78 itself, with the remaining Priest contributing to 14,927.25 total, no deaths. In the unprepared ten-player case, five players die despite clearing, suggesting weak endurance relative to the specialist alternatives; retain as an open tuning target. Damage paths have markedly lower healing budgets; Stoneward remains melee damage/utility, not a tank substitution.

## Follow-up

Validate multi-party targeting, realistic focus range and lifetime, movement/interrupt timing, resource persistence and repeated pulls, overshield/ward co-ownership, role-specific equipment and healer endurance against the same injury timeline. All numbers remain provisional.
