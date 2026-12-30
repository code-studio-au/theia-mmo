# Rogue — ability catalogue v1

Status: first-pass recommendation, 30 December 2026; no runtime implementation or numerical tuning claimed. See [class framework](../CLASS_DESIGN_V1.md).

**Role:** Melee damage / control

**Resource:** Guile from precise landed builder attacks; limited regeneration and spenders for finishers or escape. No free Guile from missed attacks or invalid targets.

**Equipment:** Light/medium armour, daggers, swords and sidearms.

**Cultural identity and limitations:** Aelari woodland infiltrators, Vaelari reconnaissance and Halfling explorers. High single-target pressure/control; limited resilience and area damage.

Tooltip numbers are rank-resolved placeholders only; display applicable resolved fields and omit non-applicable range/timing/cost. Damage/healing previews are character-side; actual target outcomes vary. Periodic totals are potential rather than guaranteed. Text and stats must share authoritative ability data. Conditional effects must not claim guaranteed application.

## Shared abilities

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 1 | Quick Cut | 1, 12, 28, 48, 68 | Builds Guile on landed melee strike | Cut your enemy quickly to build Guile on a landed melee attack. Use as a resource builder. | Damage `{damage_preview}`; Guile gained `{guile_gain}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 2 | Conceal | 2 (single) | Enter bounded stealth out of combat | Enter stealth outside combat when eligible. Use before approaching an enemy unnoticed. | Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 3 | Needle Thrust | 3, 16, 32, 52, 72 | Spend Guile on precision attack | Spend Guile on a precise strike. Use when you have built enough Guile. | Damage `{damage_preview}`; Guile cost `{guile_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 4 | Bleeding Edge | 4, 18, 34, 54, 74 | Spend Guile to apply wound | Spend Guile to open a bleeding wound. Use against targets likely to survive several ticks. | Damage per tick `{damage_per_tick}`; Tick interval `{tick_interval_s}` s; Duration `{duration_s}` s; Total potential damage `{total_damage_preview}`; Guile cost `{guile_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 6 | Distracting Tap | 6 (single) | Interrupt eligible cast | Interrupt an eligible enemy cast in melee. Save it for dangerous spells. | Interrupt lockout `{interrupt_lockout_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 8 | Twin Feint | 8, 24, 40, 60, 78 | Build Guile through sequential landed strikes | Strike in sequence to build Guile through successful hits. Use to prepare a finisher. | Damage `{damage_preview}`; Guile gained `{guile_gain}`; Target/construct/effect cap `{max_targets_or_effects}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 12 | Smoke Screen | 12 (single) | Short concealment effect, not invulnerability | Create a short-lived concealment screen. Use to reduce unwanted attention; it does not grant invulnerability. | Duration `{duration_s}` s; Radius `{radius_m}` m; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 16 | Hampering Cut | 16, 32, 52, 72 | Spend Guile on damage and slow | Spend Guile on a damaging strike that slows your enemy. Use to restrict their movement. | Damage `{damage_preview}`; Guile cost `{guile_cost}`; Speed/slow change `{speed_change_pct}%`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 20 | Break Pursuit | 20 (single) | Temporary speed and eligible snare removal | Remove eligible snares and briefly move faster. Use to escape pressure or reposition. | Speed/slow change `{speed_change_pct}%`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 30 | Finishing Stroke | 30, 48, 68 | Guile-consuming single-target finisher | Spend stored Guile on a powerful finishing strike. Use once you have built the resource. | Damage `{damage_preview}`; Guile cost `{guile_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |

## Nightblade — Stealth damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 10 | Duskwound | 10, 26, 46, 66 | Stealth-opening strike | Open combat with a strike from stealth. Conceal yourself before attacking. | Damage `{damage_preview}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 25 | Silent Mark | 25, 45, 65 | Mark enemy for follow-up opener damage | Mark your enemy to strengthen the follow-up opening strike. Apply before the prepared opener. | Effect magnitude `{effect_magnitude}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 40 | Veiled Passage | 40 (single) | Re-enter bounded stealth subject to combat restrictions | Re-enter stealth when the combat rules permit. Use to reset your approach; eligibility still applies. | Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 60 | Shadowed Edge | 60, 76 | Guile finisher enhanced by own mark | Spend Guile to strike a marked enemy. Apply your own mark before using the finisher. | Damage `{damage_preview}`; Guile cost `{guile_cost}`; Effect magnitude `{effect_magnitude}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 80 | Nightfall Strike | 80 (single) | Capstone prepared precision attack | Deliver a prepared precision strike. Use after setting up your opening sequence. | Damage `{damage_preview}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |

## Cutthroat — Sustained damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 10 | Twin Rake | 10, 26, 46, 66 | Dual-weapon Guile builder | Strike with both weapons to build Guile. Equip dual weapons and stay in melee range. | Damage `{damage_preview}`; Guile gained `{guile_gain}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 25 | Open Wound | 25, 45, 65 | Apply stacking-limited physical damage over time | Open a continuing wound with a capped number of stacks. Use against a durable enemy. | Damage per tick `{damage_per_tick}`; Tick interval `{tick_interval_s}` s; Duration `{duration_s}` s; Total potential damage `{total_damage_preview}`; Stack cap `{max_stacks}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 40 | Crossing Blades | 40, 60, 76 | Spend Guile for chained strike | Spend Guile to deliver a chained weapon attack. Use after building Guile. | Damage `{damage_preview}`; Guile cost `{guile_cost}`; Target/construct/effect cap `{max_targets_or_effects}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 60 | Relentless Cut | 60, 76 | Refresh own wound through successful finisher | Refresh your own wound by landing a finisher. Use before the wound expires. | Damage `{damage_preview}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 80 | Final Cut | 80 (single) | Capstone sustained-damage finisher | Release a powerful finishing attack after sustained pressure. Use after establishing your damage sequence. | Damage `{damage_preview}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |

## Saboteur — Control/damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 10 | Tripline | 10, 26, 46, 66 | Place bounded slowing trap | Place a slowing trap in an enemy's path. Use to control an approach. | Speed/slow change `{speed_change_pct}%`; Duration `{duration_s}` s; Radius `{radius_m}` m; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 25 | Stinging Vial | 25, 45, 65 | Spend Guile for direct poison damage and targeted debuff | Spend Guile to deal poison damage to a selected enemy and apply a debilitating effect. Use to set up a follow-up attack. | Damage `{damage_preview}`; Guile cost `{guile_cost}`; Effect magnitude `{effect_magnitude}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Poison |
| 40 | Unsettle | 40 (single) | Eligible brief disorientation | Briefly disorient an eligible enemy. Use to disrupt its actions within control limits. | Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 60 | Shattering Trick | 60, 76 | Damage target affected by own trap | Damage the enemy affected by your own trap. Set the trap before using this follow-up. | Damage `{damage_preview}`; Effect magnitude `{effect_magnitude}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 80 | Snarecraft Finale | 80 (single) | Capstone controlled burst against trapped enemy | Deliver a controlled burst against a trapped enemy. Use after your trap has triggered. | Damage `{damage_preview}`; Target/construct/effect cap `{max_targets_or_effects}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |

## Proposed talent choices

- 35: choose Silent Steps (Conceal utility) or Sharp Timing (Quick Cut Guile).
- 55: choose Opportunist (finisher efficiency) or Field Trickery (control duration within CC limits).

## Validation

One pathway selected at 10; each subsequent tier requires the previous tier. Ten shared plus five chosen active families; higher ranks replace lower ranks in the same slot. Coefficients, costs, durations, cooldowns and rank acquisition method remain open. Verify authoritative resource transactions, level/path gates, rank replacement, explicit targeting, range, LOS, facing, movement, cast interruption, stacking, death/reconnect, respec, solo viability and group role. Resource gains are capped and cannot be farmed from failed actions. Any companion/focus/construct needs ownership, lifecycle cleanup and bounded effects. No implementation or new lore lock is claimed.
