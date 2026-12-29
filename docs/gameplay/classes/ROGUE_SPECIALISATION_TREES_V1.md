# Rogue specialisation trees — proposed v1

30 December 2026. Draft for creator review, consistent with the reviewed [Warrior prototype](WARRIOR_SPECIALISATION_TREES_V1.md). No implementation, balance values or approval of this class's individual effects implied. Retain the original [ability catalogue](ROGUE_V1.md), ten core abilities, rank gates, resource rules and five active milestones per specialisation. Learn active abilities and ranks from class trainers once eligible; starting ability is granted at creation. Only the selected path is available. Four passive tiers at levels 20, 35, 55 and 70; choose one of two, with choices reconverging and no additional currency or active button. These replace the earlier proposed standalone talent choices for this class if approved. Selection/trainer and respec policy remain open.

Each passive is one rank; no changes to targeting eligibility, cap, stacking, lifecycle, resource-event authority or existing combat restrictions unless separately reviewed. Placeholder values are tuning fields, not literal game UI; show resolved benefit and drawback with learned rank, unlock level, selected/eligible/locked state. Explicit percentage bonuses refer to existing effects, not automatic extra level scaling. Trade-offs should be modest; preserve viable mixed builds and test combinations, cooldowns, costs, resource caps, solo/group roles, persistence and PvP.

## Nightblade — Stealth damage

Potent stealth openings versus mobility and repeatable setup.

| Level | Active ability milestone |
| ---: | --- |
| 10 | Duskwound |
| 25 | Silent Mark |
| 40 | Veiled Passage |
| 60 | Shadowed Edge |
| 80 | Nightfall Strike |

| Level | Branch | Talent | Affected ability | Player-facing benefit | Drawback / limitation |
| ---: | --- | --- | --- | --- | --- |
| 20 | Assassin | Dusk Precision | Duskwound | Increase opening damage by {damage_bonus_pct}%. | Cooldown increases by {cooldown_increase_s} seconds. |
| 20 | Veilwalker | Quick Thinking | Quick Cut | Generate {guile_bonus} more Guile on a landed strike. | None |
| 35 | Assassin | Silent Pressure | Silent Mark | Increase bonus follow-up damage by {damage_bonus_pct}%. | None |
| 35 | Veilwalker | Trailing Mark | Silent Mark | Extend mark duration by {duration_bonus_s} seconds. | None |
| 55 | Assassin | Prepared Needle | Needle Thrust | Increase damage by {damage_bonus_pct}%. | Costs {guile_increase} additional Guile. |
| 55 | Veilwalker | Veiled Recovery | Veiled Passage | Reduce cooldown by {cooldown_reduction_s} seconds; all stealth restrictions remain. | None |
| 70 | Assassin | Shadow Finish | Shadowed Edge | Increase marked-target damage by {damage_bonus_pct}%. | Costs {guile_increase} additional Guile. |
| 70 | Veilwalker | Shadow Economy | Shadowed Edge | Reduce Guile cost by {guile_reduction}. | None |

## Cutthroat — Sustained damage

Sustained wounds versus efficient repeated weapon attacks.

| Level | Active ability milestone |
| ---: | --- |
| 10 | Twin Rake |
| 25 | Open Wound |
| 40 | Crossing Blades |
| 60 | Relentless Cut |
| 80 | Final Cut |

| Level | Branch | Talent | Affected ability | Player-facing benefit | Drawback / limitation |
| ---: | --- | --- | --- | --- | --- |
| 20 | Woundcraft | Deeper Edge | Bleeding Edge | Increase wound damage per tick by {tick_damage_bonus_pct}%. | Costs {guile_increase} additional Guile. |
| 20 | Blade rhythm | Twin Rhythm | Twin Rake | Generate {guile_bonus} more Guile per eligible landed action. | None |
| 35 | Woundcraft | Lasting Wound | Open Wound | Extend wound duration by {duration_bonus_s} seconds without increasing stack cap. | None |
| 35 | Blade rhythm | Raking Edge | Twin Rake | Increase damage by {damage_bonus_pct}%. | None |
| 55 | Woundcraft | Crossing Pressure | Crossing Blades | Increase damage by {damage_bonus_pct}%. | Costs {guile_increase} additional Guile. |
| 55 | Blade rhythm | Crossing Economy | Crossing Blades | Reduce Guile cost by {guile_reduction}. | None |
| 70 | Woundcraft | Relentless Timing | Relentless Cut | Increase damage by {damage_bonus_pct}% while preserving existing wound refresh limits. | None |
| 70 | Blade rhythm | Steady Finish | Finishing Stroke | Reduce Guile cost by {guile_reduction}. | None |

## Saboteur — Control/damage

Trap-assisted damage versus bounded interruption and mobility.

| Level | Active ability milestone |
| ---: | --- |
| 10 | Tripline |
| 25 | Stinging Vial |
| 40 | Unsettle |
| 60 | Shattering Trick |
| 80 | Snarecraft Finale |

| Level | Branch | Talent | Affected ability | Player-facing benefit | Drawback / limitation |
| ---: | --- | --- | --- | --- | --- |
| 20 | Sabotage | Long Trip | Tripline | Extend its slow by {duration_bonus_s} seconds. | None |
| 20 | Control | Quick Tap | Distracting Tap | Reduce cooldown by {cooldown_reduction_s} seconds. | None |
| 35 | Sabotage | Potent Vial | Stinging Vial | Increase damage by {damage_bonus_pct}%. | Costs {guile_increase} additional Guile. |
| 35 | Control | Careful Vial | Stinging Vial | Reduce Guile cost by {guile_reduction}. | None |
| 55 | Sabotage | Hampering Pressure | Hampering Cut | Increase damage by {damage_bonus_pct}%. | None |
| 55 | Control | Measured Unsettle | Unsettle | Reduce cooldown by {cooldown_reduction_s} seconds; existing control immunity remains. | None |
| 70 | Sabotage | Shattering Precision | Shattering Trick | Increase damage on an eligible trapped target by {damage_bonus_pct}%. | Cooldown increases by {cooldown_increase_s} seconds. |
| 70 | Control | Escape Artist | Break Pursuit | Extend the movement-speed effect by {duration_bonus_s} seconds. | None |

