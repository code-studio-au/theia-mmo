# Shaman specialisation trees — proposed v1

30 December 2026. Draft for creator review, consistent with the reviewed [Warrior prototype](WARRIOR_SPECIALISATION_TREES_V1.md). No implementation, balance values or approval of this class's individual effects implied. Retain the original [ability catalogue](SHAMAN_V1.md), ten core abilities, rank gates, resource rules and five active milestones per specialisation. Learn active abilities and ranks from class trainers once eligible; starting ability is granted at creation. Only the selected path is available. Four passive tiers at levels 20, 35, 55 and 70; choose one of two, with choices reconverging and no additional currency or active button. These replace the earlier proposed standalone talent choices for this class if approved. Selection/trainer and respec policy remain open.

Each passive is one rank; no changes to targeting eligibility, cap, stacking, lifecycle, resource-event authority or existing combat restrictions unless separately reviewed. Placeholder values are tuning fields, not literal game UI; show resolved benefit and drawback with learned rank, unlock level, selected/eligible/locked state. Explicit percentage bonuses refer to existing effects, not automatic extra level scaling. Trade-offs should be modest; preserve viable mixed builds and test combinations, cooldowns, costs, resource caps, solo/group roles, persistence and PvP.

## Stormcaller — Ranged damage

Directed lightning damage versus sustained area pressure and resource efficiency.

| Level | Active ability milestone |
| ---: | --- |
| 10 | Thunder Needle |
| 25 | Rain Circuit |
| 40 | Storm Thread |
| 60 | Chained Tempest |
| 80 | Skylance Rite |

| Level | Branch | Talent | Affected ability | Player-facing benefit | Drawback / limitation |
| ---: | --- | --- | --- | --- | --- |
| 20 | Lightning | Charged Needle | Thunder Needle | Increase damage by {damage_bonus_pct}%. | None |
| 20 | Storm circuit | Efficient Spark | Storm Spark | Reduce Mana cost by {mana_reduction}. | None |
| 35 | Lightning | Rolling Rain | Rain Circuit | Extend area damage duration by {duration_bonus_s} seconds. | Cooldown increases by {cooldown_increase_s} seconds. |
| 35 | Storm circuit | Focused Surge | Surge Ring | Increase damage by {damage_bonus_pct}%. | Costs {mana_increase} additional Mana. |
| 55 | Lightning | Storm Etching | Storm Thread | Extend the mark by {duration_bonus_s} seconds. | None |
| 55 | Storm circuit | Conductive Mark | Storm Thread | Increase bonus follow-up lightning damage by {damage_bonus_pct}%. | None |
| 70 | Lightning | Tempest Surge | Chained Tempest | Increase damage per eligible linked target by {damage_bonus_pct}%. | Costs {resonance_increase} extra Resonance. |
| 70 | Storm circuit | Efficient Tempest | Chained Tempest | Reduce Resonance cost by {resonance_reduction}. | None |

## Stoneward — Melee damage/utility

Matter-enhanced melee pressure versus protective utility.

| Level | Active ability milestone |
| ---: | --- |
| 10 | Stonebreaker |
| 25 | Earthen Guard |
| 40 | Fault Strike |
| 60 | Stone Ring |
| 80 | Mountain's Answer |

| Level | Branch | Talent | Affected ability | Player-facing benefit | Drawback / limitation |
| ---: | --- | --- | --- | --- | --- |
| 20 | Stone strike | Granite Blow | Stonebreaker | Increase damage by {damage_bonus_pct}%. | None |
| 20 | Earthen protection | Grounded Shell | Grounding Sign | Increase its ward strength by {absorb_bonus_pct}%. | None |
| 35 | Stone strike | Focused Tap | Stone Tap | Increase melee damage by {damage_bonus_pct}%. | None |
| 35 | Earthen protection | Earthen Reserve | Earthen Guard | Reduce Resonance cost by {resonance_reduction}. | None |
| 55 | Stone strike | Fault Pressure | Fault Strike | Increase close attack damage by {damage_bonus_pct}%. | None |
| 55 | Earthen protection | Holding Fault | Fault Strike | Extend its existing slow by {duration_bonus_s} seconds. | Cooldown increases by {cooldown_increase_s} seconds. |
| 70 | Stone strike | Solid Stone | Stonebreaker | Reduce cooldown by {cooldown_reduction_s} seconds. | None |
| 70 | Earthen protection | Lasting Ring | Stone Ring | Extend the protective focus by {duration_bonus_s} seconds. | Cooldown increases by {cooldown_increase_s} seconds. |

## Spiritweaver — Healer

Efficient direct restoration versus group wards and sustained focus healing.

| Level | Active ability milestone |
| ---: | --- |
| 10 | Restoring Current |
| 25 | Life Focus |
| 40 | Ancestral Shelter |
| 60 | Mending Cascade |
| 80 | Spirit Confluence |

| Level | Branch | Talent | Affected ability | Player-facing benefit | Drawback / limitation |
| ---: | --- | --- | --- | --- | --- |
| 20 | Life current | Clear Current | Soothing Current | Increase healing by {healing_bonus_pct}%. | None |
| 20 | Spirit shelter | Lasting Echo | Ancestor's Echo | Extend healing duration by {duration_bonus_s} seconds. | None |
| 35 | Life current | Flowing Restoration | Restoring Current | Increase healing by {healing_bonus_pct}%. | Costs {mana_increase} additional Mana. |
| 35 | Spirit shelter | Life Anchor | Life Focus | Increase healing per eligible target by {tick_heal_bonus_pct}%. | None |
| 55 | Life current | Current Mastery | Restoring Current | Reduce cooldown by {cooldown_reduction_s} seconds. | None |
| 55 | Spirit shelter | Sheltering Echo | Ancestral Shelter | Increase ward absorption by {absorb_bonus_pct}%. | Costs {resonance_increase} additional Resonance. |
| 70 | Life current | Mending Torrent | Mending Cascade | Increase healing per eligible ally by {healing_bonus_pct}%. | None |
| 70 | Spirit shelter | Shelter Economy | Ancestral Shelter | Reduce Resonance cost by {resonance_reduction}. | None |

