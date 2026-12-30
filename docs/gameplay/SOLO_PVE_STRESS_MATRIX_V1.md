# Solo PvE stress matrix V1

Executed 30 December 2026; P3-06/P6-04. Companion to
[solo progression](SOLO_PROGRESSION_EXTREME_BUILDS_V1.md) and
[combat ratings](COMBAT_RATING_RULES_V1.md). Offline calibration, not runtime
authority. PvP is explicitly deferred.

## Reproduction and acceptance

```sh
python tools/balance/solo_stress_calibration.py --output /tmp/theia-stress.json
python tools/balance/solo_stress_calibration.py --replay-failures /tmp/theia-stress.json --output /tmp/theia-stress-replay.json
python tools/balance/solo_stress_calibration.py --recovery-followup /tmp/theia-stress.json --output /tmp/theia-recovery.json
python tools/balance/solo_progression_calibration.py --output /tmp/theia-solo.json
python -m unittest discover -s tools/balance -p '*calibration.py'
python -m unittest discover -s tools/balance -p '*_sim.py'
```

Primary matrix: 30 paths × five milestones (10/20/40/60/80) × eight
elective allocations × 33 profiles = 39,600 cases. Every class/path
has all five stress families. For the +3 level profile substitute
level 77 versus 80 for the level-80 milestone because rating tables end
at 80. No fabricated level-83 rating or changed level differential.
Standard same-level control included. One primary seed (0), plus seed-1
replays of all non-deterministic failed cases; Mage and Warrior
standalone outcomes remain deterministic. All five attribute extremes,
unspent, balanced and recommended builds use their existing conservation
rules, with equipment held fixed except in gear scenarios.

Acceptance is no ordinary control failures, resource/health invariants,
school-specific prevention, positive ordinary damage floor, and retention
of expected consequences. A stress scenario is not required to clear;
all deaths and timeouts are reported, not turned into artificial passes.
One result is a single independent scenario, not a count of enemies.
A chain clears only when all three pulls clear. No XP, level-up, quest,
healer party, consumable or live runtime is included. Per-pull timeout
120 seconds. Boundaries and balance thresholds are provisional.

## Five scenarios

1. **Consecutive pulls**: three equal-level mobs, sequential; zero or
   10 seconds of downtime. One actor instance or continuous standalone
   state, with retained health, resource balances and ability cooldowns.
   Mage keeps shield state across stress pulls, and target-specific
   effects expire/reset on a target change. Warrior Momentum decays by
   5/s during rest, with resource conservation adjusted for decay.
   Mage and eight class adapters use their native resource clocks;
   during rest eight-adapter class self-recovery can run as authored.
   Common candidate health recovery during rest is 2.5% of maximum/s.
   No instant full reset, free pet heal or additional Mana grant. The
   10s policy is a calibration assumption, not a locked recovery
   mechanic. Target/cast scheduling is simplified; native class
   adaptations are not fully homogenous.
2. **Gear**: worn level-matched (70% gear budget), ten levels outdated
   standard (minimum item level 1), fine (130%); equal-level enemy
   unchanged. Existing equipment/AP/SP/health/Mana/armour budgets
   apply; precision/crit affect adapters with explicit outcome rolls.
   Mage/Warrior deterministic adapters do not exercise hit/crit changes.
3. **Level difference**: ±3 enemy levels with unchanged player gear;
   enemy HP and pressure scale from existing level targets; mitigation
   is computed at defender level, anchored to the configured fraction.
   This does not implement level-based miss, dodge, crit suppression,
   aggro radius, XP rewards or boss rules.
4. **Multi-target**: two full ordinary mobs or three weaker mobs
   (each 60% HP and pressure); simultaneous attacks and separate HP,
   threat, targets and control state for eight class adapters. Existing
   AoE target caps honoured; direct crowd-control suppresses attacks
   while active, not every slow or snare. All clustered; Warrior uses
   its existing bounded frontal cleave and Mage uses the published
   fixture Prism Burst (16/32/52/72, three-target cap, secondary 70%,
   actual separate remaining health), single-target roots/slows and
   simultaneous background attackers. Other Mage area abilities and
   movement/LOS, kiting and crowd-control interactions are not fully
   modelled. This is not a worst-case spatial/AI simulation.
