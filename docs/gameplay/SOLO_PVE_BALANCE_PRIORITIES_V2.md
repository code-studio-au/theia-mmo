# Solo PvE balance priorities V2 — executed regression

30 December 2026 · P3-06/P6-04 · Offline candidate calibration, not
runtime authority. PvP remains deferred. Prior evidence:
[stress matrix V1](SOLO_PVE_STRESS_MATRIX_V1.md) and
[ordinary progression](SOLO_PROGRESSION_EXTREME_BUILDS_V1.md).

## Changes and rationale

Five requested priorities received targeted changes. Existing enemy
budgets, hybrid attribute awards, 80% ordinary prevention cap, damage
schools, ability unlocks and talent gates are unchanged. No free
resources, unconditional invulnerability, extra minion threat targets
or blanket output buffs. Preserve non-optimal choices and meaningful
failure against multiple enemies or zero-rest chains.

1. **Late Mage Mana endurance.** Solo rotation prioritises Arc Spark
   below 45% Mana and limits costly Prism Burst to >40% Mana; shields
   at low Mana are delayed to 65% health, and Quiet Study is considered
   below 45% Mana only when a single opponent cannot immediately connect.
   Arc Spark's rank-48/68 solo cost is multiplied by 0.75 (group
   calibration already has its own 0.75 filler multiplier; do not
   stack it there). During a rest of sufficient length, an actual
   four-second Quiet Study restores four 5% ticks, respecting its
   existing 60-second cooldown and GCD. This is a finite ability cast,
   not extra passive Mana. Earlier ranks and other coefficients remain
   unchanged. No guarantee of safe channel completion while hit.
2. **Early Ironhide.** A shared rank-gap sensitivity on Wild Claw adds
   +30% at level 10, tapering linearly to zero at level 25, where Heavy
   Paw is already available. Does not raise armour, autoattack, other
   form skills or change unlock gates. In solo packs, Barkskin is
   considered before falling below 82% health. A level-10 Ironhide's
   Wild Claw remains weaker than Wildheart's same action. This is a
   provisional early coefficient envelope, not a final catalogue
   ability-rank redesign.
3. **Early Necromancer packs.** Grave Ward/Ossuary Guard get up to five
   percentage points of reference HP at level 10, tapering to zero at
   25, with their existing Essence cost, expiry, cooldown and finite
   pool. Bonecaller prioritises a legal first husk in early packs when
   health is above 35%; Mortuary considers a ward below 70%. A proposed
   extra secondary mark/DoT rotation was rejected after it increased
   deaths. No artificial pet tanking or resource creation. Constructs
   retain actual capped costs and expiry. Early two-enemy pulls remain
   dangerous; do not assert a guaranteed pet victory.
4. **Healer resource efficiency.** Solo Priest avoids trying Repose
   while a hostile target remains, uses a cheaper Gentle Mend before
   Urgent Restoration above 28% health when Mana is below 40%, and
   prioritises Lifeward Bolt below 45% Mana. Rank-48/68 Lifeward Bolt
   cost becomes 80% of the previous cost (applies in group too; no
   healing coefficient or emergency cooldown changes). Grovekeeper
   delays ordinary top-up healing to 65–75% / fallback 65% in solo,
   keeping emergency thresholds. Spiritweaver and Stormcaller can
   use the existing zero-Mana Stone Tap fallback below 40% Mana:
   solo fixture approaches melee at 0.75m per 0.25s tick, retains
   incoming pressure, and must meet the existing 3m range check.
   Group healing rotations are unchanged. This is not a live movement
   or interrupt scheduler.
5. **Level-based combat outcomes.** For direct eligible hostile attacks,
   defender level minus attacker level is clamped to [-5,+5]. Apply
   minus 2 percentage points of hit and minus 1 percentage point of
   critical chance per positive level difference, after ordinary gear
   bonuses; negative difference reverses the adjustment. Candidate
   hit is clamped 5–99%, crit 0–95%; gear hit/crit bounds remain
   independently unchanged. At zero gear bonuses the nominal
   (-3,0,+3) hit rates are 99/95/89% and crit rates 13/10/7%.
   Enemy uses the reverse difference and no player gear bonus.
   An acquired miss cannot generate Warrior Momentum or Paladin
   Conviction, apply direct hit-triggered controls, or debit ordinary
   damage. Direct attack gets one landing roll and an eligible landed
   attack one crit roll; periodic ticks are not rerolled, damaging
   DoT/channel applications use one landing roll, and healing ignores
   hostile difference. Hybrid Radiant Edge rolls once before partition.
   Formerly deterministic Mage/Warrior and selected direct sites in
   Priest/Paladin/Druid/Shaman receive real rolls in difference
   profiles and the dedicated same-level outcome control; no extra
   roll on sites already using roll_site. Preserve legacy same-level
   ordinary and group outcome policies for historical comparisons.
   No new dodge, block outcome table, PvP hit rules, boss suppression,
   or level-83 extrapolation. All rating mitigation still applies to
   landed damage only.

