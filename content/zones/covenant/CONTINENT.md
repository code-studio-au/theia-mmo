# The Covenant Realm

## Enter the world

On the prepared Linux workstation, run one command from the MMO checkout.
Each play session starts a fresh local character. The shared map, quests
and population are the same at each start. Allow around two minutes for a
cold start on the test workstation, plus time for the client to load the
scene. Preparing a new arrival for the first time adds an editor export.
Use the starter location for your chosen race to meet the first quest giver.

```sh
python3 tools/play_covenant.py --full --fullscreen --window-size 3440x1440
python3 tools/play_covenant.py --full --start orndal
python3 tools/play_covenant.py --full --start first-highlands
python3 tools/play_covenant.py --full --start boughstead
python3 tools/play_covenant.py --full --start tidehold --fullscreen --window-size 3440x1440
python3 tools/play_covenant.py --full --start valecrown --fullscreen --window-size 3440x1440
python3 tools/play_covenant.py --full --editor --start tidehold
```

| Level 1 start | First contact and east/south coordinates | Opening quest | Main | Optional |
| --- | --- | --- | ---: | ---: |
| [Human](campaign/README.md) · `millhaven` (default) | Elara (5767, 8521) | Before the Next Caravan | 19 | 15 |
| Dwarf · `orndal` | Borin (6013, 6620) | A Hold in Decline | 24 | 16 |
| Korrath · `first-highlands` | Urodan (5576, 2523) | A Keeper’s Duty | 24 | 16 |
| Aelari · `boughstead` | Talan (6065, 11424) | Before the First Hunt | 18 | 16 |

Each homeland start selects the corresponding Sidekick preset. Use
`--race human`, `--race dwarf`, `--race korrath` or `--race aelari` to
override the appearance. The four itineraries share a journal catalogue.
Players can visit other homelands and help with their quests. Starting
in a capital leaves earlier quest prerequisites intact.

In quest schemas 6 and 7, receive Q035 from the contact who closes your
own homeland's main story. Human characters can follow the Crownway to
Valecrown, leave by the east gate and take
the Embassy Highway towards Tidehold. Present the summons at the High Ruler’s
office. The new coast supersedes the provisional Seven Roads directions.
Choosing either city as a start gives you the same fresh journal.

The character starts facing north. In Tidehold, turn right and follow
the banners east through the Hall of the Four Delegations to the piers.
In Valecrown, turn south to enter the palace. The Hall of the Crown is
straight ahead on the central aisle.

Omit `--full` to return to [Seven Roads](README.md). Both drafts have their
own world identity and start packages. The launcher release and hosted
characters are independent of this local build.

## Visit Ashen Reach

The Dominion expedition lands on the **southeastern peninsula** east of
Sylvaren and south of Anchor Marches. Region 21 occupies about 3.47 km²
of formerly unassigned land on the same 16 km map. Start a local visit with

```sh
build/blender-tools/bin/python tools/play_covenant.py --full --start ashen-reach
```

The landing defaults to an Orc. Other visiting presets are `--race halfling`,
`--race vaelari` and `--race vorrath`. The local start stands in for the
crossing from the Dominion continent. The two visits have provisional
playtest IDs and award zero XP. The 20–25 and 25–30 chapter bands guide
the story. This build has a level 20 cap and applies no additional level
gate to the two visits.

Walk within **3 metres** of a contact. Right-click the character, overhead
name or quest marker to talk. Left-click selects the contact and shows a
prompt. **F** talks to the selected contact or, with no selection, the
nearest one. **Esc** closes dialogue and a second press clears selection.

1. **A Watch Without Wagons** begins with the purser at **9346, 14816**.
   Follow the beach northeast to the winch keeper at **9384, 14778**.
   Choose the lift ride, then follow the plateau road into the south gate.
   Speak to the captain at **9542, 14484**. Follow the lanterns east from
   the fork to the spotter at **10266, 14170**. The spotter describes the
   change of watch at the Covenant garrison. Report to the captain and
   return to the purser using the upper winch keeper.
2. **The Second Haul** unlocks after the first turn-in. Follow the ore
   carts at the north fork to the Dominion-owned ancient quarry. Copy the
   tally from the surveyor at **10252, 13770**, recover the slip by the
   broken cart to the northeast and read it in the backpack. The captain
   collects the slip on turn-in.

