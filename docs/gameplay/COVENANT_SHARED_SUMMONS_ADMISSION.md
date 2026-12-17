# Covenant shared summons admission — implementation handoff (18 December 2026)

Status: **verified source mapping; runtime race-aware admission NOT implemented or certified**. This document is an engineering handoff, not an executable quest or a claim that a new realm was exported.

## Verified finale mappings

The homeland compiler in `tools/covenant_homelands.py` creates mandatory chains from the `QUESTS` records in each racial pack, with runtime ID `theia.quest.{nation}.launch.{ref.lower()}`. The final mandatory entries are:

| Race | Editorial finale | Runtime finale ID |
| --- | --- | --- |
| Dwarf | DW-M24 — The Mountain Endures | `theia.quest.dwarven.launch.dw-m24` |
| Aelari | AE1-18 — The First Hunt Meal | `theia.quest.aelari.launch.ae1-18` |
| Korrath | K3-08 — The Weight of the Ancestors | `theia.quest.korrath.launch.k3-08` |

Human: use the existing reviewed Q031 finale binding from the story binding registry; **do not invent or replace its stable runtime ID**. Human Q032–Q034 are optional.

## Required behaviour

1. Q035 is available **only** when the current character has completed the approved mandatory finale for its own selected race. Completion of another race's finale must not qualify. This is a race-aware *alternative*, not a list of prerequisites that all four must complete.
2. Q035 must use a single shared, stable quest identity and completion record for all four races. The summons offer contact and homeland acknowledgement may vary; registration occurs at Tidehold. Do not require Human Q031, Cassian evidence, a royal warrant, or Q032–Q034 for non-Humans.
3. Q036 requires the shared Q035 completion and remains common to all races. Do not use `HUMAN_Q035_DONE` or `HUMAN_Q036_DONE` as live human-only gates; those are editorial/legacy aliases.
4. Preserve current saved progress and immutable IDs. Any quest-catalogue or eligibility change must undergo version and migration review before deployment.

## Implementation caveat

`tools/covenant_campaign.py` currently validates a Human-specific Q035 `race_completion_gate` and `tools/test_covenant_campaign.py` assumes one linear Human chain. The four-homeland compiler creates the three additional finale IDs above, but this does not by itself prove that the runtime quest admission system can evaluate character race. Do not silently encode an OR as multiple ordinary all-completed prerequisites. First confirm race identity is available to the authoritative eligibility evaluator; add explicit race-aware eligibility if necessary, then wire the exporter and migration policy.

## Acceptance checks

- For each race, Q035 is unavailable before its own finale and available afterward; completing another race's finale never unlocks it.
- All four can register Q035 at Tidehold and proceed to the same Q036 and Q037; no Human-only flag is required.
- Optional Human Q032–Q034 do not gate Q035; non-Humans never need Human evidence or warrants.
- Character relog/restart retains Q035/Q036 progress without duplicate rewards; existing saved Human characters are migrated or explicitly protected by reviewed compatibility rules.
- Exported quest definitions, contact bindings, registry hashes and full-realm tests agree. Record actual test results before claiming certification.

Source authority: `theia-story/DECISIONS.md` shared Covenant handoff (12 November 2026) and canonical Q035/Q036 campaign. Narrative documents stay in the story repository; executable implementation belongs in the MMO repository.
