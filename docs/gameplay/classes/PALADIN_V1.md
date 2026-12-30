# Paladin — ability catalogue v1

Status: first-pass recommendation, 30 December 2026; no runtime implementation or numerical tuning claimed. See [class framework](../CLASS_DESIGN_V1.md).

**Role:** Tank / melee damage / healer

**Resource:** Mana for learned wards and Life workings. Conviction from validated weapon strikes, meaningful protection and effective healing; spend on empowered abilities. No direct divine intervention.

**Equipment:** Heavy armour, one- and two-handed melee weapons, shields and ritual foci.

**Cultural identity and limitations:** Human knightly orders, Dwarven hold defenders, Korrath protective traditions and Vorrath sacred guardians. Strong sustained protection, limited mobility and burst without setup.

Player tooltip fields are rank-resolved placeholders; no numerical values are approved. Render only applicable resolved fields (omit range for self-only effects and omit unavailable/not-applicable timing and resource fields). Damage/healing previews are character-side; target outcomes may vary. Effect values and eligibility remain provisional; text and stats should reference authoritative ability data. For periodic effects, total is potential output across all ticks, not guaranteed output.

## Shared abilities

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 1 | Oathstrike | 1, 12, 28, 48, 68 | Weapon strike builds Conviction | Strike your target to build Conviction for empowered abilities. | Damage `{damage_preview}`; Conviction gained `{conviction_gain}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 2 | Mending Touch | 2, 14, 30, 50, 70 | Mana-cost direct heal to selected ally | Mend the wounds of a selected ally with Mana. Use when they need direct healing. | Healing `{healing_preview}`; Mana cost `{mana_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 3 | Warding Sign | 3, 16, 32, 52, 72 | Mana-cost absorb ward | Place a ward on an ally to absorb incoming damage. Apply it before a heavy hit. | Absorb `{absorb_amount}`; Mana cost `{mana_cost}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 4 | Radiant Edge | 4, 18, 34, 54, 74 | Spend Conviction on empowered melee damage | Spend Conviction to infuse your melee strike with radiant energy. Use after building Conviction. | Damage `{damage_preview}`; Conviction cost `{conviction_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | 60% physical / 40% radiant (candidate split) |
| 6 | Call to Duty | 6 (single) | Provokes eligible enemy with bounded threat | Provoke an eligible enemy to draw it away from an ally. | Threat `{threat_amount}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 8 | Sanctifying Pulse | 8, 24, 40, 60, 78 | Mana-cost limited nearby healing | Release healing energy around you. Use when several nearby allies are injured. | Healing `{healing_preview}`; Mana cost `{mana_cost}`; Target/effect cap `{max_targets_or_effects}`; Radius `{radius_m}` m; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 12 | Seal of Resolve | 12 (single) | Brief resistance to eligible control | Briefly resist eligible control effects. Use in anticipation of a disabling effect. | Duration `{duration_s}` s; Effect magnitude `{effect_magnitude}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 16 | Judgment Mark | 16, 32, 52, 72 | Mark a hostile for subsequent oathstrike damage | Mark your enemy so subsequent Oathstrikes deal increased damage. Apply before attacking. | Effect magnitude `{effect_magnitude}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 20 | Purifying Hand | 20 (single) | Remove eligible harmful effect with Mana | Channel Mana to remove an eligible harmful effect from your target. Use when an ally is afflicted. | Mana cost `{mana_cost}`; Target/effect cap `{max_targets_or_effects}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 30 | Sacred Shelter | 30, 48, 68 | Spend Conviction to reduce incoming damage | Spend Conviction to reduce incoming damage. Use before powerful enemy strikes. | Conviction cost `{conviction_cost}`; Mitigation `{mitigation_pct}%`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |

## Oathguard — Tank

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 10 | Shield of Vows | 10, 26, 46, 66 | Shield strike builds Conviction and threat | Strike with your shield to generate Conviction and threat. Equip a shield and use to establish enemy attention. | Damage `{damage_preview}`; Conviction gained `{conviction_gain}`; Threat `{threat_amount}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 25 | Intercession | 25, 45, 65 | Guard selected nearby ally | Guard a nearby selected ally to reduce incoming pressure. Use when they are vulnerable. | Mitigation `{mitigation_pct}%`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 40 | Consecrated Guard | 40, 60, 76 | Mana-cost persistent bounded ward on self | Place a ward on yourself using Mana. Use before sustained incoming damage. | Absorb `{absorb_amount}`; Mana cost `{mana_cost}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 60 | Vowkeeper | 60, 76 | Spend Conviction for increased mitigation and threat | Spend Conviction to strengthen your defence and threat. Use while tanking an enemy group or boss. | Conviction cost `{conviction_cost}`; Mitigation `{mitigation_pct}%`; Threat `{threat_amount}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 80 | Citadel Oath | 80 (single) | Capstone group protection with shield and Mana | Raise your shield and invoke a protective group oath using Mana. Use when nearby allies face heavy damage. | Mana cost `{mana_cost}`; Mitigation `{mitigation_pct}%`; Duration `{duration_s}` s; Target/effect cap `{max_targets_or_effects}`; Radius `{radius_m}` m; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |

## Dawnsworn — Melee damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 10 | Dawn Cleave | 10, 26, 46, 66 | Two-handed strike spends Conviction | Spend Conviction to swing a two-handed weapon at your enemy. Use after building Conviction. | Damage `{damage_preview}`; Conviction cost `{conviction_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 25 | Sunbrand | 25, 45, 65 | Mana-cost mark that rewards follow-up melee hits | Brand your enemy with Mana so follow-up melee attacks are stronger. Apply before a melee sequence. | Mana cost `{mana_cost}`; Effect magnitude `{effect_magnitude}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 40 | Oathfire | 40, 60, 76 | Spend Conviction on close-range energy burst | Spend Conviction on a close-range burst of energy. Use when nearby enemies are in range. | Damage `{damage_preview}`; Conviction cost `{conviction_cost}`; Radius `{radius_m}` m; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Radiant |
| 60 | Radiant Advance | 60, 76 | Brief speed increase and enhanced next strike | Briefly increase movement speed and empower your next strike. Use to reposition and then attack. | Speed change `{speed_pct}%`; Effect magnitude `{effect_magnitude}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 80 | Daybreak Verdict | 80 (single) | Major Conviction finisher against marked enemy | Spend Conviction to deliver a powerful finishing blow to your marked enemy. Mark it first. | Damage `{damage_preview}`; Conviction cost `{conviction_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |

## Lightwarden — Healer

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 10 | Guiding Light | 10, 26, 46, 66 | Efficient Mana-cost ally heal | Heal a selected ally efficiently using Mana. Use for routine sustained healing. | Healing `{healing_preview}`; Mana cost `{mana_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 25 | Mercy's Ward | 25, 45, 65 | Convert Conviction to protective absorb | Spend Conviction to place an absorb ward on an ally. Use before anticipated damage. | Absorb `{absorb_amount}`; Conviction cost `{conviction_cost}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 40 | Circle of Care | 40, 60, 76 | Heal a limited number of nearby allies | Heal a limited number of nearby allies. Use when your group is clustered and injured. | Healing `{healing_preview}`; Radius `{radius_m}` m; Target/effect cap `{max_targets_or_effects}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 60 | Steadfast Mercy | 60, 76 | Mana-cost sustained healing on selected ally | Spend Mana to provide sustained healing to a selected ally. Use while their injuries will continue to need attention. | Healing per tick `{healing_per_tick}`; Tick interval `{tick_interval_s}` s; Duration `{duration_s}` s; Total potential healing `{total_healing_preview}`; Mana cost `{mana_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 80 | Beacon of Sanctuary | 80 (single) | Capstone bounded healing and damage prevention | Create a protective healing sanctuary for nearby allies. Use when the group needs both recovery and damage prevention. | Healing `{healing_preview}`; Mitigation `{mitigation_pct}%`; Duration `{duration_s}` s; Target/effect cap `{max_targets_or_effects}`; Radius `{radius_m}` m; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |

## Proposed talent choices

- 35: choose Lasting Vows (Warding Sign lasts longer) or Merciful Strikes (Oathstrike builds more Conviction).
- 55: choose Shared Resolve (Shelter benefits one nearby ally) or Disciplined Oath (pathway spender costs less Conviction).

## Validation

One pathway selected at 10; subsequent tiers require the previous tier. Ten shared plus five selected active families; higher ranks replace lower ranks in the same slot. Coefficients, costs, durations, cooldowns and rank acquisition method remain open. Verify authoritative resource transactions, level/path gates, rank replacement, targets, range, line of sight, facing, cast interruption, effects, death/reconnect, respec, solo and group performance. No free resource from invalid actions or overhealing. No implementation or lore lock claimed.
