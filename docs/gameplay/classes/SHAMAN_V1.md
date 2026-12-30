# Shaman — ability catalogue v1

Status: first-pass recommendation, 30 December 2026; no runtime implementation or numerical tuning claimed. See [class framework](../CLASS_DESIGN_V1.md).

**Role:** Ranged or melee damage / healer

**Resource:** Mana; Resonance earned when alternating successful distinct working categories. Spend Resonance on empowered working/focus, never replaces Mana.

**Equipment:** Medium armour, shields, maces and ritual foci.

**Cultural identity and limitations:** Dwarven stone traditions, Orc clan spirituality, Korrath ancestors and Vorrath storm-facing faith. Flexible but requires setup; spirits are cultural interpretations, not an extra discipline.

Tooltip numbers are rank-resolved placeholders only; display applicable resolved fields and omit non-applicable range/timing/cost. Damage/healing previews are character-side; actual target outcomes vary. Periodic totals are potential rather than guaranteed. Text and stats must share authoritative ability data. Conditional effects must not claim guaranteed application.

## Shared abilities

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 1 | Storm Spark | 1, 12, 28, 48, 68 | Mana-cost energy strike, Resonance category energy | Hurl a spark of energy at your enemy using Mana. Alternate with other successful working categories to build Resonance. | Damage `{damage_preview}`; Mana cost `{mana_cost}`; Resonance gained `{resonance_gain}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Lightning |
| 2 | Stone Tap | 2, 14, 30, 50, 70 | Melee strike, Resonance category matter | Strike in melee with a Matter working. Alternate with Energy or Life workings to build Resonance. | Damage `{damage_preview}`; Resonance gained `{resonance_gain}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 3 | Soothing Current | 3, 16, 32, 52, 72 | Heal selected ally, life category | Heal a selected ally. Alternate this Life working with other categories to build Resonance. | Healing `{healing_preview}`; Mana cost `{mana_cost}`; Resonance gained `{resonance_gain}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 4 | Grounding Sign | 4, 18, 34, 54, 74 | Spend Resonance on protective ward | Spend Resonance to place a protective ward. Use before expected damage. | Absorb `{absorb_amount}`; Resonance cost `{resonance_cost}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 6 | Break Chant | 6 (single) | Interrupt an eligible cast | Interrupt an eligible enemy cast. Use before a dangerous spell completes. | Interrupt lockout `{interrupt_lockout_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 8 | Surge Ring | 8, 24, 40, 60, 78 | Mana-cost bounded area energy damage | Release energy damage in a limited nearby area. Use against clustered enemies. | Damage `{damage_preview}`; Mana cost `{mana_cost}`; Radius `{radius_m}` m; Target/construct/effect cap `{max_targets_or_effects}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Lightning |
| 12 | Ritual Focus | 12 (single) | Place temporary owned focus for subsequent working | Place a temporary ritual focus for a later working. Use where the focus can remain within its intended area. | Duration `{duration_s}` s; Target/construct/effect cap `{max_targets_or_effects}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 16 | Ancestor's Echo | 16, 32, 52, 72 | Mana-cost ally healing over time | Restore an ally's health over time using Mana. Use when the ally will take sustained damage. | Healing per tick `{healing_per_tick}`; Tick interval `{tick_interval_s}` s; Duration `{duration_s}` s; Total potential healing `{total_healing_preview}`; Mana cost `{mana_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 20 | Clear Currents | 20 (single) | Remove eligible harmful effect | Remove an eligible harmful effect. Use when an ally is afflicted. | Target/construct/effect cap `{max_targets_or_effects}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 30 | Convergent Pulse | 30, 48, 68 | Spend Resonance and Mana to amplify current working | Spend Mana and Resonance to empower your current working. Use after building Resonance with alternating workings. | Mana cost `{mana_cost}`; Resonance cost `{resonance_cost}`; Effect magnitude `{effect_magnitude}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |

## Stormcaller — Ranged damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 10 | Thunder Needle | 10, 26, 46, 66 | Energy bolt with Resonance synergy | Strike your enemy with a bolt of energy enhanced by your Resonance setup. Use after building Resonance. | Damage `{damage_preview}`; Effect magnitude `{effect_magnitude}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Lightning |
| 25 | Rain Circuit | 25, 45, 65 | Bounded periodic area damage | Create an area that deals periodic damage to enemies within it. Use where enemies will remain. | Damage per tick `{damage_per_tick}`; Tick interval `{tick_interval_s}` s; Duration `{duration_s}` s; Total potential damage `{total_damage_preview}`; Radius `{radius_m}` m; Target/construct/effect cap `{max_targets_or_effects}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Lightning |
| 40 | Storm Thread | 40, 60, 76 | Mark target for follow-up lightning damage | Mark the target for subsequent lightning damage. Use before your follow-up attacks. | Effect magnitude `{effect_magnitude}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Lightning follow-up bonus; no application damage |
| 60 | Chained Tempest | 60, 76 | Spend Resonance on limited linked targets | Spend Resonance on a linked storm attack hitting a limited number of eligible enemies. Use against clustered enemies. | Damage `{damage_preview}`; Resonance cost `{resonance_cost}`; Target/construct/effect cap `{max_targets_or_effects}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Lightning |
| 80 | Skylance Rite | 80 (single) | Capstone directed storm burst | Release a powerful directed storm attack. Use when you have prepared your strongest working. | Damage `{damage_preview}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Lightning |

## Stoneward — Melee damage/utility

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 10 | Stonebreaker | 10, 26, 46, 66 | Melee strike enhanced by Matter working | Strike in melee with a Matter-enhanced attack. Use when you can reach your enemy. | Damage `{damage_preview}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 25 | Earthen Guard | 25, 45, 65 | Spend Resonance to mitigate damage | Spend Resonance to protect yourself from incoming damage. Use before heavy attacks. | Mitigation `{mitigation_pct}%`; Resonance cost `{resonance_cost}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 40 | Fault Strike | 40, 60, 76 | Close attack with bounded slow | Damage and slow a nearby enemy. Use to control a target in melee range. | Damage `{damage_preview}`; Speed/slow change `{speed_change_pct}%`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 60 | Stone Ring | 60, 76 | Defensive focus protecting nearby allies | Place a defensive focus that protects nearby allies. Use where your group faces incoming damage. | Mitigation `{mitigation_pct}%`; Duration `{duration_s}` s; Radius `{radius_m}` m; Target/construct/effect cap `{max_targets_or_effects}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 80 | Mountain's Answer | 80 (single) | Capstone heavy melee hit and protection window | Deliver a powerful melee attack and gain a short protective window. Use when facing strong enemy pressure. | Damage `{damage_preview}`; Mitigation `{mitigation_pct}%`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |

## Spiritweaver — Healer

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 10 | Restoring Current | 10, 26, 46, 66 | Efficient Life healing | Heal a selected ally efficiently with Life magic. Use for routine recovery. | Healing `{healing_preview}`; Mana cost `{mana_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 25 | Life Focus | 25, 45, 65 | Place temporary focus that heals limited allies | Place a temporary focus that heals a limited number of allies. Use where injured allies can remain nearby. | Healing `{healing_preview}`; Target/construct/effect cap `{max_targets_or_effects}`; Duration `{duration_s}` s; Radius `{radius_m}` m; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 40 | Ancestral Shelter | 40, 60, 76 | Spend Resonance for group protective ward | Spend Resonance to ward nearby allies. Use before group damage. | Absorb `{absorb_amount}`; Resonance cost `{resonance_cost}`; Radius `{radius_m}` m; Target/construct/effect cap `{max_targets_or_effects}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 60 | Mending Cascade | 60, 76 | Healing on limited affected allies | Heal a limited number of affected allies. Use when several group members need recovery. | Healing `{healing_preview}`; Target/construct/effect cap `{max_targets_or_effects}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 80 | Spirit Confluence | 80 (single) | Capstone focused group restoration | Channel a powerful focused group restoration. Use when your group needs substantial recovery. | Healing `{healing_preview}`; Target/construct/effect cap `{max_targets_or_effects}`; Radius `{radius_m}` m; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |

## Proposed talent choices

- 35: choose Flexible Rhythm (alternation window longer) or Stable Focus (focus duration).
- 55: choose Deep Current (heal efficiency) or Surging Elements (selected pathway spender efficiency).

## Validation

One pathway selected at 10; each subsequent tier requires the previous tier. Ten shared plus five chosen active families; higher ranks replace lower ranks in the same slot. Coefficients, costs, durations, cooldowns and rank acquisition method remain open. Verify authoritative resource transactions, level/path gates, rank replacement, explicit targeting, range, LOS, facing, movement, cast interruption, stacking, death/reconnect, respec, solo viability and group role. Resource gains are capped and cannot be farmed from failed actions. Any companion/focus/construct needs ownership, lifecycle cleanup and bounded effects. No implementation or new lore lock is claimed.
