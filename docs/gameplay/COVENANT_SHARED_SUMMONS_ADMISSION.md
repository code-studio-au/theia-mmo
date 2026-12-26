# The Covenant Calls — Q035 admission

The four-homeland export uses one summons (`theia.quest.human.launch.0035`)
and one briefing (`theia.quest.human.launch.0036`). The namespace comes from the
original story inventory. All four races use the same journal keys. Only
completion of the character's own finale unlocks Q035.

| Character | Required finale | Runtime ID | Summons bearer |
| --- | --- | --- | --- |
| Human | Q031 | `theia.quest.human.launch.0031` | Elara (`theia.people.elara`) |
| Dwarf | DW-M24 | `theia.quest.dwarven.launch.dw-m24` | Torven (`theia.covenant.torven`) |
| Aelari | AE1-18 | `theia.quest.aelari.launch.ae1-18` | Talan (`theia.people.ae-meal`) |
| Korrath | K3-08 | `theia.quest.korrath.launch.k3-08` | Dromak (`theia.people.k3-dromak`) |

The [validated editorial check](https://github.com/code-studio-au/theia-story/blob/2be62cfcf45cac68de36979dd1bb7beef3c4e807/Theia/Campaigns/quest_pipeline/covenant_20_40_final_crossfile_editorial_check_2026_12_17.md)
and [racial authoring pass](https://github.com/code-studio-au/theia-story/blob/2be62cfcf45cac68de36979dd1bb7beef3c4e807/Theia/Campaigns/Covenant_20_40_Authoring_Pass.md)
govern the handoff. The [shared dialogue](https://github.com/code-studio-au/theia-story/blob/2be62cfcf45cac68de36979dd1bb7beef3c4e807/Theia/Campaigns/Human_20_30_NPC_Dialogue_Scripts.md)
supplies Corven's identical letter. The Human IDs were checked against
`Theia/Campaigns/Seven_Roads_Quest_Bindings.json` in the sibling checkout.
[Story issue 1](https://github.com/code-studio-au/theia-story/issues/1) tracks
the runtime references in the authoring manifest.

## Export and play

`tools/covenant_campaign.py` checks the original Human route bindings.
The separate Seven Roads source draft lacks the three other finales.
`tools/covenant_homelands.py` verifies the last mandatory quest of each
route and its contact before upgrading the four-homeland catalogue. The
exporter moves Q035's first source action into acceptance at that contact.
The offer displays the [local acknowledgement](../../content/zones/covenant/campaign/summons.json)
and the common letter. The character then travels to the quay, registers with
Amabel Cross and confirms the briefing. Stages 2–4 retain their IDs.
Q036 requires shared Q035 completion alone. Human Q032–034 remain optional.
Other races have no dependency on Cassian, a warrant or Human completion.

## Authority and compatibility

- Quest schemas 6 and 7 accept an optional `race_finales` object keyed by
  `human`, `dwarf`, `aelari` and `korrath`. Each value names a distinct
  quest. The registry checks every edge for missing definitions and cycles,
  and subset compilation includes all four closures. Ordinary `prerequisites`
  still require every entry. A gated quest additionally requires the one
  selected finale. Optional `race_acknowledgements` uses the same four keys.
- Each finale's turn-in NPC offers the letter. The server resolves the race
  from the saved Sidekick appearance on the owned character. A missing or
  unsupported race leaves gated quests unavailable. Visiting another capital
  or finishing another route cannot change the binding.
- The private schema-6 journal observation uses QJ02 with a one-byte homeland
  code. Schema 7 uses QJ03, preserving codes 1–4 and adding 5–8 for Orc,
  Halfling, Vaelari and Vorrath. Zero still means unknown. An optional
  `alliance` restricts a quest to `covenant` or `dominion`. The two
  [Ashen Reach visits](../../content/zones/covenant/CONTINENT.md#visit-ashen-reach)
  use the latter. The summons retains its four finale contacts and stays
  unavailable to Dominion characters. The client derives markers and
  offers from the committed observation.
  QK01 requests cannot send a race or claim completion. The router checks the
  open contact, actor, range and eligibility. The store locks the character and
  journal, restores the saved progress and rechecks eligibility in the same
  transaction as the receipt. Turn-in and XP remain atomic across retries.
- Quest schemas 1–5 retain QJ01 and the original prerequisite semantics.
  No race is written to journal snapshots. A new catalogue digest requires a
  matching client, server and world package. A character with the old Human
  catalogue stays on that version. Loading it with the new digest fails
  closed and leaves the original save readable. **No automatic migration**.
  Keep existing realms and saves pinned until a separate migration has
  rehearsed active stage 1, later progress, completed records, reward receipts
  and rollback against a backup. Do not reset journals to install this change.

## Linux qualification on 18 December 2026

Applied the export transformation to an isolated copy of the 192-quest
Frontier revision 16 package. The Rust gameplay validator accepted manifest
21. `review_quest_update` found one changed quest (Q035 v1 to v2), 191
unchanged quests and zero version warnings. The quest catalogue advanced
from revision 5 to 6.

| Quest catalogue | SHA-256 of exact JSON bytes |
| --- | --- |
| Previous | `912300598db71de4b4e44d68c0315cd095a64aced024e9647fcab95db14fec62` |
| Candidate | `5fc47ed10bf303e4b20fb7e85dbdfcc56957a1a6ca9ebdef8dc00488e8e2c7ba` |

`tools/qualify_covenant_quests.py --homelands` ran the release server
example against separate disposable PostgreSQL clusters. Each character
completed Q035 and Q036 at 9,650 XP and recovered the same journal, bag and
XP after a database restart and fresh process.

| Route | Homeland quests | Shared | Completions after restart |
| --- | ---: | ---: | ---: |
| Human | 34 | 2 | 36 |
| Dwarf | 40 | 2 | 42 |
| Aelari | 34 | 2 | 36 |
| Korrath | 40 | 2 | 42 |
| Human mandatory only (`--route main`) | 19 | 2 | 21 |

The core tests cover all four pre-finale denials, foreign finales, wrong
contacts, missing race, restore and ordinary prerequisites. Wire tests cover
malformed and spoofed requests. All 22 PostgreSQL journal contracts passed,
including reconnect, duplicate requests with a nonzero test reward and
catalogue mismatch. The real Q035 and Q036 grant zero XP.

The driver shortcuts travel and exercises the server router directly. This
run did not rebuild terrain, qualify native UI, test a deployed save migration
or publish a realm. Q037 is outside this catalogue.