5. **Typed damage**: for each of 11 canonical schools (physical, arcane,
   fire, frost, lightning, nature, necrotic, poison, psychic, radiant,
   shadow), a fixed enemy with 45% resistance to that school (20% other
   schools), same incoming school and either matching player 45%
   resistance or an unrelated school. For physical, use armour ratings
   rather than magical resistance. One extra mixed attack divides raw
   physical/fire/poison 40/30/30%; player fire resistance and enemy
   poison resistance. Incoming parts each apply their school rating
   once, after which native guard/barrier pools can spend only to the
   20% pre-prevention floor. Outgoing class school tags are resolved
   individually; no generic magic reduction layered over typed ones.
   All 13,200 actual paired matching vs wrong-school reduction
   assertions passed. Incoming timed events are a substitution for
   ordinary enemy hits, not a detailed type-specific spell/DoT scheduler.

## Executed primary outcomes

| Family | Runs | Clears | Deaths | Timeouts |
|---|---:|---:|---:|---:|
| Control | 1,200 | 1,200 | 0 | 0 |
| Endurance | 2,400 | 1,911 | 455 | 34 |
| Gear | 3,600 | 3,585 | 12 | 3 |
| Level difference | 2,400 | 2,400 | 0 | 0 |
| Multi-target | 2,400 | 1,935 | 444 | 21 |
| Typed damage | 27,600 | 27,567 | 24 | 9 |
| **Total** | **39,600** | **38,598** | **935** | **67** |

| Profile | Clears / 1,200 | Recommended / 150 | Unspent / 150 |
|---|---:|---:|---:|
| Zero-rest chain | 862 | 140 | 80 |
| 10s rest | 1,049 | 150 | 117 |
| Worn | 1,188 | 150 | 146 |
| Outdated | 1,197 | 150 | 149 |
| Fine | 1,200 | 150 | 150 |
| -3 levels | 1,200 | 150 | 150 |
| +3 levels | 1,200 | 150 | 150 |
| Two ordinary mobs | 848 | 143 | 72 |
| Three weak mobs | 1,087 | 150 | 124 |

All 13,200 matched-school cases, all 1,200 mixed cases, and 13,167/13,200
wrong-school cases cleared. Wrong-school failures: arcane 9, fire 3,
lightning 6, radiant 15. Other six magical schools and physical wrong
school cleared. Matching resistance improved actual prevented fraction
for every pair with incoming damage; none lacked an incoming event.
All observed ordinary rating prevention remained below/equal to 80%.
Existing class protection floor assertions passed.

**Follow-up:** With 10s rest, 187 previously failed zero-rest cases
cleared; no originally successful chain regressed. Of the 151 still
failing, 42 clear with 20s rest and 105 with 40s (46 still fail).
These two runs are paired to the same original 151 cases; not independent
samples. On a second stochastic seed, 67/652 initially failing
non-deterministic cases cleared, 528 died, 57 timed out. Deterministic
Mage and Warrior cases were not duplicated as independent random tests.
Additional runs: 954. Total new stress executions: 40,554 (including
paired follow-up/replay, excluding exploratory passes). Original 20,160
ordinary cases also re-ran with no failures, unchanged watchlist
(3 below 20% health, 36 beyond 3× target TTK). 135 calibration tests and
29 standalone simulation tests passed.

## Failures by specialisation

Counts below are primary failed stress scenarios, not separate deaths
and not a ranking of class power. Each path ran 1,320 scenarios; every
path cleared all 40 ordinary controls and 80 level-difference cases.

