# Mage — ability catalogue v1

Status: first-pass recommendation, 30 December 2026; no runtime implementation or numerical tuning claimed. See [class framework](../CLASS_DESIGN_V1.md).

**Role:** Ranged magical damage / control

**Resource:** Mana exclusively. Planned spell sequences create short-lived patterns as modifiers rather than additional reserves.

**Equipment:** Light armour, staves and magical foci.

**Cultural identity and limitations:** Human academies, Aelari wards and Vaelari research, Halfling ingenuity. Fragile and vulnerable to interruption; magical disciplines are learned, finite and shared.

Tooltip numbers are rank-resolved placeholders only; display applicable resolved fields, omit non-applicable range/timing/cost. Damage/healing previews are character-side, and actual target outcomes vary. Periodic totals are potential rather than guaranteed. Text and stats must share authoritative ability data.

## Shared abilities

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 1 | Arc Spark | 1, 12, 28, 48, 68 | Basic Mana-cost directed energy bolt | Cast a directed bolt of magical energy at a selected enemy. Use as your basic ranged attack. | Damage `{damage_preview}`; Mana cost `{mana_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s | Arcane |
| 2 | Kindle | 2, 14, 30, 50, 70 | Apply energy damage over time | Ignite your enemy with a lingering energy effect. Use against targets likely to survive several ticks. | Damage per tick `{damage_per_tick}`; Tick interval `{tick_interval_s}` s; Duration `{duration_s}` s; Total potential damage `{total_damage_preview}`; Mana cost `{mana_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s | Fire |
| 3 | Rime Thread | 3, 16, 32, 52, 72 | Mana-cost damage and brief slow | Damage your enemy and briefly slow their movement. Use to maintain distance from melee threats. | Damage `{damage_preview}`; Mana cost `{mana_cost}`; Slow `{slow_pct}%`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s | Frost |
| 4 | Pattern Shield | 4, 18, 34, 54, 74 | Mana-cost personal absorb | Shape a protective shield around yourself. Use before incoming damage. | Absorb `{absorb_amount}`; Mana cost `{mana_cost}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s | — |
| 6 | Disrupt Pattern | 6 (single) | Interrupt eligible cast | Disrupt an eligible enemy cast. Use before a dangerous spell completes. | Interrupt lockout `{interrupt_lockout_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Mana cost `{mana_cost}` (if applicable) | — |
| 8 | Conflux Bolt | 8, 24, 40, 60, 78 | Cast-time direct magical damage | Cast a concentrated bolt of magical energy at your target. Allow its cast to finish. | Damage `{damage_preview}`; Mana cost `{mana_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s | Arcane |
| 12 | Unbind | 12 (single) | Remove eligible hostile ward | Unbind an eligible magical ward from an enemy. Use before attacking the protected target. | Target/effect cap `{max_targets_or_effects}`; Mana cost `{mana_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s | — |
| 16 | Prism Burst | 16, 32, 52, 72 | Bounded nearby magical damage | Release a burst of magical damage against a limited number of nearby enemies. Use when enemies are clustered. | Damage `{damage_preview}`; Mana cost `{mana_cost}`; Radius `{radius_m}` m; Target/effect cap `{max_targets_or_effects}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s | Arcane |
| 20 | Quiet Study | 20 (single) | Channel Mana recovery; vulnerable to interruption | Channel Mana recovery in a safe place. Incoming damage may interrupt the channel. | Mana restored `{mana_restored}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Mana cost `{mana_cost}` (if applicable) | — |
| 30 | Folded Ward | 30, 48, 68 | Strengthen protection on selected ally | Strengthen protection on a selected ally. Use before incoming pressure. | Effect magnitude `{effect_magnitude}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Mana cost `{mana_cost}` (if applicable) | — |

## Emberwright — Energy damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 10 | Cinder Lance | 10, 26, 46, 66 | Mana-cost strong fire-aspected bolt | Cast a strong fire-aspected energy bolt. Use against a priority target. | Damage `{damage_preview}`; Mana cost `{mana_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s | Fire |
| 25 | Heatwake | 25, 45, 65 | Apply short area energy damage | Create a short-lived area of damaging energy. Use against enemies within the affected area. | Damage `{damage_preview}`; Duration `{duration_s}` s; Radius `{radius_m}` m; Target/effect cap `{max_targets_or_effects}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Mana cost `{mana_cost}` (if applicable) | Fire |
| 40 | Burning Lattice | 40, 60, 76 | Consume own Kindle to concentrate damage | Consume your own Kindle effect to concentrate its damage. Apply Kindle first. | Damage `{damage_preview}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Mana cost `{mana_cost}` (if applicable) | Fire |
| 60 | Furnace Pulse | 60, 76 | Limited nearby burst | Release a burst of energy against nearby enemies. Use when several targets are within range. | Damage `{damage_preview}`; Radius `{radius_m}` m; Target/effect cap `{max_targets_or_effects}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Mana cost `{mana_cost}` (if applicable) | Fire |
| 80 | Crown of Embers | 80 (single) | Capstone burst with a preparation requirement | Prepare and release a powerful burst of energy. Complete the required preparation before using it. | Damage `{damage_preview}`; Effect magnitude `{effect_magnitude}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Mana cost `{mana_cost}` (if applicable) | Fire |

## Frostbinder — Control/damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 10 | Rime Lance | 10, 26, 46, 66 | Damage slowed target | Strike a slowed enemy with a concentrated frost-aspected attack. Slow the target first for the intended effect. | Damage `{damage_preview}`; Effect magnitude `{effect_magnitude}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Mana cost `{mana_cost}` (if applicable) | Frost |
| 25 | Shiver Field | 25, 45, 65 | Bounded slowing area | Create a slowing field. Use to restrict enemies approaching your position. | Slow `{slow_pct}%`; Duration `{duration_s}` s; Radius `{radius_m}` m; Target/effect cap `{max_targets_or_effects}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Mana cost `{mana_cost}` (if applicable) | — |
| 40 | Frost Lattice | 40, 60, 76 | Eligible short root and damage | Root an eligible enemy briefly and deal damage. Use when you need to stop their advance. | Damage `{damage_preview}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Mana cost `{mana_cost}` (if applicable) | Frost |
| 60 | Glacial Ward | 60, 76 | Enhanced personal absorb | Create an enhanced personal absorb ward. Use before damage reaches you. | Absorb `{absorb_amount}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Mana cost `{mana_cost}` (if applicable) | — |
| 80 | Winter Pattern | 80 (single) | Capstone bounded chilling damage and slow | Release a chilling attack that damages and slows eligible enemies. Use when enemies are grouped. | Damage `{damage_preview}`; Slow `{slow_pct}%`; Duration `{duration_s}` s; Radius `{radius_m}` m; Target/effect cap `{max_targets_or_effects}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Mana cost `{mana_cost}` (if applicable) | Frost |

## Arcanist — Form/Mind damage/control

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 10 | Fracture Script | 10, 26, 46, 66 | Disrupt hostile magical pattern with damage | Disrupt an enemy's magical pattern while dealing damage. Use against a targeted hostile. | Damage `{damage_preview}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Mana cost `{mana_cost}` (if applicable) | Arcane |
| 25 | Mirrored Thread | 25, 45, 65 | Illusory distraction on eligible enemy | Distract an eligible enemy with a short-lived illusion. Use to disrupt its attention. | Duration `{duration_s}` s; Effect magnitude `{effect_magnitude}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Mana cost `{mana_cost}` (if applicable) | — |
| 40 | Resonant Bolt | 40, 60, 76 | Direct damage enhanced by own pattern | Deal magical damage enhanced by your own active pattern. Prepare the pattern first. | Damage `{damage_preview}`; Effect magnitude `{effect_magnitude}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Mana cost `{mana_cost}` (if applicable) | Arcane |
| 60 | Pattern Cascade | 60, 76 | Bounce damage to limited explicitly eligible targets | Send damage through a limited set of eligible targets. Use when enemies are close enough for the effect. | Damage `{damage_preview}`; Target/effect cap `{max_targets_or_effects}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Mana cost `{mana_cost}` (if applicable) | Arcane |
| 80 | Perfect Equation | 80 (single) | Capstone complex Form/Energy working | Complete an advanced Form and Energy working after preparing your magical patterns. Its precise effect remains subject to design tuning. | Effect magnitude `{effect_magnitude}`; Mana cost `{mana_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s | Arcane |

## Proposed talent choices

- 35: choose Efficient Casting (Arc Spark cost) or Stable Pattern (shield duration).
- 55: choose Focused Study (Conflux cast efficiency) or Controlled Reach (path control duration within CC limits).

## Validation

One pathway selected at 10; each subsequent tier requires the previous tier. Ten shared plus five chosen active families; higher ranks replace lower ranks in the same slot. Coefficients, costs, durations, cooldowns and rank acquisition method remain open. Verify authoritative resource transactions, level/path gates, rank replacement, explicit targeting, range, LOS, facing, movement, cast interruption, stacking, death/reconnect, respec, solo viability and group role. Resource gains are capped and cannot be farmed from failed actions. Any companion/focus/construct needs ownership, lifecycle cleanup and bounded effects. No implementation or new lore lock is claimed.
