# Paladin — ability catalogue v1

Status: first-pass recommendation, 30 December 2026; no runtime implementation or numerical tuning claimed. See [class framework](../CLASS_DESIGN_V1.md).

**Role:** Tank / melee damage / healer

**Resource:** Mana for learned wards and Life workings. Conviction from validated weapon strikes, meaningful protection and effective healing; spend on empowered abilities. No direct divine intervention.

**Equipment:** Heavy armour, one- and two-handed melee weapons, shields and ritual foci.

**Cultural identity and limitations:** Human knightly orders, Dwarven hold defenders, Korrath protective traditions and Vorrath sacred guardians. Strong sustained protection, limited mobility and burst without setup.

## Shared abilities

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 1 | Oathstrike | 1, 12, 28, 48, 68 | Weapon strike builds Conviction |
| 2 | Mending Touch | 2, 14, 30, 50, 70 | Mana-cost direct heal to selected ally |
| 3 | Warding Sign | 3, 16, 32, 52, 72 | Mana-cost absorb ward |
| 4 | Radiant Edge | 4, 18, 34, 54, 74 | Spend Conviction on empowered melee damage |
| 6 | Call to Duty | 6 (single) | Provokes eligible enemy with bounded threat |
| 8 | Sanctifying Pulse | 8, 24, 40, 60, 78 | Mana-cost limited nearby healing |
| 12 | Seal of Resolve | 12 (single) | Brief resistance to eligible control |
| 16 | Judgment Mark | 16, 32, 52, 72 | Mark a hostile for subsequent oathstrike damage |
| 20 | Purifying Hand | 20 (single) | Remove eligible harmful effect with Mana |
| 30 | Sacred Shelter | 30, 48, 68 | Spend Conviction to reduce incoming damage |

## Oathguard — Tank

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 10 | Shield of Vows | 10, 26, 46, 66 | Shield strike builds Conviction and threat |
| 25 | Intercession | 25, 45, 65 | Guard selected nearby ally |
| 40 | Consecrated Guard | 40, 60, 76 | Mana-cost persistent bounded ward on self |
| 60 | Vowkeeper | 60, 76 | Spend Conviction for increased mitigation and threat |
| 80 | Citadel Oath | 80 (single) | Capstone group protection with shield and Mana |

## Dawnsworn — Melee damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 10 | Dawn Cleave | 10, 26, 46, 66 | Two-handed strike spends Conviction |
| 25 | Sunbrand | 25, 45, 65 | Mana-cost mark that rewards follow-up melee hits |
| 40 | Oathfire | 40, 60, 76 | Spend Conviction on close-range energy burst |
| 60 | Radiant Advance | 60, 76 | Brief speed increase and enhanced next strike |
| 80 | Daybreak Verdict | 80 (single) | Major Conviction finisher against marked enemy |

## Lightwarden — Healer

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 10 | Guiding Light | 10, 26, 46, 66 | Efficient Mana-cost ally heal |
| 25 | Mercy's Ward | 25, 45, 65 | Convert Conviction to protective absorb |
| 40 | Circle of Care | 40, 60, 76 | Heal a limited number of nearby allies |
| 60 | Steadfast Mercy | 60, 76 | Mana-cost sustained healing on selected ally |
| 80 | Beacon of Sanctuary | 80 (single) | Capstone bounded healing and damage prevention |

## Proposed talent choices

- 35: choose Lasting Vows (Warding Sign lasts longer) or Merciful Strikes (Oathstrike builds more Conviction).
- 55: choose Shared Resolve (Shelter benefits one nearby ally) or Disciplined Oath (pathway spender costs less Conviction).

## Validation

One pathway selected at 10; subsequent tiers require the previous tier. Ten shared plus five selected active families; higher ranks replace lower ranks in the same slot. Coefficients, costs, durations, cooldowns and rank acquisition method remain open. Verify authoritative resource transactions, level/path gates, rank replacement, targets, range, line of sight, facing, cast interruption, effects, death/reconnect, respec, solo and group performance. No free resource from invalid actions or overhealing. No implementation or lore lock claimed.
