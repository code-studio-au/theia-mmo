# Covenant • The Seven Roads

For all four level 1–20 routes and the five capitals, see
[The Covenant Realm](CONTINENT.md) and its [20-zone review](REVIEW.md).
Run `python3 tools/play_covenant.py --full`
for Millhaven or add `--start tidehold` for the eastern harbour.
The commands below still use the seven-region map.

## Play the seven regions

Run from the MMO checkout on the prepared Linux machine. Each command below
starts a separate session. The first enters Millhaven. The others take you
to the capital, a goblin camp, the mine, or a private copy in Theia Zone Studio.

```sh
python3 tools/play_covenant.py --fullscreen --window-size 3440x1440
python3 tools/play_covenant.py --start valecrown
python3 tools/play_covenant.py --start crowsack-yard
python3 tools/play_covenant.py --start old-mine
python3 tools/play_covenant.py --editor --start boughstead
```

The local shortcut selects the [campaign draft](campaign/README.md) when its
playable export exists. Speak to **Elara** by the Millhaven market at
**1325, 3635** to begin *Before the Next Caravan*. Alden still offers the
missing courier job. Use `--realm build/covenant-realm/seven-roads-r9` for
the previous realm. The R9 surveys below describe that earlier population.

Use **M** for the landmarks (86 with Tidehold, 85 in R9), **F** beside a
resident to speak and **J** for the journal.
Your coordinates appear below the chart. Select a destination for
its coordinates and distance. On a short display the wheel scrolls the list.
The main roads run continuously between all seven regions. No menu change is
needed to cross a boundary.

| Start | Region | First things to look for |
| --- | --- | --- |
| `millhaven` | Millhaven | Alden, Brenna’s market, the granary, the windmill and farm lanes |
| `crowsack-yard` | Millhaven | Approach the camp from the south and follow the spilled grain |
| `stoneford` | Stoneford | River bridge, customs, the freight books and the Greyfall work track |
| `valecrown` | Valecrown | Lysa’s rain-damaged public index, Royal Avenue and the North Stores night ovens |
| `orndal` | Orndal | Forge, Borin’s empty lamp hooks and the upper haul road |
| `old-mine` | Orndal | A timbered working with rails, hanging lights and a rockfall |
| `boughstead` | Greenward | Nivelle’s rounds, village arches and the fruit press |
| `ridgewatch` | Canopy Marches | Game hall, field infirmary and conflicting directions at Slate Shelf |
| `border-pass` | Treaty Marches | The gate watch, loaned lamps and a shared supper at Parley Camp |

The launcher creates a disposable identity and local PostgreSQL cluster.
Wayfarer uses the Human Sidekick creator preset. Each start is a separate editor export
with its own saved spawn. Changing starts begins a new local character.
Close the session to stop its services. Character progress ends there.
The editor keeps its account while it stays open. Its console prints the
private session directory containing `draft.zone.json`. The editor freezes
about 4.2 GiB of executables on this machine per session. Saved drafts and
logs stay under `build/covenant-realm/sessions`. The normal launch uses a
1600 × 1000 window, accepts `--window-size 3440x1440` and keeps local
preferences in `build/covenant-realm/interface.json`. Use `--trace` to
record qualification evidence during a direct launch. **F10 → Developer → Reset
Position** returns you to this character’s starting location, including its
original height. The server starts a new movement stream and keeps the active
speed setting. The developer controls are enabled in this local playtest.

### Valecrown

From Royal Avenue, take the western gate out of the old walled city. The
Westgate Exchange stands between the two gates. Turn north along the covered
lane for the forges of Coppersmith Row. Follow the Royal promenade east past
the Court of Petitions and the Collegium. Garrison Green runs down the
eastern wall. Follow the freight carts around the southern corner to the
Weighhouse. The circuit and adjoining streets add 1,354 metres of road,
80 buildings and 12 people with local accounts of life in the capital.
These districts draw on the Human Heartlands settlement register in
`../theia-story`. Their stories are local to this playtest.

### Beyond the towns

