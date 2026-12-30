# Rogue simulation pass 1 — provisional

The existing Nightblade, Cutthroat and Saboteur catalogues are represented by 25 active families and 24 mutually exclusive talent candidates at the four talent gates. This is a Python fixture, not a runtime implementation or a final numerical specification.

- Guile: 0–100; landed builders award resource, missed builders do not; no passive in-combat regeneration; 5 per second out of combat. No Mana potions or drinks.
- Bounded stealth preparation outside combat; no unlimited re-openers. Own-target marks, capped wounds and prepared trap finishers. Smoke Screen reduces threat, not incoming damage or invulnerability. Disorient cannot control a boss.
- Candidate damage budget multipliers: Nightblade 0.80, Cutthroat 0.70, Saboteur 0.80. Other classes unchanged. Quarter-second timing, seeded 5% miss and 5% direct critical checks.
- Five- and ten-player fixtures replace a Mage with one Rogue; melee downtime is applied in a repeating twenty-second window. Periodic wounds can continue through downtime. No live group-size change.

## Reproducible checks

From tools/balance:

```
python -m unittest rogue_calibration paladin_calibration paladin_sim raid_encounter mage_encounter priest_sim threat_sim priest_endurance consumable_calibration -q
python rogue_calibration.py
```

36 automated tests passed. Calibration: 960 solo encounters (levels 1–80, three paths, one/three enemies, no/full preparation), 48 level-80 talent configurations, 192 group cases (including baseline), and 30 matched level-80 comparisons.

All three paths clear all 80 single-enemy levels both with and without consumables. Against three simultaneous full-strength enemies, no unprepared baseline clears; full preparation clears one level (Cutthroat at level 80). The level-80 fully prepared talent sweep clears 4/16 Nightblade, 16/16 Cutthroat, 0/16 Saboteur. These are stress tests of stationary head-on fighting, not evidence that a Rogue should be unable to manage packs with stealth, control, movement or encounter preparation.

### Matched level-80 fully prepared five-player boss DPS

| Path | Full uptime | 5s downtime per 20s |
|---|---:|---:|
| Mage baseline | 90.9 | 90.9 |
| Dawnsworn | 97.2 | 76.4 |
| Nightblade | 97.2 | 76.8 |
| Cutthroat | 111.2 | 83.2 |
| Saboteur | 101.3 | 84.4 |

Across Rogue substitutions (excluding baseline), 59/72 unprepared and 72/72 fully prepared group runs cleared; 41/72 and 61/72 respectively were death-free. All matched five- and ten-player runs cleared without deaths; harder 1.25x group scenarios can still incur casualties or fail when unprepared. These are deterministic seed-0 matched comparisons, not statistical estimates of player skill or performance.

## Follow-up

Preserve the dedicated melee role premium provisionally. Test real positioning, stealth pull separation, escape/re-engagement, trap displacement, kiting, gear, armor, and longer resource pressure before locking numbers. The stationary fixture understates control utility; direct damage and mitigation are simplified, talent combinations are single-seed, and threat/concealment is not a full detection system. Do not tune all classes or enemy damage to compensate for these missing mechanics.
