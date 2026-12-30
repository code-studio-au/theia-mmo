# Warrior — ability catalogue v1

Status: first-pass recommendation, 30 December 2026; no runtime implementation or numerical tuning claimed. See [class framework](../CLASS_DESIGN_V1.md).

**Role:** Tank / melee damage

**Resource:** Momentum from landed weapon attacks and meaningful blocks; spend on heavy strikes or protection. Decays outside combat. No active dodge or automatic facing.

**Equipment:** Heavy armour, melee weapons, shields; shield actions require an equipped shield.

**Cultural identity and limitations:** Human military schools, Dwarven defensive formations, Aelari sentinels, Orc clan champions, Vaelari guards and Vorrath harbour defenders. Strong physical combat, limited ranged and magical protection.

Player tooltip fields are rank-resolved placeholders; no numerical values are approved. Render only applicable resolved fields (e.g., omit range for self-only actions, omit zero/no cooldown or non-applicable costs). Damage/healing previews are character-side and target outcomes may vary. Effect duration, magnitude, caps and eligibility are provisional; tooltip copy and stats should share the authoritative ability definition.

## Shared abilities

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 1 | Slash | 1, 12, 28, 48, 68 | Basic deliberate strike generates Momentum | Strike your enemy with your weapon. Use Slash to build Momentum for stronger attacks. | Damage `{damage_preview}`; Momentum gained `{momentum_gain}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 2 | Pommel Jolt | 2 (single) | Close hit interrupts an eligible cast | Strike at close range to interrupt an interruptible enemy cast. Save it for dangerous spells. | Interrupt lockout `{interrupt_lockout_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 3 | Settling Guard | 3, 16, 32, 52, 72 | Spend Momentum to brace against incoming physical strikes | Brace against incoming physical attacks. Use when you expect a heavy blow. | Momentum cost `{momentum_cost}`; Mitigation `{mitigation_pct}%`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 4 | Driving Cut | 4, 18, 34, 54, 74 | Spend Momentum for heavy single-target damage | Deliver a forceful single-target strike. Spend stored Momentum when you need more damage. | Damage `{damage_preview}`; Momentum cost `{momentum_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 6 | Challenge | 6 (single) | Provokes eligible enemy with bounded threat effect | Challenge a hostile creature to attack you. Use to draw attention away from an ally when the creature can be provoked. | Threat `{threat_amount}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 8 | Broad Sweep | 8, 24, 40, 60, 78 | Weapon strike against limited enemies in frontal arc | Sweep your weapon across enemies in front of you. Face a group before using it. | Damage `{damage_preview}`; Target/hit cap `{max_targets_or_hits}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 12 | Rally of Steel | 12 (single) | Brief group physical resolve buff | Rally nearby allies with a brief physical resolve buff. Use before sustained incoming physical pressure. | Effect magnitude `{effect_magnitude}`; Duration `{duration_s}` s; Radius `{radius_m}` m; Target/hit cap `{max_targets_or_hits}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 16 | Hewing Blow | 16, 32, 52, 72 | Spend Momentum to apply short physical vulnerability | Strike to expose an enemy to physical damage. Use before following up with heavy attacks. | Damage `{damage_preview}`; Momentum cost `{momentum_cost}`; Effect magnitude `{effect_magnitude}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 20 | Press Forward | 20 (single) | Short foot-speed increase without forced facing | Increase your movement speed briefly. Use to close distance or reposition while steering manually. | Speed change `{speed_pct}%`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 30 | Last Stand | 30, 48, 68 | Spend Momentum for temporary personal mitigation | Brace for heavy incoming damage by spending Momentum. Use when an enemy is about to land a powerful attack. | Momentum cost `{momentum_cost}`; Mitigation `{mitigation_pct}%`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |

## Bastion — Tank

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 10 | Shield Drive | 10, 26, 46, 66 | Shield strike with bonus threat | Drive your shield into an enemy to increase threat. Equip a shield and use to establish control. | Damage `{damage_preview}`; Threat `{threat_amount}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 25 | Covering Stand | 25, 45, 65 | Mitigate damage to nearby selected ally | Protect a selected nearby ally from incoming damage. Use when an enemy turns towards a vulnerable companion. | Mitigation `{mitigation_pct}%`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 40 | Rampart | 40, 60, 76 | Spend Momentum to reinforce frontal block | Reinforce your frontal shield block with Momentum. Face the attacker and use before heavy physical pressure. | Momentum cost `{momentum_cost}`; Effect magnitude `{effect_magnitude}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 60 | Hold the Line | 60 (single) | Bounded nearby group threat/protection | Stand your ground to protect nearby allies and maintain enemy attention. Use during group pressure. | Threat `{threat_amount}`; Mitigation `{mitigation_pct}%`; Duration `{duration_s}` s; Radius `{radius_m}` m; Target/hit cap `{max_targets_or_hits}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 80 | Unbroken Bastion | 80 (single) | Brief major defensive window with shield | Raise your shield for a powerful defensive window. Use against the most dangerous incoming attacks. | Mitigation `{mitigation_pct}%`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |

## Breaker — Melee damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 10 | Splintering Blow | 10, 26, 46, 66 | Heavy two-handed strike | Strike with a heavy two-handed weapon. Use as a high-impact attack when in melee range. | Damage `{damage_preview}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 25 | Hammerfall | 25, 45, 65 | Spend Momentum for powerful frontal hit | Spend Momentum to deliver a powerful frontal hit. Face your target before striking. | Damage `{damage_preview}`; Momentum cost `{momentum_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 40 | Expose the Seam | 40, 60, 76 | Apply bounded armour vulnerability | Expose a weakness in enemy armour. Use before your party delivers physical attacks. | Effect magnitude `{effect_magnitude}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 60 | Crushing Arc | 60, 76 | Wide controlled weapon strike | Swing your weapon through a wide frontal arc. Use against clustered enemies. | Damage `{damage_preview}`; Target/hit cap `{max_targets_or_hits}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 80 | Earthsplitter | 80 (single) | Capstone heavy strike with brief stagger where eligible | Deliver a devastating heavy strike that briefly staggers eligible enemies. Use against a priority target when the stagger can help. | Damage `{damage_preview}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |

## Skirmisher — Melee damage

| Unlock | Ability | Rank unlock levels (I onward) | Effect and resource interaction | Player-facing tooltip (draft) | Stat placeholders | Damage type |
| ---: | --- | --- | --- | --- | --- | --- |
| 10 | Twin Cut | 10, 26, 46, 66 | Dual-weapon attack generates Momentum | Attack with both weapons to build Momentum. Equip dual weapons and use as your combat opener or builder. | Damage `{damage_preview}`; Momentum gained `{momentum_gain}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 25 | Running Edge | 25, 45, 65 | Spend Momentum for rapid weapon strike | Spend Momentum on a rapid weapon strike. Use to maintain pressure on a selected enemy. | Damage `{damage_preview}`; Momentum cost `{momentum_cost}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 40 | Crosscut | 40, 60, 76 | Follow a landed strike with precise damage | Follow a landed strike with a precise cut. Use after your preceding attack connects. | Damage `{damage_preview}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |
| 60 | Measured Flurry | 60, 76 | Brief faster attack cadence within swing rules | Briefly increase your attack cadence. Use when you can remain in melee range. | Effect magnitude `{effect_magnitude}`; Duration `{duration_s}` s; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | — |
| 80 | Steel Tempest | 80 (single) | Spend Momentum on bounded successive dual-weapon hits | Spend Momentum to deliver successive dual-weapon strikes. Use after building Momentum and staying within melee range. | Damage `{damage_preview}`; Momentum cost `{momentum_cost}`; Target/hit cap `{max_targets_or_hits}`; Range `{range_m}` m; Cast `{cast_s}` s; Cooldown `{cooldown_s}` s; Other applicable resource cost `{resource_cost}` (optional) | Physical |

## Proposed talent choices (no additional active buttons)

- 35: choose Steady Footing (guard lasts longer) or Keen Edge (Slash builds more Momentum).
- 55: choose Rallying Steel (Rally lasts longer) or Finisher's Discipline (selected pathway spender costs less).

## Validation requirements

One pathway selected at 10; subsequent tiers require the previous tier. Ten shared and five chosen active families at level 80. Higher ranks supersede lower ranks in the same slot. Rank acquisition method, coefficients, costs, durations and cooldowns remain open. Validate server-authoritative costs and gains, cancellations/refunds, rank/level/path gating, explicit target and range/LOS/facing, movement and interruption, stacking, death/reconnect, respec, solo viability and team role. Weapon autoattack remains separate under the existing combat contract. All proposed effects and talents require review and tuning.