Each region has six substantial stops with signed tracks. Three are close
to a main road and three are deeper in the countryside. Look for fields,
press yards, working quarries, salvage crews, guard camps, fallen abbeys
and burial courts. The 28 working locations have three people each.
The 14 large ruins each have eight undead. The 65 smaller stops include
52 with a resident and 13 guarded by pairs of skeletons. The atlas marks
all 42 large stops. The interactive field guide also includes the smaller ones.

## Field guide

Speak to Vessa by the stalls just north of the Millhaven start. *The Yellow
Trail* gives credit for three ordinary enemies in the new field groups.
Wolves and named leaders have separate objectives. Return for *A Name for
the Ledger* and hunt any of the 21 camp leaders. Each camp has a leader and
ten guards in four groups. The red pennants on the chart mark the camps.
For an early solo fight, draw one of the outer pickets away from the gate.
Entering the yard can bring both sides of the watch down on you.

New characters start with their gear in the backpack. Press **I**, right-click
the Hillside Ash Wand and choose **Equip** for Arcane Bolt on **1**.
Face your target and press **Tab** to select it. Targeting keeps your
character's facing under your control. Equip the Valley Iron Sword and use
**2** in melee range for Sword Slash. Its three strike times are 430,
1,080 and 1,960 ms after a single press. Each strike resolves independently.
Weapon-timed autoattack remains separate.
Ordinary enemies are worth 25 XP each with a 27% chance of one Road Token.
Bosses are worth 100 XP and four tokens. These are authored reward values.
The server controls credit, loot and the 30-second enemy respawn.

| Region | New enemies | Neutral animals | Tree trunks | Nature Biomes pieces | Look for |
| --- | ---: | ---: | ---: | ---: | --- |
| Millhaven | 7,135 | 1,051 | 12,828 | 3,592 | Meadow birches, the apiary and broken pens |
| Stoneford | 8,315 | 1,174 | 26,624 | 9,030 | River rock, pine terraces and a second customs post |
| Valecrown | 8,427 | 1,358 | 12,736 | 2,884 | Parkland, the register ruins and black glass at the kilns |
| Orndal | 2,598 | 364 | 8,371 | 1,501 | Snow pines, basalt, reindeer and glowing seams |
| Greenward | 5,120 | 789 | 23,236 | 8,278 | The Root Parliament, moss and fallen wood |
| Canopy Marches | 8,315 | 1,311 | 32,159 | 10,981 | Mixed woodland, hunting grounds and a dragon’s nest |
| Treaty Marches | 7,782 | 1,216 | 11,503 | 1,890 | Wind-scoured foothills, dark ridges and a pirate court |

The 47,692 enemies are half the R8 roster. Each region has three bosses.
Ten guards per boss share four watch posts. While idle, the rear guards
wander up to 5 m from home and the front pickets up to 4 m. They stay
within their own post and the boss holds ground. A fight can draw them
out of position. Combat, pursuit and return use the ordinary server rules.

The 471 wilderness packs each became one roaming scout. Another 46,852
individual enemies take short walks up to 4.5 m from home. Their departures
are staggered. They can alternate between two routes where the terrain
allows. Of these homes, 36,190 have more than 20 m to the nearest hostile
home. The median gap is 20.87 m, up from 13.11 m in R8. The shortest is
18.69 m. These measurements include nearby guards and scouts as neighbours.
They describe spawn points, so passing patrols can be closer together.

Wildlife has the same 7,263 homes and nine species as R8. Of the 7,022
additional individual animals, 7,014 have verified routes with a median
radius of 33 m. Eight remain at home. The quest encounters add 29 regular
wolves and three escort attackers. The package admits 54,987 lives overall.
Distant populations sleep. The chart and counts use the same eight-metre
region mask.
Each observer gets a bounded selection of up to 16 nearby actors. See
[enemy presentation](../../../docs/client/ENEMY_PRESENTATION.md).

## World and authoring

