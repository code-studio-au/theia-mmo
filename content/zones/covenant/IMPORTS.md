# Covenant source art

Run the following commands from the MMO checkout. Keep licensed archives,
converted meshes, textures and local catalogues outside Git. The Linux
workflow reads `~/Downloads/Synty Models` and uses Blender’s Python module
headlessly. It requires no desktop editor or Unity installation.

## Local prerequisites

The existing approved Synty browser cache lives in
`build/synty-pack-browser-v1`. Keep the original Fantasy Village conversions
in `build/fantasy-village-ingame` and the catalogues in
`build/nature-scenery-v1`, `build/covenant-fresh/civic-scenery` and
`build/millhaven-dressing-20261213/scenery`. These supply approved models,
established aliases and source identities. The [zone editor guide](../../../docs/editor/ZONE_EDITOR.md)
covers browser approvals and the [asset review](../../../docs/assets/SYNTY_ASSET_REVIEW.md)
describes source conversion. A fresh checkout needs these local inputs.

If the conversion environment is absent, create it once.

```sh
python3.13 -m venv build/blender-tools
build/blender-tools/bin/python -m pip install -r tools/synty-conversion-requirements.txt
```

## Refresh the library

```sh
python3 tools/covenant_library.py --packages
python3 tools/covenant_import.py
build/blender-tools/bin/python tools/covenant_landmarks.py
build/blender-tools/bin/python tools/covenant_canopies.py
build/blender-tools/bin/python tools/covenant_roadside.py
python3 tools/covenant_models.py
PYTHONPATH=tools python3 -m unittest tools.test_covenant_library tools.test_covenant_landmarks tools.test_browse_synty_packs
```

Under `build/covenant-realm`, `packages.csv` lists archives and counts.
Each `packages/<sha256>.json` maps Unity paths to GUIDs and sizes.
`assets.csv` lists existing scenery by category and dimensions. The builder
loads `assets.json`, then `extra.json`, then `landmarks.json`, then
`canopies.json` and `roadside.json`. The supplements include corrected models
under the same aliases. The staging check uses a
temporary directory. The world build writes its own permanent
`scenery/catalog.json` next to the new draft.

Open the realm’s `placements.csv` for the models used in the landscape.
It records the category, prefab, placement count, dimensions, source digest
and local GLB for each model. The original Farm and Fantasy Kingdom caches
include two older archive versions. Their digest and prefab are preserved,
with the archive path blank where no current download matches the digest.
Refresh the report with `python3 tools/covenant_models.py --report build/covenant-realm/seven-roads-r9`.

The [roadside converter](../../../tools/covenant_roadside.py) extracts 31
selected prefabs and their dependencies directly from Dark Fantasy, Dark
Fortress, War, Adventure, Samurai Empire and Dungeon. The War and Dungeon
selections use centimetres. The converter scales their vertices and accessor
bounds to metres before authoring collision. The expanded
[Valecrown wards](../../../tools/covenant_capital.py) also use 21 additional
Fantasy Kingdom aliases, including overstreet houses, the church, workshops,
market counters, book stacks, banners and a council table. The R8 inventory
contains 79 Fantasy Kingdom models across all seven regions.

## Add a model

1. Find the pack and static prefab in the source inventory. Add the folder
   name without ` Pack`, a distinct alias and the prefab stem without `SM_`
   to `PACKS` in `tools/covenant_landmarks.py`. Add existing conversions
   that need repair to `RECOVER`. Preserve the source material and prefab IDs.
2. Map the resulting `alias/SM_...` key in [scenery.json](scenery.json),
   place it in the relevant authoring script, and rerun the landmark and
   staging commands. Refresh the archive index whenever source packages change.
3. Check the printed bounds in metres and inspect the model from several
   angles in the new draft. For the generated catalogue, run
   `target/release/theia-zone-editor --headless --check-scenery --scenery-library PATH/TO/scenery/catalog.json`.
   This checks CPU loading. Rendering and collision need separate playtests.

The converter reports unsupported prefabs by name and GUID. Missing or
invisible materials trigger a lookup of the original Unity shader slots.
The tree house uses a baked willow colour gradient and the Elven statue
uses a dominant-axis stone projection. Animated shader effects are omitted.
For the windmill and selected vehicles, `PIVOTS` verifies each vertex against
the original assembled FBX before removing duplicated child translations.
A rig gap warning means a part has separated along a model axis. Verify the
source assembly before adding a correction.

## Alpine cliff materials

The original `SM_Env_Rock_Cliff_03` and `SM_Env_Rock_Cliff_05` prefabs
use Unity's `Triplanar_Glacier_01` shader. The static export left both
cliffs opaque white with no base colour texture. For the exposed stone
in Covenant, `ALPINE_STONE` selects two materials from the same Alpine
Mountain archive.

