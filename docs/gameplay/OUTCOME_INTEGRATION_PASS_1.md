# Existing combat roll-site integration — provisional pass 1

Continues WEAPON_TIMING_OUTCOME_PASS_1. In the group harness `explicit_outcomes=True` requires opt-in action scaling and full per-actor equipment. Default mode reproduces legacy random draw order and outcomes. No runtime or gameplay data changes.

## Adoption boundary

- Warrior Breaker/Skirmisher, Rogue, Ranger, Necromancer, Warlock, Shaman and Druid replace their existing direct-damage hit/crit rolls with the shared candidate resolver. Rogue automatic attacks and wound application, Necromancer and Warlock periodic applications use landing only, preserving the fact they previously did not roll critical damage at those sites. Existing periodic ticks do not roll again. Priest and Paladin replace existing direct-healing critical rolls; their periodic heals remain unchanged. Each eligible landed direct damage event may draw one critical roll; a miss draws no critical roll and returns zero damage, so existing callback and successful-action resource gates still apply. Direct heals draw only a critical roll; actual healing and threat remain clipped by the existing adapter.
- Damage conversion uses direct physical or magic categories at existing sites, with 95% base landing and 10% conditional critical (1.5×), plus bounded equipment ratings. This is a candidate common policy, not confirmed exact Classic or final school/attack eligibility. Legacy mode preserves each adapter's own 5% or 10% critical probability and random draw ordering.
- The group expected-value hit/crit gear factor is disabled for the seven converted damage adapters, including their periodic/automatic components, avoiding double scaling. Unconverted deterministic auto sites and other effects retain their original eligibility (no new roll); they do not gain a second expected-value modifier. Other classes' damage paths still use their previous group factor. Mage and Bastion remain deterministic damage subsets; Paladin and Priest offensive effects are not converted by this pass. No per-school enemy resistance integration: the shared roll site applies no mitigation, leaving existing common resolver prevention, threat, HP clipping and injury resistance unchanged. This is deliberately a partial adoption, not a complete replacement of the combat system.
- Explicit telemetry counts attempts, landed outcomes and criticals at converted direct, landing-only and healing sites, independent of effective HP loss. One periodic application roll is not counted as damage or a new resource event. Existing summon ownership, interrupt rules, caps, consumption and rotation gates are unchanged.

## Results

300 additional combat simulations, same lineups, seeds and gear profiles as ACTION_STAT_SCALING_PASS_1. 288/300 cleared (unchanged aggregate from prior action scaling), 268 casualty-free (vs 263 previously), 103 player deaths. All 72 lower-level cases cleared. Comparison uses small seed sample; RNG draw order differs in explicit mode, so clear-time changes are not causal estimates of crit alone.

| Level 80 single boss | Cleared/26 | Clean | Median seconds |
|---|---:|---:|---:|
| Standard | 26 | 26 | 68.25 |
| Worn | 26 | 20 | 79.00 |
| Fine | 26 | 26 | 61.38 |
| Role-focused | 26 | 26 | 65.50 |
| All offense | 26 | 26 | 62.25 |
| All durability | 20 | 12 | 110.25 |

| Level 80 dungeon | Cleared/12 | Clean | Median seconds |
|---|---:|---:|---:|
| Standard | 12 | 12 | 258.00 |
| Worn | 12 | 8 | 288.62 |
| Fine | 12 | 12 | 234.25 |
| Role-focused | 12 | 12 | 255.00 |
| All offense | 12 | 12 | 246.62 |
| All durability | 6 | 4 | 330.62 |

Converted sites: 98,385 direct attempts; 93,388 landed (8,368 critical). 20,767 landing-only attempts; 19,580 landed, no critical. 6,303 heal attempts; all landed (715 critical). Counts aggregate differently geared actors and are not claims of exact uniform probabilities.

121 automated checks passed, including eight new explicit integration checks (miss uses only one roll, landing-only and periodic skip critical, direct healing no hit roll, legacy RNG identity, group telemetry and invalid mode). All 62 standard-equipment cases regenerated in legacy action-scaling mode matched exactly on actor states, times, clears, deaths and wave boundary records.

Next explicitly tag deterministic Mage/Bastion and Paladin/Priest offense and unconverted autos by action category; decide hit/crit eligibility for each, establish separate enemy armour/resistance school contracts before adoption, and test targeted difficulty, gear and resource endurance. No number is locked; no merge or live deployment.

## Reproduce
From tools/balance:
```
python -m unittest mixed_class_calibration druid_calibration shaman_calibration warlock_calibration necromancer_calibration ranger_calibration rogue_calibration paladin_calibration paladin_sim raid_encounter mage_encounter priest_sim threat_sim priest_endurance consumable_calibration expedition_calibration dungeon_calibration equipment_calibration role_gear_calibration action_calibration timing_outcome_calibration outcome_integration_calibration -q
python outcome_integration_calibration.py --output outcome_integration_results.json --workers 4
```
Generated results are not checked in.