The local root is `build/covenant-realm/seven-roads-r9`. Open
`reviews/index.html` for the illustrated tour. The default playable package
is `playtest/`, with the eight other packages under `starts/`.
`encounter-roster.csv` gives each new enemy's admitted position and rank.
Open `field-guide.html` to filter the map by species, camp or region. Select
a gold diamond to see the leader's name, level, story and home coordinates.
Choosing a camp zooms to its entrance. The gold line shows the approach.
Teal outlines show the four idle patrol areas. Select a guard to highlight
its post or an individual enemy to see its roaming distance.
The close view uses the terrain relief, road widths, solid boxes and tree
trunks. Tree crowns are symbolic. Select the picture for the full Bevy view.
`biomes.html` breaks down each zone's art by role and pack. The filterable
`biomes.csv` includes source prefab and archive identities. The five
Nature Biomes packs provide 38,156 placements, including 19,750 canopy
placements. Trunk counts include other packs and count collision stems.

The terrain identity, sampling grid, bounds and region mask in the vacant
v17 base match `build/covenant-fresh/covenant-playtest-v4`. Its 304 scenery
placements and paint journal are absent from `blank.zone.json`. Existing
gameplay anchors and the freight route return on the new surface. The
authoring scripts build the architecture, fields, market stalls, mining
works, camps and 107 wayside stops. Woodland and crags follow the region
mask, height and slope, with exclusions for lanes and play spaces.

The editor applies flattening and surface paint through normal transactions
in `sculpt.zone.commands.jsonl`, `yards.zone.commands.jsonl` and
`realm.zone.commands.jsonl`. The first pass grades the settlements.
The second terraces the [42 surveyed estates](estates.json) before
planting and paving. `yards.json` records 124 changed tiles of 3,648. The final draft is
`realm.zone.json`, with its matching `scenery/catalog.json` and
`gameplay/gameplay.manifest.json`. The marked road guides in the editor
are authoring overlays. The client renders the painted surfaces, paving and
model placements. `survey.json` records the clearance checks and model counts.

The 327 primary placements are ordinary editor nodes. A digest-checked
regional layer carries 346,967 additional placements, 128 lights, 2,905
solid boxes and 127,457 tree trunks. These copies are visible near the
editor camera or playtest avatar and are read-only. They disappear at
overview distances above 768 m. The game shares Bevy meshes and materials
in nearby 64 m cells. It builds trunk collision for nearby physics patches
independently of graphics settings. The stone bridge has a walkable mesh.
Most other buildings are exterior sets with fitted blockers. Small plants
and some props are passable. Water and windmill sails are static. The mine
uses one continuous walkable surface under a roof. It has no lower floor
or separate underground region.

For lasting layout changes edit the relevant `tools/covenant_*.py` source
and regenerate into a new directory. Moving a primary model alone does
not move independent regional collision, lights, copies or map markings.
Removing the last instance of a prototype can prevent export. Terrain
changes can invalidate the regional binding. Rebuild and walk the result.
The scripts use [the local art inventory](IMPORTS.md) and
[scenery aliases](scenery.json). Conversion and gameplay builds stay
outside Git.

The sibling `../theia-story` repository governs canon. References include
the Millhaven, Stoneford, Greyfall Quarry, Valecrown, Boughstead and
Ridgewatch entries in `Theia/Atlas/Places`, the Human, Dwarven and Aelari
campaign files in `Theia/Campaigns` and the homeland registers. Region 4
uses the D1 campaign name Orndal. Its terrain ID is unchanged. Local
side stories, encounters and conversations are in [residents](residents.json),
[neighbours](residents-neighbours.json), [outlying crews and city residents](residents-waysides.json), [quest data](residents-quests.json)
and [Millhaven dialogue](residents-millhaven.json). These are playable
interpretations in this checkout. Canon files remain unchanged.

## Rebuild and verify

Retain `build/covenant-fresh/draft-v17` for the base, terrain, map and
gameplay profiles, `build/covenant-fresh/covenant-settlements-r9/creature.glb`
for the creature model and the wildlife assets under `civic-scenery`.
The launcher also uses the prepared Sidekick creator art, shared modular hero library, game HUD, identity and
PostgreSQL SDKs. A fresh checkout needs those local inputs. This machine
has pkg-config files for its installed Linux libraries under
`build/covenant-realm/sdk`. Use the normal system packages elsewhere.

