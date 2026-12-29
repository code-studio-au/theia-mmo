# Druid specialisation trees — proposed v1

30 December 2026. Draft for creator review, consistent with the reviewed [Warrior prototype](WARRIOR_SPECIALISATION_TREES_V1.md). No implementation, balance values or approval of this class's individual effects implied. Retain the original [ability catalogue](DRUID_V1.md), ten core abilities, rank gates, resource rules and five active milestones per specialisation. Learn active abilities and ranks from class trainers once eligible; starting ability is granted at creation. Only the selected path is available. Four passive tiers at levels 20, 35, 55 and 70; choose one of two, with choices reconverging and no additional currency or active button. These replace the earlier proposed standalone talent choices for this class if approved. Selection/trainer and respec policy remain open.

Each passive is one rank; no changes to targeting eligibility, cap, stacking, lifecycle, resource-event authority or existing combat restrictions unless separately reviewed. Placeholder values are tuning fields, not literal game UI; show resolved benefit and drawback with learned rank, unlock level, selected/eligible/locked state. Explicit percentage bonuses refer to existing effects, not automatic extra level scaling. Trade-offs should be modest; preserve viable mixed builds and test combinations, cooldowns, costs, resource caps, solo/group roles, persistence and PvP.

## Wildheart — Melee form damage

Heavy form finishers versus sustained Instinct and attack cadence.

| Level | Active ability milestone |
| ---: | --- |
| 10 | Raking Claw |
| 25 | Hunting Mark |
| 40 | Pounce Cut |
| 60 | Feral Rhythm |
| 80 | Wilderness Fury |

| Level | Branch | Talent | Affected ability | Player-facing benefit | Drawback / limitation |
| ---: | --- | --- | --- | --- | --- |
| 20 | Predator | Raking Force | Raking Claw | Increase damage by {damage_bonus_pct}%. | None |
| 20 | Instinct | Wild Instinct | Wild Claw | Generate {instinct_bonus} more Instinct on a landed attack. | None |
| 35 | Predator | Hunter's Focus | Hunting Mark | Increase eligible follow-up claw damage by {damage_bonus_pct}%. | None |
| 35 | Instinct | Lasting Hunt | Hunting Mark | Extend mark duration by {duration_bonus_s} seconds. | None |
| 55 | Predator | Powerful Pounce | Pounce Cut | Increase damage by {damage_bonus_pct}%. | Costs {instinct_increase} additional Instinct. |
| 55 | Instinct | Measured Pounce | Pounce Cut | Reduce Instinct cost by {instinct_reduction}. | None |
| 70 | Predator | Sustained Rhythm | Feral Rhythm | Extend its cadence buff by {duration_bonus_s} seconds. | Cooldown increases by {cooldown_increase_s} seconds. |
| 70 | Instinct | Efficient Rhythm | Feral Rhythm | Reduce Instinct cost by {instinct_reduction}. | None |

## Grovekeeper — Healer

Sustained healing over time versus protective and group recovery support.

| Level | Active ability milestone |
| ---: | --- |
| 10 | Deep Bloom |
| 25 | Seed Ward |
| 40 | Grove Pulse |
| 60 | Living Canopy |
| 80 | Verdant Refuge |

| Level | Branch | Talent | Affected ability | Player-facing benefit | Drawback / limitation |
| ---: | --- | --- | --- | --- | --- |
| 20 | Bloom | Sustained Bloom | Deep Bloom | Extend healing duration by {duration_bonus_s} seconds. | None |
| 20 | Canopy | Gentle Leaves | Leaf Mend | Reduce Mana cost by {mana_reduction}. | None |
| 35 | Bloom | Full Bloom | Deep Bloom | Increase healing per tick by {tick_heal_bonus_pct}%. | Costs {mana_increase} additional Mana. |
| 35 | Canopy | Rooted Shelter | Seed Ward | Increase absorb amount by {absorb_bonus_pct}%. | None |
| 55 | Bloom | Living Bloom | Life Bloom | Increase healing per tick by {tick_heal_bonus_pct}%. | None |
| 55 | Canopy | Gathered Healing | Grove Pulse | Increase healing per eligible target by {healing_bonus_pct}%. | None |
| 70 | Bloom | Canopy Flourish | Living Canopy | Increase healing per pulse by {tick_heal_bonus_pct}%. | Costs {mana_increase} additional Mana. |
| 70 | Canopy | Patient Canopy | Living Canopy | Reduce Mana cost by {mana_reduction}. | None |

## Ironhide — Form tank

Resilient animal-form defence versus reliable enemy control.

| Level | Active ability milestone |
| ---: | --- |
| 10 | Ironhide Form |
| 25 | Heavy Paw |
| 40 | Guarding Growl |
| 60 | Stonebark |
| 80 | Ancient Hide |

| Level | Branch | Talent | Affected ability | Player-facing benefit | Drawback / limitation |
| ---: | --- | --- | --- | --- | --- |
| 20 | Hide | Thick Bark | Barkskin Ward | Increase existing mitigation by {mitigation_bonus_pct}%. | Costs {mana_increase} additional Mana. |
| 20 | Guard | Instinctive Claw | Wild Claw | Generate {instinct_bonus} more Instinct per landed attack. | None |
| 35 | Hide | Steady Paw | Heavy Paw | Generate {instinct_bonus} more Instinct on a landed attack. | None |
| 35 | Guard | Threatening Paw | Heavy Paw | Increase threat by {threat_bonus_pct}%. | None |
| 55 | Hide | Enduring Ward | Barkskin Ward | Extend mitigation duration by {duration_bonus_s} seconds. | Cooldown increases by {cooldown_increase_s} seconds. |
| 55 | Guard | Focused Growl | Guarding Growl | Reduce cooldown by {cooldown_reduction_s} seconds. | None |
| 70 | Hide | Stonehide | Stonebark | Increase its mitigation by {mitigation_bonus_pct}%. | Costs {instinct_increase} additional Instinct. |
| 70 | Guard | Efficient Stonebark | Stonebark | Reduce Instinct cost by {instinct_reduction}. | None |

