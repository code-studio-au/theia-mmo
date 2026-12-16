# Character customisation reference pass

## In-game character creation

The native account roster opens the Sidekick Player customiser through
**Create Character**. Choose a faction and race, customise the appearance,
enter a character name, and create the character. The preview uses the
race's standard body and approved race defaults for facial features, hair,
and their colours. It saves the equipped parts and selected swatches. The
roster, world avatar and HUD portrait use the saved appearance. Existing
characters retain their POLYGON appearances. The standalone Sidekick Editor
remains available for NPC and wardrobe authoring.

The client discovers the prepared wardrobe at
`build/sidekick-customiser/art` in the local checkout or `art/sidekick` next
to the client binary. Use `--sidekick-assets DIR` to choose another prepared
directory. Prepare the six rigs' gameplay animation drivers with
`tools/prepare_sidekick_customiser.py --output DIR --player-motion-only`
when updating an existing bundle. The preparation tool needs the owned
Sidekick Lab animation bundles and the stock Knight game rig in
`build/sidekick-lab/game-player`. The game uses Sidekick idle, jump and
eight-direction walk and run clips, including while carrying a sword.
The jump samples the takeoff pose as the movement controller launches the
character. The driver also includes the mounted sword,
its ready stance and Sword Slash sequence. Halflings use the fitted shortsword.
Confirmed equipment shows or hides the weapon. Accepted sword swings use the
server's existing animation cues. Ordinary swings preserve lower-body
locomotion. The creator is unavailable when the Sidekick assets are missing.

Player selections use the checked-in Sidekick V1 catalogue. Its race order,
part indices and palette entries are part of saved appearances and must stay
stable. New catalogue versions can add choices without changing older
wardrobes. The account migration preserves existing rows. Run matching
client and server builds because the player identity datagram version changed.

## Sidekick faction and race customiser

The standalone P2-08/P2-09/P2-14/P3-03 customiser runs as an offline mode of
the native client. It uses the game’s navy-and-gold frame art, typefaces, courtyard,
buttons and palette controls. The faction tabs use the crests from the
Theia website. Choose Covenant for Human, Dwarf, Aelari, and Korrath, or
Dominion for Orc, Halfling, Vaelari, and Vorrath. Each race has
its own draft and live idle preview. Aelari and Vaelari reuse the Elf rig.
Korrath and Vorrath reuse the Goblin Fighters rig. The Orc starts in the
fitted plate outfit with the longer jaw, and the Halfling starts at the
1.25 m profile.
The backdrop follows the selected faction. Covenant shows its coastal
capital and Dominion shows its terraced highland capital.
Both display at their original brightness, with the character preview
directly over the painted foreground.
The full-body camera uses the same framing and zoom across race changes so
their relative heights are visible. The camera stays level while rotating
horizontally and zooming. Face close-up centres on each race's
head and restores the previous full-body framing when closed.
The current preview stays visible while a replacement loads. The replacement
appears once its idle animation has moved the arms out of the bind pose.
The Linux X11 viewer reproduced the flash before the fix. An equivalent
Mesa llvmpipe Vulkan run captured 1,531 frames across 27 race and faction
switches with no bind-pose flash.

In the Player customiser, each race uses its assigned body base and wrap.
Heads, teeth and tongues match the saved default looks. Eyes, noses, brows,
ears and other separate features are grouped in the Face tab.
Muscle and Skinny / Heavy use the values captured from the approved saved
looks, including when loading older saves, resetting a look or opening a
race for the first time. The Body section sits above Appearance in the left
panel. Male and Female stay visible while browsing parts. Skin colour
returns the palette to skin tones. Editor mode also shows the body blend
sliders and provides a Skin / wrap button for the body-wrap picker. The
category panel keeps slot buttons above a scrollable list of part thumbnails.
Each slot numbers its choices Outfit 1, Outfit 2, and so on.
Each thumbnail renders the actual fitted mesh as it scrolls into view, using
the current body shape and colours. Select a tile to equip that part.
In Player mode, **Reset Part** restores the selected slot to the race's default
while keeping its colours. Older Player looks fill missing core body parts
from the race preset. The Editor offers **Remove selected part**.
Changing the primary Skin 01 colour also updates both ears and the nose.
Those parts keep their separate controls for individual edits.
Player skin, ear and nose colours use eight light-to-dark swatches per race,
including its approved saved skin tone. Reset colour restores that tone for
Skin 01, ears and nose. Existing saved colours load as entered. RGB sliders
are available in Editor mode. Player hair, brows and facial hair use natural
tones. Eyes use muted iris colours and neutral highlights. Armour and clothing
use muted dyes, with a separate palette for metal.
Selecting a torso prefers a clothing colour when the part has one.
Male and Female set the body blend to 0 and 1. Older saved looks with an
intermediate blend load with the nearest option, with 0.5 loading as Female.
The Editor browser uses native Sidekick parts and the fitted POLYGON capes
03–15. Editor looks keep those capes and their dyes. Other imported accessories
are cleared, and imported body pieces are replaced with the corresponding
race preset pieces.
The source catalogue supplies one base head for Orc, Korrath, and Vorrath.
Their separate ears, brows, hair and other features remain editable.

