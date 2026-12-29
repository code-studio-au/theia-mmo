# Racial 1–20 quest alignment — proposed authoring pass

30 December 2026. Creator-approved pacing rules; individual proposed unlocks require runtime binding and playtest. This document changes no quest identity, dialogue, objective, hard minimum level, XP reward or live data.

## Local handoff — recover the authentic binding registry first

**Blocking input:** `theia-story/Theia/Campaigns/Seven_Roads_Quest_Bindings.json`. It was absent on Story main and all three other listed branches when checked on 30 December. The [18 December qualification evidence](evidence/covenant-alpha-2026-12-18/README.md) records an existing local file with SHA-256 `40c85ad31000312ee0f3599e982a391b7338188c9303536aab73c8feedb28de1`. The current local copy may legitimately differ; compare its content and provenance rather than overwriting it to match an old hash.

From the root of the local `theia-workspace` checkout (or another directory containing sibling repositories):

```sh
find . -type f -name Seven_Roads_Quest_Bindings.json -print
sha256sum theia-story/Theia/Campaigns/Seven_Roads_Quest_Bindings.json
git -C theia-story status --short
```

If the file is elsewhere, use its actual path. Preserve a copy of the current registry and exported runtime catalogue before editing. Inspect the registry against the pinned authoring manifest, check existing runtime IDs, stage bindings, title mappings, R9 fingerprint and Q035/Q036 shared summons. Never allocate replacement IDs for existing quests or transfer playtest credit. Reconcile the manifest and registry prerequisite references together; use the existing compiler's validation. If the original cannot be recovered, stop and reconcile from the verified export rather than generating a guessed registry.

The design decision for coupled combat and XP progression is recorded in [DECISIONS](../DECISIONS.md) on this branch. The handoff is documentation only; gameplay changes, level-gated acceptance and playtest remain outstanding. Keep active Codex implementation work isolated.

## Rules

- One introductory quest initially; usually one main quest and one or two optional quests. Up to five accepted unfinished (Active or Ready) quests at levels 1–20 inclusive. From 21, ordinary journal limit. Never delete accepted quests on migration; enforce admission on future accepts, including after reconnect.
- Allow concurrent objectives and overlapping credit from the same eligible event, subject to existing server-authoritative quest evidence. Never require an optional quest to complete the main story. Side quests remain available after their unlock and do not auto-accept.
- Retain existing level bands and narrative reveals. Check exact minimum levels against XP and travel before authorizing hard level gates. Validate three journeys (main-only, mixed, completionist) and comparable pacing for all eight routes. Preserve all quests.

## Proposed optional quest prerequisites

Each row identifies an editorial optional quest and the main-story quest whose completion unlocks it. All existing main story prerequisites remain unchanged. Human Q032–Q034 already require Q031 and are retained; these three post-finale options are deliberately concurrent.

### Human (19 main, 15 optional)

Source: `Human_1_80_Current_Quest_Authoring_Manifest.json`.

| Optional quest | Completion prerequisite |
|---|---|
| Q005 — The Fence at Dawn | Q001 |
| Q006 — Seed Before Winter | Q001 |
| Q007 — A Cart That Can Move | Q004 |
| Q008 — The Healer's Ledger | Q003 |
| Q014 — The Quarry Bell | Q011 |
| Q015 — One Bridge, Two Claims | Q011 |
| Q016 — The Warehouse Night Watch | Q012 |
| Q017 — The Long Way Home | Q013 |
| Q023 — The Clerk's Queue | Q018 |
| Q024 — Bread and Barracks | Q018 |
| Q025 — A Witness's Own Words | Q020 |
| Q026 — The Walls Outside Court | Q021 |
| Q032 — After the Arrest | Q031 |
| Q033 — The Watch Restored | Q031 |
| Q034 — A Village Still Working | Q031 |

### Dwarves (24 main, 16 optional)

Source: `Dwarves_1_20_Campaign.md`.

| Optional quest | Completion prerequisite |
|---|---|
| DW-O-S1 — The Cold Hearth | DW-M01 |
| DW-O-S2 — A Shepherd's Worry | DW-M02 |
| DW-O-S3 — Our Fathers' Names | DW-M03 |
| DW-O-S4 — A Forge Worth Keeping | DW-M05 |
| DW-O-S5 — The Last Harvest | DW-M06 |
| DW-D-S1 — Iron and Bread | DW-M09 |
| DW-D-S2 — Weight of the Mountain | DW-M10 |
| DW-K-S3 — The Price of Progress | DW-M11 |
| DW-D-S4 — Below the Waterline | DW-M12 |
| DW-K-S5 — An Apprentice's Measure | DW-M13 |
| DW-K-S6 — The Broken Crossing | DW-M14 |
| DW-K-S1 — The Halls That Endured | DW-M17 |
| DW-K-S2 — An Oath Between Peoples | DW-M19 |
| DW-D-S3 — The Watchtower Above | DW-M20 |
| DW-K-S4 — Beneath the Great Hall | DW-M21 |
| DW-D-S5 — The Mountain's Claim | DW-M23 |

