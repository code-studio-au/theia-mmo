# Druid — ability catalogue v1

Status: first-pass recommendation, 30 December 2026; no runtime implementation or numerical tuning claimed. See [class framework](../CLASS_DESIGN_V1.md).

**Role:** Form tank / melee damage / healer

**Resource:** Mana funds learned Life/Form magic. Instinct earned by successful animal-form melee actions and spent on physical form techniques; bounded form-change and mana checks.

**Equipment:** Medium armour, staves and natural foci; form-specific actions require correct form.

**Cultural identity and limitations:** Aelari Life magic, Korrath preservation, Orc wilderness tradition. Forms impose action restrictions; no unlimited shapeshifting or new discipline.

Tooltip numbers are rank-resolved placeholders only; display applicable resolved fields and omit non-applicable range/timing/cost. Damage/healing previews are character-side; actual target outcomes vary. Periodic totals are potential rather than guaranteed. Text and stats must share authoritative ability data. Conditional effects must not claim guaranteed application.

## Shared abilities

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 1 | Root Dart | 1, 12, 28, 48, 68 | Mana-cost hostile nature damage | Cast a nature-aspected projectile at an enemy using Mana. Use as your ranged attack outside animal-form restrictions. | Damage `{damage_preview}`; Mana cost `{mana_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Nature |
| 2 | Leaf Mend | 2, 14, 30, 50, 70 | Mana-cost direct heal | Restore health to an ally with Mana. Select an injured ally before casting. | Healing `{healing_preview}`; Mana cost `{mana_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 3 | Wild Shape | 3 (single) | Assume one bounded base animal form; recast to return | Assume your base animal form to access form abilities; recast to return. Use before form-specific attacks. | Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 4 | Wild Claw | 4, 18, 34, 54, 74 | Form melee attack generates Instinct | Claw your enemy in animal form to generate Instinct on a hit. Enter the required form first. | Damage `{damage_preview}`; Instinct gained `{instinct_gain}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 6 | Vine Hold | 6, 20, 36, 56, 76 | Mana-cost eligible short root | Spend Mana to briefly root an eligible enemy. Use to stop its advance or reposition. | Mana cost `{mana_cost}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 8 | Barkskin Ward | 8, 24, 40, 60, 78 | Mana-cost personal mitigation | Harden your protection with a personal ward. Use before anticipated damage. | Mana cost `{mana_cost}`; Mitigation `{mitigation_pct}%`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 12 | Life Bloom | 12, 28, 48, 68 | Mana-cost healing over time | Apply healing over time to an ally. Use when they face sustained damage. | Healing per tick `{healing_per_tick}`; Tick interval `{tick_interval_s}` s; Duration `{duration_s}` s; Total potential healing `{total_healing_preview}`; Mana cost `{mana_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 16 | Prowl Strike | 16, 32, 52, 72 | Spend Instinct on form melee damage | Spend Instinct on a melee attack in animal form. Enter the required form and build Instinct first. | Damage `{damage_preview}`; Instinct cost `{instinct_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 20 | Cleanse Blight | 20 (single) | Remove eligible harmful effect | Remove an eligible harmful effect from your target. Use when an ally is afflicted. | Target/construct/effect cap `{max_targets_or_effects}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 30 | Wild Renewal | 30, 48, 68 | Mana-cost self recovery | Spend Mana to restore your own health. Use when injured. | Healing `{healing_preview}`; Mana cost `{mana_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |

## Wildheart — Melee form damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 10 | Raking Claw | 10, 26, 46, 66 | Form attack generates Instinct | Strike in animal form to build Instinct. Use as a Wildheart resource builder. | Damage `{damage_preview}`; Instinct gained `{instinct_gain}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 25 | Hunting Mark | 25, 45, 65 | Mark enemy for follow-up claw damage | Mark your enemy to strengthen follow-up claw attacks. Apply before your attack sequence. | Effect magnitude `{effect_magnitude}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 40 | Pounce Cut | 40, 60, 76 | Instinct spender in melee, no automatic movement | Spend Instinct on an animal-form melee strike. Approach and face your enemy manually first. | Damage `{damage_preview}`; Instinct cost `{instinct_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 60 | Feral Rhythm | 60, 76 | Spend Instinct on brief physical cadence increase | Spend Instinct to briefly increase your physical attack cadence. Use while you can remain in melee range. | Instinct cost `{instinct_cost}`; Effect magnitude `{effect_magnitude}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 80 | Wilderness Fury | 80 (single) | Capstone form finisher | Deliver a powerful animal-form finisher. Build your form resource and remain in melee range. | Damage `{damage_preview}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |

## Grovekeeper — Healer

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 10 | Deep Bloom | 10, 26, 46, 66 | Strong healing over time | Apply a strong healing-over-time effect to an ally. Use during sustained injury. | Healing per tick `{healing_per_tick}`; Tick interval `{tick_interval_s}` s; Duration `{duration_s}` s; Total potential healing `{total_healing_preview}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 25 | Seed Ward | 25, 45, 65 | Temporary selected ally absorb | Ward an ally to absorb upcoming damage. Apply before an expected hit. | Absorb `{absorb_amount}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 40 | Grove Pulse | 40, 60, 76 | Limited nearby ally healing | Heal a limited number of nearby allies. Use when several group members are injured. | Healing `{healing_preview}`; Target/construct/effect cap `{max_targets_or_effects}`; Radius `{radius_m}` m; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 60 | Living Canopy | 60, 76 | Channel Mana-cost group healing | Channel Mana to provide group healing. Maintain the channel while your allies need recovery. | Healing per tick `{healing_per_tick}`; Tick interval `{tick_interval_s}` s; Duration `{duration_s}` s; Total potential healing `{total_healing_preview}`; Mana cost `{mana_cost}`; Target/construct/effect cap `{max_targets_or_effects}`; Radius `{radius_m}` m; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 80 | Verdant Refuge | 80 (single) | Capstone bounded restoration area | Create an area of powerful restoration. Use where injured allies can remain within its boundaries. | Healing `{healing_preview}`; Radius `{radius_m}` m; Target/construct/effect cap `{max_targets_or_effects}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |

## Ironhide — Form tank

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 10 | Ironhide Form | 10 (single) | Specialised defensive animal form | Assume a specialised defensive animal form. Use before tanking enemies with Ironhide abilities. | Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 25 | Heavy Paw | 25, 45, 65 | Form strike generates Instinct and threat | Strike in defensive form to generate Instinct and threat. Use to establish control of your target. | Damage `{damage_preview}`; Instinct gained `{instinct_gain}`; Threat `{threat_amount}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 40 | Guarding Growl | 40 (single) | Provokes eligible enemy | Provoke an eligible enemy to attack you. Use in the appropriate defensive form to protect an ally. | Threat `{threat_amount}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 60 | Stonebark | 60, 76 | Spend Instinct on form mitigation | Spend Instinct to strengthen your defensive form against incoming damage. Use before heavy attacks. | Instinct cost `{instinct_cost}`; Mitigation `{mitigation_pct}%`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 80 | Ancient Hide | 80 (single) | Capstone form defensive window | Invoke a powerful defensive-form protection window. Use during dangerous enemy pressure. | Mitigation `{mitigation_pct}%`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |

## Proposed talent choices

- 35: choose Lasting Bloom (Life Bloom duration) or Keen Instinct (Wild Claw gain).
- 55: choose Rooted Resolve (Barkskin Ward) or Form Discipline (pathway ability cost).

## Validation

One pathway selected at 10; each subsequent tier requires the previous tier. Ten shared plus five chosen active families; higher ranks replace lower ranks in the same slot. Coefficients, costs, durations, cooldowns and rank acquisition method remain open. Verify authoritative resource transactions, level/path gates, rank replacement, explicit targeting, range, LOS, facing, movement, cast interruption, stacking, death/reconnect, respec, solo viability and group role. Resource gains are capped and cannot be farmed from failed actions. Any companion/focus/construct needs ownership, lifecycle cleanup and bounded effects. No implementation or new lore lock is claimed.
