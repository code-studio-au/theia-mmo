# Shaman — ability catalogue v1

Status: first-pass recommendation, 30 December 2026; no runtime implementation or numerical tuning claimed. See [class framework](../CLASS_DESIGN_V1.md).

**Role:** Ranged or melee damage / healer

**Resource:** Mana; Resonance earned when alternating successful distinct working categories. Spend Resonance on empowered working/focus, never replaces Mana.

**Equipment:** Medium armour, shields, maces and ritual foci.

**Cultural identity and limitations:** Dwarven stone traditions, Orc clan spirituality, Korrath ancestors and Vorrath storm-facing faith. Flexible but requires setup; spirits are cultural interpretations, not an extra discipline.

## Shared abilities

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 1 | Storm Spark | 1, 12, 28, 48, 68 | Mana-cost energy strike, Resonance category energy |
| 2 | Stone Tap | 2, 14, 30, 50, 70 | Melee strike, Resonance category matter |
| 3 | Soothing Current | 3, 16, 32, 52, 72 | Heal selected ally, life category |
| 4 | Grounding Sign | 4, 18, 34, 54, 74 | Spend Resonance on protective ward |
| 6 | Break Chant | 6 (single) | Interrupt an eligible cast |
| 8 | Surge Ring | 8, 24, 40, 60, 78 | Mana-cost bounded area energy damage |
| 12 | Ritual Focus | 12 (single) | Place temporary owned focus for subsequent working |
| 16 | Ancestor's Echo | 16, 32, 52, 72 | Mana-cost ally healing over time |
| 20 | Clear Currents | 20 (single) | Remove eligible harmful effect |
| 30 | Convergent Pulse | 30, 48, 68 | Spend Resonance and Mana to amplify current working |

## Stormcaller — Ranged damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 10 | Thunder Needle | 10, 26, 46, 66 | Energy bolt with Resonance synergy |
| 25 | Rain Circuit | 25, 45, 65 | Bounded periodic area damage |
| 40 | Storm Thread | 40, 60, 76 | Mark target for follow-up lightning damage |
| 60 | Chained Tempest | 60, 76 | Spend Resonance on limited linked targets |
| 80 | Skylance Rite | 80 (single) | Capstone directed storm burst |

## Stoneward — Melee damage/utility

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 10 | Stonebreaker | 10, 26, 46, 66 | Melee strike enhanced by Matter working |
| 25 | Earthen Guard | 25, 45, 65 | Spend Resonance to mitigate damage |
| 40 | Fault Strike | 40, 60, 76 | Close attack with bounded slow |
| 60 | Stone Ring | 60, 76 | Defensive focus protecting nearby allies |
| 80 | Mountain's Answer | 80 (single) | Capstone heavy melee hit and protection window |

## Spiritweaver — Healer

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 10 | Restoring Current | 10, 26, 46, 66 | Efficient Life healing |
| 25 | Life Focus | 25, 45, 65 | Place temporary focus that heals limited allies |
| 40 | Ancestral Shelter | 40, 60, 76 | Spend Resonance for group protective ward |
| 60 | Mending Cascade | 60, 76 | Healing on limited affected allies |
| 80 | Spirit Confluence | 80 (single) | Capstone focused group restoration |

## Proposed talent choices

- 35: choose Flexible Rhythm (alternation window longer) or Stable Focus (focus duration).
- 55: choose Deep Current (heal efficiency) or Surging Elements (selected pathway spender efficiency).

## Validation

One pathway selected at 10; each subsequent tier requires the previous tier. Ten shared plus five chosen active families; higher ranks replace lower ranks in the same slot. Coefficients, costs, durations, cooldowns and rank acquisition method remain open. Verify authoritative resource transactions, level/path gates, rank replacement, explicit targeting, range, LOS, facing, movement, cast interruption, stacking, death/reconnect, respec, solo viability and group role. Resource gains are capped and cannot be farmed from failed actions. Any companion/focus/construct needs ownership, lifecycle cleanup and bounded effects. No implementation or new lore lock is claimed.