From the checkout, prepare the owned assets and run the development client:

```sh
build/blender-tools/bin/python tools/prepare_sidekick_customiser.py \
  --output build/sidekick-customiser/art
target/release/theia-client --sidekick-customiser
target/release/theia-client --sidekick-editor
```

The Editor uses the same preview and race catalogue for authoring NPC looks,
with editable heads, teeth, tongues, body wraps, body blends and facial
expressions. It saves to
`build/sidekick-customiser/editor-look.json` by default. The Player customiser
continues to use `build/sidekick-customiser/look.json`. Both entry points run
offline. Integration with the game's Create Character flow is pending.

Preparation reads the prepared Sidekick Lab bundles under `build/sidekick-lab`.
Pass `--previous-catalogue <path>` to migrate saves from the catalogue being replaced.
The approved POLYGON Cape 03–15 bundle lives under
`build/sidekick-customiser/approved-capes`. Use `--cape-source <directory>` to
load the fitted capes from another prepared bundle.
It reuses the Human and Elf rigs, Dwarf and Halfling fits, and the fitted Orc
head and armour. The catalogue verifies slot and race membership before
applying a saved look. On launch, the customiser opens in Standard view and
applies the saved race's colours, hair, face and body settings to that preview.
Player edits are kept for the current session. The Editor has **Reset look**,
**Load look** and **Save look**. **Load look** restores the saved set and shows
the selected race's saved look in the current view. **Save look** writes the
current and edited race drafts to the local wardrobe file and fills missing
races with their source looks.
**View with armour** shows each race's saved or current outfit. **Standard**
previews its base body and underwear while keeping its face, hair, colours
and body shape. Race changes keep the selected view. Saving in Standard
still saves the complete outfit, and opening a gear category returns to the
armoured view. Existing Elf and Troll saves retain
their looks as Aelari and Korrath and seed any missing Vaelari and Vorrath
drafts.
Account admission continues to use the existing appearance catalogue.

The Armour and Standard views were checked on all eight saved looks,
including a save while Standard was selected, on Linux X11 with Mesa
llvmpipe Vulkan. The armoured front and side lineups share the same
camera distance and framing across both factions. Evidence is in
`build/sidekick-customiser/standard-view-verification/` and
`build/sidekick-customiser/armoured-race-shots/`.

The initial asset check verified 20,512 race-specific choices. The initial native check
edited hair, torso, Muscle and colour for every race, confirmed live idle,
filtered the option list, and round-tripped all six drafts. It also verified
that loading a part fitted to another race leaves the current look intact.
Evidence is under `build/sidekick-customiser/native-qualified/` on Linux X11
with Mesa llvmpipe Vulkan. Each outfit combination still has its own fit.

