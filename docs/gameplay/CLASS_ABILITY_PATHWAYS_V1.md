# Theia class ability pathways — v1 catalogue

Status: first-pass design recommendations, 30 December 2026. The [class framework](CLASS_DESIGN_V1.md) records the approved roster and progression baseline. The following ten class catalogues provide the first-pass ability families, rank unlock levels, resources, specialisations and talent proposals. No gameplay implementation or final numerical balance is asserted.

| Class | Shared abilities | Specialisation pathways | Total ability families | Individual catalogue |
| --- | ---: | ---: | ---: | --- |
| Warrior | 10 | 3 × 5 | 25 | [Warrior](classes/WARRIOR_V1.md) |
| Paladin | 10 | 3 × 5 | 25 | [Paladin](classes/PALADIN_V1.md) |
| Ranger | 10 | 3 × 5 | 25 | [Ranger](classes/RANGER_V1.md) |
| Priest | 10 | 3 × 5 | 25 | [Priest](classes/PRIEST_V1.md) |
| Mage | 10 | 3 × 5 | 25 | [Mage](classes/MAGE_V1.md) |
| Shaman | 10 | 3 × 5 | 25 | [Shaman](classes/SHAMAN_V1.md) |
| Rogue | 10 | 3 × 5 | 25 | [Rogue](classes/ROGUE_V1.md) |
| Druid | 10 | 3 × 5 | 25 | [Druid](classes/DRUID_V1.md) |
| Warlock | 10 | 3 × 5 | 25 | [Warlock](classes/WARLOCK_V1.md) |
| Necromancer | 10 | 3 × 5 | 25 | [Necromancer](classes/NECROMANCER_V1.md) |
| **Total** | **100** | **30 × 5** | **250** | |

## Progression at a glance

Shared unlocks: 1, 2, 3, 4, 6, 8, 12, 16, 20, 30. Choose one of three paths at level 10; its five abilities unlock at 10, 25, 40, 60 and 80. Each later tier requires its preceding tier. A completed character has fifteen active ability families, plus separate weapon autoattack and generic non-class actions. Higher ranks of suitable abilities replace earlier ranks in the same action-bar slot; single-rank utility remains explicitly marked. Two proposed talent-choice gateways at 35 and 55 modify existing abilities without extra buttons.

## Warrior specialisation tree prototype — proposed v1

See [Warrior specialisation trees](classes/WARRIOR_SPECIALISATION_TREES_V1.md) for the reviewed Warrior-only proposal: one tree per chosen pathway, the same five active milestones, four passive choice tiers at 20/35/55/70, and 24 player-facing talent descriptions including modest explicit trade-offs where appropriate. This proposes replacing the two standalone Warrior talent choices, not adding a parallel mastery layer. Other classes retain their existing proposed talents until a separate design pass. No numerical values or runtime changes are approved.

## Review and evidence

The documentation structure was checked for ten files, 25 unique ability families per class, correct shared and pathway unlocks, strictly increasing rank gates no higher than level 80, and a rank I matching each ability unlock. No code, build, release, deployment, gameplay testing or balance evidence is claimed. Mechanics, coefficients, cooldowns, range, resource amounts, trainer/respec policy, class lore details and production implementation still need review. Keep the existing server-authoritative combat contracts; implement small separately validated slices. The original 38 race-class combinations remain unchanged.

## Player-facing tooltip pass — verified 30 December 2026

Each of the 250 ability families in the ten linked class catalogues now includes a distinct draft player-facing description (effect and intended use) and rank-resolved stat placeholders. All ten documents have been committed separately. Common optional fields include range (metres), cast time (seconds), cooldown (seconds) and applicable resource cost; ability-specific fields include direct damage/healing previews, absorption, resource gains, durations, tick amounts and intervals, total potential periodic effects, threat, control, mitigation and effect/target caps as applicable. Placeholders are not values and are not literal in-game UI text; suppress unresolved/non-applicable fields until authoritative data is defined. Damage and healing previews come from the active rank plus character-side stats, before target-specific outcomes. The descriptions and mechanics remain first-pass design recommendations; no final tooltip localisation or runtime implementation is implied.

Verification: remote readback of all ten class files confirmed 250/250 nonempty tooltip and placeholder rows, valid six-column tables, common timing/range placeholders and unchanged original unlock/rank/effect columns. Numeric values, precise effects, balancing and implementation are still open.
