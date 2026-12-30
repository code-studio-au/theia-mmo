# Ranger simulation pass 1 — provisional

25 active families from the existing catalogue, three paths (Longsight, Beastwarden, Trailkeeper), and the 24 talent candidates at the four existing tier gates. This is a local combat balance fixture, not a live class implementation.

- Focus starts at 50, caps at 100, regenerates 4/s in combat and 7/s outside; landed Measured Shot adds 18 (talent +5). Failed shots don't grant builder Focus. Focus has no Mana potion or drink.
- Candidate damage multipliers Longsight 0.64, Beastwarden 0.54, Trailkeeper 0.65. Other classes unchanged. Seeded 5% miss and 5% critical checks, quarter-second event ticks.
- Aimed shots have windups; movement or invalid targets cancel them without refund. Instant shots remain available while moving; ranged damage loses 35% in melee range, unlike sidearm and companion damage. Bounded target caps, traps, marks and follow-up requirements.
- Beastwarden summons one companion out of combat per fixture, with its own HP (50% owner baseline), damage, capped effective healing, attack eligibility and damage redirection via Guard Command. It cannot resummon in combat or heal a dead companion. Companion harm in the model comes from guard redirection or synthetic splash/pack pressure; no actual pet AI, pet aggro table, navigation, independent target selection or party slot. Companion damage is credited to owner threat, counted once in party damage. Wilderness Screen reduces selected ally threat without granting immunity; rotation uses self by default.
- Field Remedy is provisionally allowed in combat. Trap activation, slow/step and ranged distance are proxies; no real movement, LOS or facing.

## Reproduction

From tools/balance:

```
python -m unittest ranger_calibration rogue_calibration paladin_calibration paladin_sim raid_encounter mage_encounter priest_sim threat_sim priest_endurance consumable_calibration -q
python ranger_calibration.py
```

41 automated tests pass. The sweep includes 960 solo cases across levels 1–80, 48 level-80 talent builds, 192 group cases (including baseline), 12 close-range stresses, and 24 matched ranged movement comparisons.

All paths clear all levels against one enemy both with and without preparation. Against three simultaneous full-strength enemies, no baseline path clears at any level even with preparation. The fully prepared talent sweep gives Longsight 1/16, Beastwarden 0/16, Trailkeeper 0/16. At level 80, close-range one-target unprepared kills take 26.0s, 19.75s, and 26.25s respectively versus 16.0s, 15.75s, and 17.0s at range. This is stationary pressure, not a real ranged kiting simulation: opponents deal the same incoming damage regardless of range, slow and speed flags do not change travel, and no separate companion tanking is modelled. Do not infer actual multi-enemy viability from these stress cases.

Ranger substitutions (excluding baseline): 55/72 unprepared and 72/72 fully prepared group clears; 41/72 and 57/72 respectively were clean clears. All matched five-/ten-player cases cleared without deaths.

### Level-80 fully prepared matched boss DPS

| Path | 5-player | 5-player with 5s move/20s | 10-player | 10-player with 5s move/20s |
|---|---:|---:|---:|---:|
| Mage baseline | 90.9 | 90.9 | 73.3 | 73.3 |
| Longsight | 92.0 | 88.9 | 89.6 | 84.0 |
| Beastwarden | 96.1 | 93.4 | 100.0 | 90.0 |
| Trailkeeper | 89.6 | 84.2 | 95.0 | 82.9 |

Movement is a Ranger-only sensitivity control, not a matching Mage cast interruption implementation. Seed-0 point comparisons, not a statistical player-performance guarantee. In the stationary five-player Beastwarden run the pet contributes 39.3 DPS of 96.1 DPS (41%). Long raid-length fights favor the non-Mana class in this prototype; conservation and pet vulnerability require validation before locking.

## Follow-up

Test actual companion targetability and ownership, pet threat, rescue/healing, movement and targeting, equipment, sustained waves and raid mechanics. Resolve legal recall after death out of combat separately. Retain original rank gates and path identities. No live party limit, spell catalogue, runtime or deployment changes.
