# Warrior numerical balance prototype — proposed v1

30 December 2026. Candidate numerical values for simulation, not approved balance. Preserves [Warrior catalogue](WARRIOR_V1.md) and [specialisation trees](WARRIOR_SPECIALISATION_TREES_V1.md) including all 25 family names and existing rank levels. No new buttons or changes to active progression. Uses [progression](../PROGRESSION_CURVES_V1.md), [equipment](../EQUIPMENT_ITEMISATION_V1.md), [stats](../CHARACTER_STATS_AND_MODIFIERS_V1.md) and [damage model](../UNIFIED_DAMAGE_MODEL_V1.md). Exact numeric fields here are initial design choices, not live data.

## Common assumptions
- Candidate max Momentum 100, start empty, autoattack +6 per landed main-hand swing; +3 per landed offhand swing; meaningful frontal block +5, once per attacker event, no zero/immune proc. Builder gain per action as table; do not also grant autoattack gain on a special. Out-of-combat grace 5 s then decay 5/s; no passive regeneration, refunds, target-count or crit multipliers unless explicitly authored. Server validates action and spend once; miss does not grant on-hit gain, paid action stays paid unless defined cancel/refund rule. Treat gain and cost as distinct columns in eventual schema. 
- Candidate shared 1.5s ability recovery/GCD for active abilities, instant except Steel Tempest's bounded succession; use existing swing timer separately, manual facing and LOS, no dodge. Interrupt/defensive off-GCD eligibility not approved; test both, start conservative shared recovery for all. Durations begin at application, cooldown at authoritative start (validate channel behavior). Range/arc values in metres/degrees provisional; target eligibility, shield and weapon constraints follow canonical attack categories. 
- Physical damage families use explicit raw damage formula D_rank=B_rank+w×(intrinsic equipped weapon DPS pool + AP/14)×1 second. Here rank base B_rank=round(0.45×reference raw DPS at the rank unlock×w). Reference raw DPS at gate = effective player DPS from progression curve / 0.8. Base is fixed by LEARNED rank, not recalculated with current level; weight w is normalized one-second weapon contribution coefficient, not actual swing speed. Includes weapon DPS and AP once; no extra autoattack damage or weapon roll. For dual-wield attacks, total component coefficient is split per defined hand/hit rather than applied in full to every hit; resolve category eligibility separately. Crit candidate magnitude 1.5× for eligible weapon damage, exact outcome probabilities and reference crit rules remain open. Non-damaging utility does not secretly deal damage. Pommel Jolt's small physical hit is a proposed numerical interpretation of its close hit. 
- Rank scaling of damage is fixed by B; per-rank defensive effects use slash-separated explicit values. Unlisted secondary effects/costs are zero or not applicable as stated, not unrestricted. All costs, cooldowns, range, duration and threat coefficients below are intentionally provisional. Vulnerability and armour exposure are unique separately scoped effects; test combined contribution and avoid double counting armour reduction as both resistance reduction and damage multiplier. Apply global mitigation ceiling from unified model (80% candidate); no Warrior ability grants invulnerability at present.

## Candidate active ability values

Rank gates are exact from existing catalogue; base damage numbers align positionally with gates. Weapon/AP scaling weight is constant for family unless future tuning approves changes.