The Dominion staffs the landing, lift, camp, lookout and quarry. Its
guards, dockhands, smith and quarry crew offer local dialogue. The
Covenant garrison at **10018, 13308** has five Human NPCs and no required
player presence. The server uses the saved character race for both
expedition offers. Covenant visitors can explore and talk to residents.
The coastline remains visible to everyone. Only Dominion characters see
the six expedition landmarks, hover boundary and Ashen Reach minimap title.
Until the journal identifies the character, the map shows public labels.
The lift transfers passengers between static stations. The watch change
is narrated. Guard combat, territorial capture, an escort and a voyage
between continents are outside this slice.

## Explore the capitals

**Valecrown** occupies H3 on the Royal Approaches around **10332, 9764**.
Follow the farm road past the travellers’ tents and through the gatehouse.
The outer ward has stables, a market, a garrison and training grounds.
The inner ward holds the Kingsguard, formal gardens, fountains and lily pools.
Walk into the Hall of the Crown to see Aldren. Four furnished rooms flank
the public hall, including the Privy Council and the Envoys’ Chambers.
The walkable palace is on one level. The upper towers and roof are scenery.

**Tidehold** occupies S1 on the eastern coast. The Hall of the Four
Delegations links four quarters. Visit the Korrath Witness Court, the
Kar Durn Anchor Works, the Heartlands Parade and the Aelari Lantern Court.
Follow the avenue east through the market to the stone promenade at
**13144, 8512**. Seven piers reach into the basin. The fleet includes five
flagships, five merchant ships, eight cutters and sixteen small boats.
The ships are static scenery. The piers are walkable.

| District work in this export | Valecrown | Tidehold |
| --- | ---: | ---: |
| Scenery placements | 5,270 | 10,530 |
| New speaking residents | 29 | 35 |
| Static collision boxes | 738 | 1,157 |
| Placed lights | 10 | 158 |

**Kar Durn** (`--start kar-durn`, D3) opens at the Great Gate.
The public aisle leads to the thanes in the Great Hall. Cross it to
find the custody ledger and works offices. Beyond the audience floor
the North Gallery carries freight under the ridge. The city uses
roofed rooms in the same surface world. It has 6,244 district placements.

**Drom Kar** (`--start drom-kar`, K3) holds public hearings under the
long roof. Follow the aisle past the ring to Dromak. The Ancestral
Archive and Hall of the Oath of Keeping occupy opposite wings. The
remembrance court and highland infirmary stand outside the hall.
The district uses 6,825 placements.

**Sylvaren** (`--start sylvaren`, A3) has two routes through the court
district. The high walk rises 6.4 m over the lower market road. Follow
the central approach into Seralyth’s Court or visit the petitions chamber
and the chamberlain on the cross aisle. The district uses 6,826 placements.

## Realm coverage

Revision 17 adds six landmarks to revision 16's 192, bringing the realm
to 198 landmarks across 21 regions. See the [walkthrough
and zone-by-zone findings](REVIEW.md) for what changed, how to find
the new jobs and where the world still needs attention. The nine outlying
districts are Karvek, Village Commons, Forward Camp and the six shared
regions from Freightworks Basin through Screening Wilderness. S8 includes
the Guardian Field Station. Roadside supply posts, civic planters, rock
faces, woodland edges and undergrowth extend the district work.
Of 67,494 proposed independent field homes, the editor admitted 66,726.
It assigned patrols to 57,119 of 57,142 enemies and 9,576 of 9,584 animals.
These figures exclude authored encounter groups.

The original 584 speaking posts use the animated Sidekick player rigs. They
include 270 Human, 126 Aelari, 103 Dwarf and 85 Korrath appearances. Ashen
Reach adds 17 Dominion and five Covenant posts for 606 total. Travelling
characters can appear at successive posts. Animals and nonhumanoid
creatures keep species-specific art. Later shared regions still use
playtest encounter levels.

## Quest scope

