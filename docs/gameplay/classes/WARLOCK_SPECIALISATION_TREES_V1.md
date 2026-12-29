# Warlock specialisation trees — proposed v1

30 December 2026. Draft for creator review, consistent with the reviewed [Warrior prototype](WARRIOR_SPECIALISATION_TREES_V1.md). No implementation, balance values or approval of this class's individual effects implied. Retain the original [ability catalogue](WARLOCK_V1.md), ten core abilities, rank gates, resource rules and five active milestones per specialisation. Learn active abilities and ranks from class trainers once eligible; starting ability is granted at creation. Only the selected path is available. Four passive tiers at levels 20, 35, 55 and 70; choose one of two, with choices reconverging and no additional currency or active button. These replace the earlier proposed standalone talent choices for this class if approved. Selection/trainer and respec policy remain open.

Each passive is one rank; no changes to targeting eligibility, cap, stacking, lifecycle, resource-event authority or existing combat restrictions unless separately reviewed. Placeholder values are tuning fields, not literal game UI; show resolved benefit and drawback with learned rank, unlock level, selected/eligible/locked state. Explicit percentage bonuses refer to existing effects, not automatic extra level scaling. Trade-offs should be modest; preserve viable mixed builds and test combinations, cooldowns, costs, resource caps, solo/group roles, persistence and PvP.

## Binder — Summon damage

Companion attacks versus controlled companion maintenance and personal safety.

| Level | Active ability milestone |
| ---: | --- |
| 10 | Bound Manifestation |
| 25 | Binding Command |
| 40 | Reinforce Bond |
| 60 | Recall Bond |
| 80 | Grand Binding |

| Level | Branch | Talent | Affected ability | Player-facing benefit | Drawback / limitation |
| ---: | --- | --- | --- | --- | --- |
| 20 | Command | Pactcraft | Lingering Brand | Generate {charge_bonus} additional Pact Charges on qualifying events within the existing cap. | None |
| 20 | Bond | Circlecraft | Protective Circle | Increase absorb amount by {absorb_bonus_pct}%. | None |
| 35 | Command | Fierce Binding | Binding Command | Increase commanded attack damage by {damage_bonus_pct}%. | Costs {charge_increase} additional Pact Charges. |
| 35 | Bond | Measured Command | Binding Command | Reduce Pact Charge cost by {charge_reduction}, subject to a positive minimum. | None |
| 55 | Command | Rending Command | Binding Command | Reduce cooldown by {cooldown_reduction_s} seconds. | None |
| 55 | Bond | Steady Bond | Reinforce Bond | Increase companion healing by {healing_bonus_pct}%. | None |
| 70 | Command | Mending Pact | Reinforce Bond | Reduce Mana cost by {mana_reduction}. | None |
| 70 | Bond | Guarded Bargain | Protective Circle | Extend its barrier by {duration_bonus_s} seconds. | Cooldown increases by {cooldown_increase_s} seconds. |

## Hexwright — Attrition damage

Potent curse ticks versus long-lived, resource-efficient attrition.

| Level | Active ability milestone |
| ---: | --- |
| 10 | Wasting Script |
| 25 | Double Inscription |
| 40 | Withering Pattern |
| 60 | Quiet Decay |
| 80 | Final Inscription |

| Level | Branch | Talent | Affected ability | Player-facing benefit | Drawback / limitation |
| ---: | --- | --- | --- | --- | --- |
| 20 | Affliction | Wasting Ink | Wasting Script | Increase damage per tick by {tick_damage_bonus_pct}%. | Costs {mana_increase} additional Mana. |
| 20 | Inscription | Lingering Ink | Lingering Brand | Extend the brand by {duration_bonus_s} seconds while retaining charge caps. | None |
| 35 | Affliction | Double Seal | Double Inscription | Extend its second curse by {duration_bonus_s} seconds. | None |
| 35 | Inscription | Cinder Economy | Cinder Hex | Reduce Mana cost by {mana_reduction}. | None |
| 55 | Affliction | Withering Force | Withering Pattern | Increase curse amplification by {effect_bonus_pct}%. | Costs {charge_increase} additional Pact Charges. |
| 55 | Inscription | Measured Pattern | Withering Pattern | Reduce Pact Charge cost by {charge_reduction}, subject to positive minimum. | None |
| 70 | Affliction | Quiet Spread | Quiet Decay | Extend its propagated curse by {duration_bonus_s} seconds without raising the target cap. | None |
| 70 | Inscription | Refined Wasting | Wasting Script | Reduce Mana cost by {mana_reduction}. | None |

## Ruinweaver — Burst damage

Powerful concentrated bursts versus efficient charges and curse preparation.

| Level | Active ability milestone |
| ---: | --- |
| 10 | Ruin Bolt |
| 25 | Break the Knot |
| 40 | Fractured Seal |
| 60 | Concentrated Ruin |
| 80 | Ruin Ascendant |

| Level | Branch | Talent | Affected ability | Player-facing benefit | Drawback / limitation |
| ---: | --- | --- | --- | --- | --- |
| 20 | Ruin | Ruinous Bolt | Ruin Bolt | Increase damage by {damage_bonus_pct}%. | Costs {mana_increase} additional Mana. |
| 20 | Preparation | Efficient Spark | Pact Spark | Reduce Mana cost by {mana_reduction}. | None |
| 35 | Ruin | Broken Knot | Break the Knot | Increase damage to marked enemies by {damage_bonus_pct}%. | None |
| 35 | Preparation | Measured Brand | Lingering Brand | Increase Pact Charge gain on qualifying events by {charge_bonus}, within the existing cap. | None |
| 55 | Ruin | Fractured Pattern | Fractured Seal | Extend energy vulnerability by {duration_bonus_s} seconds. | Cooldown increases by {cooldown_increase_s} seconds. |
| 55 | Preparation | Seal Craft | Rend the Seal | Increase its curse-consuming burst by {damage_bonus_pct}%. | None |
| 70 | Ruin | Concentrated Fury | Concentrated Ruin | Increase burst damage by {damage_bonus_pct}%. | Costs {charge_increase} additional Pact Charges. |
| 70 | Preparation | Disciplined Ruin | Concentrated Ruin | Reduce Mana cost by {mana_reduction}. | None |