## Reproduce

```sh
python tools/balance/solo_progression_calibration.py --output /tmp/theia-solo-v2.json
python tools/balance/solo_stress_calibration.py --output /tmp/theia-stress-v2.json
python tools/balance/solo_stress_calibration.py --level-sweep --output /tmp/theia-level-v2.json
python tools/balance/solo_stress_calibration.py --replay-failures /tmp/theia-stress-v2.json --output /tmp/theia-replay-v2.json
python tools/balance/solo_stress_calibration.py --recovery-followup /tmp/theia-stress-v2.json --output /tmp/theia-recovery-v2.json
python tools/balance/extreme_build_calibration.py
python -m unittest discover -s tools/balance -p '*calibration.py'
python -m unittest discover -s tools/balance -p '*_sim.py'
```

V1 primary matrix and seeds retained for comparability. Additional
dedicated outcome sweep uses levels 10,20,40,60,77, all eight builds,
all 30 paths and two distinct seeds per path/level/build shared
across -3,0,+3 comparisons (7,200 runs). Separate enemy RNG stream.
The final matched-seed sweep replaces an exploratory sweep that reused
seed 0/1 across all paths, which correlated short-fight RNG prefixes.
No statistical independence claim for the three paired scenarios.
Final reruns: 143 calibration tests, 29 standalone simulator tests,
19,200 point/gear projections, 20,160 ordinary solo cases, 39,600
primary stress cases, 7,200 dedicated level scenarios, 498 second-seed
failure replays, 208 recovery follow-ups, 1,680 group scenarios.
Additional comparison replay of 60 hard group cases against each
revision identified two changed tank-death cases.
Raw outputs are reproducible, not committed.

## Main before/after results

| Family | Runs | V1 clears | V2 clears | V2 deaths | V2 timeouts |
|---|---:|---:|---:|---:|---:|
| Single-pull control | 1,200 | 1,200 | 1,200 | 0 | 0 |
| Consecutive pulls | 2,400 | 1,911 | 2,009 | 379 | 12 |
| Equipment | 3,600 | 3,585 | 3,599 | 1 | 0 |
| Level difference | 2,400 | 2,400 | 2,400 | 0 | 0 |
| Multi-target | 2,400 | 1,935 | 1,998 | 398 | 4 |
| Typed | 27,600 | 27,567 | 27,600 | 0 | 0 |
| Total | 39,600 | 38,598 | 38,806 | 778 | 16 |

219 former failed cases now clear; 11 formerly successful stress
cases fail (8 Mage packs, 2 Druid packs, 1 Priest endurance).
Net +208 clears, failed stress scenarios 1,002 -> 794. All 13,200
matching-versus-wrong-school prevention assertions still pass, and
all 27,600 typed cases now clear (previously 33 failed).
All 20,160 ordinary cases still clear; below 20% health watchlist
3 -> 0, >3x target TTK 36 -> 20. Every path and every allocation
retains ordinary viability. Do not treat hard stress failures as
ordinary progression failures.

| Targeted measure | V1 failed | V2 failed |
|---|---:|---:|
| Mage worn | 9 | 0 |
| Mage zero-rest | 96 | 83 |
| Mage 10s rest | 65 | 56 |
| Mage two enemies | 75 | 74 |
| Mage three weak enemies | 57 | 47 |
| Druid two enemies | 19 | 16 |
| Ironhide outdated gear | 3 | 1 |
| Necromancer two enemies | 69 | 66 |
| Necromancer three weak enemies | 14 | 12 |
| Priest zero-rest | 64 | 59 |
| Priest 10s rest | 40 | 35 |
| Priest two enemies | 50 | 43 |
| Priest worn | 3 | 0 |
| Shaman zero-rest | 30 | 4 |
| Shaman 10s rest | 26 | 0 |
| Shaman two enemies | 24 | 0 |
| Shaman three weak enemies | 7 | 0 |

Early Ironhide level-10 median ordinary-mob TTK fell from 25.75s
to 20.00s across the eight allocations. One remaining gear failure
is level-10 Ironhide with all Intellect wearing level-one gear.
Recommended two-full-mob builds improve 143/150 to 147/150;
level-10 Binder, Bonecaller and Ironhide remain the three failures.
Recommended zero-rest improves 140/150 to 145/150; all recommended
10s-rest cases clear.

## Level outcomes (dedicated paired sweep)

| Enemy level | Clears / 2,400 | Median TTK | Player direct landing | Enemy direct landing |
|---|---:|---:|---:|---:|
| -3 | 2,400 | 12.25s | 99.01% | 89.09% |
| Same | 2,400 | 14.25s | 95.02% | 95.25% |
| +3 | 2,399 | 17.25s | 89.33% | 98.99% |