The story registers in the sibling theia-story repository supply titles,
order and speakers. The level 1–20 itineraries cover 148 of the 192 Covenant quests,
including the seven regional prototypes updated in place. Q035 and Q036
are [shared by all four races](../../../docs/gameplay/COVENANT_SHARED_SUMMONS_ADMISSION.md)
in both R17 and the reviewed R16 gameplay revision 8. The older `frontier`
source export with gameplay revision 5 retains its Human-only gate. The remaining entries
include local jobs from Seven Roads and ten new optional jobs. Main quests alone award enough XP
to reach the local level 20 cap of 9,650. Encounter and optional quest
XP can bring a character to the cap earlier.

Each export records prerequisites, objectives and staging notes in
`campaign-bindings.json` and contact and encounter positions in
`homeland-sites.json`. These are playable adaptations. Some escorts,
repairs, rituals and timed waves use conversations, area checkpoints,
pickups or staged fights. Travellers use fixed posts. The scripts do
not implement persistent town changes, a separate underground region,
or every story equipment reward. The four new walking companions are separate
from the 148 opening quests. They pause if you fall more than 10 m behind.

## View distance

In the full realm, changing **Graphics → View Distance** adjusts the world
camera’s exponential-squared fog and the ranges used to draw scenery.
Nearby hides distant geometry sooner. Maximum keeps the skyline and ships
readable across the harbour. Small objects have shorter ranges than towers.
The portrait camera is independent. The seven-region build retains its
previous haze.

| View distance | Terrain radius in 128 m chunks | Fog density | Loaded scenery instances at the harbour review camera |
| --- | ---: | ---: | ---: |
| Nearby | 4 | 0.00315 | 4,592 |
| Far | 8 | 0.00175 | 7,090 |
| Maximum | 15 | 0.00125 | 8,473 |

These counts come from the same camera at **13218, 106, 8391** looking
at **12985, 14, 8495**. Frame rate requires a separate measurement.
The client and Zone Studio use a larger triplanar rock pattern and
elevation bands on steep continental slopes. The rock pattern repeats on
tile boundaries and uses the mesh elevation to keep the bands aligned.

## Local survey on 17 December 2026

The review used the exported population and scenery origins. A contact
is a speaking post. Field homes exclude camps, quest encounters and
other group spawns. Each row covers an entire region, including its
settlements. Offshore scenery and other origins outside the 20 masks
are excluded from these rows.

| Region | Main settlement or station | Scenery | Contacts | Field enemies | Wildlife | Quest starts | Road sample R15 → R16 (m) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| H1 | Millhaven | 50,468 | 46 | 6,826 | 968 | 32 | 199 → 199 |
| H2 | Stoneford | 66,065 | 38 | 8,112 | 1,135 | 11 | 374 → 374 |
| H3 | Valecrown | 41,424 | 83 | 7,601 | 1,227 | 16 | 946 → 484 |
| D1 | Orndal | 36,361 | 30 | 2,246 | 284 | 16 | 610 → 307 |
| D2 | Karvek | 19,499 | 15 | 786 | 175 | 14 | 1,176 → 481 |
| D3 | Kar Durn | 22,046 | 41 | 809 | 176 | 13 | 1,193 → 435 |
| K1 | Village Commons | 18,473 | 18 | 1,018 | 229 | 15 | 930 → 375 |
| K2 | Forward Camp | 20,679 | 21 | 1,399 | 352 | 13 | 1,481 → 467 |
| K3 | Drom Kar | 23,482 | 34 | 1,032 | 234 | 13 | 965 → 472 |
| A1 | Boughstead | 54,078 | 29 | 4,870 | 725 | 13 | 141 → 141 |
| A2 | Ridgewatch | 69,106 | 42 | 7,787 | 1,209 | 14 | 1,461 → 486 |
| A3 | Sylvaren | 35,124 | 38 | 1,739 | 399 | 12 | 1,302 → 397 |
| S1 | Tidehold | 18,362 | 41 | 1,039 | 248 | 2 | 997 → 454 |
| S2 | Border Pass | 47,843 | 26 | 7,245 | 1,130 | 2 | 623 → 365 |
| S3 | Freightworks Basin | 11,585 | 15 | 833 | 197 | 1 | 1,084 → 419 |
| S4 | Chainworks Scar | 13,000 | 13 | 665 | 162 | 1 | 892 → 340 |
| S5 | High survey camp | 10,823 | 13 | 510 | 114 | 1 | 529 → 243 |
| S6 | Delegation Reach | 6,201 | 13 | 219 | 55 | 1 | 490 → 249 |
| S7 | March outpost | 20,445 | 14 | 1,384 | 319 | 1 | 700 → 383 |
| S8 | Guardian Field Station | 18,590 | 14 | 1,012 | 244 | 1 | 847 → 434 |

