# Equipment and itemisation curves — proposed v1

Design only, 30 December 2026. Numerical proposals, not live data. Complements [progression](PROGRESSION_CURVES_V1.md), [character stats](CHARACTER_STATS_AND_MODIFIERS_V1.md), [damage](UNIFIED_DAMAGE_MODEL_V1.md) and [Classic reference](CLASSIC_DAMAGE_RESOLUTION.md). No implementation or changes to existing inventory IDs.

## Budget and eligibility

Level-appropriate main-story reward/vendor gear should support baseline progression without mandatory rare loot, professions or side quests. Gear growth supplements automatic/elective attributes and ranks; item level is an authoring budget/eligibility input, never another blanket damage multiplier. Confirm slots, proficiencies and actual item definitions before applying this proposal. Equipment restrictions follow class/spec rules. Budget bonuses from actual equipped items; no free full-set grant.

At level L, candidate full reference standard-quality equipment affix budget B=10+2(L−1) attribute-equivalent points. Slot weights for a candidate non-weapon set: head 10%, shoulder 7%, chest 15%, wrist 5%, hands 8%, waist 6%, legs 13%, feet 8%, back 4%, neck 5%, each ring 4%, trinkets 5% and 6% (100% total). Redistribute only in authored expected sets if slots aren't available, not as a hidden player bonus. Round allocations deterministically with aggregate budget conservation; some early items may contribute zero. Reserve a portion of B for weapon affixes if present, not a second unrestricted bonus. Initially one primary point costs one budget unit. Secondary ratings, typed powers, resistances, regeneration and triggered effects require value-equivalence tuning; effects consume budget rather than stacking on fully budgeted stats for free. Separate intrinsic weapon/armour budgets below.

Reference HP is a total target including starting stats, intrinsic health growth, allocated points and gear, not an additional grant on top of Stamina. Example at L80 B=168 with 25% stamina=42, automatic stamina=79, mixed elective stamina ~39.5, so incremental stamina=160.5; illustrative 5 health per stamina contributes ~802.5 HP toward the 2013 target, with intrinsic and starting health accounting for the remainder. Neither the coefficient nor mixed distribution is final. Test all-in and unspent cases.

## Weapons

Reference effective player DPS D comes from PROGRESSION_CURVES_V1. First physical benchmark assumes 20% enemy mitigation, splitting raw D/0.8 into 30% intrinsic weapon DPS, 15% AP auto contribution and 55% net ability/other contribution. This is a profiling target, not an extra runtime multiplier; specials must not count already budgeted autos twice. Intrinsic weapon DPS W=0.30×D/0.8. Average base swing=W×base weapon interval; e.g. L20 W=10.20 gives 20.40 base damage for a 2-second weapon, 32.64 for 3.2-second weapon. Same intrinsic DPS, different hit sizes. Author bounded roll ranges; AP/14×declared weapon speed candidate remains subject to reference evidence and class calibration. Never add AP twice to an AP-inclusive weapon value; haste scheduling separate from AP scaling speed. Dual wield shares one pooled W (initial 65% main/35% offhand before category penalties); two-handed uses the pool in one weapon; shield trades offensive potential for defence. Verify actual output per spec and eligibility rather than enforce identical builds. Casters use independently budgeted rank base, spell/typed power and periodic coefficients; their weapon affixes are inside the total budget. No unrestricted extra bonus or weapon damage on spells unless explicit and budgeted.

## Armour and resistance

For equal-level reference, proposed diminishing-return conversion R=A/(A+K), K(L)=100+12(L−1), with attacker level as candidate input for cross-level validation. Target ordinary light/medium/heavy armour chassis physical reduction 10%/20%/30% before temporary defences and block. Solve A=K×R/(1−R). Proposed intrinsic armour slot weights: chest 25%, legs 20%, head 15%, shoulder 10%, hands 8%, feet 8%, waist 6%, wrist 4%, back 4% (100%). Confirm equipment eligibility and chassis types. Shields have an authored rating/block budget with an offensive tradeoff. Resistance uses typed ratings and independently tuned diminishing-return coefficients; no free general magic reduction or ordinary armour reducing fire/poison unless explicitly designed. Penetration targets its eligible rating. Respect the combined ordinary mitigation ceiling (80% candidate) and explicit immunity exception. These are Theia proposals, not claimed Classic coefficients.

| Level | Full affix budget | Intrinsic weapon DPS pool | Light armour | Medium armour | Heavy armour |
|---:|---:|---:|---:|---:|---:|
| 1 | 10 | 3.28 | 11 | 25 | 43 |
| 5 | 18 | 4.63 | 16 | 37 | 63 |
| 10 | 28 | 6.44 | 23 | 52 | 89 |
| 20 | 48 | 10.20 | 36 | 82 | 141 |
| 30 | 68 | 14.01 | 50 | 112 | 192 |
| 40 | 88 | 17.80 | 63 | 142 | 243 |
| 50 | 108 | 21.55 | 76 | 172 | 295 |
| 60 | 128 | 25.19 | 90 | 202 | 346 |
| 70 | 148 | 28.77 | 103 | 232 | 398 |
| 80 | 168 | 32.25 | 116 | 262 | 449 |

## Rarity and item sources

Candidate affix budget quality factors: basic/common 0.90; standard/uncommon 1.00; rare 1.10; epic 1.20; exceptional 1.30. Names, exact ratios and tier access open. Intrinsic weapon/armour chassis uplifts require separate explicit budget; do not multiply all chassis and affixes automatically. Unique/legendary effects consume budget, have finite triggers/uptime and cannot produce unlimited stacking. Slot and item-level differences should dominate meaningful gear upgrades; no runaway tier stacking. Quest, vendor, crafted, dungeon and later raid equipment use the same source-independent rules. Cosmetic variants do not alter power. Loot tables, economy, endgame tiers and final level requirements not yet designed.

## Validation and next work

Map actual equipment/proficiencies and author fixed reference gear at level/rank milestones before ability balancing. Check all 30 specs and all-in/off-stat/unspent attribute allocations at baseline and high-tier gear. Validate health, DPS, TTK, healing, resource, mitigation, shields, periodic/triggered damage, weapon timing, dual wield, resistance and item swap persistence; no free resource refill or duplicate equipment effects. Compare reference damage/health curves from level 1–80, no mandatory high rarity. Slot weights and sample values are mathematical proposals only, no simulation or playtest yet. Fit ability damage/heal/cost/cooldown and gear coefficients together; document actual rotation/gear and run headless regression before approving numbers. No runtime code, merge or deployment.
