# Priest — ability catalogue v1

Status: first-pass recommendation, 30 December 2026; no runtime implementation or numerical tuning claimed. See [class framework](../CLASS_DESIGN_V1.md).

**Role:** Healer / ranged damage

**Resource:** Mana from finite personal reserve; economical sustained healing contrasted with costly urgent effects. No automatic divine intervention.

**Equipment:** Light armour, staves, rods, ritual foci.

**Cultural identity and limitations:** Humans, Korrath, Vorrath and Halflings express differing faith and healing traditions; fragile under heavy pressure.

## Shared abilities

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 1 | Lifeward Bolt | 1, 12, 28, 48, 68 | Mana-cost ranged energy damage |
| 2 | Gentle Mend | 2, 14, 30, 50, 70 | Efficient Mana-cost selected ally heal |
| 3 | Urgent Restoration | 3, 16, 32, 52, 72 | Faster costly heal |
| 4 | Protective Script | 4, 18, 34, 54, 74 | Mana-cost absorb on ally |
| 6 | Cleanse Affliction | 6 (single) | Remove eligible detrimental effect |
| 8 | Lingering Renewal | 8, 24, 40, 60, 78 | Apply healing over time |
| 12 | Still Mind | 12 (single) | Bounded interruption resistance during next cast |
| 16 | Binding Ray | 16, 32, 52, 72 | Mana-cost sustained hostile damage |
| 20 | Repose | 20 (single) | Brief Mana recovery channel, interrupted by damage |
| 30 | Hearth Prayer | 30, 48, 68 | Limited nearby group heal |

## Mender — Direct healer

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 10 | Deep Restoration | 10, 26, 46, 66 | Large cast-time heal |
| 25 | Shared Remedy | 25, 45, 65 | Heal selected ally and limited nearby allies |
| 40 | Measured Recovery | 40, 60, 76 | Efficient heal amplified on recently injured target |
| 60 | Restoring Rhythm | 60, 76 | Repeated Mana-cost healing pulses |
| 80 | Life's Refuge | 80 (single) | Capstone urgent group recovery, not resurrection |

## Sanctuary — Protective healer

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 10 | Sheltering Script | 10, 26, 46, 66 | Stronger absorb ward |
| 25 | Living Aegis | 25, 45, 65 | Ward absorbs bounded incoming damage while channel maintained |
| 40 | Renewing Shelter | 40, 60, 76 | Ward followed by heal |
| 60 | Hallowed Refuge | 60, 76 | Place short-lived protective area |
| 80 | Sanctuary Unbroken | 80 (single) | Capstone bounded group absorb and recovery |

## Penitent — Ranged damage/control

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 10 | Admonishing Ray | 10, 26, 46, 66 | Mana-cost direct hostile damage |
| 25 | Weight of Doubt | 25, 45, 65 | Apply bounded Mind/Form damage over time |
| 40 | Rebuke Thought | 40, 60, 76 | Interrupt an eligible cast |
| 60 | Piercing Litany | 60, 76 | Damage marked enemy with bonus for maintained effect |
| 80 | Final Reproof | 80 (single) | Capstone damage pulse consuming own mark |

## Proposed talent choices

- 35: choose Careful Study (Gentle Mend efficiency) or Quick Counsel (Urgent Restoration shorter cast).
- 55: choose Lasting Script (ward duration) or Sustained Prayer (channel efficiency).

## Validation

One pathway selected at 10; each subsequent tier requires the previous tier. Ten shared plus five chosen active families; higher ranks replace lower ranks in the same slot. Coefficients, costs, durations, cooldowns and rank acquisition method remain open. Verify authoritative resource transactions, level/path gates, rank replacement, explicit targeting, range, LOS, facing, movement, cast interruption, stacking, death/reconnect, respec, solo viability and group role. Resource gains are capped and cannot be farmed from failed actions. Any companion/focus/construct needs ownership, lifecycle cleanup and bounded effects. No implementation or new lore lock is claimed.
