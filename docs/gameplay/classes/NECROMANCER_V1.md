# Necromancer — ability catalogue v1

Status: first-pass recommendation, 30 December 2026; no runtime implementation or numerical tuning claimed. See [class framework](../CLASS_DESIGN_V1.md).

**Role:** Minion damage / attrition/control

**Resource:** Mana plus Grave Essence from validated mark resolutions, decaying constructs and reclaiming owned expendable minions; capped gain, no kills/corpses required for boss viability. Temporary shaped remains, not imprisoned souls or ordinary resurrection.

**Equipment:** Light armour, staves, ritual implements.

**Cultural identity and limitations:** Korrath ancestral preservation and Vorrath transformation. Fragile; dependence on setup and minion lifecycle; lore mechanisms provisional.

## Shared abilities

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 1 | Grave Dart | 1, 12, 28, 48, 68 | Mana-cost direct Life/Form damage |
| 2 | Mortality Mark | 2, 14, 30, 50, 70 | Apply timed mark, qualifying resolution generates Essence |
| 3 | Bone Splinter | 3, 16, 32, 52, 72 | Spend Essence on directed matter damage |
| 4 | Wither | 4, 18, 34, 54, 74 | Mana-cost damage over time |
| 6 | Grave Ward | 6 (single) | Spend Essence on personal protective ward |
| 8 | Raise Husk | 8 (single) | Create one temporary minor construct, costs Mana and Essence |
| 12 | Reclaim Remains | 12, 28, 48, 68 | Dismiss owned expendable husk for capped partial Essence recovery |
| 16 | Pall of Ash | 16, 32, 52, 72 | Bounded slowing field |
| 20 | Sever Link | 20 (single) | Interrupt eligible hostile cast |
| 30 | Grave Release | 30, 48, 68 | Spend Essence on marked hostile damage |

## Bonecaller — Minion damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 10 | Marrow Sentinel | 10, 26, 46, 66 | Replace minor husk with one specialised construct |
| 25 | Marrow Command | 25, 45, 65 | Spend Essence to direct owned minion attack |
| 40 | Mend Frame | 40, 60, 76 | Mana-cost repair of owned construct |
| 60 | Bone Phalanx | 60, 76 | Temporary capped additional expendable constructs |
| 80 | Procession of Bone | 80 (single) | Capstone temporary command enhancement within minion cap |

## Plaguewright — Attrition damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 10 | Rotting Sigil | 10, 26, 46, 66 | Apply damage over time |
| 25 | Ashen Fever | 25, 45, 65 | Mana-cost second bounded affliction |
| 40 | Blight Echo | 40, 60, 76 | Spend Essence to intensify own timed effect |
| 60 | Decay Ring | 60, 76 | Bounded area damage over time |
| 80 | Lasting Ruin | 80 (single) | Capstone concentrate own afflictions on marked target |

## Mortuary — Defensive control/damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 10 | Ossuary Guard | 10, 26, 46, 66 | Spend Essence for stronger ward |
| 25 | Grave Bind | 25, 45, 65 | Eligible short slow and damage |
| 40 | Hollow Shell | 40, 60, 76 | Sacrifice owned minor construct for protection |
| 60 | Pallkeeper | 60, 76 | Mana-cost bounded group control field |
| 80 | Stillness Rite | 80 (single) | Capstone bounded control and damage with immunity checks |

## Proposed talent choices

- 35: choose Measured Reclaim (recover more within cap) or Longer Mark (Mortality Mark duration).
- 55: choose Reinforced Frame (owned minion durability) or Efficient Rites (pathway Essence cost).

## Validation

One pathway selected at 10; each subsequent tier requires the previous tier. Ten shared plus five chosen active families; higher ranks replace lower ranks in the same slot. Coefficients, costs, durations, cooldowns and rank acquisition method remain open. Verify authoritative resource transactions, level/path gates, rank replacement, explicit targeting, range, LOS, facing, movement, cast interruption, stacking, death/reconnect, respec, solo viability and group role. Resource gains are capped and cannot be farmed from failed actions. Any companion/focus/construct needs ownership, lifecycle cleanup and bounded effects. No implementation or new lore lock is claimed.
