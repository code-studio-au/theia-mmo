# Warrior — ability catalogue v1

Status: first-pass recommendation, 30 December 2026; no runtime implementation or numerical tuning claimed. See [class framework](../CLASS_DESIGN_V1.md).

**Role:** Tank / melee damage

**Resource:** Momentum from landed weapon attacks and meaningful blocks; spend on heavy strikes or protection. Decays outside combat. No active dodge or automatic facing.

**Equipment:** Heavy armour, melee weapons, shields; shield actions require an equipped shield.

**Cultural identity and limitations:** Human military schools, Dwarven defensive formations, Aelari sentinels, Orc clan champions, Vaelari guards and Vorrath harbour defenders. Strong physical combat, limited ranged and magical protection.

## Shared abilities

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 1 | Slash | 1, 12, 28, 48, 68 | Basic deliberate strike generates Momentum |
| 2 | Pommel Jolt | 2 (single) | Close hit interrupts an eligible cast |
| 3 | Settling Guard | 3, 16, 32, 52, 72 | Spend Momentum to brace against incoming physical strikes |
| 4 | Driving Cut | 4, 18, 34, 54, 74 | Spend Momentum for heavy single-target damage |
| 6 | Challenge | 6 (single) | Provokes eligible enemy with bounded threat effect |
| 8 | Broad Sweep | 8, 24, 40, 60, 78 | Weapon strike against limited enemies in frontal arc |
| 12 | Rally of Steel | 12 (single) | Brief group physical resolve buff |
| 16 | Hewing Blow | 16, 32, 52, 72 | Spend Momentum to apply short physical vulnerability |
| 20 | Press Forward | 20 (single) | Short foot-speed increase without forced facing |
| 30 | Last Stand | 30, 48, 68 | Spend Momentum for temporary personal mitigation |

## Bastion — Tank

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 10 | Shield Drive | 10, 26, 46, 66 | Shield strike with bonus threat |
| 25 | Covering Stand | 25, 45, 65 | Mitigate damage to nearby selected ally |
| 40 | Rampart | 40, 60, 76 | Spend Momentum to reinforce frontal block |
| 60 | Hold the Line | 60 (single) | Bounded nearby group threat/protection |
| 80 | Unbroken Bastion | 80 (single) | Brief major defensive window with shield |

## Breaker — Melee damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 10 | Splintering Blow | 10, 26, 46, 66 | Heavy two-handed strike |
| 25 | Hammerfall | 25, 45, 65 | Spend Momentum for powerful frontal hit |
| 40 | Expose the Seam | 40, 60, 76 | Apply bounded armour vulnerability |
| 60 | Crushing Arc | 60, 76 | Wide controlled weapon strike |
| 80 | Earthsplitter | 80 (single) | Capstone heavy strike with brief stagger where eligible |

## Skirmisher — Melee damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction |
| ---: | --- | --- | --- |
| 10 | Twin Cut | 10, 26, 46, 66 | Dual-weapon attack generates Momentum |
| 25 | Running Edge | 25, 45, 65 | Spend Momentum for rapid weapon strike |
| 40 | Crosscut | 40, 60, 76 | Follow a landed strike with precise damage |
| 60 | Measured Flurry | 60, 76 | Brief faster attack cadence within swing rules |
| 80 | Steel Tempest | 80 (single) | Spend Momentum on bounded successive dual-weapon hits |

## Proposed talent choices (no additional active buttons)

- 35: choose Steady Footing (guard lasts longer) or Keen Edge (Slash builds more Momentum).
- 55: choose Rallying Steel (Rally lasts longer) or Finisher's Discipline (selected pathway spender costs less).

## Validation requirements

One pathway selected at 10; subsequent tiers require the previous tier. Ten shared and five chosen active families at level 80. Higher ranks supersede lower ranks in the same slot. Rank acquisition method, coefficients, costs, durations and cooldowns remain open. Validate server-authoritative costs and gains, cancellations/refunds, rank/level/path gating, explicit target and range/LOS/facing, movement and interruption, stacking, death/reconnect, respec, solo viability and team role. Weapon autoattack remains separate under the existing combat contract. All proposed effects and talents require review and tuning.
