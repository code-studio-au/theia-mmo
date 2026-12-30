# Druid simulation pass 1 — provisional

Uses the existing 25 active families, Wildheart, Grovekeeper and Ironhide, and 24 talent candidates. Python fixture only, no runtime or deployment changes.

- Natural form uses Mana for healing, ranged Life/Form spells and cleansing. Animal-form melee techniques are restricted to Wild Shape or Ironhide as appropriate; Ironhide-only actions require defensive form. Barkskin Ward is a candidate exception usable in either form. No spellcasting in animal form except form shifts and the ward exception.
- Form entry costs Mana, lasts 90 seconds, shares an eight-second change cooldown, and does not restore health, Mana or other ability cooldowns. Returning to natural form discards Instinct and cadence buffs; automatic expiry does not impose an extra lock beyond the original shift cooldown. Existing ally HoTs persist and personal guard is cleared on form transition in this fixture. Death clears owned effects and resources. No form HP morph, new species, free teleport or automatic movement.
- Instinct begins at zero, caps at 100, generated once per landed eligible active melee builder (20 or 25, talent +5); missed/zero damage actions and autoattacks earn none. Physical spenders and buffs use Instinct, not Mana. Candidate Mana regeneration 1.3%/sec. Before level 10, basic damage budget is shared; the automatic solo rotation remains natural at level 3 until Wild Claw unlocks at 4.
- Candidate damage budgets Wildheart 0.46, Grovekeeper 0.62, Ironhide 0.34, form autoattack budgets 0.48/0.43 baseline seconds per two seconds after specialisation; Feral Rhythm shortens auto swing cadence only. Heal multipliers 0.48 for damage/tank paths and 1.10 for Grovekeeper. Other class budgets unchanged.
- Seed Ward and mitigation use the strongest eligible mitigation owner and damage floor through the raid fixture. Healing-over-time has one instance per owner/target/family; Living Canopy has four one-second pulses, fixed upfront Mana cost, cancelled by simulated hazard movement. Verdant Refuge heals up to three party allies per pulse within a static radius; no pathing/LOS or dynamic spatial simulation. Cleanse Blight uses a synthetic eligible affliction. Vine Hold respects boss immunity. Offensive reach/uptime checks include no automatic pounce movement.
- Ironhide replaces a tank slot. Uses a separate form-gated taunt at its existing level-40 unlock (not granted early for benchmark), role-appropriate threat multipliers and earlier mitigation under active pressure. Coordinated off-tank throttles strikes when near the other tank's threat; actual taunt and threat thresholds remain authoritative within the fixture. Ironhide does not shift out to self-heal while assigned to a group tank role.

## Reproduce

From tools/balance:

```
python -m unittest druid_calibration shaman_calibration warlock_calibration necromancer_calibration ranger_calibration rogue_calibration paladin_calibration paladin_sim raid_encounter mage_encounter priest_sim threat_sim priest_endurance consumable_calibration -q
python druid_calibration.py
```

71 automated tests passed. Sweep covers 960 solo scenarios, 48 level-80 talent combinations, 192 group scenarios including baseline, and 36 matched level-80 reference comparisons.

All paths defeat a single equal-level enemy at all 80 levels with and without preparation. Simultaneous three-enemy unprepared/prepared clears: Wildheart 2/80 and 50/80, Grovekeeper 78/80 and 79/80, Ironhide 1/80 and 11/80. At level 80, prepared talent combinations cleared 16/16 Wildheart, 16/16 Grovekeeper, 4/16 Ironhide. These stationary stress runs omit kiting and realistic terrain. Grovekeeper's sustained recovery is strong but slow (single-target median 20 seconds vs Wildheart 12.5 unprepared); revisit sustained solo healing and form tank damage/endurance with actual combat telemetry.

Druid substitutions clear 50/72 unprepared (31 casualty-free) and 69/72 prepared (56 casualty-free). Prepared failures: ten-player 125% level-80 Grovekeeper seeds 0 and 1 (boss 0.61%, 2.44% remaining) and ten-player 125% level-20 Ironhide seed 0 (5.09% remaining; taunt not yet learned). Retain difficulty/failure risks; reassess low-level multi-tank encounters, not the catalogue unlock in isolation.

### Matched level-80 boss damage (seed 0)

| Damage path | 5 unprepared | 5 prepared | 10 unprepared | 10 prepared |
|---|---:|---:|---:|---:|
| Wildheart | 102.0 | 108.1 | 100.8 | 107.4 |
| Cutthroat | 108.0 | 111.2 | 112.6 | 104.0 |
| Dawnsworn | 95.8 | 97.2 | 85.9 | 99.6 |

Wildheart five-player prepared DPS falls from 108.1 to 99.7 with three seconds of melee downtime per 20 seconds. In ten-player perfect melee uptime Wildheart slightly exceeds Cutthroat; actual positioning and hit/facing mechanics remain necessary.

### Role benchmarks

Prepared five-player Ironhide clears with no deaths, 97.67% tank aggro, 70.0 tank DPS vs Oathguard 78.0; prepared ten-player Ironhide clears with no deaths, 99.44% tank aggro and eight swaps (Warrior-only baseline nine, Oathguard eight). Ironhide's 53.2 tank DPS in the matched ten-player scenario is lower than Oathguard's 79.4 because the rotation spends time on protection and throttling threat between swaps. Unprepared ten-player Ironhide clears with one tank death. Grovekeeper five-player prepared run restores 8,706.94 effective health plus 29.0 DPS, clears without deaths; ten-player prepared clears without deaths but unprepared incurs three deaths including both tanks. These totals reflect different incoming damage/duration; not intrinsic throughput guarantees.

## Next

All ten class prototypes now have first-pass simulated roles, not final player-facing values. Validate shared injury timelines, role gear, actual spatial targeting/movement/LOS/facing, weapon timing, multi-wave resource persistence and group composition; specifically Druid form transition/HP/stat handling, taunt availability before 40, threat management, recovery after forced shift, healer channels and periodic ownership. No server runtime or release changes.
