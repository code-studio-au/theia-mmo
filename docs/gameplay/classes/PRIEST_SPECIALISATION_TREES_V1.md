# Priest specialisation trees — proposed v1

30 December 2026. Draft for creator review, consistent with the reviewed [Warrior prototype](WARRIOR_SPECIALISATION_TREES_V1.md). No implementation, balance values or approval of this class's individual effects implied. Retain the original [ability catalogue](PRIEST_V1.md), ten core abilities, rank gates, resource rules and five active milestones per specialisation. Learn active abilities and ranks from class trainers once eligible; starting ability is granted at creation. Only the selected path is available. Four passive tiers at levels 20, 35, 55 and 70; choose one of two, with choices reconverging and no additional currency or active button. These replace the earlier proposed standalone talent choices for this class if approved. Selection/trainer and respec policy remain open.

Each passive is one rank; no changes to targeting eligibility, cap, stacking, lifecycle, resource-event authority or existing combat restrictions unless separately reviewed. Placeholder values are tuning fields, not literal game UI; show resolved benefit and drawback with learned rank, unlock level, selected/eligible/locked state. Explicit percentage bonuses refer to existing effects, not automatic extra level scaling. Trade-offs should be modest; preserve viable mixed builds and test combinations, cooldowns, costs, resource caps, solo/group roles, persistence and PvP.

## Mender — Direct healer

Efficient focus healing versus emergency and group recovery.

| Level | Active ability milestone |
| ---: | --- |
| 10 | Deep Restoration |
| 25 | Shared Remedy |
| 40 | Measured Recovery |
| 60 | Restoring Rhythm |
| 80 | Life's Refuge |

| Level | Branch | Talent | Affected ability | Player-facing benefit | Drawback / limitation |
| ---: | --- | --- | --- | --- | --- |
| 20 | Restoration | Patient Mend | Gentle Mend | Reduce Mana cost by {mana_reduction}. | None |
| 20 | Triage | Urgent Grace | Urgent Restoration | Increase healing by {healing_bonus_pct}%. | Costs {mana_increase} additional Mana. |
| 35 | Restoration | Deep Well | Deep Restoration | Increase healing by {healing_bonus_pct}%. | Cast time increases by {cast_increase_s} seconds. |
| 35 | Triage | Shared Kindness | Shared Remedy | Increase healing to eligible secondary allies by {secondary_heal_bonus_pct}%. | None |
| 55 | Restoration | Measured Mercy | Measured Recovery | Increase its healing bonus on recently injured targets by {healing_bonus_pct}%. | None |
| 55 | Triage | Gathered Prayer | Hearth Prayer | Reduce Mana cost by {mana_reduction}. | None |
| 70 | Restoration | Renewing Rhythm | Restoring Rhythm | Increase healing per pulse by {tick_heal_bonus_pct}%. | Costs {mana_increase} additional Mana. |
| 70 | Triage | Steady Recovery | Measured Recovery | Reduce cooldown by {cooldown_reduction_s} seconds. | None |

## Sanctuary — Protective healer

Strong single-target wards versus wider sustained protection.

| Level | Active ability milestone |
| ---: | --- |
| 10 | Sheltering Script |
| 25 | Living Aegis |
| 40 | Renewing Shelter |
| 60 | Hallowed Refuge |
| 80 | Sanctuary Unbroken |

| Level | Branch | Talent | Affected ability | Player-facing benefit | Drawback / limitation |
| ---: | --- | --- | --- | --- | --- |
| 20 | Aegis | Shelter Script | Sheltering Script | Increase absorption by {absorb_bonus_pct}%. | Costs {mana_increase} extra Mana. |
| 20 | Refuge | Lasting Script | Protective Script | Extend the ward by {duration_bonus_s} seconds. | None |
| 35 | Aegis | Living Defense | Living Aegis | Increase its bounded absorption by {absorb_bonus_pct}%. | None |
| 35 | Refuge | Renewal Line | Lingering Renewal | Extend healing by {duration_bonus_s} seconds. | None |
| 55 | Aegis | Firm Refuge | Renewing Shelter | Increase the ward's absorption by {absorb_bonus_pct}%. | None |
| 55 | Refuge | Renewing Grace | Renewing Shelter | Increase its follow-up heal by {healing_bonus_pct}%. | None |
| 70 | Aegis | Hallowed Duration | Hallowed Refuge | Extend the protective area by {duration_bonus_s} seconds. | Cooldown increases by {cooldown_increase_s} seconds. |
| 70 | Refuge | Hallowed Reach | Hallowed Refuge | Increase area radius by {radius_bonus_m} metres without raising its target cap. | None |

## Penitent — Ranged damage/control

Sustained damage pressure versus precise control.

| Level | Active ability milestone |
| ---: | --- |
| 10 | Admonishing Ray |
| 25 | Weight of Doubt |
| 40 | Rebuke Thought |
| 60 | Piercing Litany |
| 80 | Final Reproof |

| Level | Branch | Talent | Affected ability | Player-facing benefit | Drawback / limitation |
| ---: | --- | --- | --- | --- | --- |
| 20 | Reproof | Resolute Bolt | Admonishing Ray | Increase damage by {damage_bonus_pct}%. | Costs {mana_increase} additional Mana. |
| 20 | Restraint | Binding Focus | Binding Ray | Reduce Mana cost by {mana_reduction}. | None |
| 35 | Reproof | Lingering Doubt | Weight of Doubt | Extend the effect duration by {duration_bonus_s} seconds. | None |
| 35 | Restraint | Quiet Resolve | Still Mind | Extend the existing interruption-resistance window by {duration_bonus_s} seconds. | None |
| 55 | Reproof | Weight of Judgment | Weight of Doubt | Increase damage per tick by {tick_damage_bonus_pct}%. | None |
| 55 | Restraint | Measured Rebuke | Rebuke Thought | Reduce cooldown by {cooldown_reduction_s} seconds. | None |
| 70 | Reproof | Piercing Conviction | Piercing Litany | Increase bonus damage to an eligible marked target by {damage_bonus_pct}%. | None |
| 70 | Restraint | Controlled Litany | Piercing Litany | Reduce cooldown by {cooldown_reduction_s} seconds. | None |

