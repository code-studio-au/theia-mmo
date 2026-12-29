# Necromancer specialisation trees — proposed v1

30 December 2026. Draft for creator review, consistent with the reviewed [Warrior prototype](WARRIOR_SPECIALISATION_TREES_V1.md). No implementation, balance values or approval of this class's individual effects implied. Retain the original [ability catalogue](NECROMANCER_V1.md), ten core abilities, rank gates, resource rules and five active milestones per specialisation. Learn active abilities and ranks from class trainers once eligible; starting ability is granted at creation. Only the selected path is available. Four passive tiers at levels 20, 35, 55 and 70; choose one of two, with choices reconverging and no additional currency or active button. These replace the earlier proposed standalone talent choices for this class if approved. Selection/trainer and respec policy remain open.

Each passive is one rank; no changes to targeting eligibility, cap, stacking, lifecycle, resource-event authority or existing combat restrictions unless separately reviewed. Placeholder values are tuning fields, not literal game UI; show resolved benefit and drawback with learned rank, unlock level, selected/eligible/locked state. Explicit percentage bonuses refer to existing effects, not automatic extra level scaling. Trade-offs should be modest; preserve viable mixed builds and test combinations, cooldowns, costs, resource caps, solo/group roles, persistence and PvP.

## Bonecaller — Minion damage

Minion command damage versus upkeep and bounded Essence recovery.

| Level | Active ability milestone |
| ---: | --- |
| 10 | Marrow Sentinel |
| 25 | Marrow Command |
| 40 | Mend Frame |
| 60 | Bone Phalanx |
| 80 | Procession of Bone |

| Level | Branch | Talent | Affected ability | Player-facing benefit | Drawback / limitation |
| ---: | --- | --- | --- | --- | --- |
| 20 | Command | Grave Economy | Mortality Mark | Generate {essence_bonus} additional Essence on qualifying resolution within existing caps. | None |
| 20 | Preservation | Ossuary Recall | Reclaim Remains | Recover {essence_bonus} additional Essence within the existing partial-recovery and ownership caps. | None |
| 35 | Command | Marrow Force | Marrow Command | Increase commanded attack damage by {damage_bonus_pct}%. | Costs {essence_increase} additional Essence. |
| 35 | Preservation | Measured Command | Marrow Command | Reduce Essence cost by {essence_reduction}, retaining a positive minimum. | None |
| 55 | Command | Command Timing | Marrow Command | Reduce cooldown by {cooldown_reduction_s} seconds. | None |
| 55 | Preservation | Mending Craft | Mend Frame | Increase repair of the owned construct by {healing_bonus_pct}%. | None |
| 70 | Command | Phalanx Resolve | Bone Phalanx | Extend the constructs' temporary lifetime by {duration_bonus_s} seconds without increasing their cap. | Cooldown increases by {cooldown_increase_s} seconds. |
| 70 | Preservation | Frame Economy | Mend Frame | Reduce Mana cost by {mana_reduction}. | None |

## Plaguewright — Attrition damage

Intense afflictions versus sustained and efficient area pressure.

| Level | Active ability milestone |
| ---: | --- |
| 10 | Rotting Sigil |
| 25 | Ashen Fever |
| 40 | Blight Echo |
| 60 | Decay Ring |
| 80 | Lasting Ruin |

| Level | Branch | Talent | Affected ability | Player-facing benefit | Drawback / limitation |
| ---: | --- | --- | --- | --- | --- |
| 20 | Blight | Potent Rot | Rotting Sigil | Increase damage per tick by {tick_damage_bonus_pct}%. | None |
| 20 | Attrition | Lingering Wither | Wither | Extend damage duration by {duration_bonus_s} seconds. | None |
| 35 | Blight | Fevered Ash | Ashen Fever | Increase damage per tick by {tick_damage_bonus_pct}%. | Costs {mana_increase} additional Mana. |
| 35 | Attrition | Efficient Fever | Ashen Fever | Reduce Mana cost by {mana_reduction}. | None |
| 55 | Blight | Blight Pressure | Blight Echo | Increase intensification of your own eligible affliction by {effect_bonus_pct}%. | Costs {essence_increase} additional Essence. |
| 55 | Attrition | Measured Echo | Blight Echo | Reduce Essence cost by {essence_reduction}, retaining a positive minimum. | None |
| 70 | Blight | Widened Decay | Decay Ring | Expand area radius by {radius_bonus_m} metres without increasing target cap. | None |
| 70 | Attrition | Lasting Decay | Decay Ring | Extend its damage duration by {duration_bonus_s} seconds. | Cooldown increases by {cooldown_increase_s} seconds. |

## Mortuary — Defensive control/damage

Personal wards versus bounded field control.

| Level | Active ability milestone |
| ---: | --- |
| 10 | Ossuary Guard |
| 25 | Grave Bind |
| 40 | Hollow Shell |
| 60 | Pallkeeper |
| 80 | Stillness Rite |

| Level | Branch | Talent | Affected ability | Player-facing benefit | Drawback / limitation |
| ---: | --- | --- | --- | --- | --- |
| 20 | Ossuary | Sturdy Ossuary | Ossuary Guard | Increase absorb amount by {absorb_bonus_pct}%. | Costs {essence_increase} additional Essence. |
| 20 | Pallkeeper | Lingering Pall | Pall of Ash | Extend slowing field duration by {duration_bonus_s} seconds. | None |
| 35 | Ossuary | Guard Economy | Ossuary Guard | Reduce Essence cost by {essence_reduction}, retaining a positive minimum. | None |
| 35 | Pallkeeper | Measured Bind | Grave Bind | Extend eligible slow by {duration_bonus_s} seconds. | Cooldown increases by {cooldown_increase_s} seconds. |
| 55 | Ossuary | Dense Shell | Hollow Shell | Increase its existing protection by {protection_bonus_pct}%. | Cooldown increases by {cooldown_increase_s} seconds; construct sacrifice remains required. |
| 55 | Pallkeeper | Severing Practice | Sever Link | Reduce cooldown by {cooldown_reduction_s} seconds. | None |
| 70 | Ossuary | Grave Shelter | Grave Ward | Increase absorb amount by {absorb_bonus_pct}%. | None |
| 70 | Pallkeeper | Wider Pall | Pallkeeper | Expand field radius by {radius_bonus_m} metres within existing target and control limits. | None |