Observed critical rates among critical-eligible landed player attacks
12.98/10.21/7.00%; enemy 7.09/10.00/13.09%. Landing rates include
landing-only application/auto sites; crit rates exclude those sites
and heals. The lone +3 death was Emberwright level 40, all Spirit,
seed 10681, 41s, minimum Mana 0.01%. Both paired lower/equal-level
scenarios cleared. This is a meaningful stochastic failure, not
a reason to reduce the penalty until everything clears.
No level-80 +3 case invented; highest pairing level 77 vs 80.

## Recovery and group guardrails

Of 104 remaining failed 10s-rest scenarios, 57 cleared at 20s and
all 104 at 40s. V1 had 151 failures at 10s, with only 105 clearing
at 40s. The rest rates are candidate fixture assumptions, not
approved runtime recovery timing. On second stochastic seed,
53/498 previously failed primary cases clear; 429 die, 16 time out.
Do not count deterministic Mage/Warrior repeats as independent trials
except the explicit level-difference outcome profiles.

Group unchanged in ordinary clear rate: all 1,440 standard cases
clear without deaths; 237/240 harder cases clear, as V1. The three
hard Lightwarden unspent/Strength/Agility failures remain. Hard
total deaths 139 -> 141, tank deaths 106 -> 108. Paired hard replay
identifies level-80 Penitent focal Stamina and Spirit as the two
cases with one additional tank death each; both still clear. The
only global late Priest change is reduced Lifeward cost, but this
can change fight timing and subsequent healing behaviour; no
causal coefficient conclusion is asserted. Retain as a group risk,
not a fully clean hard regression. Do not tune only two fixed seeds
to remove these deaths.

## Remaining assessment

All five priorities have implemented, exercised candidate changes
with measurable results. Not a claim that every stress build clears,
nor that final ability/rating budgets are frozen. Focus further
work on high-level Mage zero-rest/packs, early pet/tank packs with
real movement/control and enemy targeting, the identified hard
Penitent group healing/timing interactions, and real-world variance.
Actual class implementation, level-dependent bosses, full race/talent
and rank permutations, quest chains and live server tests remain
outside this calibration. PvP deliberately not started.

## Per-specialisation failures (primary matrix)

Each specialisation has 1,320 primary cases; counts include all
allocations and profiles. Every path cleared all control, level
and typed cases in the primary seed. Additional level sweep,
replays and recovery are kept separate.

| Specialisation | Endurance V1→V2 | Gear V1→V2 | Packs V1→V2 | Typed V1→V2 |
|---|---:|---:|---:|---:|
| Arcanist | 53→46 | 3→0 | 46→41 | 3→0 |
| Bastion | 6→6 | 0→0 | 6→6 | 0→0 |
| Beastwarden | 3→3 | 0→0 | 3→3 | 0→0 |
| Binder | 12→12 | 0→0 | 20→20 | 0→0 |
| Bonecaller | 11→11 | 0→0 | 32→31 | 0→0 |
| Breaker | 9→9 | 0→0 | 15→15 | 0→0 |
| Cutthroat | 0→0 | 0→0 | 4→4 | 0→0 |
| Dawnsworn | 0→0 | 0→0 | 0→0 | 0→0 |
| Emberwright | 55→46 | 3→0 | 43→39 | 6→0 |
| Frostbinder | 53→47 | 3→0 | 43→41 | 3→0 |
| Grovekeeper | 23→10 | 0→0 | 7→3 | 0→0 |
| Hexwright | 20→20 | 0→0 | 17→17 | 0→0 |
| Ironhide | 0→0 | 3→1 | 10→11 | 0→0 |
| Lightwarden | 0→0 | 0→0 | 0→0 | 0→0 |
| Longsight | 3→3 | 0→0 | 4→4 | 0→0 |
| Mender | 30→31 | 3→0 | 26→20 | 7→0 |
| Mortuary | 12→11 | 0→0 | 24→21 | 0→0 |
| Nightblade | 3→3 | 0→0 | 7→7 | 0→0 |
| Oathguard | 0→0 | 0→0 | 0→0 | 0→0 |
| Penitent | 36→32 | 0→0 | 25→23 | 4→0 |
| Plaguewright | 20→20 | 0→0 | 27→26 | 0→0 |
| Ruinweaver | 27→27 | 0→0 | 20→20 | 0→0 |
| Saboteur | 11→11 | 0→0 | 18→18 | 0→0 |
| Sanctuary | 38→31 | 0→0 | 26→21 | 4→0 |
| Skirmisher | 0→0 | 0→0 | 0→0 | 0→0 |
| Spiritweaver | 28→1 | 0→0 | 20→0 | 3→0 |
| Stoneward | 0→0 | 0→0 | 0→0 | 0→0 |
| Stormcaller | 28→3 | 0→0 | 11→0 | 3→0 |
| Trailkeeper | 8→8 | 0→0 | 9→9 | 0→0 |
| Wildheart | 0→0 | 0→0 | 2→2 | 0→0 |

Follow-up executed in [group and solo pack calibration V3](PVE_GROUP_AND_PACK_FOLLOWUP_V3.md).