The fantasy accessory selection applies to the Back, Front Belt, Back Belt,
Left Hip and Right Hip slots across all eight races. The five accessory slots exclude Modern Police,
Sci-Fi Civilian, Sci-Fi Soldier, Troll Fighter 01, 02, and 10, and Viking
Warrior 01 and 10. Left Hip and Right Hip also exclude Viking Warrior 04
and Apocalypse Outlaws 04.
Editor mode provides the Headwear and Accessories sections. Player mode
omits both buttons and clears equipped head coverings, face attachments, and
all five accessory slots when opening or resetting a look.
Each component picker shows one entry per base variant and side. The
customiser prefers the Starter-pack copy when available. Existing saved looks
keep their equipped copy, and the corresponding tile stays selected.
The Hair slot excludes Sci-Fi Civilian 01 and 02. The Facial Hair slot
excludes Sci-Fi Civilian 01 and Sci-Fi Soldier 02 and 04.
The Player nose picker excludes Apocalypse Outlaw 01, 02, 04 and 06–10,
Pirate Captain 01, 02 and 05–09, and Sci-Fi Soldier 01–05 and 07–09.
Saved Player looks using those noses load the race's default nose. For
Human, Dwarf and Halfling, that is the nose from the approved saved look.
Saved looks load with retired parts removed and the other edits retained.
The eyebrow slots exclude Sci-Fi Soldier
02, 03, 05, and 09. Saved looks using these pieces fill missing eyebrows
with the race preset's native defaults.
Both Player ear pickers exclude Apocalypse Outlaw 03.
The ear slots retain only variant 06 from the Sci-Fi Soldier ears.
Saved looks fill missing ears with native defaults when a retired selection
is loaded.

The Outfit section's Torso and Hips slots exclude Apocalypse Outlaws 02,
03, and 05–10, Apocalypse Survivors 01–03, 05, and 06, Modern Civilians
06–09, 13, and 15–18, and all Modern Police variants.
The Torso slot also excludes Apocalypse Survivors 04, Modern Thug 01,
and every Sci-Fi Civilian and Sci-Fi Soldier variant.
Player mode excludes Modern Thug 09, Sci-Fi Civilian 02 and 09, and
Sci-Fi Soldier 01–04, 06, 09 and 10 from both leg slots. Both foot slots
exclude all Sci-Fi Soldier, Modern Police and Modern Thug variants, plus Modern
Civilian 01–03, 06, 08, 09 and 11–14. Both knee slots exclude all Sci-Fi
Civilian and Sci-Fi Soldier variants. Saved looks replace excluded parts
with the race preset's pieces.
Both Player shoulder slots exclude Apocalypse Outlaw 04 and 05, Elven
Warrior 03, Fantasy Sorcerer 01 and 04, Modern Civilian 01 and 02,
Modern Police 02, all Pirate Captain variants, Sci-Fi Civilian 01, 03
and 10, Sci-Fi Soldier 03–07, and Viking Warrior 03. Saved looks with
these shoulders restore the race preset's selection for that slot.

In the customiser's idle preview, front-belt and side-hip pieces keep their
authored joint poses while following the animated hip mounts. This preserves
the hanging orientation of pieces whose joints differ from the idle rig.
Viking Warrior 02 Front Belt uses corrected model-space geometry.
The reported Human hip pieces and Elf front belt were checked in the
Linux X11 viewer with Mesa llvmpipe Vulkan.

The Orc's left and right shoulder attachments now follow the upper arm's body
shapes around the mount. The asset preparation step fills missing Muscle,
Heavy, Skinny and body-type shapes, with bounded stretch for long ornaments.
Saved looks use the same attachment IDs and the meshes keep their skin weights.
When Elven Warrior 03 is equipped over Viking Warrior 03 on the same side,
the upper arm uses its original skin geometry and the Elven piece provides
the visible shoulder armour. The full Viking pauldron returns when that
Elven attachment is removed or replaced.
The Orc idle fit was checked from the front, side and rear on Linux X11 with
Mesa llvmpipe Vulkan, including Elven Warrior 03 at full Muscle with both
Heavy and Skinny.

The Halfling's shoulder joints sit 41 mm farther inward than the original
rig, with 34 mm taken out of each forearm. The default idle also tucks the
upper arms inward by 3.5°. The meshes, shape keys and skin bindings follow
the adjusted rig. The body height and hand grip offsets are preserved.
Front and side views were checked at the Skinny endpoint in Standard and
with the saved outfit on Linux X11 with Mesa llvmpipe Vulkan.
The thighs and calves are up to 14% slimmer. At the hips, width is reduced
by up to 10% and depth by 8%. The clothing fit tapers into the waist and
ankles, and hip accessories follow their shifted mounts. Leg length and foot
size are preserved.
Both Halfling body options have fuller upper arms and forearms, with extra
volume below the armpit and a gradual taper through the elbow to the wrist.
The additional volume at Muscle 0 and maximum Skinny fades as Muscle or
weight increases. Sleeves and guards follow the same shape. Matching base
skin parts share shading normals at the shoulder, elbow and wrist joins.

