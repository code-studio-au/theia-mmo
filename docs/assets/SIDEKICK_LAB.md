# Sidekick character lab

An independent offline example in Theia MMO's Bevy client imports the locally
owned Sidekick library, presents source presets and edits modular parts, body
and facial shapes, and palette colours. It saves and reloads a local look.
It does not connect to an account/server or replace the game's current character
creation, appearance protocol, rig or animation system.

This is a bounded P2-08/P2-09/P5-19 asset import and character presentation slice.
Prerequisites are the owned Unity archives, the official Sidekick palette/database,
Blender's FBX/glTF conversion and the existing Bevy 0.20 renderer. Acceptance
covers source-preserving conversion, native preset presentation, actual mouse
editing and exact save/reset/reload.

## Open the prepared lab

From the repository:

```sh
python3 tools/run_sidekick_lab.py
```

The launcher uses the local Linux native SDK when present. Otherwise install the
normal Bevy platform development dependencies. The executable can also be built
with `cargo build --release -p theia-client --example sidekick_lab`.

- Use Pack and Source Preset to browse the library. Pack selection starts with a
  named pack character rather than a shared base species preset.
- Choose a Part Slot, then a part. Change scope enables cross-pack browsing;
  mixed species and outfits may require fitting. Remove hides that slot.
- The colour controls browse properties used by the selected part. Palette
  properties can be shared by several body parts. For example, changing Skin 01
  can recolour the torso while the nose and ears use separate properties.
- Body controls expose masculine/feminine, muscle, and signed skinny/heavy
  morphs. Face controls expose paired smile, blink and jaw opening. A part only
  reacts to shapes actually present in its source mesh.
- Right-drag orbits; the wheel zooms. Face / full changes framing.
- Save look writes `build/sidekick-lab/look.json`. Load validates catalogue
  identity, part slots, palette IDs and bounded finite morph weights before
  applying. Reset returns to the current source preset. A fresh launch starts
  with the Starter preset; use Load to restore the saved look.
- Screenshot saves the lab window to `build/sidekick-lab/native/capture-NNN.png`.
  The evidence directory also contains `state.json` for native qualification.

The current layout is designed for a 1600x1000 client area. Run with
`--assets DIR`, `--save FILE` and `--evidence DIR` to use separate local test data.
All prepared payloads, look files and screenshots stay under ignored `build/`.

## Fantasy Knight sword demo

Open the lab and select **Knight demo / editor**. The demo loads
`FantasyKnights_01` with all 34 selected parts on one shared 91-joint skeleton.
Use **Idle**, **Walk**, or **Run** to preview Sidekick Base Locomotion in place.
**Sword combo** enters the sword stance, plays the three linked light attacks,
then recovers into a looping ready stance. Click it again to replay the combo
from ready. Choosing Idle, Walk, or Run from ready plays the exit transition.
**Pause / play** and **Step frame** let you inspect the hand, weapon and armour
at 30 fps source increments. Click **Knight demo / editor** to restore your
previous look. The demo fixes the Knight's part selection and supports the
existing colour and morph controls.

