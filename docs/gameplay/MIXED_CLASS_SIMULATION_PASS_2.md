# Mixed class simulation pass 2 — Warrior damage and expedition endurance

Provisional design fixture only; no live combat, release or runtime changes.

## Warrior completion

Breaker and Skirmisher now occupy independent damage slots in mixed rosters, completing initial group coverage of all 30 specialisations across the ten classes. The adapter uses the existing Warrior candidate damage, Momentum and weapon timing mechanics, including the proposed rank-I Slash modifier, Breaker heavy-action cost reductions and Skirmisher slower autoattack cadence. Momentum comes from landed qualifying hits; movement or interruption can cancel Steel Tempest, without refund. Out-of-combat Momentum fades at five per second. No taunt is added to the damage rotation.

This is a group prototype, not full Warrior parity: shared armour exposure is approximated for the applying Warrior only, the rotation does not exercise every utility, and no talent/loadout sweep or full spatial simulation is included. Bastion and Mage retain their earlier group subsets.

The new 5-player roster uses Bastion, Mender, Breaker, Skirmisher and Emberwright. At level 80, both seeds cleared the prepared, movement and hard encounters; hard runs incurred one to two deaths.

| Profile | Breaker DPS range | Skirmisher DPS range |
|---|---:|---:|
| Prepared | 84.4–87.2 | 89.4–94.4 |
| Movement proxy | 62.6–69.5 | 77.5–78.5 |
| 125% boss scale | 77.8–84.6 | 87.9–90.8 |

Damage is effective damage divided by total encounter time; no claim of final role equivalence from two seeds. Breaker is movement-sensitive. Retain provisional coefficients until gear, positioning and encounter-specific testing are available.

The expanded mixed matrix ran 274 scenarios at levels 20, 40 and 80, across 5/10/20/40-player test sizes. 266 cleared and 216 were casualty-free.

## Expedition fixture

Three consecutive boss-fixture waves share the same actors, health, Mana and secondary resources, cooldown clocks, consumable stock, companions and RNG. Only the new encounter's enemy health, threat tables, phase, hazards and boss-specific tank stacks reset. Enemy IDs remain unique across waves. No automatic resurrection or resource refill. A rest interval advances the same clock, permits existing class recovery and consumes finite food/drink when eligible, with three health and Mana potions per eligible player, a shared potion cooldown, and finite buff supplies. Zero-rest starts the next fight on the next tick. Each boundary records the persistent actor state. Single-encounter callers retain the previous default stock and timing.

100 expeditions, each requesting three waves, use ten explicit 5/10-player lineups, level 80, two seeds and five profiles. This is a repeated-boss stress test, not an actual dungeon route or final recovery policy.

| Profile | Complete expedition | Casualty-free | Waves cleared (of 60) | Player deaths |
|---|---:|---:|---:|---:|
| Prepared, no rest | 2/20 | 1 | 35 | 122 |
| Prepared, 20s rest | 19/20 | 13 | 59 | 17 |
| Unprepared, 20s rest | 2/20 | 1 | 28 | 122 |
| Prepared, 20s rest, 125% boss | 4/20 | 1 | 26 | 115 |
| Prepared, 20s rest, movement | 19/20 | 14 | 59 | 18 |
| Total | 46/100 | 30 | 207/300 | 394 |

Deaths are cumulative over each expedition; a dead character does not return. Waves not reached after failure count against the requested denominator, not as separately attempted wipes. The rest model permits class recovery and finite consumables, but is not yet a validated player travel, resurrection, or rest system. Static positions and supported movement profiles remain approximations; no runtime pathing or itemization model.

Prepared normal groups benefit substantially from recovery. The Warrior roster completes both rested normal and movement expeditions casualty-free but dies on its third immediate-chain wave in both seeds. The prepared hard profile has a low completion rate even with recovery. Do not nerf all encounters or raise all healer resources on that evidence alone. Next test realistic trash/boss sequences, recovery durations, consumable availability, equipment and tank/healer pair-specific endurance before changing budgets.

## Reproduce

From `tools/balance`:

```
python -m unittest mixed_class_calibration druid_calibration shaman_calibration warlock_calibration necromancer_calibration ranger_calibration rogue_calibration paladin_calibration paladin_sim raid_encounter mage_encounter priest_sim threat_sim priest_endurance consumable_calibration expedition_calibration -q
python mixed_class_calibration.py --output mixed_class_results.json --workers 4
python expedition_calibration.py --output expedition_results.json --workers 4
```

83 automated regression tests passed, including six new endurance/Warrior checks. Generated JSON is not a checked-in artifact. All numerical results are provisional and nothing is deployed.
