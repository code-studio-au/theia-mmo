# Paladin numerical and encounter prototype — 30 December 2026

Provisional simulator, not game runtime, final class balance or implementation
authority. Uses PALADIN_V1.md and PALADIN_SPECIALISATION_TREES_V1.md unchanged:
all ten shared and fifteen spec active families, original rank gates, one
path at level 10, and 24 passive numerical candidates. Oathguard tank,
Dawnsworn melee damage, Lightwarden healer. All paths retain solo capability.
Ranked calculations use the existing reference curves. No edits to Warrior,
Mage, Priest, or consumable coefficients.

## Candidate mechanics

Hybrid max Mana = 75% reference caster pool, 1% of max per combat second.
Conviction is a separate 0–5 charge pool, from actual landed weapon hits,
effective healing or meaningful non-spender ward/protection activation.
One charge maximum per effective group heal or eligible protective activation,
not per target/tick; no grant from overheal, zero damage/prevention, invalid
target, insufficient resource, or Conviction-funded protection. Designated
strikes and weapon-timed autos grant one charge; explicit talent may add one.
Resource and effect receipts conserve costs and gains; no negative values,
revival or banked gains beyond cap. Out-of-combat Conviction decay, canonical
cast/movement rules, weapon proficiency, full range/LOS, control eligibility,
damage classification, death/reset/reconnect and PvP remain unimplemented.

Initial tuning found Oathguard quicker than Dawnsworn solo and Lightwarden
overperforming as healer/DPS. Candidate role weapon/power profiles now .72
Oathguard / .76 Dawnsworn / .65 Lightwarden, apply once to hostile output
only and not a separate per-level multiplier. Dawnsworn's slower two-handed
swing has proportionately larger base weapon hit. Marks/advance are only
prioritized on targets likely to survive setup; Mana costs adjusted for
Mending Touch, Guiding Light and Steadfast Mercy. Weapon type and armour
are fixed role fixtures, not authoritative gear loadout resolution. The
Radiant Advance speed window and enhanced strike window are separate; actual
movement speed/path and travel remain provisional, including explicit
melee-downtime sensitivity. Paladin's fixed heavy physical armour uses the
existing 30% chassis; shields/mitigation respect the existing 20% raw damage
floor and strongest-eligible-owner group protection fixture.
Practical healer target range and adjacency are assumed eligible, subgroup
area healing capped at three. No actual control/affliction AI in the raid
substitution; explicit cleanse/control and all 25 active effects tested in
focused fixtures.

## Reproduction
From tools/balance:

    python -m unittest paladin_calibration paladin_sim raid_encounter mage_encounter priest_sim threat_sim priest_endurance consumable_calibration -q
    python paladin_calibration.py

32 automated tests pass, including all 25 active-family effect checks,
Conviction caps/conservation and no overheal grant, deterministic solo replay,
and tank/healer/DPS raid substitutions. Three-role x 80 levels x one/three
enemies x none/full preparation = 960 solo cases. At levels 1–9 the shared
kit is used before specialization unlock. 48 max-level talent combinations
(16 per path) tested in the full-preparation three-enemy solo scenario.
192 boss cases: 5/10 players, standard/1.25x pressure, none/full prep,
original roster or one Paladin role substitution, levels 20/40/80,
two seeds, coordinated spread. One Paladin replaces a corresponding
Warrior/Priest/Mage; no approved group-size or composition change.

## Results after provisional tuning
All three paths clear one equal-level enemy at all 80 levels, with or without
consumables. All clear 79/80 three-enemy cases (level 1 fails), both prep
states; preparation affects duration, HP and resources even where clear
counts are saturated. All 16 talent builds for each path clear the chosen
max-level full-prep solo pack (not every possible high-level encounter).

| Path | Solo 1, no consumables median TTK | Solo 3, no consumables median TTK | Solo 3, full prep median TTK |
| --- | ---: | ---: | ---: |
| Oathguard | 14.25s | 52.625s | 46.125s |
| Dawnsworn | 11.5s | 43.0s | 41.0s |
| Lightwarden | 18.25s | 64.0s | 58.625s |

Hard (1.25x) coordinated spread boss successes out of 6 per cell:

| Roster | 5 no/full | 10 no/full |
| --- | --- | --- |
| Original | 3/6, 6/6 | 3/6, 6/6 |
| Paladin Oathguard | 5/6, 6/6 | 4/6, 5/6 |
| Paladin Dawnsworn | 5/6, 6/6 | 6/6, 6/6 |
| Paladin Lightwarden | 4/6, 6/6 | 4/6, 6/6 |

All normal coordinated spread boss cases cleared. Hard deaths remain
possible, e.g. prepared 10-player Oathguard cleared 5/6 and had 11 deaths
across the six trials; prepared 10-player Dawnsworn cleared 6/6, five clean.
These are small synthetic samples, not intended raid success probabilities.

Matched level-80 normal fully prepared five-player fixture, seed 0:
original TTK 58.25s; Oathguard 60.25s; Dawnsworn 56s; Lightwarden 53.25s,
all clean. Original tank damage 5479.10 vs Oathguard 4696.51, with Oathguard
absorbing 1348.01. Original Priest restored 7829.66 vs Lightwarden 6705.83
plus 565.8 prevention and 1956.6 damage. Thus the healer still speeds this
particular encounter and needs broader role/economy tests, not a claim
that hybrid output is fully tuned. Dawnsworn has high Mana reserves because
Conviction is the main offensive currency.

Melee uptime sensitivity, level 80 normal, prepared coordinated spread, seed 0:

| Size | 0s per 20s | 3s per 20s | 5s per 20s |
| --- | ---: | ---: | ---: |
| 5 | 97.21 DPS | 83.79 DPS | 76.38 DPS |
| 10 | 99.61 DPS | 91.12 DPS | 76.48 DPS |

All six clear cleanly. Original replaced Mage DPS 90.93 and 73.33 respectively.
Optional fixture is an interruption of offensive melee actions only, not
actual movement; do not infer final class parity from perfect uptime or
one hand-picked downtime percentage. Reproduce via raid_encounter.simulate
with paladin_role="Dawnsworn", melee_downtime=0/3/5 and mechanics="role".

## Next
Retain provisional profiles, broaden target archetypes, full melee range,
interruption and positional movement, endurance, cross-role tradeoffs,
independent healer throughput, gear/allocation and seed sweeps. Existing
Warrior/Priest/Mage boss adapters are simplified benchmark rotations.
No final numbers, merges, deployment, or live combat changes.