Cape 16 through Cape 20 use the authored mounts for Apocalypse Outlaws 04,
Elven Warrior 02, Fantasy Knight 02 and 11, and Fantasy Sorcerer 04,
respectively.
Capes 03 through 15 reuse the POLYGON meshes fitted to the upper back and
shoulders. All eight races offer the same 18 cape styles.

Elven Warrior 01, Fantasy Villager 03, and Viking Warrior 03 hair use
corrected model-space geometry on all six races. All fitted assets passed
bind-pose validation. The three styles were also checked on the Human idle
preview with Mesa llvmpipe Vulkan on Linux X11.
The Fantasy Villager 03 and Viking Warrior 03 and 09 head coverings also use
corrected model-space geometry, including the fitted Dwarf, Orc and Halfling
versions. Troll Fighter 05 offers an additional helmet with the axe removed.
The Viking Warrior 03 face attachment and Samurai Warrior 06 back attachment
use corrected model-space geometry. The Viking Warrior 09 pack sits closer
to the body and is scaled down for Dwarf and Halfling.

The moved accessories have a zone-editor catalogue under
`build/sidekick-customiser/art/asset-library/catalog.json`. It includes
placeable static versions and links to the original skinned parts. The
Fantasy Sorcerer 01 originals are retained under
`build/sidekick-customiser/art/reserved-spells/fantasy-sorcerer-01/`
for future spell work.

## Full modular catalogue — 28 November 2026

P2-08/P2-09, P2-14 and P3-02/P3-03. The user requested every available part
from the owned v1.3.2 pack, then a face thumbnail photographed from their actual
character on world entry. This supersedes the limited catalogue described below.
Prerequisites are the existing authoritative account/appearance flow, standard
Bevy skinned rendering and the qualified 22 animation clips.

`content/characters/modular-catalogue.json` maps all 720 source meshes into 29
bounded fields shared by Rust and Python. It includes 23 regular heads and 13
enclosed heads per body, 38 hairstyles, 18 male facial-hair styles, body-specific
eyebrows, ten independent clothing slots, all 28 head coverings, helmet/ear/back
attachments and independent left/right shoulders, elbows and knees, plus hips
attachments. Both starter outfits remain conveniences; selecting one resets the
ten clothing overrides. There are twelve skin tones (the original four keep their
indices) and four hair colours.
Clothing/armour choices are cosmetic and confer no items or gameplay attributes.

The navy/gold layout now has Body, Hair, Face, Features, Outfit, Arms, Legs,
Headwear and Accessories sections with actual model thumbnails, wheel scrolling
and a draggable scrollbar. Tiles contain larger, tightly framed previews without
option captions; accessible names remain. Male/female body choices appear in the
right panel under Body. The left panel switches to skin swatches for Body/Face/
Features, hair swatches for Hair, and dyes for clothing/headwear/accessories.
Both panels scroll independently where needed. Live rotation/zoom, name and
creation controls remain persistent. Unsupported options for the selected body are hidden.
Hair, Face, Features and Head Covering choices use two large tiles per row.
The thumbnail camera fits the posed head and visible attachments with padding.
Hair is shown at a slight angle to reveal more of its shape. Face and feature
tiles use an uncovered head so styled hair cannot hide the selected detail.
Face shows the 23 uncovered heads. Headwear includes the 13 enclosed heads
under Face coverings with their saved part indices preserved.
In a head covering tile, the camera pulls back for tall or wide gear to keep
the head and the entire covering inside the frame.
Elbow thumbnails show the outside of the worn plate. Hip thumbnails use the
attachment's worn position to show the outward-facing surface.
Enclosed heads hide separate hair, eyebrows, beards, ears and head coverings.
Hats and hoods hide scalp hair, including the fallback hair that previously
showed beneath hats. Face-only coverings hide beards and leave scalp hair visible.
Hidden selections remain saved and reappear when the covering is removed.
Their headings say "covered".

