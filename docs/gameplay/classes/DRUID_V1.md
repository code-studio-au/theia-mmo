# Druid — ability catalogue v1

Status: first-pass recommendation, 30 December 2026; no runtime implementation or numerical tuning claimed. See [class framework](../CLASS_DESIGN_V1.md).

**Role:** Form tank / melee damage / healer

**Resource:** Mana funds learned Life/Form magic. Instinct earned by successful animal-form melee actions and spent on physical form techniques; bounded form-change and mana checks.

**Equipment:** Medium armour, staves and natural foci; form-specific actions require correct form.

**Cultural identity and limitations:** Aelari Life magic, Korrath preservation, Orc wilderness tradition. Forms impose action restrictions; no unlimited shapeshifting or new discipline.

## Shared abilities

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 1 | Root Dart | 1, 12, 28, 48, 68 | Mana-cost hostile nature damage |
| 2 | Leaf Mend | 2, 14, 30, 50, 70 | Mana-cost direct heal |
| 3 | Wild Shape | 3 (single) | Assume one bounded base animal form; recast to return |
| 4 | Wild Claw | 4, 18, 34, 54, 74 | Form melee attack generates Instinct |
| 6 | Vine Hold | 6, 20, 36, 56, 76 | Mana-cost eligible short root |
| 8 | Barkskin Ward | 8, 24, 40, 60, 78 | Mana-cost personal mitigation |
| 12 | Life Bloom | 12, 28, 48, 68 | Mana-cost healing over time |
| 16 | Prowl Strike | 16, 32, 52, 72 | Spend Instinct on form melee damage |
| 20 | Cleanse Blight | 20 (single) | Remove eligible harmful effect |
| 30 | Wild Renewal | 30, 48, 68 | Mana-cost self recovery |

## Wildheart — Melee form damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 10 | Raking Claw | 10, 26, 46, 66 | Form attack generates Instinct |
| 25 | Hunting Mark | 25, 45, 65 | Mark enemy for follow-up claw damage |
| 40 | Pounce Cut | 40, 60, 76 | Instinct spender in melee, no automatic movement |
| 60 | Feral Rhythm | 60, 76 | Spend Instinct on brief physical cadence increase |
| 80 | Wilderness Fury | 80 (single) | Capstone form finisher |

## Grovekeeper — Healer

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 10 | Deep Bloom | 10, 26, 46, 66 | Strong healing over time |
| 25 | Seed Ward | 25, 45, 65 | Temporary selected ally absorb |
| 40 | Grove Pulse | 40, 60, 76 | Limited nearby ally healing |
| 60 | Living Canopy | 60, 76 | Channel Mana-cost group healing |
| 80 | Verdant Refuge | 80 (single) | Capstone bounded restoration area |

## Ironhide — Form tank

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 10 | Ironhide Form | 10 (single) | Specialised defensive animal form |
| 25 | Heavy Paw | 25, 45, 65 | Form strike generates Instinct and threat |
| 40 | Guarding Growl | 40 (single) | Provokes eligible enemy |
| 60 | Stonebark | 60, 76 | Spend Instinct on form mitigation |
| 80 | Ancient Hide | 80 (single) | Capstone form defensive window |

## Proposed talent choices

- 35: choose Lasting Bloom (Life Bloom duration) or Keen Instinct (Wild Claw gain).
- 55: choose Rooted Resolve (Barkskin Ward) or Form Discipline (pathway ability cost).

## Validation

One pathway selected at 10; each subsequent tier requires the previous tier. Ten shared plus five chosen active families; higher ranks replace lower ranks in the same slot. Coefficients, costs, durations, cooldowns and rank acquisition method remain open. Verify authoritative resource transactions, level/path gates, rank replacement, explicit targeting, range, LOS, facing, movement, cast interruption, stacking, death/reconnect, respec, solo viability and group role. Resource gains are capped and cannot be farmed from failed actions. Any companion/focus/construct needs ownership, lifecycle cleanup and bounded effects. No implementation or new lore lock is claimed.
