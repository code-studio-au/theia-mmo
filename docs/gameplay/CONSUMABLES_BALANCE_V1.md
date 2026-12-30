# Consumables — initial comparative balance (30 December 2026)

Design/simulator only. No runtime item definitions, profession recipes, loot,
economy, group-size changes, deployment or final numeric approval. Complements
EQUIPMENT_ITEMISATION_V1.md and CHARACTER_STATS_AND_MODIFIERS_V1.md.

## Creator direction and proposed balance target

Potions and cooking are available from the start. Compare no consumables
against maximum level-appropriate preparation throughout levels 1–80, not
only at endgame. Health/Mana pots are expected preparation for harder sustained
group pulls and especially raids/multi-group dungeons; food buffs are close
to expected preparation for raids. Avoid requiring potion expenditure during
every individual ordinary levelling fight. Raid readiness is a design goal,
not an inference from these three-character fixtures; multi-group/raid combat
and economy remain untested.

## Candidate item families

Rank gates 1,10,20,40,60,80 for recovery amounts. Use the learned/item rank's
reference HP/Mana rather than current buffed maximum; cap actual restoration
at missing pool; no death reversal or free refill. Values are experimental.

| Family | Availability and effect | Timing / stacking candidate |
| --- | --- | --- |
| Health potion | Rank-gate 25% reference HP, fixed absolute amount | Instant self-use; shared 90s potion cooldown with Mana potion; off ability GCD |
| Mana potion | Rank-gate 30% reference Mana, fixed absolute amount | Same shared potion cooldown; no Momentum/secondary-resource refill |
| Recovery food | Rank-gate 2% reference HP per completed second | Out of combat, up to 20s, interrupt on combat/damage; one food channel |
| Drink | Rank-gate 2% reference Mana per completed second, in addition to passive recovery | Out of combat, up to 20s, one drink channel; may run concurrently with food |
| Prepared meal | +2% candidate applicable outgoing power modifier (damage, or Priest healing); level 1 onward | 20 minutes, one active meal family |
| Temporary tonic | +3% candidate same scoped output modifier; proposed level 20 onward | 10 minutes, one active tonic family; additive with meal, cap +5% combined |

The meal and tonic represent scoped output-power candidates, not a finalized
primary-attribute budget or invented item ID. Apply once at damage resolution
or Priest healing amount, not twice to base/mitigation. No additional Mana cap,
ward cap or regeneration bonus. Typed modifiers, actual stat-screen and tooltip
authority, item rank scaling, recipe sourcing, duration tuning, PvP restrictions
and economy costs remain to be designed. In-combat effective potion health
restoration follows the existing healing threat rule, Mana recovery creates
no healing threat. Food and drink consumed when missing at least 15% of pool,
no refund on interruption. The fixture uses health potion at <=45% HP,
Mana potion at <=25% Mana, HP priority; no use while dead.

## Reproduction
From tools/balance:

    python -m unittest mage_encounter priest_sim threat_sim priest_endurance consumable_calibration -q
    python consumable_calibration.py
    python consumable_calibration.py --extra

22 focused tests passed. Baseline is identical with the new feature disabled.
The same 360 five-wave group scenarios from PRIEST_ENDURANCE_PASS_2.md are
replayed for each mode. Standard expedition inventory: 3 health and 3 Mana
potions per eligible character, 5 food/drink each, one meal and one tonic where
eligible; no automatic restock. Full-max stock uses 12 of each potion, sufficient
for the fixture's cooldown-limited duration, not a proposed literal inventory
limit. Recovery remains bounded by 0s or 10s downtime; no potions during rest.
The companion --extra run compares both extremes at every level 1–80, including
the pre-specialization period. The three-player test uses its existing simplified
Bastion rotation and Mage/Priest fixture, not a raid simulation.

## Results

Five-wave expedition clears out of 90 per column (360 per row):

| Preparation | 1x, 0s | 1x, 10s | 1.5x, 0s | 1.5x, 10s | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| None | 63 | 88 | 32 | 45 | 228 |
| Potions | 73 | 89 | 36 | 54 | 252 |
| Potions + recovery food/drink | 73 | 90 | 36 | 68 | 267 |
| Above + meal buff | 75 | 90 | 36 | 77 | 278 |
| Above + tonic buff | 77 | 90 | 36 | 82 | 285 |
| Full, maximum potion stock | 77 | 90 | 36 | 82 | 285 |

Paired standard-stock comparison: potions rescue 24 no-consumable failures;
recovery rescues 39, full preparation rescues 57; no formerly successful
baseline becomes a failure in those three paired modes. 285/360 vs 228/360 is
+57 successful expeditions (+15.8 percentage points). Increasing potion supply
from 3 to 12 per kind does not change the clear count in this fixture; shared
cooldown/pressure and other limits remain meaningful. Level-80 full preparation
clears 59/72 vs 47/72 unprepared. The 1.5x continuous no-break fixture remains
hard (36/90 full vs 32/90 unprepared); do not claim that prepared parties can
yet clear raid-level content.

Full maximum preparation versus none at each individual level 1–80:
- Single equal-level solo Mage enemy: 80/80 vs 80/80 clears.
- Three full-strength solo enemies: 63/80 vs 31/80 clears; 32 failures rescued.
- Three-character five-wave Mender party with 3 enemies per wave and no break:
  79/80 vs 79/80 clears (core class gate at early levels; not a raid measure).

These 480 additional paired cases exercise first availability and every rank
interval. A successful solo clear is not identical health or time-to-kill;
ordinary difficulty balance and other solo classes still need validation.

## Next
Keep existing ability costs/regen provisional. Introduce full tank, party
targeting, larger parties, multi-group and boss encounter patterns, then
compare unprepared and full-preparation raid outcomes separately. Verify
consumable availability, crafting materials, vendor accessibility, price and
supply burden before setting mandatory encounter assumptions. Validate
server-side item consumption/cooldown persistence, cancel/refund, duplication,
trade/stacking and authority, plus all class resources and UI parity.
