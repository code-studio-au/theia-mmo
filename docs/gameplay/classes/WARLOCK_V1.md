# Warlock — ability catalogue v1

Status: first-pass recommendation, 30 December 2026; no runtime implementation or numerical tuning claimed. See [class framework](../CLASS_DESIGN_V1.md).

**Role:** Ranged damage / bounded summon

**Resource:** Mana plus Pact Charges from validated curses and maintained bindings. Charges amplify techniques, expire at defined thresholds and never require a kill. No established demon plane or Nhal pact.

**Equipment:** Light armour, staves and binding implements.

**Cultural identity and limitations:** Human unconventional study, Vaelari experimental scholarship and Halfling ingenuity; summoning ontology provisional, vulnerable to disruption and setup loss.

Tooltip numbers are rank-resolved placeholders only; display applicable resolved fields and omit non-applicable range/timing/cost. Damage/healing previews are character-side; actual target outcomes vary. Periodic totals are potential rather than guaranteed. Text and stats must share authoritative ability data. Conditional effects must not claim guaranteed application.

## Shared abilities

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 1 | Cinder Hex | 1, 12, 28, 48, 68 | Mana-cost directed damage, establishes curse | Cast a directed damaging hex and establish your curse. Use it to prepare follow-up curse abilities. | Damage `{damage_preview}`; Mana cost `{mana_cost}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Fire |
| 2 | Lingering Brand | 2, 14, 30, 50, 70 | Damage over time; qualifying ticks can generate capped Pact Charges | Apply lingering damage; qualifying ticks generate capped Pact Charges. Use on targets that will survive several ticks. | Damage per tick `{damage_per_tick}`; Tick interval `{tick_interval_s}` s; Duration `{duration_s}` s; Total potential damage `{total_damage_preview}`; Pact Charges gained `{pact_charges_gain}`; Pact Charges gain cap `{pact_charges_gain_cap}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Shadow |
| 3 | Binding Knot | 3, 16, 32, 52, 72 | Mana-cost slow and short binding | Spend Mana to briefly slow and bind an eligible enemy. Use to restrict its movement. | Mana cost `{mana_cost}`; Speed/slow change `{speed_change_pct}%`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 4 | Pact Spark | 4, 18, 34, 54, 74 | Spend Pact Charge and Mana for direct damage | Spend a Pact Charge and Mana on direct magical damage. Build charges before casting. | Damage `{damage_preview}`; Pact Charges cost `{pact_charges_cost}`; Mana cost `{mana_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Shadow |
| 6 | Unravel | 6 (single) | Remove eligible enemy ward | Remove an eligible enemy ward. Use before attacking a protected target. | Target/construct/effect cap `{max_targets_or_effects}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 8 | Dread Thread | 8, 24, 40, 60, 78 | Apply bounded Mind/Form pressure | Apply a bounded Mind/Form pressure effect. Use to maintain pressure on the selected enemy. | Effect magnitude `{effect_magnitude}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Psychic |
| 12 | Protective Circle | 12 (single) | Mana-cost short personal barrier | Spend Mana to erect a short-lived personal barrier. Use before incoming damage. | Mana cost `{mana_cost}`; Absorb `{absorb_amount}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 16 | Rend the Seal | 16, 32, 52, 72 | Consume own curse for burst | Consume your own curse to release concentrated damage. Establish the curse first. | Damage `{damage_preview}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Shadow |
| 20 | Quiet Bargain | 20 (single) | Channel Mana recovery, interrupted by damage | Channel restoration of Mana in a safe window. Incoming damage can interrupt it. | Mana restored `{mana_restored}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 30 | Seal Rupture | 30, 48, 68 | Spend Pact Charges on damage to marked hostile | Spend Pact Charges to damage your marked enemy. Apply the mark before casting. | Damage `{damage_preview}`; Pact Charges cost `{pact_charges_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Shadow |

## Binder — Summon damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 10 | Bound Manifestation | 10 (single) | Manifest one temporary primary controlled companion | Manifest one temporary controlled companion. Use when you do not already have an active primary manifestation. | Target/construct/effect cap `{max_targets_or_effects}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 25 | Binding Command | 25, 45, 65 | Spend Charge to command companion attack | Spend a Pact Charge to command your companion to strike. Use when the companion can reach the target. | Damage `{damage_preview}`; Pact Charges cost `{pact_charges_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Shadow |
| 40 | Reinforce Bond | 40, 60, 76 | Mana-cost restore companion health | Spend Mana to restore your owned companion's health. Use when the companion is injured. | Healing `{healing_preview}`; Mana cost `{mana_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 60 | Recall Bond | 60 (single) | Dismiss or recover owned manifestation under lifecycle rules | Dismiss or recover your owned manifestation as allowed by companion lifecycle rules. Use to manage your companion. | Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 80 | Grand Binding | 80 (single) | Capstone temporary enhancement of one companion | Temporarily empower your primary manifestation. Use while your companion is present and able to fight. | Effect magnitude `{effect_magnitude}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |

## Hexwright — Attrition damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 10 | Wasting Script | 10, 26, 46, 66 | Mana-cost damage over time | Apply a Mana-cost curse that deals periodic damage. Use on an enemy likely to survive several ticks. | Damage per tick `{damage_per_tick}`; Tick interval `{tick_interval_s}` s; Duration `{duration_s}` s; Total potential damage `{total_damage_preview}`; Mana cost `{mana_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Shadow |
| 25 | Double Inscription | 25, 45, 65 | Apply second compatible capped curse | Apply a second compatible curse within the allowed curse cap. Use after establishing your first curse. | Target/construct/effect cap `{max_targets_or_effects}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Shadow |
| 40 | Withering Pattern | 40, 60, 76 | Spend Charges to amplify maintained own curse | Spend Pact Charges to amplify your own maintained curse. Use while it is still active. | Pact Charges cost `{pact_charges_cost}`; Effect magnitude `{effect_magnitude}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Inherits original periodic effect type |
| 60 | Quiet Decay | 60, 76 | Spread bounded curse to eligible selected threats | Spread a bounded curse effect to eligible selected enemies. Use when you have established the curse to spread. | Target/construct/effect cap `{max_targets_or_effects}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Inherits original periodic effect type |
| 80 | Final Inscription | 80 (single) | Capstone consume or intensify owned curse effects | Concentrate or intensify your own curse effects. Use after establishing the intended effects; exact consumption rule remains to be tuned. | Effect magnitude `{effect_magnitude}`; Damage `{damage_preview}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Shadow + consumed curse type |

## Ruinweaver — Burst damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 10 | Ruin Bolt | 10, 26, 46, 66 | Mana-cost direct damage | Hurl a bolt of damaging magic at your enemy. Use as a direct damage spell. | Damage `{damage_preview}`; Mana cost `{mana_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Arcane |
| 25 | Break the Knot | 25, 45, 65 | Spend Charge on marked hostile damage | Spend a Pact Charge to damage your marked enemy. Apply the mark before casting. | Damage `{damage_preview}`; Pact Charges cost `{pact_charges_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Arcane |
| 40 | Fractured Seal | 40, 60, 76 | Apply limited energy vulnerability | Expose your target to increased energy damage for a limited time. Apply before energy attacks. | Effect magnitude `{effect_magnitude}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 60 | Concentrated Ruin | 60, 76 | Spend multiple Charges and Mana for cast-time burst | Spend Mana and multiple Pact Charges to cast a concentrated burst. Build charges and allow the cast to finish. | Damage `{damage_preview}`; Pact Charges cost `{pact_charges_cost}`; Mana cost `{mana_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Arcane |
| 80 | Ruin Ascendant | 80 (single) | Capstone controlled release of accumulated Charges | Release accumulated Pact Charges in a powerful controlled burst. Build charges before using the finisher. | Damage `{damage_preview}`; Pact Charges cost `{pact_charges_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Arcane |

## Proposed talent choices

- 35: choose Patient Binding (curse maintenance) or Frugal Pacts (charge spender cost).
- 55: choose Resilient Seal (barrier duration) or Refined Manifestation (selected path effect efficiency).

## Validation

One pathway selected at 10; each subsequent tier requires the previous tier. Ten shared plus five chosen active families; higher ranks replace lower ranks in the same slot. Coefficients, costs, durations, cooldowns and rank acquisition method remain open. Verify authoritative resource transactions, level/path gates, rank replacement, explicit targeting, range, LOS, facing, movement, cast interruption, stacking, death/reconnect, respec, solo viability and group role. Resource gains are capped and cannot be farmed from failed actions. Any companion/focus/construct needs ownership, lifecycle cleanup and bounded effects. No implementation or new lore lock is claimed.
