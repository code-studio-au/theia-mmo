# Mage specialisation trees — proposed v1

30 December 2026. Draft for creator review, consistent with the reviewed [Warrior prototype](WARRIOR_SPECIALISATION_TREES_V1.md). No implementation, balance values or approval of this class's individual effects implied. Retain the original [ability catalogue](MAGE_V1.md), ten core abilities, rank gates, resource rules and five active milestones per specialisation. Learn active abilities and ranks from class trainers once eligible; starting ability is granted at creation. Only the selected path is available. Four passive tiers at levels 20, 35, 55 and 70; choose one of two, with choices reconverging and no additional currency or active button. These replace the earlier proposed standalone talent choices for this class if approved. Selection/trainer and respec policy remain open.

Each passive is one rank; no changes to targeting eligibility, cap, stacking, lifecycle, resource-event authority or existing combat restrictions unless separately reviewed. Placeholder values are tuning fields, not literal game UI; show resolved benefit and drawback with learned rank, unlock level, selected/eligible/locked state. Explicit percentage bonuses refer to existing effects, not automatic extra level scaling. Trade-offs should be modest; preserve viable mixed builds and test combinations, cooldowns, costs, resource caps, solo/group roles, persistence and PvP.

## Emberwright — Energy damage

High-impact energy bursts versus sustained burning damage.

| Level | Active ability milestone |
| ---: | --- |
| 10 | Cinder Lance |
| 25 | Heatwake |
| 40 | Burning Lattice |
| 60 | Furnace Pulse |
| 80 | Crown of Embers |

| Level | Branch | Talent | Affected ability | Player-facing benefit | Drawback / limitation |
| ---: | --- | --- | --- | --- | --- |
| 20 | Ignition | Hot Lance | Cinder Lance | Increase damage by {damage_bonus_pct}%. | Costs {mana_increase} extra Mana. |
| 20 | Ember control | Lasting Kindle | Kindle | Extend burn duration by {duration_bonus_s} seconds. | None |
| 35 | Ignition | Flaring Wake | Heatwake | Increase area damage per tick by {tick_damage_bonus_pct}%. | None |
| 35 | Ember control | Efficient Spark | Arc Spark | Reduce Mana cost by {mana_reduction}. | None |
| 55 | Ignition | Lattice Compression | Burning Lattice | Increase its concentrated damage by {damage_bonus_pct}%. | Cooldown increases by {cooldown_increase_s} seconds. |
| 55 | Ember control | Smouldering Pattern | Kindle | Increase burn damage per tick by {tick_damage_bonus_pct}%. | None |
| 70 | Ignition | Furnace Heart | Furnace Pulse | Increase burst damage by {damage_bonus_pct}%. | Cooldown increases by {cooldown_increase_s} seconds. |
| 70 | Ember control | Wide Heatwake | Heatwake | Increase radius by {radius_bonus_m} metres without increasing target cap. | None |

## Frostbinder — Control/damage

Precision against slowed enemies versus control and shielding.

| Level | Active ability milestone |
| ---: | --- |
| 10 | Rime Lance |
| 25 | Shiver Field |
| 40 | Frost Lattice |
| 60 | Glacial Ward |
| 80 | Winter Pattern |

| Level | Branch | Talent | Affected ability | Player-facing benefit | Drawback / limitation |
| ---: | --- | --- | --- | --- | --- |
| 20 | Frozen edge | Cold Precision | Rime Lance | Increase damage against eligible slowed enemies by {damage_bonus_pct}%. | None |
| 20 | Wardcraft | Thick Pattern | Pattern Shield | Increase personal absorption by {absorb_bonus_pct}%. | None |
| 35 | Frozen edge | Measured Rime | Rime Thread | Reduce Mana cost by {mana_reduction}. | None |
| 35 | Wardcraft | Lasting Shiver | Shiver Field | Extend the slowing field by {duration_bonus_s} seconds. | Cooldown increases by {cooldown_increase_s} seconds. |
| 55 | Frozen edge | Fracturing Frost | Frost Lattice | Increase damage by {damage_bonus_pct}%. | None |
| 55 | Wardcraft | Precise Lattice | Frost Lattice | Reduce cooldown by {cooldown_reduction_s} seconds without changing root limits. | None |
| 70 | Frozen edge | Glacial Resolve | Glacial Ward | Increase absorption by {absorb_bonus_pct}%. | Cooldown increases by {cooldown_increase_s} seconds. |
| 70 | Wardcraft | Lingering Rime | Rime Thread | Extend its existing slow by {duration_bonus_s} seconds. | None |

## Arcanist — Form/Mind damage/control

Damage from prepared patterns versus disruption and efficient casting.

| Level | Active ability milestone |
| ---: | --- |
| 10 | Fracture Script |
| 25 | Mirrored Thread |
| 40 | Resonant Bolt |
| 60 | Pattern Cascade |
| 80 | Perfect Equation |

| Level | Branch | Talent | Affected ability | Player-facing benefit | Drawback / limitation |
| ---: | --- | --- | --- | --- | --- |
| 20 | Pattern force | Sharp Fracture | Fracture Script | Increase damage by {damage_bonus_pct}%. | None |
| 20 | Pattern control | Quiet Disruption | Disrupt Pattern | Reduce cooldown by {cooldown_reduction_s} seconds. | None |
| 35 | Pattern force | Measured Conflux | Conflux Bolt | Reduce Mana cost by {mana_reduction}. | None |
| 35 | Pattern control | Extended Mirror | Mirrored Thread | Extend eligible distraction by {duration_bonus_s} seconds. | Cooldown increases by {cooldown_increase_s} seconds. |
| 55 | Pattern force | Resonant Precision | Resonant Bolt | Increase its bonus damage from your own pattern by {damage_bonus_pct}%. | None |
| 55 | Pattern control | Unbinder's Craft | Unbind | Reduce cooldown by {cooldown_reduction_s} seconds. | None |
| 70 | Pattern force | Lattice Cascade | Pattern Cascade | Increase damage to eligible secondary targets by {secondary_damage_bonus_pct}%. | Cooldown increases by {cooldown_increase_s} seconds. |
| 70 | Pattern control | Refined Fracture | Fracture Script | Reduce cooldown by {cooldown_reduction_s} seconds. | None |