| Ability | Rank unlocks | Rank base raw damage | Weight w | Cooldown | Momentum cost or gain | Range | Other effect |
|---|---|---|---:|---|---|---|---|
| Slash | 1, 12, 28, 48, 68 | 5 / 11 / 20 / 31 / 42 | 1 | 4s | +12 on landed action | 3 m | — |
| Pommel Jolt | 2 | 2 | 0.35 | 12s | 5 | 3 m | interrupt eligible cast; 3 s lockout |
| Settling Guard | 3, 16, 32, 52, 72 | — | — | 15s | 20 | Self | physical reduction 15/17/19/21/23%; 5 s |
| Driving Cut | 4, 18, 34, 54, 74 | 11 / 25 / 41 / 60 / 79 | 1.75 | 6s | 25 | 3 m | single target |
| Challenge | 6 | — | — | 15s | 0 | 12 m | eligible PvE taunt 3 s; match highest threat +1, no permanent fixation |
| Broad Sweep | 8, 24, 40, 60, 78 | 10 / 20 / 31 / 43 / 54 | 1.15 | 8s | 25 | 3 m | 120° frontal arc; 3 targets; secondary 65% |
| Rally of Steel | 12 | — | — | 60s | 20 | 10 m radius | 8% physical reduction 8 s; up to 5 allies including self |
| Hewing Blow | 16, 32, 52, 72 | 9 / 16 / 23 / 31 | 0.7 | 15s | 20 | 3 m | physical vulnerability 4/5/6/7%; 8 s; unique no stack |
| Press Forward | 20 | — | — | 25s | 0 | Self | 20% movement speed 5 s; manual steering |
| Last Stand | 30, 48, 68 | — | — | 90s | 30 | Self | all eligible damage reduction 25/28/30%; 6 s |
| Shield Drive | 10, 26, 46, 66 | 9 / 17 / 27 / 37 | 0.9 | 5s | 0 | 3 m | shield; threat 2× actual damage threat; no additional Momentum |
| Covering Stand | 25, 45, 65 | — | — | 30s | 15 | 8 m | one selected ally; mitigation 12/14/16%; 6 s |
| Rampart | 40, 60, 76 | — | — | 25s | 25 | Self | shield; +10/12/14 percentage points eligible frontal block chance; 6 s |
| Hold the Line | 60 | — | — | 60s | 25 | 8 m radius | 5 allies including self; 10% protection 6 s; 3 enemies PvE threat pulse equal to one Shield Drive damage-threat reference, no taunt |
| Unbroken Bastion | 80 | — | — | 120s | 40 | Self | shield; 40% temporary protection 5 s; not immunity |
| Splintering Blow | 10, 26, 46, 66 | 14 / 27 / 44 / 60 | 1.45 | 8s | 15 | 3 m | two-handed weapon required |
| Hammerfall | 25, 45, 65 | 38 / 62 / 85 | 2.1 | 10s | 35 | 3 m | two-handed; 90° frontal, one target |
| Expose the Seam | 40, 60, 76 | — | — | 24s | 15 | 3 m | armour rating reduction 10/12/14%; 10 s; unique no stack |
| Crushing Arc | 60, 76 | 62 / 76 | 1.65 | 12s | 30 | 3 m | two-handed; 150° arc, up to 4 targets; secondary 65% |
| Earthsplitter | 80 | 133 | 2.75 | 45s | 45 | 3 m | two-handed; one target; eligible stagger 1 s |
| Twin Cut | 10, 26, 46, 66 | 10 / 19 / 30 / 41 | 1 | 4s | +14 on landed action | 3 m | dual wield; total budget split 65% main/35% offhand; gains once if either lands |
| Running Edge | 25, 45, 65 | 30 / 49 / 67 | 1.65 | 6s | 25 | 3 m | dual wield; rapid attack, no forced movement |
| Crosscut | 40, 60, 76 | 35 / 49 / 60 | 1.3 | 8s | 15 | 3 m | prior landed weapon attack within 4 s; consume eligibility once |
| Measured Flurry | 60, 76 | — | — | 35s | 20 | Self | dual wield; attack cadence +12/15%; 6 s; no AP speed double-dip |
| Steel Tempest | 80 | 126 | 2.6 | 40s | 40 | 3 m | dual wield; 4 successive hits over 2 s, each 25% of total; one target, one spend |

## Candidate passive values (four mutually exclusive tiers per chosen path)
All bonuses modify the family, not a new ability. Percentage damage/threat modifiers apply once; mitigation increments expressly stated as percentage points (pp) or relative increases. No additional standalone 35/55 talent grants.

