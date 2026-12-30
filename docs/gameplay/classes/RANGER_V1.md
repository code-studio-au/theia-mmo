# Ranger — ability catalogue v1

Status: first-pass recommendation, 30 December 2026; no runtime implementation or numerical tuning claimed. See [class framework](../CLASS_DESIGN_V1.md).

**Role:** Ranged damage / companion / control

**Resource:** Focus regenerates over time and through deliberate successful shots; spend on precision, traps and companion commands.

**Equipment:** Medium armour, bows/crossbows, sidearms and field equipment.

**Cultural identity and limitations:** Dwarven trackers, Aelari sentinels, Orc scouts, Vaelari expedition guards and Halfling explorers. Strong range; weaker under melee pressure.

Tooltip numbers are rank-resolved placeholders only; display applicable resolved fields, omit non-applicable range/timing/cost. Damage/healing previews are character-side, and actual outcomes depend on target. Periodic totals are potential rather than guaranteed. Ability text and stats must share authoritative data.

## Shared abilities

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 1 | Measured Shot | 1, 12, 28, 48, 68 | Generates Focus on a landed shot | Fire a deliberate shot at the selected enemy to build Focus on a hit. Use as your ranged resource builder. | Damage `{damage_preview}`; Focus gained `{focus_gain}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 2 | Piercing Arrow | 2, 14, 30, 50, 70 | Spend Focus for precise ranged damage | Spend Focus on a precisely aimed ranged attack. Use when you have enough Focus and a clear shot. | Damage `{damage_preview}`; Focus cost `{focus_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 3 | Trail Snare | 3 (single) | Place bounded slow trap | Place a trap that slows enemies who trigger it. Use to control an approach or protect your position. | Speed change `{speed_pct}%`; Duration `{duration_s}` s; Radius `{radius_m}` m; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 4 | Pinning Shaft | 4, 18, 34, 54, 74 | Spend Focus to slow a selected enemy | Spend Focus to slow your selected enemy with a ranged shot. Use to keep dangerous melee enemies at a distance. | Damage `{damage_preview}`; Focus cost `{focus_cost}`; Speed change `{speed_pct}%`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 6 | Field Remedy | 6 (single) | Limited self recovery outside or during combat as allowed | Use a field remedy to recover health when the current combat rules allow. Use when injured. | Healing `{healing_preview}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 8 | Forked Volley | 8, 24, 40, 60, 78 | Spend Focus on limited secondary targets | Spend Focus to fire at a target and a limited number of secondary enemies. Use against clustered opponents. | Damage `{damage_preview}`; Focus cost `{focus_cost}`; Target/hit/companion cap `{max_targets_or_hits}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 12 | Spotter's Mark | 12 (single) | Expose selected hostile to subsequent ranged attacks | Mark an enemy to improve your subsequent ranged attacks against it. Apply before a series of shots. | Effect magnitude `{effect_magnitude}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 16 | Sidearm Cut | 16, 32, 52, 72 | Melee fallback when weapon-equipped | Strike a nearby enemy with your equipped sidearm. Use if they close into melee range. | Damage `{damage_preview}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 20 | Fleet Step | 20 (single) | Temporary movement speed, no evade | Increase your movement speed briefly. Use to reposition without granting evasion. | Speed change `{speed_pct}%`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 30 | Deep Draw | 30, 48, 68 | Spend Focus for heavy aimed ranged attack | Spend Focus to draw and release a heavy aimed attack. Use when you can prepare a shot without interruption. | Damage `{damage_preview}`; Focus cost `{focus_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |

## Longsight — Ranged damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 10 | Horizon Shot | 10, 26, 46, 66 | Spend Focus on long-range aimed attack | Spend Focus on an aimed long-distance shot. Use when your selected enemy is within the shot's range and clear line of sight. | Damage `{damage_preview}`; Focus cost `{focus_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 25 | Steady Breath | 25, 45, 65 | Improve next aimed shot after preparation | Steady your breath to improve your next aimed shot. Use before a powerful shot. | Effect magnitude `{effect_magnitude}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 40 | Needle Volley | 40, 60, 76 | Precision damage against limited targets | Fire precision shots at a limited number of targets. Use when enemies are grouped within reach. | Damage `{damage_preview}`; Target/hit/companion cap `{max_targets_or_hits}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 60 | Seamfinder | 60, 76 | Exploit mark for additional damage | Exploit your existing mark to deal additional damage to an enemy. Mark it before shooting. | Damage `{damage_preview}`; Effect magnitude `{effect_magnitude}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 80 | Farwatch Release | 80 (single) | Long windup capstone shot | Prepare a powerful long-windup shot. Use when you have time to aim safely. | Damage `{damage_preview}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |

## Beastwarden — Companion damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 10 | Call Companion | 10 (single) | Summon one owned trained companion | Call one trained companion that you own. Use before entering combat or when your companion can be recalled under the lifecycle rules. | Target/hit/companion cap `{max_targets_or_hits}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 25 | Coordinated Fang | 25, 45, 65 | Spend Focus to command companion attack | Spend Focus to command your companion to strike the selected enemy. Use when your companion can reach it. | Damage `{damage_preview}`; Focus cost `{focus_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 40 | Field Dressing | 40, 60, 76 | Heal owned companion | Treat your owned companion's wounds. Use when it has taken damage. | Healing `{healing_preview}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 60 | Guard Command | 60 (single) | Direct companion to protect its owner | Command your companion to protect you. Use when incoming enemy pressure threatens you. | Duration `{duration_s}` s; Effect magnitude `{effect_magnitude}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 80 | Pack Accord | 80 (single) | Capstone bounded companion/owner attack sequence | Coordinate a bounded sequence of your own and your companion's attacks. Use while your companion is present and able to attack. | Damage `{damage_preview}`; Target/hit/companion cap `{max_targets_or_hits}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |

## Trailkeeper — Control/ranged damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 10 | Thornline Trap | 10, 26, 46, 66 | Spend Focus for bounded slowing trap damage | Spend Focus to place a damaging slowing trap. Use on an enemy approach. | Damage `{damage_preview}`; Focus cost `{focus_cost}`; Speed change `{speed_pct}%`; Duration `{duration_s}` s; Radius `{radius_m}` m; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 25 | Tripwire Bolt | 25, 45, 65 | Interrupt eligible cast at range | Fire an interrupting bolt at an enemy casting an eligible spell. Use before the cast finishes. | Interrupt lockout `{interrupt_lockout_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 40 | Ambush Volley | 40, 60, 76 | Damage enemies near owned sprung trap | Shoot enemies near a trap that you have triggered. Use after your own trap activates. | Damage `{damage_preview}`; Target/hit/companion cap `{max_targets_or_hits}`; Radius `{radius_m}` m; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 60 | Wilderness Screen | 60, 76 | Protect selected ally with concealment effect | Apply a concealment effect to a selected ally. Use when they need brief protection from enemy attention. | Duration `{duration_s}` s; Effect magnitude `{effect_magnitude}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 80 | Closing Ring | 80 (single) | Capstone coordinated trap and marked-target shot | Coordinate a trap and a shot at your marked enemy. Use after establishing the mark and trap setup. | Damage `{damage_preview}`; Target/hit/companion cap `{max_targets_or_hits}`; Radius `{radius_m}` m; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |

## Proposed talent choices

- 35: Precision (Measured Shot gains more Focus) or Pathfinder (Trail Snare lasts longer).
- 55: choose Marksmanship (mark lasts longer) or Fieldcraft (pathway spender reduced Focus cost).

## Validation

One pathway selected at 10; each subsequent tier requires the previous tier. Ten shared plus five chosen active families; higher ranks replace lower ranks in the same slot. Coefficients, costs, durations, cooldowns and rank acquisition method remain open. Verify authoritative resource transactions, level/path gates, rank replacement, explicit targeting, range, LOS, facing, movement, cast interruption, stacking, death/reconnect, respec, solo viability and group role. Resource gains are capped and cannot be farmed from failed actions. Any companion/focus/construct needs ownership, lifecycle cleanup and bounded effects. No implementation or new lore lock is claimed.
