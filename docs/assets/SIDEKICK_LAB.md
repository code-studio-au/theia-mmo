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
- With an attachment on the head, the editor shows hair only if that exact
  combination appears in a source preset. Otherwise it marks hair as covered
  and restores the saved style when the attachment is removed. An independently
  fitted pairing, such as the crown demo below, uses its own prepared asset.
  The Linux X11/Vulkan check on llvmpipe loaded a long hairstyle with the
  Knight's full helmet, confirmed that the hair mesh was omitted, and then
  restored the same hairstyle after removing the helmet. Evidence is in
  `build/sidekick-lab/hair-coverage-native/`.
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

## POLYGON modular outfits on Sidekick rigs

The P2-08/P2-09 conversion adds all 720 meshes from the local POLYGON modular
catalogue to each of the human, elf, dwarf and Dominion halfling lab bundles.
Human and elf also have a mixed preset with a native Sidekick head and a
converted outfit. The dwarf uses the existing short, broad rig. The 1.25 m
halfling starts at Muscle 0 and Skinny / Heavy −1 and uses the prepared short
sword preview. The catalogue keeps both masculine and feminine POLYGON outfits
selectable.

The converter maps joints and attachment sockets, fits the main body seams and
transfers Sidekick's four body shapes to the parts. Legs include their boots.
POLYGON brow and ear pairs occupy one slot each. When a selected part already
contains another part, the viewer hides the covered slot and retains the saved
selection. Converted parts use the POLYGON texture. When the prepared source
includes its colour masks, the lab exposes seven clothing channels plus hair
and skin. The skin control retains the two source shadow tones.

Build from the owned modular GLB and prepared Sidekick assets. The dwarf and
halfling rig files come from the species-specific animation preparation below.

```sh
root=build/sidekick-lab
profile=human
rig_dir="$root/weapon-preview"
build/blender-tools/bin/python tools/convert_polygon_sidekick.py \
  --polygon build/polygon-animations-20261130/modular/character-variants.glb \
  --sidekick-assets "$root/art" \
  --human-rig "$root/art/fantasy-knight-combat.glb" \
  --target-rig "$rig_dir/fantasy-knight-combat.glb" \
  --profile "$profile" --output "$root/polygon-$profile-v4"
build/blender-tools/bin/python tools/verify_sidekick_lab.py \
  "$root/polygon-$profile-v4" --report "$root/polygon-$profile-v4/verification.json"
python3 tools/run_sidekick_lab.py --assets "$root/polygon-$profile-v4" \
  --save "$root/polygon-$profile-v4/look.json" \
  --evidence "$root/polygon-$profile-v4/native"
```

The local builds use `weapon-preview` for human and elf,
`dwarf-all-animations` for dwarf, and `dominion-halfling-shortsword` for
halfling. **Knight demo / editor** previews the equipped parts on the profile's
rig using the linked animation library. The local libraries expose 318 body
clips each for human and elf and 1,328 each for dwarf and halfling.

All four bundles passed verification of mesh hashes, finite morph data,
normalized weights and inverse bind matrices. Linux X11 qualification used
an isolated Xvfb display and Mesa llvmpipe Vulkan. The sample outfits loaded in
the lab, played idle, walk, run, sword and bow, and rendered at max Muscle and
Heavy. The human sample saved and reloaded a POLYGON skin dye. A mixed human
kit preview retained all 34 selections while hiding hair and redundant boots.
Removing the head covering restored the selected hair. The CPU pose check
sampled 12 animation frames at three body settings per mesh, for 103,680
evaluations across the four bundles. Each bundle has a `verification.json`,
`pose-sweep.json` and `native-qualified/` captures. The extra human checks are
in `native-final-mixed/` and `native-final-v4/`.

These checks cover the lab and representative outfits. Individual mixed
outfits and extreme body settings can still need fitting. Cape weights
follow the back socket as a group. The POLYGON faces have the four body shapes
and use their source static expression.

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

## Preview the Sidekick dwarf

The dwarf prototype keeps the Sidekick human rig hierarchy and skin weights.
It shortens the limbs and broadens the silhouette in the rest pose, reshaping
the preview outfit and its blend shapes with the same proportion map. The
animation bake adjusts joint offsets to the new body, keeps the sword socket
relative to the wrist, and adjusts the pelvis so the lowest foot joint follows
the source animation's height at the new scale.

Prepare a separate package for the P2-08/P2-09 silhouette and animation review.
Use the same Sidekick source cache and animation archives as the Knight demo.

