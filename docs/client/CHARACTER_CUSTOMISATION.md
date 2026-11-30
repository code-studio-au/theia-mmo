# Character customisation reference pass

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
Base-hair hats use the pack's short base hair; face coverings hide beards and
no-hair coverings hide hairstyles. Hidden selections remain saved and reappear
when the covering is removed; their headings say "covered".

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