### Aelari (18 main, 16 optional)

Source: `Aelari_1_20_NPC_Dialogue_Scripts.md`.

| Optional quest | Completion prerequisite |
|---|---|
| AE1-B01 — The Missing Press Frame | AE1-01 |
| AE1-B02 — The Orchard Ledger | AE1-03 |
| AE1-B03 — A Path for the Healer | AE1-04 |
| AE1-B04 — The Loose Flock | AE1-01 |
| AE1-B05 — Along the Old Ward Line | AE1-05 |
| AE1-R01 — A Bed at the Game Hall | AE1-07 |
| AE1-R02 — The Unmarked Spur | AE1-08 |
| AE1-R03 — What the Forest Provides | AE1-07 |
| AE1-R04 — Under the Slate Shelf | AE1-09 |
| AE1-R05 — The Ridgewatch Night Watch | AE1-09 |
| AE1-R06 — The Healer’s Round | AE1-10 |
| AE1-S01 — No Easy Climb | AE1-12 |
| AE1-S02 — A Table Below | AE1-12 |
| AE1-S03 — Carts in the Footlane | AE1-13 |
| AE1-S04 — The Proper Road | AE1-14 |
| AE1-S05 — The Water Gate | AE1-15 |

### Korrath (24 main, 16 optional)

Source: `Korrath_1_20_NPC_Dialogue_Scripts.md`.

| Optional quest | Completion prerequisite |
|---|---|
| K1-S01 — Highland Provisions | K1-01 |
| K1-S02 — The Shepherd's Loss | K1-01 |
| K1-S03 — Names in Stone | K1-03 |
| K1-S04 — The Forgotten Mine | K1-04 |
| K1-S05 — The Ridge Stalker | K1-06 |
| K2-S01 — The Lost Surveyors | K2-01 |
| K2-S02 — Teeth of the Mountain | K2-02 |
| K2-S03 — The Watcher's Burden | K2-03 |
| K2-S04 — Relics of the First Exile | K2-04 |
| K2-S05 — The Broken Bridge | K2-03 |
| K2-S06 — Guardian of the Deep | K2-06 |
| K3-S01 — The Families Left Behind | K3-01 |
| K3-S02 — The Elder's Trial | K3-02 |
| K3-S03 — Supplies for the Watch | K3-03 |
| K3-S04 — The Divided Household | K3-03 |
| K3-S05 — Sentinel of the Heights | K3-05 |

### Orc (42 main, 18 optional)

Source: `Orc_1_20_Quest_Catalogue.md`.

| Optional quest | Completion prerequisite |
|---|---|
| OR-O01 — The Last Hunt | OR-M01 |
| OR-O02 — A Smith's Promise | OR-M02 |
| OR-O03 — Beneath the Mountain | OR-M07 |
| OR-O04 — The Unbroken Warrior | OR-M08 |
| OR-O05 — Echoes of the Fallen | OR-M10 |
| OR-O06 — The Beast of the Ashen Plains | OR-M12 |
| OR-O07 — The Stoneworker's Legacy | OR-M15 |
| OR-O08 — The Mountain King | OR-M17 |
| OR-O09 — The Forgotten Garrison | OR-M19 |
| OR-O10 — A Mother's Vigil | OR-M20 |
| OR-O11 — The Shieldmaker's Challenge | OR-M16 |
| OR-O12 — Beneath the Ramparts | OR-M24 |
| OR-O13 — The Wild Thunderhorn | OR-M33 |
| OR-O14 — A Rider Without a Mount | OR-M29 |
| OR-O15 — The Warrior's Tournament | OR-M38 |
| OR-O16 — Beneath the Standing Stones | OR-M34 |
| OR-O17 — The Last Nomad | OR-M30 |
| OR-O18 — The Ancestral Blade | OR-M40 |

### Vaelari (30 main, 18 optional)

Source: `Vaelari_1_20_Quest_Catalogue.md`.