```sh
build/blender-tools/bin/python tools/prepare_sidekick_combat.py \
  --assets build/sidekick-lab/art --source-cache "$SIDEKICK_SOURCE_CACHE" \
  --locomotion "$SIDEKICK_LOCOMOTION_ZIP" --sword "$SIDEKICK_SWORD_ZIP" \
  --dwarf-preview --preview-output build/sidekick-lab/dwarf-review

target/release/examples/sidekick_lab --combat \
  --assets build/sidekick-lab/dwarf-review \
  --evidence build/sidekick-lab/dwarf-review/native
```

Use **Idle**, **Walk**, **Run**, and **Sword combo** to review the proportions.
The animated dwarf uses one prepared outfit. The general catalogue, equipment
mixing, and in-game character creation still need a dwarf integration pass.

Use `--halfling-preview` in place of `--dwarf-preview` and give the output a
separate directory to build the Dominion Halfling. Its animated preset uses
the shorter 1.25 m silhouette, Muscle 0, and Skinny/Heavy −1. The normal dwarf
keeps its own proportions and animation library.

Use `--orc-preview` for the separate Orc preset. It uses the Goblin face,
ears and teeth, a widened Sidekick body, and the Fantasy Knights 03 plate outfit.
The helmet and cape are left off so the face and arm fit are visible. The orc's
rest-pose proportions are applied to the body, outfit, and shape keys together.
The default silhouette targets about 2.02 m from sole to skull.
Skinny/Heavy defaults to 0 on the scaled base. The Muscle slider defaults to
0.5, which applies 0.8 of the authored muscle shape. Each 0.1 step changes
the muscle weight by 0.16, with a weight of 1.6 at the top of the slider.
Above 0.5, a second shape adds thigh and calf volume. The legwear, knee
guards and boot tops follow the same shape, and hip accessories move with
their mounts. Each elbow guard follows the Muscle shape of its adjacent
upper arm and forearm across the slider range. The sleeve ends extend inside
the bracers and their skin weights taper into the forearm across the hinge.
Above 0.5, the elbow region also widens across the arm and guard, with the
change tapering toward the shoulder and wrist. The wrist fit tapers the
bracer into the glove cuff and maintains overlap as muscle increases.
The preview movement uses Base Locomotion. Use the Base Locomotion source
archive with the pack rebaker to browse the full movement set.
The P2-09 replacement outfit has 20 new gear pieces. Both elbows were checked
at Muscle 0.8 and Skinny/Heavy −0.1, and the outfit was previewed in Idle,
Walk and Combo A at max Muscle and Heavy on Mesa llvmpipe Vulkan.
Captures are in `build/sidekick-lab/orc-knight-plate/fit-review/`.

### Browse the species animation packs

P2-09/P3-14 adds a lab library for the six owned Synty animation source packs.
Rebake the Sidekick character takes with
`tools/rebake_sidekick_dwarf_animations.py --human-assets <stock-lab-dir>
--dwarf-assets <dwarf-lab-dir> --archive <source-zip> --output <pack-dir>`.
The output preserves the authored take names, frame timing, and root motion.
The manifest identifies additive sources. Bow weapon tracks retain their
own weapon rigs and accompany the dwarf's rebaked bow poses.

Merge the pack directories with `--merge <pack-dir> ... --dwarf-assets
<dwarf-lab-dir> --bow-assets <prepared-bow-dir> --output <new-library-dir>`.
Open that library with `sidekick_lab --combat --assets <new-library-dir>`.
Select **All clips** to browse the complete set or use the sword and bow
buttons for the corresponding combat subsets. The pack manifests and merged
manifest record exact sources, frame counts, and GLB hashes.

The plate-armoured orc and 1.25 m Dominion Halfling each have the complete
six-pack library. Each bundle has 1,318 source body clips plus ten demo clips,
and 309 bow weapon tracks. The Orc still starts with Base Locomotion. Goblin
Locomotion is available from **All clips**. The Halfling bundle uses the short
sword on the existing right-hand socket.

- Orc with plate armour and full library.
  `build/sidekick-lab/orc-knight-plate-all-animations`
- Dominion Halfling with short sword and full library.
  `build/sidekick-lab/dominion-halfling-arm-fit`

The Halfling proportions can be applied to a prepared Halfling GLB with
`tools/fit_sidekick_halfling_arms.py <source.glb> <destination.glb>`.
It updates the arm and lower-body meshes, bind transforms and translation
tracks across all 1,328 character clips. Clip timing and the short-sword
grip offsets are preserved. The default Idle also angles the upper arms
inward for a closer fit at the torso, and hip attachments follow the
narrower hips.

The separate Orc face preview lengthens the chin and widens the corners of the
jaw. The same deformation updates the mouth, teeth and facial shape targets.
The animation definitions, keyframe bytes, skeleton and skin bindings remain
identical to the complete plate-armoured Orc library. Build the fitted preview
with `tools/fit_sidekick_orc_face.py --assets <orc-library-dir> --output
<new-preview-dir>`. The local preview is in
`build/sidekick-lab/orc-long-jaw-all-animations`.