```sh
export PKG_CONFIG_PATH="$PWD/build/covenant-realm/sdk"
cargo build --locked --offline --release -p theia-client -p theia-zone-editor -p theia-nav-bake -p theia-server
cargo build --locked --offline --release -p theia-zone --example bake_sculpt -p theia-network --example validate_gameplay
realm=build/covenant-realm/new-survey
python3 tools/prepare_covenant_realm.py "$realm"
python3 tools/prepare_covenant_realm.py "$realm" --starts-only
export THEIA_COVENANT_PACKAGE="$PWD/$realm/playtest"
PYTHONPATH=tools python3 -m unittest tools.test_covenant_realm tools.test_covenant_library tools.test_covenant_landmarks tools.test_browse_synty_packs tools.test_covenant_residents tools.test_edit_local tools.test_covenant_encounters tools.test_covenant_biome_review tools.test_covenant_canopies
PYTHONPATH=tools build/blender-tools/bin/python -m unittest tools.test_covenant_foes
THEIA_COVENANT_OBSERVERS=8 cargo test --locked --offline --release -p theia-network --lib -- \
  covenant_population_observers covenant_r9_field_enemies_patrol covenant_group_diagnostics covenant_rank_controls --ignored --nocapture --test-threads=1
# The six shared yards belong to the full realm only.
cargo test --locked --offline --release -p theia-nav-bake --test covenant_road --test covenant_travel -- --ignored --nocapture --skip shared_yards_connect_to_the_carriageway
python3 tools/review_covenant.py --realm "$realm"
python3 tools/play_covenant.py --realm "$realm"
```

Choose an unused directory for a fresh build. The first command surveys
candidate homes in a temporary editor export. It discards stationary
enemies and checks projected positions against tree trunks. It then removes
the closest pairs one enemy at a time until each region reaches its target.
The final export checks the totals and patrols. A draft contains the
unfiltered proposals. The alternate start command uses the
editor’s set-spawn operation and bakes each additional package. It can
resume a partially completed set. For faster iterations `--draft-only`
stops before export, `--preview` skips the population and `--graded DIR`
uses a previous sculpt pass, retaining a dependency on its terrain files.
The release client test binary can be passed to the review script with
`--binary`. Add `--gallery-only` to rebuild the index after taking captures.
The editor requests navigation for home volumes, chase limits, escorts
and local approaches. The offline baker can reuse validated geometry in
`build/covenant-realm/tile-cache`. The key includes the tile coordinates,
agent settings, geometry and baker version. Each launch package is bound
to its own authored source. Keep this cache local.

The movement tests use the real controller offline. The Linux login and
dialogue check uses a private virtual display and temporary services. The
checkpoint sets the initial character position before admission.

```sh
python3 tools/qualify_covenant.py "$realm/playtest" "$realm/map" --camp
python3 tools/qualify_covenant.py "$realm/playtest" "$realm/map" --checkpoint 1331.7 3628.6 \
  --accept theia.covenant.split-sacks
python3 tools/qualify_covenant.py "$realm/playtest" "$realm/map" --checkpoint 5892 4882 \
  --accept theia.covenant.flour-mark --ask theia.covenant.lysa.water
```

## Earlier Millhaven and Stoneford reference

Both settlements share the Covenant seven-zone heightfield and its zone
boundaries. The reset draft retains the original heightfield and region
materials and has no authored placements. The new draft derives a shallow
river channel near Stoneford from that terrain. It adds a 2.7 km dirt freight
road from Millhaven’s western turnout to the Stoneford bridge.

Millhaven has six fenced field clusters, farmhouses, two wells, a granary,
a hay barn and Brenna’s shop. The contacts work around the village junction,
shopfront, granary, trail and fields. The Stoneford approach leads through the caravan stop and over the stone
bridge to the freight yard, warehouse, mill, market, inn and smithy.
The market and caravan stop have wells, canvas stalls and stored freight. The
Valecrown road continues to the edge of the Stoneford settlement. Greyfall
Quarry has a work track, spoil heaps, shift office and pit head. The larger
service buildings and quarry structures use collision greyboxes.