The demo uses the supplied Synty sword mesh on the rig's `prop_r` joint.
The selected enter and exit clips keep the socket away from the right hand.
The preview displays the hand-held sword during the combo and ready stance.
The demo uses ten Sidekick clips drawn from [Base Locomotion](https://syntystore.com/products/animation-base-locomotion)
and [Sword Combat](https://syntystore.com/products/animation-sword-combat).

To rebuild the demo after preparing the main catalogue:

```sh
animation_dir="$HOME/Downloads/Synty Models/Characters/Animation"
build/blender-tools/bin/python tools/prepare_sidekick_combat.py \
  --assets build/sidekick-lab/art \
  --locomotion "$animation_dir/Base Locomotion Pack/ANIMATION_Base_Locomotion_SourceFiles_v3.zip" \
  --sword "$animation_dir/Sword Combat Pack/ANIMATION_Sword_Combat_SourceFiles_v5.zip"
```

The converter samples the authored Sidekick poses, transfers corresponding
joint transforms, and keeps the three outfit joints without source curves
attached in their local rest poses. It verifies the shared skin, all ten
exports, the animation channels and the sword parent. Source and output hashes
and measurements are in `build/sidekick-lab/art/fantasy-knight-combat.json`.
At the stock Knight's morph settings, the worst four-weight positional
difference across the sampled clips was 11.2 mm on the hip armour during
Combo C. This checks weight reduction on the shared rig for this fixture.
The largest difference between the original part and shared bind matrices was
0.01124 in a matrix element, recorded separately from the weight comparison.

Native Linux X11/Vulkan evidence on the Radeon RX 7900 XTX is in
`build/sidekick-lab/combat-native/`. The mouse run checked movement, each combo
phase, frame stepping, return to running and restoration of the editor look.
During the sampled swing and ready poses, the sword pivot matched the
right-hand socket to within 0.1 mm. This is a visual animation test for one
preset. Gameplay combat, other outfits and full Unity cloth behaviour require
their own qualification.

## Browse sword and bow animations

The expanded Knight lab contains 118 sword clips and 190 bow character clips.
Longbow, Recurve and Compound each show 103 bow animation files on
their matching weapon rigs, alongside the matching Sidekick pose when supplied.
The Bows & Crossbows group shows the two bows and the crossbow from the
POLYGON Bows and Crossbows pack and plays each weapon's supplied draw and
release animation as a separate prop preview.

In Knight demo mode, select a group in the animation row. Use Prev and Next
to browse, -10 and +10 to skip, and Replay to restart the selected clip.
Sword attacks play their matching ReturnToIdle and loop the sword-ready
stance. Bow draws continue through a shot and settle into the clip's lowered
or aiming-ready stance. An equipped Longbow, Recurve or Compound follows
the corresponding weapon clips. The browser shows the attacks that play
the ReturnToIdle clips. Sword combo plays the linked light attacks.
The expanded package for this workstation is in
`build/sidekick-lab/weapon-preview`.

## Test the Knight in Theia

Prepare the same Knight with the game clip names by adding
`--game-output build/sidekick-lab/game-player` to the converter command above.
The new directory is a local `--player-assets` package for the developer client.
It includes the preset palette, default body morphs, 34 skinned parts, and 22
clips. A client started with this package uses the stock Knight for player
visuals. The normal character catalogue and login/creation preview use their
own asset package.

The movement controller selects idle, walking/running directions and jump.
Authoritative equipment selects the built-in sword mesh on the right-hand
socket and the authored finger and socket grip while moving. Ordinary melee
plays the full-body light strike and its authored return to ready over
1.6 seconds. Sword Slash blends into the
authored full-body three-swing sequence and return to ready over 3.07
seconds, then blends back to locomotion. One Sword Slash starts the sequence
and takes priority over ordinary swing animation while it plays. The movement
controller drives the actor's world position and the combo animates the full
skeleton, including the pelvis, legs, head and neck. The packaged death
clip uses the existing life controller.

The Sidekick combo development profile schedules separate server rolls at
430, 1080 and 1960 ms, near the source blade's three crossings in front of
the Knight. Every eligible swing uses the existing Sword Slash landing,
damage, critical and mitigation rules. Range, facing, line of sight and
equipment are checked again at impact. An invalid target or interrupted
sequence ends the remaining strikes. The ability has a 3.1 second cooldown
in this playtest profile.

On this workstation, a private training-world session can be opened with the
prepared binaries, Knight asset package and local HUD:

```sh
python3 tools/play_local.py \
  --binaries build/sidekick-lab/game-binaries \
  --output "build/sidekick-lab/knight-playtest-$(date +%Y%m%d-%H%M%S)" \
  --fantasy-ui build/sidekick-lab/game-hud \
  --manifest content/development-gameplay-sidekick-combo.json \
  --character Aldric --window-size 1720x1200 --input-evidence
```

`game-binaries` stages the current release client/server and gameplay validator
alongside the Knight package at `art/player` and the prepared wolf at
`art/wolf`. The playtest launcher freezes these inputs into a private session
directory and uses a disposable local account and database. Close the game to
stop its services.

Use **W/S** to move, **Q/E** to strafe and **Space** to jump. **Numpad /** toggles
walk and run. Open the backpack with **I**, right-click the training sword and choose **Equip**.
**Tab** selects the wolf. Face it, step into range and **right-click the wolf**
to start ordinary melee. **2** requests Sword Slash with the default action
bar, and **Backspace** stops melee and clears the target.

The native Linux X11/Vulkan run verified walk, run, strafe, jump, the wand/sword
swap and right-click combat on a Radeon RX 7900 XTX. An ordinary strike reduced
the wolf from 100 to 89 health. The live session also observed Sword Slash kills
and player death/respawn. The report and captures are in
`build/sidekick-lab/knight-playtest-v3/input/`. This session uses the private
training world with the stock Knight's appearance. The player frame uses the
default portrait icon with this fixture.

## Library and preparation

The 29 November 2026 download run added 46 POLYGON packs (including four Mini
packs), 19 Sidekick packs and 880 original-size gallery images to
`~/Downloads/Synty Models`. Existing files were preserved. Each new named pack
folder contains its Unity archive and previews; Sidekick folders are under
`Characters/Models/Sidekick`. `Synty Package Downloads.csv` records public product
links, bytes and SHA-256, while `Synty Preview Sources.csv` records image sources.
The two official creator support archives are in `Sidekick/Creator Tools`.
Account exports and download access links are not repository assets.

Preparation uses [prepare_sidekick_lab.py](../../tools/prepare_sidekick_lab.py)
and the existing bounded Unity archive extractor. No Unity scripts execute.
The locally installed Python environment contains bpy 5.2.2, PyYAML and Pillow:

```sh
build/blender-tools/bin/python tools/prepare_sidekick_lab.py \
  --packages "$HOME/Downloads/Synty Models/Characters/Models/Sidekick" \
  --output build/sidekick-lab/art
build/blender-tools/bin/python tools/verify_sidekick_lab.py build/sidekick-lab/art
```

`--source-cache DIR` can reuse verified source extractions. Use a new output
folder when changing the creator support package version. The converter batches
large extractions within the existing safety limits, verifies cached source
hashes, deduplicates identical FBX payloads and records source/archive/output
hashes. YAML scalars retain digit-only hexadecimal colours and leading zeroes.
The SQLite colour database maps 209 properties to 2x2 cells of a 32x32 palette;
the lab paints these with the source bottom-left UV convention.

The prepared catalogue contains **19 packs, 3,433 unique parts and 174 usable
presets** across Human, Elves, Goblin, Skeleton, Zombie and Robots. All source
morph names are retained, up to 72 per mesh. Each part uses the standard Bevy
glTF asset loader and its own source rig; only the currently selected character
is instantiated. Replacement scenes become visible once all their instances
are ready. Load errors/timeouts keep the previous character visible.

One source preset is excluded: `PirateCaptain_01.sk` refers to the absent right
foot `SK_PIRT_CAPT_06_21FOTR_HU01`. The other eight Pirate Captains presets remain
available. This is recorded in `conversion-report.json`; no guessed replacement
is inserted.

## Evidence and limits

The local evidence is in `build/sidekick-lab/`:

| Evidence | What it checks |
| --- | --- |
| `art/conversion-report.json` | Pack/preset/part totals, missing source reference and skin influence reduction |
| `verification.json` | All 3,433 GLB hashes; finite base attributes; valid joint indices; normalized skin weights; source bounds and neutral bind transforms |
| `native/qualification.json` | Native preset and edit/save/reload observations with GPU identity |
| `native/pack-00.png` through `pack-18.png` | One character from every pack |
| `native/edited-face.png`, `changed-head.png`, `reloaded-look.png` | Rendered edits and restored appearance |

The independent verifier checked 2,819,349 exported vertices. Maximum common
bind-transform error was 0.0000212; maximum weight-sum error was 0.000000179.
Rendered neutral-pose bounds match Blender source bounds within 0.0001 metres.
Python source/palette tests and Rust look-validation/palette/morph tests cover
invalid ranges, catalogue mismatch, slot mismatch, colour orientation and saved
look round trips. Formatting and denied-warning Clippy are required.

All 174 presets were opened through native OS input, followed by part/body/face/colour
edits, removal, exact save/reset/reload, orbit and zoom. Seven focused tests,
workspace formatting and denied-warning example Clippy passed.

Native qualification uses Linux X11 and Vulkan on **AMD Radeon RX 7900 XTX,
RADV, Mesa 26.3.1**. The qualifier uses guarded OS mouse input against the exact
lab window; see [qualify_sidekick_lab.py](../../tools/qualify_sidekick_lab.py).
Windows compilation/execution has not been qualified for this example.

The character editor uses the **source neutral bind pose**. The source has up
to 18 influences per vertex; standard Bevy glTF skinning consumes four. Blender
retains and normalizes the four largest influences. Across the catalogue,
45,142 vertices lose some weight and the worst discarded fraction is **58.22%**.
The neutral bind-pose check passes, but catalogue-wide animated deformation is **not qualified**;
this is a material limitation for future animation/retargeting work. Each part
currently keeps its separate skeleton, which is appropriate for this inspection
lab but is not an MMO character performance result.

Rendering uses a shared nearest-filtered colour palette and standard PBR with
fixed roughness. Unity-specific metallic/smoothness, dirt/blood, shader details,
bone adjustment and animation behaviour are not reproduced. Some files carry a
third or fourth auxiliary UV channel; Bevy warns that it ignores
`TEXCOORD_2`/`TEXCOORD_3`. The lab uses
the verified first palette UV channel. All original Unity packages remain intact.