| Optional quest | Completion prerequisite |
|---|---|
| VA-O01 — Hunters of the High Shore | VA-M01 |
| VA-O02 — Nets Beneath the Lake | VA-M04 |
| VA-O03 — Pages of the Past | VA-M05 |
| VA-O04 — An Apprentice's Measure | VA-M01 |
| VA-O05 — A Garden Forgotten | VA-M02 |
| VA-O06 — Sanctuary of the Ancestors | VA-M07 |
| VA-O07 — Across the Cold Water | VA-M12 |
| VA-O08 — The Terrace Shrine | VA-M13 |
| VA-O09 — The Beast of the Lakeshore | VA-M14 |
| VA-O10 — An Unequal Apprenticeship | VA-M10 |
| VA-O11 — Instruments on the Wind | VA-M17 |
| VA-O12 — The Sky-Garden | VA-M11 |
| VA-O13 — The Arcane Tournament | VA-M24 |
| VA-O14 — Relics Gone Astray | VA-M22 |
| VA-O15 — Hands That Heal | VA-M23 |
| VA-O16 — Creatures Out of Place | VA-M24 |
| VA-O17 — Records of Home | VA-M22 |
| VA-O18 — The Forgotten Archive | VA-M25 |

### Vorrath (37 main, 18 optional)

Source: `Vorrath_1_20_Quest_Catalogue.md`.

| Optional quest | Completion prerequisite |
|---|---|
| VO-O01 — The Fisherman's Promise | VO-M02 |
| VO-O02 — Offerings to the Sea | VO-M04 |
| VO-O03 — The Coastal Predator | VO-M09 |
| VO-O04 — Beneath the Tide | VO-M09 |
| VO-O05 — The Broken Shrine | VO-M05 |
| VO-O06 — A Lantern in the Darkness | VO-M10 |
| VO-O07 — The Cliffside Hunter | VO-M16 |
| VO-O08 — A Pilgrim's Promise | VO-M17 |
| VO-O09 — The Forgotten Bell | VO-M12 |
| VO-O10 — The Healer's Burden | VO-M18 |
| VO-O11 — Beneath the Monastery | VO-M13 |
| VO-O12 — Against the Mountain | VO-M20 |
| VO-O13 — The Harbour Beast | VO-M27 |
| VO-O14 — The Last Pilgrimage | VO-M26 |
| VO-O15 — Treasures of the Deep | VO-M27 |
| VO-O16 — The Sacred Tournament | VO-M25 |
| VO-O17 — A Family's Prayer | VO-M28 |
| VO-O18 — The Forgotten Temple | VO-M30 |

### Halfling (40 main, 18 optional)

Source: `Halfling_1_20_Quest_Catalogue.md`.

| Optional quest | Completion prerequisite |
|---|---|
| HF-O01 — The Great River Race | HF-M01 |
| HF-O02 — An Invention Too Far | HF-M05 |
| HF-O03 — The Missing Recipe | HF-M01 |
| HF-O04 — The Riverbank Menace | HF-M09 |
| HF-O05 — Pippa's Treasure Map | HF-M04 |
| HF-O06 — A Merchant's Misfortune | HF-M10 |
| HF-O07 — The Deepway Delicacy | HF-M13 |
| HF-O08 — The Lost Cartographer | HF-M22 |
| HF-O09 — Pippa's Greatest Discovery | HF-M23 |
| HF-O10 — The Underground Angler | HF-M22 |
| HF-O11 — A Home Reclaimed | HF-M17 |
| HF-O12 — The Beast of the Hollow Ways | HF-M24 |
| HF-O13 — The Brightwater Invention Fair | HF-M28 |
| HF-O14 — Pirates of the Conflux | HF-M29 |
| HF-O15 — Secrets of the Smugglers | HF-M31 |
| HF-O16 — Pippa's Ultimate Treasure | HF-M38 |
| HF-O17 — A Merchant's Second Chance | HF-M27 |
| HF-O18 — Champion of the River | HF-M29 |

## Runtime handoff and verification

- Total: 369 quest concepts; 234 main and 135 optional. Each proposed optional gate refers to a main-story ID in the same racial catalogue. Human main-only prerequisite reachability was checked. Every other route retains its existing main-story order; full runtime reachability, hub traversal and XP are not yet verified.
- The Human compiler requires `Seven_Roads_Quest_Bindings.json` to agree with the manifest, but the binding registry is absent from Story main (404, also documented in MMO's December 18 alpha evidence). Obtain the current local registry and actual runtime catalogue before editing prerequisites; do not invent stable IDs or bypass the compiler's mismatch checks.
- MMO currently documents a 16-entry Active/Ready cap. Implement the level-aware five-entry admission cap on the server, then integrate corresponding quest-offer/accept feedback without overlapping the active quest UI work. Test the fifth/sixth acceptance, Ready entries, completion/abandon, old saves above cap, level 20/21 boundary, race separation, replay and concurrent objective credit.
- Re-export and validate stable quest and NPC IDs, prerequisite order, exact journal path, and XP budget against the existing `verify_covenant_alpha.py` contract. Add equivalent validation for Dominion once runtime data is available. No merge or deploy before review.
