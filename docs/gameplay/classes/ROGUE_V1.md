# Rogue — ability catalogue v1

Status: first-pass recommendation, 30 December 2026; no runtime implementation or numerical tuning claimed. See [class framework](../CLASS_DESIGN_V1.md).

**Role:** Melee damage / control

**Resource:** Guile from precise landed builder attacks; limited regeneration and spenders for finishers or escape. No free Guile from missed attacks or invalid targets.

**Equipment:** Light/medium armour, daggers, swords and sidearms.

**Cultural identity and limitations:** Aelari woodland infiltrators, Vaelari reconnaissance and Halfling explorers. High single-target pressure/control; limited resilience and area damage.

## Shared abilities

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 1 | Quick Cut | 1, 12, 28, 48, 68 | Builds Guile on landed melee strike |
| 2 | Conceal | 2 (single) | Enter bounded stealth out of combat |
| 3 | Needle Thrust | 3, 16, 32, 52, 72 | Spend Guile on precision attack |
| 4 | Bleeding Edge | 4, 18, 34, 54, 74 | Spend Guile to apply wound |
| 6 | Distracting Tap | 6 (single) | Interrupt eligible cast |
| 8 | Twin Feint | 8, 24, 40, 60, 78 | Build Guile through sequential landed strikes |
| 12 | Smoke Screen | 12 (single) | Short concealment effect, not invulnerability |
| 16 | Hampering Cut | 16, 32, 52, 72 | Spend Guile on damage and slow |
| 20 | Break Pursuit | 20 (single) | Temporary speed and eligible snare removal |
| 30 | Finishing Stroke | 30, 48, 68 | Guile-consuming single-target finisher |

## Nightblade — Stealth damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 10 | Duskwound | 10, 26, 46, 66 | Stealth-opening strike |
| 25 | Silent Mark | 25, 45, 65 | Mark enemy for follow-up opener damage |
| 40 | Veiled Passage | 40 (single) | Re-enter bounded stealth subject to combat restrictions |
| 60 | Shadowed Edge | 60, 76 | Guile finisher enhanced by own mark |
| 80 | Nightfall Strike | 80 (single) | Capstone prepared precision attack |

## Cutthroat — Sustained damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 10 | Twin Rake | 10, 26, 46, 66 | Dual-weapon Guile builder |
| 25 | Open Wound | 25, 45, 65 | Apply stacking-limited physical damage over time |
| 40 | Crossing Blades | 40, 60, 76 | Spend Guile for chained strike |
| 60 | Relentless Cut | 60, 76 | Refresh own wound through successful finisher |
| 80 | Final Cut | 80 (single) | Capstone sustained-damage finisher |

## Saboteur — Control/damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 10 | Tripline | 10, 26, 46, 66 | Place bounded slowing trap |
| 25 | Stinging Vial | 25, 45, 65 | Spend Guile for targeted debuff/damage |
| 40 | Unsettle | 40 (single) | Eligible brief disorientation |
| 60 | Shattering Trick | 60, 76 | Damage target affected by own trap |
| 80 | Snarecraft Finale | 80 (single) | Capstone controlled burst against trapped enemy |

## Proposed talent choices

- 35: choose Silent Steps (Conceal utility) or Sharp Timing (Quick Cut Guile).
- 55: choose Opportunist (finisher efficiency) or Field Trickery (control duration within CC limits).

## Validation

One pathway selected at 10; each subsequent tier requires the previous tier. Ten shared plus five chosen active families; higher ranks replace lower ranks in the same slot. Coefficients, costs, durations, cooldowns and rank acquisition method remain open. Verify authoritative resource transactions, level/path gates, rank replacement, explicit targeting, range, LOS, facing, movement, cast interruption, stacking, death/reconnect, respec, solo viability and group role. Resource gains are capped and cannot be farmed from failed actions. Any companion/focus/construct needs ownership, lifecycle cleanup and bounded effects. No implementation or new lore lock is claimed.
