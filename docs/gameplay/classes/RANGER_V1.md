# Ranger — ability catalogue v1

Status: first-pass recommendation, 30 December 2026; no runtime implementation or numerical tuning claimed. See [class framework](../CLASS_DESIGN_V1.md).

**Role:** Ranged damage / companion / control

**Resource:** Focus regenerates over time and through deliberate successful shots; spend on precision, traps and companion commands.

**Equipment:** Medium armour, bows/crossbows, sidearms and field equipment.

**Cultural identity and limitations:** Dwarven trackers, Aelari sentinels, Orc scouts, Vaelari expedition guards and Halfling explorers. Strong range; weaker under melee pressure.

## Shared abilities

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 1 | Measured Shot | 1, 12, 28, 48, 68 | Generates Focus on a landed shot |
| 2 | Piercing Arrow | 2, 14, 30, 50, 70 | Spend Focus for precise ranged damage |
| 3 | Trail Snare | 3 (single) | Place bounded slow trap |
| 4 | Pinning Shaft | 4, 18, 34, 54, 74 | Spend Focus to slow a selected enemy |
| 6 | Field Remedy | 6 (single) | Limited self recovery outside or during combat as allowed |
| 8 | Forked Volley | 8, 24, 40, 60, 78 | Spend Focus on limited secondary targets |
| 12 | Spotter's Mark | 12 (single) | Expose selected hostile to subsequent ranged attacks |
| 16 | Sidearm Cut | 16, 32, 52, 72 | Melee fallback when weapon-equipped |
| 20 | Fleet Step | 20 (single) | Temporary movement speed, no evade |
| 30 | Deep Draw | 30, 48, 68 | Spend Focus for heavy aimed ranged attack |

## Longsight — Ranged damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 10 | Horizon Shot | 10, 26, 46, 66 | Spend Focus on long-range aimed attack |
| 25 | Steady Breath | 25, 45, 65 | Improve next aimed shot after preparation |
| 40 | Needle Volley | 40, 60, 76 | Precision damage against limited targets |
| 60 | Seamfinder | 60, 76 | Exploit mark for additional damage |
| 80 | Farwatch Release | 80 (single) | Long windup capstone shot |

## Beastwarden — Companion damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 10 | Call Companion | 10 (single) | Summon one owned trained companion |
| 25 | Coordinated Fang | 25, 45, 65 | Spend Focus to command companion attack |
| 40 | Field Dressing | 40, 60, 76 | Heal owned companion |
| 60 | Guard Command | 60 (single) | Direct companion to protect its owner |
| 80 | Pack Accord | 80 (single) | Capstone bounded companion/owner attack sequence |

## Trailkeeper — Control/ranged damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 10 | Thornline Trap | 10, 26, 46, 66 | Spend Focus for bounded slowing trap damage |
| 25 | Tripwire Bolt | 25, 45, 65 | Interrupt eligible cast at range |
| 40 | Ambush Volley | 40, 60, 76 | Damage enemies near owned sprung trap |
| 60 | Wilderness Screen | 60, 76 | Protect selected ally with concealment effect |
| 80 | Closing Ring | 80 (single) | Capstone coordinated trap and marked-target shot |

## Proposed talent choices

- 35: Precision (Measured Shot gains more Focus) or Pathfinder (Trail Snare lasts longer).
- 55: choose Marksmanship (mark lasts longer) or Fieldcraft (pathway spender reduced Focus cost).

## Validation

One pathway selected at 10; each subsequent tier requires the previous tier. Ten shared plus five chosen active families; higher ranks replace lower ranks in the same slot. Coefficients, costs, durations, cooldowns and rank acquisition method remain open. Verify authoritative resource transactions, level/path gates, rank replacement, explicit targeting, range, LOS, facing, movement, cast interruption, stacking, death/reconnect, respec, solo viability and group role. Resource gains are capped and cannot be farmed from failed actions. Any companion/focus/construct needs ownership, lifecycle cleanup and bounded effects. No implementation or new lore lock is claimed.