| Spec | Level | Talent | Proposed modification |
|---|---:|---|---|
| Bastion | 20 | Braced Footing | +3 pp Settling Guard physical mitigation |
| Bastion | 20 | Holding Threat | +15% Shield Drive threat |
| Bastion | 35 | Steady Footing | Settling Guard +2 s duration, +3 s cooldown |
| Bastion | 35 | Shieldmate | +20% of Covering Stand's existing mitigation |
| Bastion | 55 | Deep Rampart | Rampart costs 5 less Momentum |
| Bastion | 55 | Rallying Steel | Rally duration +3 s |
| Bastion | 70 | Hardened Line | Last Stand cooldown −12 s |
| Bastion | 70 | Shared Resolve | Hold the Line +20% of its existing protection |
| Breaker | 20 | Keen Edge | Slash +3 Momentum on landed action |
| Breaker | 20 | Wide Stroke | Broad Sweep secondary damage +15% relative |
| Breaker | 35 | Devastating Hammerfall | Hammerfall +20% damage, +6 Momentum cost |
| Breaker | 35 | Sweeping Reach | Broad Sweep arc +30°, cap unchanged |
| Breaker | 55 | Finisher's Discipline | Hammerfall cost −5 Momentum |
| Breaker | 55 | Arc Preparation | Broad Sweep cooldown −2 s |
| Breaker | 70 | Seam Reader | Expose the Seam duration +3 s, cooldown +3 s |
| Breaker | 70 | Cleaving Rhythm | Crushing Arc cost −5 Momentum |
| Skirmisher | 20 | Paired Blades | Twin Cut +3 Momentum once per landed action |
| Skirmisher | 20 | Fleet Steps | Press Forward duration +2 s |
| Skirmisher | 35 | Quickened Cut | Twin Cut +15% damage, −3 Momentum gain |
| Skirmisher | 35 | Low Effort | Running Edge cost −5 Momentum |
| Skirmisher | 55 | Crosscut Precision | Crosscut +15% damage |
| Skirmisher | 55 | Follow-through | Crosscut cooldown −2 s |
| Skirmisher | 70 | Sustained Flurry | Measured Flurry duration +2 s, cooldown +5 s |
| Skirmisher | 70 | Free Footwork | Press Forward cooldown −5 s |

## Testing and tuning

First verify structural coverage (25 active families, 24 passives, all existing rank gates, 16 max-level talent combinations per spec). No final class stat-to-AP conversion has been approved; use separately labelled provisional reference AP and gear inputs in initial simulation. Test level 1–9 core kit, and all three paths from 10–80 at each rank boundary. Reference equipment and ordinary targets tuned against DPS/TTK/incoming damage curve; compare tank vs damage outcomes rather than requiring identical DPS. Start with a deterministic rotation incorporating auto's independent timer, GCD, target hit rolls, actual Momentum pool and cooldowns; include incoming physical/magic damage and block eligibility, no cooldown reset at rank transitions. Allow one trainable rank at a time, start with rank-one ability and gate acquisition. PvP stagger/interrupt, threat against eligible PvE NPCs, threat group caps, secondary target hits, effect expiry/refresh, shields, block-generated Momentum, max total ordinary prevention and combined buffs all tested. Test all-in Strength/Agility/Stamina/Intellect/Spirit, mixed and unspent distributions; zero elective Strength still has baseline growth. Simulate movement downtime, item swap, group pressure, sustained rotation plus burst. 
- Compare derived effective DPS, time to kill, health lost, threat, effective health, resource surplus/starvation, cooldown utilization, and uptime; record raw damage vs health lost and overkill separately. 
- Sample deterministic cases: level 1 Slash rank base 5, L68 Slash rank V base 42, L65 Hammerfall rank III base 85; Devastating Hammerfall + Finisher's Discipline costs 35+6−5=36 with only one 20% damage multiplier. Twin Cut with both relevant talents generates 14+3−3=14 total on a successful action, not twice for two hands. Braced Footing raises rank-V Settling Guard to 26%, still inside combined prevention cap. 
- Structural check generated 25 rows, all rank bases generated from the stated formula; no numerical combat simulator or live regression executed by this draft. Candidate numbers may fail target DPS or resource sustain; resolve by changing coefficients, costs, cadence and rank bases before approval. Keep other classes unchanged until this template has numerical evidence. 
