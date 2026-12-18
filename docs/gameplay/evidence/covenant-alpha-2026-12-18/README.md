# Covenant Alpha export and playthroughs · 18 December 2026

P3-11/12. The Linux candidate uses MMO base `3892047d` plus this change,
[Story inputs at 9c743cd](https://github.com/code-studio-au/theia-story/tree/9c743cd41c0f66506ab489aa6c5da897f9e9932d)
and a local R16 terrain and asset library. The [editorial review](https://github.com/code-studio-au/theia-story/blob/b0ac6e27e75a96be207269b46fb607939f1d9d74/Theia/Campaigns/Human_Alpha_R16_Editorial_Review_2026-12-18.md)
covers all 36 Human handoffs and the four-zone selection of exported text. The
[export audit](export-text.json) records 28 file digests and 113,298 JSON
string values. The [route report](checks.json) records manifest and quest
digests, Story comparisons, progression and independent restart receipts.
The audit root is relative to the checkout. Raw captures and build outputs
stay local. No client, realm or character migration was published.

## What the server proved

| Saved race | Required homeland | Optional | Shared | Required run | Full route |
| --- | ---: | ---: | ---: | ---: | ---: |
| Human | 19 | 15 | 2 | 21 | 36 |
| Dwarf | 24 | 16 | 2 | 26 | 42 |
| Aelari | 18 | 16 | 2 | 20 | 36 |
| Korrath | 24 | 16 | 2 | 26 | 42 |

All eight fresh characters reached level 20 at 9,650 development XP and
restored their state after PostgreSQL restart. The required runs skip every
optional quest. The local finale contact delivers Q035 for the saved race.
All four routes proceed to Q036. Core and wire tests also cover missing and
foreign races, incorrect contacts, owner-only state and premature requests.

A separate Human main run and two opposing 192-quest catalogue runs bring
the total to eleven distinct simulation epochs. Both catalogue runs
exercised seven retry answers. The journals retain opposite answers at 13
decisions. The verifier checks the quest file on play and reload, actor
IDs, prerequisite order, kill and quest XP, fixed token receipts, objective
counts, quest versions and the journal and inventory restart receipt.
The catalogue runs use saved Human appearances. Only the independent
homeland runs establish racial admission.

The verifier now compares every successful NPC action in the play log
with the saved objectives, including repeated uses of a line. Each full
catalogue logged 340 successful actions across 339 distinct interactions.
Together they cover 352 distinct interactions, including all 299 campaign
interactions. The Human required run logged 70. Dialogue counts exclude
retry attempts and do not certify the appearance of the client UI.

The driver accelerates travel and uses development combat and inventory.
On the preceding build with identical terrain and travel data, controller
tests walked 278 roads (103,462.3 m each way), 110
additional routes and approaches to 584 speakers, ten markers and five
escorts. Six travel tests passed. These checks leave continuous native
travel, party play, legacy saves, balance and hosted recovery open.

## Source and lore findings

- The 148 homeland quests match the four Story registers by reference,
  title, required status and 296 offer/return roles. K2-05 uses Tarek Oss
  as Urodan's messenger. Two shared references bring the campaign to 150.
  Keep the 42 local jobs separate. All 584 dialogue posts have placements.
  The 299 campaign conversation objectives have matching gated choices.
- Human Q001–036 map 144 authoring actions in order, including Q035
  delivery at acceptance. Two Q014 actions share a stage. Q015 and Q034
  each map a decision to two alternatives. The 15
  homeland planning cards and both Tidehold cards exist. All 43 actors in
  the dated reconciliation match their recorded positions. A 44th actor,
  the approved petition writer Halden at (10325, 9754), supplies Q025
  practice testimony. The creator confirmed all 17 profiles and this
  separate role. He supplies no Q022 evidence. Q027 depends on Q022 alone.
- Millhaven preserves the limited evidence for healing. At Stoneford the
  conflicting dates concern the same warehouse, and an authenticated copy
  supports the authorised interview. Q013 still uses an interaction.
  At Valecrown Q021 now ends at Mara, who offers Q022. The arrest remains
  a surface encounter. At Tidehold the letter and briefing preserve the
  distinction between the monarchy and the alliance's limited authority.
- The pre-review export returned ten matches, including repeated map and
  area text. Updated resident, city and recovery-wagon text removed the
  obsolete service. The rebuilt export returned zero matches for that
  service or the guarded revelations. The local JSONL inventory includes
  IDs and repeated values. Images, runtime-only UI, all conditional prose
  and creator approval remain outside the automated audit.
- A separate review of 3,062 selected strings found two local Millhaven
  bounties with obsolete scope. The full realm has 20 regions and 34
  authored boss groups. The ordinary enemy selector excludes road wolves.
  Vessa's two offers and objective labels now describe the realm-wide
  selectors. The full-realm audit detects three obsolete phrases in
  [revision 7](https://github.com/code-studio-au/theia-mmo/tree/5fa6697da9c45e7c5d3b00c7c2abb5b58eddc2e8/docs/gameplay/evidence/covenant-alpha-2026-12-18)
  and zero in revision 8. The historical seven-region build is unchanged.
- Across 35,965 files in the two prepared exports, only the quest catalogue
  and two export reports differed. The diff covers those four strings,
  catalogue revision, derived checksums and sizes, and two local paths.
  No quest version, reward, prerequisite, actor or terrain changed.
  The rebuilt navigation cache matched all 66,726 field homes. All eleven
  play and restart pairs in this report used revision 8.
- Quest revision 7 versus the previous local revision 5 has three presentation
  changes (Q012, Q013 and the S4 wagon job) and three gameplay changes
  (Q021, Q025 and Q035). The version review reported zero issues. Active
  older journals still require compatibility review before deployment.

## Beta baseline

All eight homeland registers contain 369 distinct quest references and 738
contact slots. The Human manifest through Q091 has 70 ordinary prerequisite
links to earlier entries. This structural check excludes race variants and
cannot certify narrative continuity or other races' level 20–40 dependencies.
The candidate covers 150 of 497 identified campaign concepts through 40,
296 of 738 homeland endpoint slots and 19 of 39 level gains. No race was
demonstrated through level 40. Beta acceptance needs a separate review.

## Reproduction on a prepared workstation

Use the [continent setup](../../../../content/zones/covenant/CONTINENT.md)
and matching release editor, server, client and navigation binaries. Set
`STORY` to the pinned checkout and `SOURCE` to a folder containing its
Human authoring manifest and the local `Seven_Roads_Quest_Bindings.json`.
The latter is **absent from Story main**. This run used the existing local
file with SHA-256 `40c85ad31000312ee0f3599e982a391b7338188c9303536aab73c8feedb28de1`.
A clean checkout alone cannot reproduce this export. Use a new draft name
and fresh output paths. The field cache pin comes from the server bake.

```bash
OUT=$(mktemp -d)
D="$PWD/build/covenant-realm/covenant-crowns/alpha_review_20261218"
python3 tools/covenant_campaign.py --story "$SOURCE" --output "$OUT/campaign" --draft-only
python3 tools/prepare_covenant_continent.py --campaign "$OUT/campaign" --name alpha_review_20261218
python3 tools/audit_covenant_alpha_export_text.py "$D" --full-realm \
  --report "$OUT/export-text.json" --inventory "$OUT/editorial-text.jsonl"
cargo run --locked -p theia-network --example validate_gameplay -- "$D/playtest/world/gameplay/gameplay.manifest.json"
target/release/theia-server --prepare-field-routes "$D/playtest" | tee "$OUT/bake.log"
PIN=$(sed -n 's/^THEIA_FIELD_ROUTES_SHA256=//p' "$OUT/bake.log")
cargo build --locked --release -p theia-server --features quest-playthrough --example covenant_quests
routes=(--realm "$D" --verified-routes "$D/playtest/field-routes.bin" --routes-sha256 "$PIN")
python3 tools/qualify_covenant_quests.py "${routes[@]}" --homelands --output "$OUT/homelands"
python3 tools/qualify_covenant_quests.py "${routes[@]}" --homelands --mandatory-only --output "$OUT/mandatory"
python3 tools/qualify_covenant_quests.py "${routes[@]}" --output "$OUT/catalogues"
python3 tools/verify_covenant_alpha.py --realm "$D" --story "$STORY" --runs "$OUT" --report "$OUT/checks.json"
THEIA_COVENANT_PACKAGE="$D/playtest" cargo test --locked --release -p theia-nav-bake \
  --test covenant_road --test covenant_travel -- --ignored --nocapture
```

## Linux client checks

Each session used a new local OIDC account, character, PostgreSQL server
and Renet connection. Xvfb provided a private 1280×800 display. The Bevy
Vulkan renderer used Mesa 26.3.2 llvmpipe, LLVM 21.1.8. Synthetic X11
input operated the interface. The selected positions are initial
checkpoints. The following four revision 7 sessions entered play, opened
the map and stayed connected. Local captures were visually inspected.

| Zone | Result |
| --- | --- |
| Millhaven | Saw Elara and the marker, accepted Q001 and received the first credit from Darian. A subsequent run visited all four Q001 contacts, returned to Elara for 100 XP and accepted Q002 at Darian. |
| Stoneford | Rowan appeared and greeted the character. The local copy errand was available and Q012 was hidden. |
| Valecrown | Mara appeared and offered the optional Q025 exercise. The gated Q022 offer was hidden. |
| Tidehold | Corven appeared with his greeting. The fresh character saw no Q036 offer. |

The extended `--opening-handoff` check starts at Elara. It walks to Darian,
Anwen, Brenna and Elara, checks that Q002 is hidden during Q001, then walks
back to Darian after turn-in. It requires saved objective counts in the
client journal, the XP grant and an active Q002. Screen coordinates alone
cannot prove visibility. Interrupted sessions do not count as a pass.

One revision 8 run completed Q001 and recorded 100 XP before interruption.
A separate replay stalled at (5751.33, 8510.93) just west of the prop
centred at (5753, 8511). The straight approach depended on where the
previous key release landed. The driver now crosses the clear lane five
metres south of Brenna and walks back north. The client still uses normal
movement and collision. A timeout reports the position and held key.
See the PR for the result of the final repeat.

**Visibility issue on revision 8.** At approximately (5739.69, 8491.60)
facing north with a 12° camera pitch and 13.89 m distance, foreground
scenery obscured Anwen's model. The nameplate, greeting and interaction
still worked. A fresh approach from (5736, 8492) showed her model and
greeting, offered optional Q008 and withheld gated Q003. Inspect both
angles when adjusting placement or camera occlusion.

The nearby tavern (scenery 80044, centred at X 5743.44, Z 8508.64)
is marked decorative. The exported mesh intersects the projected lines
from the nominal eye to the player and to Anwen at feet, torso and head
height. From the western checkpoint those lines clear the tavern. This
identifies a likely source of the obstruction. Test camera clearance there
without changing the approved speaker position. Keep NPC interaction
acceptance open until all campaign contacts have been reviewed in play.

```bash
client=("$D/playtest" "$D/map" --binaries "$BIN" --routes-sha256 "$PIN")
python3 tools/qualify_covenant.py "${client[@]}" --opening
python3 tools/qualify_covenant.py "${client[@]}" --opening-handoff
python3 tools/qualify_covenant.py "${client[@]}" --checkpoint 5736 8492 --contact theia.people.anwen
python3 tools/qualify_covenant.py "${client[@]}" --checkpoint 7953 9547 --contact theia.covenant.correspondent
python3 tools/qualify_covenant.py "${client[@]}" --checkpoint 10329 9774 --contact theia.people.mara
python3 tools/qualify_covenant.py "${client[@]}" --checkpoint 12936 8505 --contact theia.people.corven
```

`BIN` holds the matching client, server, art and gameplay validator.
The initial revision 7 opening run omitted the optional cache pin.
The creator separately reported travelling through all Covenant zones on
17 December without completing any quests. The build and platform are unknown.
Windows client visibility, GPU performance, native transitions, full
dialogue playback, reconnect during conversations and a complete journey
through Q036 remain open. The Human required run equipped a training
weapon and recorded four kills without dying. Each full Human catalogue
run recorded 127 kills and four successful respawns outside the required
Human itinerary. These results do not establish encounter balance.