Appearance JSON v3 retains the seven original fields and the 22 v2 part indices,
then adds seven optional RGB colours. Null preserves that channel's original
texture; each RGB component is a byte. Migration 16 upgrades seven-byte looks to
29 bytes, and migration 17 appends seven canonical enable/RGB groups (57 bytes
total). Existing v1/v2 characters keep their original appearance and colours.
Rust, Python, SQL and the public identity codec validate lengths, choices and dye
encoding. Public metadata is PN04, at most 741 bytes for eight actors, with
authenticated protocol 16. Deploy matching client, server and launcher together.
The standalone launcher includes the catalogue and accepts legacy handoffs.

The context-sensitive colour panel exposes cloth, cloth trim, leather, leather trim, metal, metal
trim and dark metal. Twelve swatches and three byte-valued RGB sliders provide
custom colours, with per-channel and whole-outfit resets. Dye selection survives
part/body/outfit changes, save/reload, admission and public identity replication.
The colour picker uses the shared navy/gold panel style, framed swatches, a current
colour sample and labelled RGB sliders with numeric values and gold handles.
The converter reads the source shader masks as data, preserving their precedence,
then excludes hair, skin, scars, stubble, eyes and body art. Recolouring changes
only the masked diffuse pixels; normal Bevy lighting/shading still applies. Each
dyed actor reuses one image/material as colours change, rather than caching every
RGB combination. Attached inventory weapons keep their own materials. This is
cosmetic creation support, not an in-game dye item or economy system.

Option thumbnails retain source clothing/armour colours. They render at 224 px
per tile, with one sheet for each body and skin tone. The sheets use separately
rendered skin/scar/stubble masks. Apply the actual palette
RGB in linear light before Reinhard-luminance tonemapping (the same operator used
by the live preview), preserving pixels outside skin regions. Multiplying an
already tonemapped thumbnail made dark tones too dark and was replaced. Skin
swatches are sorted visually from light to dark without changing saved IDs. The selected skin tone loads through the
normal asset server. The displayed atlas stays visible until its replacement loads.
Both handles are released when leaving creation. Clothing dyes appear in the live character and
entry portrait; option tiles retain source clothing colours. Remove/reset symbols
replace the misleading full-character fallback tiles. Whole-body thumbnails
remain only for body selection and the two complete starter outfits. The client
rejects stale player assets with actionable conversion/thumbnail commands.

The HUD player portrait is a 256 x 256 face snapshot of the actual admitted local
character before gameplay readiness. A temporary standard Bevy camera renders
only that actor's visible meshes and materials, using a fixed 0.40 m square crop
centred on the eye-region positions measured from the male/female base meshes,
transformed through the current Head joint pose so idle breathing does not shift
the eyes within the crop.
Headwear never enlarges the crop; it is cut off at the target/frame edge. After GPU readback, the camera/light are retired and original
render layers restored. The immutable snapshot lasts for that world admission;
a different admitted actor clears it. The loading gate waits for capture, camera
retirement and confirmed GPU upload, then its existing four stable readiness
frames. The initial playable HUD therefore already contains the snapshot. This
is a face close-up, not a full-body
portrait or a pre-rendered generic face. Later equipment changes do not recapture
it until another entry.

The local POLYGON hero uses Base Locomotion Source Files v3 and Sword Combat
Source Files v5. To rebuild its 22 animations on the prepared modular rig:

```sh
animation_dir="$HOME/Downloads/Synty Models/Characters/Animation"
refresh=build/polygon-animation-refresh
build/blender-tools/bin/python tools/prepare_polygon_animations.py \
  --locomotion "$animation_dir/Base Locomotion Pack/ANIMATION_Base_Locomotion_SourceFiles_v3.zip" \
  --sword "$animation_dir/Sword Combat Pack/ANIMATION_Sword_Combat_SourceFiles_v5.zip" \
  --output "$refresh"
build/blender-tools/bin/python tools/convert_modular_hero.py \
  --prepared-model build/modular-hero-v2/art \
  --animation "$refresh/player/character.glb" \
  --output "$refresh/modular"
build/blender-tools/bin/python tools/verify_modular_hero.py "$refresh/modular" \
  --appearance-baseline build/modular-hero-v2/art \
  --animation-source "$refresh/player/character.glb"
```

After the verification passes, the refreshed pair of GLBs and
`modular-hero.json` can replace those files in the local player-art directory.
The existing option sheets are reusable when the appearance payload matches.
For a first build with the qualified model Unity package, use
`convert_modular_hero.py --package`, then generate and verify the sheets with
`render_character_thumbnails.py` and `verify_character_colours.py`.
Licensed payloads stay in ignored build directories.