| Path | Endurance | Gear | Packs | Typed |
|---|---:|---:|---:|---:|
| Arcanist | 53 | 3 | 46 | 3 |
| Bastion | 6 | 0 | 6 | 0 |
| Beastwarden | 3 | 0 | 3 | 0 |
| Binder | 12 | 0 | 20 | 0 |
| Bonecaller | 11 | 0 | 32 | 0 |
| Breaker | 9 | 0 | 15 | 0 |
| Cutthroat | 0 | 0 | 4 | 0 |
| Dawnsworn | 0 | 0 | 0 | 0 |
| Emberwright | 55 | 3 | 43 | 6 |
| Frostbinder | 53 | 3 | 43 | 3 |
| Grovekeeper | 23 | 0 | 7 | 0 |
| Hexwright | 20 | 0 | 17 | 0 |
| Ironhide | 0 | 3 | 10 | 0 |
| Lightwarden | 0 | 0 | 0 | 0 |
| Longsight | 3 | 0 | 4 | 0 |
| Mender | 30 | 3 | 26 | 7 |
| Mortuary | 12 | 0 | 24 | 0 |
| Nightblade | 3 | 0 | 7 | 0 |
| Oathguard | 0 | 0 | 0 | 0 |
| Penitent | 36 | 0 | 25 | 4 |
| Plaguewright | 20 | 0 | 27 | 0 |
| Ruinweaver | 27 | 0 | 20 | 0 |
| Saboteur | 11 | 0 | 18 | 0 |
| Sanctuary | 38 | 0 | 26 | 4 |
| Skirmisher | 0 | 0 | 0 | 0 |
| Spiritweaver | 28 | 0 | 20 | 3 |
| Stoneward | 0 | 0 | 0 | 0 |
| Stormcaller | 28 | 0 | 11 | 3 |
| Trailkeeper | 8 | 0 | 9 | 0 |
| Wildheart | 0 | 0 | 2 | 0 |

## Decisions and remaining risk

- Preserve the attribute trade-offs and 80% ordinary prevention cap; no
  global damage buffs, enemy nerfs, mana-cost changes or hidden recovery
  were applied to make the stress profiles clear.
- Worn gear: at level 80, each Mage path dies with all Strength,
  all Agility or unspent; Mender with those allocations times out.
  Level-10 Ironhide with level-1 gear dies on Intellect, Spirit or
  unspent (3 cases). All recommended gear tests pass. Keep normal
  gear progression accessible and warn players against obsolete gear;
  inspect early Ironhide rank pacing.
- Recommended: 10 of 150 fail zero-rest but none fail with 10s rest.
  Two full mobs still kill seven recommended builds: level-80
  Emberwright/Frostbinder/Arcanist and level-10 Binder/Bonecaller/
  Mortuary/Ironhide. Three weaker mobs clear all recommended builds.
  An accidental second equal-level enemy is a meaningful risk, not
  a guaranteed victory. Early pet roles and late Mage pack control/
  efficient area rotation warrant further work. Prism Burst inclusion
  is not a general class tuning pass.
- All ordinary, gear-recommended and level-differential controls pass;
  poorly allocated builds with badly degraded gear or continuous combat
  are not guaranteed safe. A separate calibration of the 46 extended
  recovery failures and the worst mana-limited builds should compare
  actual low-cost filler, safe downtime, consumables and quest reward
  gear before approving sustained progression. Do not silently boost
  class output on the basis of this isolated fixture.
- Full enemy level-difference outcomes, runtime movement and control,
  incoming periodic/status scheduling, threat target/pet behaviour,
  terrain/LOS, quest/XP traversal, complete talents/gear/race diversity,
  and real server tests are outstanding. All primary runs are milestone
  sweeps, not every level. No PvP balancing or implementation attempted.

Follow-up: [Solo PvE balance priorities V2](SOLO_PVE_BALANCE_PRIORITIES_V2.md)
records the implemented candidate refinements, re-executed primary
matrix, paired level outcomes, further recovery, and group guardrails.
V1 figures above remain the historical comparison baseline.