The quest sequence starts with work at Millhaven’s granary and roadside store.
It leads through Stoneford’s caravan arrival and warehouse receipt, the three
freight records, a check of the market and smithy yards, and the overdue shift
at Greyfall. The crossing is a
player-travel and dialogue objective. The quarry play area is outdoors. The
existing Millhaven village and Elowen quests are included. Stoneford’s named
contacts and jobs follow the campaign and settlement briefs. Where the
character cards give a job without physical details, the modular outfits are
role-based interpretations.

Field-edge wolves are neutral until attacked. Wolves in the outer grove,
along the freight road and around quarry spoil aggro at range. The draft
uses levels 2 and 4 around Millhaven and levels 6 and 9 around Stoneford.
Each spawn group has a bounded roaming area and returns to its original
checked homes after a respawn. Rabbits and foxes retain their flee and
respawn rules. The player starts with 110 HP, gains 22 maximum HP per level and regenerates
1 HP/s while alive. Player starting damage grows 15% of its level-one value
per level and wolf starting damage grows 11%. Existing dice, armour and
combat timing still apply. These growth rates are Theia balance settings.

### Rebuild the earlier draft

Start from the clean regional editor draft and the qualified Millhaven
gameplay snapshot. Build the local Synty library with
`content/scenery/covenant.selection.json`, with the verified hut prototypes
and the existing rabbit/fox models. Licensed art stays in the local build.

```sh
python3 tools/prepare_covenant_settlements.py \
  build/covenant-fresh/clean.zone.json \
  build/terrain-materials/millhaven-wildlife.zone.json \
  build/terrain-materials/millhaven-wildlife/world/gameplay/gameplay.manifest.json \
  build/covenant-fresh/civic-scenery/catalog.json \
  build/covenant-fresh/new-draft \
  --map-source build/covenant-seven-gentle-v2

target/release/theia-zone-editor --headless \
  --zone build/covenant-fresh/new-draft/base.zone.json \
  --commands build/covenant-fresh/new-draft/settlements.commands.jsonl \
  --output build/covenant-fresh/new-draft/covenant.zone.json \
  --scenery-library build/covenant-fresh/civic-scenery/catalog.json
```

Open the resulting draft in the editor with the same scenery catalogue,
the draft’s gameplay manifest and the modular player assets. Publish using
the population export workflow. Use the generated `map` directory for the
local game map. The expanded population format bakes a sparse set of
navigation tiles around encounter areas. Static collisions are filtered
into the player's nearby terrain patches. Client target lists retain the
selected target and admit the nearest candidates within the existing wire
budget.

The source brief and assumptions are in Stoneford and Millhaven’s atlas
entries and the Human campaign’s Q011, Q012 and Q014 in `../theia-story`.

### Earlier local build

The two-settlement editor draft is
`build/covenant-fresh/draft-v17/covenant.zone.json`. Select the matching
`gameplay/gameplay.manifest.json` and the local
`build/covenant-fresh/civic-scenery/catalog.json` in the editor.
The local population export is
`build/covenant-fresh/covenant-settlements-r9`. Use
`build/covenant-fresh/draft-v17/map` for the world and minimap overlays.

The export uses one continuous player terrain source with sparse navigation
around the settlements and enemy groups. Each newly imported Synty object was
checked against its source mesh and atlas. The terrain and civic props can be
edited independently of the enemy and NPC bindings. The other Covenant zones
retain their terrain and region boundaries.

The road qualification uses the packaged authority collision and samples the
freight road, bridge and local work lanes with the normal standing capsule.

```sh
THEIA_COVENANT_PACKAGE="$PWD/build/covenant-fresh/covenant-settlements-r9" \
  cargo test -p theia-nav-bake --test covenant_road -- --ignored --nocapture
```
