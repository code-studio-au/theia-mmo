# Mage simulation pass 1 — provisional

References: MAGE_V1.md, MAGE_SPECIALISATION_TREES_V1.md, MAGE_BALANCE_V1.md, Warrior reference progression. No runtime change.

## Reproduce

From tools/balance: `python -m unittest mage_sim -q` (five tests passed), then `python mage_sim.py --csv mage-results.csv`. Standalone Python, deterministic 250 ms ticks, no external dependencies. The single-target fixtures use the same level 1–80 reference enemy HP and target TTK as Warrior. Melee begins 20 m away, caster 12 m away; enemy movement and interruptible spell timing are simplified. Mixed allocation is half Intellect, quarter Stamina and quarter Spirit; seven allocation cases include every single-stat extreme and unspent points. Intellect changes spell power/max Mana, Spirit changes regeneration, Stamina changes HP using provisional coefficients in the script. No extra level multiplier. The three-pull fixture carries HP, Mana and cooldowns across ten-second rests (25% maximum health and 40% maximum Mana restored, capped). No gear changes or outside healing.

## Measured results

3,444 scenarios; 3,108 of 3,108 single-enemy cases cleared; 96 of 336 three-pull cases cleared. Five unit tests passed. The repeated cases span all 16 combinations of the four binary passive tiers per spec and all seven allocations; not every talent effect is implemented.

| At level 80, mixed, default passive choices, melee enemy | TTK (s) | Mana left | HP lost |
|---|---:|---:|---:|
| Emberwright | 15.25 | 31.13% | 17.86% |
| Frostbinder | 19.25 | 4.50% | 19.44% |
| Arcanist | 14.75 | 23.85% | 17.86% |

Target 18 s, ordinary solo reference. Median mixed melee TTK/target across available levels: Core 1.193, Emberwright 1.022, Frostbinder 1.100, Arcanist 1.080. Repeated pulls: each spec cleared 32/112; all 16 mixed and all 16 full-Intellect configurations cleared, all other allocations failed in this fixture. These outcomes indicate the current resource and rotation assumptions are too punitive outside Intellect allocation; they are not proof of in-game class viability. Mixed three-pull combat time (excluding rests): 60.25/82.5/58.25 seconds respectively. Mana dips near zero for all three.

## Coverage

17 ability families represented in the standalone slice; 15 exercised by this scenario matrix: Arc Spark, Burning Lattice, Cinder Lance, Conflux Bolt, Disrupt Pattern, Fracture Script, Frost Lattice, Glacial Ward, Kindle, Pattern Shield, Perfect Equation, Quiet Study, Resonant Bolt, Rime Lance and Rime Thread. Crown of Embers and Mirrored Thread modelled but not selected by these rotations. Mirrored Thread is approximated as breakable root rather than aggro/distraction behavior; not qualified. Kindle snapshots source scaling; Burning Lattice consumes remaining ticks once, no repeated outgoing scaling. No full AoE, movement/kiting, group threat or all defensive/utility effects; Unbind, Prism Burst, Folded Ward, Heatwake, Furnace Pulse, Shiver Field, Winter Pattern and Pattern Cascade are not modelled. No full spell-specific resistance, avoidance, crit or PvP pipeline. No claim of full class coverage.

## Next pass

Test sensitivity to cost, regeneration and affordable filler policy independently; preserve rank gates and actual spell identities. Verify extreme/no-Intellect allocations remain viable over planned travel and combat pacing but with meaningful damage and resource trade-offs. Bring Emberwright/Arcanist level-80 speed and Frostbinder closer to target, while preserving distinct control versus damage roles. Extend rotations and focused checks to the remaining eight ability families, the unexercised capstone/distraction, all passive effects, multiple enemies, threat, range and control restrictions. Re-run and compare with Warrior. Values and recovery assumptions remain proposed, not locked or deployed.
