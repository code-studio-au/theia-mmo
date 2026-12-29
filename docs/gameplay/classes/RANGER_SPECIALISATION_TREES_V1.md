# Ranger specialisation trees — proposed v1

30 December 2026. Draft for creator review, consistent with the reviewed [Warrior prototype](WARRIOR_SPECIALISATION_TREES_V1.md). No implementation, balance values or approval of this class's individual effects implied. Retain the original [ability catalogue](RANGER_V1.md), ten core abilities, rank gates, resource rules and five active milestones per specialisation. Learn active abilities and ranks from class trainers once eligible; starting ability is granted at creation. Only the selected path is available. Four passive tiers at levels 20, 35, 55 and 70; choose one of two, with choices reconverging and no additional currency or active button. These replace the earlier proposed standalone talent choices for this class if approved. Selection/trainer and respec policy remain open.

Each passive is one rank; no changes to targeting eligibility, cap, stacking, lifecycle, resource-event authority or existing combat restrictions unless separately reviewed. Placeholder values are tuning fields, not literal game UI; show resolved benefit and drawback with learned rank, unlock level, selected/eligible/locked state. Explicit percentage bonuses refer to existing effects, not automatic extra level scaling. Trade-offs should be modest; preserve viable mixed builds and test combinations, cooldowns, costs, resource caps, solo/group roles, persistence and PvP.

## Longsight — Ranged damage

Heavy aimed shots versus consistent ranged pressure.

| Level | Active ability milestone |
| ---: | --- |
| 10 | Horizon Shot |
| 25 | Steady Breath |
| 40 | Needle Volley |
| 60 | Seamfinder |
| 80 | Farwatch Release |

| Level | Branch | Talent | Affected ability | Player-facing benefit | Drawback / limitation |
| ---: | --- | --- | --- | --- | --- |
| 20 | Precision | Deep Focus | Measured Shot | Generate {focus_bonus} additional Focus on a landed shot. | None |
| 20 | Sustained fire | Long Horizon | Horizon Shot | Increase range by {range_bonus_m} metres. | None |
| 35 | Precision | Drawn to the Limit | Horizon Shot | Deal {damage_bonus_pct}% more damage. | Costs {focus_increase} additional Focus. |
| 35 | Sustained fire | Quiet Breath | Steady Breath | Increase the next aimed shot's bonus by {damage_bonus_pct}%. | None |
| 55 | Precision | Seam Seeking | Deep Draw | Deal {damage_bonus_pct}% more damage. | Costs {focus_increase} additional Focus. |
| 55 | Sustained fire | Threaded Volley | Needle Volley | Increase damage to eligible secondary targets by {secondary_damage_bonus_pct}%. | None |
| 70 | Precision | Marked Precision | Seamfinder | Increase its bonus damage to marked enemies by {damage_bonus_pct}%. | None |
| 70 | Sustained fire | Measured Aim | Deep Draw | Reduce Focus cost by {focus_reduction}. | None |

## Beastwarden — Companion damage

Companion attack pressure versus companion upkeep and protection.

| Level | Active ability milestone |
| ---: | --- |
| 10 | Call Companion |
| 25 | Coordinated Fang |
| 40 | Field Dressing |
| 60 | Guard Command |
| 80 | Pack Accord |

| Level | Branch | Talent | Affected ability | Player-facing benefit | Drawback / limitation |
| ---: | --- | --- | --- | --- | --- |
| 20 | Pack assault | Hunting Rhythm | Measured Shot | Generate {focus_bonus} more Focus on a landed shot. | None |
| 20 | Companion care | Trail Recovery | Field Remedy | Increase self recovery by {healing_bonus_pct}%. | None |
| 35 | Pack assault | Fierce Command | Coordinated Fang | Increase the commanded attack's damage by {damage_bonus_pct}%. | Costs {focus_increase} additional Focus. |
| 35 | Companion care | Careful Command | Coordinated Fang | Reduce Focus cost by {focus_reduction}. | None |
| 55 | Pack assault | Predator's Signal | Spotter's Mark | Extend mark duration by {duration_bonus_s} seconds. | None |
| 55 | Companion care | Steady Hands | Field Dressing | Increase healing of your owned companion by {healing_bonus_pct}%. | None |
| 70 | Pack assault | Pack Timing | Coordinated Fang | Reduce cooldown by {cooldown_reduction_s} seconds. | None |
| 70 | Companion care | Patient Guardian | Guard Command | Extend the existing protection effect by {duration_bonus_s} seconds. | Cooldown increases by {cooldown_increase_s} seconds. |

## Trailkeeper — Control/ranged damage

Trap damage versus control and ally protection.

| Level | Active ability milestone |
| ---: | --- |
| 10 | Thornline Trap |
| 25 | Tripwire Bolt |
| 40 | Ambush Volley |
| 60 | Wilderness Screen |
| 80 | Closing Ring |

| Level | Branch | Talent | Affected ability | Player-facing benefit | Drawback / limitation |
| ---: | --- | --- | --- | --- | --- |
| 20 | Ambush | Thorncraft | Thornline Trap | Increase trap damage by {damage_bonus_pct}%. | Costs {focus_increase} extra Focus. |
| 20 | Path control | Trailkeeper's Knot | Trail Snare | Increase the existing slow duration by {duration_bonus_s} seconds. | None |
| 35 | Ambush | Barbed Trap | Thornline Trap | Reduce Focus cost by {focus_reduction}. | None |
| 35 | Path control | Quick Tripwire | Tripwire Bolt | Reduce cooldown by {cooldown_reduction_s} seconds. | None |
| 55 | Ambush | Sprung Ambush | Ambush Volley | Increase damage by {damage_bonus_pct}% against eligible enemies near a sprung trap. | None |
| 55 | Path control | Pinning Craft | Pinning Shaft | Increase its slow duration by {duration_bonus_s} seconds. | Costs {focus_increase} additional Focus. |
| 70 | Ambush | Patient Hunter | Ambush Volley | Reduce cooldown by {cooldown_reduction_s} seconds. | None |
| 70 | Path control | Sheltered Trails | Wilderness Screen | Increase its concealment duration by {duration_bonus_s} seconds. | Cooldown increases by {cooldown_increase_s} seconds. |

