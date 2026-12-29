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

## Specialisation trees — proposed v1\n\nAll ten classes now have draft trees, three per class. Warrior was the reviewed prototype; the nine following classes are first-pass recommendations pending review. Every tree keeps the five existing active milestones and presents four passive choice tiers at 20/35/55/70 (two alternatives per tier). The choices replace the earlier standalone talent proposals if adopted, not add a separate mastery layer. All 240 candidate talents have player-facing descriptions, tuning placeholders, and stated drawbacks or limitations. No numerical balancing or implementation is claimed. Warrior is the runtime pilot before expansion.\n\n| Class | Trees | Passive candidates | Draft |\n| --- | ---: | ---: | --- |\n| Warrior | 3 | 24 | [Warrior trees](classes/WARRIOR_SPECIALISATION_TREES_V1.md) |\n| Paladin | 3 | 24 | [Paladin trees](classes/PALADIN_SPECIALISATION_TREES_V1.md) |\n| Ranger | 3 | 24 | [Ranger trees](classes/RANGER_SPECIALISATION_TREES_V1.md) |\n| Priest | 3 | 24 | [Priest trees](classes/PRIEST_SPECIALISATION_TREES_V1.md) |\n| Mage | 3 | 24 | [Mage trees](classes/MAGE_SPECIALISATION_TREES_V1.md) |\n| Shaman | 3 | 24 | [Shaman trees](classes/SHAMAN_SPECIALISATION_TREES_V1.md) |\n| Rogue | 3 | 24 | [Rogue trees](classes/ROGUE_SPECIALISATION_TREES_V1.md) |\n| Druid | 3 | 24 | [Druid trees](classes/DRUID_SPECIALISATION_TREES_V1.md) |\n| Warlock | 3 | 24 | [Warlock trees](classes/WARLOCK_SPECIALISATION_TREES_V1.md) |\n| Necromancer | 3 | 24 | [Necromancer trees](classes/NECROMANCER_SPECIALISATION_TREES_V1.md) |\n| **Total** | **30** | **240** | |\n\nRemote readback confirmed all ten files and 24 passive tooltip entries each; the nine additional drafts were checked against existing ability names and unlock levels. Effect-specific balancing, exact resource and cooldown constraints, trainer and respec rules, and native gameplay still need verification.\n\n## Review and evidence

The documentation structure was checked for ten files, 25 unique ability families per class, correct shared and pathway unlocks, strictly increasing rank gates no higher than level 80, and a rank I matching each ability unlock. No code, build, release, deployment, gameplay testing or balance evidence is claimed. Mechanics, coefficients, cooldowns, range, resource amounts, trainer/respec policy, class lore details and production implementation still need review. Keep the existing server-authoritative combat contracts; implement small separately validated slices. The original 38 race-class combinations remain unchanged.

## Player-facing tooltip pass — verified 30 December 2026

Each of the 250 ability families in the ten linked class catalogues now includes a distinct draft player-facing description (effect and intended use) and rank-resolved stat placeholders. All ten documents have been committed separately. Common optional fields include range (metres), cast time (seconds), cooldown (seconds) and applicable resource cost; ability-specific fields include direct damage/healing previews, absorption, resource gains, durations, tick amounts and intervals, total potential periodic effects, threat, control, mitigation and effect/target caps as applicable. Placeholders are not values and are not literal in-game UI text; suppress unresolved/non-applicable fields until authoritative data is defined. Damage and healing previews come from the active rank plus character-side stats, before target-specific outcomes. The descriptions and mechanics remain first-pass design recommendations; no final tooltip localisation or runtime implementation is implied.

Verification: remote readback of all ten class files confirmed 250/250 nonempty tooltip and placeholder rows, valid six-column tables, common timing/range placeholders and unchanged original unlock/rank/effect columns. Numeric values, precise effects, balancing and implementation are still open.