## Preview a fitted POLYGON crown

The `Chr_HeadCoverings_Base_Hair_04` crown is a P2-08/P2-09 fitting trial on
`FantasyKnights_01`. Its source vertices are weighted entirely to the POLYGON
head. The converter uses the two rest-pose heads to align the crown, reduces
width by 13% and depth by 2%, and raises the anchor 5 mm above the Sidekick
skull crown. It places the result in the Sidekick head joint's local space.
The Knight keeps its 91 joints and all ten demo animations. The crown replaces
the stock helmet and keeps its original UVs and embedded POLYGON palette.

Build a separate lab package from the locally prepared assets:

```sh
build/blender-tools/bin/python tools/fit_polygon_headwear.py \
  --polygon build/polygon-animations-20261130/modular/character-variants.glb \
  --knight-assets build/sidekick-lab/art \
  --output build/sidekick-lab/polygon-headwear-review

target/release/examples/sidekick_lab --combat \
  --assets build/sidekick-lab/polygon-headwear-review \
  --evidence build/sidekick-lab/polygon-headwear-review/native
```

Select **Face / full** for a close-up and right-drag to check the profile.
Use **Walk** and **Sword combo** to inspect the attachment in motion. The
generated package includes source hashes and fitting parameters. This fit is
specific to the stock Knight's head and body settings. Hair, other species or
head shapes, and pieces that cross animated joints need separate fitting checks.
The experiment lives in the lab and has no equipment or character-creation entry.

On 1 December 2026, the fitted Knight opened on the Radeon RX 7900 XTX and
the creator approved the look. A separate Linux X11/Vulkan run on llvmpipe
captured the stock helmet, fitted front and three-quarter views, walking and a
paused Combo A swing. See `build/sidekick-lab/polygon-headwear-check/` for the
captures and animation state. These are visual spot checks on one preset.

Add `--with-hair` and choose a new output directory to preview the crown with
POLYGON's short `Chr_Hair_03` style. Its 346 vertices use the same head joint
and source palette as the crown. After the initial fit, the hair behind the
crown band is tapered inward by up to 20%. The visible hair below the band
keeps its fitted shape around the ears and nape. Front, angled and rear views
and animation samples are in `build/sidekick-lab/polygon-crown-hair-final/`.

## Preview a fitted POLYGON torso

This P2-08/P2-09 trial replaces the stock Knight chest with the owned
`Chr_Torso_Male_04` armoured torso. It aligns the rest mesh using Sidekick's
pelvis, shoulder and neck landmarks and maps nine weighted POLYGON joints
to the corresponding Sidekick joints. The torso keeps its mesh topology,
original weight values, UVs and palette. It uses the Knight's existing skin
and ten demo clips. Its fitted bind pose matches within 0.001 mm.

The converter also transfers the Knight chest's feminine, muscular, skinny
and heavy shapes. It projects each fitted vertex onto the nearest triangle on
the stock chest and interpolates that triangle's authored displacement. It
recalculates the converted surface's normal changes for lighting. The Lab's
existing body sliders drive these shapes before skeletal animation. The
projection distances and maximum displacement for each shape are recorded in
`torso-fit.json`.

```sh
build/blender-tools/bin/python tools/fit_polygon_torso.py \
  --polygon build/polygon-animations-20261130/modular/character-variants.glb \
  --knight-assets build/sidekick-lab/art \
  --output build/sidekick-lab/polygon-torso-review

target/release/examples/sidekick_lab --combat \
  --assets build/sidekick-lab/polygon-torso-review \
  --evidence build/sidekick-lab/polygon-torso-review/native
```

This transfer is specific to this POLYGON torso and the Knight's adjacent
arm and waist pieces. Each new wearer or armour combination needs its own
seam and deformation checks.

Linux X11/Vulkan spot checks on llvmpipe verified the torso's actual morph
weights at each slider extreme and during a combined shape in idle, walk,
and a paused Combo A swing. The Radeon RX 7900 XTX desktop preview loaded
the same four shapes. See `build/sidekick-lab/polygon-torso-morph-final/`
for captures and weight traces. The heavy shape visibly flares at the waist.

The waist fit now tapers the Heavy blend below 1.19 m in the rest mesh and
lifts the front of the hem by up to 28 mm to uncover the belt. At full Heavy,
the lower hem measures 594 mm across, down from 660 mm. The upper Heavy
positions, the other three morphs and the neutral geometry are unchanged.
The X11/Vulkan checks repeated front and side Heavy views, walking and a
paused Combo A swing with combined sliders. Compare the captures in
`build/sidekick-lab/polygon-torso-waist-check-v1/`.

