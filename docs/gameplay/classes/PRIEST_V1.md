# Priest — ability catalogue v1

Status: first-pass recommendation, 30 December 2026; no runtime implementation or numerical tuning claimed. See [class framework](../CLASS_DESIGN_V1.md).

**Role:** Healer / ranged damage

**Resource:** Mana from finite personal reserve; economical sustained healing contrasted with costly urgent effects. No automatic divine intervention.

**Equipment:** Light armour, staves, rods, ritual foci.

**Cultural identity and limitations:** Humans, Korrath, Vorrath and Halflings express differing faith and healing traditions; fragile under heavy pressure.

Player tooltip fields are rank-resolved placeholders; no numeric values are approved. Render only applicable resolved fields; omit non-applicable range, timing and resource fields. Damage/healing previews are character-side; actual target outcomes may vary. For periodic effects, total is potential across all ticks, not guaranteed. Tooltip text/stats must reference authoritative ability data.

## Shared abilities

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 1 | Lifeward Bolt | 1, 12, 28, 48, 68 | Mana-cost ranged energy damage | Channel energy at an enemy to deal ranged magical damage. Use when you have a clear shot. | Damage `{damage_preview}`; Mana cost `{mana_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Radiant |
| 2 | Gentle Mend | 2, 14, 30, 50, 70 | Efficient Mana-cost selected ally heal | Restore health to a selected ally with an efficient spell. Use for routine healing. | Healing `{healing_preview}`; Mana cost `{mana_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 3 | Urgent Restoration | 3, 16, 32, 52, 72 | Faster costly heal | Cast a faster, more costly healing spell. Use when an ally needs immediate recovery. | Healing `{healing_preview}`; Mana cost `{mana_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 4 | Protective Script | 4, 18, 34, 54, 74 | Mana-cost absorb on ally | Place a protective ward on an ally to absorb incoming damage. Use before an expected hit. | Absorb `{absorb_amount}`; Mana cost `{mana_cost}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 6 | Cleanse Affliction | 6 (single) | Remove eligible detrimental effect | Remove an eligible harmful effect from an ally. Use when they are suffering from a removable affliction. | Target/effect cap `{max_targets_or_effects}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 8 | Lingering Renewal | 8, 24, 40, 60, 78 | Apply healing over time | Apply a healing effect that restores health periodically. Use on allies facing sustained damage. | Healing per tick `{healing_per_tick}`; Tick interval `{tick_interval_s}` s; Duration `{duration_s}` s; Total potential healing `{total_healing_preview}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 12 | Still Mind | 12 (single) | Bounded interruption resistance during next cast | Steady your mind against eligible interruption during your next cast. Use before casting under pressure. | Duration `{duration_s}` s; Effect magnitude `{effect_magnitude}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 16 | Binding Ray | 16, 32, 52, 72 | Mana-cost sustained hostile damage | Channel a damaging ray at your enemy. Maintain the cast for its sustained effect. | Damage per tick `{damage_per_tick}`; Tick interval `{tick_interval_s}` s; Duration `{duration_s}` s; Total potential damage `{total_damage_preview}`; Mana cost `{mana_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Radiant |
| 20 | Repose | 20 (single) | Brief Mana recovery channel, interrupted by damage | Channel restoration of your own Mana. Use during a safe window because damage interrupts it. | Mana restored `{mana_restored}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 30 | Hearth Prayer | 30, 48, 68 | Limited nearby group heal | Heal nearby injured allies. Use when more than one group member needs recovery. | Healing `{healing_preview}`; Target/effect cap `{max_targets_or_effects}`; Radius `{radius_m}` m; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |

## Mender — Direct healer

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 10 | Deep Restoration | 10, 26, 46, 66 | Large cast-time heal | Cast a powerful direct heal on an injured ally. Allow time for its cast to finish. | Healing `{healing_preview}`; Mana cost `{mana_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 25 | Shared Remedy | 25, 45, 65 | Heal selected ally and limited nearby allies | Heal your selected ally and a limited number of nearby allies. Use when their injuries overlap. | Healing `{healing_preview}`; Target/effect cap `{max_targets_or_effects}`; Radius `{radius_m}` m; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 40 | Measured Recovery | 40, 60, 76 | Efficient heal amplified on recently injured target | Restore health efficiently to an ally who has recently been injured. Use soon after incoming damage. | Healing `{healing_preview}`; Effect magnitude `{effect_magnitude}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 60 | Restoring Rhythm | 60, 76 | Repeated Mana-cost healing pulses | Release repeated healing pulses by spending Mana. Use during sustained group injury. | Healing per tick `{healing_per_tick}`; Tick interval `{tick_interval_s}` s; Duration `{duration_s}` s; Total potential healing `{total_healing_preview}`; Mana cost `{mana_cost}`; Target/effect cap `{max_targets_or_effects}`; Radius `{radius_m}` m; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 80 | Life's Refuge | 80 (single) | Capstone urgent group recovery, not resurrection | Provide urgent recovery to injured group members. Use when several allies need help at once; does not resurrect. | Healing `{healing_preview}`; Target/effect cap `{max_targets_or_effects}`; Radius `{radius_m}` m; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |

## Sanctuary — Protective healer

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 10 | Sheltering Script | 10, 26, 46, 66 | Stronger absorb ward | Place a stronger protective ward on an ally. Use before a dangerous attack. | Absorb `{absorb_amount}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 25 | Living Aegis | 25, 45, 65 | Ward absorbs bounded incoming damage while channel maintained | Channel a ward that absorbs incoming damage. Maintain the channel while its target faces pressure. | Absorb `{absorb_amount}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 40 | Renewing Shelter | 40, 60, 76 | Ward followed by heal | Place a temporary ward on an ally that is followed by healing. Use before expected damage. | Absorb `{absorb_amount}`; Healing `{healing_preview}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 60 | Hallowed Refuge | 60, 76 | Place short-lived protective area | Create a temporary protective area. Use where nearby allies need protection. | Mitigation `{mitigation_pct}%`; Duration `{duration_s}` s; Radius `{radius_m}` m; Target/effect cap `{max_targets_or_effects}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 80 | Sanctuary Unbroken | 80 (single) | Capstone bounded group absorb and recovery | Protect and restore nearby allies with a major sanctuary effect. Use during dangerous group pressure. | Absorb `{absorb_amount}`; Healing `{healing_preview}`; Target/effect cap `{max_targets_or_effects}`; Radius `{radius_m}` m; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |

## Penitent — Ranged damage/control

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 10 | Admonishing Ray | 10, 26, 46, 66 | Mana-cost direct hostile damage | Direct a damaging magical ray at your enemy. Use when you can safely cast at range. | Damage `{damage_preview}`; Mana cost `{mana_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Radiant |
| 25 | Weight of Doubt | 25, 45, 65 | Apply bounded Mind/Form damage over time | Burden your target with a lingering Mind/Form effect that deals periodic damage. Use against enemies that will survive several ticks. | Damage per tick `{damage_per_tick}`; Tick interval `{tick_interval_s}` s; Duration `{duration_s}` s; Total potential damage `{total_damage_preview}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Psychic |
| 40 | Rebuke Thought | 40, 60, 76 | Interrupt an eligible cast | Interrupt an eligible enemy spell. Save it for dangerous casts. | Interrupt lockout `{interrupt_lockout_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 60 | Piercing Litany | 60, 76 | Damage marked enemy with bonus for maintained effect | Strike a marked enemy for additional damage while your effect is maintained. Apply the relevant mark first. | Damage `{damage_preview}`; Effect magnitude `{effect_magnitude}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Radiant |
| 80 | Final Reproof | 80 (single) | Capstone damage pulse consuming own mark | Consume your own mark to release a damaging pulse. Use after establishing the mark. | Damage `{damage_preview}`; Radius `{radius_m}` m; Target/effect cap `{max_targets_or_effects}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Radiant |

## Proposed talent choices

- 35: choose Careful Study (Gentle Mend efficiency) or Quick Counsel (Urgent Restoration shorter cast).
- 55: choose Lasting Script (ward duration) or Sustained Prayer (channel efficiency).

## Validation

One pathway selected at 10; each subsequent tier requires the previous tier. Ten shared plus five chosen active families; higher ranks replace lower ranks in the same slot. Coefficients, costs, durations, cooldowns and rank acquisition method remain open. Verify authoritative resource transactions, level/path gates, rank replacement, explicit targeting, range, LOS, facing, movement, cast interruption, stacking, death/reconnect, respec, solo viability and group role. Resource gains are capped and cannot be farmed from failed actions. Any companion/focus/construct needs ownership, lifecycle cleanup and bounded effects. No implementation or new lore lock is claimed.
