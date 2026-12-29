# Warlock — ability catalogue v1

Status: first-pass recommendation, 30 December 2026; no runtime implementation or numerical tuning claimed. See [class framework](../CLASS_DESIGN_V1.md).

**Role:** Ranged damage / bounded summon

**Resource:** Mana plus Pact Charges from validated curses and maintained bindings. Charges amplify techniques, expire at defined thresholds and never require a kill. No established demon plane or Nhal pact.

**Equipment:** Light armour, staves and binding implements.

**Cultural identity and limitations:** Human unconventional study, Vaelari experimental scholarship and Halfling ingenuity; summoning ontology provisional, vulnerable to disruption and setup loss.

## Shared abilities

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 1 | Cinder Hex | 1, 12, 28, 48, 68 | Mana-cost directed damage, establishes curse |
| 2 | Lingering Brand | 2, 14, 30, 50, 70 | Damage over time; qualifying ticks can generate capped Pact Charges |
| 3 | Binding Knot | 3, 16, 32, 52, 72 | Mana-cost slow and short binding |
| 4 | Pact Spark | 4, 18, 34, 54, 74 | Spend Pact Charge and Mana for direct damage |
| 6 | Unravel | 6 (single) | Remove eligible enemy ward |
| 8 | Dread Thread | 8, 24, 40, 60, 78 | Apply bounded Mind/Form pressure |
| 12 | Protective Circle | 12 (single) | Mana-cost short personal barrier |
| 16 | Rend the Seal | 16, 32, 52, 72 | Consume own curse for burst |
| 20 | Quiet Bargain | 20 (single) | Channel Mana recovery, interrupted by damage |
| 30 | Seal Rupture | 30, 48, 68 | Spend Pact Charges on damage to marked hostile |

## Binder — Summon damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 10 | Bound Manifestation | 10 (single) | Manifest one temporary primary controlled companion |
| 25 | Binding Command | 25, 45, 65 | Spend Charge to command companion attack |
| 40 | Reinforce Bond | 40, 60, 76 | Mana-cost restore companion health |
| 60 | Recall Bond | 60 (single) | Dismiss or recover owned manifestation under lifecycle rules |
| 80 | Grand Binding | 80 (single) | Capstone temporary enhancement of one companion |

## Hexwright — Attrition damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 10 | Wasting Script | 10, 26, 46, 66 | Mana-cost damage over time |
| 25 | Double Inscription | 25, 45, 65 | Apply second compatible capped curse |
| 40 | Withering Pattern | 40, 60, 76 | Spend Charges to amplify maintained own curse |
| 60 | Quiet Decay | 60, 76 | Spread bounded curse to eligible selected threats |
| 80 | Final Inscription | 80 (single) | Capstone consume or intensify owned curse effects |

## Ruinweaver — Burst damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 10 | Ruin Bolt | 10, 26, 46, 66 | Mana-cost direct damage |
| 25 | Break the Knot | 25, 45, 65 | Spend Charge on marked hostile damage |
| 40 | Fractured Seal | 40, 60, 76 | Apply limited energy vulnerability |
| 60 | Concentrated Ruin | 60, 76 | Spend multiple Charges and Mana for cast-time burst |
| 80 | Ruin Ascendant | 80 (single) | Capstone controlled release of accumulated Charges |

## Proposed talent choices

- 35: choose Patient Binding (curse maintenance) or Frugal Pacts (charge spender cost).
- 55: choose Resilient Seal (barrier duration) or Refined Manifestation (selected path effect efficiency).

## Validation

One pathway selected at 10; each subsequent tier requires the previous tier. Ten shared plus five chosen active families; higher ranks replace lower ranks in the same slot. Coefficients, costs, durations, cooldowns and rank acquisition method remain open. Verify authoritative resource transactions, level/path gates, rank replacement, explicit targeting, range, LOS, facing, movement, cast interruption, stacking, death/reconnect, respec, solo viability and group role. Resource gains are capped and cannot be farmed from failed actions. Any companion/focus/construct needs ownership, lifecycle cleanup and bounded effects. No implementation or new lore lock is claimed.