The last column reports the longest measured straight-line distance from
a road sample to a speaking post or map landmark. Measurements use the
midpoint of each road section up to 20 m long. This includes nearby sites
across a zone boundary. Hills, fences and actual walking distance can make
the trip longer. A quest counts once where its giver stands, even if the
objective lies in another zone.

## Rebuild and check

The local inputs include the reviewed 20-zone heightmap ZIP on the Desktop,
the gentle master in `build/covenant-seven-gentle-v2`, the R9 and story
builds in `build/covenant-realm`, the licensed Synty libraries and the
headless Python asset conversion environment. The tools check both terrain
hashes. The editor, navigation baker, server and client use release binaries
in `target/release`. Generated packages and licensed originals stay local.

Use a fresh draft name under `build/covenant-realm/covenant-crowns` to
preserve an existing export. The following example uses `review1`.

```sh
python3 tools/prepare_covenant_continent.py --name review1
python3 tools/prepare_covenant_continent.py --name review1 --start tidehold --start valecrown
python3 tools/play_covenant.py --realm build/covenant-realm/covenant-crowns/review1 --start tidehold
```

The default name is `covenant_r17`. The existing terrain directory supplies
the baseline. Each new realm stores its own peninsula edits in `terrain/`.
For a terrain revision use a fresh `--root` throughout the build. Use
`--draft-only` and later `--export-only` for a separate editor review.
Alternate starts are exported through the editor and checked against the
base draft. Only spawn may change. Byte-identical runtime height and
navigation files, terrain meshes and creature models may share disk blocks
within a build. Treat exports as
immutable and edit a copy of the source through Zone Studio.

The old coordinate frame moves **4,442 m east and 4,886 m south** without
stretching. North is negative Z. The master grid covers 16 × 16 km at
2 m spacing, including water. The editor blends the crop perimeter, grades
roads and city sites and cuts the S1 basin. The coastline check covers
the original mask outside the harbour works. `terrain/survey.json` records
the height and mask checks. Each draft includes a chart, `walks.json`,
`districts.json`, the editor command log and `playtest/population-export.json`.

For Rust controller tests, set `THEIA_COVENANT_PACKAGE` to the absolute
`playtest` directory and run the ignored `covenant_road` and
`covenant_travel` integration tests in `theia-nav-bake`. Scope that variable
to the Cargo command. The Python Seven Roads tests use the same variable
for their R9 export, which has its own coordinates and encounter reports.
Run Python discovery with its default Seven Roads path and use
`THEIA_COVENANT_DRAFT` for the continental homeland checks.

For journal and
restart checks, build the `covenant_quests` example of `theia-server` with
`quest-playthrough`, then run `tools/qualify_covenant_quests.py` with
`--realm` pointing at the draft and `--output` pointing at a fresh report
directory. The homeland tests use temporary private PostgreSQL databases
and skip travel between objectives. The expedition tests enter at the pier,
then use server movement, dialogue, lift trips, pickup, reading and turn-in.

```sh
realm=build/covenant-realm/covenant-crowns/covenant_r17
python3 tools/covenant_zone_review.py --realm "$realm" --output build/zone-review.json
python3 tools/qualify_covenant_quests.py --realm "$realm" --homelands --output build/homeland-check
python3 tools/qualify_covenant_quests.py --realm "$realm" --expeditions --output build/expedition-check
```

The review counts named tree and cliff meshes by origin in the 8 m mask.
It flags dry, single-region 128 m squares without a scenery origin for
inspection. Overhanging geometry can still cover a flagged square.
To revisit revision 15 use
`python3 tools/play_covenant.py --realm build/covenant-realm/covenant-crowns/realm`.
The original continent is still available through
`python3 tools/play_covenant.py --realm build/covenant-realm/covenant-full/realm`.