Verification includes exact 720-part source/export/reachability coverage, all 22
clips sampled at 88 times per mesh, 65-joint normalized skinning, all field/body
bounds, canonical RGB enable bytes, both legacy SQL upgrades and saved-dye restart
round-trips. Two real encrypted peers retain all choices/dyes under UDP impairment.
The standalone launcher .deb includes the catalogue and validates schema 3 after
extraction independently of the checkout. Licensed payloads stay under ignored
`build/modular-hero-v2/`.

The native dye pass (`native-dyes-v1`) verifies seven channels, arbitrary RGB
slider input, single/all-channel resets, one reused texture per dyed actor, visible
skin-tone thumbnail changes, eight saved characters, process/database restart,
world entry and HUD pixels matching the frozen captured face. It predates the
final Body/left-colour-panel layout and fixed-crop/pre-entry gate; the final native
pass qualifies those changes separately. Linux X11, AMD Radeon RX 7900 XTX (RADV
NAVI31), Vulkan, Mesa 26.3.1 kisak; no native Windows execution is claimed.

The idle clip's head/hip loop seam is continuous (zero measured matrix delta;
maximum joint seam below 0.000005). Preview setup no longer reapplies layers and
animation setup to the entire hierarchy every frame. Unchanged choice state,
layout, atlas coordinates and model transforms no longer emit repeated updates.
Idle breathing remains intentional.

The 1920 × 1080 default-zoom preview could still jump between two pixel
positions. Its anchor used the previous rounded layout size, and moving the
fractional viewport changed how its bounds rounded on the next frame. The
anchor now derives the viewport dimensions and position together in physical
pixels from the window, UI scale and zoom, then passes them to Bevy UI. Native
layout qualification checks that the actual viewport bounds stay fixed on
successive settled frames. See STATUS for the before/after capture and zoom
and resize results.

Final `build/modular-hero-v2/native-entry-final/qualification.json` passes Body/
contextual colours, wheel/drag scrolling, all dye controls, saved appearance and
same-window entry. The first observed Playing state has the GPU-ready portrait
in its HUD; `fresh/portrait-check.json` records one capture, retired camera and
mean RGB HUD/snapshot errors of 3.00/2.55/2.28 out of 255. Reviewed
`fresh/dye-ui-preview.png` and `fresh/game/player-portrait.png`. Zero GPU
diagnostics. The focused final run uses two characters; the preceding dye run
covers eight-character quota and process/database restart. Final layout resize
screenshots are in `native-final-v2/fresh/`; that run subsequently caught the
GPU-observer registration occurring before RenderApp existed. Installation now
follows DefaultPlugins and the final entry check proves the gate releases.
372 client tests pass (five existing ignores), along with workspace all-target
denied-warning Clippy, formatting and release client build. Additional check
counts and platform limits are recorded in STATUS. No publication/deployment is
part of this change.

## Earlier reference pass

P3-03 / P2-14, 23 November 2026. Prerequisites: native account roster/admission,
versioned seven-field cosmetic catalogue, modular hero, approved v3 UI sprites and
standard Bevy preview camera. The user now requests the supplied reference layout,
superseding the earlier compact-form-only restriction. Presets remain omitted.

The creation screen has one category rail (Hair, Face, Features and Outfit), a
persistent Appearance panel for body and skin tone, a central live character,
category-specific choice tiles on the right and fixed bottom actions. Randomize
changes only valid cosmetic choices. The name field, inline invalid-name message,
Back and Create Character remain native controls using existing account commands.
No appearance protocol, persistence schema or gameplay attributes change.

Choice tiles select exact catalogue values. Body changes clear unsupported facial
hair. Race, markings, additional body shape/height/build, highlights, accessories,
eye colour and scars remain visibly disabled. There are no duplicated category
tabs, preset controls or invented cosmetic options. Existing saved characters
retain their values and the roster keeps its separate composition.

The preview ground point is centred between the appearance panels. Its invisible
horizontal-drag area stays in that gap; gold foot arrows and zoom/reset sit above
the bottom actions. Login and roster retain their existing window-relative layout.

