# Paladin specialisation trees — proposed v1

30 December 2026. Draft for creator review, consistent with the reviewed [Warrior prototype](WARRIOR_SPECIALISATION_TREES_V1.md). No implementation, balance values or approval of this class's individual effects implied. Retain the original [ability catalogue](PALADIN_V1.md), ten core abilities, rank gates, resource rules and five active milestones per specialisation. Learn active abilities and ranks from class trainers once eligible; starting ability is granted at creation. Only the selected path is available. Four passive tiers at levels 20, 35, 55 and 70; choose one of two, with choices reconverging and no additional currency or active button. These replace the earlier proposed standalone talent choices for this class if approved. Selection/trainer and respec policy remain open.

Each passive is one rank; no changes to targeting eligibility, cap, stacking, lifecycle, resource-event authority or existing combat restrictions unless separately reviewed. Placeholder values are tuning fields, not literal game UI; show resolved benefit and drawback with learned rank, unlock level, selected/eligible/locked state. Explicit percentage bonuses refer to existing effects, not automatic extra level scaling. Trade-offs should be modest; preserve viable mixed builds and test combinations, cooldowns, costs, resource caps, solo/group roles, persistence and PvP.

## Oathguard — Tank

Personal durability versus protection of allies.

| Level | Active ability milestone |
| ---: | --- |
| 10 | Shield of Vows |
| 25 | Intercession |
| 40 | Consecrated Guard |
| 60 | Vowkeeper |
| 80 | Citadel Oath |

| Level | Branch | Talent | Affected ability | Player-facing benefit | Drawback / limitation |
| ---: | --- | --- | --- | --- | --- |
| 20 | Bulwark | Vowed Steel | Shield of Vows | Generate {threat_bonus_pct}% more threat on a landed strike. | None |
| 20 | Guardian | Gentle Ward | Warding Sign | Absorb {absorb_bonus_pct}% more eligible damage. | None |
| 35 | Bulwark | Measured Shelter | Sacred Shelter | Reduce incoming eligible damage by an additional {mitigation_bonus_pct}% . | Costs {conviction_increase} additional Conviction. |
| 35 | Guardian | Shared Vow | Intercession | Increase its protection of the selected ally by {protection_bonus_pct}%. | None |
| 55 | Bulwark | Consecrated Reserve | Consecrated Guard | Reduce its Mana cost by {mana_reduction}. | None |
| 55 | Guardian | Lasting Sign | Warding Sign | Increase ward duration by {duration_bonus_s} seconds. | None |
| 70 | Bulwark | Iron Vow | Vowkeeper | Increase its mitigation effect by {mitigation_bonus_pct}%. | Cooldown increases by {cooldown_increase_s} seconds. |
| 70 | Guardian | Merciful Intercession | Intercession | Reduce its cooldown by {cooldown_reduction_s} seconds. | None |

## Dawnsworn — Melee damage

Decisive burst versus sustained Conviction efficiency.

| Level | Active ability milestone |
| ---: | --- |
| 10 | Dawn Cleave |
| 25 | Sunbrand |
| 40 | Oathfire |
| 60 | Radiant Advance |
| 80 | Daybreak Verdict |

| Level | Branch | Talent | Affected ability | Player-facing benefit | Drawback / limitation |
| ---: | --- | --- | --- | --- | --- |
| 20 | Dawnblade | Bright Strike | Oathstrike | Generate {conviction_bonus} more Conviction on a landed strike. | None |
| 20 | Oathkeeper | Measured Cleave | Dawn Cleave | Reduce Conviction cost by {conviction_reduction}. | None |
| 35 | Dawnblade | Burning Brand | Sunbrand | Increase damage from eligible follow-up strikes by {damage_bonus_pct}%. | Costs {mana_increase} additional Mana. |
| 35 | Oathkeeper | Long Judgment | Judgment Mark | Extend the mark by {duration_bonus_s} seconds. | None |
| 55 | Dawnblade | Radiant Fury | Oathfire | Increase burst damage by {damage_bonus_pct}%. | Costs {conviction_increase} additional Conviction. |
| 55 | Oathkeeper | Steady Edge | Radiant Edge | Reduce Conviction cost by {conviction_reduction}. | None |
| 70 | Dawnblade | Resolute Advance | Radiant Advance | Increase the enhanced next strike's damage by {damage_bonus_pct}%. | None |
| 70 | Oathkeeper | Dawnstep | Radiant Advance | Extend the movement-speed effect by {duration_bonus_s} seconds. | None |

## Lightwarden — Healer

Efficient recovery versus protective emergency support.

| Level | Active ability milestone |
| ---: | --- |
| 10 | Guiding Light |
| 25 | Mercy's Ward |
| 40 | Circle of Care |
| 60 | Steadfast Mercy |
| 80 | Beacon of Sanctuary |

| Level | Branch | Talent | Affected ability | Player-facing benefit | Drawback / limitation |
| ---: | --- | --- | --- | --- | --- |
| 20 | Mercy | Gentle Radiance | Guiding Light | Reduce Mana cost by {mana_reduction}. | None |
| 20 | Shelter | First Light | Mending Touch | Increase healing by {healing_bonus_pct}%. | None |
| 35 | Mercy | Luminous Touch | Guiding Light | Increase healing by {healing_bonus_pct}%. | Costs {mana_increase} additional Mana. |
| 35 | Shelter | Merciful Barrier | Mercy's Ward | Increase absorb amount by {absorb_bonus_pct}%. | None |
| 55 | Mercy | Communal Grace | Circle of Care | Increase healing per eligible ally by {healing_bonus_pct}%. | Cooldown increases by {cooldown_increase_s} seconds. |
| 55 | Shelter | Reserved Conviction | Mercy's Ward | Reduce Conviction cost by {conviction_reduction}. | None |
| 70 | Mercy | Patient Mercy | Steadfast Mercy | Increase healing per tick by {tick_heal_bonus_pct}%. | None |
| 70 | Shelter | Lasting Mercy | Steadfast Mercy | Extend healing duration by {duration_bonus_s} seconds. | Costs {mana_increase} additional Mana. |

