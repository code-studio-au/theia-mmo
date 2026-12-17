# Seven Roads campaign draft

The local Human route starts with **Elara** in Millhaven at **1325, 3635**.
Accept *Before the Next Caravan*. Follow the west lane to Darian, then speak
to Anwen and Brenna. Return to Elara to finish the watch report. Scroll the
conversation if the contact has several offers.

| Campaign references | Route | Playable work |
| --- | --- | --- |
| Q001–008 | Millhaven | Join the watch, check the western road, help at the healing house and find the delayed caravan. Q005–008 are optional. |
| Q009–017 | Crowsack Yard, Stoneford and Greyfall | Check the cargo and seal, follow the freight road, compare three records and take evidence back to Elara. Q014–017 are optional. |
| Q018–026 | Valecrown | Check Mara’s sources and the garrison records. Q023–026 are optional. |
| Q027–034 | Valecrown and Millhaven | Protect the witness, secure the exits, defeat Sorn and report Cassian’s arrest. Aldren commissions the return to Elara. Q032–034 are optional. |
| Q035–036 | Tidehold | Accept the summons from Elara after Q031. Turn south off the freight road near Long Rein, register with Amabel and attend Corven’s briefing. The provision depot assignment is the stopping point. |

The seven other entries are DW-M01, DW-M02 and DW-O-S4 at Orndal and Old Mine,
AE1-B02 and AE1-B03 near Boughstead and AE1-R02 and AE1-R04 around Ridgewatch.
These are individual encounters, with DW-M01 required for DW-M02. This build
has no race-specific admission check. The shared summons currently follows
only the Human finale.

## How to update the draft

This page covers the earlier Human source draft. The four-homeland export
uses [shared Q035 admission](../../../../docs/gameplay/COVENANT_SHARED_SUMMONS_ADMISSION.md)
at each race’s finale contact.

The [story campaign](../../../../../theia-story/Theia/Campaigns/CURRENT_HUMAN_CAMPAIGN.md)
defines the narrative. Its [reviewed reservations](../../../../../theia-story/Theia/Campaigns/Seven_Roads_Quest_Bindings.json)
supply IDs, titles and prerequisites. Preserve the IDs if a title changes.
The compiler checks the R9 quest fingerprint, reservations, titles, prerequisites
and stage counts. Review the narrative, speaker assignments and actual evidence
for every changed task. A source description can change without changing its ID.

The five local scripts contain the giver, turn-in contact, summary and ordered
actions. [Contacts](contacts.json) supply appearances, names, greetings and
positions. [Locations](locations.json) supply map labels and target bounds.
The [compiler](../../../../tools/covenant_campaign.py) records the mapping from
each source action to its exported objectives in `campaign-bindings.json`.
No game process needs a checkout of the story repository.

The 32 R9 jobs remain independently playable. *The Freight Yard Receipt*,
*The Quarry Consignment* and *A Shift Overdue* distinguish the older jobs from
Q011, Q012 and Q014. No local job unlocks a campaign stage. No conversion of
existing character saves was tested.

## Local build and checks

Start with the prepared R9 editor realm and assets described in the
[region guide](../README.md), the sibling story checkout and the development
SDKs. Use a fresh destination for each build. `--starts` also exports the
eight alternate arrivals. The default output is `build/covenant-realm/seven-roads-story`.

```sh
cargo build --release --locked -p theia-zone-editor -p theia-nav-bake -p theia-server -p theia-client
python3 tools/covenant_campaign.py --starts
python3 tools/play_covenant.py --fullscreen --window-size 3440x1440
python3 tools/play_covenant.py --realm build/covenant-realm/seven-roads-r9
```

Run the following from the MMO checkout. The result directory must be new.
Each playthrough uses a private, temporary PostgreSQL cluster. No hosted
account or live connection string is required.

```sh
cargo build --release --locked -p theia-server --features quest-playthrough --example covenant_quests
python3 tools/qualify_covenant_quests.py --output build/quest-runs/first
realm=build/covenant-realm/seven-roads-story
THEIA_COVENANT_PACKAGE="$realm/playtest" cargo test --release --locked -p theia-nav-bake --test covenant_road --test covenant_travel -- --ignored --nocapture
python3 tools/qualify_covenant.py "$realm/playtest" "$realm/map" --opening
PYTHONPATH=tools python3 -m unittest test_covenant_campaign
```

The [simulation runner](../../../../apps/server/examples/covenant_quests.rs)
seeds the development equipment, travels directly between targets, issues
server interactions, fights, takes loot and checks each turn-in. It compares
inventory, journal and XP in another process after restarting PostgreSQL.
The main route omits optional work. Two complete runs take opposite valid
answers in Q015 and Q034 and try each incorrect answer before the accepted
response. The controls test separately walks roads in both directions. The
client check uses a private X11 display, login and real input.

## What the first pass represents

- The export contains 75 quests, 230 stages, 244 objective definitions, 245
  speaking contacts, 58 areas and 86 landmarks. Alternative objectives need
  separate runs. Q014 keeps the tally and report together at turn-in so the
  server can check and consume the item. Five new pickups use the inventory.
- Q009, Q016, Q026, Q027 and Q030 require their named enemy groups. The
  remaining predator objectives and AE1-B03 use broad kill categories.
  Their map markers suggest where to hunt. Credit can also come from elsewhere.
- The caravan and rescue sequences use checkpoints, dialogue and combat.
  They do not move those characters alongside the player. The earlier
  Millhaven ranger escort retains its moving route.
- Greyfall uses the pit head. The Hidden Passage uses a shared guard court.
  The arrest and witness scenes use dialogue. There is no private instance,
  cinematic or persistent world change for those choices. Tidehold is a
  provisional dock district with static boats and walkable shallows.
- XP uses the current development thresholds across the 19 required homeland
  quests, with 75 XP per additional side quest and zero for the two transition
  quests. The level-20 cap can reduce any grant. Rewards, difficulty, release
  compatibility, multiplayer playthrough and narrative acceptance remain open.