`tools/render_character_thumbnails.py` renders a 32-cell, 2048×1024 transparent atlas
from the actual private `character-variants.glb`, using Blender CPU Cycles and the
same part selection as the converter. Neutral thumbnails retain source UV details;
body, face, hair, facial-hair and outfit tiles use the correct body variant. The
atlas and its source hash/provenance stay beside private player assets under build,
not in Git. Run:

```
build/blender-tools/bin/python tools/render_character_thumbnails.py \
  --players build/modular-hero-v1/art-v3
```

The client loads the optional atlas through its standard players asset source.
Without an exported atlas, labelled choices remain usable. No custom renderer or
per-thumbnail live 3D cameras are added.

Validation: 357 client tests pass (five existing skips), formatting, denied-warning
all-target Clippy and matched release builds. Exact logs:
`build/character-layout-v3-tests-final.log`, `character-layout-v3-clippy-final.log`
and `character-layout-v3-build-final.log`.

The complete native fresh/restarted account run passes in
`build/character-layout-native-v2/qualification.json`: normal native login,
category/choice selection, body/facial-hair constraints, randomization, inline name
validation, eight-character roster, saved appearance restoration and actual
same-window world entry after PostgreSQL restart. Screenshots identified footer
links and tile caption spacing for follow-up. The final visual follow-up passes
in `build/character-layout-native-v4/qualification.json`, covering creation and
roster at 3440×1400, 1720×1400 and 1720×700, drag/release, zoom/reset, new icons and
tile padding. These are one client's allocation-size checks, not two/four-account
load tests. The final follow-up intentionally skips unchanged login/settings and
world-entry checks; their earlier scope remains separate. Screenshots were reviewed.

Linux AMD Radeon RX 7900 XTX / RADV NAVI31 / Mesa 26.2.7 / Vulkan; zero GPU
diagnostics in both accepted native runs. Native v1 exposed a duplicate heading
component, fixed and covered by the widget-tree regression. Native v3 stopped on
desktop focus loss and is not accepted qualification. No Windows, additional
cosmetic catalogue, preview stability during palette loading or extreme UI-scale
layout claim is made by this slice.

Next user request: native Create Account matching the supplied gateway reference,
with actual account-service integration, bounded masked inputs, validation and
unsupported links/options disabled. Open the qualified current build full screen
for the user while implementing that follow-up.

## Preview continuity follow-up — 23 November 2026

A new cosmetic selection now resets only readiness for that requested appearance.
The last complete model remains visible while the new palette loads and the
preview settles. The shared modular-hero apply path already waits for a palette
before changing meshes/materials, so this retains a complete previous appearance.
Create/Enter still require the newly requested appearance to be ready. Leaving
preview-bearing pages resets both visibility and readiness, preserving an empty
account roster with no model. Successful new requests clear stale preview errors.

Opt-in native evidence counts every visible-session frame, hidden root/viewport
gaps, pending appearance frames and prematurely enabled Create/Enter actions.
`tools/qualify_account_registration.py --preview-check` exercises body, face,
hair, outfit and cold skin/hair palette changes, then checks the applied model and
creates the character. This is a client presentation change, not a gameplay,
account or appearance-protocol change.

Acceptance: 358 client tests (five existing skips), strict release all-target
Clippy, formatting/diff checks and client/server builds pass. The readiness
regression covers initial settling, unrelated pipeline work, a pending new
appearance, repeated selection and hiding on page exit. Native evidence:
`build/account-registration-native-preview-v1/qualification.json` reports 478
observed frames, 60 pending frames, zero hidden root/viewport gaps and zero early
Create/Enter enables. The final applied appearance was checked and the character
created; before/after screenshots were reviewed. Linux Vulkan / llvmpipe LLVM
21.1.8 / Mesa 26.2.7, isolated X display; two counted known surface-resize
`VUID-VkSwapchainCreateInfoKHR-pNext-07781` diagnostics and no others. This is not a
discrete-GPU performance claim or proof against every possible driver flicker.

For a full-colour HUD face atlas, run the same local Blender tool with
`--portraits`. It writes `appearance-portraits.png` and provenance next to the
private player assets, using the eight body/face combinations with their
default portrait palette. The original appearance option atlas remains
separate. The client uses the colour atlas when available and retains the
original thumbnails or generic icon as fallbacks.
