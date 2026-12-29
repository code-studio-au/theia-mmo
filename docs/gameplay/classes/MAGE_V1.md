# Mage — ability catalogue v1

Status: first-pass recommendation, 30 December 2026; no runtime implementation or numerical tuning claimed. See [class framework](../CLASS_DESIGN_V1.md).

**Role:** Ranged magical damage / control

**Resource:** Mana exclusively. Planned spell sequences create short-lived patterns as modifiers rather than additional reserves.

**Equipment:** Light armour, staves and magical foci.

**Cultural identity and limitations:** Human academies, Aelari wards and Vaelari research, Halfling ingenuity. Fragile and vulnerable to interruption; magical disciplines are learned, finite and shared.

## Shared abilities

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 1 | Arc Spark | 1, 12, 28, 48, 68 | Basic Mana-cost directed energy bolt |
| 2 | Kindle | 2, 14, 30, 50, 70 | Apply energy damage over time |
| 3 | Rime Thread | 3, 16, 32, 52, 72 | Mana-cost damage and brief slow |
| 4 | Pattern Shield | 4, 18, 34, 54, 74 | Mana-cost personal absorb |
| 6 | Disrupt Pattern | 6 (single) | Interrupt eligible cast |
| 8 | Conflux Bolt | 8, 24, 40, 60, 78 | Cast-time direct magical damage |
| 12 | Unbind | 12 (single) | Remove eligible hostile ward |
| 16 | Prism Burst | 16, 32, 52, 72 | Bounded nearby magical damage |
| 20 | Quiet Study | 20 (single) | Channel Mana recovery; vulnerable to interruption |
| 30 | Folded Ward | 30, 48, 68 | Strengthen protection on selected ally |

## Emberwright — Energy damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 10 | Cinder Lance | 10, 26, 46, 66 | Mana-cost strong fire-aspected bolt |
| 25 | Heatwake | 25, 45, 65 | Apply short area energy damage |
| 40 | Burning Lattice | 40, 60, 76 | Consume own Kindle to concentrate damage |
| 60 | Furnace Pulse | 60, 76 | Limited nearby burst |
| 80 | Crown of Embers | 80 (single) | Capstone burst with a preparation requirement |

## Frostbinder — Control/damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 10 | Rime Lance | 10, 26, 46, 66 | Damage slowed target |
| 25 | Shiver Field | 25, 45, 65 | Bounded slowing area |
| 40 | Frost Lattice | 40, 60, 76 | Eligible short root and damage |
| 60 | Glacial Ward | 60, 76 | Enhanced personal absorb |
| 80 | Winter Pattern | 80 (single) | Capstone bounded chilling damage and slow |

## Arcanist — Form/Mind damage/control

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 10 | Fracture Script | 10, 26, 46, 66 | Disrupt hostile magical pattern with damage |
| 25 | Mirrored Thread | 25, 45, 65 | Illusory distraction on eligible enemy |
| 40 | Resonant Bolt | 40, 60, 76 | Direct damage enhanced by own pattern |
| 60 | Pattern Cascade | 60, 76 | Bounce damage to limited explicitly eligible targets |
| 80 | Perfect Equation | 80 (single) | Capstone complex Form/Energy working |

## Proposed talent choices

- 35: choose Efficient Casting (Arc Spark cost) or Stable Pattern (shield duration).
- 55: choose Focused Study (Conflux cast efficiency) or Controlled Reach (path control duration within CC limits).

## Validation

One pathway selected at 10; each subsequent tier requires the previous tier. Ten shared plus five chosen active families; higher ranks replace lower ranks in the same slot. Coefficients, costs, durations, cooldowns and rank acquisition method remain open. Verify authoritative resource transactions, level/path gates, rank replacement, explicit targeting, range, LOS, facing, movement, cast interruption, stacking, death/reconnect, respec, solo viability and group role. Resource gains are capped and cannot be farmed from failed actions. Any companion/focus/construct needs ownership, lifecycle cleanup and bounded effects. No implementation or new lore lock is claimed.