| Cliff | Material | Embedded side texture |
| --- | --- | --- |
| 03 | `MossRock_Triplanar` | `Rock_Alpine_Light` |
| 05 | `Grass_Rock_Tri_03` | `Rock_Texture_01` |

The landmark converter projects the side texture onto the dominant axis
of each vertex normal using the material's original tiling. This is a
static approximation. The original prefab, material and archive records
remain in the catalogue alongside `source.stone_material`. The snow on
the separate Adventure rocks comes from their colour atlas and is retained.

If staging reports an untextured surface on either cliff, rerun
`build/blender-tools/bin/python tools/covenant_landmarks.py`, then
`python3 tools/covenant_models.py` and rebuild the realm. Both steps
reject textureless `BLEND` materials at full opacity, including stale
conversions. Tinted glass and water can still use a translucent colour.

## Enemies and wildlife

After refreshing `packages.json`, run the conversion and CPU checks from the
checkout. The first command reads selected FBX, Unity metadata, prefab,
material and texture payloads. It never launches Unity or runs pack scripts.

```sh
build/blender-tools/bin/python tools/covenant_foes.py
build/blender-tools/bin/python tools/covenant_foes.py --verify-only
PYTHONPATH=tools build/blender-tools/bin/python -m unittest tools.test_covenant_foes
THEIA_ENEMY_RIGS="$PWD/build/covenant-realm/foes" THEIA_FAUNA_RIGS="$PWD/build/covenant-realm/fauna" \
  cargo test -p theia-client all_imported_ -- --ignored
```

The converter writes 20 enemy models to `build/covenant-realm/foes` and
seven neutral animals to `build/covenant-realm/fauna`. Each model has a
matching 192 × 192 PNG portrait projected from its idle pose and a JSON
record of the source takes, palette, geometry and SHA-256. The build
includes `foes/sources.json` for archive identities, plus `verification.json`,
`portraits.jpg` and `bodies.jpg` in each folder. Inspect `foes/attack.jpg` and
`fauna/run.jpg` for additional poses. Package only selected GLBs and PNGs
for the client. Keep source payloads and local reviews out of the game.

All models face +Z in Y-up metres. A single embedded material uses the
source colour atlas, downsampled to at most 1024 pixels per side. Glow,
custom shader effects and secondary material passes are omitted. The
humanoid bake resolves active skins from Goblin War Camp, Pirates, Fantasy
Characters, Fantasy Rivals, Werewolf and Zombie Boss prefabs. It maps
the POLYGON reference skeleton to each character's own limb proportions.
Goblin Locomotion supplies the goblin stances and gaits and selected
monster movements. Base Locomotion and Sword Combat supply the other takes.
The crown, tail and handheld props follow their host joints rigidly.

Eight Polygonal Creatures use their own authored animations. Five with a
single forward gait use a faster cadence for Run. The Treant's two unbound
leg vertices use the neighbouring leg and pelvis weights. Low Poly Animated
Animals supplies the seven neutral species. Reindeer uses the Unity timeline
cuts with eased loop endpoints and a faster idle cycle to fit the six-second
clip budget. Each enemy has Idle, Walk, Run, Attack, Hit and Death. Neutral
animals use the first three clips.

The Python verification decodes each skin and samples vertex motion, checks
loop closure, ground contact, atlas bindings, portrait coverage and the
GLB size limits. The ignored Bevy tests mount the local files, check one
animation player per model and exercise each clip without a GPU. Inspect
the live client separately for lighting, crowds, path clearance and combat.

## Nature Biomes trees

After indexing the archives and approved scenery, run the following from
the checkout. To refresh the regional report, substitute the path to the
complete realm export in the last command.

```sh
build/blender-tools/bin/python tools/covenant_canopies.py
PYTHONPATH=tools python3 -m unittest tools.test_covenant_canopies tools.test_covenant_biome_review
python3 tools/covenant_biome_review.py build/covenant-realm/seven-roads-r9
```

The importer reads the original material slots for two Alpine pines, two
Enchanted broadleaf trees and one Meadow birch. It separates the existing
trunk and leaf triangles, embeds opaque bark and uses two-sided masked
foliage with the source 0.25 cutoff. The birch uses a separate twig mask and
three source colours baked into its crown. Wind and Unity shader animation
are omitted. Each model retains its ground pivot. Scale the depth below
local Y zero with the tree to keep the roots embedded.

The importer verifies the staged texture masks, triangle counts and bounds
before writing `build/covenant-realm/canopies.json`. The corrected GLBs live
in `canopies/prepared`. The zone report reads the map mask, draft, layer,
placement inventory and exported population. Open `biomes.html` alongside
the realm draft, or filter `biomes.csv` by zone, model, pack and scenery role.
