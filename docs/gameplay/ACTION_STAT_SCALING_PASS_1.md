# Per-action stat scaling and weapon cadence — provisional pass 1

An opt-in candidate in the existing balance harness: `action_scaling=True` requires complete per-slot equipment specifications. The default previous weighted gearing remains available, no existing catalogue values changed. It does not modify live ability data, gameplay manifests, protocol or runtime.

## Components

The existing group/active-family formulas already separate rank-gated base and current-level contribution. Instead of multiplying the entire final result by a generic character damage or healing factor, preserve each rank-gated term and scale the current-level contribution using its action source:
- Physical: (weapon DPS + AP/14) relative to the neutral 0.45*raw DPS reference.
- Magical and healing: spell power relative to the neutral 0.8*raw reference. Healing uses the existing class/rank healing coefficient and talent modifiers; no generic gear healing multiplier is applied on top.
- Rogue and Ranger physical ability components; Necromancer and Warlock spell components; Priest heals versus offensive spells; Druid form strikes versus natural Root Dart and healing; Shaman melee workings versus other hostile workings and heals; Paladin weapon strikes versus other hostile workings and healing. The hybrid classification in code is a provisional recipe, not approved school identity. Existing effect-specific caps, durations and costs remain unchanged.
- Mage group direct/periodic/cleave formulas retain rank weights, applying magical scaling to the current-level term; Bastion damage specials preserve rank base and scale the current-level term. Warrior Breaker and Skirmisher use actual candidate weapon and AP inputs in their existing amount function.
- Automatic companion attacks use owner physical scaling for Ranger and owner spell scaling for Necromancer/Warlock, not a separate pet equipment system. Owner-attributed damage counted once. Existing expected hit/crit rating modifier remains only at damage resolution, not a second broad power multiplier, hit-roll table or proc generator. Fixed-percent wards, utility, self recovery and secondary-resource mechanics retain existing rules; Ranger's fixed recovery retains the earlier healing sensitivity. Not every action is used in the group adapter or separately validated.
- Candidate Warrior main-hand weapon speed may vary 1.5–3.5 seconds; weapon DPS and AP remain fixed, the per-contact auto amount scales with swing period, and main-hand elapsed clock controls actual attacks. Offhand Skirmisher period remains two seconds; existing cadence/flurry, landed-builder resource gain and movement cancellation preserved. Other classes' clocks remain fixed; this is not a full weapon-slot, dual-wield, speed-normalisation or attack outcome implementation. No random weapon damage range rolls were introduced.

## Results

300 group/dungeon simulations plus 10 controlled Warrior main-hand cadence cases. Two seeds, 13 group lineups at level 80 (six profiles), six at levels 20/40 (three quality profiles), six dungeon lineups at level 80 (six profiles). All 62 standard-gear group/dungeon outcomes, elapsed times, deaths, actor states and dungeon boundary states match the corresponding previous equipment matrix exactly.

| Level 80 boss profile | Clear/26 | Clean | Median seconds |
|---|---:|---:|---:|
| Standard | 26 | 26 | 71.00 |
| Worn | 26 | 19 | 81.12 |
| Fine | 26 | 26 | 63.38 |
| Role-focused | 26 | 26 | 66.50 |
| All offense | 26 | 26 | 62.75 |
| All durability | 20 | 12 | 113.00 |

| Level 80 dungeon profile | Clear/12 | Clean | Median seconds |
|---|---:|---:|---:|
| Standard | 12 | 12 | 263.50 |
| Worn | 12 | 6 | 294.00 |
| Fine | 12 | 12 | 238.62 |
| Role-focused | 12 | 12 | 259.25 |
| All offense | 12 | 12 | 252.12 |
| All durability | 6 | 3 | 309.50 |

Overall 288/300 cleared, 263 casualty-free. All 72 lower-level cases cleared. The worn dungeon sample clears but has six casualty-free runs; all-durability remains weaker at equal budget. Do not use these results to lock percentages or buff/nerf individual classes; only two seeds and synthetic fixtures.

| Main-hand period (s) | Breaker effective DPS range | Skirmisher effective DPS range |
|---:|---:|---:|
| 1.5 | 88.73–93.65 | 87.84–88.91 |
| 2.0 | 88.73–90.91 | 88.58–92.38 |
| 2.5 | 85.82–86.42 | 86.20–95.69 |
| 3.0 | 82.39–84.82 | 84.90–89.68 |
| 3.5 | 78.26–87.86 | 86.05–95.30 |

All 10 cadence cases clear without deaths. Faster Breaker swings can feed more qualifying Momentum opportunities; discrete cadence and paired damage competition complicate interpretation. Not evidence that the fastest weapon should always win. Next measure resource generation per contact and weapon speed independently, expand to other supported weapon users, choose explicit per-action coefficients/schools and outcome eligibility, then validate against authored content and actual server telemetry.

## Reproduce

From tools/balance:
```
python -m unittest mixed_class_calibration druid_calibration shaman_calibration warlock_calibration necromancer_calibration ranger_calibration rogue_calibration paladin_calibration paladin_sim raid_encounter mage_encounter priest_sim threat_sim priest_endurance consumable_calibration expedition_calibration dungeon_calibration equipment_calibration role_gear_calibration action_calibration -q
python action_calibration.py --output action_results.json --workers 4
```

107 regression tests passed, including six action-scaling tests. Generated JSON is not committed. No merge or deployment.
