# Millhaven and Stoneford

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

## Rebuild the draft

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

## Current local build

The current editor draft is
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