The stock Knight's separate front and side hip plates, back shield and
shoulder guards use the same four body sliders. The front plate tracks its
original mount against the torso belt, and the side plates track their mounts
against the top of the pants. Each plate moves with its local surface in all
three axes, preserving the neutral mount offset without chasing the widest
part of the thighs. The shoulder fit samples the torso and upper arms. The
shield translates and tilts to follow the change in depth from chest to hips.
All six keep their original neutral positions and skin weights. The Knight
preset has no separate rear hip plate. `torso-fit.json` records the three hip
mount translations and the shoulder and shield clearance measurements in the
bind pose.
Native Linux X11/Vulkan captures cover full Heavy from four sides, a full Muscle
shoulder view, Skinny, and a combined blend in Walk and Combo A. See
`build/sidekick-lab/polygon-torso-attachments-check-v3/`.
The hip mount revision was checked separately at full Muscle with Heavy at
zero, full Heavy with Muscle at zero, and both sliders at maximum during Walk
and Combo A. See `build/sidekick-lab/polygon-torso-hip-mount-check-v1/`.

The top of the pants also tapers toward the torso at full Heavy. The taper
fades through the upper hip band, and the side plates follow the corrected
pants surface at their original mounts. Across 90 matched side-seam samples,
the median outward step fell from 9.5 mm to zero. The largest sampled step
fell from 91.6 mm to 59.3 mm. Native front and side captures at full Heavy and
combined Walk and Combo A captures are in
`build/sidekick-lab/polygon-torso-waist-join-check-v2/`.

The lower torso now follows the belt's downward slope at full Heavy. Its
added drop from flank to front matches the pants at 48.7 mm, compared with
32.1 mm before. This change adjusts only the vertical Heavy displacement
below the chest. The front plate follows its revised mount. The radial
taper remains, and the maximum outward step across the same 90 side samples
fell to 46.3 mm. See `build/sidekick-lab/polygon-torso-belt-pitch-check-v1/`
for the full Heavy views and combined Walk and Combo A captures.

At full Heavy the side panels tuck up to 12 mm in the lower torso and 8 mm
in the upper pants, under the hip plates. This preserves the plate offsets
and the belt's drop. An offline posed mesh comparison found zero pants-to-side
plate intersecting triangle pairs at bind pose, down from 36. Torso-to-side
plate pairs dropped from 1,913 to 1,318 across bind pose and nine Idle, Walk,
and Combo A samples. The clipped regions in moving poses still need a visual
check. See `build/sidekick-lab/polygon-torso-hip-clearance-v2/offline-clearance.txt`.

At full Skinny the lower torso and upper pants also tuck underneath the side
plates. In the bind pose, torso-to-plate intersection pairs fell from 150 to
101, and pants-to-plate pairs fell from 144 to 29. At full Muscle and full
Heavy, each shoulder guard follows its mount on the converted torso. Against
the torso and upper arms, the median change in seating clearance relative to
neutral fell from 30–45 mm to 4–5 mm. Some intentional overlap around the mounts
remains. The shape projection method is reusable, but its waist clearances are
fit to this mesh and its neighbouring pieces. The separate slider extremes
and Heavy movement samples are in
`build/sidekick-lab/polygon-torso-skinny-shoulder-check-v2/`.

At full Heavy the shoulder guards now reshape their outer sleeve rims with the
upper arms while keeping the existing shoulder mount travel. The Muscle shape
keeps the earlier mount fit. Both stock elbow guards in the original Fantasy
Knights v1.0.7 FBXs have no shape keys. The upper-arm and forearm FBXs carry
all four. The conversion derives corresponding elbow shapes from the two
adjacent meshes and allows a small amount of room behind the elbow for Muscle
and Heavy. At bind pose the paired median rear clearance changed from about
−79 mm to +21 mm with Muscle and Heavy maxed, and from −35 mm to +16 mm with
Muscle and Skinny maxed. Negative clearance means the sampled guard sits
inside the sleeve. See the X11/Vulkan captures in
`build/sidekick-lab/polygon-torso-elbows-check-v1/` and sampled pose clearance
in `build/sidekick-lab/polygon-torso-elbows-v1/clearance-check.txt`.

The front and rear shoulder edges have additional room at full Heavy. A
fifth guard shape applies only when Muscle and Heavy are both above zero,
weighted by their product. This keeps the Muscle-only fit and adds clearance
to the rims when the arm shapes combine. With both sliders maxed, the sampled
bind-pose sleeve intersections fell from 570 to 384 pairs across both guards.
The neutral shape and shoulder mounts stay in place. Check the front, side,
rear and moving poses in `build/sidekick-lab/polygon-torso-shoulder-edges-framing-v1/`.
These clearances are tuned to the stock Knight lion-head guards. Other guards
need a separate fit against the torso and upper-arm meshes.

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
