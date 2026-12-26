18 December 2026 — P2-11, P3-12 NPC selection and dialogue

Use the contact's existing capsule for mouse picking after the animated
model loads. Leave physics unchanged. Overhead names and quest markers
carry the observed contact key through the same selection, visibility
and interaction checks. Only the server can open a conversation. Verify
left-click selection, right-click dialogue, drag suppression and **F**
with a rendered NPC and an authoritative journal.

18 December 2026 — P1-10, P3-07/11/12/13/15, P4-02, P5-08/09/17/19 Ashen Reach

The [Dominion visits](../../content/zones/covenant/CONTINENT.md#visit-ashen-reach)
extend the R16 Covenant world. They require the reviewed heightmap,
Sidekick catalogue, Story campaign inputs and the existing server journal.
Keep all 20 existing regions intact. Region 21 uses a connected area of
unassigned land. Verify that grading only changes that land, the lookout
clears the terrain, and all roads and contact approaches are walkable.

Dialogue catalogue 3 pairs the two public lift choices. Resolve each
landing against collision at load. Check the open dialogue, actor, life,
combat state, distance and request sequence on the server. A successful
ride closes the dialogue and resets the movement stream. It grants no
quest credit. The two quests require a saved Dominion race and the second
requires completion of the first. Test both directions, stale requests,
wrong stations, inaccessible offers and journal recovery. Keep the four
Covenant routes, summons and XP curve unchanged.

The shared map retains the coast. Keep private landmark markers out of the
background artwork. Use the committed journal alliance to filter the map
list, pins, selected description, region hover and minimap title. Show
public labels while admission is pending. Map visibility is presentation
only. A player can still discover places by travelling there.

18 December 2026 — P2-04/05/07/09/12, P3-06/11/12/15

The normal and Classic codecs, fixed-step collision solver and existing
locomotion clips support movement without a separate burst action. Keep
strafe, jump, held-key latching and facing in agreement across authority
and prediction. Recheck melee roll boundaries, conditional critical draws,
profile hashes and combat feedback with the schema-2 profiles.

The [shared summons](../gameplay/COVENANT_SHARED_SUMMONS_ADMISSION.md) uses
the saved character appearance, four validated finale contacts and the
existing atomic journal and reward receipts. Acceptance checks include
wrong-route refusal, Q036 unlock, PostgreSQL restart and replay. Preserve
prior catalogue bindings for existing saves.

17 December 2026 — P1-10, P3-07/11/12/13/15, P4-02, P5-08/09/17/19 Covenant public routes

Revision 16 of the [local continent](../../content/zones/covenant/CONTINENT.md)
depends on the revision 15 terrain, the Sidekick resident sets, the story
registers and the existing quest and escort authority. Keep Seven Roads
and the earlier continental draft independently playable.
The [survey](../../content/zones/covenant/REVIEW.md) distinguishes ten
local jobs from the four opening itineraries.

The pass adds static, visual rock formations on steep slopes and varies
the steep terrain material in the game and editor. Preserve protected
road, city, encounter and contact space. Sample each road at intervals
of at most 20 m and check the nearest landmark or speaker. Record a
separate clearance test using the controller with the original slope,
collision, dialogue range and sightline requirements. Public yard checks
must begin on a road, pass through the entrances and work in reverse.

Reserve the travel area for every compiled escort during navigation
baking, including guides without a combat encounter. The authoritative
population load can reuse its verified navigation query during route
planning only with the same source and navigation identity. Ground each
route independently. Check equality with a fresh query, refusal of a
different manifest, rejection of a wrong elevation and release of the
shared patches once admission and group use end.

Verify all opening orders, optional pickups and hand-ins, failed answers
and retries, both branches of each choice and journal restoration with
fresh local characters. Compare native street, overview, landmark and
boundary views across all zones. An offscreen scene does not exercise
population movement or the HUD. A checkpoint run covers only the
objectives completed with actual client input.

17 December 2026 — P1-10, P3-07/11/12/13/15, P4-02, P5-08/09/17/19 Covenant racial openings

Revision 15 of [the local continent](../../content/zones/covenant/CONTINENT.md)
uses the previous translated road network, current Sidekick profiles, the
story registers and the existing simulation and journal. Keep Seven Roads
and the earlier continental build available independently. Retain the
original race, actor and encounter authority. The client chooses loaded
rigs from the profile, follows public motion cues and renders the
nearby roster. Distinct race starts select an appearance and starting
position. They do not grant quest credit or impose a race lock.

For acceptance, check map-mask origin counts and review the town, street
and steep faces in each region. Validate contact and quest approaches,
raised crossings, road connections and critical interiors using actual
capsule movement. Use fresh, separate characters for the four level 1–20
itineraries. Compare ordered completions and the restored profile, bag,
quest state and XP after database restart. The test driver can reposition
at supported story floors and use the normal respawn path after death.
The larger retained history spans more than one transport tick. Require
complete reassembly before client delivery. Full walking playthroughs,
play balance, public rollout and approval of the adapted story events
remain separate checks.

17 December 2026 — P1-10, P3-07/11/12/13/15, P4-02, P5-08/09/17/19 Covenant continent

Use the [separate local world](../../content/zones/covenant/CONTINENT.md)
to check the full survey and both capitals. Its inputs are the verified
master and mask, Seven Roads R9, the Human campaign draft and the local
art library. The earlier builds remain selectable. Retain the existing
authored-world loader, local render frames, static collision, editor,
navigation bake and authoritative simulation. Extend the bounded terrain,
scenery and contact budgets to admit this asset. The larger dialogue
catalogue needs 16-bit contact indices. Keep the old compact encoding for
smaller catalogues and test both paths.

Acceptance checks cover the contour outside S1, zone and chart alignment,
quest IDs and relocated rewards, road and contact access, palace floors,
pier access, campaign replay and persistence. Verify that changing view
distance adjusts both dressing and distance fog on the world camera.
The test-only quest runner may reposition the character at a validated
contact floor. Normal movement and saved positions keep their server checks.
Use the same-package controller tests to measure actual traversal. This
slice leaves region ownership, new level bands and hosted rollout open.

17 December 2026 — P3-07/11/12/15, P5-17 Seven Roads campaign pass

Derive the [campaign draft](../../content/zones/covenant/campaign/README.md)
from the reviewed local R9 export. Keep the terrain, controller, art,
population and stable job IDs. Use the sibling story register only during
authoring. Bind the Human Q001–036 route and seven selected regional quests
to their own identities. Keep older journal history separate. A shared
guard court and quay let us check the Human transition before a private
dungeon or further racial transitions are available.

The server filters dialogue by the current journal objective and derives
targeted kills from the victim’s authored spawn group. The client applies
the same visibility rules. Use existing server command, persistence and
reward paths for the playthrough. Only the opt-in test harness supplies
local peer observations. Check the required route independently, both
valid choices, retries, inventory and restart, then verify road and NPC
access with the controller. Retain separate evidence for real client input,
other platforms and multiplayer.

16 December 2026 — P3-06/07/09/14, P5-08/09/17/19 Covenant R9

Use the R8 terrain, settlements, art and animal homes as the baseline for
the [Seven Roads population pass](../../content/zones/covenant/README.md).
Halve the regional enemy totals, keeping bosses, guards, quest encounters
and ruin defenders. Retain one scout per wilderness clearing. Check
separation after projecting feet onto walkable ground. Prefer removing a
crowded neighbour when a region has a surplus of viable patrols.

The server selects and follows checked, closed routes. Store the patrol
choice in the schema-4 population configuration and include route geometry
in the existing identity checks. Earlier packages without the flag retain
their existing movement policy. Keep idle guards within their own posts
and leave combat perception, pursuit, return and respawn under the existing
rules. Check passage through the observer codec and a local client. The
[qualification record](../client/PUBLIC_CREATURE_ATTACKS.md) separates
simulation timing from rendering and connected play.

16 December 2026 — P1-09, P2-04/07/09/14, P3-06/07/09/11/12/14/15, P5-08/09/17/19 Covenant R8

Build the seven regions from the vacant draft and earlier road survey.
Keep previous local worlds intact. Use Zone Studio to grade the outlying
yards, then bind the chart, painted approaches, collision, navigation,
dialogue and creature homes to that surface. Derive the new capital wards
from the Human Heartlands settlement register. Keep their local additions
in the [Covenant content](../../content/zones/covenant/README.md).

Retain authored groups, neutral herds and camp leaders. Admit additional
individuals only after checking the floor, navigation and separation.
Precompute animal routes and index individual homes for local simulation.
Keep the authoritative health, movement and reward state independent of
camera visibility. Bound navigation queries at degenerate portals. Check
all roads in both directions and all resident approaches with the player
controller. Include high-speed riverbank crossings. Check the actual
account appearance, loaded sword ability and developer reset in a connected
session. Keep reset limited to the developer session and its saved spawn.

15 December 2026 — P1-10/P3-07/11/12/13/15/P5-04/08/09/17/19 Covenant regions

Use the vacant seven-region heightfield, the local Synty archive index,
the existing dialogue and population profiles and the sibling story
briefs to build [The Seven Roads](../../content/zones/covenant/README.md).
Keep the first terrain and scenery edits reproducible through Zone Studio
commands. Preserve the prior drafts. Bind repeated static scenery to the
export's terrain and prototypes. Let the editor and client share Bevy
meshes within nearby cells. Keep collision independent of visibility and
anchor sparse navigation at encounters and escorts when the player starts
in another region. Keep the connected dialogue list bounded while retaining
the active speaker.

For populated zones, reserve the central approach and four guard positions
at each graded site. Use local climate, height, roads and clearings to place
forest stands and wildlife. Bind the graded ground, foliage, encounter roster,
animation files, portraits and local chart to the checked export. The server
owns nearby actor selection, levels, damage, credit and respawn. The client
can reuse a matching preparation report for presentation. Keep the full
preparation checks on the server. Use shared Bevy model and graph assets,
with actor-specific animation state. Read the optional atlas camera angle
once when entering this map.

P3-14/P4-08 also cover imported motion and nameplates. Verify the counts
per region from the admitted positions and the HUD mask. Check bosses,
guard approaches, visibility limits, natural deaths, respawn, quest filters
and startup with damaged content. Report observer simulations separately
from connected client checks. Use the [art inventory](../../content/zones/covenant/IMPORTS.md)
and [presentation guide](../client/ENEMY_PRESENTATION.md) for reproduction.

Check source attribution and placement clearance, verify each package,
walk every public road in both directions with the authoritative world
collision, and check access to the contacts and the mine camera. Inspect
the results in the editor and the Linux GPU renderer. Exercise login,
movement and the map at each start and check quest credit against the
server. Record separate results for offline movement, scenery captures
and connected play in [implementation status](../STATUS.md).

6 December 2026 — P2-09/P3-14 Sidekick jump and directional locomotion

Use the existing Sidekick locomotion sources on each fitted player rig and
reuse the Classic direction selector and gait phase mapping. The movement
controller still owns takeoff and ground contact. Accept a complete set of
root-stationary clips on all six rigs and exercise the visible avatar's
walk, run, jump and sword carry in the connected client.

6 December 2026 — P2-09/P2-14/P3-14 Sidekick creation and sword run

Reuse the wardrobe orbit, render-to-texture previews and existing Sidekick
locomotion and weapon assets. Check three different race heights at the same
full-body zoom, the face close-up and paired Face controls. Verify sword equip,
running with the carry blend and transition back to Ready in the native client.

6 December 2026 — P2-09/P3-08/P3-14 Sidekick sword presentation

Reuse the public main-hand state, animated Sidekick weapon socket and
authoritative sword cues. Rebuild the six race drivers with their rigid
weapon meshes and sword clips. The Halfling uses the fitted shortsword.
Accept equip in the normal inventory, a visible weapon on the local
Sidekick, and an accepted sword action that plays the race's attack pose
and returns to the ready stance.

6 December 2026 — P2-08/P2-09/P2-14/P3-03 Sidekick player creation

Reuse the native account roster, Sidekick Player wardrobe, public character
identity and HUD portrait capture. The local playable slice requires the
prepared six-rig wardrobe and base locomotion drivers, existing gameplay
assets and matching client/server versions. Accept a faction/race choice,
saved parts and swatches, the same appearance after account reload, and a
posed world avatar and HUD portrait in the original client window. Existing
POLYGON looks still use their original renderer and storage format.

30 November 2026 — P1-10/P5-19 static pack browsing and import

Reuse the Synty Unity inventory, static GLB exporter, scenery catalogue
admission and standard Bevy model preview. The pilot requires the local
Ancient Empire Unity archive and Blender Python environment. Check that a
source-only browse displays prefab thumbnails with an empty conversion cache,
that preview is reusable for import, and that a selected asset is placeable
and survives an editor restart. Character, effect and collision conversion
remain separate work.

30 November 2026 — P2-09/P3-14 POLYGON animation source refresh

Reuse the current POLYGON source archives, the existing modular character
catalogue and Bevy's current animation slots and masks. Check all 22 mapped
FBX clips against their GLB poses, exact appearance payload equivalence,
admission and a connected sword attack with the normal player-art path.

29 November 2026 — P2-09/P3-14 Sidekick Sword Slash sequence

Use the default action slot's existing authoritative Sword Slash cue to play
the Knight's three linked full-body clips and authored recovery. Prerequisites
are the staged Knight package, a sword equipped and a valid hostile attack.
Check all four phases, one server ability, the full-body source pose and an ordinary
swing on the same rig. Clients with the earlier Knight package use the single
strike. The POLYGON hero uses its own sword animation.

P3-06 adds three timed impacts in the Sidekick development profile. Reuse the
authoritative ability-damage resolver and cast lifetime for each impact. Check
one start, three independent damage rolls at 20, 30 and 60 Hz, cancellation
after equipment changes and the connected Knight's three damage events.

29 November 2026 — P2-09/P3-14 continuous sword strike poses

Reuse the existing game rigs, authoritative cues and Bevy animation masks.
Keep the sword-ready or moving lower-body phase through attacks. Ease in and
out from the rendered upper-body pose. Use the authored head and neck curves
and dampen lateral motion at the lower spine. Acceptance covers ordinary and
special swings, measured recovery, source curve comparisons for the head and
neck and native input on both rigs.

29 November 2026 — P2-09/P3-08/P3-14 Knight player visual

Reuse the lab's qualified stock Knight, standard Bevy skinning, authority-owned
movement, equipment and sword cues. Stage a development player asset package
with directional motion, grip, an upper-body strike and a death clip. Acceptance
covers actual input in a connected local game, a swap away and back, preserved
weapon attachment in motion, authoritative melee damage and fresh-life recovery.
See [Knight playtest](../assets/SIDEKICK_LAB.md#test-the-knight-in-theia).

29 November 2026 — P2-08/P2-09/P5-19 Sidekick sword test

Use the prepared Fantasy Knight preset, owned Sidekick locomotion and sword
clips, and Bevy animation graphs. Acceptance covers a compatible shared rig,
in-place locomotion, the linked sword sequence, the source weapon socket,
armour deformation at the source frames, and restoring the editor look after
the demo. See [Sidekick lab](../assets/SIDEKICK_LAB.md#fantasy-knight-sword-demo).

29 November 2026 — P2-08/P2-09/P5-19 isolated Sidekick lab

Use the owned Sidekick Unity sources, the official palette/database and standard
Bevy glTF, morph targets, PBR and UI. Keep this as a standalone client example,
independent of account/server state and existing character creation. Acceptance
covers all source references and converted bind poses, native preset browsing,
part/body/face/colour editing, and validated local save/reset/reload. Animation
retargeting, Unity shader parity and production rig/performance integration are
separate work. See [Sidekick lab](../assets/SIDEKICK_LAB.md).

28 November 2026 — P3-07/P3-11/P3-13/P3-15/P5-17 Covenant settlement rebuild

Keep the existing seven-zone heightfield and region mask. Rebuild Millhaven
and Stoneford in one authoring document. Connect the village freight road
to the Stoneford crossing and place Greyfall off the freight route. Bind
the modular contacts and quest stages to the existing journal. Publish
separated spawn groups with independently checked local approach paths.
Keep the per-client target limit while admitting more authoritative lives
across the two towns and freight road.

Acceptance covers editor save and reload, bridge and freight road
clearance, authoritative neutral and hostile behavior, rank after
respawn, character-bound level scaling, and the town-to-quarry journal.
See [Covenant settlement authoring](../../content/zones/covenant/README.md).

28 November 2026 — P3-07/P5-17 attackable wildlife

Reuse saved spawn-group polygons, seeded placement, prepared patrols and
server-owned combat lives. Add rabbits and foxes as named groups alongside the
current pursuing wolf population. Validate long idle pauses, a player closing
the gap on fleeing prey, single-hit player kills, wolf chase and strike, and
fresh lives at the original spawn feet. Keep public target species and animation
selection consistent across respawn. Qualify Millhaven and Stoneford through
the population exporter and a connected client.

28 November 2026 — P2-10/P3-13/P3-15/P5-04/P5-17 biome terrain materials

Reuse the saved heightfield, imported terrain editor and authored world export.
Blend grass, dirt, cliff rock, sand and snow from elevation, slope, biome,
season and the existing paint strokes. Keep collision and navigation on the
original heightfield. Acceptance covers saved paint and settings, matched
weights across tile seams, the Millhaven escort route, alpine snow and a desert
palette through the editor and game. A named region profile reuses the Covenant
overview bounds for material transitions. The asset browser saves separate
scenery sets for the base biome and named regions. Add opt-in near-field
grass using Bevy mesh/material instancing, with F7 authoring and a separate
player Vegetation Quality setting. Millhaven exercises the grass and route
materials, and Stoneford exercises rocky terrain and scenery. See
[saved terrain](../world/SAVED_TERRAIN.md).

28 November 2026 — P2-09/P2-11/P2-14/P3-07/P3-11/P3-12/P5-17 modular contacts and escort combat

Build on the qualified modular rig, explicit targeting, authored NPC contacts,
follow objectives, synchronous navigation preflight and normal population
combat. Give placed NPC markers saved role looks, modular parts and escort
settings without introducing a parallel document format. Validate candidate
wolf locations and approaches before publishing. Extend the existing follow
objective to gate readiness on the assigned wolf lives and return to the
meeting point. Tab must exclude new targets beyond the search radius and display
the correct portrait throughout a wolf-to-wolf swap.

Acceptance covers native appearance/preset/assist changes, ordinary save and
reopen, export of both wolf counts, repeat spell and sword use, participant
finishing blows, turn-in at the tree and both Tab directions inside and outside
range. See [NPC and escort behavior](../gameplay/NPC_DIALOGUE_FOUNDATION.md).

28 November 2026 — P2-08/P2-09/P2-14/P3-02/P3-03 full cosmetic catalogue:
Prerequisites: existing authoritative account/appearance persistence and public
identity stream; standard Bevy skinned rendering, 22 qualified animation clips,
and native account/creation/roster flow. Import the owned pack's complete 720-part
catalogue, retain legacy looks through bounded upgrades, use standard UI for
category scrolling and custom RGB dyes, and capture the actual admitted character
once for a face-only HUD portrait. Body choices move to the right panel; colours
on the left follow the category. No new renderer, service, inventory authority or
cosmetic economy is introduced. Acceptance covers all meshes/fields, validated
RGB bytes and reset behavior, legacy migrations/restart, two encrypted peers,
native scrolling/colour selection/resize/entry and a frozen HUD snapshot.
See [implementation and evidence](../client/CHARACTER_CUSTOMISATION.md).

23 November 2026 — P6-09/P2-14/P3-01 launcher reference and login readiness:
Build on the existing standalone GTK application, verified local installer and
guarded account service. Reference artwork guides the shell and release states.
A read-only loopback readiness response reports account listener startup
without involving the simulation or a new service. Acceptance covers click,
resize and keyboard-safe GTK controls, install/transfer/update/ready states,
real account listener checks and installed-client sign-in. See GAME_LAUNCHER.md.

23 November 2026 — P2-14 Stoneford HUD reference:
Rounded unit frames, saved portrait choices, authoritative vitals and effects,
a framed minimap and world map, a gold skill dock and a violet XP strip now use
the approved theme. 363 client tests, 29 Python tests, strict checks and release
build pass. Three offscreen allocation sizes pass. Native selected Wolf and
seven-zone map hover pass on Linux Vulkan llvmpipe with zero GPU diagnostics.
See IN_GAME_HUD.md for exact scope and the native resize limitation.

23 November 2026 — P3-01/P3-03 native account switching:
Back to Login revokes the session before clearing the roster and preview.
A failed sign-out keeps the current account available for retry. 25 Python
tests, 362 client tests (five skips), strict checks and native two-account
sign-out, empty roster, restored roster and world entry pass. Linux Vulkan
llvmpipe, zero GPU diagnostics. See GAME_FRONTEND.md. The next user-directed
P2-14 slice is the in-game HUD reference pass.

23 November 2026 — P4-12/P2-14 contained chat history:
Long unbroken messages now wrap within the history viewport, with horizontal
clipping as a fallback. Losing window focus cancels drafts while preserving
submission/receipt tracking and connected status. 362 client tests (five skips),
strict checks and two native accounts pass; actual text width is checked against
the viewport. Linux Vulkan llvmpipe, zero GPU diagnostics in both clients. See
../LOCAL_CHAT.md. Next: P3-01/P3-03 return from character selection to native login,
revoking the current account session and clearing the roster before switching.

23 November 2026 — P4-12/P2-08/P2-09 late join and remote speech:
Fixed the shared startup timeout that could terminate an established client when
a new remote character spawned. Each visual now has its own bounded instantiation
timer. 362 client tests (five skips), strict checks and two native accounts pass:
distinct saved bodies, bidirectional Say, Area exclusion, long bubble wrapping and
retirement before expiry. Linux Vulkan llvmpipe, zero GPU diagnostics in both.
See ../LOCAL_CHAT.md and ../REFERENCE_SCENE.md. Next: contain long history text and preserve
correct chat status while the connected game window is unfocused.

23 November 2026 — P4-12/P2-14 Say speech bubbles:
Confirmed Say delivery now renders bounded, noninteractive overhead bubbles on
visible player models; Area stays in history. One per speaker, eight maximum,
six-second lifetime; hidden/off-screen/occluded actors and old history cannot
produce bubbles. 361 client tests (five skips), strict checks and native normal-
account self-Say/Area/expiry/input checks pass. Linux Vulkan llvmpipe, zero GPU
diagnostics. See ../LOCAL_CHAT.md for evidence and limits. Next: two-client remote
presentation qualification; no new chat authority or channels.

23 November 2026 — P3-03/P2-14 preview continuity:
Cosmetic changes retain the last complete visible model while new appearance
readiness settles; Create/Enter remain gated. Empty rosters still show no model.
358 client tests (five skips), strict checks and native body/face/hair/outfit/
palette changes pass: 478 frames, 60 pending, zero visibility gaps or early actions.
Final applied appearance and character creation verified. Linux Vulkan llvmpipe;
two counted known surface-resize diagnostics. See ../CHARACTER_CUSTOMISATION.md for scope and evidence.
Next backlog slice: bounded Say-only speech bubbles from confirmed chat delivery,
without revealing actors that are not already rendered.

23 November 2026 — P3-01/P2-14 native Create Account:
Implemented the reference-style Bevy form through the owned Keycloak provider and
existing code/PKCE account flow. Registration opens an empty roster; character
creation and restart/sign-in restore the same saved account character. Unsupported
terms/privacy/news stay disabled. Portrait has no sword, a feathered mist backing,
subtle divider, full-height crop and external bottom-left Back to Login. Shared
icon inputs have extra text padding. 358 client tests (five skips), 12 Python tests,
strict lint/build and isolated native/provider checks pass. See ../ACCOUNT_REGISTRATION.md for exact
evidence, counted resize diagnostic and local-provider/deployment limits.

23 November 2026 — P3-03/P2-14 character reference layout accepted:
Existing seven-field appearance and authoritative account persistence remain the
source of truth. Standard Bevy UI selects catalogue values directly; an optional
private offline-rendered thumbnail atlas adds no live render cameras. One category
rail, persistent body/skin controls, bounded preview drag and fixed actions follow
the user reference without presets. Invalid combinations remain impossible.
357 client tests, strict checks and native account/restart/layout checks pass; see
../CHARACTER_CUSTOMISATION.md. Next: P3-01 native registration through the account
provider, with masked bounded inputs and no browser login or invented legal text.

23 November 2026 — P4-12 normal-account native chat accepted:
Prerequisites: qualified chat router/worker, Classic account admission, native
frontend and shared Bevy UI. Explicit area profile wraps complete Classic identity
before party identity on both endpoints and prediction. Bounded composer queues
validated text to the existing worker; only authenticated inbox facts render.
No new service, simulation I/O or gameplay authority. Acceptance passes account/
SQL entry, encrypted Say/Area self-echo, saved names, refusal, typing isolation,
cancel/focus/held-key handling and stable input layout. See ../LOCAL_CHAT.md.
Next P3-03/P2-14 slice: reference character layout over existing cosmetic catalogue;
no presets, duplicated category tabs or invented supported appearance capabilities.

23 November 2026 — P3-03/P2-14 responsive frontend and preview controls:
Prerequisites: approved v3 art, native account flow, standard Bevy UI and isolated
preview camera. Cover-cropped backgrounds fill actual window allocations; controls
anchor independently to window dimensions. Invisible model-area drag changes only
preview yaw; bounded zoom/reset does not affect gameplay camera or actor state.
Acceptance: login/creation/eight-character roster at single/half/quarter allocations,
mouse drag/release/zoom/reset, readable selected text and zero GPU diagnostics.
See ../UI_SPRITE_INTEGRATION.md for executed qualification.

22 November 2026 — P2-14 regenerated game sprite integration:
Prerequisites: qualified v3 export, shared native widgets, account/character flow,
preference store and existing HUD windows. Embed versioned atlases/metadata and
use standard Bevy slicing with explicit density; no renderer, service, authority
or protocol changes. Acceptance covers live state selection, disabled controls,
keyboard/mouse ownership, settings rollback, native screens and GPU diagnostics.
See ../UI_SPRITE_INTEGRATION.md for executed evidence and limits.

22 November 2026 — P3-03/P2-14 reference-kit presentation refinement:
Prerequisites: working native account screens, standard Bevy widgets, preference
resources and existing inventory/quest/party/map/ability windows. Shared nine-slice
navy/gold panels, button states, icons, compact roster and reference menu layouts
extend those surfaces. Unsupported controls are visibly disabled. General/combat
log presentation preserves server facts; sending chat remains pending P4-12 client
integration. No new simulation authority, renderer or service. Acceptance includes
widget construction, disabled controls, settings rollback/persistence, native
screen/input inspection and GPU diagnostics. See STATUS for executed evidence.

22 November 2026 — P3-01/P3-03, P2-08/P2-09, P2-14 native frontend/theme:
Build on the existing owned account provider/service, appearance persistence,
Renet admission, standard Bevy widgets and modular GLTF renderer. Dedicated
account roster/preview, private loopback credential handoff and shared decorative
UI skin add no simulation I/O, client gameplay authority or protocol changes.
VSync and UI-size controls use the existing preference resources/store. Native
login supports the owned development provider only; future launcher updates and
production authentication remain separate. Concrete acceptance includes native
invalid/valid sign-in, empty/full roster, restart/entry, responsive layout,
mouse/keyboard controls and a stable ready preview. See GAME_FRONTEND.md and STATUS.

22 November 2026 — P3-01/P3-03, P2-08/P2-09 native game entry:
Prerequisites are the implemented account APIs, PostgreSQL appearance persistence,
authenticated Renet admission, modular hero catalogue and loading readiness gate.
Standard Bevy widgets, GLTF animation and isolated preview render target provide
Login → roster → creation → gameplay in one window. Existing async launcher work
owns OIDC and ticket acquisition; simulation has no new account I/O. No protocol,
world-authority or terrain format change. Native fresh/restart appearance and
same-window checks pass at normal/small sizes with zero final GPU diagnostics.
The local service lifecycle and browser authentication remain explicit limits.
See GAME_FRONTEND.md and STATUS.md; prior title deferral below is superseded.

22 November 2026 — P2-08/P2-09, P3-03 modular hero creation:
Build on the owned asset converter, standard Bevy renderer/skinning/UI, existing
account picker, async PostgreSQL publisher and authenticated Renet admission.
Prerequisites are present; no custom renderer, simulation I/O, client authority,
new service or terrain-format change is introduced. Concrete acceptance covers
valid/invalid catalogue input, actual SQL restart/ownership/rollback, bounded PN02
metadata, two real authenticated native clients and saved-preview restoration.
Those checks pass in the modular hero evidence set; final protocol is 14. Equipment
armour mapping and the standalone title launcher remain separate. See MODULAR_HERO.md.

22 November 2026 — P5-17 asset group transforms:
Use transient viewport selection over existing placement IDs and the standard
Bevy handles/outline rendering. Move preserves offsets; yaw and uniform scale
share the bounds-centre pivot in checked global f64 coordinates. Preview commits
as one validated transaction and supports exact undo; the bounded edit budget
covers every supported asset in a document. Terrain and guide/volume authoring
remain separate. CPU regressions and isolated native RX 7900 XTX input/render/save
checks pass; see STATUS and ZONE_EDITOR for controls, evidence and limitations.
No runtime protocol or persisted selection-group format was added.

22 November 2026 — P2-08 imported Millhaven manual performance:
Manual editor/imported playtest launchers now default to matching release builds.
Nearby was already reducing residency to 81 tiles; the slow session used debug
binaries. Same stationary imported village, Nearby and 3440x1400 with editor closed:
39.96 FPS / 25.02 ms debug versus 496.86 FPS / 2.01 ms release, uncapped, no input
injection or quality reduction. Matching optimized editor is reopened with its local
services. Build/launcher/strict checks pass; see STATUS and build/mhp-20261122b/report.json
for device, exact scope and limits. No route or Windows performance claim.

22 November 2026 — P5-17 large smoothing and centre-height area flattening:
Smooth radius now reaches 160 m (5x). New Flatten area holds the exact initial
centre height, with an adjustable outer transition and optional deterministic
Perlin bumps controlled by height/width sliders. Imported schema-18 journals retain
undo/cancel/save and shared samples. Native rendering identified and resolved a
coarse-mesh/brush overlay mismatch: the existing bounded 25-tile fine region follows
the active brush. Zone/editor suites, focused final regressions, strict lint/build
and native RX 7900 XTX rendering/save/reload checks pass; see STATUS and ZONE_EDITOR.
Runtime publishing and Windows execution remain separate; all changes stay local.

17 November 2026 — P2-04 / P2-14 reset recovery and P3-15 gentler pass 2:
F10 Developer Reset position uses trusted local-owner controls and server collision-
prepared teleport to the original spawn, clearing fall/prediction state while
preserving speed. Single-surface local walkthroughs automatically recover below
terrain; ordinary/account/cave behavior is unchanged. Disconnected sessions require
relaunch. This safeguards recovery without claiming the original CCD bug is fixed.
The user-approved second smoothing/60% scaling pass is available separately as
build/covenant-seven-gentle-v2, with original and v1 sources retained. See STATUS
for source metrics, tests, native Reset proof and exact limits.

17 November 2026 — P5-17 / P3-15 / P2-14 gentle regional terrain and maps:
The seven-zone 7296 x 8192 m editor and separate 2 m walkthrough are ready locally.
Whole-master smoothing/60% height scaling preserve originals and shared samples.
Map M, seven hover boundaries, Graphics/Developer HUD and the larger-view minimap
fix pass focused suites and Linux native checks; see STATUS for exact scope/evidence.
The editor and normal playtest are open. Further terrain design, publishing editor
journals, native Windows and whole-continent capacity remain separate work.

17 November 2026 — P2-04 / P2-14 / P3-15 original H1/H2 developer walkthrough:
User scope: load Millhaven and Stoneford directly from Covenant_All_20_Zone_Heightmaps_v1.zip,
with Graphics HUD and a new F10 Developer running-speed multiplier. The older
4 km Millhaven preview and World Machine edits are explicitly excluded. Verify
both shared-grid crops against the archive master, preserve elevations/relative
placement and convert only to admitted 2 m terrain tiles with outer edge padding.
Prerequisites: saved terrain, encrypted local Renet, Classic fixed-step prediction,
Graphics menu and bounded owner-management queue. Developer speed is explicit
local-loopback ticket-server opt-in; requests use a local file and bounded owner
queue, never player wire input. Separate DT03 correction envelope carries accepted
1/2/4/8/16 multipliers; ordinary TP03 remains strict normal speed. Multiply running
only, preserve walk/jump/gravity/collision/readiness and reset new sessions to 1×.
Acceptance: immutable source proof, unit/authority/prediction/wire/UI regressions,
strict Clippy/fmt, matching binaries, native controls and both original zones,
then leave the requested manual walkthrough open. Accepted at this scope: targeted
network/authority/Classic suites, 331 client tests, strict Clippy/fmt and builds;
actual Millhaven menu/speed/Graphics interaction and input-free Stoneford native
rendering pass. Manual walkthrough is open. See STATUS for evidence/limitations.

17 November 2026 — P2-06 / P2-08 / P2-14 Graphics view-distance control:
New user request: put view distance in Graphics after cancelling the earlier
terrain-specific maximum-view task. Reuse that local bounded visual policy;
prerequisites are the saved-terrain streamer and existing local Graphics store.
Nearby/Far/Maximum apply live, persist with legacy-safe defaults, and restore
camera clipping when reduced. Maximum uses a full saved zone up to 32 x 32 tiles,
otherwise a bounded 15-tile radius. Preserve near detail, collision and authority.
Acceptance: actual widget guards/save/reload, ring bounds/camera restoration,
client suite, strict Clippy/fmt, build, native menu and live residency/cleanup.
This does not resume terrain design or change the open editor. Accepted on Linux:
330 tests, strict Clippy/fmt/build and actual native menu/restart/460→289→81
residency, mesh cleanup and camera restoration pass. See STATUS and
build/graphics-view-checks/native/qualification.json. No Windows claim.

17 November 2026 — P2-06 / P2-08 / P3-15 earlier full-zone terrain view (cancelled):
The user cancelled this task before its build completed. Its local visual policy
is reused by the separately requested Graphics control above. Historical plan:
The user requested maximum terrain/chunk view in the WM v3 walkthrough. The
current 81-tile visual ring hides distant surrounding mountains; the editor
already shows all 460 tiles. Add an opt-in client-only full saved-zone view,
bounded to 32 x 32 tiles. Retain near source detail, existing far LOD, one-job
visual workers, nearby collision and authoritative readiness. Extend only the
camera far plane to cover the package diagonal. Acceptance: policy/camera tests,
client regressions, fmt/strict Clippy, optimized build and actual native 460-tile
residency/distant visibility, movement, memory and physics checks. Preserve the
open editor and terrain documents. No server streaming-capacity claim.

17 November 2026 — P5-17 / P3-15 imported terrain editing:
User scope: implement sculpt/paint and persistent undoable editing on the full
imported zone. Prerequisites are the accepted schema-16 source binding, full-zone
renderer, shared stroke command engine and bounded camera coordinates. Use the
existing brushes with a schema-17 deterministic journal and shared edited tile
caches. Acceptance covers all tools at 1/2/4 m, seams, outer edges, normalized paint,
atomic refusals, unchanged source files, live preview/cancel, one undo per drag,
save/reload and native mesh/normal checks. Retain Bevy rendering and the existing
8-create/2-replace frame budgets. Runtime publication and Windows remain separate.

17 November 2026 — P5-17 / P3-15 imported-zone authoring:
User request: add editor support for the complete imported Millhaven zone and
open it for scene navigation/object editing. Actual prerequisites are verified
saved height tiles, checked centered coordinates, the existing document/history
model and camera-relative editor navigation. Acceptance: full 4096 x 3072 m
coverage, exact close-up terrain picking, placement/transform/save/reload/undo
at distant sites, bounded mesh detail, preserved source and prior draft, CPU
regressions, strict Clippy/fmt and native Bevy rendering. Imported sculpt/paint,
object publication to the walkthrough and embedded offline play remain deferred.

17 November 2026 — P2-14 / P3-15 / P5-17 direction follow-up:
User walkthrough feedback exposed a reflected +Z-north / +X-east map and editor
navigation tied to world axes after camera orbit. Keep +Z north, pair it with
-X east across the overview/minimap, and retain exact source positions. Editor
perspective WASD follows camera bearing on the horizontal plane; orthographic
planes and mouse pan/orbit remain. Prerequisites are the accepted map package
and existing view controls. Acceptance includes cardinal D-key turns, projected
forward/right agreement, actual editor camera-controls WASD checks with unchanged
document, client/editor suites, strict Clippy/fmt and native rendered checks.

17 November 2026 — P2-14 / P3-15 full-zone map overview:
The user supplied MMO map references and requested orientation relative to the
whole Millhaven zone, village and bandit caves. Prerequisites are the accepted
terrain package, source feature coordinates, checked position/facing and Bevy
UI. Bind complete offline cartography to the exact package; show a live player
arrow, source landmarks and straight-line distances without loading more terrain.
M/button/Escape use ordinary UI ownership; preserve manual movement and targets.
The matching local minimap adopts source +Z north so both maps agree. Reuse the
existing mouse-gesture tracker in this terrain-only session, independently of
targeting. Scope, asset provenance and acceptance are in ZONE_OVERVIEW.md/STATUS.
No quest-log expansion, gameplay movement requests, content migration or Windows
qualification is implied. The editor and its unsaved draft remain preserved.

17 November 2026 — P1-10 / P2-06/07/08 / P3-13/15 full Millhaven walkthrough:
The user's next playable slice is the entire supplied 4,096 x 3,072 m terrain.
Use the accepted saved-terrain loader, checked origins, bounded workers and
Classic Renet authority/prediction. Rectangular v2 packages retain all 1 m source
samples; fine collision uses standard Avian heightfields, near Bevy meshes retain
full detail and distant meshes use 4 m spacing. Legacy v1 packages are preserved.
Actual prerequisites and acceptance are in IMPORTED_HEIGHTFIELDS.md and STATUS.
This is terrain traversal, not a full-map editor, account/content migration,
navigation qualification, Windows proof or MMO-scale capacity result. Keep the
existing editor and its unsaved draft; water/bridges/scenery remain separate.

16 November 2026 — P2-08 VSync control:
User-approved follow-up to the Graphics FPS cap: independent saved On/Off choice,
default On, strict FIFO for tear-free presentation and AutoNoVsync for Off. Uses
Bevy's standard native window update; no renderer, simulation or display-mode
changes. Prerequisites were accepted Graphics widgets, async preferences and
render pacing. 315 client tests, strict client Clippy/fmt and release build pass.
Native 60 Hz evidence: On/cap60 59.82 FPS; On/Unlimited 60.00; Off/Unlimited 490.28.
Small/wide native-GPU widget previews fit with zero diagnostics. STATUS records
exact reports and scope; native Windows remains separate. Editor stays open with
its unsaved draft; next account launch uses the installed optimized client.

16 November 2026 — P2-08 optimized playtests and Graphics FPS cap:
Prerequisites: current authenticated population launch, accepted F10/debug controls,
ordinary Bevy 0.20 render schedule and async local UI preferences. First establish
the optimized Millhaven baseline (503 FPS vs 39 FPS debug at the same stationary
3440x1400 spawn, editor running), then implement the user's requested Graphics
page and persistent local cap. No terrain simplification, gameplay-rate change,
new renderer or mismatched Bevy plugin. Native final 30/60/120/Unlimited caps measure
29.95/59.80/119.16/485.09 FPS; small/wide GPU layouts pass with zero diagnostics.
312 client tests, strict client Clippy/fmt/release build and 30 focused Python tests
pass. STATUS records exact evidence, invalid v1 sample and native/telemetry scope.
The existing editor remains open; its next account launch uses the new optimized
client/server and shared graphics preferences. No native Windows or broader
scene/route/MMO capacity claim. No push.

16 November 2026 — P2-08 solo work-area follow-up:
Ordinary solo account/population launches now use the existing Bevy 1/1 placement
path, clamping the requested size to the desktop work area like paired/quadrant
launches. Prerequisites are the accepted work-area parser and post-map placement.
Acceptance: native 3440x1400 viewport at 0,0 on Linux RX 7900 XTX / Vulkan, no GPU
diagnostics; 309 client tests (five ignored), strict Clippy/fmt and 43 Python tests
(one skipped) pass. See build/solo-interface-native-v1/qualification.json and
build/solo-interface-checks.json. F10 after loading/release passes InputPlugin
regression coverage; no native keyboard acceptance or reproduced shortcut bug is
claimed. The existing editor remains open for manual account population playtests.

16 November 2026 — P2-02/P2-08 loading implementation; manual editor handoff:
Connected Classic clients now use the initial loading cover independently of the
optional HUD skin. Six real readiness milestones drive the bar; percentage text
is removed. The world camera prepares normally but skips its window write until
entry. Native windows remain hidden until loading frames are ready; the user
confirmed the scene/T-pose flash stopped. Test-window tiling now runs after native
mapping, with actual desktop bounds checked by the two-account harness.
Millhaven uses the supplied sunset PNG unchanged, preserving its title/aspect ratio
and avoiding a duplicate heading. The current starter-valley package ID is its
legacy alias; other zones retain the generic art. Provenance is in content/ui/loading.
308 client tests pass (five ignored), with fmt, strict all-target client Clippy and
build passing: build/loading-ui-checks.json. New regressions cover progress,
window visibility, camera output, post-map tiling and exact artwork selection.
Native runs established real entry, held-input isolation and several complete
fresh-account party flows, but final paired/restart/quadrant acceptance remains
incomplete. Interrupted/failing v4–v10 runs are not final acceptance; latest
Millhaven startup captures are under build/loading-ui-paired-v10/fresh/.
The user requested manual use, then the editor only. Automated game drivers have
exited; the editor is open via tools/edit_zone.py --no-build. Do not restart desktop
input automation while the user is using it. Retain local changes; no push.

16 November 2026 — P2-02/P2-08 loading startup correction in progress:
The user observed an unfinished world/T-pose before the loading cover and requested
0–100% progress. Keep the 3D camera active for genuine pipeline preparation but
skip its final window write until entry; a separate standard Bevy 2D camera owns
an opaque clear and explicitly targeted loading UI. Keep gameplay UI bound to the
world camera. The user still observed a native startup flash in v4/v5; these are
not acceptance. Now create the window hidden and reveal it only after stable
loading frames. The user confirms no flash with this change, but reports stacked
windows: defer tiling until native mapping and check actual desktop bounds.
Remove the numeric percentage text per subsequent user feedback. Verify cold first frames, error/cancel and party input after entry.
Progress counts six equally weighted completed readiness milestones: connection,
world, characters, owner-chunk authority, renderer and stable completion. Count
only their completed prefix, retract on lost readiness and show 100% for a frame
before entering play. This measures readiness milestones, not bytes or predicted
time. No timer-driven percentage or new server authority is introduced.

16 November 2026 — P2-02/P2-08 initial loading presentation in progress:
Prerequisites: accepted authored-scene pipeline warm-up (97cdac16), real
chunk-ready acknowledgement, P3-01/P3-03 admission and existing character assets.
Implement an initial-only standard Bevy UI overlay with original embedded valley
art, actual named readiness stages, a measured framed preparation bar,
tip and Cancel/Close. Gate player commands until connected, configured world and
character presentation, stable renderer and current owner chunk acknowledgement
are ready. Do not reopen loading artwork over later readiness retractions. Keep
startup failures visible with a close action; retain failure exits for diagnostic
clients without this overlay. Editor account playtests inherit it. Title and
character roster remain subsequent slices. Acceptance: transition/error/cancel/
stale-ack/input tests, fmt/strict Clippy/client build, native 1720x1400 and
1720x700 startup captures, ordinary input after entry, early cancel/failure, and
existing two-account party flow/restart without readiness regressions.

16 November 2026 — P4-11 shared-marker presentation accepted:
A compact Unit marks palette beside the member frames assigns the eight original
symbols through cda0608a's authoritative private-party protocol. Leaders can mark
the selected member, NPC or enemy, clear that unit or clear all. Nonleaders see
read-only controls. Exact painted owner/revision/selection, pending requests and
latest target intent protect actions; no optimistic assignment or implicit
selection, movement, facing or attack. Escape closes the palette before clearing
the target; focus loss closes it. Names come from admitted/authored content.
Ordinary Bevy ImageNode widgets display marks above current visible units and on
the selected target frame. Original code-defined symbols avoid font-glyph or
external-art dependencies. Overhead rendering requires current loaded identity,
visible rendered transforms, static-world line of sight, a 60-metre camera range
and viewport bounds; it publishes no extra positions. Distant member marks still
appear in the selected-target frame. Promotion preserves marks; departure and
party dissolution remove them through the accepted authority lifecycle.
295 client tests pass (four skips), including stale identity/selection/leader,
loaded-observation and distinct symbol-image checks. Strict all-target client
Clippy, fmt, client build and Python compilation pass:
build/party-marks-ui-checks.json. Server/editor compatibility is unchanged from
the matched cda0608a builds and protocol acceptance.
Actual two-account native mouse/keyboard runs pass at 1720x1400 and 1720x700,
fresh and after PostgreSQL/server restart. Each flow covers 27 actions (14 mark
commands plus 13 membership actions), all eight shared NPC symbols, member marks,
reassignment, clear-unit/all, disabled nonleader commands, target-frame symbols,
unchanged movement/facing/combat/quests/bags, promotion retention and removal.
The final 244px palette is measured not to overlap the player frame. Evidence:
build/party-marks-ui-paired-v4/qualification.json (213.31 seconds) and
build/party-marks-ui-quadrants-v4/qualification.json (205.28 seconds).
Final palette captures at both heights were visually inspected. Linux RX 7900
XTX / RADV NAVI31 / Vulkan / Mesa 26.2.6; zero GPU diagnostics and scene-readiness
retractions. The quadrant run uses two accounts in two quarter-screen tiles;
no four-account gameplay or native Windows claim. Early quadrant attempts picked
an offscreen marker anchor or had incorrect wrapper fixture paths. The first
passing UI exposed an eight-pixel player-frame overlap; narrowed layout v4 is the
acceptance run. Editor account playtests inherit the controls; native evidence
uses an editor-exported package. Next: the adopted loading/title/character-
selection flow, starting with genuine world readiness. Continue locally until
Stop; no push.

16 November 2026 — P4-11 shared unit-mark authority accepted:
Party profile v5 / PQ02 / PS03 carries eight bounded, party-private symbols.
Leaders can assign, clear a unit or clear all; reassignment preserves one symbol
per unit and one unit per symbol. Requests validate exact current members or
relevant living enemies/available NPCs, with existing revision, rate and replay
guards. Marking changes no selection, movement, facing or attack. Marks survive
interest loss, promotion and member death/respawn; creature death, NPC retirement,
member departure and party dissolution clear the affected marks. Creature respawn
uses a fresh identity. Leader-only permissions and range policy are explicit
Theia decisions, not claimed Classic rules. No extra positions or stats replicate.
407 core, 905 network (36 skips) and 292 client tests (four skips) pass. Actual
three-peer encrypted flows prove sharing, outsider isolation, permissions,
reassignment/clear and unchanged poses/selection. World tests cover lifecycle at
20/30/60 Hz. Strict all-target core/network/client/server/editor Clippy, fmt and
matching client/server/editor builds pass: build/party-marks-checks.json and
party-marks-*-tests.log. The inventory admission test now stops its synthetic
owners after the server, fixing a fixture-only shutdown race exposed by the suite.
This is the protocol prerequisite; no palette or rendered symbols yet, and no new
native GPU or Windows claim. Next: marker controls, overhead and target-frame
symbols, with native two-account checks at both tile heights. Editor playtests
inherit the matched protocol. Continue locally until Stop; no push.

16 November 2026 — P4-11 selected-member presentation accepted:
Left-click an exact current member frame to select that member through TG02.
The selected frame shows the trusted name and authoritative health/mana, and the
compact frame gains a white selection border. Member widgets stay separate from
hostile ability eligibility and enemy health; NPC selection replaces the member
presentation. Latest requested target identity blocks an old hostile observation
from receiving an action-bar spell while a newer selection/clear is in flight.
Right-click menus and UI drag ownership remain intact. Promotion retains the
selection; Escape/Backspace and membership departure clear it. No invented member
portrait, level or status, no remote-player mesh-click targeting, no shared marks.
292 client tests pass (four skips), including epoch/membership/identity guards,
partial/zero/unavailable resource repaint and the old-hostile intent race. Strict
all-target client Clippy, fmt, matching build and Python compilation pass:
build/party-target-ui-checks.json. Network authority remains qualified by 77052381.
Native two-account mouse/keyboard controls pass at 1720x1400 and 1720x700, both
fresh and after PostgreSQL/server restart: eight member selections and all 13
membership actions per flow, real rendered names/bars, NPC replacement without
dialogue, no implicit movement/facing/cast, clear/promotion/removal lifecycle,
unchanged quests/bags and zero scene-readiness retractions/GPU diagnostics.
Evidence: build/party-target-ui-paired-v3/qualification.json (178.84s),
build/party-target-ui-quadrants-v4/qualification.json (171.95s).
Both accepted selected-member captures were visually inspected. Linux RX 7900
XTX / RADV NAVI31 / Vulkan / Mesa 26.2.6; no native Windows run. Quadrant evidence
uses two accounts in two quarter-screen tiles, not four-account gameplay.
Earlier attempts stopped at harness focus/fixture/output mistakes or an NPC click
covered by the target HUD. The final harness chooses a visible unobscured NPC.
Editor account playtests inherit these controls without additional options.
Next: party-scoped authoritative shared unit marks, then the adopted title,
character-selection and loading flow. Continue locally until Stop; no push.

16 November 2026 — current P4-11 selected-member UI slice:
Prerequisite 77052381 supplies authoritative friendly selection. Left-click exact
current compact member frames; use server-confirmed membership/epoch for the
target name and real health/mana. Separate member resource widgets from hostile
ability eligibility; compare the latest requested target with the observed hostile
before allowing action-bar casts, preventing an in-flight friendly selection from
casting at the old enemy. Preserve right-click menus, drag/focus ownership,
Escape/Backspace, hostile Tab search and NPC replacement. No fabricated portrait,
level or status. Qualify model/lifecycle/input guards and native two-account
selection/clear/replacement/removal with actual bars at both tile heights.

16 November 2026 — P4-11 friendly party-selection authority accepted:
Targeting profile v2 / TG02 separates selected-member identity from selected
hostile identity and its candidate list. Exact current other party members can
be selected throughout the bounded world, without publishing extra positions or
stats. This party-wide range policy is a Theia extension, not a verified Classic
range rule. No player enters hostile search/mesh/combat lists. Selection changes
stop previous autoattack without changing pose/facing; spell/melee authority still
rejects player targets. Death/respawn and leadership changes retain selection;
leave, kick, dissolution and disconnect clear it, and old incarnations cannot be
selected. Legacy TG01 and ambiguous friendly/hostile frames are rejected.
The complete network suite passes 903 tests (36 skips), including 544
library tests, actual encrypted three-peer selection/switch/clear/outsider refusal,
private views, no-cost hostile-spell refusal, disconnect/leave cleanup, bounded
codec checks, and 20/30/60 Hz real death/respawn and autoattack cancellation.
The strengthened distant-request/kick lifecycle test also passes separately.
289 client tests pass (four skips); matching client/server/editor build, fmt and
strict all-target network/client/server/editor Clippy pass. See
build/party-selection-checks.json, party-selection-*-tests.log and
party-selection-distance-test.log. No rendering change or new native GPU/Windows
claim in this prerequisite. Frame selection/target presentation follows next;
shared marks and the adopted title/selection/loading flow remain later work.
Continue locally under the user's until-Stop authorization. No push authorized.

16 November 2026 — current P4-11 friendly selection prerequisite:
After local context-menu commit 226c2eae, extend the bounded targeting profile
with a separate selected-member identity, mutually exclusive with the hostile
selection. Keep players out of hostile search/mesh/combat lists and publish no
additional position or resource data. Only exact current other party members may
be selected, across the bounded world (explicit Theia policy matching private
vitals); death/interest loss preserve selection, departure/dissolution/disconnect
clear it. Selecting a member stops prior autoattack without facing or movement.
Require codec/version refusal, 20/30/60 Hz lifecycle and combat isolation, actual
encrypted selection/outsider refusal/cleanup, existing hostile regressions and
matching client/server/editor checks. Frame UI and native rendering follow after
this authority/protocol prerequisite; no new rendered UI is claimed here.

16 November 2026 — P4-11 member context menus accepted:
Right-click a compact member frame for its trusted name, role, Manage and Close.
Only the current leader sees Promote/Remove; these reuse existing server commands,
painted owner/revision/member guards and the shared pending reservation. Resource
updates keep the menu; membership/revision changes, disconnection and focus loss
retire it. Escape closes context before Party. Outside dismissal and frame drags
retain UI ownership without steering, facing changes or world actions.
289 client tests pass (four skips), including authority-derived stale/role guards,
keyboard ordering and both viewport clamps. Build, fmt, denied-warning all-target
client Clippy and Python compilation pass; build/party-menu-checks.json.
Native two-account controls at 1720x1400 and 1720x700 pass all 13 membership actions
through fresh and PostgreSQL/server-restored accounts, with actual context-menu
promotion/removal, nonleader permissions, Manage/Close, Escape/outside/focus
dismissal, unchanged progression and zero readiness retractions/GPU diagnostics.
Evidence: build/party-menu-paired-v2/qualification.json (160.22 seconds) and
build/party-menu-quadrants-v2/qualification.json (156.95 seconds).
Both menu captures were visually inspected. Linux RX 7900 XTX / RADV NAVI31 /
Vulkan / Mesa 26.2.6; no Windows run. Quadrant checks use two accounts in the
first two tiles, not four-account gameplay. V1 stopped at a test-harness variable
collision after promotion; v2 fixes the harness and is the acceptance run.
Editor account playtests inherit the client controls with no extra options.
Next P4-11 prerequisite: distinguish authoritative friendly party selection from
hostile targets before enabling frame selection and shared unit marks. The
adopted title/selection/loading flow remains subsequent work. Continue locally;
no push authorized.

16 November 2026 — current P4-11 member context-menu slice:
Prerequisites: 2401c48f private vitals, de9cf9e1 native compact frames. Right-click
an exact current member frame to open a bounded menu beside it. Promote/Remove
reuse the existing leader-only authority, shared pending reservation and painted
owner/revision/member guards. Resource updates keep the menu; membership changes,
connection loss and focus loss retire it. Manage opens existing Party controls.
A transparent context backdrop consumes outside dismissal without world action;
Escape closes context before Party, and drags must not open a menu or steer.
No player targeting, combat or server-protocol change. Require authority/model
and native paired/quadrant action/gesture/lifecycle checks before acceptance.

16 November 2026 — P4-11 compact party member frames accepted:
Upper-left frames show other members' trusted names, leader labels and actual
health/mana, with initial badges until remote portraits are available. The header
opens existing Party controls. Resource changes repaint in place; leave/removal/
connection loss retires frames. No player targeting or context menu yet.
286 client tests pass (four skips), including five-member lifecycle and partial/
zero/unavailable repainting. Native two-account membership controls, rendered
names/leader labels/bar widths, frame retirement, Manage shortcut, drag ownership,
unchanged progression and PostgreSQL/server restart pass at both tile heights:
build/party-frames-paired-v2/qualification.json (147.80 seconds) and
build/party-frames-quadrants-v2/qualification.json (149.06 seconds).
Captures inspected; frames are 268x73 paired, 260x72 with quadrant UI scaling.
Linux RX 7900 XTX / RADV NAVI31 / Vulkan / Mesa 26.2.6; zero GPU diagnostics and
scene-readiness retractions, no Windows run. Native checks use two accounts and
full starting pools; maximum membership and partial/unavailable values are covered
headlessly, with changing spell costs also proven by the preceding encrypted
network slice. The v1 collapsed-name layout was fixed before acceptance.
Build, fmt, strict all-target client Clippy and Python compilation pass; see
build/party-frames-checks.json. Editor account playtests inherit the client UI.
Next slice: member context menus using existing promotion/removal authority,
painted revision/identity guards and native mouse/Escape checks. Continue locally;
no push authorized.

16 November 2026 — current P4-11 compact member-frame slice:
Prerequisite 2401c48f supplies private authoritative health/mana. Use standard Bevy
UI to show up to four other members at the upper left, with trusted names, leader
labels and numeric health/mana bars. Initial badges are deliberate placeholders
until authoritative remote appearance can supply a correct portrait. Unavailable
resources show empty bars and explicit text; never fabricate full bars. Keep
resource painting separate from membership/name/leader layout reconstruction.
The header opens the existing qualified Party management controls. Frames do not
select/attack/face a player; friendly targeting and member context actions are a
subsequent slice. Retire frames with membership/connection loss and preserve
pointer ownership. Require headless five-member/lifecycle/value checks and native
paired/quadrant rendered bars, labels, pointer ownership and restart evidence
before acceptance. Editor account playtests inherit the matching client binary.

16 November 2026 — P4-11 private party vitals foundation accepted:
Party profile v4 / PS02 now carries checked authoritative health/mana for exact
current party membership. Names remain same-world, stats remain party-private;
missing resource profiles are explicit unavailable values. Updates coalesce under
the existing bounded channel reserve without changing membership revisions.
541 network tests pass (18 skips): actual encrypted spell-cost delivery to a party
member, outsider isolation, departure cleanup, codec rejection, queue pressure,
and damage/death/respawn at 20/30/60 Hz. 284 client tests pass (four skips).
Matching client/server/editor build, fmt and denied-warning all-target Clippy pass;
see build/party-vitals-checks.json and logs. No rendering change or new native GPU
claim in this prerequisite. Continue with compact member frames and their native
paired/quadrant layout checks. No level/status icons or targeting/marks yet.
No push authorized.

16 November 2026 — invitation prompt accepted; next P4-11 member vitals:
Top-centre Accept/Decline passes actual two-account controls and restart at both
1720x1400 and 1720x700. See STATUS for evidence; expiry/stale guards also pass.
Next prerequisite for compact member frames: bounded authoritative health/mana
observations for current party members, with explicit unavailable values, private
party scope, membership/disconnect cleanup and versioned protocol binding. Reuse
existing combat vitals rather than deriving or predicting bars in the client.
Require codec rejection/coalescing, real encrypted party isolation and resource/
life changes before adopting the data in visible frames. Level/status icons,
member targeting and shared marks remain separate where data is not yet available.
Continue local commits and editor integration; no push authorized.

16 November 2026 — P4-11 compact invitation prompt:
Reuse the existing authenticated party invitation/revision/expiry and one-command
pending guard. When Party management is closed, show the trusted inviter name and
Accept/Decline in a top-centre nonmodal prompt below the test-route banner. Opening
Party hides the duplicate prompt; closing Party restores an unexpired invitation.
Do not dismiss it silently with Escape or steal gameplay keyboard focus. Native
UI picking owns mouse gestures beginning on the prompt. Cancel, expiry, replacement
and connection loss remove obsolete presentation; painted stale commands cannot
bind to a replacement invitation. This presentation is automatically available in
the editor's already-qualified account playtests because they enable party mode.
No new server protocol or gameplay formulas are introduced. Acceptance is tracked
in STATUS; member stats/marks and the title/loading flow remain separate slices.

16 November 2026 — tiled playtests accepted; continue P4-11 invitation UI:
Two panel-preserving 1720x1400 views and four 1720x700 quadrants pass actual
native geometry, four encrypted admissions and two-account shared-escort/restart
at the new size. Four editor slots/export and server spawn ownership pass; see
STATUS for exact evidence and Linux-only native scope. Next: top-centre incoming
invite with Accept/Decline while Party is closed, reusing existing authoritative
identity/expiry/revision/pending guards. Prerequisites are the qualified party
transport and standard Bevy UI input ownership. Acceptance: native decline,
cancel, accept and no world-click leakage at both tile heights, stale/expired
invitations, unchanged progression, format/strict Clippy and relevant tests.
Continue recommended implementation/editor slices with local commits until Stop;
no push authorized. Title/selection/loading/member stats/marks remain later slices.

16 November 2026 — P1-06 / P5-17 local view arrangement:
Adopt usable desktop halves for two clients and quadrants for four, preserving
the desktop panel as explicitly selected by the user. Standard Bevy borderless
windows take a launcher-provided desktop work-area hint; no custom renderer or
shared-input split-screen architecture. Four editor test slots retain checked
spawn binding and local-ticket scope. Exact acceptance is recorded in STATUS.
New front-end/party UI screenshot references remain planned presentation.

16 November — P2-02 / P2-08 scene readiness continuity accepted:
The reported NPC reload was global chunk-readiness withdrawal while newly visible
world pipelines compiled. Standard Bevy temporary culling overrides now prepare
every bounded authored-world mesh before movement. Initial complete coverage,
normal-culling restoration, camera sweep, genuine asset loss/recovery and rebase
pass on native Vulkan. Full two-account quests, shared escort and database/server
restart pass with 116 prepared pipelines and zero retractions in both clients and
both phases (283.92 seconds). 281 client tests, explicit GPU test, build, fmt and
strict Clippy pass. See ../STATUS.md. No startup loading screen is implemented;
user-reported issues take priority over the party UI layout reference.

16 November shared escort acceptance:
Native v2 passes in 295.44 seconds, including actual background rendered movement
in both clients, individual rewards and PostgreSQL/server restart. 538 network
tests (18 skips), fmt and strict all-target network/client/server/editor Clippy
pass. See STATUS/PARTIES. UI screenshots supplied today establish the next layout
reference; no new UI implementation or shared XP/loot/general credit is claimed.

15 November editor party account adoption acceptance:
Owned account Start enables parties; native export/create/select, Party [O], all
three travel quests, Stop and PostgreSQL restart pass. All 263 editor tests,
format/build/strict Clippy pass. See STATUS. Continue the shared-escort slice below.

P4-11 / P4-03, 16 November 2026 — shared escort slice accepted:
Prerequisites: qualified authenticated party membership, private committed escort
journals, prepared navmesh routes and ordinary contact replication. Participants
are current party members with the same committed Active escort. Advance one
shared journey when any living participant is within the existing 10-metre bound;
all participating views receive the same authoritative position. Unaccepted and
Ready/Completed characters retain their private contact state. Joining ongoing
participants adopts the furthest existing route progress; leaving forks at the
current position without rewinding. This merge policy is an explicit Theia rule.
Arrival still requires each living character to reach the destination range;
only their own durable journal becomes Ready and their own conversation completes
and rewards it. No shared XP/loot/general quest credit. Bind the behavior in the
party profile identity. Acceptance: 20/30/60-Hz range handoff, everyone-away stop,
nonparticipant/solo isolation, late join, departure, disconnect and arrival
eligibility; encrypted and native two-account contact observations with individual
turn-in, restart and standard format/Clippy/tests. These checks now pass; see
../STATUS.md and ../PARTIES.md for native v2 and fresh headless evidence.

15 November party movement regression acceptance:
The stationary v1 UI test missed an incompatible local prediction binding. The
exact full-profile binding and encrypted movement regressions now pass, along
with native two-account movement, membership and database restart in v3 (144.14
seconds). See STATUS/PARTIES. Editor full quest-flow qualification remains active.

15 November playable party acceptance:
Native two-account OIDC, all UI actions, preserved progress, server/PostgreSQL
restart and solo rejoin pass in 140.52 seconds with zero GPU diagnostics. 281
client tests, build, strict Clippy, format and launcher tests pass; see STATUS.
Next P4-11/P5-17: add qualified --parties to the editor's existing owned account
launch (not development Test Players), retain package/source and picker/Start/Stop
behavior, and verify the native editor/account flow. Shared quests remain later.

P4-11, 15 November 2026 — playable party controls:
Add explicit --parties to Classic account playtests and matching client preflight
identity. Standard Bevy Party [O] controls present trusted names, invitation
accept/decline/cancel, leader promotion/removal and leave. Preserve painted
revisions and reserve one click until acknowledgement. Interface Escape precedes
Party, then existing book/dialogue/document/loot/bag handling; world controls must
not consume that same Escape. Read-only diagnostics support owned-window tests.
Acceptance: real OIDC accounts at 1920x1440 each exercise every control, retain
identical quests/bags/XP, rejoin solo after server/PostgreSQL restart, source files
unchanged, native screenshots/GPU validation, client regressions and strict checks.
Normal launches remain opt-in; editor default adoption follows native acceptance.

15 November party transport prerequisite acceptance:
535 network tests pass (18 explicit skips), with actual three-worker encrypted
Classic and chat flows, codec invalid inputs and timeout/backpressure checks.
Format and strict all-target network/client/server Clippy pass. Continue to
application opt-in, standard Bevy Party controls and native account acceptance.
No OIDC, rendering or shared quest-credit claim for the headless tests.

15 November party authority prerequisite acceptance:
66 core and 525 network tests pass (18 explicit skips), including all-rate expiry,
World death/respawn/retirement and bounded mixed commands. Format and strict
all-target Clippy pass. No runtime transport/UI adoption yet. Continue with the
bounded codec and admitted transport/client integration, then native acceptance.

P4-11, 15 November 2026 — party membership foundation and integration:
Actual prerequisites are authenticated admitted actor identities, bounded headless
World lifecycle, encrypted control transport and existing Bevy UI/input ownership.
Group encounters are not a prerequisite for basic membership. Implement the
five-member authority, invitation expiry, leader controls and lifecycle first,
then wire named account sessions and a playable UI. See ../PARTIES.md for the
versioned Classic reference, explicit Theia policies and concrete acceptance.
Shared rewards/quests/escort behavior is not part of membership. Continue after
each local foundation/integration commit; no push is authorized.

15 November escort overview acceptance:
All 263 editor tests, build, strict Clippy and formatting pass. Native overview,
retained NPC/card, destination selection, collection-guide regression and source/
history preservation pass with zero GPU diagnostics. See STATUS and the native
screenshot. Continue with the first bounded party-membership slice; shared escort
journeys remain deferred until membership itself is implemented and qualified.

P4-03 / P5-17, 15 November 2026 — escort location overview:
Prerequisites: validated read-only quest context, linked destination markers,
checked zone-local coordinates and existing editor camera framing. Add View NPC
and destination beside Select destination marker in an escort quest card. Frame
both saved marker positions with bounded camera distance, retaining selected NPC,
orientation, source and Undo history. Guard busy/stale document/catalogue/marker
links before changing the view. This frames locations only, not a straight-line
navigation route. Acceptance: local and far-origin framing, selection/history and
orientation preservation, stale/busy refusal, native button use and screenshot,
editor regressions, format/strict Clippy and GPU validation.

15 November route banner acceptance:
Build, 279 client regressions, strict Clippy and format pass. Native UI bounds,
visual captures at both sizes, clickable travel, two-character quest flows and
PostgreSQL restart pass in route-banner-native-v3 with zero GPU diagnostics.
Next bounded slice: frame the selected NPC and escort destination together while
preserving NPC selection, camera orientation and source/history.

P2-14 / P4-03, 15 November 2026 — resumed automatic implementation:
The user renewed continuous local implementation/commits. Party escorts remain
explicitly deferred. Next slice addresses the observed AI route banner covering
ranger dialogue in the accepted native screenshots. Use standard Bevy UI to centre
the existing clickable banner in the top half-width region, with bounded wrapping;
retain its action and F7 controls. Prerequisites: checked paused routes, existing
native quest dialogue and read-only UI diagnostics. Verify actual non-overlap and
centering at 1920x1440 and 3440x1440, native button activation, quest interactions,
format/strict Clippy/client regressions and GPU diagnostics. No gameplay authority
or navigation changes. Continue to the next bounded slice after acceptance.

15 November running compass and two-account acceptance:
Local running change 9ed4fb99 passes client/authority/native checks. The complete
native two-account quest and PostgreSQL restart qualification passes in 293.96
seconds (v11), with source preservation and zero GPU diagnostics. Short restored
flows explicitly wait for 11 advancing background correction ticks. See STATUS.
The user's Stop ended broad automatic continuation; subsequent work was limited
to the requested running change and its integration checks. Shared party escorts
are recorded for later and deliberately remain unimplemented.

P4-03, 15 November 2026 — user-requested running compass AI travel:
Use normal Classic run input for checked AI routes on both outward and return
legs. Keep authored points, navigation/collision, corner-facing, corridor/start
checks, manual takeover and endpoint release unchanged. Validate 20/30/60/144 FPS
corner traversal and actual compass authority at 20/30/60 Hz, then rerun native
two-account collection/escort/restart with the faster travel. No pose writes or
new speed constants in gameplay authority. Broad automatic work remains stopped;
this request authorizes the running change and its integration checks.

15 November two-account integration finding, P2-02 / P3-11/12:
The native run exposed authored-scene readiness using total startup age as its
timeout after successful loading. A later GPU readiness retraction beyond two
minutes closed the client. Bound each uninterrupted pending interval instead;
retain startup and recovery failure bounds. Add a synthetic-time regression,
run native GPU readiness and repeat two-account quest travel with normal VSync
and background update policy. Background freshness uses movement correction ticks
(avatar-life frames publish only on changes), never unchanged cached journal data.

P3-11/12 / P4-03, 15 November 2026 — two-account quest travel isolation:
Prerequisites: private per-character follow/collection authority, accepted native
single-player travel, checked account package/paused compass route and existing
two-account OIDC/PostgreSQL/native harness. Add a focused native qualification:
two independently authenticated characters share one encrypted server, each client
renders 1920x1440. Complete collection, introduction and escort normally for each
player while checking the other player's journal/bag/XP and ranger position remain
private. Stop/drain, restart PostgreSQL/server and rejoin both exact characters;
require journal revision 9, XP 75, three completed quests and retained inventories.
Use only ordinary UI/movement/quest requests and owned disposable services/windows;
no pose writes, fixture progress grants, account secrets in Git or external services.
This qualifies independent solo quests in multiplayer, not shared party credit or
a new two-account editor launch mode. Fix concrete integration failures if found.

15 November named patrol controls acceptance:
All 261 editor tests, build/format and strict Clippy pass. Native cycling, clear,
Undo/Redo, invalid ID refusal, checked guide framing and export pass with unchanged
source and zero GPU diagnostics; see STATUS. Next review targets the two-player
quest isolation integration gap before choosing its smallest concrete slice.

P4-03 / P5-17, 15 November 2026 — named population patrol controls:
Prerequisites: schema-15 patrol assignment, validated shared edits/Undo, existing
inspector status names and checked camera-local conversion. Add Previous patrol,
Next patrol, Clear patrol and View patrol controls to the selected spawn group's
Attributes panel. Cycle only saved Patrol guides in stable ID order, including the
unassigned choice; retain numeric entry. Assignment still clears roaming in the
same undoable edit. Framing preserves group selection, camera orientation, source
and history. Disable/refuse without valid selection/guide or while busy. Acceptance:
multiple guide kinds/IDs, undo/redo, no save, checked far-origin framing, busy/stale
selection refusal, native named controls and export of the selected guide.

15 November population movement presentation acceptance:
All 278 client tests and strict Clippy pass. Native five-actor patrol records
3,279 blended frames and zero run switches, versus 121 before the fix; maximum
observed lag 0.7254 m and zero GPU diagnostics. STATUS records frame-stall and
stationary-camera limits. Next: named patrol selection and guide framing in the
spawn-group inspector, using the existing validated edit/history path.

P3-07 / P4-03, 15 November 2026 — population movement presentation:
Prerequisites: authored population patrol integration d67ed812 and native evidence
of 121 run-clip transitions during a walking patrol. Client startup currently
supplies interpolation speed only for singleton profiles. Enable the existing
TargetMotion/RemotePawn path for pursuing population definitions, using checked
movement speeds. Keep authority, interaction ranges, targeting and protocol
unchanged. Add render diagnostics and exercise discrete 20/30/60 Hz observations,
frame rates, stationary settling and fresh lives. Native acceptance repeats the
same encrypted five-actor patrol: interpolation active, blended motion, bounded
lag/speed and stable walk animation without repeated run switches. Preserve
singleton and passive behavior; no FPS or Windows claim.
The first native comparison enabled interpolation and reduced run transitions
from 121 to five, but render stalls still selected running during catch-up. Extend
gait observation to authoritative position/tick deltas, with walking/stall,
running, stop and discontinuity tests; keep the existing movement track unchanged.

15 November authored population patrol acceptance:
Strict zone/history and runtime preflight checks pass, as do all five actual
collision-driven patrols at 20/30/60 Hz. Native assignment/Undo/Redo/export and
connected movement pass with unchanged source and zero GPU diagnostics; see STATUS.
Next, correct the observed population presentation gap: startup enables target
interpolation only for singleton patrols, and native rigs repeatedly switch gaits.

P3-07 / P4-03 / P5-17, 15 November 2026 — explicit population patrol guides:
Prerequisites: saved Patrol guides, atomic spawn-group edits/export, prepared idle
excursions, navigation/capsule checks and corrected captured-anchor resumption.
Add an optional spawn-group Patrol guide reference (zone schema 15). Assignment
sets roaming radius to zero; explicit roaming and patrol cannot both be enabled.
Prepare each actor's home-to-guide out-and-back route outside ticks, preserving
authored sparse points and deriving checked steering. Initial Theia bounds: every
steering point within 64 m of that actor's home, at most 128 outward steering
points (255 including return), and existing 16-actor/pursuing-definition limits.
Reuse the current 1.5 m/s idle travel and 2–6 second pauses; no new Classic claim.
Expose the reference through exact editor fields/history and report it on export.
Acceptance: legacy compatibility, strict reference/schema/mode validation, atomic
refusal/undo, actual authored navigation/collision and authoritative repeated
travel at 20/30/60 Hz, native edit/export and moving clients. Keep geometry/source
and unrelated starter quests unchanged; no navigation search or I/O in ticks.

15 November interrupted roaming acceptance:
The regression first reproduced diagonal movement toward home after a captured-
anchor return, then passed corrected terrain/controller motion at all three tick
rates. All 522 network library tests and strict network/server Clippy pass. STATUS
records the headless scope; authored population patrol assignment is next.

15 November named road acceptance:
Native previous/next/manual selection passes through actual account export,
quest travel and durable restart, with exact 3440x1440 client viewports. All 259
editor tests and denied-warning Clippy pass; details and limits in STATUS.

P3-07 / P4-03, 15 November 2026 — interrupted population roaming:
The pursuit policy returns to its captured interruption anchor. Verify population
roaming preserves its current excursion/waypoint through combat instead of
restarting at home and cutting across unvalidated corners. Keep respawn at home,
existing pause/speed rules and no navigation or I/O inside fixed ticks. Acceptance:
reproduce the wrong post-return direction, then capture/return plus actual terrain
movement at 20/30/60 Hz resumes the interrupted segment and respawn resets progress.

P4-03 / P5-17, 15 November 2026 — named account test-road choices:
Prerequisites: optional account road field, paused checked route export and normal
Start/Stop. Add Previous/Next road and Manual controls with authored road names.
Only Road guides participate; preserve numeric entry and independent access-road
selection. Opening remains manual, and stale/busy/non-account drafts cannot change
the route through these controls. Acceptance: bounded cycling and name feedback,
no source/history mutation, hidden controls in other modes, native named selection
through actual account Start/play/Stop/restart and exact client viewport sizing.

15 November collection guide acceptance:
Bounded assets/no collision, far coordinates and lifecycle regressions pass. Native
compass focus displays the guide; selecting Elowen removes it without camera or
source/history changes. See STATUS for screenshots, measurements and platform scope.

P3-11/12 / P4-03 / P5-17, 15 November 2026 — collection location guides:
Prerequisites: checked collection focus and immutable quest/reward context. Show
small non-pickable, non-colliding standard mesh guides for the selected NPC's
collection quests. Bound the pool by the validated reward catalogue; share meshes
and materials. Hide on deselection, catalogue/document changes and offline play.
Acceptance: checked large-coordinate conversion, constant assets/no colliders,
selection/reload/play cleanup, native visible focus and unchanged source/history.
Guides are authoring annotations, not spawned items or authoritative availability.

15 November collection inspection acceptance:
Native ordinary-input focus reaches the compass's exact checked local point and
preserves Rowan selection, camera orientation and source/history. Seven inspector
regressions and the full editor suite pass; evidence and platform limits in STATUS.

P3-11/12 / P4-03 / P5-17, 15 November 2026 — collection location inspection:
Prerequisites: validated ground reward positions and read-only NPC quest cards.
Add a View collection location action to focus the editor camera using the checked
zone-local conversion. Preserve selection, orientation, source and Undo history;
reject stale catalogue/document links, modal/busy states and out-of-frame points.
Acceptance: starter compass focus at its exact local position, native clickable
card, stale/out-of-frame refusal, no document mutation. This views authored content;
it does not spawn inventory items or change live player progress.

15 November viewport acceptance:
Actual solo, paired-size and smaller diagnostic native viewports pass without
external resizing; all screenshots match their requests. See STATUS for scope.

P2-14 / P4-03 / P5-17, 15 November 2026 — actual playtest viewport sizing:
Prerequisites: explicit solo/two-player sizes and standard Bevy window constraints.
Native account launch exposed a 1368-pixel viewport for a 1440-pixel request.
Preserve the requested height up to 1440 through Bevy's minimum-size constraint,
alongside the existing 1920 width minimum. Smaller explicit diagnostic sizes
remain valid. Acceptance: actual native 3440x1440 and paired 1920x1440 viewports
without external resize commands, plus a smaller diagnostic viewport. No fullscreen
or platform-specific runtime code; retain ordinary close/resize/window controls.

15 November account AI road acceptance:
Editor Start/create/play/Stop, PostgreSQL restart and existing-character selection
pass in editor-account-test-road-v4. Invalid road refusal, manual startup, explicit
F7 outward/return, all three quests and exact retained progression pass. Source
and frozen profiles are preserved; no GPU diagnostics. See STATUS for Linux limits.

P3-11/12 / P4-03 / P5-17, 15 November 2026 — explicit account AI test road:
Prerequisites: checked client travel, authored road guides, atomic population
export and editor account Start/Stop. Add an account-only optional road ID, blank
by default. Validate/prepare its route in the export worker, freeze the original
minimal points and pass it to the existing paused follower. No enabled Test Player
or automatic control on login. Acceptance: invalid/missing/wrong-kind roads refuse;
valid two-point compass road exports checked steering, F7 works through editor
account launch, ordinary quest delivery/escort and Stop/restart preserve progress.

15 November ground collection preflight acceptance:
Actual starter-world support and atomic invalid/refused → restored/exported tests
pass in ground-item-support-test.log and ground-item-atomic-export-test.log.
No partial output or source mutation; support is not route reachability. See STATUS.

P3-11/12 / P4-03 / P5-17, 15 November 2026 — ground collection export preflight:
Prerequisites: immutable reward/item snapshots, static authored collision and the
runtime ground support check. Share that check with the editor worker and reject
unsupported collection locations before population publication. Report exact
reward/quest/area/position identities. Acceptance: valid compass placement passes,
wrong-floor and outside-world points fail, source bytes remain unchanged and no
partial package publishes. Support/clearance does not imply navmesh reachability.

P3-12 / P2-14 / P5-17, 15 November 2026 — moving contact presentation:
Prerequisites: authoritative private escort presence, checked global coordinates,
existing remote-actor interpolation and qualified destination-only travel.
Reuse the remote pose interpolator for contact meshes/nameplates between received
positions. Keep interaction distances and quest state on authoritative samples.
Reset on missing contacts/new identity; never extrapolate. Acceptance: stable
30 Hz motion at multiple render cadences, bounded stop, identity/hide reset,
large-coordinate rebasing and actual native escort wait/arrival/turn-in/restart.
Acceptance passes in contact-motion-native-v2: all three quests survive PostgreSQL
restart, wait/arrival settle and no GPU diagnostics. See STATUS for measurements.

15 November 2026 quest travel inspector acceptance:
Starter escort/collection cards and ordinary destination selection pass on the
Linux RX 7900 XTX/Vulkan native editor. Zone bytes/history remain unchanged and
GPU diagnostics are empty; see editor-quest-travel-inspector-v2 and STATUS.

P3-11/12 / P4-03 / P5-17, 15 November 2026 — quest travel inspection:
Prerequisites: validated gameplay snapshots, read-only NPC quest cards and checked
escort exports. Show authored destinations, speed/range, collection locations and
Ready wording; select the destination through an ordinary inspector button.
Acceptance: correct starter content, stale context refusal, destination changes
refresh cards, no source/history mutation and usable native scrolling/selection.
This is content inspection, not quest editing or live character progress.

P4-03 / P3-11/12 / P5-17, 15 November 2026 — escort export preflight:
Prerequisites: qualified destination-only escort runtime, immutable authored world/
navigation, contact catalogue bindings and atomic population export staging.
Share destination lookup, 512 m metric bound, supported NPC start and grounded
route preparation between server startup and the editor worker. Reject invalid
references before geometry/nav work and invalid routes before package publication.
Acceptance: missing/wrong/duplicate/far destinations and NPC bindings refuse;
actual authored route passes while wrong-floor endpoint fails; native Delete →
failed export → Undo → valid export preserves source and produces route evidence.
No runtime path search or quest semantics change; counts are not capacity claims.
Acceptance passes in editor-escort-preflight-v1 with source preservation and zero
GPU diagnostics; all 250 editor tests and shared/actual-route tests pass. See STATUS.

P3-11/12/15 / P2-14 / P4-03 / P5-17, 15 November 2026 acceptance:
The native quest/restart flow passes with the final continuous-frame movement
sample (quest-travel-native-v7). The coin bag/vendor/tooltip and exact durable
purchase/sale flow passes (quest-economy-native-20261115-v1). Both use actual
3440x1440 Linux GPU windows and ordinary gameplay/UI inputs. Evidence, regression
counts and limitations are in STATUS. Next bounded slice reuses the same authored
navigation/collision checks to reject invalid escort exports before publication,
then makes destination/speed/range bindings readable in the NPC quest inspector.
The user authorized continued local commits and native display/input testing;
there is no authorization to push.

P3-11/12/15 / P2-14 / P5-17, 14 November 2026 — escort/collection continuation:
prerequisites are the qualified contact catalogue, authored static navigation,
private durable journals, possession transactions and existing ordinary input
controller. User-selected scope: destination-only escort to the ancient tree,
a two-point northern collection test path, HUD/targeting corrections and optional
Interface debug stats. Preserve server truth and bounded fixed-step work.
Acceptance: pre-acceptance/foreign-contact refusal; wait/resume at the radius;
independent per-player journeys and disconnect cleanup; arrival without XP then
exact conversation turn-in; pickup only when needed/in range; atomic item/journal
updates and consumed delivery; replay/restart without duplicate rewards; real Tab/
Shift+Tab and native GPU/UI checks at 3440x1440. STATUS distinguishes completed
checks from the currently running native qualification. The final user refinement
sets Elowen to Classic run speed (7 m/s); the 20/30/60 Hz authority test verifies
that speed, waiting and turn-in. The compass stutter correction samples the
continuous prediction clock without changing commands/authority; deterministic
render-cadence regression and native movement measurements cover it.

P2-14 / P3-05 / P3-11 / P3-12 / P4-03 / P5-17 starter economy continuation:
prerequisites are the qualified exact contact collection, async atomic backpack
store, item/quest reconciliation, Synty panels and checked authored travel.
Add an explicit coin-enabled content/state schema with bounded integer copper,
coin buy/sell recipes, private committed replication, starter merchant/ranger/
villager markers and steward-to-ranger introduction. Fix map/tracker visibility
independently of the backpack. Simplify checked steering without removing dense
clearance validation or introducing runtime I/O.
Acceptance: ordinary deletion/replacement of weapons, buy/sell exact deltas,
insufficient funds/full bag/overflow refusal, equipped-item protection, exact
retries and SQL restart; non-vendor bag isolation, stable map/tracker geometry;
new quest completes only at its destination; 20/30/60 Hz route traversal and
native GPU checks. STATUS records actual completed checks separately.

P3-11 / P3-12 / P3-15 / P5-17 multiple-contact runtime, 14 November 2026:
prerequisites are the adopted bounded core contact catalogue, qualified authored
support, private dialogue, expanded journal, durable fixed rewards and editor
snapshot export. Implement schema-3 complete placement validation, immutable sorted
identity, separate nonblocking contact entities, one private revisioned session,
DG02 bounded presence and exact client picking. Route every choice/quest/vendor
through the actual entity's NPC definition. Legacy DG01 and single-guide identity
remain separate. No awaited I/O enters simulation; actor collision remains absent.

Concrete acceptance includes two authored contacts, acceptance at A and semantic
interaction/turn-in at B, wrong-contact refusal, vendor restriction, independent
two-peer sessions, and real account/SQL restart. Native editor and native account
paths pass in multi-contact-editor-v1 and multi-contact-native-v2. Final regression and
post-screenshot UI checks pass; see STATUS for counts and evidence. Keep production NPC art,
moving contacts, grouped patrol assignment and capacity claims outside this slice.

P2-13/14 / P3-07/09/11 / P5-17 playtest response, 14 November 2026:
use standard Bevy UI/meshes for corpse loot motes, clickable separated nameplates,
Synty journal presentation and road depth clearance. Keep loot visibility private
and committed. Add authorable group roaming radius independently of spawn spacing;
precompute bounded navigation/collision-checked excursions outside fixed simulation,
then move through the existing authoritative controller. Combat soft separation
adds bounded intent, never actor colliders or teleportation. Combat interrupts
idle movement and return restarts its checked route from home. Existing threat/loot
rights remain unchanged.
Prerequisites are the already qualified population authority, pursuit/navigation,
private rewards, editor export and Synty skin. Concrete acceptance covers empty/
partial/full corpse lifecycle, overlap layout/steering, source-preserving ribbon
geometry, safe idle movement at all supported tick rates, native UI/gameplay and
PostgreSQL restart. These pass in playtest-feedback-native-v9 and the unit/editor
checks recorded in STATUS; the final run restored revision 25 / XP 250 / exact
inventory and loot rolls. Human feel review remains separate from automation.
These are explicit Theia movement/presentation policies, not new Classic formula
claims. No Windows native or MMO-scale performance qualification is implied.

P3-11 / P3-12 / P3-15 multiple-contact content prerequisite, 14 November 2026:
add an explicit pure schema-2 dialogue Catalog with 1..16 embedded, independently
validated schema-1 contact profiles. Bound total input to 256 KiB, retain each
profile's compact 16 KiB limit and graph/text limits, and require globally unique
catalog/profile/NPC/node/choice IDs. Typed nested parsing rejects unknown/duplicate
fields. Sixteen contacts is a Theia authoring budget, not a Classic parity claim.

Quest contact validation resolves giver and turn-in independently and checks
semantic choice ownership against the referenced NPC. Reject missing contacts and
quest/catalog/stage/objective definitions that alias dialogue content. Other world
references, support/range/session authorization and persistence remain separate.
The legacy Profile loader rejects this new schema: normal manifests, authored
export, World, transport and client remain on the qualified single-guide path.
This is an implemented content prerequisite, not playable multiple NPC contacts.

384 core tests pass, including four new catalogue cases; final focused tests and
strict workspace/all-target Clippy, fmt and diff checks pass. Evidence:
build/contact-catalog-core-tests.log, contact-catalog-focused-final.log and
contact-catalog-clippy-final.log. No renderer/default-content change; the user's
manual game runs frozen previously qualified binaries independently. Next: bound
multi-contact authored placement and installed entity/session identities, then
presence/selection and editor integration. Detailed acceptance and compatibility
boundaries are in NPC_DIALOGUE_FOUNDATION.md. Local commits only.

P5-17 / P3-03 manual editor account playtest, 14 November 2026:
add tools/edit_local.py for a disposable Linux editor session backed by owned local
OIDC/PostgreSQL. Copy the source zone and freeze editor/client/server/baker/validator
executables before starting services. Reject enabled Test Players and strip inherited
gameplay automation/service credentials. No movement, combat, character selection
or editor input is injected by this launcher. Keep the same services across editor
Stop/Start; closing the editor waits for its owned launcher group to drain before
stopping SQL. A new invocation creates a fresh account/database, not a saved-account
installation. Original zone and existing local art remain untouched.

Interactive --population-access-path now seeds the existing population dialog
field; headless export retains its population gate. The field stays editable and
all existing route/collision/admission checks apply. No autopilot or document edit.

Native dressed-valley editor export/create/Stop/re-export/select passes with all
22 published profiles and no test route or gameplay driver in either client.
The same character is offered after Stop; the second session was handed to the
user for manual play. Human usability feedback remains pending. The native check
preserved source and copied draft bytes. Editor 3440x1440, client 1280x720, Linux
RX 7900 XTX / RADV NAVI31 / Vulkan device 29772, zero GPU diagnostics. No Windows,
performance or full manual quest-completion claim.

Evidence: build/manual-valley-editor-v1/qualification.json, build.json,
{fresh,resumed}-session.json, dialog/create-character/existing-character screenshots
and private editor/session logs. build/manual-editor-native-v3.log completes;
retained earlier attempts stopped on initial menu timing and the helper's uppercase
name assertion (native X key input produced lowercase), not a gameplay error.
245 editor tests pass (12 ignored), four launcher tests and four retained local-play
tests pass; strict workspace/all-target Clippy, fmt, Python compile and diff checks
pass. Logs: build/manual-editor-{editor-tests,launcher-tests,clippy,build}.log.
Usage is in ZONE_EDITOR.md. Multiple-contact implementation remains separate work.

P3-12 / P5-17 combat-earned reward claim and vendor trade, 14 November 2026:
the populated starter-valley native account qualifier now completes the introduction
and three-kill follow-up, claims the published first-kill reward through its painted
Claim button, and buys the normal guide offer. Exact grants/costs, equipment, bag
revision and ordinary UI acknowledgement are checked. No reward, price, combat,
loot or editor UI rule changes. Optional input telemetry exposes the Claim position.

The journal-aware persistence worker now counts reward commits, exact replays and
refusals consistently with its legacy counterpart. The real owned-SQL regression
checks one of each, alongside existing bag/document recovery assertions. Transactions,
bounded queues and durable-before-success timing remain unchanged.

Native v2 and v3 both pass: three kills, two Completed quests, 125 XP/journal
revision 11; reward claim at bag revision 2, purchase at revision 3, final 99 tokens
and 31 stones with the wand equipped. A real PostgreSQL restart and character rejoin
preserve exact bag bytes, consumed reward receipt and latest purchase receipt.
Fresh reward/vendor commits are one each; resumed commits are zero, with no refusals
or repeat reward offer. All 22 frozen profiles and five creature bindings are checked.
V1 retains its Manual takeover interruption during travel; no gameplay failure is
inferred from that interrupted run.

Evidence: build/starter-valley-population-earned-native-v{2,3}/qualification.json,
binaries.json, phase vendor-proof.json, earned-reward-database-proof.txt,
vendor-database-proof.txt and reward/purchase/restored screenshots. All 266 client
tests pass (four ignored), seven persistence library tests and the real SQL regression
pass. Strict workspace/all-target Clippy, fmt, Python compile and diff checks pass;
logs: build/population-earned-{client-tests,persistence-tests,worker-sql-tests,clippy,
build}.log. Linux 1280x720, RX 7900 XTX / RADV NAVI31 / Vulkan / Mesa 26.2.6,
zero GPU diagnostics. No Windows, performance or capacity claim.

Next, authorized by the user: verify a repeatable manual editor/account valley
playtest, then implement bounded multiple authored contacts (P3-11/12/15, P5-17),
including distinct quest giver/turn-in identities. Those remain planned. Local only.

P3-12 / P5-17 authored population guide vendor purchase, 14 November 2026:
add --vendor-trade to the introduction-only population account qualifier. Read the
single published offer's actual terms and click its painted Buy button with PID-
bound OS input. Optional qualification telemetry now exposes those window-pixel
button positions through existing Bevy layout/scale conversion. Product UI and
vendor prices/grants are unchanged. Check exact cost/grant totals, unchanged hand/
other items, committed bag revision and ordinary UI acknowledgement before exit.

The native purchase exposed missing vendor diagnostics in the journal-aware item
worker: it counted inventory commits but omitted vendor commit/replay/refusal
counters. Classify purchase jobs and update those existing counters as the legacy
vendor worker does, without changing transactions, queues or success timing. The
existing owned-SQL vendor/journal rollback test now executes purchase, exact retry
and stale refusal through the real worker and checks all three counters. It still
proves atomic item/possession projection rollback and coherent replayed views.

Native result: introduction Completed, 25 XP/journal revision 5; one token buys
three stones (99 to 98 tokens, 28 to 31 stones), bag revision 1. A real PostgreSQL
restart/select preserves the exact bag bytes and latest command receipt; no repeat
purchase occurs. Fresh vendor_committed=1, resumed=0, refusals=0 in both sessions.
All 22 frozen roles and five creature bindings remain checked; no combat/travel
claim for this short run. Evidence: build/starter-valley-population-vendor-native-v3/
qualification.json, binaries.json, phase vendor-proof.json, vendor-database-proof.txt
and before/purchased/restored screenshots. Earlier v1 stopped at startup focus;
activation now follows settled mapping/resize. V2 proves purchase before its old
vendor-counter assertion exposed the diagnostic omission. Both failures remain.

266 client tests pass (four ignored), seven persistence library tests and the
owned SQL regression pass; strict workspace/all-target Clippy, fmt, Python compile
and diff checks pass. Logs: build/population-vendor-{client-tests,persistence-tests,
worker-sql-tests,clippy,build,server-build}.log. Linux 1280x720 RX 7900 XTX / RADV
NAVI31 / Vulkan / Mesa 26.2.6, zero GPU diagnostics. No Windows/performance claim.
Next: earned first-kill reward claim and trade, including journal-aware reward
counters. Local commits only.

P2-14 / P3-11 unfinished quests first in the tracker, 14 November 2026:
the four-quest native flow exposed a presentation problem at 1280x720: completed
entries preceded the current pelt quest in catalogue order, placing its objective
below the initial scroll viewport. Build tracker text with Active/Ready quests
before Completed history, preserving catalogue order within each group. Keep all
completed entries accessible through the existing standard Bevy scroll pane.
Status/count updates do not change the unfinished grouping, and authoritative
journal state, quest eligibility, rewards and dialogue actions are unchanged.

Native 1280x720 acceptance, Ready and completion/rejoin pass with the rebuilt
client. The active overlook and pelt objective/reward are fully visible above
history, and the Ready pelt return instruction remains first. The complete normal
four-quest loop also passes again: eight kills, one ordinary death/respawn, 250
capped XP, journal revision 24 and bag revision 7. Exact quests/bag/rolls survive a
real PostgreSQL restart. Different kill/roll counts legitimately differ from the
previous run; the final head is checked against this run's committed events.

Evidence: build/starter-valley-population-tracker-native-v1/qualification.json,
binaries.json, tracker-{active,ready}-proof.json, fresh/area-accepted.png,
pelt-{accepted,ready,completed}.png and resumed-completed-journal.png. All 22 frozen
roles and five creature bindings remain checked. Linux RX 7900 XTX / RADV NAVI31 /
Vulkan / Mesa 26.2.6, zero GPU diagnostics. Debug rendering only; no performance or
Windows claim. All 266 client tests pass, four ignored; strict workspace/all-target
Clippy, fmt and diff checks pass. Logs: build/population-quest-tracker-{client-tests,
clippy,build}.log. Next: ordinary guide vendor exchange in the same exported world.
Local commits only.

P5-17 / P3-09 / P3-11 dressed valley conditional pelt quest,
14 November 2026: the native account qualifier now continues from the three earlier
quests into the published pelt quest. Use normal 60% quest-required pelt and 25%
ordinary-token rolls, ordinary keyboard target/facing/casts, the checked travel
route, real right-click corpse selection and Loot all. Existing old corpse rights
remain bound to their original kill; accepting the quest grants no retroactive
pelts. Opening a corpse does not advance possession. Pickups update the bag and
objective together, and turn-in consumes exactly three pelts.

The helper waits for normal mana recovery between pulls and uses the ordinary
village respawn after death, within a bounded attempt/death budget. It reads SQL
roll receipts to distinguish a committed miss from a delayed corpse; it never
writes gameplay state. Target invalidation may precede the combat death event
on another channel, so await that event before auditing the victim life. Every
new kill has a durable journal receipt even when no objective changes; the final
head is checked from the observed kill count, three possession updates and the
acceptance/turn-in actions, rather than a fixed probabilistic-kill assumption.

Native result: nine total creature kills (three initial, six pelt-stage), three
eligible pelt wins and three misses, plus three original ineligible pelt receipts.
One ordinary player death/respawn during the initial hunt succeeds with the cooldown
expiry fix; the remaining route/combat completes with 9 health. All four quests
complete at journal revision 25. XP reaches the configured 250 cap before the final
turn-in; this does not promise uncapped rewards. Turn-in leaves no pelts and bag
revision 6 (100 tokens, original stones/sword and equipped wand). A real PostgreSQL
restart/select restores all four quests, exact XP/head/bag and identical saved rolls.
Transient health starts at 100 on the new session as before; no durable-vitals claim.

Evidence: build/starter-valley-population-pelts-native-v3/qualification.json,
binaries.json, phase database-proof.txt, pelt-bag.json and loot-rolls.txt,
fresh/population-pelt-{progress,proof}.json, pelt acceptance/ready/completed captures,
checked route proofs and server summaries. Both sessions check all 22 profile roles
and five creature bindings; zero rejected dialogue requests or GPU diagnostics.
Linux 1280x720 RX 7900 XTX / RADV NAVI31 / Vulkan / Mesa 26.2.6. No performance,
Windows, multiplayer-capacity or final balance claim. Native v1 retains the server
cooldown failure; v2 proves one successful respawn before the old target/death-event
ordering assertion stopped the qualifier. The v3 run completes both corrections.

17 account-wrapper tests, Python compile, fmt and diff checks pass. The unchanged
binaries retain the 511-test network suite and strict workspace Clippy evidence in
population-death-cooldown logs. Next: put unfinished quests before completed entries
in the tracker; the four-quest 720p capture reveals the active pelt objective below
the initial scroll viewport. Local commits only.

P3-06 / P3-07 cooldown expiry during player death/interruption,
14 November 2026: ordinary populated-valley pelt combat exposed a server exit with
"Invalid cooldown order/deadline" after the player's death. Dead actors skipped
cooldown cleanup; an expired entry then failed the combat wire's required future
deadline invariant. Interruption on the expiry tick had the same early-return gap.
Expire cooldowns before either early return. Preserve unexpired cooldowns, spell
costs, death/respawn policy and strict packet validation.

A World regression starts a real five-second cooldown, kills the player before
its expiry under an explicit six-second test respawn policy, and encodes/decodes
every completed-step combat view. The second case interrupts the live actor on
the expiry tick. The regression reproduces the exact native error before the fix
and passes afterward; existing death/cast/queue/future-cooldown behavior still passes.
Evidence: build/population-death-cooldown-before.log and the network suite below.
The failed native run is retained at build/starter-valley-population-pelts-native-v1:
normal 60% pelt win and miss receipts, actual pickup advancing possession, then
server failure on death. This is partial pelt evidence, not completed qualification.

511 network tests pass, 17 ignored, with localhost transport access. Strict
workspace/all-target Clippy, fmt and Python compile pass. Server/client rebuilds
pass. Logs: build/population-death-cooldown-{network-native-tests,clippy,build}.log.
The earlier sandbox suite's socket denials are retained separately. No rendering
change; native pelt/respawn/restart completion is the next check. Local commits only.

P5-17 / P3-09 / P3-11 dressed valley authored overlook and dialogue close,
14 November 2026: extend the checked population travel request to enter the saved
western-overlook volume. Existing navigation preflight checks all 531 clearance
samples; normal Classic input follows the prepared route. The native account flow
now accepts the authored area quest after the three-kill follow-up, enters the
volume, returns to the guide and completes it. Area occupancy grants no XP; turn-in
raises the total from 125 to 150 XP, journal revision 14 and three Completed quests.
No player death occurs (14 health remains). Both sessions have zero rejected
dialogue requests. A real PostgreSQL restart/select restores those totals and offers the
newly unlocked pelt quest. Completed quests are not reoffered.

The native run exposed a dialogue timing bug: Escape could send the previous
painted revision just after a new server view arrived, causing a rejected close.
Keyboard/deferred Escape now uses the current authoritative view revision; pointer
actions retain their painted identity. Regression coverage checks both policies.
The OS qualifier also waits for root choices to paint before interacting. Earlier
failed runs remain as evidence: v1 outdated no-offer assertion, v2 rejected close.

Evidence: build/starter-valley-population-overlook-native-v3/qualification.json,
binaries.json, route-check.log, fresh/reach-area-proof.json, trail proofs, phase
SQL records and screenshots. All 22 profiles and five creature bindings are checked.
266 client tests pass, four ignored; strict workspace/all-target Clippy, fmt,
Python compile and diff checks pass. The socket test requires local network access;
the first sandbox-only attempt was denied before binding. Logs:
build/population-overlook-client-tests-native.log and population-overlook-clippy.log.
Linux 1280x720 RX 7900 XTX / RADV NAVI31 / Vulkan / Mesa 26.2.6, zero GPU diagnostics.
No Windows or performance claim. Next: ordinary conditional pelt pickup/turn-in in
this same populated valley. Local commits only.

P5-17 / P3-09 / P3-11 dressed valley population hunt and checked travel,
14 November 2026: the account population wrapper accepts an explicit --test-route.
Bound it to 32 KiB, require schema 1/start_paused and the selected package navigation,
freeze it with an absolute navigation reference, and record original/frozen hashes.
Normal Rust client preflight still validates every route pose against world/nav;
this is opt-in ordinary-input test travel, not movement authority or default player
autopilot. Ordinary launches have no route. Invalid routing inputs refuse before
creating a session. The new 24-point starter-valley-population-approach.json stops
outside automatic aggro range; the full saved population access road is unchanged.

Native account qualification accepts the introduction/follow-up through ordinary
quest UI, equips the wand through its backpack UI, follows the checked 100-waypoint
route, and uses Tab, A/D facing and key 1 casts to pull three independent wolves.
Victims 2, 5 and 4 die separately; health remains 81, 57 and 41 after each fight.
Return through the checked route succeeds with no player death or respawn. Normal
100-health/100-mana profiles, costs, regeneration, cooldowns, outcomes, retaliation,
perception and leash remain unchanged. The guide's training choice and turn-in
complete the follow-up: 125 XP, journal revision 11, two Completed quests. A real
PostgreSQL restart/select restores both quests and those exact totals. Transient
health resets on a new session as before; no persistent-vitals claim.

Evidence: build/starter-valley-population-hunt-native-v1/qualification.json,
route-check.log, test-route.json, phase owned/launch.json, population-fight-{1,2,3}.json,
trail-1-outward.json, trail-2-return.json, three-kills/completed-journal screenshots
and database-proof.txt. Both sessions verify all 22 exported profile roles and five
creature bindings; no singleton patrol or synthetic Test Player actor is admitted.
Linux 1280x720 RX 7900 XTX / RADV NAVI31 / Vulkan / Mesa 26.2.6, zero GPU diagnostics.
Debug rendering only; screenshot frame counters are not a performance qualification.

17 wrapper tests, Python compile, fmt, strict workspace/all-target Clippy and diff
checks pass: build/population-travel-{wrapper-tests,clippy}.log. No Rust changes;
retained binary suites/hashes from starter-valley-population-intro-native-v3 remain
applicable. Full area/pelt quest completion in the dressed population valley,
balance, multiple contacts, Windows and capacity remain separate. Next: the authored
overlook quest and conditional pelt loop using checked travel and ordinary pickup.
Local commits only.

P5-17 / P1-06 owned launcher SIGINT shutdown correction, 14 November 2026:
watch_owner now reads the private lifetime pipe through os.read instead of blocking
inside Python BufferedReader.read. This keeps interpreter shutdown free of the
buffered-stdin lock when SIGINT or another exit occurs while the editor remains
alive. EOF and closed/unavailable descriptors still request ordinary child cleanup.
Both account and Test Player launchers share this helper; no gameplay change.

A real subprocess regression reproduces the previous SIGABRT/fatal buffered-reader
error with stdin held open, then passes after the fix. A second real-pipe test
checks that owner bytes do not stop the session and EOF does. All 36 owner/network/
account launcher tests pass. Evidence: build/launcher-owner-sigint-{before,after}.log,
launcher-owner-{network,account}-tests.log. Fmt, strict workspace/all-target Clippy,
Python compile and diff checks pass; no Rust changes or binary rebuild.

Native dressed-valley account sessions now stop by SIGINT with the owner pipe still
open, both before and after a PostgreSQL process restart. Both exit successfully,
close owned services/tickets, and preserve the completed introduction, 25 XP and
journal revision 5. All 22 frozen profiles and five creature bindings remain checked.
Evidence: build/starter-valley-population-sigint-native-v1/qualification.json,
phase owned/launch.json, population-admission.json, SQL and quest screenshots.
Same binaries as starter-valley-population-intro-native-v3/binaries.json; Linux
1280x720 RX 7900 XTX / RADV NAVI31 / Vulkan / Mesa 26.2.6, zero GPU diagnostics.
Native EOF Stop remains qualified separately. Native Windows signal handling is
not claimed. Next: checked valley travel and independent population combat/quests.
Local commits only.

P5-17 / P1-06 / P3-09 / P3-11 dressed valley population access and introduction,
14 November 2026: population export/Start can select an explicit saved Road guide
through --population-access-path ID or the optional dialog field. Schema-2 config
requires that path; schema 1 keeps direct access. Require a start within 0.5 m of
player access and an endpoint inside the spawn volume. Reuse bounded grounded-route
navigation/capsule checks for the entire prefix, then the existing candidate checks
from its endpoint. Both peers repeat checks before admission. Carry the requested/
checked road identity in Prepared through authoritative population installation;
otherwise the welcome correctly refuses mismatched identities. No movement,
collision tolerance, simulation I/O or NPC patrol/roaming rule changes.

The new starter-valley-population.commands.jsonl recipe adds five independent
pursuing wolves (group 1200, seed 42, respawn 30 s), saved access road 1201 from the
existing 33-point village-to-grove trail, and kill/pelt map links. Preserve the
village guide, 65 scenery placements, terrain and player spawn. Direct automatic
access cuts across scenery and refuses all candidates; retained failure evidence:
build/starter-valley-population-access-v1.log. Explicit checked road export passes
through the actual native editor: invalid spacing/ID refusal, five placements,
complete schema-19 snapshot and unchanged source. Population labels now describe
both passive and pursuing definitions. Exact f32 terrain comparison corrects the
qualifier's expanded-f64 telemetry comparison without relaxing global coordinates.
Evidence: build/starter-valley-population-editor-native-v2/qualification.json,
dialog.png, finished.png, binaries.json and package/population-export.json.

Native owned account admission, all five creature poses/animation bindings, guide
introduction and real PostgreSQL restart/select pass in this dressed package.
Both sessions freeze all 22 exact exported profile roles; final Completed,
25 XP and journal revision 5 persist. No singleton patrol or Test Player is admitted.
Evidence: build/starter-valley-population-intro-native-v3/qualification.json,
exact-role-audit.json, binaries.json, phase population-admission.json, quest
screenshots and database-proof.txt. Owned EOF Stop closes services/tickets. The
qualifier isolates service/launcher process groups. An earlier SIGINT stop exposed
a buffered-stdin daemon shutdown crash; fixing that launcher path is the next slice.

510 network tests pass (17 ignored), all 245 editor tests pass (12 ignored), seven
updated dialog tests pass, and the real-baker loader test passes direct/path identity,
same placements with different road identity, runtime transfer, wrong-floor refusal
and schema rejection. Fmt, strict workspace/all-target Clippy and Python compile
pass; build/population-access-{network-suite,editor-suite,dialog-tests,baker-test,
clippy}.log. Linux editor 3440x1440/client 1280x720, RX 7900 XTX / RADV NAVI31 /
Vulkan / Mesa 26.2.6; zero GPU diagnostics. Existing development combat/loot/quest
profiles are unchanged. Native population combat, travel/area/pelt completion in
this dressed valley, balance, multiple contacts, Windows and capacity remain open.
Local commits only.

P5-17 / P3-09 / P3-11 editor population gameplay-template selection,
14 November 2026: population export and Start account population playtest now
show an optional gameplay-template field. An explicitly loaded template seeds it;
clearing it restores the individual item/reward fields. Selection hides those
mutually exclusive overrides, preserves their draft values and follows the same
keyboard traversal as visible rows. Start publishes the checked template and
passes the exported manifest to the owned account launcher. Test Player mode
cannot inherit or activate the account template. No source save or history edit.

Actual native editor Start/create/quest/Stop and database-restart Start/select
pass with the schema-19 flat five-NPC fixture. All 22 frozen roles match the
published snapshot. Invalid name refusal, ordinary quest acceptance, kill and
conditional pickup, visible turn-in and durable Completed/50 XP/bag revision 5
pass. Retained item/reward-only editor Start/create/Stop/restart/select passes
with 25 XP/revision 4. Both runs preserve source bytes and close owned services.
Evidence: build/editor-population-gameplay-native-v1/qualification.json,
binaries.json, selected-template/picker/quest screenshots and exact role records;
build/editor-population-catalogues-regression-v1/qualification.json.
Linux editor 3440x1440, client 1280x720, RX 7900 XTX / RADV NAVI31 / Vulkan /
Mesa 26.2.6, zero GPU diagnostics. OS input targets owned editor/quest UI;
opt-in test combat uses ordinary requests. No gameplay movement/camera automation.

All 245 editor tests pass (12 ignored), including seven dialog tests; strict
workspace/all-target Clippy, fmt, Python compile and diff checks pass. Logs:
build/editor-population-gameplay-{dialog-tests,suite,clippy,build}.log.
This completes explicit editor template selection. Dressed starter-valley
population integration, multiple contacts, optional documents/fixed rewards,
Windows and capacity remain separate. Local commits only.

P5-17 / P3-09 / P3-11 complete population account gameplay snapshot,
14 November 2026: account_population_playtest.py accepts an explicit
--gameplay-manifest (schema 16 or newer) instead of individual profile overrides.
Reuse the Rust validator and exact-byte snapshot helper before creating the owned
session. Freeze every applicable runtime role, including vendor and available
documents/fixed quest rewards; record the validated source report. Require the
snapshot creature ID to match the population definition, use the world-bound
authored guide, and derive journal/items/conditional modes from validated schema
and rewards. The template patrol remains excluded. Mixed overrides, legacy schemas,
mismatched creature IDs and a validator without a manifest refuse. Default and
individual-catalogue account paths remain available.

Native schema-19 qualification uses all 22 runtime roles from the exported package.
Three fresh/rejoined sessions match every frozen role to its published bytes;
Rust snapshot validation occurs on each launch. The authored-guide quest/map,
pre-acceptance denial, kill-before-pickup separation, pelt consumption and two
PostgreSQL process restarts pass: Completed with both counts 1, 75 XP, bag revision
6, 102 tokens and no pelts. Vendor configuration is admitted, but no barter claim.
Evidence: build/population-complete-snapshot-native-v1/qualification.json,
exact-role-audit.json, phase owned/launch.json, screenshots and SQL records.
Linux 1280x720 RX 7900 XTX / RADV NAVI31 / Vulkan / Mesa 26.2.6, zero GPU diagnostics.
Explicit flat five-NPC/guaranteed-loot fixture; ordinary gameplay requests and
PID-bound quest buttons. The qualifier closes the ordinary vendor backpack after
dialogue before inspecting the map; no production UI behavior changes.

31 Python launcher tests pass (one skipped), including schema-16/19/21 mode and
optional-role forwarding, exact copies and rejection-before-output. Fmt, strict
workspace/all-target Clippy, Python compile and diff checks pass; logs:
build/population-complete-snapshot-{tests,clippy}.log. No Rust/gameplay changes;
retained binary suites remain valid. Native documents/fixed rewards, editor dialog
selection, multiple contacts, Windows and capacity are separate. Next: connect
explicit gameplay-template selection to the editor account population dialog.
Local commits only.

P5-17 / P3-09 / P3-11 / P3-15 population authored quest/contact snapshot,
14 November 2026: explicit headless population export accepts --gameplay-template
and reuses the existing schema-16+ quest/contact/area publisher. Exact source
quest/dialogue/item/reward roles are retained; authored areas replace the template
area role, and the single supported guide is matched to dialogue and validated
against static support. Check the actually written template snapshot's creature
ID against the independent population definition before navigation baking or
publication. The population definition remains the active NPC behavior; the
retained template patrol is not instantiated. Mismatched contact/creature IDs clean
staging and leave no output. Unselected templates remain inactive, and synthetic
Test Player mode still refuses these account gameplay snapshots.

The real baker test verifies exact profile preservation, authored area bounds,
guide feet, five placements, immutable source and matched navigation. An actual
CLI export is in build/population-authored-quest-package-v1 with source fixture
in population-authored-quest-input-v1 and editor/baker hashes in export-binaries.json.
The account wrapper can additionally freeze an explicitly selected quest-area
profile; it requires a journal. Native acceptance reads the exported guide via
--guide-position authored and exact exported quest/dialogue/items/rewards/areas.
All 21 frozen runtime roles match the corresponding exported bytes. The authored
hunt area appears on acceptance and clears after kill 1/1, while possession remains
0/1 and the bag unchanged. Pickup, visible turn-in and two PostgreSQL restarts
preserve Completed (both objectives 1), 75 XP, revision 6, 102 tokens/no pelts.

Evidence: build/population-authored-quest-native-v1/qualification.json,
accepted/quest-accepted.png, accepted-map.json, kill-before-pickup.json, phase SQL
and screenshots. Native Linux 1280x720 RX 7900 XTX / RADV NAVI31 / Vulkan /
Mesa 26.2.6, zero GPU diagnostics. Explicit flat five-NPC/one-kill/one-pelt,
guaranteed-loot fixture; ordinary gameplay requests and PID-bound quest buttons.
This is explicit headless export plus normal account play, not new editor dialog
controls, area traversal credit, general multiple NPC contacts or Windows/MMO scale.

All 244 default editor tests pass (12 fixture-dependent ignored); the one encrypted
socket test was rerun with loopback access after sandbox EPERM. The new real-baker
test also passes. 28 Python launcher tests pass (one skipped), fmt, strict workspace/
all-target Clippy, compile and diff checks pass. Logs: build/population-authored-quest-
{tests,export-test,editor-suite,encrypted-regression,python-tests,clippy}.log.
Next: select the complete exported gameplay snapshot in the account wrapper, then
connect explicit template selection to the editor's account population dialog.
Keep changes local and preserve independent default population launches.

P3-09 / P3-11 population kill and possession journal integration,
14 November 2026: the frozen account/native qualifier now optionally combines
one accepted kill objective with the one-pelt possession objective. A bounded
opt-in driver marker pauses ordinary pickup after death; it never writes gameplay
state. The pre-acceptance kill leaves no journal entry. After acceptance all
counts start at zero. The next population death produces kill 1/1 and pelt 0/1,
Active, 50 XP and unchanged backpack revision 3. Only explicit pickup advances
possession to 1/1/Ready. Visible turn-in consumes the pelt, awards XP and completes
the quest. PostgreSQL restart/same-character rejoin retains both counts at 1,
Completed revision 4, 75 XP and backpack revision 6 with 102 tokens/no pelts.
Original conditional generation rights and four consumed claims remain unchanged.

Evidence: build/population-kill-journal-native-v1/qualification.json,
accepted/kill-before-pickup.json, phase journal-sql.txt and screenshots. Normal
five-NPC pursuit, equipment/mana/facing/range/casts and private pickups apply;
quest acceptance/turn-in use PID-bound OS buttons. Explicit one-kill/one-pelt,
guaranteed-loot fixture, native Linux 1280x720 RX 7900 XTX / RADV NAVI31 / Vulkan /
Mesa 26.2.6, zero GPU diagnostics. This proves ordinary population journal credit
separately from item possession, not party credit, authored quest publishing,
Windows or capacity. All 265 client tests (four ignored), fmt, strict workspace/
all-target Clippy, Python compile and diff checks pass; logs:
build/population-kill-journal-{client-tests,clippy}.log. Gameplay server and existing
network contracts are unchanged. Next: publish a checked authored guide and quest
snapshot beside a population, retaining exact world/contact identity. Local only.

P3-09 / P3-11 / P3-15 explicit frozen population quest launch,
14 November 2026: the account population wrapper accepts an explicit inventory-bound
expanded quest catalogue, matching dialogue catalogue and guide position together.
It freezes both exact files beside the combat/item/reward profiles and records
hashes, selected journal/item/conditional modes and contact placement. Conditional
per-life rewards select the existing quest-loot mode; missing journal/contact
inputs and oversized files refuse before creating output. Normal application
preflight remains responsible for complete catalogue/cross-profile validation.
Default editor population launches retain their existing setup; this does not
publish authored contacts/quest areas or load a template implicitly.

The native wrapper qualifier verifies all 20 frozen hashes, first kill before
acceptance (ordinary token only), visible acceptance, eligible pelt pickup,
turn-in consumption and two PostgreSQL process restarts/same-character rejoins.
Both kills took five normal casts; XP 75, Completed, inventory revision 6,
102 tokens and no pelts survive. Denied and eligible original generation records
stay exact; four claims remain consumed. Health is transient, not restored.
Evidence: build/population-quest-package-native-v1/qualification.json, screenshots,
phase SQL rights and owned/launch.json. Linux 1280x720 RX 7900 XTX / RADV NAVI31 /
Vulkan / Mesa 26.2.6, zero GPU diagnostics; explicit one-pelt/guaranteed-loot fixture,
normal combat/pickup requests and PID-bound quest-button clicks. No new Rust or
gameplay policy. 27 Python launcher tests pass (one skipped), compile, fmt, strict
workspace/all-target Clippy and diff checks pass; see build/population-quest-package-
{tests,clippy}.log. Earlier client/network suites remain valid for the unchanged
binaries. Next: native accepted kill-objective credit from population deaths,
then deliberate authored contact/quest integration. Local commits only.

P3-05 / P3-09 / P3-11 / P3-15 normal population quest-required loot,
14 November 2026: normal population launch now accepts the existing conditional
loot mode. The launcher accepts an explicit --quest-catalog with quests/journal,
refusing a catalogue without its mode or alongside a frozen gameplay manifest.
The existing exact inventory/journal/reward bindings and first-tag eligibility
remain authoritative. Editor population exports do not silently attach quests.

Owned OIDC/PostgreSQL and native 1280x720 qualification uses the unchanged pursuing
five-creature package, an explicit one-pelt journal, nearby guide and guaranteed
conditional-pelt/ordinary-token fixture. Before acceptance, eight normal casts
kill one NPC, award 25 XP and only ordinary loot: bag revision 3, 101 tokens,
no pelt. After actual PostgreSQL restart and same-character rejoin, PID-bound
quest-button acceptance succeeds. Five normal casts kill a fresh life; two corpse
pickups make the quest Ready. Visible turn-in consumes the pelt and awards 25 XP.
A second process restart/rejoin preserves Completed, 75 XP, revision 6, 102 tokens
and no pelts. Both deaths leave the four other creatures undamaged. Health is
transient: 44/58/78 at the three observations. Ordinary equipment, mana, facing,
range and cast validation apply; combat/pickup uses normal test-driver requests.

SQL retains the original denied pelt generation unchanged after acceptance and
restart, one later eligible generation and four consumed claims. Exact observed
bag/journal heads are recorded. Evidence: build/population-quest-loot-native-v1/
qualification.json, phase screenshots and generation-rights.txt, binary hashes,
transport/persistence summaries. Linux RX 7900 XTX / RADV NAVI31 / Vulkan /
Mesa 26.2.6, zero GPU diagnostics. This is native Linux/30 Hz and explicit fixture
integration, not random rates, editor quest publishing, Windows or MMO capacity.
The bounded test driver now checks one or two pickups against the committed
pre-combat bag, supporting resumed characters without changing production loot.

All 509 default network tests (17 fixture-dependent ignored), 265 client tests
(four ignored), 23 Python launcher checks (one skipped), fmt, strict workspace/
all-target Clippy and diff checks pass. Logs: build/population-quest-{network,
client}-tests.log, population-quest-launcher-tests.log and
population-quest-loot-clippy.log. Retained actual encrypted two-recipient
conditional population routing also passes at 20/30/60 Hz on the authored map:
build/population-quest-encrypted-library-tests.log. Those synthetic admission
ports prove routing separately from the native SQL flow. An initial unnecessarily
broad cargo test build was interrupted during unrelated example linking because
free disk space was low; the library-only rerun passes. Continue with explicit frozen account-launch
quest profiles and native reuse; general quest authoring remains separate. Local only.

P3-06 / P3-09 / P3-10 / P5-17 authenticated native population competition,
14 November 2026: two distinct OIDC accounts now qualify the ordinary pursuing
editor population together through one normal authoritative server. The owner
lands one Arcane cast, stops attacking, then the other player lands four casts
and finishes the NPC. Shared damage threat transfers once; both clients observe
the public windup toward the finisher, its private incoming windup and remote-victim
wolf animation. Actual health lost totals 100; four neighbouring NPCs remain
undamaged. Normal equipment, mana, facing/range checks and cast timing apply.

Only the original tagger receives 25 XP, the training reward and both corpse
pickups: inventory revision 4, one pelt and 101 tokens. The finisher retains zero
XP/rewards and equipment revision 1. Actual SQL has one XP receipt, three consumed
owner claims and two corpse claims for one victim life. PostgreSQL process restart,
fresh server, separate account login and both character rejoins preserve exact
inventories/XP without additional grants. Fresh health is 62/85; health is transient.

Evidence: build/population-competing-accounts-native-v3/qualification.json, matching
binary hashes, fresh/transfer-sample.json, both native screenshots and fresh/resumed
SQL records. Linux RX 7900 XTX / RADV NAVI31 / Vulkan / Mesa 26.2.6, zero GPU
diagnostics. The test-only client driver can request an exact currently live target
and wait for another player's kill before collecting; it still sends ordinary
selection, equipment, cast and pickup requests. No OS input or prepared damage.
The initial harness cutoff was too strict at the 2.9 m NPC stopping boundary;
match existing 2.95 m selection and await committed diagnostic publication after
pickup. All 265 client tests pass (four fixture-dependent ignored), strict workspace/
all-target Clippy, fmt, Python compile and diff checks pass. Evidence:
build/population-competing-driver-tests.log and population-competing-driver-checks.log.
This is native Linux/30 Hz normal grants and loot, not a new gameplay policy,
Windows or MMO capacity claim. Multi-rate impaired transport and SQL contracts
remain separate. Next: close the remaining normal population quest-only loot
integration gate, preserving exact journal/owner eligibility. Local only.

P3-06 / P3-09 / P3-10 / P3-11 pursuing population durable competition,
14 November 2026: extend the retained owned World/PostgreSQL qualifier with an
explicit --threat population mode and 20/30/60 Hz selection. It uses the normal
configured navigation, retaliation, reset, shared damage threat and public NP01
observation. Accepted Arcane casts move the victim from the first tagger to the
finisher; exact public/private windups agree and an incoming ordinary strike reaches
the finisher. Every live sample checks damage-threat totals against actual health
lost and unchanged tag ownership. Death clears the table; neighbouring NPC health
is unchanged. The existing no-cost/unequipped Arcane and synthetic account/accepted
legacy quest fixtures remain explicit, without production gameplay changes.

At all three rates the first tagger alone receives 25 XP, one accepted quest count
and one unconsumed training claim. SQL lock withholding, continued fixed steps,
replay idempotency, wrong-recipient refusal, fresh Store connection and PostgreSQL
process restart all pass. Passive-population and singleton receipt regressions
also pass. Evidence: build/population-threat-receipts-{20,30,60,passive,singleton}-v1/
verification.json. Strict workspace/all-target Clippy, fmt, 25 server tests, Python
compile and diff checks pass; see population-threat-receipt-final-checks.log and
population-threat-receipt-server-tests.log. Socket-dependent tests were rerun outside
the restricted sandbox. This adds no OIDC, encrypted-client, corpse-consumption,
native Windows or MMO capacity claim. Next: competing authenticated native clients
with normal durable grants/loot, retaining these separate receipt contracts. Local only.

P3-06 / P3-09 / P3-14 / P5-17 public population attack presentation,
14 November 2026: the normal population launch accepts the existing public attack
flag, selecting the distinct bounded NP01 profile. Pursuing editor account launches
automatically select it; passive definitions retain their existing private setup.
Existing standard Bevy wolf clips resolve each actor's public victim independently,
including remote observers, cancellation, retirement and expiry. Player facing and
selection remain manual. No new attack/damage/loot rules or timing formula.

Three batch presentation contracts pass at 20/30/60 Hz alongside the retained
singleton/private tests. Two actual encrypted native clients observe simultaneous
NPC attacks, correct remote-victim facing and advancing Bevy playback at every
supported rate. The copied native fixture uses 12 m perception and one damage per
strike; it proves presentation, not balance, OIDC or durable competition. Exact
binary hashes, per-NPC playback samples, transport counters and screenshots are in
build/population-public-native-{20,30,60}-v2/qualification.json. Linux RX 7900 XTX /
RADV NAVI31 / Vulkan / Mesa 26.2.6 reports zero GPU diagnostics. No OS input used.

The unchanged pursuing editor export also passes normal owned OIDC/PostgreSQL
launch, 18 frozen source profiles, public attack animation, five-cast kill, both
corpse pickups and database restart/character-picker rejoin. XP 25 and inventory
revision 4 survive; observed transient health is 53 then 82. Evidence:
build/population-public-account-native-v1/qualification.json. All 509 default
network tests (17 fixture-dependent ignored), 265 client tests (four ignored),
22 Python launcher checks (one skipped), strict workspace/all-target Clippy, fmt
and diff checks pass. See build/population-public-adoption-checks.log and
population-public-launch-python-tests.log. Retained authored multi-victim/transfer
and impaired-network fixtures remain separate evidence. Windows, native competing
attackers with durable grants and MMO capacity remain unqualified. Next: exercise
shared damage threat and first-tag durable recipients together. Local only.

P3-06 / P3-09 public population presentation resumed, 14 November 2026:
The user authorizes continued development, local commits and mouse/display use,
superseding the stop checkpoint below. Three explicit batch presentation tests
cover independent remote victims and target transfer, public cancellation and
retirement suppressing old private timing, missing/foreign victims and snapshot
expiry at 20/30/60 Hz. Retained singleton/private and corpse tests pass. Bounded
native diagnostics now expose exact NPC identity, clip/serial, animation playback,
position/facing and resolved public victim. Normal launch remains gated pending
actual GPU qualification. These are client presentation contracts, not new native
or multi-client gameplay evidence. Continue with native multi-NPC animation, then
normal/editor public timing adoption. All 265 default client tests pass (four
ignored); strict workspace/all-target Clippy, fmt and diff checks pass. Evidence:
build/population-public-client-tests.log and population-public-presentation-lint.log.
No push authorized.

USER-REQUESTED STOP CHECKPOINT — 13 November 2026.
Completed gameplay/editor slices are committed: configured population pursuit,
independent retaliation/return/reset/threat, ordinary corpse loot and durable restart.
Public population timing authority, bounded codec and encrypted priority delivery
are committed through 573e4e9c, with 509 network tests and 17 authored checks passing.

The final presentation work is saved as an explicit unfinished checkpoint. It adds
a bounded population frame queue to the native bridge, drains it in combat Update,
and lets existing standard Bevy creature attack cues select their own public actor/
victim, including cancellation, expiry and retired actors. Client/server branches
and profile identity preparation exist, but normal population configuration still
rejects --public-creature-attacks. The editor wrapper does not enable it. This gate
was retained at the user's stop request; public population animation is not adopted.
Six retained creature-visual tests pass; workspace/all-target denied-warning Clippy,
fmt and diff checks pass. Evidence:
build/population-public-presentation-stop-checks.log. No native GPU qualification
was run for this unfinished presentation change. No native multi-NPC animation or
complete public-presentation claim is made.

Restart here: add explicit batch attack-cue tests (independent remote victims,
retirement/private suppression/expiry), expose matching native diagnostics, then
qualify population animation on the actual GPU. Only after those checks pass,
remove the population public-timing launch gate and enable the existing shared flag
through the editor wrapper. Preserve old singleton/public and private fallback tests.
All work stays local. No push authorized. Stop requested: do not resume autonomously.

P3-06 / P3-09 reliable priority delivery for public population timing,
13 November 2026: authenticated gameplay sessions now distinguish singleton and
population timing modes. Population frames use the existing reliable ordered priority
channel, bind presentation state to admitted world/profile/rate, and reach a bounded
frame queue. Movement corrections/snapshots retain rate agreement checks. Whole
frames wait for presentation readiness; unchanged contents are suppressed. Changes
between fixed ticks defer until the next authority tick to avoid same-tick conflicts.
Slow server peers are explicitly retired rather than losing critical transitions.
Both singleton and population timing upload tags are rejected on event and priority
channels. The retained native app construction still selects singleton mode; normal
population/editor public timing remains gated pending standard Bevy presentation.
Two actual encrypted peers receive full five-NPC frames at 20/30/60 Hz under loss,
jitter, duplication and reordering. Both observe the old/new victim windups around
competing accepted attacks, private cancellation and a real incoming strike. Other
NPCs are idle in this transport fixture; multiple simultaneous public authorities
remain the separate authored World test. Synthetic inventory/admission ports are
explicit: no SQL/OIDC, native visuals or durable competing grants claim here.
An authored authority/Renet queue check qualifies readiness, unchanged publication
and full critical-queue retirement. Client saturation/closed-queue handoff and both
upload families on both channels pass. All 509 default network tests pass (17 ignored)
and all 17 authored population checks pass separately. Strict workspace/all-target
Clippy, fmt and diff pass. Evidence: build/population-public-encrypted-session-tests.log,
population-public-session-safety-tests.log and population-public-session-final-checks.log.
Next: standard Bevy animation/event consumption, native observation and then normal
launcher/editor public timing adoption. Local only.

P3-06 / P3-09 bounded client handoff for public population timing,
13 November 2026: added population timing receive validation and a bounded full-frame
presentation queue using the retained critical-event capacity. Profile, world epoch,
world identity and movement/correction rate bind the current presentation state.
Changed validated frames enter the queue before state/counters commit. Duplicates
and stale frames do not add presentation events. Full/closed queues return an error
without committing or silently dropping a critical transition. Future session
integration must treat that error as disconnect, as the retained singleton path does.
Two focused receiver contracts pass: ordinary/duplicate/stale/admission checks at
20/30/60 Hz, and queue saturation, unchanged state, successful handoff after test-only
drain, closed receiver and invalid capacity. Codec bounds/lifecycle tests remain
separate. Strict workspace/all-target Clippy, fmt and diff pass. Evidence:
build/population-public-client-handoff-checks.log. This is a direct receiver/queue
contract, not session/channel wiring, network delivery, UI animation or native proof.
Next: attach this receiver to authenticated client sessions and publish whole frames
on the existing reliable priority channel. Local only.

P3-06 / P3-09 authoritative public population timing, 13 November 2026:
Added an explicit authority-only population timing installer/profile and sorted full
snapshots. Both singleton and population snapshots reuse the same observation builder:
windups require a living NPC, attack-capable pursuit phase and exact living player
life. Population identity is distinct, and singleton/population public modes cannot
be installed together. Full snapshots validate through the bounded population codec.
An actual authored 20/30/60 Hz check observes at least two independent NPC windups,
compares public completion/creature identities with the private victim windup, clears
all windups after departure, and replaces the old NPC ID after ordinary weapon kill
and fresh-life respawn. The decoded presentation state cannot retain its old windup.
All 507 default network tests pass (15 ignored), including retained encrypted public
timing/privacy contracts. The authored population authority check passes separately;
strict workspace/all-target Clippy, fmt and diff checks pass. Evidence:
build/population-public-attack-authority-tests.log and population-public-authority-final-checks.log.
Prerequisites: shared pursuit/retaliation, independent threat/reset and codec 76f3d884.
Normal launcher/editor public attack support remains gated. No population priority
transport, animation, native presentation or capacity claim yet. Next: reliable
priority batch delivery with bounded presentation queues and explicit backpressure.
Local only.

P3-06 / P3-09 bounded public population-windup codec, 13 November 2026:
Added a separate, explicitly identified whole-population timing frame/profile.
Up to 16 sorted exact NPC identities share one authority tick; frames contain only
public windup targets/start/completion times. Maximum encoded size is 582 bytes,
with a compile-time check against the existing message bound. Singleton wire/profile
identities remain distinct. Omitted actors cancel their presentation; a monotonic
entity watermark rejects later resurrection of retired IDs while retaining older
still-live IDs. Empty frames retire all actors without an unbounded tombstone list.
This assumes full admitted-pool snapshots, not interest-area exit/re-entry.
Three codec/state contracts pass at 20/30/60 Hz: maximum simultaneous round-trip,
truncation/foreign/duplicate/invalid/trailing data with unchanged state, and stale
frames, same-tick conflicts, replacement, retirement, empty frames and expiry.
Strict workspace/all-target Clippy, fmt and diff pass. Evidence:
build/population-public-attack-codec-final-checks.log. This is codec groundwork;
no authority publication, network delivery, animation or editor adoption claim.
Next: shared authority observations, priority transport/backpressure and standard
Bevy presentation. Local only.

P3-06 / P3-09 / P5-17 shared threat in normal editor population launches,
13 November 2026: normal population configuration now accepts the existing damage
threat profile with its pursuit/reset/typed credit prerequisites. The editor account
wrapper freezes and selects reset plus threat for pursuing definitions (18 profiles);
stationary definitions retain their prior 16-profile setup. No alternate spawn-group
combat, damage, ownership or loot rules were introduced.
Two actual encrypted peers now qualify a pursuing authored five-NPC population at
20/30/60 Hz under delay, jitter, packet loss, duplication and reordering. Accepted
casts and weapon attacks change the NPC's victim; private old-victim windup cancels,
new-victim windup arrives, and an actual incoming ordinary strike hits the new life.
Both peers retain equal public damage facts and exact damage-to-threat accounting;
queues do not overflow. Synthetic committed inventory/admission ports are explicit:
this encrypted competition fixture is not SQL/OIDC or native rendering evidence.
All 504 network tests pass (14 ignored); all 14 authored population checks pass
separately. Strict workspace/all-target Clippy, fmt and 22 Python launcher tests
pass (one skipped). Evidence: build/population-threat-launch-final-checks.log and
population-threat-encrypted-world-tests.log. The shared fixture preserves the
retained singleton/public timing scenarios and original passive grant fixtures.
Actual exported editor account launch with 18 frozen profiles passes native Linux
admission, checked chase, retaliation, six-cast kill and both corpse pickups.
Threat records six damage facts and exactly 100 health lost, then clears on death.
25 XP and inventory revision 4 (one pelt, 101 tokens) survive PostgreSQL restart and
character-picker rejoin. Observed health is 50 at first exit and 80 after new-runtime
attacks on rejoin; health is transient. Zero GPU diagnostics on RX 7900 XTX / RADV
NAVI31 / Vulkan / Mesa 26.2.6; no OS input automation. Evidence:
build/population-threat-native-v1/qualification.json and fresh/resumed owned launch
records/server logs. Native competition between multiple human clients, contested
durable grants with threat enabled, Windows and MMO capacity remain unqualified.
Next: bounded public attack timing/animation for multiple NPCs, retaining priority
and fail-closed backpressure, plus broader competing durable-gameplay coverage.
Local only.

P3-06 / P3-09 ordinary typed damage into independent threat, 13 November 2026:
The population threat selection check now drives accepted character-facing commands,
equipment observations and ordinary sword-slash cast requests for two player lives
against different NPCs. Each table's threat equals its own target's actual health
lost, unrelated participants are absent, victims remain independent, and departure
transfers the remaining engagement. The fixture uses explicit guaranteed-hit special
policy data to separate integration from chance/balance; no prepared threat facts
or direct table updates drive selection. Later reset isolation still uses its
explicit trusted effect/damage fixture, followed by an ordinary weapon kill.
All thirteen authored population checks pass at their configured 20/30/60 Hz rates,
including retained encrypted grant/loot/privacy fixtures. Strict workspace/all-target
Clippy, fmt and diff pass. Evidence: build/population-threat-typed-world-tests.log.
This qualifies the World command/cast-to-threat path, not competing live network
clients. Normal/editor threat adoption stays gated pending that remaining check.
Local only.

P3-06 / P3-09 independent bounded population threat tables, 13 November 2026:
The shared threat adapter now stores an independent bounded table per configured
pursuing creature. Exact-victim facts, victim/path transfer, participant retirement,
death/return cleanup and fresh-ID rebinding use the existing shared rules. Membership
keeps participants active only for their own enemy's table. Profile identity is
composed once, while diagnostics aggregate table counters and offer exact-NPC views.
Normal population/editor threat launch remains gated pending ordinary typed-cast and
live competing-attacker qualification. This core slice does not enable that flag.
The authored-world 20/30/60 Hz check uses explicit trusted prepared threat facts to
isolate table selection: two enemies choose different player lives, retain separate
100-versus-1 threat contributions, remove the departed life and transfer back to the
remaining life independently. It then passes return/reset isolation, ordinary weapon
kill/credit and fresh-life respawn. The facts are not network damage input or ability
timing evidence. The retained suite caught an old-key window on singleton respawn;
shared respawn rebinding now updates both singleton and population tables immediately.
All 504 network tests pass (13 ignored), the new authored-world check passes, and
strict workspace/all-target Clippy, fmt and diff checks pass. Evidence:
build/population-threat-tables-final-checks.log and population-threat-tables-world-tests.log.
No native, competing live-client, public attack presentation or capacity claim for
population threat yet. Next: ordinary typed damage-to-threat integration and then
normal launcher/editor admission. Local only.

P3-06 / P3-09 victim-bound prepared threat facts, 13 November 2026:
Damage-to-threat preparation now receives the exact victim NPC from the existing
credit fact, validates that encounter, and retains the NPC identity through commit.
A rejected victim cannot change the live table or its counters; preparation remains
side-effect free. All nineteen filtered threat tests, including encrypted competing
attacker/timing scenarios and a new 20/30/60 Hz wrong-victim/valid-commit contract,
pass. Strict workspace/all-target Clippy, fmt and diff pass. Evidence:
build/population-threat-fact-binding-checks.log. This is the damage-fact prerequisite
for independent population tables; normal population threat selection remains gated.
Local only.

P3-06 / P3-09 exact-creature threat-transfer routing, 13 November 2026:
Threat candidate checks, victim lookup and prepared pursuit/retaliation transfer
now accept an exact NPC identity. Prepared transfers retain that identity, and
commit locates the matching authority across the retained singleton and bounded
population states. The existing singleton threat adapter delegates to these shared
operations. Candidate range/LOS, anchor/leash, manual player facing, windup
cancellation and path revision invalidation rules are unchanged.
A 20/30/60 Hz routing contract moves the existing world creature authority into
the pool: preparation leaves its victim unchanged, commit changes only its victim
and cancels its old windup, and an unrelated idle authority remains untouched.
The extra idle state is not an admitted second world creature. No population threat
table/selection or competing-player gameplay claim yet.
Thirteen pursuit tests, eleven retained pure threat tests and all eighteen filtered
threat checks including encrypted competing-player/public timing scenarios pass.
Strict workspace/all-target Clippy, fmt and diff checks pass. Evidence:
build/population-threat-routing-tests.log and population-threat-routing-final-checks.log.
Next: independent bounded threat tables and lifecycle synchronization per NPC,
then normal-launch/editor integration and competing-attacker qualification. Local only.

P3-06 / P3-09 shared per-creature return reset, 13 November 2026:
The existing explicit return-reset adapter now retains one bounded reset latch per
creature life. It validates all transitions before restoring health or removing
effects; returning one NPC leaves neighbouring NPCs unchanged. Reset never changes
entity identity, resurrects a corpse or emits death/grant events. Fresh-ID respawns
start a fresh latch. Singleton threat/public timing adapters retain their explicit
single-encounter prerequisite. Population attacks fail closed after reset errors.
Normal population configuration accepts the reset profile when matching pursuit,
typed damage, membership and credit are installed; passive definitions refuse it.
The editor account wrapper freezes and selects the shared development reset profile
automatically for pursuing definitions (17 profiles, versus 16 for stationary ones).
Bounded package behavior reads reject escaping paths and oversized inputs. Client
reset admission now resolves the same creature definition for patrols/populations.
All 502 network tests pass (12 ignored); all 12 authored population checks pass
separately. The new 20/30/60 Hz check uses explicit trusted damage/effect fixtures
to isolate reset: one returning NPC restores 20 health/removes its effect while a
second remains damaged with its effect; repeated return frames do not reset twice.
Departure clears the other source-owned effect, remaining returns restore 30 health,
and ordinary weapon kill/credit/fresh-life respawn still pass. Seven retained
singleton reset checks, strict workspace/all-target Clippy, fmt and 22 Python
launcher tests pass (one skipped). Evidence: build/population-reset-final-checks.log,
population-reset-controller-tests.log and population-reset-world-tests.log.
Native exported editor account launch, automatic 17-profile freeze, configured
chase/retaliation, eight-cast kill, two corpse pickups, 25 XP, inventory revision 4,
PostgreSQL restart and matching character rejoin pass. The first observed health is
45; after fresh-runtime attacks on rejoin it is 77. Health remains transient. Zero
GPU diagnostics on Linux RX 7900 XTX / RADV NAVI31 / Vulkan / Mesa 26.2.6; no OS input.
Evidence: build/population-reset-native-v1/qualification.json and owned launch.json.
Native qualification proves reset-profile admission and retained combat/loot; the
damaged-return/effect cleanup evidence is the actual authored headless world test.
No native Windows, population threat transfer/public attack presentation or MMO
capacity claim. Next: adapt shared threat selection and target/path transfer to
exact per-NPC engagements. Local only.

P3-06 / P3-09 / P5-17 configured pursuit for editor populations, 13 November 2026:
Spawn groups can now bind definitions with existing aggro settings. The normal
server prepares one shared navigation worker plus independent collision bodies
before admission; matching player-life setup installs the ordinary pursuit and
retaliation controller per creature. Definitions without aggro retain stationary
behavior. A group controls placement/count/respawn, not alternate combat rules.
Pursuing creatures perceive, chase, face their own target in melee, return to their
own anchor and respawn at their checked home with a fresh entity/path identity.
Movement reuses the patrol's static-world controller and prepared coverage. No
search, file access or awaited I/O was added to simulation steps. Membership and
credit now observe each creature's phase; return/blocked phases refuse new attacks
and reset that encounter's credit without changing other creatures' records.
Editor creature inspection resolves pursuing definitions, and export carries those
settings through the existing owned account launch. Existing singleton threat,
evade-health/reset and public attack-stream adapters remain explicitly gated for
populations; this slice does not claim those features or general AI authoring.
All 502 network library tests pass (11 ignored); all 11 authored population checks
pass separately, including encrypted ownership/private grant fixtures. The new
actual-world test runs at 20/30/60 Hz: several enemies chase and retaliate, disconnect
causes independent returns, credit encounters reset, ordinary weapon damage kills,
kill credit belongs to the attacker, and the fresh life returns to its own home
without an old navigation slot. It uses explicit 1000-health players to separate
lifecycle checks from encounter balance. All 242 editor tests pass (11 asset checks
ignored), 20 Python launcher tests pass (one skipped), strict workspace/all-target
Clippy and fmt pass. Evidence: build/population-pursuit-final-checks.log and
population-pursuit-world-tests.log.
The actual headless editor export and native owned account launcher pass with a
pursuing definition: one nearby enemy follows a checked path, attacks, dies after
six casts, leaves two consumed corpse claims, and awards 25 XP. Four bystanders
remain undamaged. Inventory revision 4, one pelt and 101 tokens survive PostgreSQL
restart/character rejoin. Health is transient: 50 at first exit; the new runtime
attacks again after rejoin (81 when observed), not persisted health. Both launches
report acquisition/chase/published routes with zero blocked/failed paths. Zero GPU
diagnostics on Linux RX 7900 XTX / RADV NAVI31 / Vulkan / Mesa 26.2.6; screenshot
inspected, no OS input automation. Evidence: build/population-pursuit-native-v3/
qualification.json, pursuit-evidence.json and fresh/resumed server logs. The first
native attempts exposed old harness assumptions (initially out of combat and a
2.8 m corpse filter); the harness now permits configured acquisition and selects
inside the actual 3 m three-dimensional pickup limit. The v3 supplemental evidence
corrects its older report scope string using saved authoritative metrics.
No native Windows, MMO-scale capacity, population threat/evade-reset/public attack
presentation, or movement beyond prepared collision coverage claim. Next: connect
the retained shared evade/reset and threat adapters per creature, then qualify
multiple competing live attackers and public attack presentation. Local only.

P3-06 / P3-09 shared checked creature displacement, 13 November 2026:
Extracted the existing patrol's body-centre/feet conversion and Avian/static-world
step into a shared creature movement function. It uses the same prepared patch,
coverage boundary, intent and tick rate; failed conversion/controller steps leave
the caller's motion state unchanged. Patrol waypoint, facing, arrival, blocked and
return policies are unchanged. This prepares reuse by independently spawned NPCs;
it does not yet enable population pursuit. Thirteen patrol/movement and twelve
pursuit tests pass, plus strict workspace/all-target Clippy, fmt and diff checks.
Evidence: build/creature-shared-motion-tests.log. Local only.

P3-06 / P3-09 pursuit controller on shared navigation, 13 November 2026:
Moved navigation ownership from each pursuit controller to the combat owner.
The owner pump dispatches through one bounded scheduler and delivers exact-NPC
replies; controllers retain their existing perception/chase/melee/leash/return
policies. Changed engagements can replace obsolete queued work. Death, despawn
and fresh-ID respawn retire old navigation slots. The retained singleton runtime
now exercises this same shared transport instead of owning a private worker.
A two-controller contract passes at 20/30/60 Hz with distinct target lives and
route endpoints. This test does not install or move a second world creature.
All 502 network library tests pass (10 ignored), all six navigation-worker tests,
strict workspace/all-target Clippy and fmt pass. Existing pursuit lifecycle and
encrypted threat/reset regressions remain green. Evidence:
build/pursuit-shared-scheduler-final-checks.log.
Two actual native clients with owned OIDC/PostgreSQL pass the existing chase,
melee, leash and saved-patrol return qualification: one acquisition/return/arrival,
31 published routes, zero blocked/failed paths, zero GPU diagnostics; owned
services stop and private tickets are removed. Linux RX 7900 XTX / RADV NAVI31 /
Vulkan only; no Windows or capacity claim. No OS input automation.
Evidence: build/pursuit-shared-scheduler-native-v1/verification.json.
Prerequisite: bounded dispatcher e3822a18. Population pursuit remains gated until
shared checked per-creature movement and full world engagement tests pass. Local only.

P3-06 / P3-09 bounded shared navigation scheduling, 13 November 2026:
Added a 16-creature dispatcher around the existing dedicated navigation worker.
Each exact creature identity retains bounded latest-request/reply storage;
round-robin dispatch prevents a changing goal from bypassing queued neighbours.
Retirement, superseded revisions and simulation deadlines discard stale results,
including retirement followed by re-registration of the same key. Route failures
remain available to the existing blocked/return policy; no direct-line fallback.
The owner pump only dispatches/polls; fixed steps need not search or wait.
Six real-worker integration checks pass (four new scheduler contracts), all 501
network library tests pass (10 ignored), and strict workspace/all-target Clippy,
fmt and diff checks pass. The sandbox-only library run could not open local UDP
sockets; the subsequent authorized local-socket run passed. Evidence:
build/navigation-scheduler-checks.log and navigation-scheduler-final-checks.log.
Prerequisite: existing prepared Landmass worker and per-NPC retaliation. This is
transport groundwork, not enabled population pursuit or a capacity claim. Next:
move the existing pursuit runtime onto the shared dispatcher, then connect checked
per-creature movement and qualify multiple live engagements. Local only.

P3-06 / P3-09 shared per-NPC retaliation for spawned populations, 13 November 2026:
Normal population launches with player-life/retaliation profiles now install one
bounded independent engagement per spawned creature. All engagements reuse the
existing retaliation windup/recovery, authoritative reach/LOS, player-life checks,
physical/ordinary outcomes and damage application. Provoking one enemy does not
provoke its neighbours. Departure cancels that player's engagement; NPC death and
fresh-ID respawn reset only the corresponding engagement. No database work or
navigation search was added to the simulation step.
Client and server share an explicit population-retaliation identity domain, separate
from the retained passive-life test fixture. Shared combat vitals now read the
actual player life even without the old singleton NPC authority. Private windup
presentation chooses the earliest pending strike deterministically; multi-NPC public
attack streams/animations remain separate. Stationary retaliation does not add
perception, chase, NPC facing changes, threat transfer, evade or return movement.
Two actual authored-world checks pass for physical and ordinary retaliation at
20/30/60 Hz: two independent provoked enemies among five, idle bystanders, target
disconnect, ordinary weapon kill, fresh-ID respawn and a new engagement. Lifecycle
tests use explicit 1000-health players to decouple identity checks from balance.
All 501 network tests pass (10 ignored), alongside strict workspace/all-target
Clippy, fmt, matching client/server builds and 20 Python launcher tests (one asset
check skipped). The initial link failed from disk exhaustion; clearing only stale
incremental caches restored space and the rebuild passed.
Native execution through the frozen editor account launcher and selected loot
catalogues passes: the attacked enemy deals 28 damage, the player kills it in five
casts, four neighbours remain untouched, two corpse pickups commit, and 25 XP plus
revision-4 inventory survive PostgreSQL restart/character rejoin. Player health is
transient (72 before exit, 100 on rejoin), not persisted. Zero GPU diagnostics on
Linux RX 7900 XTX / RADV NAVI31 / Vulkan / Mesa 26.2.6; no OS input automation.
Evidence: build/population-retaliation-native-v1/qualification.json, lifecycle and
final-check logs, and population-retaliation-rebuild.log. Windows, MMO-scale capacity,
live SQL-backed competing attackers, and population pursuit remain unqualified.
Next: reuse shared pursuit/return and checked movement with per-creature state and
bounded navigation scheduling; do not introduce a different population combat model.
Local only.

P3-11 / P5-17 explicit editor item and loot catalogue selection, 13 November 2026:
Account population Start now exposes item and reward/corpse-loot catalogue paths.
Bounded editor reads use the runtime parsers to reject missing/mismatched items,
invalid catalogues and unsupported quest-only loot before export. The owned wrapper
freezes the selected bytes into its existing per-run profile set; per-creature-life
entries enable the ordinary corpse pickup path automatically. Existing training
catalogues remain the defaults. Selection is explicit and does not migrate saved
inventories or bypass server admission compatibility checks.
242 editor tests pass (11 asset checks ignored), 20 Python launcher/freeze tests
pass (one asset check skipped), along with fmt, strict workspace/all-target Clippy,
editor build and Python compilation. All three private PostgreSQL gameplay-profile
contracts pass: incompatible admission preserves state, and the worker remains
available after refusal/cancellation. This is safe refusal, not content migration.
Actual native editor catalogue entry, export, character creation, six-cast kill,
two corpse pickups, Stop, database restart, matching-character selection and Stop
pass. Inventory revision 4 and 25 XP persist, claims remain consumed at revisions
2/3/4, source zones remain unchanged and owned services/tickets clean up. Native
UI input is restricted to the owned editor; gameplay uses ordinary typed requests.
Zero GPU diagnostics on Linux AMD RX 7900 XTX / RADV NAVI31 / Vulkan / Mesa 26.2.6.
Evidence: build/editor-loot-catalogues-native-v1/qualification.json and fresh/resumed
proofs, build/editor-loot-catalogues-regression.log, editor-loot-compatibility-v2/tests.log.
Prerequisites: shared population corpse loot, frozen owned launch, editor account
picker. No new loot rules, general catalogue authoring, saved-data migration,
Windows native, multi-NPC pursuit/retaliation or MMO-scale claim. Local only.

P3-09 / P3-11 shared corpse loot in normal population launches, 13 November 2026:
Remove the population-only rejection of --creature-loot. Normal launcher/client/
server admission now uses the same checked reward catalogue, first-tag recipient,
per-victim-life corpse source, pickup range and durable inventory transactions as
individual creatures. Other singleton AI/reset and quest-loot gates remain explicit.
No new population loot formula or parallel gameplay implementation was introduced.
The native opt-in qualification driver can select an already nearby enemy, use
ordinary equipment/target/cast requests, collect the training offer and submit two
ordinary private corpse pickups. It checks exact victim life, inventory revision,
pelt/token counts and untouched bystanders; it never moves/rotates the player or
writes server health, inventory or positions. The test world authors its spawn near
one checked enemy, rather than bypassing range validation.
Three configuration checks and 18 Python launcher/frozen-profile checks pass (one
asset check skipped). All 501 network library tests pass (8 ignored); the three
actual authored encrypted population credit/private-loot/quest-loot checks pass
separately at 20/30/60 Hz. Formatting, workspace/all-target denied-warning Clippy,
client/server builds and Python compilation pass.
Native normal account launch passes six casts, one death among five NPCs, 25 XP,
one training claim plus two corpse claims, one pelt/101 tokens at inventory revision
4, database restart and exact inventory rejoin without duplicate claims. SQL checks
confirm both corpse claims belong to one victim life and consumed revisions 2/3/4.
Evidence: build/population-corpse-native-v2/qualification.json and fresh/resumed
proofs; build/population-corpse-final-checks.log and population-corpse-network-suite.log.
Linux AMD RX 7900 XTX / RADV NAVI31 / Vulkan / Mesa 26.2.6, zero GPU diagnostics;
no OS input automation. Owned services and tickets clean up. Native Windows, live
competing-account SQL loot, repeated same-session kills and mouse loot-UI acceptance
are not newly claimed. Encrypted competing-player tests use bounded synthetic ports.
The existing frozen editor preset also passes native create/kill/collect/restart/
select and owner-pipe cleanup unchanged (population-corpse-training-regression-v1).
The editor's existing frozen training preset remains unchanged: switching its item
catalogue would invalidate saved-character inventory hashes without a migration.
Explicit loot catalogue selection in editor playtests and safe profile migration
remain follow-up integration, alongside shared multi-NPC aggro/pursuit/retaliation.
Normal launch example uses --population-config, --creature-loot, --rewards,
--reward-catalog content/gameplay/development-creature-loot-rewards.json,
--items content/gameplay/development-loot-items.json and the existing explicit
account/Classic combat/solo-credit prerequisites. Local changes only.

P3-03 / P5-17 editor account population Start/create/select/Stop, 13 November 2026:
The Zone menu now starts an authenticated population playtest directly from the
current zone snapshot. Export does not require enabled Test Players, preserves the
authored player spawn (with normal ground resolution), and omits scripted test
controllers. The standard Bevy character dialog displays the account's bounded list,
validates creation names, and publishes an explicit private create/select choice.
Cancel and the existing Stop action close the owned launcher; editor exit retains
the owner-pipe cleanup. Opening the name field clears its buffer while preserving
Bevy's initialized text layout, so selection/replacement and editing keys work.
The launcher uses the frozen reviewed development combat/equipment/XP/reward preset;
it requires configured OIDC and PostgreSQL services, not a Test Player identity.
All 241 editor tests pass (11 asset-dependent checks ignored in the general run),
as do separate actual account/network population export checks, cargo fmt --check,
workspace/all-target denied-warning Clippy, editor build and Python compilation.
Native actual menu/export/create/select/Stop passes with owned OIDC/PostgreSQL:
invalid name rejected, corrected name created, six-cast NPC kill, 25 committed XP,
collected training reward, database restart, existing-character selection, identical
revision-2 inventory, no duplicate creation, and clean Stop/ticket cleanup in both
runs. Both source documents remain unchanged. Screenshots inspected; zero GPU
diagnostics on AMD RX 7900 XTX / RADV NAVI31 / Vulkan / Mesa 26.2.6 (Linux).
Evidence: build/editor-account-ui-native-v4/qualification.json, fresh/resumed UI and
game captures, database-proof.txt, and build/editor-account-ui-final-regression.log.
Prerequisites: frozen account launcher plus checked passive population export and
private account handoff. This completes their editor UI integration, not general
quest/item/creature catalogue authoring. Multi-NPC aggro/pursuit/retaliation, normal
per-life corpse/quest loot launch, production player auto-pathing, Windows native
verification and MMO-scale capacity remain separate work. Changes local only.

P3-03 / P5-17 frozen account population launcher, 13 November 2026:
A dedicated owned wrapper now launches an editor-exported population with a frozen
per-run development gameplay setup: sixteen exact files for typed combat, equipment,
shared life, solo first-tag credit, XP and training rewards. It records file hashes,
uses the normal launcher/preflight and authenticated character picker, and reserves
an isolated runtime directory under the owned output. The normal launcher accepts
explicit progression/reward catalogues so those files are also frozen; conflicting
bundle overrides and catalogues without their modes refuse. Test Player controllers
are not used by this one-account launch. NPC pursuit/retaliation remains absent.
Three freeze/isolation tests, fourteen population launcher tests (one asset check
skipped), all 13 authored-launch and 49 bundle checks, Python compilation and diff
checks pass. Native execution through the actual wrapper passes first-character
creation, six-cast kill, committed 25 XP/training collection, database restart,
character picker rejoin, identical revision-2 bag and owner-pipe shutdown. All sixteen
frozen hashes match on both runs. Zero GPU diagnostics on RX 7900 XTX / RADV NAVI31 /
Vulkan / Mesa 26.2.6; owned services/tickets/passwords are cleaned up. No OS input.
Evidence: build/editor-account-package-native-v1/qualification.json and each run's
owned/launch.json/profiles/runtime. This is the tested launcher behind the planned
editor account Start action; picker widgets and menu wiring remain next. Local only.

P3-03 / P5-17 first-character creation through the owned handoff, 13 November 2026:
The private picker now advertises creation availability and accepts an explicit
create_name choice as an alternative to an existing character ID. Empty accounts
wait for a choice instead of refusing. Eight-character accounts refuse creation;
no timeout/cancellation creates a character implicitly. Creation shares the normal
authenticated API and validates the current 3–20 ASCII character name policy and
returned identity. Accepted creation is durable server state, not a client fixture.
Six handoff tests and all 16 real localhost account tests pass, including malformed
names rejected before HTTP, explicit empty-account creation, account limits and
preserved terminal selection. Thirteen population launcher checks pass (one asset
check skipped), Python compilation and diff checks pass.
Native owned OIDC/PostgreSQL creation, equipment, kill, reward collection, database
restart and existing-character picker rejoin pass with no terminal or OS input.
Server counters report exactly one creation initially and none on rejoin; committed
25 XP, consumed reward and inventory revision 2 persist. Both sessions close through
the owner pipe and remove tickets. Zero GPU diagnostics on RX 7900 XTX / RADV NAVI31 /
Vulkan / Mesa 26.2.6; owned services/password files are cleaned up.
Evidence: build/population-account-create-picker-native-v1/qualification.json and
fresh/resumed runtime character/selection files and database proofs. Editor picker
widgets and the account-backed Start action remain subsequent integration. Local only.

P3-03 / P5-17 private account character-picker handoff, 13 November 2026:
Normal play can publish a bounded authenticated character list into its exclusively
reserved session directory, then await a bounded schema-1 selection file instead
of terminal input. Picker mode requires account login, an owner pipe and a new
session directory, and excludes an explicit character-ID override. Only IDs from
that account's validated list are selectable; actual admission still goes through
the ordinary server ownership/profile checks. Display data contains names/IDs only,
is published atomically with private permissions, and excludes provider/session
credentials. Selections must be published atomically by the caller. Empty accounts
currently refuse; creation and the editor picker UI are subsequent work.
The normal terminal menu now uses the same bounded validated list. Fifteen real
localhost account tests, five handoff tests, thirteen population launcher tests
(one asset check skipped), 13 authored-launch and 49 bundle tests pass. Coverage
includes invalid/duplicate IDs, unlisted and oversized selection, cancellation,
timeout, unknown fields and private publication. Python compilation/diff pass.
Native owned OIDC/SQL kill/collection, restart, private picker rejoin and owner-pipe
shutdown pass: 25 XP, consumed reward and identical inventory revision 2 persist.
No OS input is automated. RX 7900 XTX / RADV NAVI31 / Vulkan / Mesa 26.2.6 reports
zero GPU diagnostics; owned services/tickets/password files are cleaned up.
Evidence: build/population-account-picker-native-v1/qualification.json and resumed
runtime/characters.json/selection.json. Local only; no editor picker UI claim yet.

P3-01 / P3-03 / P5-17 isolated account launch sessions, 13 November 2026:
Normal play accepts --session-directory and reserves that directory exclusively
with private permissions for logs and temporary tickets. Existing directories are
refused before certificates/logs can be removed or overwritten. The default CLI
location remains compatible. Population account qualification now uses distinct
fresh/resumed runtime directories instead of the shared development-session log.
Twelve launcher tests pass (one asset check skipped), including existing-file
preservation and cleanup for default/isolated sessions; all 13 authored-launch and
49 gameplay-bundle regressions, Python compilation and diff checks pass. Native
owned OIDC/SQL kill/collection, database restart, explicit-character rejoin and
owner-pipe shutdown pass in isolated directories. XP remains 25, inventory revision
2 and the consumed training reward persist; ticket directories are removed.
RX 7900 XTX / RADV NAVI31 / Vulkan / Mesa 26.2.6, zero GPU diagnostics, no OS input.
Evidence: build/population-isolated-account-native-v1/qualification.json and each
run's runtime/server.log, database proofs and screenshots. This supplies session
isolation for future account-backed editor launches, not an editor account picker.
All changes remain local.

P3-01 / P3-03 / P5-17 owned account launcher shutdown, 13 November 2026:
Normal play now optionally stops on its owner's stdin EOF. Account mode requires
explicit character selection so the lifetime pipe cannot consume an interactive
character prompt. Cancellation is checked before launch, through startup/admission
and while running. Account requests stop on cancellation, but challenge cancellation
and logout remain allowed; a cancelled admission response cannot write a ticket.
The existing managed launcher shares the small pipe watcher without behavior change.
Fourteen real localhost HTTP tests pass, including login challenge cleanup and
cancellation during ticket admission; eleven population launcher tests pass (one
asset check skipped), plus all 19 managed-launch, 13 authored-launch and 49 bundle
tests. Python compilation and diff checks pass. Real native account rejoin with the
owner pipe open succeeds, then pipe closure exits cleanly and removes tickets while
preserving committed 25 XP, consumed training reward and inventory revision 2.
The native run covers joined shutdown; during-login cancellation is covered by the
HTTP tests. No OS input is automated. RX 7900 XTX / RADV NAVI31 / Vulkan /
Mesa 26.2.6, zero GPU diagnostics; owned services/password files are cleaned up.
Evidence: build/population-owned-account-stop-native-v1/qualification.json.
This is launcher lifecycle support, not yet an editor account-picker UI. Local only.

P3-01 / P5-17 explicit account character entry prerequisite, 13 November 2026:
The normal play launcher now accepts --character-id for an existing character.
It validates a nonzero UUID and requires account login before process/file startup,
then uses the ordinary authenticated server admission operation instead of a terminal
selection prompt. No character is implicitly created or selected and the existing
interactive flow remains available. This supplies a launcher prerequisite; the
editor does not yet have an account character picker or account-backed Start action.
Native owned OIDC/PostgreSQL validation passes with stdin closed on explicit rejoin.
The same character keeps its revision-2 equipped bag and consumed training claim;
a second kill after restart raises XP to 50 with two receipts and no duplicate item.
Ten population launcher tests pass (one asset check skipped), along with all 13
authored-launch and 49 gameplay-bundle tests, Python compilation and diff checks.
Native RX 7900 XTX / RADV NAVI31 / Vulkan / Mesa 26.2.6 runs report zero GPU diagnostics;
owned services/tickets/password files are cleaned up. No OS input is automated.
Evidence: build/population-selected-character-native-v1/qualification.json and
fresh/resumed database and combat reports. Changes remain local.

P5-17 native editor resource-cast acceptance, 13 November 2026:
The bounded population command qualifier now also accepts the editor's resource-only
combat context without requiring or inventing persistent equipment or membership.
It selects an already frontal in-range NPC and uses normal target/cast requests,
watching exact actor/NPC lives, resource spending and four untouched bystanders.
After scene readiness and bounded warmup, the real editor-exported package passes:
one accepted cast, zero rejected requests, one damage event, target 100→80 HP and
minimum mana 75 from 100 with normal subsequent regeneration. Player health stays
100, generation 1, and no inventory exists. Screenshot confirms the selected damaged
wolf and 25-mana action. An initial ungated run was rejected once during startup;
the final v2 check requires a clean first request. No OS input or pose changes.
The preserved account-backed typed kill/collection/restart path also passes after
the shared driver refactor: 25 XP, consumed reward and identical revision-2 bag.
Formatting, strict workspace/all-target Clippy, client build, Python compilation
and diff checks pass. Both native modes report zero GPU diagnostics on RX 7900 XTX /
RADV NAVI31 / Vulkan / Mesa 26.2.6. Owned services/tickets are cleaned up.
Evidence: build/editor-population-resource-cast-native-v2/qualification.json and
scene.png; build/population-resource-mode-typed-regression-v1/qualification.json;
build/editor-population-resource-cast-build.log. No membership/typed damage claim
for the resource-only mode. All changes remain local.

P5-17 managed population mana-cost combat, 13 November 2026:
Editor population exports now freeze the existing resource-aware Arcane Bolt
catalogue (25 mana per cast) alongside their already exported character stats and
shared life profiles. Managed playtests therefore advertise the real ability cost
instead of the prior free development spell. This remains basic damage combat with
development tickets; equipment, typed first-tag grants and durable inventory still
require the separate account-backed launch. No new account bypass is introduced.
The actual offline-baker export test, formatting, strict workspace/all-target
Clippy and editor build pass. Fresh headless export plus two actual managed native
clients pass: five wolf rigs, two admissions, completed authored controller, three
public-life frames, zero rejected inputs/recoveries and clean shutdown. A separate
native screenshot confirms the 25-mana action and health/mana UI with five wolves.
No new cast-execution claim is made by these launch/UI checks. No OS input is used;
the source zone is unchanged and owned processes/tickets are cleaned up.
RX 7900 XTX / RADV NAVI31 / Vulkan / Mesa 26.2.6, zero GPU diagnostics; managed
1280x720 clients and 1600x1000 visual check. Evidence:
build/editor-population-mana-build.log,
build/editor-population-mana-native-v1/verification.json and
build/editor-population-mana-visual-v1/qualification.json/scene.png.

P3-10 / P3-11 population repeat kill after restart, 13 November 2026:
The native normal-launch qualifier can now kill again after database/server restart
and fresh account login. Both exact server epochs defeat one NPC in five casts;
four bystanders and the player's 100 HP remain unchanged in each run. The second
life grants another 25 XP: SQL and client agree on 50 total and two XP receipts.
The already consumed training claim stays at revision 2, inventory stays byte-equal
with 100 tokens, and no second reward is offered or consumed. Both combat membership
entry/exit checks pass. This tests repeat kills across server epochs, not timed
respawn within one running server. No OS input is automated. Python compilation
and diff checks pass; native RX 7900 XTX / RADV NAVI31 / Vulkan / Mesa 26.2.6 checks
report zero GPU diagnostics. Owned services/passwords/tickets are cleaned up.
Evidence: build/population-repeat-kill-native-v1/qualification.json and both runs'
typed-combat.json, database-proof.txt and consumed-proof.txt. Changes remain local.

P3-10 / P3-11 / P5-17 native population training reward collection, 13 November 2026:
The opt-in native qualifier now collects the committed once-per-character training
offer through the normal client reward request. Actual account-backed population
kill and collection pass: six casts defeat one NPC without harming four bystanders,
25 XP commits, the offer disappears and training tokens increase from 99 to 100.
Inventory revision 2 and the SQL consumed-claim revision agree. The worker reports
one equipment commit and one reward consumption. PostgreSQL process restart and
fresh login preserve the identical bag, XP and consumed claim with no offered reward.
This verifies ordinary training rewards on the checked editor population package;
it does not enable per-life corpse pickup, competing native players or default
editor account-backed playtests. No OS mouse/keyboard or movement/facing automation.
Formatting, strict workspace/all-target Clippy, client build, Python compilation
and eight launcher tests pass (one actual-assets check skipped). Native fresh/rejoin
runs pass with zero GPU diagnostics on RX 7900 XTX / RADV NAVI31 / Vulkan /
Mesa 26.2.6, 1280x720. Owned services/tickets and password files are cleaned up.
Evidence: build/population-reward-collect-native-v1/qualification.json, fresh and
resumed consumed-proof.txt/database-proof.txt, and
build/population-reward-collect-build.log. Changes remain local.

P3-09 / P3-10 / P3-11 / P5-17 normal population durable grants, 13 November 2026:
Normal client/server and play launcher now accept progression and training rewards
for a checked passive population when explicit solo first-tag credit is configured.
Missing credit refuses before launch; population grant options no longer implicitly
add the singleton patrol. Existing account, inventory and combat prerequisites remain.
The bounded native qualifier can now defeat one NPC using ordinary equipment,
target and cast requests, waiting for mana and checking exact lives and bystanders.
Actual editor-exported five-NPC package passes with owned OIDC and PostgreSQL:
five casts defeat one NPC, four bystanders remain unharmed, player health stays 100,
and membership enters/exits. The client observes committed 25 XP and one unconsumed
training reward offer. SQL confirms one XP receipt and one claim. Database process
restart and fresh login preserve both grants and equipped inventory revision 1.
No OS input or movement/camera manipulation is used. This is one native player and
one defeated life; competing first-tag ownership is covered by separate encrypted
and SQL fixtures, not a native multi-account contest. Loot consumption, population
quest interaction, NPC retaliation and richer default editor playtests remain open.
Configuration/launcher tests, Python compilation, client/server builds, formatting
and denied-warning workspace/all-target Clippy pass. Native screenshots inspected;
zero GPU diagnostics on RX 7900 XTX / RADV NAVI31 / Vulkan / Mesa 26.2.6, 1280x720.
Owned services and tickets are cleaned up. Evidence:
build/population-grants-native-v1/qualification.json, fresh/typed-combat.json and
fresh/resumed database-proof.txt; build/population-grants-launch-build.log and
build/population-grants-authority-final.log. All changes remain local.

P3-09 / P5-17 native typed population cast without OS input, 13 November 2026:
An explicit bounded client qualifier now exercises the normal equipment, target and
cast request paths. It selects a healthy NPC already within the player's frontal
spell range, never moves/turns the player or camera, requests the committed training
wand equip, and permits at most three casts. It watches the exact player/NPC lives,
refuses changed lives/bystander damage and waits for combat membership to clear.
The actual normal account-backed launch passes: one Arcane cast spends mana and
reduces one NPC from 100 to 81 HP; four bystanders remain at full health. Player
health stays 100 and generation 1. Membership enters then exits after hostility grace.
The inventory owner commits exactly one equip at revision 1. PostgreSQL process
restart and fresh OIDC rejoin preserve the identical equipped inventory. Native
screenshots show the selected damaged NPC and equipped wand. No OS pointer, keyboard,
movement or facing automation is used; this is normal network-command execution,
not a new physical input acceptance or NPC kill/reward/retaliation claim.
Formatting, strict workspace/all-target Clippy, Python compilation and client build
pass. Both native runs have zero GPU diagnostics on RX 7900 XTX / RADV NAVI31 /
Vulkan / Mesa 26.2.6, 1280x720. Owned services/processes/tickets are cleaned up.
Evidence: build/population-typed-combat-native-v1/qualification.json and
fresh/typed-combat.json; build/population-typed-combat-build.log.

P3-09 / P5-17 normal typed-population profile admission, 13 November 2026:
Normal population client configuration now binds physical damage to the checked
standalone creature definition and accepts outgoing ordinary/typed ability profiles
without inventing a pursuit controller. The shared population gate permits combat
membership and explicit solo first-tag credit; singleton pursuit/reset/public NPC
attacks and unqualified progression/loot launch combinations remain refused.
Configuration reports expose the installed typed-combat capabilities.
The new owned qualifier uses the actual play launcher, OIDC login, PostgreSQL-backed
inventory and native encrypted client. Fresh admission and database process restart/
rejoin pass with five NPCs, player health 100, out-of-combat membership and identical
inventory at revision 0. Both logins verify; inventory ensures and exact gameplay
profile checks succeed. Native screenshots after bounded graphics warmup show all
five wolf rigs, health/mana, combat state and Arcane Bolt/Sword Slash actions. Initial
captures were too early for GPU pipeline readiness; the final qualifier waits for
asset/readiness observations plus a bounded warmup before capture.
This qualifies real account-backed profile admission and UI, not native typed hits,
first-tag grants or NPC retaliation. No OS mouse/keyboard input was automated.
Private services/processes/tickets are cleaned up; password files are removed.
Configuration tests, launcher regressions, Python compilation, formatting, strict
workspace/all-target Clippy and client/server build pass. RX 7900 XTX / RADV NAVI31 /
Vulkan / Mesa 26.2.6, 1280x720, zero GPU diagnostics. Evidence:
build/population-typed-native-v3/qualification.json and its configuration/fresh/resumed
artifacts; build/population-typed-launch-build.log.

P3-09 / P3-10 / P3-11 population first-tag SQL receipts, 13 November 2026:
The owned PostgreSQL competing-hitter qualifier now also loads the checked five-NPC
population package produced by the editor. Two public World actors contest one NPC;
the first effective tagger retains the XP/reward recipient while another actor lands
the fatal typed Arcane hit. Both players stay at 100 health and the other four NPCs
remain unharmed. This deliberately retains the existing unequipped/no-mana Arcane
fixture and synthetic account/quest acceptance; it is not normal equipment balance.
The original owner receives 25 XP, one legacy SQL quest count and one unconsumed
training claim. The finisher receives none. A held SQL row lock prevents successful
acknowledgement while the fixed simulation advances; duplicate receipts/claims do
not multiply, and a replay under the finisher is refused. Connection and PostgreSQL
process restart preserve both recipients' exact state with fsync, synchronous commit
and full-page writes enabled. Owned password files are removed on cleanup.
This covers one defeated life of the five-actor population, not ten competing lives,
SQL-backed encrypted clients, normal population quest interaction or loot consumption.
The population branch routes trusted World recipient facts to the isolated legacy
SQL lifecycle fixture without installing the singleton lifecycle interaction mode.
The preserved saved-terrain/patrol qualifier also passes after this refactor.
Formatting, strict workspace/all-target Clippy, Python compilation and example build
pass. Evidence: build/population-credit-durable-v1/verification.json,
build/singleton-credit-durable-regression-v1/verification.json and
build/population-credit-durable-build.log.

P5-17 managed population player-life integration, 13 November 2026:
Population Start playtest now freezes character stats, the shared life policy and
player respawn data beside the exported creature/combat files. Export validates the
life binding before publication; the managed launcher preflights both life hashes
before starting children and passes identical files plus public-life replication to
the server and every client. Legacy packages can still launch without the explicit
player-life option. Missing/unvalidated life context refuses before session creation.
The actual offline-baker export test verifies unchanged frozen bytes and authored
players/routes. All 238 editor tests pass (the socket-restricted encrypted regression
was rerun successfully with localhost access); 10 asset checks remain ignored in the
regular suite. Nineteen managed-launcher tests, Python compilation, formatting,
strict workspace/all-target Clippy and editor build pass.
Headless editor export followed by two actual native clients passes using the new
package: five passive wolf rigs, two encrypted admissions, movement controller
completion, three public-life frames, zero input rejections/recoveries/backpressure
disconnects and zero GPU diagnostics. The bounded session ends at its duration;
owned processes/tickets are removed and the source zone is unchanged. No OS input
was automated. This qualifies the shared export/managed-launch path, not a new
mouse-driven Start/Stop menu acceptance or NPC retaliation. Native Linux Vulkan:
RX 7900 XTX / RADV NAVI31 / Mesa 26.2.6, two 1280x720 clients.
Evidence: build/editor-population-life-native-v1/verification.json,
build/editor-population-life-build.log and build/editor-population-life-final.log.

P3-09 / P5-17 normal passive-population player-life launch, 13 November 2026:
The ordinary client/server population path now accepts paired player-respawn and
retaliation-policy profiles to bind shared player life, using the exact checked
standalone creature bytes from the population package. It installs no NPC retaliation
or pursuit. The normal Python launcher selects resources without inventing a patrol
or navigation override. Public player-life replication is supported; richer population
membership/credit/progression/loot launch gates remain in place.
Headless configuration reports expose both life profile hashes and validate the real
schema-3 five-NPC package without starting renderer or transport. An owned native
Linux client/server check passes: five wolf rigs, health 100, mana 100, generation 1,
zero player deaths and one live public actor. Screenshot inspection confirms the
health/mana/alive interface; no OS mouse or keyboard automation was used. The visual
qualifier now serializes its duration as integer seconds, as required by the client,
so fractional CLI parsing cannot silently fall back to the 65-second default.
Configuration tests, all seven launcher tests including actual binary preflight,
Python compilation, formatting, strict workspace/all-target Clippy and client/server
build pass. Native Vulkan validation has zero diagnostics on RX 7900 XTX / RADV
NAVI31 / Mesa 26.2.6, 1600x1000. Owned processes and tickets are cleaned up.
Evidence: build/population-life-configuration.json, build/population-life-native-v2,
build/population-life-launch-build.log and build/population-life-launch-final.log.
Managed editor export of these life profiles is the next integration step.

P3-09 / P3-11 population quest-loot transport, 13 November 2026:
The encrypted authored-population fixture now covers quest-conditioned private loot
and public player-life replication. At 20/30/60 Hz, the original tag owner's exact
fatal-life event routes to the journal queue; a competing finisher gets neither
quest credit nor a pickup entitlement. Existing full-bag/retry, successful private
pickup and spent-claim refusal checks pass. Both clients observe both living players
while one of five passive NPCs dies; the four bystanders retain full health.
Three actual encrypted population checks pass with deterministic UDP impairment.
This uses synthetic inventory/progression owners and tests routing, not durable
quest eligibility, SQL transactions, player death/respawn presentation or normal
launcher adoption. The three preserved single-patrol credit regressions, formatting
and strict workspace/all-target Clippy pass. Evidence:
build/population-quest-loot-check.log and build/population-quest-loot-final.log.

P3-09 / P3-10 / P5-17 population reward routing, 13 November 2026:
Rewards now bind the checked population creature definition and resolve the exact
fatal life and authoritative corpse position, removing the singleton patrol-only
assumption. Existing recipient policy, fixed-step work bounds and durable-owner
responsibilities remain unchanged. Wrong creature profiles and repeated installation
refuse without changing identity. Across five NPCs, eight players and two generations
at 20/30/60 Hz, first-tag reward ownership, duplicate-fact suppression, exact corpse
positions and rejection of retired-life facts pass using actual authored assets.
Two additional encrypted two-client checks use the real checked five-NPC population
at all three rates with delayed/reordered/lost/duplicated UDP. Only the first tagger
receives XP/reward work; the competing finisher cannot pick up the private corpse.
Full-bag retry, successful pickup, stale-claim refusal and unchanged bystander health
pass. The two-hit transport fixture explicitly sets one NPC to 20 HP; it does not
establish normal balance. Inventory/progression owners are synthetic committed ports:
this is no new SQL durability, OIDC, native UI or ordinary-launch adoption claim.
Prerequisites are checked population placement, shared player lives, typed combat,
combat membership and exact-life first-tag credit, qualified in preceding slices.
All seven authored-population checks and 501 regular network tests pass (seven
asset-dependent checks ignored in the regular suite). Formatting and strict
workspace/all-target Clippy pass; rendering is unchanged. Evidence:
build/population-rewards-final.log, build/population-encrypted-credit-check.log
and build/population-rewards-lint.log.

P5-17 standalone creature context native editor qualification, 13 November 2026:
Owned native Linux checks now cover File -> Load creature definition, selecting an
unresolved spawn group, Use loaded creature, undo/reapply and population export.
Loading itself leaves the draft unchanged; assignment is undoable. The loaded file
prepopulates export without manual path replacement. Invalid spacing refuses before
publication; the five-creature package matches the current draft while original zone,
owned source file and creature definition bytes remain unchanged.
A second native check preloads --creature-definition and starts a managed population
playtest from Zone. Two encrypted clients are admitted, the test controller finishes,
state traffic is sent with no rejected inputs/recoveries, and Stop cleans processes
and tickets. The standalone creature and wolf GLB are frozen byte-for-byte in the
package. No new rich-combat/first-tag normal-launch claim is made by this legacy
passive playtest. Inspection found stale guidance claiming population export was
unconnected; the inspector now points to File export and Zone playtest, and generic
export directs spawn-group users to the population workflow.
All 238 editor tests pass (10 asset-dependent checks remain ignored); the focused
export guard, fmt, strict workspace/all-target Clippy and rebuild pass after final
wording. Native checks have zero GPU diagnostics on RX 7900 XTX / RADV NAVI31 /
Vulkan device 29772, editor 3440x1440. Evidence: build/editor-creature-context-native-v1,
build/editor-creature-context-playtest-native-v1, build/editor-creature-context-final.log
and build/editor-population-guidance-final.log. Source files remain unchanged.

P4-03 / P3-11 checked native quest travel, 13 November 2026:
The owned native authored introduction and three-kill follow-up now pass using the
checked client follower for both long-distance legs and ordinary keyboard alignment
near contacts. Outward travel takes 53.664 s and return 52.835 s across 136 points,
with no route failures, no player deaths and no OS mouse camera steering for travel.
All three kills count, four quest actions apply without rejection, and turn-in ends
at revision 11 / 125 XP / two completed quests. Owned PostgreSQL process restart and
fresh OIDC rejoin preserve the exact result without duplicate actions/rewards.
An earlier run exposed death during endpoint alignment: the qualifier now watches
exact player-life generation during walking/turning, releases owned keys immediately,
and bounds restart/return-via-respawn handling. An initial repair used the UI key
helper's 100 ms hold floor and overshot small turns; the final repair adds observations
to the existing precise gameplay hold. Five focused tests cover death, fast respawn,
no key press from a dead start, short-turn timing and release after observation error.
Native success had zero deaths; recovery branches are unit-tested, not newly native-
qualified. Python compilation passes; Rust binaries rebuilt from the previously
fmt/Clippy/network-tested tree. RX 7900 XTX / RADV NAVI31 / Vulkan / Mesa 26.2.6,
1280x720, zero GPU diagnostics. Private services close. Evidence:
build/authored-quests-checked-travel-native-v4/{qualification.json,fresh/,resumed/}.
This qualifies test travel, not player auto-pathing, automatic combat facing,
area-quest travel or population first-tag normal-launch adoption.

P3-09 / P5-17 public avatar life for passive populations, 13 November 2026:
Public player-life admission now binds the shared Lives owner instead of requiring
a single NPC retaliation controller. It retains healthy-authority, exact identity,
pre-admission and duplicate-install checks, including paired life errors.
All five authored population fixtures verify empty initial rosters, five/eight
connected players, and an isolated trusted player death after the NPC lifecycle
checks. Respawn advances only that player's generation, other records stay exact,
disconnect removes only that player, and the existing bounded wire round-trips the
public roster at 20/30/60 Hz. This test damage isolates life projection; it is not
population NPC retaliation. All 501 ordinary network-library tests, five authored
fixtures, fmt and strict workspace/all-target Clippy pass. Evidence:
build/population-avatar-{checks,final}.log. No new wire format or normal client/
launcher adoption; no new rendered avatar claim. Validation was headless. The user
subsequently reauthorized mouse/display use for needed native checks.

P3-09 / P3-10 / P5-17 passive population first-tag ownership, 13 November 2026:
Explicit credit installation now admits checked passive typed/membership populations.
Bounded lifecycle sync retains independent live ledgers, resets only departed owners'
unfinished claims and removes retired NPC identities; fresh lives get empty entries.
Paired pursuit/reset behavior remains unchanged. Completed facts retain their owner;
the existing solo-recipient adapter still checks current owner admission separately.
The authored fixture tests five taggers plus three distinct finishers within the
existing eight-player cap, leaving two uncontested controls. Three competitors cannot
steal tags or solo recipients; each fatal ledger totals exactly 100 health lost with
two contributors for contested NPCs. Both generations pass at 20/30/60 Hz, with exact
actor lives, independent membership grace and no inherited tags. A registry test
covers departure isolation, replacement, invalid identity-set refusal and retained
finished ownership. Initial ten-player fixture correctly hit the admission cap;
the revised fixture preserves the cap. All five authored population tests, all 501
ordinary network-library tests, fmt and strict workspace/all-target Clippy pass.
Evidence: build/population-credit-checks-v2.log and build/population-credit-final.log.
This qualifies opt-in World ownership/recipient facts, not durable competing-player
population rewards, normal launcher flags, NPC pursuit or native/editor adoption.
No display access. Earlier single-player SQL last-hit qualification remains separate.

P3-09 / P5-17 live passive-population combat membership, 13 November 2026:
Explicit membership admission now supports checked passive populations with both
ordinary and typed ability damage installed. A complete bounded encounter snapshot
synchronizes each NPC independently; passive NPCs supply hostility grace but do not
invent pursuit/active-encounter reasons. Death and fresh-ID replacement retire only
that exact opponent. Existing single-pursuit admission and active reasons remain.
Five-player authored special/projectile fixtures verify membership is empty before
resolved attempts, present during each surviving fight and cleared at death and
respawn. Under-capacity and duplicate policies fail without identity changes; no
incoming or active-pursuit reason appears. All four authored population fixtures
pass at 20/30/60 Hz; all 500 ordinary network-library tests, fmt and strict workspace/
all-target Clippy pass. Evidence: build/population-membership-{checks,final}.log.
This installs no population ownership/credit, NPC pursuit/retaliation or normal
launcher/client/editor flags. Headless only; existing membership wire is unchanged.

P3-09 / P5-17 passive population typed ability damage, 13 November 2026:
Explicit typed ability installation and resolution now accept the checked passive
physical/ordinary population context. Both melee specials and arcane projectile
impacts validate exact live creature identities and use population defensive facing;
existing pursuit readiness/return behavior is preserved. Wrong ability-catalogue
bytes and duplicate installation fail without changing World identity.
Four separately selected authored fixtures pass at 20/30/60 Hz: physical swings,
ordinary swings, sword specials and cast-time arcane projectiles. Five players use
required equipment, each resolves one typed ability against its NPC then ordinary
swings finish the life; both generations compare exact resolved draws/results and
health loss with the existing profiles. All ten ability facts per rate preserve
player life identity; stale NPCs are refused, and no incoming strikes occur.
All 500 ordinary network-library tests, fmt and strict workspace/all-target Clippy
pass. Evidence: build/population-abilities-final.log. This does not install passive
population membership/credit, NPC retaliation/pursuit, normal launcher flags or
editor controls. Existing fixture numerical rules remain; no display access.

P3-09 / P5-17 passive population ordinary melee outcomes, 13 November 2026:
Explicit ordinary weapon outcomes now admit checked passive physical populations
with healthy shared player-life authority. Exact live creature-facing lookup keeps
patrol orientation and defines stationary population zero yaw (-Z), matching the
existing stationary presentation without target tracking. Outgoing eligibility and
resolution use exact bound target identity; the incoming pursuit adapter is unchanged.
The five-player/five-NPC authored fixture checks two generations at 20/30/60 Hz,
each server-resolved draw/result/health change against the existing ordinary profile,
no incoming strikes, stable player lives, fresh NPC IDs and retired facing refusal.
Additional supported front/back probe positions confirm defensive orientation. Public
attack telegraphs and typed ability installation remain explicitly pursuit-gated.
All 500 ordinary network-library tests and both separately selected authored physical/
ordinary population tests pass; fmt and strict workspace/all-target Clippy pass.
Evidence: build/population-ordinary-final.log. No new formula coefficients, native
rendering, population pursuit/retaliation, first-tag rewards, launcher flags or editor
controls are claimed. Headless only; authored population headings remain future work.

P3-09 / P5-17 passive population physical melee, 13 November 2026:
Explicit physical-damage installation now accepts checked homogeneous passive
populations with shared player lives and exact equipment bindings. Outgoing weapon
eligibility/resolution checks the exact live creature type instead of requiring a
patrol. Existing paired patrol requirements and incoming retaliation are retained.
The real authored western-grove fixture uses five equipped players and five NPCs:
weapon-timed swings kill two generations at 20/30/60 Hz; each hit matches the existing
physical reference calculation, actual health loss and exact player life. Fresh
NPCs are matched by spawn position rather than death/identity allocation order;
retired target selection fails and player health/lives remain unchanged. Missing
player-life context, mismatched item bytes and repeated installation leave identity
unchanged. All 500 ordinary network-library tests and the separate asset-dependent
population test pass, along with fmt and strict workspace/all-target Clippy.
Evidence: build/population-physical-final.log. This uses existing fixture formulas;
no new Classic coefficients, outgoing avoidance tables, population retaliation,
first-tag rewards, normal launcher flags or editor controls are adopted. No display.

P3-09 / P5-17 bounded combat-membership registry prerequisite, 13 November 2026:
Membership now keeps exact creature keys in a bounded registry instead of one NPC
field. Player observation retires missing NPC lifetimes independently, resolves
only the specified opponent and preserves other active/hostility reasons. Refused
observations leave the original player state unchanged. Empty, duplicate, mixed-
epoch, over-target-budget and over-policy-capacity registries are rejected.
Two new registry tests exercise retirement, replacement without inherited hostility,
independent resolution, grace expiry and stale observations at 20/30/60 Hz. Existing
World pursuit/typed-damage membership and encrypted owner-private tests regress.
All 500 network-library tests, fmt and strict workspace/all-target Clippy pass.
The initial restricted filtered run denied two private UDP sockets; the full
headless rerun passed with localhost access and display variables removed.
Public membership admission still requires the single typed pursuit encounter;
this internal prerequisite does not enable passive-pool membership or first-tag
rewards. Evidence: build/membership-registry-final.log. No display access.

P3-09 / P5-17 passive population player-life admission, 13 November 2026:
An explicit pre-admission World API installs shared player lives for checked passive
populations with matching creature behavior and combat resources. Standalone and
legacy creature inputs retain exact source identities; canonical behavior permits
validated population binding. Missing combat, mismatched stats/behavior and repeated
installation fail without changing World identity. Five players retain their exact
lives and full health across five NPC deaths/fresh-ID respawns at 20/30/60 Hz.
Nine wire tests and all 498 network-library tests pass, along with fmt and strict
workspace/all-target Clippy. The updated owned PostgreSQL fixture records ten distinct
NPC lives, 250 XP and ten quest counts; duplicate replay adds nothing, simulation
advances during a blocked SQL award, and process restart retains receipts. Shared
player life remains healthy throughout. Evidence: build/population-player-lives-
{checks,final}.log and build/population-durable-v3/verification.json.
This opt-in headless API adds no NPC retaliation, pursuit, typed population damage,
membership, first-tag policy or normal launcher/client adoption. The SQL fixture
retains its explicit single-player development last-hit scope. No display access.

P3-09 / P5-17 shared player-life ownership prerequisite, 13 November 2026:
Player profile/admission, health liveness, respawn counters/errors and private
life observations now have a separate Lives owner in combat authority. NPC
retaliation retains its own engagement/pursuit state; the existing paired install
API still requires the matching single patrol and publishes both together.
Existing profile identity and reported aggregate counters remain compatible.
Respawn errors retain the paired adapter's fail-closed encounter behavior.
An internal checked-World fixture removes the NPC controller before player join:
health admission, trusted death and respawn still work at 20/30/60 Hz, with the
same player session, fresh life/input generations and supported home within 0.1 mm.
The public-avatar unavailable-authority regression now removes the actual Lives
owner. All 498 network-library tests, fmt and strict workspace/all-target Clippy
pass, including existing paired retaliation, typed combat and encrypted life flows.
This exposes no population life install, new damage authority, public protocol,
normal reward flag or client behavior. No native/display check was performed.
Evidence: build/shared-player-lives-final.log.

P3-09 / P5-17 indexed creature-credit state prerequisite, 13 November 2026:
Credit authority stores bounded per-creature encounter entries, including ledger,
resolution serial, departure/reset flags and immutable fatal credit. Cast capture,
white-melee capture, damage preflight/commit and recipient lookup address the exact
victim identity. New targeted observation methods reject player/retired identities;
legacy unaddressed observations require one entry. Existing profile identity and
singleton pursuit admission/synchronization remain, including serial continuity
across respawn. No population credit/life/membership admission or reward flags change.
Independent-ledger checks verify separate owners, departure/reset generations,
retained finished credit, stale epochs, duplicate/empty/over-capacity refusal.
Actual World targeted observations and stale respawn queries regress alongside
competing hitters, delayed impacts, resets and encrypted recipient routing.
All 497 network-library tests, fmt and strict workspace/all-target Clippy pass.
The initial restricted test run refused three UDP socket checks; the complete
headless rerun permits private localhost sockets and removes display variables.
Evidence: build/creature-credit-index-final.log. Next integration still needs
per-population player life, typed combat/membership and lifecycle synchronization;
the registry alone is not live multi-creature first-tag adoption.

P3-10 / P3-11 / P5-17 population durable receipt qualification, 13 November 2026:
The new headless population_durable_qualification example loads a real checked
five-actor export and drives one synthetic player through ten fatal lives across
fresh-ID respawns. Actual World XP and quest facts agree and all ten KillIds are
distinct. The existing asynchronous Worker commits 250 XP and ten quest counts;
replaying every fact in reverse and forward order adds nothing. A held progression
row lock prevents award acknowledgement while ten further World ticks advance.
Fresh Store connections verify the ready quest/count and XP. The owned PostgreSQL
runner then restarts the process and verifies 250 XP, journal revision 11 and ten
receipts in each kill path; fsync/synchronous_commit/full_page_writes are on.
Plaintext password files are removed. Initial v1 refused a fixture World origin
that differed from the saved player spawn; v2 uses the authored spawn and passes.
This is explicitly a one-player development last-hit fixture with synthetic
acceptance and a ten-kill quest variant. It neither establishes population first-tag
eligibility nor enables normal reward launch flags, OIDC, encrypted clients, native
UI, quest turn-in or loot. Per-creature ownership remains the next reward prerequisite.
Example build, fmt, strict workspace/all-target Clippy and Python compilation pass.
Evidence: build/population-durable-build.log; build/population-durable-v2/
{verification.json,world-postgres.log,restart-rows.txt}. No display access.

P5-17 creature context startup and headless validation, 13 November 2026:
Editor --creature-definition FILE seeds the same direct-load context. Headless mode
reports its ID/canonical path without creating a window. Context validation runs
before prepare can write an explicit --output; missing/invalid inputs preserve an
existing output file. Export modes refuse this context flag and continue using
--population-creature for their explicit binding. Two real-binary Python checks
pass with display variables removed, covering standalone/legacy files, read-only
source bytes, failure-before-output and unambiguous export refusal. Editor build,
fmt and strict workspace/all-target Clippy pass; native startup remains unverified.
Evidence: build/editor-creature-cli-{checks,runtime}.log.

P5-17 direct creature loading in the editor, headless checkpoint, 13 November 2026:
File → Load creature definition uses the existing bounded JSON browser and accepts
standalone or validated legacy creature files without a quest template. Loading
preserves document/history/saved state; bad files preserve the previous context.
Use loaded creature applies the existing undoable spawn-group ID edit. The inspector
refreshes on context changes and shows the source file; an explicitly loaded type
takes precedence over a gameplay template's creature. Population export/Start seeds
its creature field from that path. Session context is not stored as a zone dependency.
All 238 editor tests pass (ten asset-dependent checks remain opt-in), including the
actual private UDP export regression, read-only browser failure handling, assignment/
undo, inspector cache refresh and export field default. Fmt and strict workspace/
all-target Clippy pass. Initial checks exposed a test fixture already using the
same creature ID and sandbox socket refusal; both were resolved before acceptance.
The final run removed DISPLAY/WAYLAND_DISPLAY. No mouse/display or native rendering
check was performed; new menu layout and native interaction remain unverified.
Evidence: build/editor-creature-context-final.log.

P5-17 standalone population creature definitions, 13 November 2026:
Population loader and editor export accept bounded schema-3 creature type files
without a patrol route. Explicit can_deflect and existing behavior bounds remain;
unknown/route fields, missing required values and unsupported schemas refuse.
Legacy schema-1/2 patrol files still validate before extracting the type. Common
validation is shared, and equivalent legacy/standalone types keep the same canonical
population identity. Patrol and gameplay-manifest inputs retain their old contract.
The new development-creature-passive.json fixture has no aggression; this does not
enable roaming, pursuit, player life, typed pool damage or first-tag rewards.
Seventeen creature tests and two editor export unit tests pass. Actual baked
network snapshot reload with two test players/checked route passes headlessly.
The five-actor western-grove World fixture uses the standalone file at 20/30/60 Hz,
verifying combat, XP/quest facts, fresh-ID respawn and identity compatibility.
Fmt and strict workspace/all-target Clippy pass. No display or rendering change.
Evidence: build/standalone-creature-{checks,integration}.log.

P3-09 / P5-17 damage definition binding prerequisite, 13 November 2026:
Physical damage profile validation now accepts the validated creature Definition
rather than requiring its patrol Profile. Existing client, gameplay bundle and
World callers pass that definition; patrol authority admission guards remain.
A detached-type regression verifies unchanged damage/context identity and foreign
creature refusal. No population typed damage, life, first-tag or reward policy is
enabled by this prerequisite. All 493 network-library tests pass, including real
private UDP checks; the initial sandbox-only run refused socket creation and was
rerun with local socket permission. Fmt and strict workspace/all-target Clippy pass.
All work is headless. Evidence: build/damage-definition-binding-final.log.

P4-03 headless authoritative quest-route qualification, 13 November 2026:
The opt-in follower now has a real authored-World regression: shared Classic
controls emit ordinary queued commands through authority and Avian collision,
with owner-side terrain polling outside fixed simulation. The contact-v3 village/
grove trail completes all 136 grounded points outward and back at 20/30/60 Hz.
Outward takes 52.8–53.2 simulated seconds and return 53.17–53.7; endpoint error
is at most 0.25 m, neutral input stops movement, and recoveries remain zero.
A turn budget derived from route bends rejects repeated waypoint spins. Thirteen
controller unit tests pass, two asset-dependent tests remain opt-in; the new
actual-route test passes separately. Fmt and strict workspace/all-target Clippy
pass. No renderer, display, mouse, authenticated transport, quest UI or durable
reward acceptance is claimed. Full native checked-route quest flow remains pending.
Evidence: build/quest-route-authority-final.log. Reproduce with THEIA_ROUTE_WORLD
and THEIA_ROUTE_FILE, then cargo test -p theia-client
actual_route_walks_out_and_back_through_authority_at_all_rates -- --ignored --nocapture.

P3-11 / P5-17 population quest-reference and occurrence prerequisite, 13 November 2026:
Quest catalogue validation now recognizes the installed passive population's creature
type independently of its live actors. Reward/document/area alias checks use the
same installed-type lookup. Trusted quest kill occurrences resolve exact combat
incarnations after target retirement, deduplicate the batch and reject old lives
after fresh-ID respawn, matching the XP fact path. No quest acceptance, durable
award, first-tag ownership or population CLI/export policy is enabled here.
Actual western-grove navigation/World checks at 20/30/60 Hz install a supported
guide and catalogue alongside five actors, reject a foreign kill objective without
changing identity, and verify five matching XP/quest facts, duplicate handling and
stale-life rejection. All 492 network-library tests, fmt and strict workspace/all-
target Clippy pass. All work and verification are headless under the user's renewed
mouse/display reservation. Evidence: build/population-quest-facts-checks.log.

P4-03 checked quest-travel wiring, headless checkpoint, 13 November 2026:
Shift+F7 explicitly restarts an opt-in checked route outward, including after a
return-leg interruption or player respawn. It clears the old input-incarnation
context, requires focused activation and retains the original checked-start guard;
no position, authority or normal player-control change. F7 retains its existing
next-leg/manual behavior. Completed-route status exposes the new shortcut.
The existing authored quest qualifier accepts --checked-travel to prepare a paused
route and use the follower for long village/grove legs. Short endpoint/combat
alignment uses bounded ordinary A/D holds instead of camera corrections. Ordinary
quest/UI/combat commands remain. Holds release on exceptions and reject foreign
focus/invalid duration. Cursor readiness now uses one telemetry snapshot per poll.
Thirteen controller tests and actual contact-v3 world/navigation route preparation
plus wrong-floor refusal pass. Two Python input-helper safety checks use mocks with
no X connection; Python compilation, fmt and strict workspace/all-target Clippy pass.
The native attempt reached login and the paused 136-point route, but stopped during
cursor readiness before any quest action. User resumed mouse/display use and now
requires headless work; owned test services/processes are closed. Full checked-route
quest/combat/area completion, restart/rejoin and updated native status rendering
remain unverified. Preserve the earlier completed manual-travel quest evidence.
Evidence: build/quest-checked-travel-{build,headless-checks,final-headless}.log;
build/authored-quests-checked-travel-native-v1/ (incomplete attempt, not acceptance).

P3-10 / P5-17 population fatal-hit definition prerequisite, 13 November 2026:
Trusted XP fact collection can resolve each bound passive population incarnation
through combat health after death removes targetability. Respawn replaces that
identity, so replaying the old fatal batch no longer resolves it. Progression
profile admission accepts the installed population definition and still rejects
foreign recipe IDs. Existing patrol recipient policy and profile identity remain.
This creates bounded facts only: population progression CLI remains explicitly
refused, no durable grant/quest integration or first-tag policy expansion is claimed.
The adopted first-tag recipient policy must be connected per population actor before
normal pool rewards are enabled; existing development fatal-hit policy is not a
new production reward decision.
Actual navigation/World tests kill five independent actors at 20/30/60 Hz, verify
five actor/victim/type facts, duplicate-batch deduplication, untargetable dead actors
and stale-fact rejection after fresh respawns. The initial smaller native-combat
fixture passed those cases but could not satisfy the retained over-capacity spatial
fixture; the complete check passes on the established western-grove valley fixture.
All 492 network-library tests, fmt and strict workspace/all-target Clippy pass.
No rendering change or new GPU/SQL/Windows claim.
Evidence: build/population-xp-facts-{checks,valley-check,network-regressions}.log.

P5-17 / P2-13 saved particles in authored population playtests, 13 November 2026:
Population exports now retain saved particle placements through the existing
world exporter. The predicted authored-world store admits manifest-bound particle
catalogues and verifies visual/effect/texture dependencies before simulation.
Client preflight retains existing resource/decoded-image budgets. Standard particle
presentation waits for authored scene/GPU readiness and anchors placements through
checked f64 global coordinates across local render-frame changes. F9 affects only
world effects. No navigation, gameplay collision, authority or fixed-step I/O added.
Eight authored-world tests, eight particle tests and the actual export/dependency
regression pass; fmt and strict workspace/all-target Clippy pass. Headless combined
package/preflight passes with one effect/five actors; missing effect, changed
published effect and source-isolation checks pass. The initial broad network test
command was interrupted while linking unrelated binaries and replaced by focused
library tests. An early export check correctly exposed the old authored-store
particle refusal, now replaced by explicit validated dependency admission.
Native editor assignment/undo, export, two-client Start and Stop pass with copied
appearance and particle dependencies; checked route takes 11.86 s, final authority
error 0.181 m. Native combat repeats approach, five casts, independent death and
fresh-ID respawn, then checked return. Four other actors remain unchanged. One
live effect records 1501 visible emitter frames, zero unready frames; normal F9
hide/restore passes twice with unchanged health. No dropped creature cues, rejected
inputs or movement recoveries. Screenshot review found the effects toggle over
the diagnostic HUD; it now uses the lower right in graybox/authored sessions and
the corrected native screenshots were inspected. Linux RX 7900 XTX / RADV NAVI31,
Vulkan device 29772, validation clean; editor 3440x1440/client 1600x1000. Original
review editor/source assets untouched; owned processes/tickets close. This is a
bounded authored package, not streaming, cosmetic-load/capacity, quest-credit or
Windows qualification.
Evidence: build/authored-particles-{final-checks,layout-checks}.log;
build/population-particles-package-v1/qualification.json;
build/editor-population-particles-native-v1/{qualification.json,finished.png};
build/population-particles-combat-native-v2/{qualification.json,effects-hidden.png,effects-restored.png}.

P5-17 / P4-03 native population combat after checked travel, 13 November 2026:
Owned native client follows 27 checked points, releases controls, selects through
normal Tab and casts five normal Arcane Bolts (100→80→60→40→20→0). Four other
creatures retain full health. The defeated actor respawns after the fixture's
three-second deadline with a fresh entity ID at the same home; retired selection
clears. Six rig attachments, 108 hit frames, 102 dead frames, no dropped cues.
F7 returns along the checked route. Outward 11.56 s, return 12.08 s; no OS mouse
camera/movement steering, rejected inputs or movement recoveries. Read-only opt-in
OS qualification telemetry now includes actor health/identity, visual metrics and
route state; tools/qualify_population_combat.py owns and cleans up its processes.
The harness activates only its still-PID-owned client before normal key actions;
two earlier attempts stopped safely when desktop focus changed during long waits.
Screenshots inspected at 1600x1000; Linux RX 7900 XTX / RADV NAVI31, Vulkan device
29772, validation clean. Fmt, strict workspace/all-target Clippy and client build
pass. This uses the development schema-1 ability and one passive pool, without
quest credit, pursuit or production combat-facing qualification. The exported
snapshot is copied before overriding respawn duration; source package unchanged.
Evidence: build/population-native-combat-build.log and
build/population-native-combat-v3/{qualification.json,selected.png,dead.png,respawned.png,returned.png}.

P5-17 / P4-03 frozen creature appearance in population playtests, 13 November 2026:
Population export/Start dialogs now offer an optional creature GLB. Editor
--creature-asset seeds that field and also works with headless population export.
The worker copies validated bytes as creature.glb into the owned snapshot and
records their SHA-256; managed population clients receive that copy. Source edits
cannot change the published copy. Appearance is client-only and does not change
population authority/identity, spawn bindings, health or model-ID resolution.
The shared current-adapter envelope check accepts bounded embedded GLB 2 assets
(8 MiB file, 2 MiB aligned JSON, one binary buffer/scene/mesh/material/skin) with
exactly Idle/Walk/Run/Attack/Hit/Death named clips. External buffer/image URIs,
truncation, malformed chunks and incompatible adapter shape refuse. Bevy remains
the actual mesh/skin/animation loader and performs runtime data validation.
Client configuration reports expose selected appearance without starting rendering
or networking; managed session reports retain the copied path and selection.
236 ordinary editor tests pass (10 optional ignored), plus the actual navigation/
appearance snapshot and unsafe-floor refusal test. Shared asset tests pass in both
apps, five dialog tests and 17 launcher regressions pass; malformed asset export
refuses before baking/publication. The refusal fixture's remaining-input count was
corrected after adding its second input file. Fmt and strict workspace/all-target
Clippy pass. Actual client preflight accepts the wolf and refuses malformed GLB.
Native editor assignment/undo, optional appearance field, package export, two-client
Start, patrol arrival and Stop pass. First client arrives in 11.85 s with 0.181 m
authority error and manual release; frozen appearance is recorded for both clients.
The first automation attempt hit startup menu timing; the harness now waits for
stable menu geometry. Separate native playback from the exported appearance loads
five animated wolf rigs, with five idle transitions and no dropped cues. Screenshots
inspected at editor 3440x1440 and client 1600x1000. Linux AMD Radeon RX 7900 XTX
(RADV NAVI31), Vulkan device 29772, validation clean. Source files and original
review editor untouched; owned children/tickets close. No generic model catalogue,
pursuit/loot/quest binding or native Windows acceptance claim.
Evidence: build/population-appearance-{build,checks,refusal,launcher-tests,final-checks}.log;
build/population-appearance-preflight-v1/qualification.json;
build/editor-population-appearance-native-v2/{qualification.json,dialog.png,package};
build/population-frozen-appearance-native-v1/{qualification.json,scene.png,client.log}.

P5-17 / P4-03 editor-authored test-player travel, 13 November 2026:
Test Player property actions now cycle next/previous authored patrol paths, using
stable path IDs in the existing controller reference. Assignment preserves feet,
uses ordinary undo/redo and displays the path name. Manual/walk-turn remain choices.
Population playtest export bakes navigation first, prepares a grounded route from
the player's checked landing through the assigned path, then freezes a per-player
route in the snapshot. Runtime uses normal client input with explicit return legs.
Client and editor share grounded-route preparation, strict source/floor/clearance
checks and existing 8192-sample/256-point budgets. No navigation or file loading
moves into the fixed step. Ordinary network export refuses patrol controllers with
an explicit requirement for population-playtest navigation; missing/deleted patrol
references refuse, disabled players do not create route work. No schema bump.
235 ordinary editor tests pass (the local UDP case rerun with socket access), plus
actual navigation snapshot/unsafe-floor refusal checks. Failed route export leaves
no published destination and preserves the previous package. Eleven controller
tests and the actual rolling-valley/wrong-floor regression pass; 17 launcher tests,
fmt and denied-warning workspace/all-target Clippy pass. A fixture schema mistake
was fixed before the actual snapshot acceptance; earlier logs preserve that failure.
Native editor assignment, undo/reassignment, invalid-spacing refusal, Start with
two real clients, route arrival and Stop all pass. First client follows 29 points
in 11.87 s, final authority error 0.182 m, releases input. Second uses its existing
walk-turn controller with 40 ms/way delay and 5 ms jitter. Five passive actors,
zero rejected inputs/recoveries, clean owned-process/ticket shutdown, source files
unchanged. RX 7900 XTX/RADV Vulkan validation clean; 3440x1440 editor screenshot
inspected. This moves test players, not NPC patrol AI or full quest/kill automation.
Evidence: build/editor-test-route-{checks,refusal-checks,launcher-tests}.log;
build/shared-grounded-route-checks.log;
build/editor-patrol-test-native-v1/{qualification.json,dialog.png,finished.png,package}.

P4-03 explicit checked test return leg, 13 November 2026:
Route documents may set return_trip=true. After arrival releases input, F7 starts
the same statically checked points in reverse; after returning, F7 may start outward
again. No automatic transition or interaction/attack is added. Manual cancellation
or failure restarts the current leg, never silently switches its destination, and
the current leg's checked-start proximity guard remains mandatory. Per-leg status
and telemetry identify outward/return and retain elapsed/turn/failure observations.
Eleven controller tests pass (one optional fixture ignored); fmt and strict
workspace/all-target Clippy pass after replacing an unnecessary checked unwrap.
Owned native Linux run starts paused, walks outward in 11.83 s, releases input,
then starts the reverse route through a second normal focused F7 key. Return takes
12.76 s, final authority is 0.182 m from the original start, controls released.
Five population actors remain admitted; RX 7900 XTX/RADV Vulkan validation is clean,
1600x1000 final status screenshot inspected. No camera/movement OS steering.
Evidence: build/test-route-return-checks.log and
build/test-route-return-native-v1/{qualification.json,native/qualification.json}.
This is a bounded static return path, not moving-target replanning or a completed
quest/kill migration. Combat displacement beyond the checked start still refuses.

P4-03 opt-in paused test-route start, 13 November 2026:
A checked route may set start_paused=true. Navigation/collision preparation still
runs before startup, but ordinary input remains available until the focused F7
key starts the route. This permits quest acceptance before test travel. Default
routes still start automatically. Arrival/failure releases ordinary input as before;
F7 restart still requires the original checked start. Configuration reports expose
whether the prepared controller starts active. Ten controller tests pass (one
optional fixture ignored), fmt and denied-warning workspace/all-target Clippy pass.
Owned native qualification observes four stationary inactive reports with zero
travel elapsed, starts through the normal F7 key, then completes in 11.86 s with
0.183 m final authoritative goal error and automatic manual release. Five actors,
RX 7900 XTX/RADV Vulkan, no GPU diagnostics; original editor untouched.
Evidence: build/test-route-paused-checks.log and
build/test-route-paused-native-v1/{qualification.json,native/qualification.json}.
The helper tools/qualify_test_route_paused.py creates a separate route copy and
owned qualifier process group; no source route edits or game-state injection.
Full quest/target/kill orchestration remains separate work.

P4-03 normal-launcher checked test travel, 13 November 2026:
tools/play.py accepts --test-route for one authored Classic client, preflights
that route with the actual client before server/login startup, and forwards it
only to the client. Multiple clients must use per-player managed scenario routes.
No route means unchanged manual play. Thirteen authored launcher tests and
17 managed launcher regressions pass. Actual normal-launcher Linux native run
completes the checked route in 11.83 s with 0.183 m final authoritative error,
releases input, retains five population actors and shuts down owned processes.
RX 7900 XTX/RADV Vulkan validation reports no diagnostics.
Evidence: build/test-route-play-{tests,managed-regressions}.log and
build/test-route-play-native-v1/{qualification.json,launcher.log,server.log,scene.png}.
This makes route travel available to the launcher used by account-backed quest
qualification; the complete quest sequence has not yet been migrated.

P4-03 checked-route input handoff, 13 November 2026:
Arriving or failing a checked route now releases ordinary player input automatically.
The terminal route result remains visible; F7 explicitly restarts with the same
checked-start requirement. Legacy repeating step controllers are unchanged.
Read-only observations continue after release so server corrections can settle:
the first native check exposed a stale pre-arrival authority observation (0.348 m)
and the reporting fix preserves both terminal state and later authority evidence.
Nine controller tests pass (one optional fixture ignored), workspace all-target
Clippy with denied warnings and fmt pass. Native Linux Vulkan repeat arrives in
11.88 s, final authority error 0.183 m, active=false, five admitted creature rigs,
clean GPU validation. Status screenshot inspected on RX 7900 XTX/RADV at1600x1000.
Evidence: build/test-route-handoff-checks.log and
build/test-route-handoff-native-v2/{qualification.json,scene.png,client.log,server.log}.
This enables subsequent ordinary interaction; no full quest-flow migration claim.

P4-03 rolling-ground test-route preparation, 13 November 2026:
Long path segments now project onto their continuous navigation/collision floor
at 0.1 m intervals before retaining roughly metre-spaced follower points. Strict
navigation layer sampling, grounded capsule checks and final segment-clearance
validation are retained. Endpoint floor changes refuse; budgets remain 8192
projection samples and 256 retained points. This changes test-route preparation,
not actor authority or ordinary NPC path behavior. The initial straight shortcut
near the valley cottage still refuses because the capsule has no safe support.
Three waypoint-guided valley approaches now pass preflight instead of failing
because linearly interpolated endpoint heights disagree with rolling terrain.
Actual rolling-route regression checks short retained segments and wrong-floor
refusal; strict workspace/all-target Clippy/fmt pass. Native real server/client
follows the western approach through authored scenery/terrain: 111 grounded
points, 48.93 s, about 0.108 m goal error and 2.575 radians total requested turn
(about 148 degrees). Authority receives 1554 inputs without rejection or movement
recovery. No OS character/camera input. Screenshot inspected at 1600x1000;
RX 7900 XTX/RADV Vulkan validation has zero GPU diagnostics. Native qualifier
now accepts a bounded --seconds 1..300 observation window for longer routes.
Evidence: build/test-route-grounding-{build,tests}.log;
build/test-route-input-v1/valley-*-grounded.log;
build/test-route-valley-direct-grounded.log;
build/test-route-valley-native-v1/{qualification.json,scene.png,client.log,server.log}.
The player can now approach the populated grove through checked test travel;
quest/NPC interaction, explicit target/range binding and kill automation remain
separate follow-ups. No universal route coverage or performance/capacity claim.

P4-03 / P5-17 per-player checked routes in managed playtests, 13 November 2026:
Schema-1 test scenarios may assign a client-only route file, exclusive with a step
controller. Route files resolve relative to the scenario; the existing byte/path
bounds apply. The actual client preflights every assigned route before any owned
process or session output is created. Server spawn profiles remain unchanged.
Seventeen launcher tests pass, including invalid-route preflight and child cleanup.
Actual Linux Vulkan session admits one manual and one route-following client;
the latter has 40 ms each-way delay/5 ms jitter, reaches the checked three-segment
goal within 0.176 m in 11.94 s and requests 3.063 radians of turn. Manual client
receives no controller. Both admit normally, with no rejected inputs or movement
recoveries; managed stop removes tickets/children without cleanup errors. GPU
validation logs are clean on RX 7900 XTX/RADV. Evidence:
build/test-route-managed-tests.log; build/test-route-managed-native-v1/{qualification.json,
launcher.log,session/}. This is external scenario support; editor route authoring
and full NPC/quest/target interaction automation remain follow-ups.

P4-03 / P2-04 checked test-route travel foundation, 13 November 2026:
The native client accepts explicit --test-route FILE, exclusive with the existing
step controller. Startup loads exact-source authored navigation, computes paths,
grounds their points and checks sampled capsule clearance before rendering or
connecting. The bounded follower emits ordinary Classic walk/turn input, uses
predicted feet for steering, and reports authoritative correction feet separately.
No pose teleport, actor facing bypass or OS mouse-driven travel is used.
Configured movement keys, Escape or mouse buttons yield to manual control; F7
also returns to manual. Incarnation/input-stream changes, inability to act, network
errors, route departure, stalls, lost readiness and total travel limit stop input.
Test-only tolerances are 0.25 m arrival, 1 m start/corridor, 8 s no progress,
10 s lost readiness and 600 s total; these do not change gameplay movement rules.
Pure steering tests cover 20/30/60/144 FPS, yaw wrap, bounded turns and failures.
All 255 client tests pass (two optional skipped); nine Classic-control tests and
strict workspace/all-target Clippy/fmt pass. Real headless preflight rejects wrong
floor/source, zero-length routes and conflicting controller flags. Native real
server/client completes the 28 m, three-segment route in about 11.91 s, ends
0.175 m from the goal and requests 3.058 radians total turn (about 175 degrees).
Authority reports 728 inputs with zero rejection/recovery; five passive creature
rigs remain admitted. RX 7900 XTX/RADV Vulkan/KHRONOS at 1600x1000 has no GPU
diagnostics. Screenshot inspected; test status moved clear of the target HUD.
Evidence: build/test-route-{build,final-checks,final-lint}.log;
build/test-route-input-v1/preflight-results.json;
build/test-route-native-v2/{qualification.json,world.json,scene.png,client.log,server.log}.
This completes static-route travel only. Managed per-player route selection,
obstacle-rich native runs and the complete NPC/quest/approach/kill flow with target
invalidation remain follow-ups; normal player manual-facing policy is unchanged.

P3-07 / P5-17 editor-owned population playtests, 13 November 2026:
Zone -> Start population playtest exports one checked passive group plus enabled
test players and starts the managed server/client session. The seven-field dialog
checks profile, spacing and player assets; repeated starts propose fresh snapshot
folders. Zone -> Stop network playtest and editor owner-exit use existing cleanup.
Shared scenario export checks every start against actual static collision, copies
controller scripts, and binds starts to the exported static world identity. The
snapshot retains the full source zone and an immutable development combat catalog.
Plain passive export still refuses test-player presets; explicit CLI combination
--population --network-test produces the same snapshot without launching a server.
Acceptance: 232 editor tests pass (ten optional skipped), actual population/network
snapshot reload passes, combined real CLI export passes, and fmt plus strict
workspace/all-target Clippy pass. Owned native 3440x1440 editor starts two real
1280x720 Classic clients; second peer has 40 ms each-way delay/5 ms jitter and
completes its normal-input walk/turn/strafe/jump controller. Both receive combat
and targeting states. Explicit Stop cleans children/tickets; source bytes and
normalized saved zone agree. RX 7900 XTX/RADV device 29772 Vulkan/KHRONOS logs
have zero GPU diagnostics. Dialog screenshot inspected. Initial harness expected
an info log hidden at default verbosity; its timeout closed the owned editor and
independently verified owner-exit cleanup. Fixed harness uses real server admissions;
the complete rerun passes. No OS-driven character/camera movement was needed.
Evidence: build/population-network-{snapshot-tests,cli}.log;
build/population-editor-playtest-{regressions,final-checks}.log;
build/population-editor-playtest-native-v2/{qualification.json,dialog.png,package/runs/};
v1/owner-exit-check.json. Reusable tool: tools/qualify_editor_population_playtest.py.
This remains passive combat targets/respawns, not pursuit, quest publication,
model-catalog resolution, Windows execution or capacity qualification.

P3-07 / P5-17 managed multi-client population launcher, 13 November 2026:
tools/network_playtest.py now accepts --population-config with optional explicit
--combat-catalog and client-only --creature-asset. First validate the scenario's
static-world identity, then preflight the complete checked population/combat
configuration before creating any owned server, relay or client. Existing local
player positions, per-peer impairment, owner EOF and stop cleanup remain in use.
Fourteen launcher tests pass, including failed population preflight, forwarding
and cleanup. An actual managed Linux Vulkan session admits two native clients to
five passive actors; one peer adds 40 ms each-way delay and 5 ms jitter. Server
reports two test admissions, two combat and targeting states, no refused inputs
or movement recoveries; 25-second duration stop removes tickets and all owned
children without cleanup errors. RX 7900 XTX/RADV Vulkan validation logs are clean.
Evidence: build/population-managed-launcher-tests.log;
build/population-managed-v1/{qualification.json,launcher.log,session/}.
This is launcher support; editor snapshot/start wiring follows. No movement,
combat exercise, capacity or Windows execution claim in this check.

P4-03 / P3-07 population navigation at authored world edges, 13 November 2026:
Route-free area baking now distinguishes absent clipped surfaces and a successful
bake with no walkable polygons from invalid input/backend failures. Only the first
two cases omit a tile; an entirely unwalkable area still refuses. Existing patrol
baking keeps its nonempty-tile requirement. Maximum coverage remains nine tiles.
The regression fixture uses an exported world's corner: four ground tiles and the
real high collision-envelope corner remain; four empty neighbours are omitted.
Checked placement admits five reachable ground actors, preserves source state,
and an out-of-world bake leaves no output. The height patch alone is not the map
boundary: editor exports retain their existing surrounding ground apron.
Eleven ordinary baker tests pass; actual valley tiles remain byte-identical.
Actual edge-package export/reload and real server/headless client with two encrypted
peers pass. Strict workspace/all-target Clippy and fmt pass. Evidence:
build/population-{small-area-tests,small-area-valley,edge-world-export,edge-cli,
edge-connected,edge-clippy}.log; build/population-edge-package-v1.
Also completed native client follow-through for the preceding editor-dialog
package: five visible rigs/animation players, five idle transitions, no dropped
cues or GPU diagnostics, screenshot inspected at 1600x1000 on the RX 7900 XTX
Vulkan device. Evidence: build/population-dialog-playable-v1. No new movement,
pursuit, quest, Windows execution or population-capacity claim.

P3-07 / P5-17 native passive population export controls, 13 November 2026:
File and document menus now offer Export passive population, with explicit
profile, navigation executable and spacing alongside output identity/revision.
The existing asynchronous export worker runs the checked package publisher;
keyboard traversal includes all six fields and invalid spacing/missing profile
refuse before starting work. No source save or server launch is implicit.
Acceptance: 232 editor tests pass (eight optional skipped), all five export-dialog
tests and strict workspace/all-target Clippy/fmt pass. Owned native Linux editor
at 3440x1440 successfully refuses invalid spacing then exports a five-actor package;
source bytes and saved-zone semantics are preserved. Screenshots inspected.
RX 7900 XTX (RADV NAVI31), device 29772, Vulkan with KHRONOS validation: zero
GPU diagnostics. The user's pre-existing review editor is untouched.
Evidence: build/population-dialog-{tests,regressions,final-checks}.log;
build/population-dialog-native-v1/{qualification.json,state.json,dialog.png,
finished.png,editor.log,package/}. Reusable native qualifier:
tools/qualify_editor_population_export.py. Existing passive-only scope and
bounded navigation coverage remain; no Windows native qualification.

P3-07 / P5-17 checked passive population package export, 13 November 2026:
The editor headless export now accepts --population with an explicit creature
profile. It exports the static world, retains the complete spawn-zone document,
runs the external route-free navigation baker, and validates actual placement
through the same startup loader used by server/client before publishing a new
package. Exactly one enabled passive group is supported (runtime cap 16);
quest contacts/areas, particle/test-player presets, model IDs and aggression
refuse explicitly. Failed baking/placement leaves no partial destination;
existing exports and source documents are preserved. No runtime Recast dependency.
Prerequisites: checked population admission and route-free authored baking.
Three exporter tests pass, including actual nine-tile baking/reload and spacing
failure. Actual editor CLI export then admits two encrypted Classic peers through
the real server with matching real headless client configuration. Strict workspace
Clippy and fmt pass. Evidence: build/population-export-{tests,cli,connected,clippy}.log;
build/passive-editor-package-v1. This slice is CLI/package plumbing; interactive
export controls follow. No new rendering, multiplayer pursuit or quest claim.

P4-03 / P3-07 route-free authored navigation bake, 13 November 2026:
Add bake-authored-area SOURCE OUTPUT CENTRE_X CENTRE_Z for static population
navigation without a fabricated patrol. The existing bounded nine-tile collision
bake/publication/verification pipeline is shared; route manifests may already be
empty under schema 1. Existing authored patrol baking still emits its checked route.
Actual valley test produces nine byte-identical collision-derived tiles to the
existing patrol bake, no routes, and the same five accepted spawn points. Existing
output refuses without mutation and invalid centres leave no output. The normal
patrol CLI also rebakes/verifies successfully; nine ordinary baker tests pass.
Fmt and strict workspace/all-target Clippy pass. Evidence:
build/population-area-{bake-test,bake-regressions,bake-clippy,legacy-route}.log.
This is an offline prerequisite for complete population package export, not a new
runtime navigation format, larger coverage or editor export completion.

P3-07 passive population creature presentation, 13 November 2026:
The client now permits its existing explicit --creature-asset override with a
checked single-type passive population. The normal development launcher forwards
art only to clients. Reuse standard Bevy scene/skin/animation/selection-ring code;
no new renderer, actor collision or authoritative model policy. Saved group model
IDs still refuse until catalog resolution is implemented; this override does not
silently satisfy such references. Existing qualified wolf GLB contract is unchanged.
An actual local server/native Classic client admits the checked five-actor group;
five independent rigs and animation players attach, all enter idle, and maximum
visuals is five with zero dropped cues. Screenshot inspected at 1600x1000. Linux
RX 7900 XTX (RADV NAVI31), device 29772, Mesa 26.2.6, Vulkan/KHRONOS validation:
zero GPU diagnostics. No OS movement automation; owned processes/tickets clean up.
This is initial passive presentation evidence, not native damage/death animation,
model catalogs, pursuit, Windows or a performance/capacity qualification.
Three configuration tests, all 55 launcher/bundle tests (including actual headless
preflight), binary builds, fmt and strict workspace/all-target Clippy pass.
Evidence: build/population-native-wolves-v1/{qualification.json,world.json,scene.png,
client.log,server.log}; build/population-visual-{build,config-tests,launcher-tests,
clippy}.log. Reusable qualifier: tools/qualify_population_visual.py.

P3-07 / P5-17 native spawn controls qualification, 13 November 2026:
After renewed user authorization for mouse/display use, an isolated owned editor
session passes boundary vertex movement, midpoint insertion/removal, whole-boundary
return and exact three-step undo, plus loaded-creature assignment/undo. Existing
count/delay/u64 seed/enabled controls, copy/delete/undo, Add, volume preview, offline
play preview hiding and explicit save also pass. Original source bytes stay exact;
only the test save path is written. The existing review editor is not modified.
Linux X11 3440x1440, AMD Radeon RX 7900 XTX (RADV NAVI31), Vulkan, device 29772,
KHRONOS validation enabled: zero GPU validation diagnostics. Captured layout shows
all controls and loaded aggressive-definition feedback; inspected the screenshot.
The two pre-existing missing default asset watcher warnings remain unrelated.
Evidence: build/population-editor-native-extended-v1/{qualification.json,state.json,
editor.log,boundary-and-creature-binding.png,spawn-attributes.png,spawn-volume.png};
owned process exits and input releases. Native evidence is this Linux device/layout,
not Windows, other layouts or live population in editor Play/export. Prior 229
headless editor checks and strict workspace Clippy remain passing. Extended native
qualifier is tools/qualify_editor_spawn_groups.py --extended.

P3-07 real connected population combat and independent respawns, 13 November 2026:
Extend the actual server executable qualification with a checked five-actor group
near the saved player spawn and an explicitly saved 3-second respawn policy. Two
real encrypted Classic peers each cast five normal 20-damage abilities against a
different 100-health actor. Both observe all ten damage events, staggered deaths,
independent respawn clocks, unchanged health/identities for the other three actors,
exact home positions, one fresh incarnation per death, cleared selections and
rejected retired-ID selection. First actor respawns while the second remains dead.
No teleport, actor health override, traversal or rendered input is used. This proves
connected basic ability combat for passive stationary populations, not multi-NPC
pursuit, physical melee, quest credit, model rendering or MMO capacity. Exact all-rate
lifecycle arithmetic remains covered by the separate authored World test.
The actual startup regression and strict workspace/all-target Clippy/fmt pass.
Evidence: build/population-connected-{combat,startup,clippy}.log. Initial test assumed
an expired cooldown stayed in the snapshot; corrected observation uses the current
tick when the cooldown entry has expired. Runtime behavior was unchanged. All owned
processes/tickets clean up. Mouse/display now permitted but unnecessary for this test.

User steering, 13 November 2026: continue active MMO/editor implementation and
local commits. Mouse/display use is now permitted as needed; earlier headless-only
entries retain their historical evidence limits. Navigation-driven quest-test
travel is requested as a future improvement; concrete scope/prerequisites and
acceptance checks are recorded at the top of ROADMAP.md and CODEX_TASKS.md.

P3-07 / P5-17 editor creature assignment and population inspection, 13 November 2026:
Loaded gameplay context now retains its validated creature definition. Spawn-zone
Attributes offers Use loaded creature, assigning only that logical reference via
normal command/history and committing pending inline fields first. Loaded content
never changes source files automatically. Missing selection/context and same-reference controls
remain inert; undo restores the prior reference and other group fields are retained.
Inspection uses the actual runtime binding validator for unknown/mismatched IDs,
aggressive definitions, unresolved model references, disabled groups and the current
16-actor ceiling. A resolved passive definition still explicitly needs placement
checks. Cache by document/revision/selection/gameplay generation so full zone
validation is not repeated every UI frame. Gameplay context changes refresh feedback
without editing the zone. Editor Play/export remains explicitly unconnected.
228 full editor tests pass with seven optional tests skipped; the added actual
headless panel/pending-edit/context-refresh test also passes (229 total). Strict
workspace/all-target Clippy, fmt and diff checks pass. Evidence:
build/population-editor-binding-{tests,panel,clippy}.log. No mouse/display used;
native layout/input/GPU checks remain pending under the user's restriction.

P3-07 development launcher population integration, 13 November 2026:
tools/play.py now accepts --population-config with an authored world, implies
Classic combat, and forwards the exact resolved configuration to server and every
client. It does not imply a patrol or resource profile. Reject singleton gameplay
manifest conflicts and patrol/model overrides. Run the actual client configuration
preflight before creating game processes; invalid placement/configuration refuses
without starting a server or window. Existing process/ticket cleanup is retained.
Five population launcher tests and 49 gameplay-bundle regressions pass, including
one actual built-client headless preflight that stops before the first game process.
Other launcher tests use process doubles only for argument/cleanup assertions;
actual encrypted peer evidence remains in the preceding real-binary qualification.
Fmt, strict workspace/all-target Clippy and diff checks pass. Evidence:
build/population-launcher-{tests,clippy}.log. No mouse/display or native UI run.
Editor export/Play population integration and model/AI support remain pending.

P3-07 real server/client passive population startup, 13 November 2026:
Both binaries now accept --population-config FILE with authored world, prediction,
Classic controls and combat. Server consumes checked actors and the group's respawn
policy before combat/network admission. Client computes the same population/combat
identity and includes count/delay in its renderer-free --configuration-report.
Shared guards reject duplicate configuration, missing prerequisites and conflicting
singleton patrol, pursuit, credit, loot or creature-model presentation options.
The real server executable and actual client configuration report agree exactly;
two encrypted Classic peers admit, receive all five healthy actors and select
independent targets. Test peers retain the required Classic prediction command
channel; no movement, rendered presentation or connected combat is claimed by this
startup test. The existing World test separately qualifies deaths/respawns at all
rates. Eight ordinary encrypted combat regressions and 58 launcher/profile Python
tests pass; five adapter/config tests, binary builds, fmt and strict workspace/
all-target Clippy pass. Evidence: build/population-launch-{build,network,regressions,
tool-tests,tests,clippy}.log. Local loopback tests required sandbox socket escalation.
No mouse/display. Owned server/test peers/tickets are cleaned up; review editor
untouched. tools/play.py convenience wiring and editor export remain pending.

P3-07 bounded population startup configuration, 13 November 2026:
A shared schema-1 loader resolves a saved zone/group, passive creature definition
and navigation directory beneath the configuration directory. Bound configuration
to 4096 bytes and paths to 256 bytes; reject unknown fields, unsupported schemas,
escaping paths, procedural worlds and unresolved group/behavior/model settings.
Preparation completes before simulation/network admission. Loaded state provides
matching population identity, count and respawn timing for server/client setup.
The authored World test now loads all inputs through this actual file path and
proves exact identities, five full-health kills and fresh-ID 30-second respawns at
20/30/60 Hz. Malformed config/group/spacing/profile cases refuse; four ordinary
adapter/loader tests pass. Fmt and strict workspace/all-target Clippy pass.
Evidence: build/population-config-{tests,authority,clippy}.log. CLI consumption is
the next slice; this loader alone does not claim launcher or editor Play integration.
No mouse/display, native rendering or native Windows execution.

P3-07 saved editor population admission adapter, 13 November 2026:
A shared startup adapter now derives placement requests and passive lifecycle
bindings directly from validated zone groups. The read-only spawns-zone CLI uses
that same request conversion. Admission requires a known enabled group, matching
creature definition and at most 16 targets; explicit model references refuse until
model catalog integration exists. Placement-only inspection still accepts those
model-bearing drafts. Other zone geometry is not asserted to match an exported
world, and selecting one group does not implicitly activate other groups.
The actual World qualification now serializes/reloads a schema-14 draft and passes
its saved bounds/count/seed/creature/30-second respawn through the adapter, proving
five deaths and fresh-ID respawns at 20/30/60 Hz. Adapter rejection tests and the
actual CLI source-preservation regression pass. Strict workspace/all-target Clippy
and fmt pass. Evidence: build/saved-population-{tests,authority,cli,clippy}.log.
The network crate depends only on the engine-independent zone data crate for this
startup validation; no editor UI or Recast bake dependency enters the server.
No mouse/display used. Normal launcher and editor export remain pending/gated.

P3-07 passive creature definition and population lifecycle binding, 13 November 2026:
Separate validated creature behavior from its patrol route while retaining legacy
exact-byte patrol identities. Canonical definition identity covers logical ID,
speed/wait, deflection and every pursuit field; route/reformatting do not change it.
A resolved passive population binding requires an exact creature ID and the saved
1..86400-second respawn range. Reject aggressive definitions until multi-creature
pursuit exists. World admits the checked pool atomically, includes definition and
lifecycle in its identity, resolves definitions only for current live incarnations,
and rejects conflicting combat respawn settings before mutation. No new file schema.
The authored valley test proves five full-health deaths and exact 30-second fresh-ID
respawns with retained definitions at 20/30/60 Hz. Fifteen creature tests and all 203
combat tests pass, including actual encrypted loopback regressions; sandbox socket
failures were rerun with local UDP permitted. Fmt and strict workspace/all-target
Clippy pass. Evidence: build/creature-definition-{tests,authority,combat-qualified,
clippy}.log. No mouse/display or native rendering qualification. This is typed
runtime admission, not yet saved group loading, model binding, rewards, pursuit or
normal editor export. Next: connect saved authoring inputs to this admission path.

P3-07 authored respawn deadline range, 13 November 2026:
Combat configuration now accepts the editor's full 24-hour respawn ceiling; retain
100 ms legacy minimum and the existing 5 s development default. This is an explicit
Theia authoring limit, not a Classic formula. Health/death wire messages validate
respawn deadlines separately up to that ceiling at supported 60 Hz. Ability cast,
GCD, cooldown and queue deadline limits stay unchanged, as do frame tags/layouts
and bounded bytes. Existing short-delay configuration identities remain unchanged;
long-delay identities include their exact delay and older config loaders refuse them.
Eleven actual authority tests, 13 wire tests and all eight ordinary encrypted combat
regressions pass (one optional population test skipped). Test 1 s / 61 s / 24 h
exact deadlines at 20/30/60 Hz after normal full-health damage, reject excessive/
past/corrupted deadlines and retain short ability limits. A real encrypted client
receives a 24-hour deadline after five normal 20-damage casts against 100 health
and observes no early respawn. This is deadline arithmetic/transport evidence,
not a full-day soak or saved group-setting adoption. Fmt and strict workspace/
all-target Clippy pass. Evidence: build/population-respawn-{tests,network,
renet-regressions,clippy}.log. No mouse/display; localhost tests use socket escalation.
Next: bind creature definitions and saved group lifecycle settings; export stays gated.

P3-07 / P1-07 prepared population over secure transport, 13 November 2026:
Two actual encrypted Renet peers receive all five checked valley targets and their
100-health states, with coordinates agreeing within 0.1 mm. Independent selection
and clearing, retained selection across normal world ticks, disconnect and a fresh
third session pass under 15 ms delay, 10 ms jitter, every-tenth packet loss and
every-seventeenth duplication. Fresh session has a new player identity, no selected
target and the same five population identities. Maximum connected players is two;
no event backpressure disconnect or relay overflow. Owned relays/server/tickets end.
The first test incorrectly expected unchanged targeting timestamps to advance;
static targeting intentionally suppresses timestamp-only updates. Observe ordinary
world snapshot ticks instead; runtime behavior is unchanged. This is connected
target/health/selection qualification at 30 Hz, not connected multi-creature combat,
Classic movement, rendering, model binding, MMO capacity or native Windows.
The preceding actual World test separately proves Classic death/respawn at all
three rates. Normal source/configuration/export integration remains pending.
Evidence: build/population-network-{tests,clippy}.log; opt-in test
`checked_authored_population_replicates_to_two_encrypted_peers_with_independent_selection`
in crates/network/tests/combat_renet.rs. Fmt and strict workspace/all-target Clippy
pass. Local UDP sockets require sandbox escalation; no mouse/display was used.

P3-07 / P4-03 bounded authoritative population admission, 13 November 2026:
World now atomically consumes one complete prepared spawn pool before player or
combat admission. Validate source identity, empty population/target state, current
16-target protocol ceiling, checked body positions and fresh identity capacity
before publishing any target or static patch. Retain prepared static collision and
home demand across deaths; actors add no collision bodies. Placement identity binds
request, source/navigation and exact checked points. Existing combat applies health
and a shared respawn policy afterward; saved group/creature/model binding is not
connected yet and normal editor world export still refuses population drafts.
Actual valley World/Avian tests at 20/30/60 Hz enable Classic prediction and admit
five collision-validated player restores. Five checked targets each take five
unaltered 20-damage development casts from full 100 health, die, clear selections
and respawn exactly 30 simulation seconds later with fresh IDs at the same checked
positions. Reject stale IDs, duplicate admission, foreign source and a checked
17-point pool; failed admission preserves identity and the next actor ID.
This is headless authority evidence, not five network clients, production wolf AI,
model/reward binding, group-specific lifecycle settings or native presentation.
Ten existing combat and 13 creature-authority regressions, nine baker tests, fmt
and strict workspace/all-target Clippy pass. Evidence:
build/population-admission-{authority,combat-tests,creature-tests,baker-tests,clippy}.log.
No mouse/display use. Next: actual secure replication/selection of the prepared
population, then complete creature/profile and editor export binding.

P3-07 / P4-03 shared spawn preparation, 13 November 2026:
Move authored standing/route-clearance and bounded spawn checking from the baker
binary into the shared network navigation library. The CLI uses that same path.
A private, non-deserializable Prepared value exposes complete checked feet and
source/navigation/request identity; incomplete diagnostics cannot become Prepared.
File loading and navigation queries remain loader/worker operations, never fixed
simulation work. This is a runtime-admission prerequisite, not live population.
Nine baker tests, two navigation unit tests, actual valley CLI/direct-preparation
checks and authored route verification pass. Pre/post-move valley reports match
exactly (five points, 299 access samples); route verification retains 231 samples.
Incomplete capacity refuses promotion; fmt and strict workspace/all-target Clippy
pass. Evidence: build/spawn-preparation-{tests,network-tests,cli,route,clippy}.log.
No renderer, mouse/display, Windows, connected population or respawn claim. Next:
atomic bounded admission to the actual World, then population lifecycle/profile
binding. Saved-group export refusal remains in place.

P5-17 / P3-07 / P4-03 saved spawn-zone placement checks, 13 November 2026:
`theia-nav-bake spawns-zone WORLD NAVIGATION ZONE_JSON GROUP_ID SPACING X Y Z`
reads a validated saved editor group directly. Preserve its custom polygon, exact
seed and alive count; require an enabled known group and explicit spacing/access
anchor. Output includes the group metadata and canonical draft digest alongside
the checked world/navigation identities. It uses the existing bounded support,
standing-clearance, containment, spacing and access-route checks unchanged.
Nine ordinary baker tests and the actual valley CLI integration test pass, plus
fmt and strict workspace/all-target Clippy. The saved-group and explicit-request
paths return the same five points / 299 access samples; repeatability, disabled/
missing groups, wrong heights, invalid access, insufficient capacity and preserved
source/package files pass. Evidence: build/spawn-zone-check-{tests,cli,clippy}.log.
This is read-only placement checking against the supplied world, not proof that
all draft geometry matches that world, resolved creature/model binding, runtime
population or respawn qualification. No mouse/display use or rendering change.
World export still refuses population drafts. Next: reusable checked preparation
for authoritative population admission, retaining the current 16-target runtime
budget until protocol/client capacity is deliberately extended.

P5-17 / P3-07 spawn-boundary reshaping, 13 November 2026:
Autonomous local work resumed under the user's no-mouse/no-display instruction.
Attributes now cycles through numbered polygon vertices, edits exact global X/Z,
splits the selected edge (including the closing edge), removes vertices down to
three, and returns to whole-boundary translation. Pending fields commit before
boundary actions. Shared structured move/insert/remove commands retain validation,
atomic history and explicit Save; invalid geometry, indices and budget overflow
preserve the prior document. Far-origin precision and metadata remain intact.
Prerequisites: schema-14 validated polygon volumes and existing inline/history UI.
Acceptance: 75 zone tests and 226 editor tests pass (seven optional skips), plus
fmt and denied-warning workspace/all-target Clippy. The existing UDP regression
requires sandbox escalation for localhost sockets; it passes there. Build tools
use tools/edit_zone.py's staged native SDK environment. Evidence:
build/spawn-boundary-{zone-tests,editor-qualified,clippy-final,focus-tests}.log.
No display/mouse use or new GPU/Windows qualification; native boundary-control
layout/input remains pending. The open review editor and saved user files are
untouched. World export still refuses population drafts. Next: consume saved
spawn zones in checked placement validation, then authoritative population/respawn
integration. These authoring edits do not create live NPCs. All work stays local.

P5-17 / P3-07 spawn-zone editor drafts, 12 November 2026:
Add → NPC spawn zone at spawn creates a bounded rectangular population draft.
Explorer has an NPC spawn zones filter; select a draft to see its custom polygon
prism and permanent inline creature/model IDs, exact u64 seed, enabled checkbox,
centre X/Z, feet height limits, alive count and respawn seconds. Existing rename,
copy, delete, undo and explicit Save apply. Source files stay unchanged until Save.
Preview shares one mesh/material across a bounded 192-edge pool, uses local
coordinates after f64 origin subtraction, has no collision and hides in playtest.
Unsupported gizmo/ground operations are disabled. Imported concave polygons remain
intact; per-vertex boundary editing is next. These drafts do not spawn NPCs and
world export still explicitly refuses them pending runtime population binding.
Acceptance: 223 ordinary editor tests pass (seven optional skips); fmt, strict
workspace/all-target Clippy and build pass. Native creation/filtering, concave
preview, numeric/seed edits, enabled toggle, copy/delete/undo, playtest hiding and
explicit Save pass on RX 7900 XTX / RADV NAVI31 / Vulkan with zero GPU diagnostics.
Captures visually inspected; source preserved. Windows remains unqualified.
Evidence: build/spawn-group-editor-{tests-final,clippy,build}.log and
build/editor-spawn-groups-native-v1/qualification.json; reproduce with
tools/qualify_editor_spawn_groups.py.

P5-17 / P3-07 / P4-03 bounded spawn-candidate validation, 12 November 2026:
A read-only `theia-nav-bake spawns-authored WORLD NAVIGATION REQUEST_JSON` command
now samples seeded points from detailed navigation triangles within a custom
polygon/height volume. Canonical tile order, bounded draws and area weighting are
explicit. Require the exact world/navigation identity and development capsule,
then check grounded standing clearance, final containment, spacing and an access
route with the existing strict 0.2 m sampled navigation/collision checks. Caps are
64 requested points, 4,096 proposals, 256 access queries and 8,192 clearance
samples. Insufficient results are reported and return failure; never force points
or infer a roaming boundary. Preparation remains outside the fixed simulation.
Two focused network unit tests and an opt-in actual CLI test pass; fmt, strict
workspace/all-target Clippy and baker build pass. The saved valley patrol world/nav
pair yields five points in the concave western grove and 299 access samples.
Repeated output is exact; wrong height, invalid access, foreign navigation and
insufficient candidate count refuse, with source files preserved. No rendering
change, actor population, respawn timing, model binding or Windows claim.
Evidence: build/spawn-candidates-{tests,clippy,build}.log and
build/spawn-candidates-valley-v1/{result.json,cli-test.log}; example request is
content/navigation/starter-valley-spawn-candidates.json. This request is a checker
input, not a shipped spawn-group manifest. Schema-14 zone population drafts still
refuse world export. Next: editor authoring/preview, then validated runtime binding.

P5-17 / P5-18 NPC quest inspection, 12 November 2026:
Selecting a bound NPC now shows expandable quest offers/turn-ins in Attributes,
including description, prerequisite quest names, ordered stages/completion rules,
objectives, XP and configured fixed item rewards. Resolve existing stable NPC IDs
against a validated gameplay catalogue; no duplicate NPC quest list or database
editing is introduced. Missing templates, unbound and unmatched NPCs are explicit.
File → Load gameplay and the inspector use the existing file browser; reload is
prefilled, invalid files retain current data and zone/history/files remain intact.
Interactive --gameplay-template now loads this session context and supplies the
world/network export default. It is not persisted by zone Save; load it again on
another launch, or pass the CLI option. This is read-only quest inspection, not
full quest creation or multiple runtime NPC contacts.
Prerequisites: existing quest catalogue/reward validation and NPC binding/export.
Acceptance: all 220 ordinary editor tests pass (seven optional skips), fmt and
strict workspace/all-target Clippy pass. Native actual selection, three quest
expand/collapse flows, manifest reload, browser cancel and unbound NPC clearing
pass on RX 7900 XTX / RADV NAVI31 / Vulkan, zero GPU diagnostics. Captures were
visually inspected; drawn chevrons reuse the existing section style. Source zone
and gameplay bytes remain unchanged. No Windows or new connected gameplay claim.
Evidence: build/quest-inspector-{tests-final,clippy,build}.log and
build/editor-quests-native-v2/{qualification.json,npc-quests.png,quest-details.png,
gameplay-file-browser.png,unbound-npc.png}; reproduce with tools/qualify_editor_quests.py.
Continue custom-bound NPC spawn-group implementation after this user-reported UI gap.

P5-17 / P3-07 spawn-group data foundation, 12 November 2026:
Schema 14 adds bounded custom-polygon population drafts with creature/model IDs,
alive count, respawn delay and seed. Pure f64 polygon validation accepts concave
bounds and both windings, rejects crossings/touches/degenerate edges, and preserves
far-origin precision. Shared commands support atomic history, translation, copy and
rename. World export explicitly refuses population drafts until runtime binding
exists. No editor controls, candidate placement or live population are claimed.
Prerequisites are existing zone history and checked coordinates; the next slices
need supported navigation/collision candidates and multi-creature authority.
Two polygon tests and 73 zone tests pass; strict workspace/all-target Clippy passes.
Evidence: build/spawn-volume-tests.log, spawn-group-zone-tests.log and
spawn-foundation-clippy.log. No rendering change. NPC quest inspection is now the
immediate UI priority after the user's missing-quest-information report.

P5-17 / P3-07 / P4-03, 12 November 2026: a single authored patrol now binds
the exported creature profile without changing creature IDs or combat values. Retain
explicit offline baking, source/hash checks and authoritative collision. The actual
export passes a 1,200-step loop; this is separate from prior connected quest evidence.
Next requested scope is custom-bound NPC spawn groups and a bounded multi-creature
runtime, with server-owned placement/respawn and separate spawn/roam limits. It is
not yet implemented. See ../DECISIONS.md and ../STATUS.md.

P5-17 / P3-07 / P4-03, 12 November 2026: schema-13 patrol guides are explicit
navigation requests, not runtime authority. Reuse transactional path editing and the
existing offline Recast/Landmass/collision pipeline; previews never become collision
or shipped world ribbons. Keep failed support checks strict. Automatic creature
binding/baking remain next; see ../STATUS.md for native authoring and offline evidence.

P5-17 / P3-09, 12 November 2026: the dressed authored valley now qualifies
normal introduction, three-kill and reach-area quest completion plus durable
restart/rejoin. Keep one-guide/one-respawning-creature limits explicit. Normal
Classic input, authoritative area/kill credit and existing session expiry remain;
the owned long test opts into the already adopted session-lifetime policy. Next:
patrol-route authoring before general multiple-contact/quest content. See ../STATUS.md.

P5-17 / P3-01 / P3-09, 12 November 2026: authored account play now uses the
existing sealed gameplay bundle with explicit source-matched navigation and its
bound guide. Normal authoritative dialogue/quest/XP/persistence paths complete the
valley introduction and restore it after database restart. No new protocol, quest
engine, reward formula or offline authority is introduced. Multiple contacts and
valley kill/area completion remain separate; see ../STATUS.md for native evidence.

P5-17 / P1-06 test-player direction, 12 November 2026: editor test pawns
configure enabled independent clients, checked authoritative spawns, optional
bounded normal-input controllers and per-connection network impairment. Retain
one local authoritative server, encrypted development tickets, shared Classic
controls and bounded queues. Initial cap is two actual clients, separate native
windows; F5 remains offline. CLI launch/controller checks are implemented; zone
schema 12 records setup, and editor placement/properties plus managed Start/Stop
are implemented. Embedded camera views remain pending. These are developer scenarios, not player/NPC collision, production AI,
account-backed admission or MMO capacity evidence. See ../STATUS.md and
../RENET_QUALIFICATION.md for exact implemented scope and devices.

P3-07 / P4-03, 12 November 2026: actual dressed-valley collision requires
Recast contour hole joining before the pinned Rust backend triangulator. A bounded,
licensed upstream adaptation preserves obstacle holes and existing runtime limits.
The nine-tile bake and one authoritative patrol now pass; connected wolf/quest
integration remains separate. See [navigation adapter](../../apps/nav-bake/README.md)
and [current evidence](../STATUS.md). No backend replacement or MMO-scale claim.

P5-17 gradient point and particle-delete investigation, 11 November 2026:
a deliberate gradient-point click can open its nested color picker, while drag
and post-drag clicks do not; a new press clears a stale drag marker. Headless
tests also cover deleting an unassigned particle through the command, key,
explorer and properties menus. A user-reported native deletion failure remains
unreproduced, and native gradient retesting remains open. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P5-17 menu/divider ownership, 11 November 2026: both native menus and
Sprinkles popovers own pointer gestures above dock dividers, and top-bar menus
render above the divider. Focused headless menu and divider tests pass; native
visual retesting remains pending. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P5-17 popup/divider input repair, 11 November 2026: floating Sprinkles
popups take precedence over dock divider gestures, preventing gradient-point
drags from resizing either panel split. Five dock tests, formatting and strict
workspace Clippy pass. Native interaction retesting remains pending. See
[integration](../editor/SPRINKLES_INTEGRATION.md).

P5-17 live gradient editing, 11 November 2026: original Sprinkles gradient
change events update the live effect before final commit; unchanged follow-up
events do not restart it again. Sixty-three particle-editor tests, formatting
and strict workspace Clippy pass. Native drag behavior needs retesting. See
[integration](../editor/SPRINKLES_INTEGRATION.md).

P5-17 curve drag guard, 11 November 2026: Sprinkles curve-point dragging
refuses invalid neighbor or value ranges instead of panicking when points overlap
at an endpoint. A focused headless regression covers overlapping and reversed
ranges; native curve interaction remains to be retested. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P5-17 gradient point deletion repair, 11 November 2026: committing a
Sprinkles gradient replaces its full live value so removed points stay removed;
endpoint drags and stale delete indices are guarded. Focused tests exercise
actual effect binding and menu-driven row removal. All 61 particle-editor
tests, formatting and strict workspace Clippy pass. First-open latency and
native interactive retesting remain open. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P5-17 inline popup input repair, 11 November 2026: opening presses no longer
immediately dismiss Sprinkles popups, and floating popup gestures block world
selection through release. A second color-swatch lifetime race is guarded.
Fifty-seven particle-editor and 143 zone-editor tests and strict workspace
Clippy pass; user interaction retesting is underway.
See [integration](../editor/SPRINKLES_INTEGRATION.md).

P5-17 inline popup repair, 11 November 2026: embedded Sprinkles popovers
are no longer hidden behind the workspace gate and receive global stacking;
a gradient color-picker removal race is guarded. Headless regression tests and
strict workspace Clippy pass. Native interaction retesting is in progress.
See [integration](../editor/SPRINKLES_INTEGRATION.md).

P2-13 particle texture-reference foundation, 11 November 2026: the VFX helper
checks original Sprinkles standard-material references against cataloged
role-specific texture names, rejects editor/local paths and unused descriptors,
and rebases cloned effects to the package asset root. Both VFX tests pass;
this does not verify file bytes or admit, export or play particle packages.
See [integration](../editor/SPRINKLES_INTEGRATION.md).

P5-17 selected particle auto-open, 11 November 2026: selecting a local
particle opens its original Sprinkles project into the shared inspector after
pending field edits and project operations settle. Unsaved projects block the
switch; local files are checked for presence and size. Focused headless tests
cover dirty and focused-field guards, retry suppression and non-UTF-8 paths.
All 53 particle-editor and 143 zone-editor tests, formatting and strict
workspace/all-target Clippy pass. No display or mouse was used; native interaction and GPU qualification remain
pending, as do world export and client playback. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P5-17 shared inline particle inspector, 11 November 2026: a selected
reference whose local effect is already open moves the original Sprinkles
inspector into the zone dock, starts its preview, supports emitter stepping and
explicit Save. Fifty-two particle-editor and 142 zone-editor tests pass, plus
focused tests after the final scheduling guard; fmt and strict workspace/all-
target Clippy pass. No display or mouse was used; native layout, popups and GPU
behavior remain unqualified. Automatic opening and client playback remain open.
See [integration](../editor/SPRINKLES_INTEGRATION.md).

P5-17 original particle binding test, 11 November 2026: a headless test
confirms that an original Sprinkles field binding updates its live asset, dirty
state and respawn event while the full workspace is inactive. Fmt and strict
workspace/all-target Clippy pass. Inline layout, focus and save routing remain
unfinished. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P5-17 selected effect identity, 11 November 2026: match the selected zone
particle to the open Sprinkles project by its existing validated local library
path, and report that match in preview status. Seven focused preview tests, fmt
and strict workspace/all-target Clippy pass. Project switching and the inline
inspector remain pending. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P5-17 scoped live particle editing, 11 November 2026: original Sprinkles
inspector edits restart only systems using the edited asset, with per-emitter
seeds; structural edit events rebuild matching zone previews. Forty-nine particle
editor tests and six focused zone-preview tests, fmt and strict workspace/all-
target Clippy pass. No native display or mouse was used; visual qualification and
the actual inline inspector remain pending. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P5-17 reusable Sprinkles inspector schedule, 11 November 2026: the original
inspector and widgets can update independently of the full particle workspace;
inline mode is not yet wired into the zone UI. Forty-seven particle-editor and
139 zone-editor tests pass, plus focused real-checkbox and workspace-transition
tests; fmt and strict workspace/all-target Clippy pass. Native interactive GPU
qualification was interrupted when the user requested no display or mouse. See
[integration](../editor/SPRINKLES_INTEGRATION.md).

P2-13 particle texture loading foundation, 11 November 2026: a client-side
helper requests verified, package-relative PNG variants through Bevy's standard
image loader with explicit sRGB/linear settings. A real-file Bevy test confirms
format and handle reuse; fmt and strict workspace/all-target Clippy pass. World
loading and Sprinkles playback do not yet use this helper. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P2-13 external particle texture drafts, 11 November 2026: export preflight
rewrites PNG references in cloned effect snapshots to bounded hash-derived
package-relative sRGB/linear variants. Eighteen particle-focused editor tests,
fmt and strict workspace/all-target Clippy pass; the snapshot regression was
repeated after its final assertions. Drafts are discarded: client path
resolution, role-aware loading, image decoding and export remain pending. See
[integration](../editor/SPRINKLES_INTEGRATION.md).

P2-13 particle texture descriptors, 11 November 2026: the preliminary
catalog can bind bounded PNG files by hash and sRGB/linear role. Three focused
catalog tests and sixteen package/shared-image regressions pass, with one
private staged-world test ignored; fmt and strict workspace/all-target Clippy
pass. Effect-reference matching, image decoding, role-aware loading and client
playback remain pending. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P2-13 particle mesh preflight, 11 November 2026: reject non-finite mesh
dimensions in local export preflight and preset snapshots. Six focused editor
tests, fmt and strict workspace/all-target Clippy pass. This does not validate
all effect parameters or establish an allocation budget. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P2-13 preset-only particle snapshots, 11 November 2026: draft catalogs now
hash deterministic RON snapshots with editor asset-folder metadata removed.
External textures and custom shaders cannot enter this snapshot; their package
handling remains pending. Five focused editor tests, fmt and strict workspace/
all-target Clippy pass. No particle package is published or played by clients
yet. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P2-13 particle manifest identity, 11 November 2026: schema 4 binds the
particle catalog length and hash into a new world identity. Headless collision
loading recognizes the identity; both client visual verification paths reject
it until particle playback exists. Nineteen package/shared-image/material tests,
fmt and strict workspace/all-target Clippy pass; one private staged-world test
was ignored. No exporter publishes schema 4 yet. See [contract](../world/CONTENT_PACKAGES.md).

P2-13 particle placement allocation estimates, 11 November 2026: export
preflight aggregates checked counts across placed effect instances and reports
invalid arithmetic. Four focused editor tests, fmt and strict workspace/all-
target Clippy pass. Mesh sharing and additional renderer/texture costs mean these
are not a memory budget or capacity claim. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P2-13 particle allocation counts, 11 November 2026: the Sprinkles runtime
exposes checked per-emitter mesh, particle-slot and trail-history counts for
future admission. All 18 particle-runtime tests, fmt and strict workspace/all-
target Clippy pass. A 3440×1440 RX 7900 XTX / RADV / Mesa 26.2.6 Vulkan run
created the local preview's emitters with Khronos validation and zero GPU
diagnostics. Counts are not a complete memory budget or capacity claim. See
[integration](../editor/SPRINKLES_INTEGRATION.md).

P2-13 draft particle catalog, 11 November 2026: export preflight hashes
unique local effects and validates a deterministic in-memory catalog using
checked global-to-local placement conversion. Three focused editor tests, fmt
and strict workspace/all-target Clippy pass. The draft is discarded; world
packaging, textures and client playback remain pending. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P2-13 particle catalog foundation, 11 November 2026: a separate headless
decoder validates bounded local placements and effect descriptors, and checks
effect file lengths and hashes. Two focused tests, fmt and strict workspace/
all-target Clippy pass. This is not yet a world-manifest format or client
feature; asset parsing, texture dependencies, resource budgets, export and
playback remain pending. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P2-13 local particle export preflight, 11 November 2026: before refusing
particle-bearing world exports, inspect bounded local effect files and all five
standard texture slots, reporting missing assets or unsupported custom shaders.
Texture existence alone does not establish portability or image validity. All
134 zone-editor tests, fmt and strict workspace/all-target Clippy pass; the
preflight tests were repeated after improving diagnostics. Packaging and client
playback remain pending. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P2-13 local particle ID preview, 11 November 2026: a selected placement can
load its saved local Effect ID independently of the open project, with reload,
missing-file and malformed-file handling. The short-window action menu stays
within bounds. All 132 zone-editor tests, fmt and strict workspace/all-target
Clippy pass. A 3440×1440 native RX 7900 XTX / RADV / Mesa 26.2.6 Vulkan run
created the saved asset's emitters with a different project open and zero GPU
diagnostics; its captured frame was between bursts. Packaging, client playback,
physical menu activation and Windows qualification remain open. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P2-13 bind local particle effect ID, 11 November 2026: the selected reference
menu explicitly saves the open project to its local effect ID and relays save
results to the zone status bar. 131 zone-editor tests, fmt and strict workspace/
all-target Clippy pass. A fresh-data native RX 7900 XTX / RADV / Mesa 26.2.6
Vulkan run created the intended library file, preserved its bundled source, and
reported zero GPU diagnostics. Library loading, packaging and client playback
remain pending. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P2-13 local particle library save foundation, 11 November 2026: an explicit
save event writes the open project under a validated content ID using the existing
asynchronous atomic save flow. New bindings cannot overwrite another project;
the project can update its own library file. Forty-six particle-editor tests, fmt
and strict workspace/all-target Clippy pass. Inspector wiring, ID resolution,
portable texture packaging and client playback remain pending. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P5-17 first-run particle demo, 11 November 2026: load the bundled explosion
from the configured examples directory rather than the process working directory,
and cache its actual path. Forty-four particle-editor tests, fmt and strict
workspace/all-target Clippy pass. A fresh-data 3440×1440 native RX 7900 XTX /
RADV / Mesa 26.2.6 Vulkan run renders the demo at a zone anchor with Khronos
validation and zero unexpected GPU diagnostics. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P2-13 temporary particle placement preview, 11 November 2026: the inspector
can preview the currently open Sprinkles project at a selected zone anchor,
without linking its effect ID or changing the zone. The preview uses the original
asset and shared one-shot loop logic, follows transforms, and suspends for the
particle workspace and playtest. Forty-three particle-editor and 130 zone-editor
tests, fmt and strict workspace/all-target Clippy pass; final preview regressions
were repeated. Native 3440×1440 RX 7900 XTX / RADV / Mesa 26.2.6 Vulkan
captures visibly render rain and a looping burst with Khronos validation and no
unexpected GPU diagnostics. Persistent ID resolution, packaging, client playback
and MMO budgets remain open. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P2-13 particle viewport anchors, 11 November 2026: unresolved references use
a selectable editor-only badge at their checked local position, update selection
colour and disappear in playtest. 127 zone-editor tests, fmt and strict
workspace/all-target Clippy pass. A 3440×1440 RX 7900 XTX / RADV / Mesa 26.2.6
Vulkan capture with Khronos validation reports zero GPU diagnostics. Native
mouse picking, effect resolution, packaging and client playback remain pending
qualification. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P2-13 particle reference controls, 11 November 2026: Add creates an unresolved
reference at spawn; the left explorer filters/selects it and the inspector edits
its content ID, name and exact transforms inline. Shared duplicate, ground, frame,
delete and undo work. 126 zone-editor tests, fmt and strict workspace/all-target
Clippy pass. Native 3440×1440 RX 7900 XTX / RADV / Mesa 26.2.6 Vulkan capture
with Khronos validation reports zero GPU diagnostics. A viewport anchor, effect
resolution, packaging and client playback remain pending. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P2-13 particle shared authoring commands, 11 November 2026: particle
placements support the existing rename, translate, duplicate and ground
transactions, including checked IDs and undo/redo. Fifty-nine zone tests, fmt
and strict workspace/all-target Clippy pass. Editor controls, packaging and
client rendering remain pending. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P2-13 particle placement data, 11 November 2026: zone schema 8 stores bounded
renderer-independent effect references, checked f64 global anchors and
transactional edits with undo/redo. The existing exporter rejects placements
until packaging is implemented, preventing silent loss. Fifty-eight zone tests,
123 zone-editor tests, fmt and strict workspace/all-target Clippy pass. Editor
placement controls, actual effect packaging and client rendering remain pending.
See [integration](../editor/SPRINKLES_INTEGRATION.md).

P5-17 particle example switching, 11 November 2026: unchanged bundled
examples no longer trigger the discard prompt even though Save still requires a
new path; edited examples remain protected. Forty-three particle-editor tests,
fmt and strict workspace/all-target Clippy pass headlessly. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P5-17 particle New dialog routing, 11 November 2026: Create responds only to
its own dialog and cannot start a form over an existing modal. Forty-two particle
editor tests, fmt and strict workspace/all-target Clippy pass headlessly. See
[integration](../editor/SPRINKLES_INTEGRATION.md).

P5-17 particle project switching, 11 November 2026: Open and New commit a
valid focused field and request confirmation before replacing unsaved work;
cancel and stale-project checks preserve the current asset. An active save blocks
switching, and dialog actions are scoped to their operation. Forty-one particle
editor and 122 zone-editor tests, fmt and strict workspace/all-target Clippy pass.
Offscreen 512×384 confirmation layout and particle runtime checks on RX 7900 XTX /
RADV / Mesa 26.2.6 Vulkan with Khronos validation report zero unexpected GPU
diagnostics. No physical display or mouse; visual assessment and Windows remain
unqualified. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P2-13 particle prism and cuboid arithmetic, 11 November 2026: runtime mesh
admission checks prism geometry and cuboid replication for integer overflow.
Sixteen runtime and 14 loader tests, fmt and strict workspace/all-target Clippy
pass; windowless RX 7900 XTX / RADV / Mesa 26.2.6 Vulkan with Khronos
validation reports zero unexpected GPU diagnostics through rejection and recovery.
Checks are not memory limits or general input validation. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P2-13 particle trail mesh arithmetic, 11 November 2026: tube and ribbon
geometry and replication reject integer overflow before construction. Fifteen
runtime and 14 loader tests, fmt and strict workspace/all-target Clippy pass;
windowless RX 7900 XTX / RADV / Mesa 26.2.6 Vulkan with Khronos validation
reports zero unexpected GPU diagnostics through rejection and recovery. Prism,
cuboid and memory budgets remain open. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P2-13 particle cylinder arithmetic, 11 November 2026: checked side and
optional cap geometry and replicated counts reject overflow before construction.
Fourteen runtime and 14 loader tests, fmt and strict workspace/all-target Clippy
pass; windowless RX 7900 XTX / RADV / Mesa 26.2.6 Vulkan with Khronos
validation reports zero unexpected GPU diagnostics through rejection and recovery.
Other mesh types and memory budgets remain open. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P2-13 particle sphere arithmetic, 11 November 2026: checked Bevy UV-sphere
counts and particle replication reject integer overflow before construction.
Thirteen runtime and 14 loader tests, fmt and strict workspace/all-target Clippy
pass; windowless RX 7900 XTX / RADV / Mesa 26.2.6 Vulkan with Khronos
validation reports zero unexpected GPU diagnostics through rejection and recovery.
Other mesh types and memory budgets remain open. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P2-13 particle quad arithmetic, 11 November 2026: overflowing subdivision,
index-count and replicated-vertex calculations are rejected before mesh creation;
invalid live edits suppress rendering and recover after repair. Twelve runtime and
14 loader tests, fmt and strict workspace/all-target Clippy pass. Windowless RX
7900 XTX / RADV / Mesa 26.2.6 Vulkan with Khronos validation reports zero
unexpected GPU diagnostics. Other mesh types and memory budgets remain open. See
[integration](../editor/SPRINKLES_INTEGRATION.md).

P2-13 particle sphere geometry, 11 November 2026: zero-radius spheres retain
finite normals and zero resolution uses at least three segments and two rings.
Eleven runtime, 14 loader and 36 particle-editor tests, fmt and strict workspace/
all-target Clippy pass. Windowless RX 7900 XTX / RADV / Mesa 26.2.6 Vulkan
with Khronos validation reports zero unexpected GPU diagnostics. Arbitrary mesh
parameters and VFX memory budgets remain open. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P2-13 particle mesh normals, 11 November 2026: flat or very thin cylinders
and degenerate prisms retain finite normals; subdivided-prism index integrity is
regressed. Ten particle-runtime, 14 loader and 36 particle-editor tests, fmt and
strict workspace/all-target Clippy pass. Windowless RX 7900 XTX / RADV / Mesa
26.2.6 Vulkan with Khronos validation reports zero unexpected GPU diagnostics.
Arbitrary mesh-parameter validation and memory budgets remain open. See
[integration](../editor/SPRINKLES_INTEGRATION.md).

P2-13 particle allocation arithmetic, 11 November 2026: checked slot,
trail-history and platform-sized sub-emitter counts reject arithmetic overflow
before allocation or render extraction. Invalid live emitters are suppressed and
recover after repair. Eight runtime, 14 loader, 36 particle-editor and 122 zone
editor tests, fmt and strict workspace/all-target Clippy pass. A windowless RX
7900 XTX / RADV / Mesa 26.2.6 Vulkan run with Khronos validation reports zero
unexpected GPU diagnostics. This is not a memory cap, mesh validation or MMO VFX
budget. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P2-13 / P5-17 runtime material admission, 11 November 2026: unsupported
custom shaders are rejected by the Bevy loader and cannot panic a programmatic
system; live emitters stop rendering and recover after valid material/buffer
updates. Actual loader and multi-emitter regressions, 6 runtime, 14 loader,
36 particle-editor and 122 zone-editor tests, fmt and strict workspace/all-target
Clippy pass. Windowless RX 7900 XTX / RADV NAVI31 / Mesa 26.2.6 Vulkan with
Khronos validation reports no unexpected GPU diagnostics; no display or mouse
was used. Windows, visual parity, zone placement and gameplay VFX remain pending.
See [integration](../editor/SPRINKLES_INTEGRATION.md).

P5-17 particle exit recovery, 11 November 2026: when a project switch and
normal exit happen in the same frame, preserve both committed project snapshots.
A failed outgoing write is retried if storage recovers before exit. Headless
schedule and failure regressions, particle-editor tests, fmt and strict
workspace/all-target Clippy pass. Exit flushing remains bounded; uncommitted text,
forced termination, storage failure and Windows remain unqualified. See
[particle integration](../editor/SPRINKLES_INTEGRATION.md).

P5-17 particle draft recovery, 11 November 2026: separate periodic and
transition snapshots, a bounded exit flush and guarded restore/discard are in
place. Explicit Save still owns project-file writes. 34 particle-editor tests,
122 zone-editor tests, fmt and strict workspace/all-target Clippy pass. Input-free
far-origin llvmpipe Vulkan startup has zero GPU diagnostics. The recovery dialog
has not been visually or interactively qualified on native hardware; Windows is
unverified. Recovery remains best-effort for uncommitted fields, abrupt process
termination and storage failures. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P5-17 particle transition drafts, 11 November 2026: leaving the particle
workspace or switching projects queues the last committed snapshot, including
edits since the periodic capture; headless transition, particle-editor, fmt and
strict workspace/all-target Clippy checks pass. Shutdown and user-facing draft
disposal remain pending; queued work is not durable until its write completes.
See [integration](../editor/SPRINKLES_INTEGRATION.md).

P5-17 periodic particle drafts, 11 November 2026: committed changes in an
active particle workspace are captured to separate draft files every five seconds
using the bounded background writer. Explicit Save still writes the project.
33 particle-editor tests, 122 zone-editor tests, fmt and strict workspace/all-target
Clippy pass; input-free far-origin llvmpipe Vulkan startup has zero GPU diagnostics.
Quick switches, shutdown and visible draft removal remain pending; native dialog
interaction and Windows are not qualified. See [integration](../editor/SPRINKLES_INTEGRATION.md).

P5-17 particle recovery list, 11 November 2026: the Sprinkles project menu
lists separately stored drafts with background loading and guarded restore as a
dirty, pathless project. Storage and restore tests, 30 particle-editor tests,
122 zone-editor tests, fmt and strict workspace/all-target Clippy pass. A far
origin input-free llvmpipe Vulkan startup capture has zero GPU diagnostics; it
does not exercise the recovery dialog. Native interaction remains unqualified.
Automatic snapshots and visible discard remain pending, so crash recovery is not
complete. See [particle integration](../editor/SPRINKLES_INTEGRATION.md).

P5-17 particle Save integrity, 11 November 2026: explicit Save commits a valid
focused field, serializes writes and keeps the project dirty until a successful
replacement; intervening edits, failed writes, migration and existing new-project
targets are protected. Headless save regressions, fmt, strict workspace/all-target
Clippy and the runtime/editor suites pass. An input-free far-origin virtual-X
startup capture on llvmpipe Vulkan reports zero GPU diagnostics; native interaction
and Windows remain unqualified. Separate recoverable drafts remain pending. See
[particle integration](../editor/SPRINKLES_INTEGRATION.md).

P5-17 property action popover, 11 November 2026: a Sprinkles more icon opens
one unclipped native popover over shared selection actions; guide point controls
appear only for guides. Guard document/revision/selection/point, including the
explorer row menu, and commit a focused field before opening. All 122 editor
tests, fmt and strict workspace/all-target Clippy pass. Input-free virtual-X
captures of the far spawn and open popup pass on llvmpipe Vulkan with zero GPU
diagnostics. Actual RX 7900 XTX/native input checks remain pending while the user
reserves mouse and keyboard. See [record](../editor/EDITOR_UI_REFINEMENT.md).

P5-17 inline player spawn, 11 November 2026: explorer selection and Zone → Edit
spawn show permanent exact X/Y/Z fields in the left inspector; shared validation,
undo and explicit Save apply. All 114 editor tests, fmt and strict workspace/
all-target Clippy pass. Isolated virtual-X startup renders on llvmpipe Vulkan pass
at local/far origins with zero GPU diagnostics and no OS input. RX 7900 XTX could
not present to virtual X without DRI3; selected-spawn native/hardware interaction
checks remain pending while the user reserves mouse and keyboard. Action-popup
refinement remains. See [record](../editor/EDITOR_UI_REFINEMENT.md).

P5-17 permanent content names, 11 November 2026: Name joins numeric attributes
in the left inspector. F8/menu Rename focuses it; Enter/blur/Tab use one validated
shared command, Escape restores source and explicit Save commits valid focused
text first. Keep exact f64 values/history. All 113 editor tests plus the added
name-to-numeric Tab check, fmt and strict workspace/all-target Clippy pass;
native local/far naming/numeric/category checks pass on RX 7900 XTX / RADV
NAVI31 / Vulkan, zero GPU diagnostics. Spawn/action-popup refinement remains.
See [record](../editor/EDITOR_UI_REFINEMENT.md).

P5-17 selected-content viewport toolbar, 11 November 2026: shared Move/Rotate/
Scale/Frame/Ground actions use Sprinkles icons beside the left dock. Guard the
whole strip and retain left/middle/right gesture ownership through release,
including when the pointer leaves it. All 112 editor tests, fmt and strict
workspace/all-target Clippy pass; native local/far tool and camera/source/history
isolation checks pass on RX 7900 XTX / RADV NAVI31 / Vulkan with zero diagnostics.
Inline name/spawn workflows and popup refinement remain. See [record](../editor/EDITOR_UI_REFINEMENT.md).

P5-17 property categories, 11 November 2026: the stacked left inspector now
uses Sprinkles icon tabs for Attributes, Tools and View. Hide inactive controls
from layout/focus, retain manual tab choice across edits, preserve explorer scroll
and open/focus existing attributes with F9. All 111 editor tests, fmt and strict
workspace/all-target Clippy pass; native local/far checks pass category switching,
pending numeric edits and exact source/history preservation on RX 7900 XTX /
RADV NAVI31 / Vulkan, zero GPU diagnostics. Toolbar, inline name/spawn and popup
refinement remain follow-on work. See [record](../editor/EDITOR_UI_REFINEMENT.md).

P5-17 permanent numeric attributes, 10 November 2026: selected objects/plants/
markers/guides use always-visible textboxes with one aligned frame/background.
No click-to-reveal or Apply panel; Enter/blur applies one validated exact edit,
Escape cancels, Tab advances and explicit Save commits valid focused text first.
Keep f64/history and reject stale/replaced-document drafts. All 110 zone-editor
tests, fmt and strict workspace/all-target Clippy pass; local/far native checks
pass on RX 7900 XTX / RADV NAVI31 / Vulkan with zero diagnostics. Further P5-17
refinement remains active. See [record](../editor/EDITOR_UI_REFINEMENT.md).

P5-17 dock/status checkpoint, 10 November 2026: implement the stacked left
explorer/properties dock, independent folding and width/split resizing, type
filter dropdown and compact full-width status bar. Remove repeated explorer/help
text and the companion launcher. All 107 zone-editor tests, fmt and strict
workspace/all-target Clippy pass; native local/far checks pass with zero GPU
diagnostics on RX 7900 XTX / RADV NAVI31 / Vulkan. Inline edits, category tabs,
viewport toolbar and popup refinement remain active work, not completed behavior.
See [refinement record](../editor/EDITOR_UI_REFINEMENT.md).

P5-17 current execution, 10 November 2026: refine the integrated editor again
under the user's direct feedback. Target inline auto-applied values (explicit
Save writes disk), explorer/attributes stacked with a horizontal divider and
independent collapsible/resizable panels, dropdown filtering, meaningful property
sections, Sprinkles-style popovers and correctly aligned input text. Remove the
separate companion launch option. These are current requirements, not completed
behavior; earlier close-enough acceptance remains historical. Preserve exact
f64/validation/history. See [adoption](../DECISIONS.md).

P5-17 upstream Sprinkles audit, 10 November 2026: reviewed all 28 issues
against the imported source. Fix obsolete curve/gradient/mesh cache retention,
apply authored bounds to every emitter and move the preview culling toggle onto
meshes. Guard unsupported custom-shader project loads/menu choices to prevent
shared-host panics. Regressions cover reclamation, sharing, bounds, rejected-load
preservation and 0.2 save/reload stamping. Validation and remaining priorities (draft recovery,
long idle memory investigation, per-instance
controls and gameplay integration) are recorded in the
[issue review](../editor/SPRINKLES_UPSTREAM_REVIEW.md). No full idle-leak/Windows/MMO qualification claim.

P5-17 same-window Sprinkles authoring accepted on Linux, 10 November 2026:
File → Particles workspace opens the actual upstream UI inside Theia; Zone in
its top bar returns. Original editing/playback/save, project/pause retention and
exclusive input/camera/render-layer ownership pass native local/far checks with
exact zone/source/revision/history preservation and zero Vulkan diagnostics on
RX 7900 XTX / RADV NAVI31. All 177 focused tests, three doctests, fmt and strict
workspace/all-target Clippy pass. The original standalone host remains qualified.
The direct editor-integration slice is complete at this scope. Asset placement/
world export/client VFX, full P2-13, Windows and MMO budgets remain separate.
See [SPRINKLES_INTEGRATION](../editor/SPRINKLES_INTEGRATION.md) for use and exact evidence.

P5-17 same-window preparation, 10 November 2026: all original Sprinkles Update
systems share an activity gate, defaulting active for the qualified companion.
An actual save-shortcut regression proves inactive Sprinkles cannot save its
project on Ctrl S. Four editor tests, fmt and strict workspace Clippy pass, as
does the full native widget-edit/save flow with zero Vulkan diagnostics. UI,
focus, camera/layer isolation and Theia input suspension remain to be connected;
this does not yet claim a same-window workspace. See ../SPRINKLES_INTEGRATION.md.

P5-17 original Sprinkles widget commits, 10 November 2026: curve range, gradient
stop and colour edits pass real native input and exact asset/source comparisons
with zero Vulkan diagnostics. Correct the curve range root/child lookup and
reject invalid ranges without commits or panics. All 16 runtime/editor tests,
three doctests, fmt and strict workspace Clippy pass. Same-window hosting is
next. See [SPRINKLES_INTEGRATION](../editor/SPRINKLES_INTEGRATION.md) for evidence.

P5-17 direct Sprinkles source integration, 10 November 2026: the original
runtime and editor are imported at the reviewed pin and ported to exact Bevy
0.20.0. File → Particle editor opens the retained UI/preview/RON authoring tool
in one companion window. Native editing/save and host launch/return checks pass
on RX 7900 XTX / RADV NAVI31 / Vulkan with zero diagnostics and exact zone/source/
history preservation. All 172 focused tests plus three runtime doctests, fmt and
denied-warning workspace/all-target Clippy pass. Source and asset licenses/hashes
are retained. This completes the first direct-reuse slice; same-window hosting,
asset placement/client integration, Windows and full P2-13 remain pending.
See [SPRINKLES_INTEGRATION.md](../editor/SPRINKLES_INTEGRATION.md) for exact evidence.

P5-17 UI migration, 10 November 2026: accepted at the user's close-enough
style/usability target. Local/far native Linux checks pass full/short layouts,
menus, attributes, resize, scrolling and playtest return with exact source/file
preservation and zero Vulkan diagnostics on RX 7900 XTX. All 156 focused Rust
checks and strict lint/build checks pass for that production code. Windows remains
unverified. Begin direct Sprinkles runtime/editor source compatibility work;
no particle integration is claimed yet. See STATUS/ZONE_EDITOR for exact evidence.

P5-17, 10 November 2026: divider hover/cursor feedback follows the same
availability rules as resizing, including menu/scrollbar ownership and lost
window focus. The cursor matches Sprinkles' native column-resize icon. All 156
focused tests, formatting, denied-warning Clippy and editor build pass; native
acceptance remains pending. See STATUS/ZONE_EDITOR for scope/evidence.

P5-17, 10 November 2026: CPU tests send native Bevy pointer press/release
through all exact-form slider types at local/far origins. Range endpoints,
focus/release and draft/source/redo preservation pass. All 155 focused tests,
formatting and denied-warning Clippy pass. No production change or OS/GPU input
occurred; native acceptance remains pending. See STATUS/ZONE_EDITOR.

P5-17, 10 November 2026: naming/property native checks are prepared for
current inspector geometry and duplicate menu/action telemetry. Syntax/--help
checks pass; no native run or production change occurred while desktop use is
stopped. See STATUS/ZONE_EDITOR; native acceptance remains pending.

P5-17, 10 November 2026: the grid/pan qualifier is prepared for current
canvas/panel geometry and View/Zone menus. Syntax/--help checks pass; it has not
run while desktop use is stopped. No production behavior changed and no native
acceptance is claimed. See STATUS/ZONE_EDITOR.

P5-17, 10 November 2026: the content-browser native qualifier is prepared
for current layout telemetry and Zone-menu access. Syntax/--help checks pass;
it has not run while desktop use is stopped. No production code changed and no
new native acceptance is claimed. See STATUS/ZONE_EDITOR.

P5-17, 10 November 2026: tool settings separate compact muted names from
right-aligned tabular values/units; exact-form slider labels share the field type.
Setting captions, input and source semantics remain. All 154 focused tests,
formatting, denied-warning Clippy and editor build pass. Native acceptance remains
pending while desktop use is stopped. See STATUS/ZONE_EDITOR for scope/evidence.

P5-17, 10 November 2026: settings/forms share a thin-track, compact-thumb
native slider in Sprinkles colors, including hover/focus/disabled feedback.
Native input and horizontal value mapping are retained. All 154 focused tests,
formatting, denied-warning Clippy and editor build pass; native acceptance remains
pending while desktop use is stopped. See STATUS/ZONE_EDITOR for scope/evidence.

P5-17, 10 November 2026: tool rows separate action names from right-aligned
muted shortcut hints, preserving workspace actions and live brush labels. All
154 focused tests, formatting, denied-warning Clippy and editor build pass.
Native acceptance remains pending while desktop use is stopped. See STATUS/ZONE_EDITOR.

P5-17, 10 November 2026: browser actions use shared Sprinkles MD sizing/type;
file rows use original pinned folder/file icons, filenames and Ghost/Active
states. Menu shortcuts retain muted secondary type. All 154 focused tests,
formatting, denied-warning Clippy and editor build pass. Native acceptance remains
pending while desktop use is stopped. See STATUS/ZONE_EDITOR and icon provenance.

P5-17, 10 November 2026: all 20 complete selected-inspector width/height
cases pass native scroll-reveal CPU geometry checks with source/redo unchanged.
All 154 focused tests, formatting and denied-warning Clippy pass. Native GPU/input
acceptance remains pending while desktop use is stopped; Windows tooling is not
installed, so no Windows claim is made. See STATUS and ZONE_EDITOR.

P5-17, 10 November 2026: inspector values now enter the exact edit form
at the selected attribute, with target/revision/point guards and unchanged full
transaction semantics. All 153 focused tests, formatting, denied-warning Clippy
and editor build pass, including focus/cancel/reflow regressions. Native acceptance
remains pending while desktop use is stopped. See STATUS and ZONE_EDITOR.

P5-17, 10 November 2026: default attribute summaries use aligned compact
Sprinkles-style labels/tabular values over the exact editor's shared f64 capture.
Preview/annotation/guide metadata and the existing edit transaction stay explicit.
All 150 focused tests, formatting, denied-warning Clippy and editor build pass;
native acceptance remains pending while desktop use is stopped. See STATUS and
ZONE_EDITOR for scope/evidence.

P5-17, 10 November 2026: panel headings use shared compact Sprinkles
typography; inspector summaries focus on selected content/tools while document
state stays in the selector/footer. All 148 focused tests, formatting, denied-
warning Clippy and editor build pass. Native acceptance remains pending while
desktop use is stopped. See STATUS and ZONE_EDITOR for scope/evidence.

P5-17, 10 November 2026: top-left document selection now shows the zone
name/unsaved marker and shared file actions in Sprinkles project-selector style.
Explicit zone rename is visually available with selection preserved. All 148
focused tests, formatting, denied-warning Clippy and editor build pass; native
acceptance remains pending while desktop use is stopped. See STATUS/ZONE_EDITOR.

P5-17, 10 November 2026: Camera/Gizmo choices use current-value Sprinkles
combobox-style fields over native menus and the existing guarded preferences.
All 146 focused tests, formatting, denied-warning Clippy and editor build pass,
including actual selector/menu geometry across modes/widths. Native acceptance
remains pending while desktop use is stopped. See STATUS and ZONE_EDITOR.

P5-17, 10 November 2026: content rows gain Sprinkles ellipsis/secondary-
click menus over native Bevy menus, popup placement and clipping. Shared command
routing binds actions to the target/revision/row snapshot and rejects stale views.
All 143 focused tests, formatting, denied-warning Clippy and editor build pass.
Native acceptance
remains pending while desktop use is stopped. See STATUS and ZONE_EDITOR.

P5-17, 10 November 2026: the shell adopts Sprinkles' single 52 px top bar.
Menus/Playtest/primary Save remain at top; camera/grid/snap/handles/gizmo controls
have a named collapsible Viewport inspector section. Shared viewport/panel/input
bounds recover 40 px of height. All 140 focused tests, formatting, denied-warning
Clippy and editor build pass; native acceptance is pending while desktop use is stopped.
See STATUS and ZONE_EDITOR for scope/evidence.

P5-17, 10 November 2026: shared action buttons match Sprinkles MD size,
padding, text and live variant borders. Actual theme/checkbox systems now run in
the CPU panel-layout regression across modes/widths. All 140 focused tests,
formatting, denied-warning Clippy and editor build pass; native acceptance remains
pending while desktop use is stopped. See STATUS and ZONE_EDITOR for evidence.

P5-17, 10 November 2026: Selection actions join Tools/Tool settings as an
independently collapsible Sprinkles-style inspector section. Shared headers use
upstream typography/spacing/dividers. All 140 focused tests and denied-warning
Clippy pass; native acceptance remains pending while desktop use is stopped.
See STATUS and ZONE_EDITOR for exact scope/evidence.

P5-17, 10 November 2026: naming/search and zone-file forms adopt shared
Sprinkles dialog framing, separated titles/status, fixed right-aligned actions
and bounded scrolling bodies. Native focus reveal responds to changed pane size
without fighting manual scrolling. Headless checks include 140 focused tests;
formatting, denied-warning Clippy and editor build pass. Native acceptance is
pending while
desktop use is stopped. See STATUS and ZONE_EDITOR for exact scope/evidence.

P5-17, 10 November 2026: Snap/Handles/Grid use Sprinkles-style outlined
checkboxes and plain labels over native Bevy Checkbox and existing guarded state.
All 139 focused tests and denied-warning Clippy pass; native acceptance remains
pending while desktop use is stopped. See STATUS and ZONE_EDITOR for evidence.

P5-17, 10 November 2026: the content browser now shares Sprinkles-style
scrolling and native ScrollIntoView selection reveal. Short-window wheel routing
preserves bounded paging without double actions or changing keyboard focus.
All 139 focused tests and denied-warning Clippy pass; native acceptance remains
pending while desktop use is stopped. See STATUS and ZONE_EDITOR for evidence.

P5-17, 10 November 2026: numeric attributes adopt Sprinkles' compact framed
inputs, tabular figures, drag prefixes/units and grouped X/Y/Z size. World-f64
position fields stay full width. All 137 focused tests and denied-warning Clippy
pass; native acceptance remains pending while desktop use is stopped. See STATUS
and ZONE_EDITOR for evidence and the retained exact transaction boundary.

P5-17, 10 November 2026: exact attributes now share inspector scrolling,
neutral framing and keyboard focus reveal. Headless checks cover six forms,
local/far precision and short layouts; native checks are prepared but pending
because desktop use is stopped. Continue headlessly across local commits. See
STATUS and ZONE_EDITOR for evidence and the distinction from qualified binaries.

P5-17, 10 November 2026: Sprinkles inspector scrolling and reflow-safe button
activation pass 136 focused Rust tests and local/far native UI/placement/playtest
checks (RX 7900 XTX Vulkan, zero GPU diagnostics). Desktop use is authorized and
work continues across local commits. See `docs/STATUS.md` and the inspector
scroll contract in `docs/editor/ZONE_EDITOR.md` for exact scope, binary hashes and
pending attribute-editor work.

Desktop use stopped again at the user's request, 10 November 2026.
No editor or desktop-input process remains. Continue headlessly. The completed
sidebar/menu/resize/numeric native run remains valid. A separate placement run
passed local box/sphere/cylinder dimensions, keyboard sliders, preview/placement
command oracles, undo/redo and exact save, then timed out while re-arming a tool
before playtest. This does not qualify playtest or the far placement case.
The qualifier now waits for the intended tool's actual hover before pressing,
as it already did for other controls; this harness change needs a native rerun.
No application fix is inferred from the timeout. Local log GPU diagnostics: zero.
Evidence: `build/zone-sprinkles-placement-native-20261110-v1/` and
`build/sprinkles-review/sidebar-placement-native-v1.log`.

Sprinkles-style workspace sidebar, 10 November 2026 (P5-17): replaces
the top workspace row with a 72 px vertical rail using Sprinkles' icon plates,
labels, spacing and active/hover feedback. Six unmodified Remix icons are embedded
through Bevy's standard asset system with license and exact hashes retained.
Existing guarded workspace commands remain authoritative for mode changes.
Browser, inspector, canvas projection/input, wheel routing, grips and telemetry
include the rail offset; the future native qualifier reads that offset.

All 134 focused Rust tests pass, including actual Bevy CPU layout across all six
workspaces and three panel-width pairs, viewport/ray conversion across DPI scales,
resize cancellation and browser wheel exclusion over the rail. Formatting,
denied-warning workspace/all-target Clippy and build pass. With desktop use
renewed, Linux native 3440 x 1440 checks pass at local/far fractional origins on
AMD Radeon RX 7900 XTX (RADV NAVI31), Vulkan with validation enabled: six workspace
rail buttons, resize/cancel, sections, mouse/keyboard menus, file browser,
stationary exact attributes, numeric drag/Cancel/Apply/undo and New/undo preserve
full documents. Zero GPU diagnostics. Visual review found unsupported font
chevrons; standard Bevy UI border geometry now renders them consistently.
Evidence: `build/sprinkles-review/sidebar-*.log` and
`build/zone-sprinkles-native-20261110-v3/qualification.json`.
Placement/preview/playtest requalification remains incomplete; desktop use is
stopped again. See STATUS for partial local placement evidence. No Windows claim.

Sprinkles-style numeric attribute dragging, 10 November 2026 (P5-17):
visible ↔ labels scrub their exact field values while ordinary text input remains
available. Normal drag steps by 0.1 per 5 logical pixels; Alt/Super uses 1 per 10.
The adapter preserves the starting f64 and exact original string at zero steps,
uses a symmetric dead zone, and refuses invalid/composing input. It deliberately
omits upstream absolute decimal rounding so distant global coordinates cannot
lose precision. Changes remain pending until the retained Apply transaction;
Escape/focus loss cancels without changing source or redo.

All 134 focused Rust tests, formatting, denied-warning workspace/all-target
Clippy and build pass. Headless real field-controller checks cover stationary
precision, local/far object/plant/marker/guide-point/spawn/guide-width drags,
command-oracle equality, one-entry Apply, malformed fields and cancellation.
Native mouse/UI/GPU acceptance remains pending while desktop use is stopped.
Evidence: `build/sprinkles-review/scrub-*.log`.

Standard Bevy embedded viewport, 10 November 2026 (P5-17): adopts the same
ViewportNode mechanism used by Sprinkles. A separate window UI camera presents
the panels and the scene camera renders into the widget's standard image target;
Bevy resizes it to the canvas rectangle. Shared input conversion maps logical
window coordinates into image pixels, and report projection maps back to window
coordinates. Panning uses the actual canvas height. No custom renderer or new
engine/plugin version is introduced.

All 132 focused Rust tests, formatting, denied-warning workspace/all-target
Clippy and build pass. Real Bevy camera projection/ray round trips cover all four
views, three panel-width pairs and 1x/1.5x/2x scale factors, including panel input
exclusion. The scene/ghost data-only test initializes the real viewport and its
pointer map. Native rendering, GPU/input, resize and playtest acceptance remain
pending while mouse/display use are stopped. Earlier partial native evidence is
for the pre-ViewportNode binary only. Evidence: `build/sprinkles-review/viewport-*.log`.

Sprinkles-style panel resizing, 10 November 2026 (P5-17): browser and
inspector boundaries expose bounded 12 px grips, hover/drag feedback and standard
resize cursors. Browser width is 300..480 px and inspector width 300..600 px.
Settings remain session-local; cancellation/focus loss restores the original
widths, and gesture ownership shields world/camera/keyboard edits through release.
Shared canvas bounds, wheel routing, exact form placement and footer track the
widths. All 131 focused Rust tests, CPU layouts at narrow/wide/intermediate widths,
formatting, denied-warning workspace/all-target Clippy and build pass.

A partial Linux RX 7900 XTX/Vulkan 3440 x 1440 run exercised resizing, Escape
cancellation, source/history preservation and section collapse/expansion with zero
GPU diagnostics. It stopped safely when focus left the owned window before File
menu input. Full native menu/form/local/far acceptance remains pending; its two
captures have not been visually inspected. Mouse/display use is stopped again.
Evidence: `build/sprinkles-review/panels-*.log` and
`build/zone-sprinkles-native-20261110-v1/`. New native harness:
`tools/qualify_zone_sprinkles.py`. Keep working headlessly; do not push.

Desktop restriction renewed, 10 November 2026: the user needs the mouse and
display and explicitly resumes work headlessly. Do not use mouse/display or
launch native UI checks. The native qualifier stopped on its owned-focus guard
before further input, and its editor process was terminated. Continue local code,
CPU tests and documentation; native checks remain pending until reauthorized.

Desktop authorization renewed, 10 November 2026: the user permits mouse and
display use as needed again. Keyboard use remains authorized. Continue local
P5-17 Sprinkles layout/interaction implementation and native 3440 x 1440 checks;
continue after local commits and do not push. Earlier headless qualification below
retains its stated native limitations until the new binary is actually checked.

Sprinkles-style application menus, 10 November 2026 (P5-17): compact File,
Edit, View and Zone menus replace the long document-command button row. Save and
Playtest remain directly accessible. Native Bevy MenuButton/MenuPopup/MenuItem
provide the menu interaction path; command activation shares existing validation,
undo/history and modal/playtest guards. Headless events exercise open/close/focus,
one-entry undo/redo, disabled/unfocused refusal and far-coordinate preservation.
Raw menu focus blocks authoring navigation, camera movement and browser wheel
paging; closed menu buttons retain global shortcuts. All 130 focused Rust tests
pass. Native visual/input/GPU acceptance remains pending while desktop use is
stopped. Evidence: `build/sprinkles-review/menu-*.log`.

Sprinkles browser/inspector layout, 10 November 2026 (P5-17): replaces the
old opposing/stacked side panels with adjacent full-height left browser and
inspector columns, followed by the world canvas. The inspector contains the
contextual palette in a collapsible Tools group and a separate Tool settings
group. Exact transform editing occupies the same inspector column. Wheel routing,
canvas input exclusion and footer bounds use the new regions. Actual Bevy CPU
layout checks cover all six workspaces, reachable tools, long properties and
local/far exact coordinates; all 129 focused Rust tests pass. Native UI/input/GPU
acceptance is pending while mouse and display use remain stopped. Existing native
evidence applies only to the earlier theme binary, retained under
`build/sprinkles-theme-qualified/`. Menus, richer direct attribute editing and
resizing remain subsequent migration work. Evidence: `build/sprinkles-review/`.

Sprinkles collapsible tool settings, 10 November 2026 (P5-17): a native Bevy
section header now collapses/expands the retained tool settings with Sprinkles'
chevron, spacing, ghost hover and separator styling. Activation moves focus to
the header so hidden sliders cannot own keys. Actual observer checks at local/far
fractional origins preserve exact source, redo, preferences and saved state;
unfocused/playtest activation is refused. Section telemetry supports later native
qualification. CPU layout and all 128 focused Rust tests pass; denied-warning
workspace/all-target Clippy passes. Native UI/input/GPU acceptance is pending:
mouse and display use are stopped. The previously qualified theme binary remains
available until the new presentation passes native checks. Evidence:
`build/sprinkles-review/sections-tests.log` and `sections-clippy.log`.

Desktop restriction, 10 November 2026: the user stopped mouse and display
use. Continue headlessly; do not launch native windows, inspect captures or send
OS desktop input until authorization changes. No qualifier/editor process was
running when the restriction was applied. Existing native evidence below belongs
only to the binaries already checked; subsequent UI changes need new acceptance.

Sprinkles theme foundation, 10 November 2026 (P5-17): shared upstream
zinc/blue tokens, adapted button states and embedded licensed Inter now style the
palette, command bar, workspaces, content list, properties and dialogs. Focused
inputs use 1 px blue borders; inactive inputs use zinc borders. Rename uses a
compact matching dialog. The retained playtest context/settings restoration is
included. All 127 focused Rust tests, formatting and denied-warning workspace/
all-target Clippy pass. Linux RX 7900 XTX / Vulkan at 3440 x 1440 passes local/far
placement, focused keys, preview hiding, undo/redo, exact document command oracles,
Save and playtest/settings restoration, with zero GPU diagnostics. Native captures
were inspected. Native local/far invalid/corrected naming and numeric-form input checks also pass;
those dialog captures have not been visually inspected. This is a styling
foundation; collapsible sections and panel resizing follow. No particle runtime
or Bevy version change. Evidence: `build/sprinkles-review/` and
`build/zone-sprinkles-theme-native-20261110/`; provenance:
`third_party/sprinkles/PROVENANCE.md`. Keep working locally; do not push.

## 10 November 2026 — adopted Sprinkles editor UI direction (P5-17)

The user adopts Sprinkles as the concrete look, feel and interaction reference
for the full Theia editor. Adapt its native Bevy UI components where practical;
create matching controls for Theia-specific functions. Keep the existing validated
command/history, exact f64 fields, source schemas, agent interface and offline
playtest underneath the presentation. Continue local implementation and commits
until stopped; mouse, keyboard and display use are authorized. Do not push.

Reviewed upstream: `doceazedo/sprinkles` commit
`0e978f5a9afc6b456b3693c8761e73a6c7e155bd` (Bevy 0.19). Adapt to Theia's
existing Bevy 0.20 pin; no engine downgrade. MIT-selected UI provenance is in
`third_party/sprinkles/`. Particle runtime remains a candidate requiring its own
P2-13 compatibility, rebasing, budget and native GPU qualification.

Initial UI prerequisites are the retained editor command/history, standard Bevy
widgets and existing 3440 x 1440 layout. First slice: shared Sprinkles tokens,
button states and Inter typography across workspaces, palette, outliner,
properties and dialogs. Follow with resizable panels and section/inspector
interaction. Acceptance: formatting, denied-warning Clippy, retained focused
Rust tests, CPU layout and actual Linux 3440 x 1440 input/GPU checks. Planned
migration is not a claim of completed UI or particle adoption.

Placement hints and renderer guards, 9 November 2026 (P5-17 / P3-15 / P1-10):
Properties explains refused candidates. The renderer hides cached ghosts during
forms/playtest or when the tool no longer matches, independently of pointer order.
All 127 focused Rust tests, formatting, strict Clippy and build pass; long-name/
refusal layout fits. Native local/far Find/playtest/preview checks pass at
3440 x 1440 with zero Vulkan diagnostics. See [the record](../editor/ZONE_EDITOR.md#placement-refusal-hints-and-renderer-guards--9-november-2026).
Continue after local commits; desktop access authorized; do not push.

Read-only primitive placement preview, 9 November 2026 (P5-17 / P3-15 / P1-10):
A standard Bevy ghost shows the prospective stamp: blue for valid, red for a
refused candidate. It shares pose/object construction and command validation
with actual placement while preserving source, history, redo and IDs. All 127
focused Rust tests, formatting, strict Clippy and build pass. Native local/far
3440 x 1440 preview/stamp equality, panel hiding and refused-click isolation
pass with zero Vulkan diagnostics. See [the record](../editor/ZONE_EDITOR.md#read-only-primitive-placement-preview--9-november-2026).
Continue after local commits; desktop access authorized; do not push.

Workspace slider focus cue, 9 November 2026 (P5-17 / P3-15 / P1-10):
A pale thumb identifies the focused slider; the footer explains its keys.
All 124 focused Rust tests, strict Clippy, formatting and build pass. Native
local-origin 3440 x 1440 rendering/keys/placement pass with zero Vulkan diagnostics;
app captures were inspected. See [the record](../editor/ZONE_EDITOR.md#workspace-slider-focus-cue--9-november-2026).
Continue after local commits; desktop access authorized; do not push.

Workspace slider keyboard ownership, 9 November 2026 (P5-17 / P3-15 / P1-10):
Workspace sliders now take focus on click. Left/Right/Home/End adjust that widget
without also editing the selection through raw keyboard polling; ordinary nudges
resume when focus clears. All 124 focused Rust tests, formatting, strict Clippy
and build pass. Native grid/size keys preserve selected source and redo at local/
far origins, 3440 x 1440, with zero Vulkan diagnostics. See [the record](../editor/ZONE_EDITOR.md#workspace-slider-keyboard-ownership--9-november-2026).
Continue after local commits; desktop access authorized; do not push.

Primitive placement dimensions, 9 November 2026 (P5-17 / P3-15 / P1-10):
Properties has quarter-step size sliders for new box X/Y/Z, cylinder diameter/
height and sphere diameter. Preferences preserve source/history; stamps use
checked snapping/surface support and one shared edit. All 123 focused Rust tests,
formatting, strict Clippy and build pass. Native local/far shape controls,
placement, full-document command oracles, undo/redo and Save pass at 3440 x 1440
with zero Vulkan diagnostics. See [the record](../editor/ZONE_EDITOR.md#primitive-placement-dimensions--9-november-2026).
Continue after local commits; desktop access authorized; do not push.

Application shortcuts, 9 November 2026 (P5-17 / P3-15 / P1-10):
Ctrl+N invokes shared New; Ctrl+F opens content search without framing. Modal,
preview, playtest and focus guards remain. All 119 focused Rust tests, strict
Clippy, formatting and build pass; native key delivery and full New/save/play
workflow pass at 3440 x 1440 from local/far origins with zero Vulkan diagnostics.
See [the record](../editor/ZONE_EDITOR.md#application-document-and-search-shortcuts--9-november-2026).
Continue after local commits; desktop access authorized; do not push.

Native application controls accepted, 9 November 2026 (P5-17 / P3-15 / P1-10):
Content paging/wheel, filters, search, double-click framing and yaw/scale/radius/
guide-width sliders pass native 3440 x 1440 checks at local/far origins, including
Reset, Home/End, exact source/oracle equality and undo/redo. Vulkan validation is
active with zero diagnostics. The earlier wheel-delivery gap is closed for these
accepted runs after pre-launch synthetic-device creation. See [the record](../editor/ZONE_EDITOR.md#native-application-controls-acceptance--9-november-2026).
Continue after local commits; desktop access authorized; no push. Historical
headless records below retain their original execution limitations.

New untitled zones, 9 November 2026 (P5-17 / P3-15 / P1-10):
New zone creates an undoable empty document. Its first Save chooses a filename;
cancel/failed writes preserve untitled state and the prior file is never written.
All 118 focused Rust tests, formatting, strict Clippy and the editor build pass.
Native New/save/playtest checks pass at 3440 x 1440 from local/far origins,
with active Vulkan validation and zero GPU diagnostics.
See [the zone record](../editor/ZONE_EDITOR.md#new-untitled-zones--9-november-2026).
Desktop access is authorized again for native 3440 x 1440 checks; continue after
local commits and do not push. Historical headless limits below remain historical.

Reset transform fields, 9 November 2026 (P5-17 / P3-15 / P1-10):
A Reset fields button restores the open form’s exact original numbers and
sliders, retaining the form, original revision and pending redo. Apply/Cancel
remain the transaction boundary. Headless behavior/layout checks pass; native
UI/input/GPU acceptance remains pending. See [the zone record](../editor/ZONE_EDITOR.md#reset-transform-fields--9-november-2026).
Continue headlessly after local commits; no desktop input/display use; no push.

Property keyboard routing, 9 November 2026 (P5-17 / P3-15 / P1-10):
Headless real input/focus/visibility tests cover Tab/Shift-Tab and slider keys
without OS input. They caught and fixed a yaw +180/-180 thumb jump. All 115
focused Rust tests pass; native key delivery/UI/GPU acceptance remains pending.
See [the zone record](../editor/ZONE_EDITOR.md#property-keyboard-routing-and-yaw-endpoints--9-november-2026).
Continue headlessly after local commits; no desktop input/display use; no push.

Bounded property sliders, 9 November 2026 (P5-17 / P3-15 / P1-10):
Plant scale, marker radius and whole/point-guide width now use quarter-step
sliders in the retained exact form. Shared controlled-widget handling preserves
precision, validation and one-entry undo. All 113 focused Rust tests and CPU
layout pass; native UI/input/GPU acceptance remains pending. See [the zone record](../editor/ZONE_EDITOR.md#bounded-property-sliders--9-november-2026).
Continue headlessly after local commits; no desktop input/display use; no push.

Transform yaw slider, 9 November 2026 (P5-17 / P3-15 / P1-10):
Object/plant/marker properties now expose a standard Bevy yaw slider alongside
exact fields. It edits the pending form; Apply remains one shared validated undo
entry. Precision, no-op/redo, cancellation and 3440 x 1440 CPU layout pass;
native UI/input/GPU acceptance remains pending. See [the zone record](../editor/ZONE_EDITOR.md#transform-yaw-slider--9-november-2026).
Continue headlessly after local commits; no desktop input/display use; no push.

Content double-click framing, 9 November 2026 (P5-17 / P3-15 / P1-10):
Double-clicking an entry selects and frames it through the existing checked
Frame helpers. Single-click behavior, view preset, source and redo are preserved.
Actual headless Bevy event checks cover every content kind at local/far origins;
native input/GPU acceptance remains pending. See [the zone record](../editor/ZONE_EDITOR.md#content-double-click-framing--9-november-2026).
Continue headlessly after local commits; no desktop input/display use; no push.

Content search, 9 November 2026 (P5-17 / P3-15 / P1-10):
Find/Clear search use the retained Bevy text form for bounded name/kind/#ID
matching within the chosen type filter. Search, including a pending form, leaves
source/save state/history unchanged. Headless behavior/layout checks pass;
native UI/input/GPU acceptance remains pending. See [the zone record](../editor/ZONE_EDITOR.md#content-search--9-november-2026).
Continue headlessly after local commits; no desktop input/display use; no push.

Content-type filters, 9 November 2026 (P5-17 / P3-15 / P1-10):
All/Objects/Guides/Markers/Plants/Terrain buttons narrow the content list while
preserving source, selection and pending redo. Actual Bevy observer/sync and
CPU font/layout checks pass; native UI/input/GPU acceptance remains pending.
See [the zone record](../editor/ZONE_EDITOR.md#content-type-filter-buttons--9-november-2026).
Continue headlessly after local commits; no desktop input/display use; no push.

Content-list paging, native acceptance pending, 9 November 2026
(P5-17 / P3-15 / P1-10): the row pool reserves space above Properties; wheel
paging and disabled boundary buttons have headless Bevy-system coverage.
Standard Bevy CPU font/layout checks also verify all row/footer bounds at 3440 x 1440.
The earlier native wheel check timed out; do not claim GPU/input acceptance.
See [the zone record](../editor/ZONE_EDITOR.md#content-list-paging-headless-coverage--9-november-2026).
Continue headlessly after local commits; no mouse, keyboard/display use or push.

Piped structured commands, 9 November 2026 (P5-17 / P3-15 / P1-10):
--commands - reads bounded JSONL from stdin through EOF using the same command
validation/history path as files and the viewport. Headless output is written
only after all commands succeed; read-only playtest preflight accepts the same
stream. See [the zone record](../editor/ZONE_EDITOR.md#piped-structured-commands--9-november-2026).
Continue headless after local commits; no desktop input/display use; no push.

Structured entry translation, 9 November 2026 (P5-17 / P3-15 / P1-10):
The shared translate edit offsets primitive/plant/marker anchors or every point
of a whole guide, preserving identity and metadata. Mixed Apply batches retain
whole-candidate validation and one-entry undo. CLI/preflight and mailbox paths
are qualified headlessly; see [the zone record](../editor/ZONE_EDITOR.md#structured-entry-translation--9-november-2026).
Continue headless after local commits; no desktop input/display use; no push.

Headless playtest preflight, 9 November 2026 (P5-17 / P3-15 / P1-10):
--check-playtest builds the actual offline collision scene and resolves the
requested capsule spawn, returning JSON/readiness and a nonzero refusal status.
It opens no window, writes no source, and supports in-memory command validation.
See [the zone record](../editor/ZONE_EDITOR.md#headless-playtest-preflight--9-november-2026).
Continue headless after local commits; no desktop input/display use; no push.

Placement/move grid presets, 9 November 2026 (P5-17 / P3-15 / P1-10):
Properties now exposes a discrete 0.125/0.25/0.5/1/2/4/8 m step slider. Shared
zone-origin snapping covers placement and primitive move/body gestures; nudges
use the chosen increment. Settings preserve history/redo; rotation and scale
snapping retain their contracts. See [the zone record](../editor/ZONE_EDITOR.md#placement-and-move-grid-presets--9-november-2026).
Continue after each local commit; no push.

Pointer viewport panning, 9 November 2026 (P5-17 / P3-15 / P1-10):
Middle-mouse drags now pan in the current view plane with projection/zoom-aware
logical cursor tracking. Pans must begin inside the viewport; panels, Escape,
focus loss, editing gestures, modals and playtest cancel/refuse them. Source and
history stay unchanged. See [the zone record](../editor/ZONE_EDITOR.md#pointer-viewport-panning--9-november-2026).
Continue after each local commit; no push.

Exact spawn properties, 9 November 2026 (P5-17 / P3-15 / P1-10):
Edit spawn opens three exact world-coordinate fields in the existing docked
properties form. Apply uses shared SetSpawn validation and one-entry undo;
unchanged values preserve redo. Existing placement actions remain available.
See [the zone record](../editor/ZONE_EDITOR.md#exact-spawn-properties--9-november-2026).
Continue after each local commit; no push.

Active document context, 9 November 2026 (P5-17 / P3-15 / P1-10):
The footer now persistently identifies the active save path and saved/unsaved
state; the window title identifies the zone/file and marks dirty content. Older
terrain/vegetation shortcut hints now distinguish Open from Reload. See
[the zone record](../editor/ZONE_EDITOR.md#active-document-context--9-november-2026).
Continue after each local commit; no push.

View-plane reference grids, 9 November 2026 (P5-17 / P3-15 / P1-10):
Front/Right now expose adaptive vertical reference grids; zones without terrain
also use an adaptive ground grid. The standard Grid checkbox controls references
and retained terrain surface lines, shows metre spacing, and preserves history.
See [the zone record](../editor/ZONE_EDITOR.md#view-plane-reference-grids--9-november-2026)
for acceptance and limitations. Continue after each local commit; no push.

Zone file browser, 9 November 2026 (P5-17 / P3-15 / P1-10):
The command bar now exposes Open and Save As with a standard Bevy folder/file
browser, filename input, paging and explicit overwrite confirmation. Open uses
validated document replacement with undo; Save As changes the active path only
after success and preserves history. Ctrl+O opens, Ctrl+Shift+S saves as and
Ctrl+Shift+O reloads the active file. See [the zone record](../editor/ZONE_EDITOR.md#zone-file-browser--9-november-2026)
for acceptance and limitations. Continue after each local commit; no push.

Shared body-drag previews, 9 November 2026 (P5-17 / P3-15 / P1-10):
Selected-body XZ dragging now shares the same validated gesture path as axis,
yaw and scale handles. Relative local deltas preserve original f64 values on a
stationary click, with unchanged Y/yaw/size. Invalid candidates never replace the
last valid preview, live source or undo/redo. See [the zone record](../editor/ZONE_EDITOR.md#validated-body-plane-drag--9-november-2026) for acceptance.
Continue after each local commit until stopped; no push.

Canonical authoring views, 9 November 2026 (P5-17 / P3-15 / P1-10):
Standard Bevy orthographic Top/Front/Right views and a Perspective control now
support terrain and greybox authoring. Canonical pan/zoom, stable orthographic
camera distance, projection-aware handle sizing and camera locking during drags
are implemented; playtest retains its perspective camera and restores the editor
view. See [the zone record](../editor/ZONE_EDITOR.md#canonical-authoring-views--9-november-2026) for acceptance.
Continue after each local commit until stopped; no push.

Primitive uniform scale handle, 9 November 2026 (P5-17 / P3-15 / P1-10):
Scale uniformly joins Move/Rotate Y in the application toolbar. A standard Bevy
cube/stem scales all dimensions by one factor, with optional 10% snapping, keeping
position/yaw exact and preserving sphere/cylinder constraints. Changed previews and
release share existing whole-candidate Transform validation and one-entry undo.
See [the zone record](../editor/ZONE_EDITOR.md#primitive-uniform-scale-handle--9-november-2026) for acceptance.
Continue after local commits until stopped; no push.

Primitive yaw rotation handles, 9 November 2026 (P5-17 / P3-15 / P1-10):
The application toolbar now chooses Move or Rotate Y. A standard Bevy torus
provides a yaw ring, with 15-degree snapping and unsnapped editing; angle unwrapping
supports crossing the ±180-degree seam and full turns. Position and size remain
exact. Both tools share validated previews and one-entry Transform history.
See [the zone record](../editor/ZONE_EDITOR.md#primitive-yaw-rotation-ring--9-november-2026) for acceptance.
Continue after local commits until stopped; no push.

Primitive move handles, 9 November 2026 (P5-17 / P3-15 / P1-10):
Selected primitives now expose standard Bevy red X / green Y / blue Z move arrows.
Axis drags preview through shared Transform validation and commit once on release;
Escape, focus loss and release over panels cancel. A Move XYZ checkbox controls
visibility. Exact f64 coordinates on the other axes remain untouched. See [the zone record](../editor/ZONE_EDITOR.md#primitive-world-axis-move-handles--9-november-2026)
for constraints and acceptance. Continue after each local commit; no push.

Guide properties and point controls, 9 November 2026 (P5-17 / P3-15 / P1-10):
The docked properties form now exposes whole-guide width or selected-point XYZ
and width, through existing validated PutPath commands. Mouse Previous/Next point,
Whole guide, Insert and Remove controls expose point selection/topology directly.
Undo/redo and pending/modal/playtest isolation remain shared. See [the zone record](../editor/ZONE_EDITOR.md#guide-properties-and-point-controls--9-november-2026)
for prerequisites and acceptance. Continue after local commits until stopped; no push.

Plant and marker properties, 9 November 2026 (P5-17 / P3-15 / P1-10):
The docked Transform form now edits plants and NPC/quest authoring markers as
well as primitives. Five relevant fields expose position/yaw and scale or radius;
shared candidate commands preserve names, kinds and marker definition keys.
Apply/Cancel, exact f64 values, modal input isolation and one-entry history remain.
The primitive form still exposes all seven fields. See [the zone record](../editor/ZONE_EDITOR.md#plant-and-marker-transform-properties--9-november-2026)
for prerequisites, acceptance and evidence. Continue locally; no push.

Vegetation properties, 9 November 2026 (P5-17 / P3-15 / P1-10):
The application properties area now exposes contextual scatter radius (1..32 m)
and integer plants-per-click (1..64) sliders for tree/shrub scatter tools.
Presets remain editor-local; a ground click uses the existing seeded shared
ScatterVegetation edit, with whole-candidate validation and one-entry undo.
Source schema, gameplay and engine/plugin pins are unchanged. Native local/far
3440x1440 acceptance and exact evidence are in [the zone record](../editor/ZONE_EDITOR.md#vegetation-scatter-properties--9-november-2026).
Continue local implementation and commits; no push.

Application-style editor work resumed, 9 November 2026 (P5-17 / P3-15 / P1-10):
The user chooses to continue the in-repository editor and prioritizes Blender-like
application workflows: direct sliders, buttons, toggles and a properties area,
rather than larger controls or additional shortcut-driven features. Standard Bevy
widgets now provide workspace buttons, a command bar, a snap checkbox and
contextual terrain sliders. The right column splits a 24-row outliner from a
properties area; exact transform editing docks there with existing transactional
Apply/Cancel validation. Pending previews and modal/playtest isolation remain
protected. The first shell slice has 77 focused Rust checks and native actual
3440x1440 local/far evidence; see the zone record for exact scope. Keep changes
local and do not push. The earlier safe-stop record below is historical.

Safe stop, 8 November 2026 (P5-17 / P3-15 / P1-10; P2-06/07):
The user requested stopping after the current slice. Terrain-conforming brush
feedback, accepted stroke counts/cap feedback, 2 m spatial drag sampling,
surface-supported cursor spawn placement and a clearer spawn marker are complete.
Unrelated document edits also preserve resident terrain meshes. The current
77 focused Rust cases, formatting, strict Clippy and native 3440x1440 checks pass;
exact contracts/evidence are in the zone record. Work is committed locally; no
push. No further autonomous slices begin until the user resumes work.

Zone authoring workspace, 8 November 2026 (P5-17 / P3-15 / P1-10; P2-06/07):
H and structured `project_to_surface` now ground selected objects, plants,
markers and guide points through shared candidate validation and undo. Primitive
centres account for half-height; foot anchors use the exact terrain support.
Whole guides are one undo entry. The summary also distinguishes saved content
from unsaved visual/agent edits and pending drafts. This grounds anchors rather than prop stacks
or full slope footprints. Tab/Shift-Tab also cycle hidden/distant objects; F
frames objects, plants, markers and the existing guide/point selection without
changing history. Committed guides also insert/remove points through Insert /
Backspace and narrow shared commands; structural changes clear stale point
selection while visual edits explicitly select the new/next point. A standard-Bevy
right-side content browser also selects named entries across modes through a
fixed 40-row pool and paging, without changing document/history. Both side
panels are excluded from world mouse actions; the list hides in playtest. F8 /
Shift-F8 also rename selected content / the zone through standard Bevy TextInput
and narrow shared commands, with modal input isolation and one-entry undo. Names
retain existing UTF-8 byte validation; geometry/definitions are unchanged.
Local/far/reopen name-dialog native checks pass with zero GPU diagnostics.
F9 also edits exact f64 primitive position/yaw/size through standard Bevy fields
and modal tab navigation, applying one existing validated Transform transaction.
All six local/far primitive edits match headless commands exactly; native
save/reopen and zero-GPU-diagnostic checks also pass. Both forms clear stale
error messages on text edits while retaining validation on Apply.
Terrain brush feedback also conforms to the exact surface triangles and temporary
stroke preview, sharing sculpt/paint falloff and locked-border rules. One resident
standard Bevy mesh shows potential sample influence without source/history changes.
Held strokes also show accepted stamp counts and an explicit 128-stamp limit
message, preserving the existing bounded commit/cancel behavior. Fast drags
also interpolate 2 m stamps, breaking continuity across panels/outside terrain.
Both grids pass native sculpt/paint command equivalence, undo/redo and save.
P also places a surface-supported playtest spawn from Sculpt/Paint, respecting
snapping and pending-stroke/modal isolation through the existing SetSpawn edit.
The view-centre button shares checked conversion and surface sampling.
An unlit downward spawn marker also replaces the small sphere and hides during
playtest. Unrelated edits retain the unchanged terrain mesh instead of rebuilding it.
Flatten also samples the surface with I and adjusts its local
level in 1 m / 0.1 m steps, sharing exact visual/headless stamp output.
Ctrl-D and structured `duplicate` commands copy any authoring kind with fresh
shared IDs, bounded names/offsets and one-entry history. Local/far/empty native
copy/framing and positive/negative flatten cases pass. Raise/lower strength also
halves/doubles within 0.05..8 m, with exact visual/headless 0.125 m stamp checks
on both grids. Brackets also adjust independent sculpt/paint blends within
5..100%, retaining 50% / 100% defaults and exact 12.5% command equivalence.
`python3 tools/edit_zone.py --example` now opens/reopens a separate
Wayfarer Hollow draft from an original four-transaction recipe. F also frames
the terrain patch. Its graded walking route and shelter pass actual Avian checks;
local/far 3440x1440 editor runs and two real Renet client pairs pass with zero GPU
diagnostics, including far origin Y=20. Markers remain authoring notes and the
stream remains a visual guide. 77 focused Rust cases, seven launcher cases, formatting
and strict workspace/all-target Clippy pass. The full native 3440x1440 walkthrough also passes
with Vulkan validation active and zero GPU diagnostics; [contract and evidence](../editor/ZONE_EDITOR.md#wayfarer-hollow-example-and-terrain-framing--8-november-2026).
Local commits only; no push. Chat composer/bubbles remain deferred.

Zone-authoring focus, 8 November 2026 (P5-17 / P3-15 / P1-10):
The user authorizes ongoing terrain/greybox/zone-editor work, recommended local
implementation decisions, desktop use and local commits; no push. Chat composer
and speech bubbles are deferred. A bounded standard-Bevy primitive editor and shared
validated command/undo foundation now pass eight focused Rust checks, strict
workspace Clippy, headless CLI and four native Linux walkthroughs through actual
3440x1440, with zero GPU diagnostics. The opt-in live agent mailbox now also
passes mixed agent/visual undo/redo and playtest refusal natively at 1280x720,
with 12 focused Rust cases and strict Clippy. Schema-2 terrain brushes now add
shared validated stroke previews/undo, actual Avian surface queries and three-size
native sculpt/save/load/playtest checks: 17 focused Rust cases, strict Clippy and
zero GPU diagnostics. Standard GLB/schema-4 export now also passes 22 focused
Rust cases, Khronos validation, actual encrypted admission and four native
two-client cases (including hillside and far-frame traversal). Default gameplay
content is unchanged. Schema-3 road/stream guides now share visual/agent validation,
undo, save/load and render-only export (27 focused Rust cases). The current user
requires the editor at 3440x1440 only: primary-display fullscreen is now the
default and future editor qualification targets that viewport. Earlier smaller
checks below retain their historical scope. Schema-4 NPC/quest authoring markers
now add shared validated placement/transforms/history and source-only export
preservation (31 focused Rust cases); live catalogue publication remains separate.
Schema-5 tree/shrub proxies now add bounded seeded scatter, shared history and
render-only export (35 focused Rust cases and the full 3440x1440 native editor
walkthrough). General vegetation assets/behavior and broader terrain tools remain
future work. Guide-driven terrain grading now shares visual/agent history and
passes 39 focused Rust cases, including actual Avian graded-surface traversal.
Individual guide-point commands/picking/focus now add two domain checks (41 total);
visual and agent point moves share whole-candidate validation and history.
Schema-6 terrain colour painting adds shared stroke previews/history and standard
Bevy/glTF vertex colours, with normalized weights and unchanged collision
(45 focused Rust cases). The one-command editor launcher now reopens saved
drafts, prepares the local build SDK and defers new-file writes until Save;
46 Rust / four Python cases and actual 3440x1440 save/reopen checks pass.
Schema-7 optional 2 m terrain refinement/coarsening now shares validated history,
sculpt/paint/grading and existing export: 50 focused Rust plus sixteen retained
terrain/procedural/saved-terrain regression cases pass.
Runtime multiplayer remains
Rust/Bevy/Avian/Renet; editor playtest is an offline sandbox. Actual prerequisites,
acceptance checks and implementation evidence are tracked in [the zone record](../editor/ZONE_EDITOR.md).
Earlier stop/chat-first queue entries are historical; P3-17/18 stay unspecified.

Safe stop after chat client-worker slice, 8 November 2026 (P4-12 / P2-14 / P5-13):
The user requested stopping after the current slice. Finished the opt-in real
Renet worker's bounded chat producer/receipt view, reply pacing and local timeout
without gameplay disconnect. 747 full network cases pass (10 explicit skips),
with18 final focused chat checks,231 ordinary client cases and strict Clippy/
formatting. Actual baseline/Classic encrypted worker fixtures pass. Normal chat
activation, composer and speech bubbles remain pending; no new UI work begins.
The action bar is separately native-qualified at three sizes plus SQL rejoin.
Local commits only; no push. Desktop permission remains available as needed on
future authorized work; it does not override this stop.
[Scope and resume boundary](../gameplay/LOCAL_CHAT.md#real-client-worker-integration--8-november-2026).

Chat inbox prerequisite, 8 November 2026 (P4-12 / P2-14 / P5-13):
A64-message client inbox and checked world delivery serial bound history/replay
state across actor churn. Fourteen focused tests pass, including actual encrypted
frames through the inbox and10,000 actor IDs; strict Clippy/formatting pass.
The chat candidate profile is v3/CD02; default worlds/protocol13 remain unchanged.
Normal client worker/UI and bubbles remain next. Desktop access is allowed as
needed; continue local implementation/commits, no push.
[Scope and evidence](../gameplay/LOCAL_CHAT.md#bounded-client-inbox-and-world-delivery-serial--8-november-2026).

Chat replies prerequisite, 8 November 2026 (P4-12 / P2-14 / P5-13):
The opt-in server candidate has private bounded submission replies and reserves
half the reliable queue against chat use. Ten focused tests pass, including
actual encrypted replies/refusals/forged uploads and queue-pressure recovery;
strict Clippy/formatting pass. Default protocol13 and normal chat activation are
unchanged. Receipt/history/composer/bubbles remain pending. Native action-bar
editing is separately qualified at three sizes plus SQL rejoin.
Continue implementation/local commits; mouse, keyboard and display may be used
as needed per latest permission. No push. [Scope and evidence](../gameplay/LOCAL_CHAT.md#private-replies-and-gameplay-queue-reserve--8-november-2026).

Native action-bar qualification, 8 November 2026 (P2-14 / P3-06 / P5-13):
Four Linux starts pass at1280×720,1920×1200,3440×1440 and SQL restart/rejoin.
Actual book-copy, empty/occupied swaps, invalid drop, focus cancellation and
copied '=' binding casts pass;119 positive duplicate cooldown samples match.
Normal quest/combat/progression remains intact with zero RX7900XTX/RADV Vulkan
GPU diagnostics. Session-local bindings reset on login; persistence remains open.
[Evidence and limits](../client/ABILITY_BOOK_ACTION_BAR.md#native-action-bar-qualification--8-november-2026).
Continue implementation/local commits; desktop access is allowed as needed. No push.

Opt-in chat runtime candidate, 8 November 2026 (P4-12 / P2-14 / P5-13):
Authorized named leases and checked server poses now feed bounded Say/Area routing
in the Renet owner loop under an explicit world compatibility profile. Three
actual encrypted clients pass; disabled/malformed/forged uploads fail closed.
738 network regression cases (ten explicit skips),231 client cases and strict
Clippy pass, with three final focused runtime cases. Normal chat UI/launcher
activation, submission replies and bubbles remain pending.
**Latest permission: mouse, keyboard and display may be used as needed. Continue
implementation and local commits; no push.** Earlier desktop bans are historical.
[Evidence and limits](../gameplay/LOCAL_CHAT.md#opt-in-encrypted-owner-loop-candidate--8-november-2026).

Local-chat prerequisite, 8 November 2026 (P4-12 / P2-14 / P5-13):
Bounded Unicode text, server-context local/area delivery policy, replay/mute/flood
gate and exact CQ01/CD01 codecs pass 378 core and two focused wire cases plus
strict Clippy/formatting. This standalone foundation does not enable runtime
chat, composer or speech bubbles; protocol13 remains unchanged. Continue
headlessly with local commits only, no mouse/keyboard/display or push.
[Policy, actual prerequisites and acceptance](../gameplay/LOCAL_CHAT.md).

Action-bar candidate, 8 November 2026 (P2-14 / P3-06 / P5-13):
Session-local ability-ID bindings, book-copy/bar-swap drag handlers and bound
cooldown/tooltips are implemented headlessly. 231 client tests and strict
Clippy pass, including encrypted loopback cast/damage/cooldown refusal and
synthetic widget/drag/focus checks. New rendering and actual pointer interaction
remain unqualified: no mouse, keyboard or display access per current instruction.
Persistent layouts and learned-skill policy remain pending. Local commits only;
no push. [Evidence and limits](../client/ABILITY_BOOK_ACTION_BAR.md#action-bar-binding-candidate--8-november-2026).

Ability book checkpoint, 8 November 2026 (P2-14 / P3-06 / P5-13):
The opt-in P-key/Interface ability book shows configured icons and metric details
with bounded paging. 225 ordinary client tests, strict Clippy, formatting and
four native Linux starts pass; no casts or learning requests are sent. Dragging
and action-bar rearrangement remain pending. [Evidence and scope](../client/ABILITY_BOOK_ACTION_BAR.md).
**Latest instruction: continue implementation and local commits only, with no
mouse, keyboard or display access. No push.** Earlier permissions are historical.

Implementation resumed, 8 November 2026 (P2-03 / P3-01 / P2-14 / P5-13):
The user restored ongoing implementation, local commits and desktop access.
SQL-selected player names now cross the authorized lease and reliable Renet view;
client admission/snapshot validation gates the owner frame. Protocol13 is the
qualified path; frozen protocol12/v5 remains preserved. Actual OIDC/SQL lease
checks, 731 network cases (ten explicit skips), 224 client cases including local
art, formatting and strict Clippy pass. Six final native starts cover three
resolutions and optimized rejoin with zero RX7900XTX/RADV Vulkan diagnostics.
Long-name wrapping, committed levels and disconnect clearing pass. Continue
bounded UI work and local commits only; no push.
[Scope and evidence](../client/PLAYER_DISPLAY_IDENTITY.md). Earlier stop entries are historical; no push.

Safe stop, 7 November 2026 (P2-03 / P3-01 / P2-14):
Stopped at the user's request after saving the standalone bounded player-name
codec prerequisite. Its six focused tests, formatting and strict workspace/
all-target Clippy pass. Runtime publishing, receiving and name UI remain pending;
gameplay protocol12 is unchanged. The qualified optimized v5 playtest pack is
preserved. Changes are committed locally only; no push. Earlier continuation
instructions below are historical. [Scope and acceptance](../client/PLAYER_DISPLAY_IDENTITY.md).

Player-identity prerequisite, 7 November 2026 (P2-03 / P3-01 / P2-14):
The existing player-name validator is now a pure core value re-exported by
persistence. 385 core/persistence cases pass (73 service skips); the actual
PostgreSQL name/quota/ownership/selection contract additionally passes. Formatting
and strict workspace/all-target Clippy pass. No gameplay name metadata or protocol
change is implemented yet. [Scope and next acceptance](../client/PLAYER_DISPLAY_IDENTITY.md).
The qualified v5 UI pack remains available. Continue locally; no push.

General UI checkpoint, 7 November 2026 (P2-02/05/11/14 / P3-06 / P5-13/19):
Saved Interface size and failed-save retry, configured metric ability tooltips,
bounded combat history, focused fresh input and live committed XP cues are
implemented. Current-source reader/loot/backpack/32-offer/reward flows pass at
1280×720, 1920×1200 and 3440×1440 with PostgreSQL restart/fresh login. The optimized
1920×1200 replay/rejoin also passes. Twenty-eight accepted native starts across
these consecutive slices have zero RX 7900 XTX / RADV Vulkan GPU diagnostics.
The preserved optimized `build/local-play-release-20261107-v5` contains client
runtime source `b412e74`, copied qualified local model art and binary hashes.
222 full client cases, 53 launcher checks, ten core ability cases, formatting,
strict Clippy and builds are the recorded source prerequisites; later focused
native/XP checks retain their exact scope. [Evidence and limits](../client/UI_FANTASY_WARRIOR.md#optimized-playtest-checkpoint--7-november-2026).
Windows, non-unit monitor DPI, capacity/crowd/FPS qualification and complete theme
adoption remain open; the skin stays opt-in. A visible Interface Exit control now
passes native three-size shutdown and durable rejoin checks, and optimized
1280×720 saved-size, real-timeout and Exit checks. It is included in frozen v5.
The owner-level heading passes gain/rejoin/disconnect in debug 1280×720 and
optimized 3440×1440 sessions and is included in v5. Server-owned gameplay name
replication is the next bounded follow-up; it remains unimplemented.
**Continue implementation and local commits only; no push. Mouse, keyboard and
display access are authorized by the latest user instruction.**


Connected general UI checks, 7 November 2026 (P2-05/11/14 / P3-06 / P5-13):
Desktop access was restored by the user. Saved Interface size, ability tooltip,
resize fitting, combat/quest flow and PostgreSQL restart/fresh login pass at
1920×1200 and 3440×1440, with three native starts and zero GPU diagnostics.
This qualifies the copied `9957e7d` debug client in a controlled journal fixture;
optimized contrast and background-input checks are in progress. Windows and DPI
remain pending. [Evidence and scope](../client/UI_FANTASY_WARRIOR.md#connected-ui-qualification--7-november-2026).
Continue implementation and local commits only; no push.

Headless general UI continuation, 7 November 2026 (P2-05/11/14 / P3-06 / P5-13):
Implemented optional saved interface size, configured metric ability tooltips,
a six-message received combat log and focused-window guards for ability, world-
click, backpack, corpse-loot, reader and Interface input. The actual Interface buttons/painter/I/O save-and-fit flow passes
headlessly. 218 client cases, 53 launcher checks, ten core ability cases,
formatting, strict workspace/all-target Clippy and builds pass. Nine actual
client configuration preflights pass with unchanged gameplay identity and no
App/network/renderer startup.
An optimized Linux candidate is frozen at `build/local-play-release-20261107-v1`
(source `d9df562`), including copied qualified local model art and binary hashes.
That frozen pack predates later panel-focus guards; its source is retained.
Its nine real CLI preflights also pass; the previous pack remains unchanged.
This is a prepared build, not native UI/playability or FPS evidence. Native
expanded tooltip/combat-log layout, input/focus/DPI/resize and Windows checks
remain pending. The skin stays opt-in.
**Current permission, updated 7 November 2026: continue implementation and commit
locally only; no push. The user restored mouse, keyboard and display access.**
Connected native UI qualification is in progress; the headless checkpoint above
did not launch a game or services. Earlier restrictions below are historical.

Headless development resumed, 7 November 2026 (P2-14):
The user has resumed implementation with local commits only and explicitly
forbidden mouse, keyboard and display use. This supersedes earlier desktop
permission/stop entries. Optional `--ui-preferences FILE` now loads a bounded,
versioned local scale preference. In-game changes save off-thread; explicit
`--ui-scale` overrides the saved value on launch. Five persistence/error cases
pass in the 198-case client suite; 53 launcher checks and strict all-target
workspace Clippy pass. UI/native visual checks remain deferred. No game launched.

Safe stop checkpoint, 6 November 2026 (P2-14 / P5-13 / P5-19):
Stopped at the user's request after completing floating XP feedback. One reusable
standard Bevy label presents positive committed owner XP deltas, coalesces nearby
gains and fades after 1.5 seconds. Login/rejoin progress is a baseline, not an
award. Invalid/replayed snapshots cannot create duplicate feedback. No gameplay
or protocol changes. 193 client cases, formatting, strict workspace/all-target
Clippy and client build pass. Six windowless Linux GPU fixture layouts through
3840×2160 pass; live connected XP presentation remains unverified. No desktop
input or new play session. Local commit only; no push. No play session running.

Longer local playtest sessions, 6 November 2026 (P2-02 / P3-01 / P3-03):
An explicit bounded server lifetime can now extend an intentionally configured
local session beyond five minutes, capped by signed identity expiry. The default
remains 300 seconds; renewal is separate. 40 auth/server Rust cases, 14 focused
Python checks and actual Keycloak/PostgreSQL HTTP login/logout pass; strict
workspace/all-target Clippy and builds pass. No desktop input was sent.
[Policy and exact evidence](../accounts/AUTHENTICATED_ADMISSION.md).
Local commits only, no push. The user's earlier frozen play session has closed.

General UI reference candidate, 6 November 2026 (P2-14 / P5-13 / P5-19):
The optional Fantasy Warrior skin now follows the user's AntonilzUI reference:
compact lower-centre player/target frames, twelve 44-pixel primary slots,
cast feedback, a centred XP strip, circular minimap and shared pane headers.
It uses standard Bevy UI with nine local PNG icons and two fonts; source assets
remain outside Git. Preferred UI scale fits/restores the 1280×720 logical layout.
193 client cases, formatting, strict workspace/all-target Clippy and build pass.
Windowless cases through 3840×2160 check combat/XP/dock separation and
projected anchors; earlier circle-corner pixel checks remain valid. Earlier 51 launcher cases remain valid.
Connected OIDC/Renet/PostgreSQL quest/minimap walkthroughs now pass at
1280×720, 1920×1200 and 3440×1440 plus genuine restart/rejoin. They confirm the
fixed panel layering, bag dock and hidden themed terrain diagnostics in a
controlled fixture. Passive enemy nameplates now pass six GPU layouts and a
1280×720 connected health/death/rejoin check, including separated damage text.
Left-side parchment dialogue and full-height reward rows now also pass the
32-offer/note/item-reward walkthrough at all three sizes plus restart/rejoin.
Themed target/status/quest-marker hints are now contextual and compact, with
an additional 1280×720 connected health/death/rejoin check.
Backpack slots now show item icons, confirmed stack counts and real hover
tooltips. The inventory/document/reward flow passes all three native sizes plus
restart; final tooltip placement has six GPU cases and a 1280×720 native replay.
Read-only UI coordinate exports now preserve UI enlargement while removing
window DPI; headless geometry/scroll checks pass. Native enlarged-UI input
now passes the 1920×1200 / 125% document/reward/32-offer flow and restart.
Backpack action colours now match the dark red theme. Six windowless cases
include the five shared inventory actions; the 125% native panel flow now passes.
Fixed quest offers now include decorative icons/counts from their bound reward
metadata. Headless binding/legacy checks and six narrow-cell GPU layouts pass;
normal offer-list interaction with the taller rows now passes at 125% UI scale.
The reader now uses a compact left parchment panel with top page controls;
six windowless cases verify text, controls and clear lower combat frames;
the current reader also passes the 125% native panel/rejoin flow.
Minimap shading follows validated active goals, with explicit objective-to-area
metadata for kill/collection and related goals. 385 core/persistence and 27 focused
network cases pass; the prior six overlay GPU layouts remain raster evidence.
Existing content is unchanged; authored spawn/collection regions and native
replay remain separate. Minimap hover descriptions now have six windowless
GPU layouts and 1280×720 connected contact and reach-area hover/rejoin passes.
Walking into the region clears shading; turn-in/rejoin retains revision 14 /
XP 150. Enlarged panels pass at 1920×1200 / 125%.
Combat frames now spread on wide logical viewports, preserving small layouts;
six GPU layouts and a 3440×1440 / 125% native contact/completion/rejoin pass.
The skin now includes an Interface [F10] panel with session-only size presets,
preferred/fitted scale feedback and top-priority Escape. 189 headless cases and
six windowless settings layouts pass; native pointer/resize checks remain pending.
The skin remains opt-in; clickable plates, portrait art, chat/game-menu systems,
broader scale/DPI/resize traces and complete-theme qualification
remain separate work. [Scope, reference, assets and evidence](../client/UI_FANTASY_WARRIOR.md).
**Historical permission (6 November): desktop/mouse tests were authorized.**
Commit locally only; no push. Earlier permission restrictions below are historical.

Bounded quest offers/wheel ownership qualified, 6 November 2026:
P3-11 / P3-12 / P3-15: the last of 32 guide offers is reachable through a bounded
standard Bevy scroll area. Wheel input belongs to the hovered panel. All three
Linux sizes pass last-offer acceptance, normal note/fixed rewards and SQL restart/
rejoin; the older two-quest dialogue flow also passes at 1280×720 and after restart.
154 client tests, formatting, strict workspace/all-target Clippy and optimized
build pass. [Fixtures and exact scope](../gameplay/QUEST_ENGINE.md#bounded-quest-offers-and-wheel-ownership--6-november-2026).
Catalogue limits and canonical content remain unchanged. Local commits, no push;
desktop use remains authorized while the user is away.

Single-click reader/shared UI recovery qualified, 6 November 2026:
P2-14 / P3-05 / P3-11 / P3-12: the reader's ignored second-open click is fixed
by one shared standard-Bevy button release recovery. Two opens now require two
pointer clicks at all three Linux sizes; completion survives SQL restart/rejoin.
The small-window full-bag refusal/free-space retry remains qualified. 154 client tests,
formatting, strict workspace/all-target Clippy and optimized build pass.
[Measured defect, fixtures and limits](../gameplay/QUEST_DOCUMENTS.md#single-click-reader-and-shared-button-release--6-november-2026).
Local commits only, no push; desktop remains authorized while the user is away.

Fixed quest reward UI qualified locally, 6 November 2026:
P3-05 / P3-09 / P3-11 / P3-15: offers and unfinished journals show fixed item
names/counts; full bags retain Ready/holdings/XP and give clear retry guidance.
Native refusal, free-space retry, atomic whole bundles and SQL restart/rejoin
pass at 1280×720, 1920×1200 and 3440×1440. A discovered stale backpack press after
panel reflow is fixed with a ButtonPlugin event regression. 153 client tests,
formatting, strict workspace/all-target Clippy and optimized builds pass.
[Exact fixtures/evidence/limits](../gameplay/QUEST_ITEM_REWARDS.md#fixed-reward-ui-qualified--6-november-2026).
The user restored desktop/mouse authorization while away. Local commits, no push;
earlier headless-only entries describe historical permission/checkpoints.

Actual client/server reward configuration identities match, 6 November 2026:
The client now has an explicit CLI configuration report that returns before
networking or renderer/window creation. Its content identity matches the real
headless server for both sealed schema-21 bundles, with real OIDC/SQL HTTP ticket
preflight. 150 client tests, four Linux CLI groups (twelve cases), formatting and
strict Clippy pass. [Scope/evidence](../gameplay/QUEST_ITEM_REWARDS.md#actual-clientserver-configuration-identities-agree-headlessly). No game ticket is consumed and no
reward UI/native proof is claimed. Continue headless only; local commits, no push.

Positive normal reward server configuration qualified, 6 November 2026:
Both schema-21 bundles start the actual headless server with sealed 25-role
content, real OIDC/PostgreSQL and HTTP admission preflight. Unauthenticated and
duplicate ticket requests refuse; a fresh authorised character receives a private
ticket. No game client consumes it or creates economy/quest state. Owned services
and snapshots clean up. [Exact scope/evidence](../gameplay/QUEST_ITEM_REWARDS.md#normal-server-startup-and-ticket-preflight-qualified-headlessly). UI/native work remains
pending; continue headless only, local commits and no push.

Fixed reward authoring handoff, 6 November 2026 (P3-11 / P3-15):
The read-only document/quest checker now accepts optional fixed reward references,
with known quest/item, bounded file and area/document namespace checks. Nine Linux
tests plus actual CLI ordering/refusal/unchanged-source checks pass; omitting the
option preserves the earlier report exactly. Formatting and strict Clippy pass.
[Command and limits](../gameplay/QUEST_PACK_AUTHORING.md#optional-fixed-turn-in-reward-references). Normal reward UI/native proof remains pending.
Continue headless only; user is using desktop/mouse. Local commits, no push.

Fixed quest reward normal configuration prerequisite, 6 November 2026:
P3-05 / P3-09 / P3-11 / P3-15: opt-in schema 21 seals 25 exact roles, adding
`quest_item_rewards` to the document bundle. Both binaries accept the bounded
`--quest-item-rewards` catalogue; server World, stored policy and retained owner
bind the same bytes before quest-only loot. 62 validator, 45 bundle, three Linux
CLI tests (eight cases), 24 server and 150 client tests, formatting and strict Clippy pass.
[Scope/evidence](../gameplay/QUEST_ITEM_REWARDS.md#implemented-normal-configuration-prerequisite). Four legacy manifest reports exactly match the preserved
reader validator. Reward/capacity UI and combined native qualification remain
pending; the qualified note-reader binary remains available. No desktop/mouse
tests while the user works. Continue headless and commit locally only; no push.

Fixed quest reward World/encrypted bridge qualified locally, 6 November 2026:
P3-05 / P3-09 / P3-11 / P3-15: explicit reward World installation now checks
exact inventory/XP context, inactive exclusive setup and installed namespaces.
Real encrypted two-peer game commands at 20/30/60 Hz pass under packet impairment:
capacity refusal, held success, deletion after completion, original retry and
private projections. [Scope/evidence](../gameplay/QUEST_ITEM_REWARDS.md#implemented-explicit-world-and-encrypted-bridge). 379 network library, nine wire and
22 server library tests, formatting and strict Clippy pass. Transport commit
publications are synthetic; real SQL/retained ownership is qualified separately.
Normal manifest/CLI and reward UI remain next. Continue headless only while the
user uses the desktop; local commits, no push.

Fixed quest reward retained owner qualified locally, 6 November 2026:
P3-05 / P3-09 / P3-11 / P3-15: explicit exact stored/wire reward context now
connects the retained item/progression owners to atomic turn-in. Real OIDC,
encrypted ticket and PostgreSQL prove nonfatal full-bag refusal, same-intent retry,
COMMIT-before-publication, queued item movement during retirement and rejoin
without another grant. Existing document-owner regression also passes.
[Scope/evidence](../gameplay/QUEST_ITEM_REWARDS.md#implemented-retained-owner-adoption). 377 network library, nine wire and 22 server library tests,
formatting and strict Clippy pass. World/client/normal manifest adoption is next;
this direct-lease fixture does not exercise game command transport or UI.
Continue headless only; desktop/mouse tests paused by user, local commits, no push.

Fixed quest item reward storage qualified locally, 6 November 2026:
P3-05 / P3-09 / P3-11 / P3-15: explicit reward-bound Store/worker turn-in now
commits delivery consumption, the whole fixed bundle, final-holdings quest state,
XP and the original receipt together. Full bags refuse without partial effects;
old successful retries retain later item moves without granting again. 73 actual
PostgreSQL contracts and process/database restart pass, plus eight persistence
and 22 server library tests. [Scope and next retained-owner slice](../gameplay/QUEST_ITEM_REWARDS.md#implemented-atomic-storeworker-turn-in).
World/client/server-owner admission remains closed. Continue headless work;
no desktop/mouse tests while the user works, and no push. Earlier entries retain
their checkpoint scope.

Readable quest documents qualified locally, 6 November 2026:
P3-05 / P3-11 / P3-15: opt-in manifest 20 now has a standard Bevy note reader
with exact server approval, local page navigation and contextual Escape. Native
1280×720, 1920×1200 and 3440×1440 pass pickup, pre-accept read exclusion,
read/possession readiness, destruction reversal, replacement pickup, consumed
turn-in and actual PostgreSQL restart/rejoin. RX 7900 XTX / RADV Vulkan reports
zero GPU diagnostics. [Scope and evidence](../gameplay/QUEST_DOCUMENTS.md#reader-native-qualification-complete--6-november-2026).
The fixture guarantees loot and reduces wolf danger; normal note loot remains
35%. Campaign loading, save migration and broader document interactions remain
separate. Work resumed by the user; commit locally only, no push. Earlier pause
and prerequisite entries below describe historical checkpoints.

Retained document owner and World admission qualified locally, 5 November 2026:
P3-05 / P3-11 / P3-15: explicit exact document context now connects the retained
item owner to durable opening. Real login, encrypted ticket and PostgreSQL prove
original-stage credit, queued retirement/deletion, rejoin and one-time turn-in XP.
375 network and sixteen server tests, formatting and strict Clippy pass.
[Scope/evidence](../gameplay/QUEST_DOCUMENTS.md#implemented-retained-document-owner-and-explicit-world-admission).
The owner fixture drives leases directly; document-wire/native combined proof
and normal manifest/Bevy reader remain next. No push; playable remains `65977bd`.
Earlier entries describe prior checkpoints.

Durable document opening qualified locally, 5 November 2026:
P3-05 / P3-11 / P3-15: bound Store/worker opens authorize the saved item and
record original-stage read credit before success. Exact retries, item loss,
concurrent mutation, rollback, lost replies and shutdown drain pass. 66 actual
PostgreSQL contracts/restart, seven library and fifteen server tests, formatting
and strict Clippy pass. [Scope/evidence](../gameplay/QUEST_DOCUMENTS.md#implemented-durable-authorized-document-opening).
Retained owner, encrypted commands, normal manifest and Bevy reader remain pending;
continue those locally. No push. Qualified playable remains `65977bd`.
Earlier entries describe prior checkpoints.

Document content binding prerequisite qualified, 5 November 2026:
P3-05 / P3-11 / P3-15: explicit wire/storage profiles now bind exact document,
inventory, journal, XP and optional area bytes; read-only quests still bind items.
Legacy Store/Publisher/owner/World/client execution stays closed for documents.
Fifteen server, seven persistence-library and 60 actual PostgreSQL regression
contracts/restart, formatting and strict Clippy pass. [Scope/evidence](../gameplay/QUEST_DOCUMENTS.md#implemented-prerequisite-exact-documentitemjournal-binding).
Continue durable authorized opening locally; no push. No document UI/runtime yet.
Qualified normal quest-loot playable remains `65977bd`.

Read-objective core prerequisite qualified, 5 November 2026:
P3-05 / P3-11 / P3-15: schema-4 `read_document` objectives and opaque original-
stage observations now preserve historical read credit separately from possession.
Registry compilation/version review support the selector; legacy runtime, World
and normal manifest paths refuse it. 357 core, 368 network, twelve server and
79 authoring/validation tests, formatting and strict Clippy pass.
[Scope and next slices](../gameplay/QUEST_DOCUMENTS.md#implemented-prerequisite-schema-4-logical-read-objectives).
Continue exact document/item/journal binding and durable opening locally; no push.
No document UI/runtime adoption yet. Qualified playable remains `65977bd`.

Readable-document catalogue prerequisite qualified, 5 November 2026:
P3-05 / P3-11 / P3-15: bounded plain-text document definitions now map to known
items. Pure bag-slot/revision checks reject missing, moved, deleted or wrong
items; they grant no authorization or read credit. All 351 core tests, formatting
and strict workspace/all-target Clippy pass. [Scope and next slices](../gameplay/QUEST_DOCUMENTS.md).
Read objective, exact runtime binding, durable open receipts and UI remain pending.
Continue those locally; no push. Qualified quest-loot playable: `65977bd`.

Normal quest-only loot qualified locally, 5 November 2026:
P3-05 / P3-09 / P3-11 / P3-15: opt-in manifest schema 19 binds the exact item
journal before conditional loot on client/server and selects the retained owner.
Linux native pickup, split/delete reversal, replacement pickup, consumption and
PostgreSQL restart/rejoin pass at 1280x720, 1920x1200 and 3440x1440. First three
unaccepted lives stay denied; four later lives retain their original rights.
57 validator, 41 bundle, 147 client and eleven server tests, formatting, strict
Clippy and optimized builds pass. [Evidence and limits](../gameplay/LOOT_TABLES.md#normal-quest-only-loot-qualified--5-november-2026).
The native fixture guarantees loot and uses low damage; ordinary random gameplay
content remains 60% pelt / 25% token. Continue readable quest documents next;
commit locally only, no push. Earlier gate/stop entries describe prior checkpoints.

Quest-only client/transport prerequisite qualified, 5 November 2026:
P3-05 / P3-09 / P3-11 / P3-15: explicit client loot profiles retain item/vendor
identity and require the exact configured item journal before connection.
Conditional encrypted two-peer tag/life/private pickup passes at 20/30/60 Hz with
UDP impairment; its owner publications are synthetic. 368 network tests,
formatting and strict Clippy pass. [Scope/evidence](../gameplay/LOOT_TABLES.md#quest-only-client-binding-and-encrypted-bridge--5-november-2026).
Normal CLI/manifest/native conditional adoption remains pending. Continue that
locally; no push. Qualified ordinary item-quest playable: `85fd967`.

Quest-only World prerequisite qualified, 5 November 2026:
P3-05 / P3-09 / P3-11 / P3-15: explicit simulation admission now requires the
exact installed item journal and inactive matching combat/creature. Real fatal
casts at 20/30/60 Hz preserve original loot facts; durable need stays in the owner.
365 network-library tests, formatting and strict Clippy pass.
[Scope/evidence](../gameplay/LOOT_TABLES.md#quest-only-world-admission--5-november-2026).
Normal client/manifest adoption remains pending. Continue client binding and
conditional encrypted runtime checks locally; no push. Playable: `85fd967`.

Quest-only retained owner qualified, 5 November 2026:
P3-05 / P3-09 / P3-11 / P3-15: explicit exact-journal owner admission now uses
conditional generation/view/pickup; stationary bag/journal changes refresh loot.
Actual OIDC/encrypted-ticket/PostgreSQL checks cover denial replay, deletion,
retained pickup/queued fatal facts, rejoin and atomic turn-in. Ordinary loot and
item-journal regressions, eleven server tests, formatting and strict Clippy pass.
[Scope/evidence](../gameplay/LOOT_TABLES.md#quest-only-retained-owner--5-november-2026).
World and normal manifest/client adoption remain pending. Continue locally with
World validation and encrypted runtime coverage; no push. Playable: `85fd967`.

Quest-only worker prerequisite qualified, 5 November 2026:
P3-05 / P3-09 / P3-11 / P3-15: explicit conditional generation/list/pickup now
use the existing bounded critical FIFO. Accepted writes survive queued reply loss
and drain on shutdown; async producers wait for capacity and stale need rejects
without stopping the worker. 60 actual PostgreSQL contracts plus restart, eleven
server-library tests, formatting and strict Clippy pass. [Scope/evidence](../gameplay/LOOT_TABLES.md#quest-only-worker-prerequisite--5-november-2026).
Retained owner, World and normal manifest/client adoption remain closed. Continue
owner refresh and authorization locally; no push. Playable remains `85fd967`.

Quest-only paging/pickup storage prerequisite qualified, 5 November 2026:
P3-05 / P3-09 / P3-11 / P3-15: explicit Store views filter current item need
before the nearest-16 page; pickup validates original generation and fresh locked
need. Ready replay, deletion/reacquisition, completion, ordinary rewards and full-
bag rollback pass 59 actual PostgreSQL contracts plus restart. [Evidence/limits](../gameplay/LOOT_TABLES.md#quest-only-paging-and-pickup-storage-prerequisite--5-november-2026).
Formatting and strict all-target Clippy pass. Generic APIs, worker/owner/World
and normal manifests remain closed for quest-only content. Continue worker and
retained-owner adoption locally; no push. Normal playable remains `85fd967`.

Quest-only generation storage prerequisite qualified, 5 November 2026:
P3-05 / P3-09 / P3-11 / P3-15: explicit trusted Store generation now persists
first-transaction eligibility, the single ticket and observed bag/journal revisions.
Later acceptance/removal cannot create old rights; a failed winning claim rolls
back the whole generation. 57 actual PostgreSQL contracts plus process restart,
version-13 ordinary-roll upgrade, formatting and strict all-target Clippy pass.
[Ordering policy, evidence and limits](../gameplay/LOOT_TABLES.md#quest-only-generation-storage-prerequisite--5-november-2026). Owner/World/manifest admission and
conditional paging/pickup remain closed. Continue those locally; no push.
Normal item-quest playable remains the separately qualified `85fd967`.

Quest-only profile binding prerequisite, 5 November 2026:
P3-05 / P3-09 / P3-11 / P3-15: explicit headless constructors now bind quest-only
loot to the exact inventory-bound journal, including its XP/area/source identity.
Legacy constructors, owner/World admission, ordinary Store paths and normal
manifests stay closed for this content. Eleven server, five non-SQL persistence,
ten reward-wire, 56 validator and 13 focused core tests, formatting and strict
all-target Clippy pass. [Scope and remaining work](../gameplay/LOOT_TABLES.md#quest-only-profile-binding-prerequisite--5-november-2026).
No new SQL/native/runtime-adoption claim. Normal item quests remain qualified at
`85fd967`. Continue durable generation rights and filtered paging/pickup locally;
no push. Earlier metadata-only gate statements describe their checkpoints.

Quest-only loot metadata prerequisite, 5 November 2026:
P3-05 / P3-09 / P3-11 / P3-15: reward schema 4 now describes quest-required
independent single-item per-life entries. Ordinary chances stay separate from
eligibility. Wire profiles, storage profiles and normal manifests refuse these
entries until generation rights, exact journal binding and pickup checks exist.
345 core, ten reward-wire, four persistence-library and 56 validator tests,
formatting and strict all-target Clippy pass. [Scope and remaining work](../gameplay/LOOT_TABLES.md#quest-required-metadata-prerequisite--5-november-2026).
No new SQL/native/runtime claim; normal item quests remain qualified at `85fd967`.
Continue implementation locally; no push.

Normal item quests qualified locally, 5 November 2026:
P3-05 / P3-09 / P3-11 / P3-15: opt-in schema-18 inventory-bound quests now pass
native Linux pickup, split/delete reversal, replacement pickup, atomic turn-in
consumption and actual PostgreSQL restart/fresh login. 1280x720, 1920x1200 and
3440x1440 pass on RX 7900 XTX / RADV Vulkan with zero GPU diagnostics. Guaranteed
loot and low-damage combat are explicit native fixtures; the ordinary random-loot
profile is separate. 147 client, 55 validator and 40 bundle tests, formatting,
strict all-target Clippy and optimized builds pass. [Evidence and limits](../gameplay/QUEST_ITEM_OBJECTIVES.md#normal-item-quest-qualification-complete--5-november-2026).
Continue with quest-only generation rights and current-need checks before paging
and pickup. Commit locally only; no push. Earlier stop/gate entries are historical.

Explicit headless item-journal admission prerequisite, 5 November 2026:
P3-05 / P3-09 / P3-11 / P3-15: opt-in World installation/preparation now requires
the exact bound inventory profile; legacy/raw paths remain closed. 363 network
library tests, nine wire checks, formatting and strict all-target Clippy pass.
[Exact scope and remaining normal adoption](../gameplay/QUEST_ITEM_OBJECTIVES.md#explicit-headless-item-journal-admission--5-november-2026).
No new saved-player/native claim. Normal CLI/manifest item-quest admission and
quest-only loot filtering remain pending. Continue implementation with local
commits only; no push. Ordinary loot checkpoint remains `4dbeefd`.

Quest-only loot eligibility core prerequisite, 5 November 2026:
P3-05 / P3-09 / P3-11 / P3-15: current checked backpack holdings now derive the
items needed by accepted unfinished quests, independently of cached Ready counts.
343 core tests, formatting and strict all-target Clippy pass. [Exact scope and
remaining adoption](../LOOT_TABLES.md#quest-only-eligibility-core-prerequisite--5-november-2026).
No new runtime/SQL/native claim; quest-only and live possession gates remain closed.
Ordinary corpse pickup/random loot remain qualified at `4dbeefd`. Continue with
joint profile binding, bounded eligible pages and pickup checks; local commits only.

Corpse pickup and authored loot rolls qualified locally, 5 November 2026:
P3-02 / P3-05 / P3-09 / P3-11 / P3-15: opt-in schema-17 corpse UI passes three
native Linux sizes and database restart/rejoin. Reward schema 3 adds authored
independent chances and exclusive groups with durable winning/missing rolls.
1,295 workspace/all-target tests pass (65 service skips); 55 actual PostgreSQL
contracts/restart, actual OIDC/SQL retained-owner rolls, formatting and strict
all-target Clippy pass. [Pickup evidence](../gameplay/QUEST_ITEM_OBJECTIVES.md#explicit-corpse-pickup-ui--5-november-2026)
and [drop-table semantics, profiles and limits](../gameplay/LOOT_TABLES.md).
Guaranteed content remains the native UI fixture; random ordinary loot has a
separate development manifest. Quest-only eligibility and live possession quests
remain gated; continue those next. Local commits only, no push. Earlier pending/
stop entries below are historical.

Explicit corpse pickup UI qualified, 5 November 2026:
P3-05 / P3-09 / P3-11 / P3-15: normal opt-in corpse selection, read-only opening,
individual pickup, serial Loot all and partial-loot recovery pass native Linux
at 1280x720, 1920x1200 and 3440x1440 plus actual database restart/rejoin.
[Exact evidence and limits](../gameplay/QUEST_ITEM_OBJECTIVES.md#explicit-corpse-pickup-ui--5-november-2026).
Guaranteed drops remain the repeatable UI fixture; [authored random rolls](../gameplay/LOOT_TABLES.md)
have separate storage evidence and combined checks in progress. Live item quests
remain gated. Continue implementation, commit locally, do not push.

Per-life loot storage qualified, 4 November 2026: durable victim/corpse binding,
explicit pickup/possession transactions, bounded pending pages and actual SQL
restart pass. [Scope](../gameplay/QUEST_ITEM_OBJECTIVES.md#per-life-loot-storage-prerequisite-qualified--4-november-2026).
P3-02 / P3-05 / P3-09 / P3-11 / P3-15 continue with corpse interaction and explicit
pickup UI; runtime remains gated. Commit locally only. Native destruction remains
qualified separately; do not equate storage offers with collected items.

Per-life loot core prerequisite, 4 November 2026: schema 2 and victim-life
selectors pass core/codec admission checks; runtime and storage remain gated.
[Exact scope](../gameplay/QUEST_ITEM_OBJECTIVES.md#per-life-loot-core-prerequisite--4-november-2026).
Continue P3-05 / P3-09 / P3-11 / P3-15 with durable per-life claims and bounded
pending availability. Local commits only; native destruction remains qualified.

Resumed implementation, 4 November 2026: confirmed item destruction is now
qualified at all three native Linux sizes and after database restart/rejoin.
[Scope and evidence](../gameplay/QUEST_ITEM_OBJECTIVES.md#confirmed-destruction-ui-qualified--4-november-2026).
P3-05 / P3-09 / P3-11 / P3-15 continue with per-creature-life loot; live item-quest
admission remains closed. Commit locally only; earlier stop entries are historical.

Stopped safely at user request, 4 November 2026:
Qualified retained inventory/quest owner work is preserved at
`build/quest-item-owner-qualified-v1-20261104`: 1,271 workspace/all-target tests,
59 service skips and two actual OIDC/encrypted-ticket/PostgreSQL owner scenarios.
Subsequent work adds a confirmed destruction UI, exact confirmed-revision command,
and support for matching inventory acknowledgements carrying newer committed bags.
Eleven inventory bridge tests, seven encrypted account tests, 144 client tests,
formatting, strict all-target Clippy and optimized builds pass for those changes.
The first 1920x1200 native run stopped at an inventory Escape-close check before
testing destruction. It has zero GPU diagnostics on RX 7900 XTX / RADV Vulkan /
Mesa 26.2.6. Additional close-pending diagnostics and a settled-close wait are
built but not rerun. The destruction UI is work in progress, not native-qualified.
Preserve current source/build at `build/quest-item-ui-wip-stopped-v1-20261104`.
[Exact scope and resume work](../gameplay/QUEST_ITEM_OBJECTIVES.md).
Reading/viewing notes is planned separately from possession. Live item-quest
admission stays closed; repeatable loot and full native item flow remain pending.
All owned services and desktop input stopped. Nothing committed or pushed.

Item-quest retained owner prerequisite qualified locally, 4 November 2026:
P3-05 / P3-09 / P3-11 / P3-15: inventory initializes before item-bound journal
admission; all supported owner bag mutations select compound transactions.
Generation-bound publication preserves newer committed bag/journal/XP projections
and command replies when responses arrive late. Actual owned OIDC/encrypted-ticket/
PostgreSQL lease checks cover split/destroy/reacquire, refused missing-item turn-in,
retained turn-in after logout, rejoin and replay without duplicate consumption/XP.
The earlier historical journal owner also passes its actual service regression.
All 1,271 workspace/all-target tests (59 service skips), formatting and strict
workspace/all-target Clippy pass. Preserve
`build/quest-item-owner-qualified-v1-20261104`.
[Exact evidence and remaining native work](../gameplay/QUEST_ITEM_OBJECTIVES.md).
NPC/event entitlement in owner checks is synthetic; separate channels may render
on separate frames. Live World/manifest item admission stays closed. Confirmed
UI, repeatable loot and normal encrypted/native item flow remain pending. Reading
notes is recorded as a distinct planned objective. Changes stay local.

Stopped safely at user request, 3 November 2026:
P3-05 / P3-09 / P3-11 / P3-15: item-quest storage checkpoint is preserved, plus
checked quantity destruction in core, canonical IR02-only destruction requests
and compound SQL destruction/readiness reconciliation. A real split-one then
destroy-one SQL command changes Ready 3/3 to Active 2/3; retries never remove twice.
All 347 selected core/persistence/server tests, 14 inventory/journal codec checks,
19 actual owned PostgreSQL journal contracts, formatting and strict workspace/
all-target Clippy pass. Preserve
`build/quest-item-destruction-storage-qualified-v1-20261103`.
[Behavior, limits and resume work](../gameplay/QUEST_ITEM_OBJECTIVES.md).
Unfinished destruction UI is set aside as an ignored patch; the client UI is
restored to the prior qualified source. Item-quest live admission remains closed.
Resume with retained owner initialization/coherent publication, confirmed UI,
per-victim-life repeatable loot and normal encrypted/native item flow. Latest
native playable remains the area checkpoint. All local; nothing committed/pushed.

Item-quest durable storage prerequisite qualified locally, 3 November 2026:
P3-05 / P3-09 / P3-11 / P3-15: exact item-profile binding, locked current-bag
reconciliation and atomic item consumption/completion/XP/action receipts. Optional
compound move/split/equipment, vendor and reward-claim APIs reconcile all active
item quests before the same COMMIT. Accepted compound jobs drain after response
loss. Existing unbound historical quest profiles retain their hashes and paths.
All 345 selected core/persistence/server tests (48 service skips), 18 actual owned
PostgreSQL journal contracts, formatting and strict workspace/all-target Clippy
pass; durable bag/journal/XP/receipt hashes match after database restart.
Preserve `build/quest-item-storage-qualified-v1-20261103`.
[Exact evidence and pending live work](../gameplay/QUEST_ITEM_OBJECTIVES.md).
SQL authorization/removal fixtures are synthetic. Live World/manifest item
admission remains closed; owner publication, destruction, repeatable loot and
normal encrypted/native item flows are pending. Latest playable remains the area
client. No save migration or new full-workspace/GPU/Windows claim. Local only.

Reversible item-quest core/codec prerequisite qualified locally, 3 November 2026:
P3-05 / P3-11 / P3-15: quest schema 3 adds explicit possession requirements and
consume-on-turn-in flags in an all-required final stage. Current holdings can
change Ready back to Active while permanent facts remain. Pure turn-in rechecks
current bags, prepares consumption/completion and recalculates other quests
sharing the materials. Completed quests stay completed.
All 335 core tests, nine codec checks, 72 authoring-tool checks, formatting and
strict workspace/all-target Clippy pass. Preserve
`build/quest-item-journal-qualified-v1-20261103`.
[Behavior, evidence and pending live work](../gameplay/QUEST_ITEM_OBJECTIVES.md).
Normal World/manifest admission still refuses unbound item quests. No new item
SQL transaction, deletion UI, repeatable loot, encrypted/native item quest,
save migration or full-workspace claim. Area client remains the latest playable.
Changes stay local; storage/ownership integration is next.

Quest-item possession/consumption prerequisite qualified locally, 3 November 2026:
P3-05 / P3-09 / P3-11 / P3-15: checked backpack requirements count all stacks,
preserve totals across split/merge, distinguish kept from consumed requirements
and prepare all-or-nothing consumption against the supplied current bag.
All 327 core tests, seven new requirement cases, formatting and denied-warning
workspace/all-target Clippy pass. Preserve
`build/quest-item-possession-qualified-v1-20261103`.
[User semantics, pinned Classic-emulator evidence and remaining work](../gameplay/QUEST_ITEM_OBJECTIVES.md).
This pure helper is not live quest progress, item deletion, repeatable loot or
a SQL reward transaction. The area client remains the latest native playable.
Reversible item objectives, synchronized storage/owner publication and real
wolf-pelt loot/split/delete/reloot/turn-in are pending. Changes stay local.

Reach-area quest normal client qualified locally, 3 November 2026:
P3-02 / P3-11 / P3-12 / P3-15 / initial P3-16: opt-in manifest 16 binds static
metric volumes to exact quest/XP content. Current alive authoritative feet
produce bounded stage-scoped batches; the retained owner commits all changed
quests and replay receipts before private publication. Overlapping multi-goal
batches now preserve monotonic journal heads above every contained revision.
All 1,169 workspace tests / 54 service skips, 51 manifest / 36 launcher checks,
14 actual PostgreSQL journal contracts, formatting and strict all-target Clippy
pass. Normal unmodified data/native OS controls complete the original two quests
plus the overlook (about 134 m west), return and turn in: head 16 / 150 XP.
Database restart/rejoin preserves all three completions, six actions and ten
event receipts. Two native starts have zero GPU diagnostics on Linux RX 7900 XTX
/ RADV Vulkan / Mesa 26.2.6. Preserve
`build/quest-reach-client-qualified-v1-20261103`.
[Exact semantics, proof and limits](../gameplay/QUEST_REACH_AREAS.md).
Earlier schema-15 content/playables remain; no save migration, runtime packs,
native Windows, FPS benchmark or MMO-capacity claim. All changes local.
Next: user-requested possession-based item quests; splitting remains allowed.

Reach-area queue/encrypted prerequisite qualified locally, 3 November 2026:
P3-11 / P3-15 / initial P3-16: fixed-step authority reserves one bounded owner
slot before sampling a typed stage-bound area batch. Full queues preserve retry;
unchanged batches do not repeat while commit is pending. The retained server
owner uses the qualified storage helper and publishes only committed views.
All 354 network-library tests, formatting and strict workspace/all-target Clippy
pass. New encrypted two-client delay/loss/duplicate cases at 20/30/60 Hz advance
one batch per stage, keep the other journal private and award XP only at turn-in.
Those encrypted cases use an explicit in-memory commit fixture; PostgreSQL was
qualified separately. The combined native/SQL path is still pending.
Preserve `build/quest-reach-owner-qualified-v1-20261103`.
[Evidence and remaining normal-launch/native work](../gameplay/QUEST_REACH_AREAS.md).
No normal manifest area role, native area quest, save migration or new full
workspace/GPU/Windows/capacity claim. Changes remain local.

Reach-area storage/worker prerequisite qualified locally, 3 November 2026:
P3-02 / P3-11 / P3-15 / initial P3-16: area-aware persistence binds exact profile
bytes, stage-scoped observations and domain-separated replay receipts. All
affected quests and their receipt commit atomically; accepted jobs survive a
dropped response and worker shutdown. Area evidence grants no XP; normal turn-in
remains the reward transaction. Thirteen actual owned PostgreSQL journal
contracts pass, including three new area cases, plus four non-SQL checks,
formatting and strict workspace/all-target Clippy. Durable table hashes match
across an actual database restart with fsync/synchronous_commit/full_page_writes.
Preserve `build/quest-reach-store-qualified-v1-20261103`.
[Exact proof and pending owner/native integration](../gameplay/QUEST_REACH_AREAS.md).
Trusted SQL observations are synthetic; no encrypted/native area credit,
manifest installation, save migration or new full-workspace/GPU claim. Local only.

Reach-area World adapter qualified locally, 3 November 2026:
P3-11 / P3-12 / P3-15 / initial P3-16: opt-in exact-area-byte quest profiles
validate selectors, installed namespaces and continental bounds. Samples use
current alive authoritative capsule feet, current World/actor binding and ready
collision coverage, with no client position argument or simulation I/O.
All 319 core / 352 network-library tests, 67 authoring-tool checks, formatting and
strict workspace/all-target Clippy pass; five new authority cases include
20/30/60-Hz predicate fixtures and dead-life exclusion. Preserve
`build/quest-reach-world-qualified-v1-20261103`.
[Evidence and remaining durable/live work](../gameplay/QUEST_REACH_AREAS.md).
The immediately preceding full workspace passed 1,160 tests / 50 service skips;
this checkpoint does not claim a new full-workspace or GPU/native run.
Normal manifests still refuse area content; no durable area credit, save
migration or new Windows/capacity claim. Changes remain local.

Reach-area pure proposal prerequisite qualified locally, 3 November 2026:
P3-11 / P3-12 / P3-15 / initial P3-16: schema 2 adds count-one area selectors;
stage-scoped batches cannot credit later stages or later acceptances. Overlap,
quorums, delayed same-stage credit, 128-goal bounds and saved-count round trips
pass. Compiler selects the minimum schema; review detects selector changes.
All 1,160 workspace tests / 50 skips, 319 core tests, 66 authoring-tool checks,
formatting and strict workspace/all-target Clippy pass. Preserve
`build/quest-reach-stage-qualified-v1-20261103`.
[Semantics and pending live integration](../gameplay/QUEST_REACH_AREAS.md).
Normal World/manifest admission explicitly refuses unsupported area objectives.
No live area credit, runtime pack loading, migration, new GPU or Windows claim.
Normal playable remains directional v1; all changes remain local.

Reach-area geometry prerequisite qualified locally, 3 November 2026:
P3-11 / P3-12 / P3-15 / initial P3-16: strict finite XYZ volumes use checked
global metres, inclusive faces and bounded inputs; no renderer/physics/streaming
is created. All 310 core tests, six actual CLI cases, formatting and strict
workspace/all-target Clippy pass. Preserve
`build/quest-reach-area-geometry-qualified-v1-20261103`.
[Exact semantics, evidence and pending stage-bound/live work](../gameplay/QUEST_REACH_AREAS.md).
This is geometry only: quest schema 1 and its budgets remain, with no World area
credit, runtime packs, save migration or new GPU/Windows/capacity claim.
The qualified directional playable remains available; story IDs are untouched.

Classic directional locomotion runtime qualified locally, 3 November 2026:
P2-09 / P3-08 / P2-05: optional eight-way walking/running uses displayed manual
heading and checked global motion; backward run selects RunBack. Phase continuity,
standard Bevy finger/strike masks and death/jump priorities pass local/remote
native source-pose checks. All 1,145 workspace tests / 50 skips, 144 client tests,
formatting and strict all-target Clippy pass. Seven final native client starts
pass: two-account animation/life fixture, new-art ultrawide controls, and normal
unmodified quests/database restart/rejoin with both new art (1920) and old-art
fallback (720p). Normal new-art W traversal covers 207.9 m, streamed retirement
and an origin change. Zero GPU diagnostics on Linux RX 7900 XTX / RADV.
Preserve `build/classic-directional-client-qualified-v1-20261103`.
[Exact art/mapping/fixture scope, proof and remaining work](../client/CLASSIC_DIRECTIONAL_LOCOMOTION.md).
Crossfades/stride tuning and the existing skin-preview limitation remain.
Earlier checkpoints unchanged; local only, no native Windows/MMO-capacity claim.

Directional locomotion asset prerequisite qualified, 3 November 2026:
P2-09 / P3-08 / P2-05: separate 22-clip POLYGON asset retains all eight original
clips, skin, weights, binds, palette and sword sockets. Independent 702-frame
source comparison and 640 retained pose samples per artifact pass, with zero
retained matrix difference. Thirteen Python checks and standard glTF validation
pass. Fourteen native clip inspections have active Khronos validation and zero
GPU diagnostics on Linux RX 7900 XTX / RADV. The existing 8.8 mm four-weight
preview limitation remains; no production-fidelity claim.
Preserve `build/classic-directional-art-qualified-v1-20261103`.
[Asset proof and pending runtime adoption](../client/CLASSIC_DIRECTIONAL_LOCOMOTION.md).
Rust is unchanged from ground-v3; live directional selection is next. Local only.

Classic ground movement v3 qualified locally, 3 November 2026:
P2-04 / P2-05 / P2-07 / P2-09 / P2-11: shared authority/prediction uses
data-bound 7 m/s run, 4.5 m/s backward run and 2.5 m/s walk; schema-2 controls
default to run with NumpadDivide walk/run toggle, removing Classic Shift boost.
All 1,139 workspace tests / 50 skips, 138 client tests, 35 launcher/bundle checks,
formatting and strict all-target Clippy pass. Three native resolutions pass all
27 measured speed checks; a separate normal unmodified wolf/quest run and
database-restart rejoin preserve head 13 / 125 XP, followed by 207.7 m of normal
W traversal through streamed chunks and an origin change. Five final native
starts have zero GPU diagnostics on Linux RX 7900 XTX / RADV. Preserve
`build/classic-ground-client-qualified-v1-20261103`.
[Exact mapping, source uncertainty, compatibility and evidence](../gameplay/CLASSIC_GROUND_MOVEMENT.md).
Earlier checkpoints unchanged; local only, no native Windows/MMO-capacity claim.

Local minimap traversal follow-up qualified, 3 November 2026:
P2-14 / P3-13: retained no-facing arrow now reads displayed character rotation;
Classic controls and gameplay remain unchanged. Actual normal W movement walks
208.3 m through three chunk owners and a render-origin change after OIDC/
PostgreSQL restart/rejoin, preserving head 13 / 125 XP. A separate explicit 32x
development-ticket run crosses the 16-km extent: 125 total origin changes,
62 independently sampled origins, bounded terrain retirement and correct dark
world edge. All 1,134 workspace tests (50 skips), 136 client / two checker tests,
formatting and strict all-target Clippy pass. Five final native starts have zero
GPU diagnostics on Linux RX 7900 XTX / RADV; normal UI checks retain all three
supported resolutions. Preserve
`build/minimap-traversal-client-qualified-v1-20261103`.
[Exact normal/accelerated scopes and measurement corrections](../client/MINIMAP.md).
Earlier checkpoints remain unchanged; local only, no native Windows/MMO-capacity claim.

Initial local minimap qualified, 3 November 2026:
P2-14 / P3-13: standard Bevy north-up local map, resident-mesh height sampling,
checked global projection, manual player heading and committed guide/quest icons.
Two fixed images use 17 KiB; no new camera, terrain read or residency request.
Health/mana and backpack layout remain usable at all three supported sizes.
All 1,133 workspace tests (50 skips), 135 client tests, fmt and all-target
denied-warning Clippy pass. Normal OIDC/PostgreSQL/native two-quest completion
and database-restart rejoin pass at 1280x720, 1920x1200 and 3440x1440 fullscreen:
four starts, zero GPU diagnostics. Visible map refresh leaves terrain reads and
residency unchanged; maximum raster 0.329 ms, active presentation mean
25.64–26.74 us on Linux RX 7900 XTX / RADV Vulkan. Preserve
`build/minimap-client-qualified-v1-20261103`.
[Exact Classic scope, measurements and remaining work](../client/MINIMAP.md). Local only;
no new native Windows/continent-crossing/population-capacity claim.

Local minimap implementation in progress, 3 November 2026:
P2-14 / P3-13: standard Bevy UI reads resident mesh grids into a bounded local
map, uses checked global projection/manual heading and reuses committed guide
filters. No terrain requests, extra camera or gameplay entitlement. Backpack
layout preserves right-side space. All 135 client tests, formatting and strict
all-target Clippy pass; optimized native layout/input/performance checks at the
three supported resolutions are next. [Scope](../client/MINIMAP.md).
The qualified connection-confirmation playable stays preserved. Local only.

Renet lost-initial-acknowledgement fix qualified, 3 November 2026:
P1-06 / P1-08 / P3-04 / P3-16: bounded encrypted NC01 confirmation precedes
World/account admission; Renet transport revision 1 leaves movement wire/Quinn
12 and library pins unchanged. Full workspace: 1,128 passes / 50 explicit skips;
two focused loss-policy checks, formatting and all-target denied-warning Clippy
pass. Final baseline/seeded-loss comparison passes 48 cases at 20/30/60 Hz,
including 24 reused endpoints, 60 dropped initial KeepAlives and 3,607 old-packet
replays. Retain the separate periodic-loss result: 46/48, with snapshot erasure
after successful Welcome. Normal OIDC/PostgreSQL/native quests and database
restart/rejoin pass (head 13 / 125 XP); two 1920x1200 starts have zero GPU
diagnostics on Linux RX 7900 XTX / RADV Vulkan. Preserve
`build/connection-confirmation-client-qualified-v1-20261103`.
[Implementation, exact evidence and loss limitations](../networking/RENET_CONNECTION_CONFIRMATION.md).
No native Windows/population/universal-loss-recovery claim. Local only.

Read-only quest update review qualified, 3 November 2026:
P3-11 / P3-15: compare two validated closed executable catalogues by stable IDs,
versions, exact hashes and review-only gameplay fingerprints. Distinguish rule,
presentation/layout and version changes; report missing bumps/regressions without
copying narrative text. Inputs are never rewritten; no save compatibility,
World-reference admission or automatic migration claim. Seven review checks and
all 65 authoring-example checks pass, along with formatting/all-target Clippy.
Actual built CLI proves deterministic hashes/output, input preservation and
unsupported/oversized refusal. Preserve
`build/quest-update-review-qualified-v1-20261103`. Normal schema-15 playable is
unchanged; its earlier 1,123-test/native qualification remains the runtime
baseline. [Workflow and limits](../gameplay/QUEST_PACK_AUTHORING.md). Local only.

Normal public player death/fresh-life presentation qualified, 3 November 2026:
P3-04 / P3-14 / P3-16: schema-15 matched normal CLI/bundle, public visual life
roster and standard Bevy remote Death/fresh-life reset, with life-aware pose
reset and owner-private controls/vitals retained. Actual two-account native
observer sees a finished corpse in view (52 changing Death bones), then fresh
generation/pose; it stays at 100 HP with no private incoming windup/target. Owner
live casting is verified, then dead movement/new casts are blocked. Unmodified
quest completion and PostgreSQL restart/rejoin pass: two quests, three kills,
head 13 / 125 XP, no duplicate rewards. All 1,123 workspace tests (50 skips),
131 client / 47 validator / 35 Python checks, formatting and all-target Clippy
pass. Three final native runs at 1920x1200 have zero GPU diagnostics on Linux
RX 7900 XTX / RADV Vulkan. Preserve `build/avatar-life-client-qualified-v1-20261103`.
Older bundles remain unchanged. [Exact scope and endpoint limitation](../client/PUBLIC_AVATAR_LIFE.md).
Synthetic PID-bound X11 input; no native Windows/population/Classic corpse-run
claim. All changes remain local.

Public avatar lifecycle transport qualified, 3 November 2026:
P3-04 / P3-14 / P3-16: shared bounded priority reliable channel, readiness gate,
full roster/changed-lifecycle publication, private-vitals separation and explicit
queue/upload/profile refusal. Actual encrypted observer sees death/respawn,
leave and fresh-endpoint rejoin under impairment at 20/30/60 Hz; old encrypted
traffic cannot restore the former life. Separate two-peer NPC/AV coexistence
passes at all three rates. All 670 network tests (ten skips), formatting and
workspace/all-target denied-warning Clippy pass. Preserve
`build/avatar-life-runtime-qualified-v1-20261103`. Normal CLI/bundle/remote Bevy
adoption remains next; normal schema-14 public-NPC playable is unchanged.
[Scope, replay proof and same-endpoint limitation](../client/PUBLIC_AVATAR_LIFE.md).
Trusted development profiles/synthetic ports; no new native/SQL/OIDC/Windows or
population-capacity claim. All changes remain local.

Public avatar life observation/codec prerequisite qualified, 3 November 2026:
P3-04 / P3-14 / P3-16: explicit pre-admission World/profile and bounded AV01
actor/life/alive-dead roster; no health, damage or respawn-control fields. Nine
focused wire/World checks cover actual death/respawn at 20/30/60 Hz, the bounded
connected set, stale/invalid data and unavailable authority. All 664 network
tests (ten skips), formatting and workspace/all-target denied-warning Clippy
pass. Preserve `build/avatar-life-codec-qualified-v1-20261103`. Public transport,
normal version and remote Bevy adoption remain next. Latest normal playable is
public-NPC schema 14, unchanged. [Scope](../client/PUBLIC_AVATAR_LIFE.md). Local only; no
new native/SQL/OIDC/Windows/population claim.

Normal public NPC attack presentation qualified, 3 November 2026:
P3-07 / P3-14 / P4-08: schema-14 exact-byte bundle and matching normal CLI identities
adopt the priority public timing stream with standard Bevy wolf clips and actual
victim facing. Native two-account observer stays at 100 HP, receives no private
incoming windup, keeps no target selected and renders remote-victim attacks.
Unmodified-wolf normal quest completion and database-restart rejoin also pass:
two quests, three kills, head 13 and 125 XP, no duplicate rewards. All 1,106
workspace tests (50 skips), 129 client / 46 validator / 34 Python checks,
formatting and all-target denied-warning Clippy pass. Three successful native
runs at 1920x1200 have zero GPU diagnostics on Linux RX 7900 XTX / RADV Vulkan.
Preserve `build/creature-attack-client-qualified-v1-20261103`; older bundles remain
unchanged. [Exact scope and evidence](../client/PUBLIC_CREATURE_ATTACKS.md). Synthetic
PID-bound X11 input; no native Windows or population-capacity claim. Local only.

Public NPC attack transport qualified, 3 November 2026:
P3-07 / P3-14 / P4-08: optional 8-KiB reliable priority channel, accepted-readiness
publication gate, exact profile/rate checks and bounded 16-event presentation
handoff. Actual encrypted victim/observer peers agree on windup/cancel/transfer
at 20/30/60 Hz under loss, jitter, duplication and reordering; incoming strikes
and vitals remain private. Four additional boundary checks cover full queues,
readiness and forged uploads on both channels. All 655 network tests (ten skips),
formatting and workspace/all-target denied-warning Clippy pass. Preserve
`build/creature-attack-runtime-qualified-v1-20261103`. Normal CLI/bundle/Bevy
adoption remains next; threat v2 playable is unchanged. [Scope](../client/PUBLIC_CREATURE_ATTACKS.md).
Synthetic admission/inventory ports; no native/SQL/OIDC/Windows/capacity claim.
All changes remain local.

Public NPC timing observation/codec prerequisite qualified, 3 November 2026:
P3-07 / P3-14 / P4-08: explicit pre-admission World profile/hash, read-only NPC
windup observation and strict 62/86-byte NA01 contract. No health/damage/outcome
or private player-life generation fields. Ten focused cases cover owner/observer,
transfer/cancel/death/respawn, malformed/stale/expired frames and 20/30/60 Hz.
All 650 network tests (ten skips), formatting and all-target Clippy pass. Preserve
`build/creature-attack-codec-qualified-v1-20261103`. Actual reliable public
replication, optional normal adoption and Bevy bystander animation remain next;
normal threat v2 playable is unchanged. [Scope](../client/PUBLIC_CREATURE_ATTACKS.md).
Local only; no new native/Windows/population claim.

Closed quest-subset authoring handoff qualified, 3 November 2026:
P3-11 / P3-15: deterministic compiler includes every transitive prerequisite,
preserves definition IDs/versions/behavior and revalidates the closed runtime
catalogue. Refuses 32-quest/512-objective/64-KiB overflow rather than truncating.
Explicit `--compile-selection` emits catalogue bytes plus source/selection/output
hashes; inputs stay unchanged. Actual compiled output passes normal schema-13
manifest validation, while an uninstalled guide correctly refuses admission.
All 1,089 workspace tests (50 skips), 304 core, 45 gameplay-validator and 11
authoring-tool checks, formatting and all-target Clippy pass. Preserve
`build/quest-compile-qualified-v1-20261103`. [Workflow](../gameplay/QUEST_PACK_AUTHORING.md).
No runtime pack loader, history expansion, automatic migration or normal content
replacement. Latest normal playable remains threat v2; changes stay local.

Offline quest pack/index workflow qualified, 3 November 2026:
P3-11 / P3-15: strict contained JSON index, bounded regular-file reads, global
IDs/prerequisites and exact hash report. Typed diagnostics identify files/IDs;
no narrative dump or source mutation. Seven core registry / seven file checks,
all 297 core and 44 existing gameplay-validator checks, formatting and Clippy
pass. Actual compiled CLI success/refusal and read-only hashes pass. Both example
validators are configured in Linux/Windows CI; only local Linux execution is
claimed. [Authoring workflow](../gameplay/QUEST_PACK_AUTHORING.md). Preserve
`build/quest-registry-cli-qualified-v1-20261103`. Runtime pack loading, history/
migration and world-reference admission are separate; normal playable unchanged.
Local only; next is a bounded reviewed subset handoff to the closed catalogue.

Offline quest pack-registry prerequisite qualified, 3 November 2026:
P3-11 / P3-15: bounded pure Registry validates global definition IDs, cross-pack
prerequisites/cycles and target aliases across up to 32 executable packs (2 MiB,
1,024 quests under current development bounds). Six new checks include a full
padded chain; all 296 core tests, formatting and all-target denied-warning Clippy
pass. Live `Catalog::from_json` stays closed/local; Registry exposes no Catalog
for journal loading. No runtime, save-history or migration change. Preserve
`build/quest-registry-core-qualified-v1-20261103`; normal playable remains the
schema-13 threat v2 checkpoint. Offline file/index validation is next. Local only.

Unmodified wolf/threat regression qualified, 3 November 2026:
P3-07 / P4-08: actual normal schema-13 OIDC/PostgreSQL/native flow also passes
with unchanged wolf perception, speed and retaliation profiles. Two quests,
three kills, head 13 and 125 XP survive a database process restart/rejoin; no
player death, zero GPU diagnostics. Fresh threat counters show 22 resolved facts,
300 actual HP lost and three clears; rejoin records none. A new actual World
passive body-pull case passes at 20/30/60 Hz: zero damage threat, no tag claim and
real retaliation. All 66 affected authority tests, formatting and all-target
Clippy pass; the 1,074-test workspace baseline is inherited with only test-helper
changes plus this case. Preserve `build/creature-threat-client-qualified-v2-20261103`.
Linux RX 7900 XTX / RADV Vulkan; native 1920x1200, synthetic OS input. Services
stopped; no Windows or population-capacity claim. All changes remain local.

Normal damage-threat playable qualified, 3 November 2026:
P3-07 / P4-08: schema-13 canonical journal/threat bundle, exact-byte launcher
snapshot and explicit server/client identity wiring pass normal OIDC/PostgreSQL
native completion and database-restart rejoin at 1920x1200. Fresh state has two
completed quests, head 13 and 125 XP; three kills commit 300 actual HP lost and
clear threat three times. Rejoin adds no progress/reward/damage. Both runs have
zero GPU diagnostics on Linux RX 7900 XTX / RADV Vulkan / Mesa 26.2.6 (fresh-run
adapter capture). The private combat fixture remains explicit; two-peer victim
transfer has separate impaired 20/30/60 Hz proof. Final workspace 1,074 tests pass
(50 ignored), plus 44 validator / 127 client / 33 Python checks, formatting and
all-target denied-warning Clippy. Preserve
`build/creature-threat-client-qualified-v1-20261103` and prior playables. Older
bundles/bare launcher stay unchanged. General/group/healing threat, streamed NPC
navigation, production capacity and Windows remain open. All changes stay local.

Normal creature threat adoption in progress, 3 November 2026:
P3-07 / P4-08: schema-13 canonical journal/threat bundle, exact-byte launcher
snapshot and explicit server/client `--creature-threat` identity wiring are
implemented. 44 validator, 127 client and 33 Python handoff checks pass, plus
formatting and workspace/all-target denied-warning Clippy. Optimized build and
normal OIDC/PostgreSQL native regression are pending. Preserve both qualified
threat World/runtime checkpoints and the schema-12 repeat-choice playable.
No new normal playable/native adoption claim yet. Changes stay local.

Encrypted creature threat competition qualified, 3 November 2026:
P3-07 / P4-08: two actual encrypted peers at 20/30/60 Hz under packet loss,
duplication and reordering observe victim transfer, old-windup cancellation and
new retaliation. Public outgoing results agree; incoming strikes remain private.
Damage threat matches actual NPC health lost; relay overflow is zero. Formatting,
all-target denied-warning Clippy and the three-rate test pass. Preserve
`build/creature-threat-runtime-qualified-v1-20261103`; ordinary schema-12 quest
playable is unchanged. Next is explicit versioned CLI/bundle/native adoption.
Synthetic admission/inventory ports; no new SQL/OIDC/native/capacity claim. Local.

Creature threat World adapter qualified, 3 November 2026:
P3-07 / P4-08: opt-in committed-health-loss threat, current metric reach,
prepared victim transfer, old-windup/path invalidation, retained membership and
independent tag ownership. Ten World and two transfer/path checks pass; full
workspace 1,071 tests pass (50 ignored), followed by two additional focused cases.
Formatting/all-target denied-warning Clippy pass. Fixed same-frame Return/death
cleanup. Preserve `build/creature-threat-world-qualified-v1-20261103`; latest normal
playable stays `build/quest-journal-repeat-qualified-v1-20261103`. Actual encrypted
competition and normal CLI/manifest/native adoption remain next. Local only.
[Scope and evidence](../gameplay/CREATURE_THREAT.md).

Repeated NPC interaction qualified, 3 November 2026:
P2-14 / P3-11 / P3-12: standard Bevy click-on-release now also handles shared
NPC dialogue choices. Actual 1920x1200 normal OIDC/SQL native input repeats the
same choice twice before acceptance, then completes both quests normally and
rejoins after a database restart. The two earlier conversations grant no quest
credit or XP; final state has head 13, nine events, four actions and 125 XP.
127 client tests, formatting, all-target denied-warning Clippy and two native
runs pass; GPU diagnostics are zero. Prior wide/small layout proof is inherited
unchanged. The private combat fixture remains explicit. Preserve
`build/quest-journal-repeat-qualified-v1-20261103`; all work stays local.

Expanded journal playable qualified, 3 November 2026:
P2-14 / P3-02 / P3-11 / P3-12 / P3-15: schema-12 canonical bundle,
authenticated World/owner wiring, standard Bevy journal/actions and aggregated
markers pass 127 client / 41 validator / 31 Python checks, formatting and
workspace/all-target denied-warning Clippy. Five normal OIDC/PostgreSQL native
runs cover fresh completion at 1920x1200, 3440x1440 fullscreen and 1280x720, plus
two post-database-restart rejoins. Each fresh character completes both quests:
three kills, four semantic choices, four durable actions, seven events, head 11
and 125 XP. No extra offers/rewards on rejoin; GPU diagnostics are zero on Linux
RX 7900 XTX / RADV Vulkan / Mesa 26.2.6, connected display. The private combat
fixture reduces perception/speed/retaliation policy damage; quest/reward data are
unchanged. The 1,057-test runtime and 40-contract SQL baselines are inherited.
Preserve `build/quest-journal-client-qualified-v1-20261103` and the schema-11
playable. Bare launcher stays a walking sandbox; the new bundle is explicit.
No production campaign-scale, physical-input hardware or Windows claim. Local.

Normal expanded-journal adoption in progress, 3 November 2026:
P2-14 / P3-02 / P3-11 / P3-12 / P3-15: schema-12 canonical content bundle,
authenticated CLI/owner wiring, standard Bevy journal/NPC actions and committed
marker aggregation are implemented as an explicit mode. All 127 client, 41
validator and 31 Python handoff tests pass; formatting and all-target denied-
warning Clippy pass. Optimized build and owned native acceptance are pending.
No new playable/default adoption claim yet. Preserve the schema-11 playable and
`build/quest-journal-runtime-qualified-v1-20261103`. Changes stay local.

Expanded journal transport qualified, 3 November 2026:
P1-06 / P1-08 / P3-11 / P3-12: installed World/owner identity, bounded
semantic/atomic-kill routing and private reliable state/action dispatch pass
1,057 workspace tests (50 ignored), formatting and workspace/all-target
denied-warning Clippy. Fifteen focused checks include two encrypted peers with
measured loss/duplication/reordering at 20/30/60 Hz and a no-kill-XP 30-Hz case.
Transport uses a synthetic commit adapter; actual OIDC/SQL retirement also passes
separately. The 40 SQL contracts/restart proof are inherited unchanged from the
kill checkpoint. Preserve `build/quest-journal-runtime-qualified-v1-20261103`.
Normal manifest/CLI/UI and combined native/durable acceptance remain open.
Services are stopped; all changes remain local.

Original kill routing qualified, 3 November 2026:
P3-02 / P3-10 / P3-11 / P3-12: original victim-life facts now use the bounded
journal router, retained owner and shared critical worker's atomic optional-XP
transaction. All 1,050 workspace tests pass (50 ignored; 40 SQL contracts
executed explicitly), formatting and workspace/all-target denied-warning Clippy.
Actual OIDC/SQL logout/reconnect preserves command replies and grants kill XP
once; new atomic journal/receipt fixtures survive database process restart.
Preserve `build/quest-journal-kill-qualified-v1-20261103`. Normal World profile,
UDP journal/client and native adoption remain open. Changes remain local.

Stopped safely at the user's request, 2 November 2026:
The [expanded quest action/router and optional-XP kill Store](../gameplay/QUEST_ENGINE.md)
prerequisites are qualified locally. All 290 core, eight codec, eight focused
World/router and one competing-player credit/routing check pass, plus all 39
owned PostgreSQL contracts, formatting and workspace/all-target denied-warning
Clippy. Test services are shut down. Commit `4ceff46` is pushed; the later action
and atomic-kill slice remains local. Preserve
`build/quest-journal-atomic-qualified-v1-20261102`. Normal runtime/client adoption
remains open; legacy playable is unchanged. Resume with original victim-life
facts through the bounded worker/router, then encrypted/client/native acceptance.
No further implementation is authorized until the user resumes.

Quest action codec/router prerequisite qualified, 2 November 2026:
P1-06 / P1-08 / P3-11 / P3-12: [QK01/QP01 action boundaries](../gameplay/QUEST_ENGINE.md)
use 110-byte requests and 94-byte replies, carrying explicit actor/NPC/profile,
original intent and painted quest revision. Eight codec and eight focused World/
router checks pass, formatting and workspace/all-target denied-warning Clippy.
One pending command shares the event producer sequence; success waits for a
matching committed owner result. Channel tests use synthetic owner views; normal
UDP/client adoption remains open. Before replacement, preserve configured kill XP
and journal-event atomicity while retaining quest-only events without XP recipes.

Compact quest observation prerequisite qualified, 2 November 2026:
P1-08 / P3-11 / P3-15: [QJ01 journal snapshots](../gameplay/QUEST_ENGINE.md) encode the
current full development maximum in 925 bytes, retaining the existing 8-KiB
reliable channel budget. Five codec checks, all 290 core tests, formatting and
workspace/all-target denied-warning Clippy pass. Typed reconstruction validates
logical state; successor checks preserve completion/history and reject rollback.
Actual OIDC/ticket/SQL owner tests also confirm later events preserve the latest
command reply through logout. This is an unadopted snapshot codec, not new client
journal UI or live request support. Next: action codec and runtime/client adoption.

Explicit quest routing adapter qualified, 2 November 2026:
P3-02 / P3-11 / P3-12: [World-to-owner reservation](../gameplay/QUEST_ENGINE.md) refuses
full/closed/uninitialized owners before a semantic choice changes dialogue.
Kill routing reserves the whole recipient batch before sending and preserves
original IDs/sequence on refusal. Eight focused World/channel checks, all 290
core tests, formatting and workspace/all-target denied-warning Clippy pass.
Actual OIDC/ticket/SQL retirement is repeated and verifies Store/network exact
catalogue identity agreement. World routing tests use explicit synthetic owner
views, separate from the actual durable-owner proof. Normal runtime request
adoption, private journal codec/UI and combined native acceptance remain open.

Expanded quest World adapters qualified, 2 November 2026:
P3-11 / P3-12 / P3-15: [installed references and trusted occurrences](../gameplay/QUEST_ENGINE.md)
pass seven new focused checks, including 20/30/60-Hz semantic choices and actual
competing-player kill credit without XP configuration. Missing contacts/actions/
creatures refuse; stale/out-of-range/foreign-World input yields no occurrence.
6 existing core dialogue and 7 existing World dialogue checks also pass;
formatting and workspace/all-target denied-warning Clippy pass. This explicit API
is not routed through the normal runtime yet. Retain the qualified owner and
schema-11 playable. Next: bounded World-to-owner routing and private journal
transport/UI, with separate durable/encrypted/native acceptance.

Multi-quest retained owner qualified, 2 November 2026:
P3-02 / P3-11 / P3-12 / initial P3-16: [expanded journal ownership](../gameplay/QUEST_ENGINE.md)
now shares the existing character-bound progression FIFO and retirement gate.
Actual OIDC, encrypted tickets and owned SQL prove logout retains accepted
acceptance/events/turn-in/prerequisite work, reconnect waits, and retries add no
XP. Read-only admission checks exact journal identity. All 1,072 workspace tests
pass (46 skipped; 36 SQL contracts then executed explicitly); formatting and
workspace/all-target denied-warning Clippy pass. Normal World semantic events,
combat credit routing, journal transport/client and native adoption remain open.
Legacy schema-11 playable is preserved. Production catalogue/registry and saved
completion-history scaling remain planned, not a permanent 32-quest limit.

Journal worker prerequisite qualified, 2 November 2026:
P3-02 / P3-11 / P3-12 / initial P3-16: [bounded journal jobs](../gameplay/QUEST_ENGINE.md)
use the shared 16-slot critical FIFO, retain accepted journal mutations after
response cancellation, and drain accepted work on graceful worker shutdown.
Five journal / 35 total owned SQL contracts pass, including lock-delayed
acknowledgement, saturation, cancelled answers, completion XP and prior process
restart checks. Formatting and workspace/all-target denied-warning Clippy pass.
World/character retirement, transport/UI and native adoption remain separate.
Production catalogue scale is planned as validated content packs/registry with
cross-pack prerequisites, version compatibility and completed-quest history;
current development bounds remain. Legacy playable is preserved.

Multi-quest persistence prerequisite qualified, 2 November 2026:
P3-02 / P3-11 / P3-12 / P3-15 / initial P3-16: [per-quest durable journals](../gameplay/QUEST_ENGINE.md)
pass four new and thirty legacy owned PostgreSQL contracts (34 total), exact
snapshot/receipt/XP restart checks, atomic completion rollback and a lock barrier.
Events are independent of XP kill recipes and deduplicate per character across
all affected quests. Legacy data is preserved. All 290 core / 641 network (ten
skips) / 123 client / five persistence unit tests, formatting and workspace/
all-target denied-warning Clippy pass. Ordinary Cargo's 34 ignored SQL tests were
executed explicitly in the owned runner. Preserve
`build/quest-journal-store-qualified-v1-20261102` (759 source files). Live World,
owner queues, transport/UI and native adoption remain separate; current playable
is still the schema-11 reset checkpoint. Next: bounded retained owner integration,
then World-authorized semantic events. Concurrent story documents remain planning
material with unresolved production IDs. Commit/push authorized by the user.

Multi-quest journal pure prerequisite qualified, 2 November 2026:
P3-11 / P3-12 / P3-15 / initial P3-16: [bounded multi-quest proposals](../gameplay/QUEST_ENGINE.md)
pass seven journal checks and all 289 core tests, formatting and workspace/
all-target denied-warning Clippy. Prerequisites unlock on completed turn-in;
indexed kill/semantic interaction events respect stages, versions and independent
quest revisions. One occurrence never cascades to a later stage. Snapshot checks
refuse inconsistent progress. Completion returns a proposal only; durable event
receipts, rewards, World and native adoption remain separate. Preserve
`build/quest-journal-core-qualified-v1-20261102` (755 source files). Next: new
multi-quest SQL ownership/receipt tables, preserving the live legacy quest.
Changes remain local; the threat draft stays archived.

Quest catalogue prerequisite qualified, 2 November 2026:
P3-11 / P3-12 / P3-15 / initial P3-16: resumed with the user's authorization to
expand quests. The [versioned multi-quest catalogue](../gameplay/QUEST_ENGINE.md) and offline validator
pass seven focused checks, all 282 core tests, formatting and workspace/all-target
denied-warning Clippy. Two development quests cover prerequisite links, ordered
stages and distinct NPC/kill selectors. This is pure offline code, not a new live
journal or persistence migration. Preserve `build/quest-catalog-qualified-v1-20261102`
(753 source files). The schema-11 playable remains preserved; the threat World
draft stays archived. Next: bounded multi-quest progress proposals, then separate
authority/SQL/transport/native acceptance. Changes remain local.

Creature victim-transfer prerequisites qualified, 2 November 2026:
P3-07 / P4-08: [authority-only transfer hooks](../gameplay/CREATURE_THREAT.md) pass six new
checks and all 275 core tests, formatting and workspace/all-target denied-warning
Clippy. Preserve leash anchor/deadline, cancel an old windup, retain recovery and
refuse invalid/late transfers atomically. These Theia hooks remain inactive in
normal World code. Preserve `build/creature-transfer-core-qualified-v1-20261102`
(748 source files). Next: prepare atomic World threat/pursuit/retaliation and
path-revision updates together. The schema-11 playable below remains qualified.
Changes stay local; no new live switching or network/native claim.

Creature threat arithmetic prerequisite qualified, 2 November 2026:
P3-07 / P4-08: [bounded damage-threat calculation](../gameplay/CREATURE_THREAT.md) passes ten
focused checks and all 269 core tests, formatting and workspace/all-target
denied-warning Clippy. Empirical 110%/130% thresholds retain explicit Theia
equality/tie/lifetime policies. This module is inactive in the live World; no
new victim-switching/native claim. Preserve
`build/creature-threat-core-qualified-v1-20261102`. The normal schema-11 reset
playable below remains qualified. Next: atomic opt-in World integration with
competing-player and encounter-lifecycle checks. Changes remain local.

Creature return-reset playable qualified, 2 November 2026:
P2-14 / P3-07 / P3-06 / P4-08: [normal schema-11 reset adoption](../gameplay/CREATURE_RETURN_RESET.md)
binds twenty-two exact-byte roles. 259 core / 641 network (ten skips) / 123 client /
49 Python tests, formatting, workspace/all-target denied-warning Clippy and release
pass. Seven normal OIDC/PostgreSQL native runs pass: passive 35-second melee,
controls/casting at three sizes and return/reacquire/kill at three sizes. Each
return run restores the same NPC from 89 to 100 HP, clears combat, reacquires and
later yields one durable XP grant and one training offer. Exactly one reset and
two acquisitions; no player death/life change. Passive contact has zero returns
and resets. GPU diagnostics and combat-event gaps are zero. Actual 1920x1200,
3440x1440 fullscreen and 1280x720 on Linux RX 7900 XTX / RADV Vulkan / Mesa 26.2.6,
connected display. Preserve `build/creature-reset-client-qualified-v1-20261102`
(744 source files) and earlier checkpoints. Injected status cleanup and two-peer
impaired UDP have separate headless evidence. No native DoT, loot consumption,
party, Windows or MMO-capacity claim. Next: bounded threat/target transfer before
population expansion. Changes are local; entries below are historical.

Creature return-reset transport qualified, 2 November 2026:
P3-07 / P3-06 / P4-08: [encrypted movement/reset observations](../gameplay/CREATURE_RETURN_RESET.md) pass
at 20/30/60 Hz with two real peers under delay, jitter, loss, duplication and
reordering. Moving away causes return and restores the same NPC to maximum
health, releases combat and preserves the player's life/movement stream. No
false death, respawn or award occurs. Explicit synthetic inventory and low-HP,
zero-avoidance fixtures apply; no OIDC/native/persistence claim is made here.
259 core / 639 network (ten skips) / 123 client tests, formatting and workspace/
all-target denied-warning Clippy pass. Preserve
`build/creature-reset-transport-qualified-v1-20261102` (743 source files).
Next: schema-11 normal bundle and native return/heal acceptance. The schema-10
playable checkpoint remains preserved. Changes are local.

Creature return-reset World qualified, 2 November 2026:
P3-07 / P3-06 / P4-08: [opt-in health/effect reset](../gameplay/CREATURE_RETURN_RESET.md) passes seven focused
World checks and 259 core / 638 network (ten skips) / 123 client tests, formatting
and workspace/all-target denied-warning Clippy. Living NPC health restores once
on Return/Blocked; target effects clear, membership/tag release and old projectile
contexts remain invalid. Death/respawn is separate. Multi-rate cases use
20/30/60 Hz; status cleanup uses an explicit trusted Registry injection because
the current typed catalogue has no DoT ability. Preserve
`build/creature-reset-world-qualified-v1-20261102`. New-profile encrypted
observation checks come next; no normal reset manifest/client adoption yet.
The schema-10 playable checkpoint below remains preserved. Changes are local.

Solo tag-owner playable checkpoint, 2 November 2026:
P2-14 / P3-04 / P3-09 / P3-10 / P3-11 / P4-08: [normal schema-10 adoption](../gameplay/CREATURE_CREDIT.md)
binds twenty-one exact-byte roles and authoritative solo tag-owner XP, accepted-
quest and training-offer recipients. 259 core / 631 network (ten skips) / 123
client / 47 Python tests, formatting, workspace/all-target denied-warning Clippy
and release pass. Seven normal OIDC/PostgreSQL native runs pass: controls/casting
and full fights at actual 1920x1200, 3440x1440 fullscreen and 1280x720, plus a
35-second passive check. Full fights have zero returns, one combat entry/exit,
one durable XP commit and one training offer. Passive contact has zero returns
and no outgoing attacks. GPU diagnostics and combat-event gaps are zero.
Linux AMD RX 7900 XTX / RADV Vulkan / Mesa 26.2.6, connected display.
Preserve `build/creature-credit-client-qualified-v1-20261102` and earlier builds.
Two-peer recipient routing and owned PostgreSQL restart/replay are separately
qualified below. Native cases are single-player; loot consumption, parties,
shared eligibility, native Windows and MMO capacity remain unqualified.
Next: bounded encounter threat/reset before population expansion. Changes are
local. Entries below record historical checkpoints and their stated limits.

Solo credit durability qualified, 2 November 2026:
P3-09 / P3-10 / P3-11 / P4-08: [public World plus owned PostgreSQL](../gameplay/CREATURE_CREDIT.md)
confirms first tag-owner XP 25 / accepted-quest count 1 / one training claim;
the final hitter receives 0 / 0 / 0. SQL locking prevents acknowledgement while
fixed simulation steps advance. Replays do not duplicate; wrong-character replay
refuses. Recipient state and receipts survive PostgreSQL process restart with
fsync/synchronous_commit/full_page_writes on. Explicit synthetic account,
unequipped/no-cost Arcane and trusted quest-acceptance fixtures are used.
Formatting, workspace/all-target denied-warning Clippy, one server test, build
and Python compile pass; 259 core / 628 network (ten skips) / 123 client results
are inherited unchanged. Preserve
`build/creature-credit-durable-qualified-v1-20261102`. No combined OIDC/native or
loot-consumption claim. Next: versioned normal manifest/launcher/client adoption.
Normal manifests still retain last-hit credit. Changes remain local.

Solo-recipient adapters qualified, 2 November 2026:
P3-09 / P3-10 / P3-11 / P4-08: [explicit schema-2 solo tag-owner credit](../gameplay/CREATURE_CREDIT.md)
passes six focused recipient checks and actual two-peer impaired encrypted UDP
at 20/30/60 Hz. All 259 core / 628 network (ten skips) / 123 client tests,
formatting and workspace/all-target denied-warning Clippy pass. Only the first
effective hitter receives XP/training-offer work; final hitters receive neither.
Queue routing is not COMMIT. Preserve
`build/creature-credit-recipient-qualified-v1-20261102`. Owned PostgreSQL/public
World acceptance follows. Normal manifests retain last-hit credit; party/shared
eligibility and general corpse loot remain separate. Changes are local.

Creature-credit World qualified, 2 November 2026:
P3-09 / P3-10 / P3-11 / P4-08: [opt-in first-effective-hit ownership](../gameplay/CREATURE_CREDIT.md)
passes twelve focused World checks and 258 core / 621 network (ten skips) /
123 client tests, formatting and workspace/all-target denied-warning Clippy.
Atomic ordinary/typed ability contributions, competing hitters, delayed spell
reset boundaries, disconnect and NPC/player life cases pass. These use explicit
fixtures at 20/30/60 Hz; no new-profile encrypted/durable or native claim.
Preserve `build/creature-credit-world-qualified-v1-20261102`. Normal rewards still
use last-hit credit. Next: versioned solo-recipient adapters and competing-player
durability; party/shared credit and per-corpse loot remain future work.
The normal playable checkpoint below remains preserved. Changes are local.

Creature-credit core prerequisite qualified, 2 November 2026:
P3-09 / P3-10 / P3-11 / P4-08: [bounded first-effective-hit ledger](../gameplay/CREATURE_CREDIT.md)
passes eight focused checks, all 258 core tests, formatting and workspace/all-target
denied-warning Clippy. Ownership and contribution facts are separate from future
XP/quest/loot eligibility and durability. Exact source/proof:
`build/creature-credit-core-qualified-v1-20261102`. This is inactive pure core;
normal rewards retain last-hit credit. Next: opt-in atomic World integration and
competing-player/reset tests. The playable checkpoint below remains preserved.

Normal combat-membership playable checkpoint, 2 November 2026:
P2-14 / P3-04 / P3-06 / P3-07: [normal PL02 adoption](../gameplay/COMBAT_MEMBERSHIP.md) adds a
schema-9 twenty-role bundle and an authoritative “In combat” / “Out of combat”
health-panel indicator. 250 core / 609 network (ten skips) / 123 client / 45 Python
checks, formatting, workspace/all-target denied-warning Clippy and release pass.
Seven normal OIDC/PostgreSQL native runs pass: controls/casting and full fights
at actual 1920x1200, 3440x1440 fullscreen and 1280x720, plus 35 seconds of passive
melee. Each fight enters and exits combat, has zero returns, one durable XP commit
and one loot offer. Passive melee has one entry, zero exits and zero returns.
Combat/peace glyphs render; GPU diagnostics and combat-event gaps are zero.
Linux AMD RX 7900 XTX / RADV Vulkan / Mesa 26.2.6, connected display.
Preserve `build/combat-membership-client-qualified-v1-20261102` and earlier builds.
No gameplay permission consumer is gated yet; loot claim, native Windows and MMO
capacity are not qualified. Next: first-effective-hit tag and credit interfaces.
Changes remain local. Entries below are historical checkpoints.

Combat-membership transport qualified, 2 November 2026:
P1-08 / P3-04 / P3-06 / P3-07: [PL02 owner-private life/combat observations](../gameplay/COMBAT_MEMBERSHIP.md)
pass 250 core / 606 network (ten skips) / 123 client tests, formatting and
workspace/all-target denied-warning Clippy. Six codec tests, two actual encrypted
UDP tests and a critical-queue check cover exact policy/life binding, prediction
barriers, owner isolation, kill release, version mismatch and full/closed queues.
New-mode 20/30/60 Hz impaired two-peer evidence uses explicit low-health and
zero-avoidance special fixtures with synthetic admitted inventory. Preserve
`build/combat-membership-transport-qualified-v1-20261102` and earlier checkpoints.
Normal manifest/launcher/client HUD and OIDC/PostgreSQL/native adoption are next;
no gameplay consumer is gated yet. The normal playable checkpoint below remains.

Ability damage and melee engagement checkpoint, 2 November 2026:
[Normal ability-damage adoption](../gameplay/CLASSIC_ABILITY_DAMAGE.md) uses the nineteen-role schema-8 bundle,
CE08, separately resolved Sword Slash and Arcane Bolt, and bounded typed combat
labels/effects. The wolf's 30-second allowance now refreshes on valid visible
melee contact; its captured 35 m hard leash, LOS grace and blocked-path resets
remain. This refresh rule and current coefficients are explicit Theia policies.
243 core / 588 network (ten skips) / 123 client / 43 Python checks, formatting,
workspace/all-target denied-warning Clippy and release pass. Seven normal
OIDC/PostgreSQL native runs pass: controls/casting and complete fights at actual
1920x1200, 3440x1440 fullscreen and 1280x720, plus a 35-second passive melee check.
All fights have zero returns, one typed ability killing hit, one durable XP commit
and one loot offer; the passive check has one acquisition and zero returns.
Zero GPU diagnostics and combat event gaps. Linux AMD RX 7900 XTX / RADV Vulkan,
connected display; no native Windows, loot-claim or MMO-capacity claim.
Preserve `build/classic-ability-client-qualified-v1-20261102` and earlier builds.
Derived gear/class stats, resistance/absorption, ranged leash refresh and full
threat/evade/reset remain. Next: central combat membership and credit interfaces.
Changes remain local. Dated entries below describe earlier checkpoints.

Ordinary melee playable checkpoint, 1 November 2026:
[Ordinary attack tables and normal client adoption](../gameplay/CLASSIC_ATTACK_TABLES.md)
pass 224 core / 556 network (ten skips) / 118 client / 41 Python checks,
workspace denied-warning Clippy, formatting and release. Six normal OIDC/PostgreSQL
native runs pass at actual 1920x1200, 3440x1440 and 1280x720, including controls,
casting, unmodified wolf perception/chase/attacks, kill and durable XP/loot offers.
Zero GPU diagnostics and combat event gaps. Linux AMD RX 7900 XTX / RADV Vulkan;
connected-display ultrawide fullscreen passed, other sizes windowed.
Preserve `build/classic-white-client-qualified-v1-20261101` and earlier checkpoints.
Native runs show normal hits, misses, dodges and criticals; level-1 wolf data does
not exercise block, parry, glancing or crushing. Those have numerical/World/codec
coverage. Static templates remain: derived gear/class stats, ability/spell starting
damage, special/spell tables and absorption/resistance are future work.
No loot-claim, Windows execution or MMO-capacity claim. Changes remain local.
Older dated entries below record previous checkpoints, not current pending work.

Inactive [ability starting-damage prerequisite](../gameplay/CLASSIC_ABILITY_DAMAGE.md):
231 core / 556 network (ten skips) / 118 client tests and workspace Clippy pass.
Explicit AP-only normalization, scale/flat ordering and bounded candidate recipes
are qualified; normal abilities still use fixed effects. Separate [spell landing and conditional critical](../gameplay/CLASSIC_SPELL_DAMAGE.md)
now pass 235 core tests and workspace Clippy; network/client baselines are inherited.
Main-hand-special outcomes and explicit mitigation remain before authority adoption.

Shared physical damage playable checkpoint, 1 November 2026:
[Normal physical damage authority and client adoption](../gameplay/CLASSIC_DAMAGE_AUTHORITY.md)
pass 189 core / 514 network (ten skips) / 115 client / 39 Python checks,
workspace Clippy, formatting, release and six normal OIDC/PostgreSQL native runs.
All three actual sizes (1920x1200, 3440x1440, 1280x720) pass controls/casting and
unmodified wolf fights with zero GPU diagnostics. Native server summaries confirm
physical hits both ways, one durable XP award and one loot offer per kill; claiming
loot was not tested in this slice. Exact source/art/binaries/proof:
`build/classic-damage-client-qualified-v1-20261101`. Earlier checkpoints remain.
Static templates and normal-contact physical reference arithmetic are implemented;
full attack tables, derived gear/class stats and spell coefficients remain next.
Linux AMD RX 7900 XTX / RADV Vulkan, disconnected-display uncapped/windowed checks;
no connected-monitor fullscreen, native Windows or MMO-capacity claim.
Changes remain local and unpushed. Older dated entries below are historical.

Attack-table prerequisites: [ordinary melee table and eligibility](../gameplay/CLASSIC_ATTACK_TABLES.md)
and authoritative creature facing pass 202 core / 516 network / 115 client tests
and workspace Clippy. Explicit outcome-aware World activation now also passes
224 core / 539 network (ten skips) / 115 client tests and workspace Clippy;
`build/classic-white-world-qualified-v1-20261101`. New-profile codec, UDP and
normal/native adoption remain pending. Actual CE07 encrypted two-peer UDP now
passes full regression: 224 core / 551 network (ten skips) / 115 client tests and
workspace Clippy; `build/classic-white-transport-qualified-v1-20261101`. The playable checkpoint above
remains unchanged.

Classic ability rules, 1 November 2026:
[Manual facing, cast interruption and weapon-timer rules](../gameplay/CLASSIC_ABILITY_RULES.md)
pass 156 core / 479 network (ten skips) / 114 client / 37 Python checks,
workspace Clippy and six normal OIDC/PostgreSQL native runs at actual three sizes.
All have zero GPU diagnostics; disconnected-display uncapped/windowed conditions
are explicit. The strict development profile now demonstrates thirteen checks;
full Classic damage formulas remain pending. Current source/art/binaries/proof:
`build/classic-ability-qualified-v1-20261101`. Next: [damage resolution](../gameplay/CLASSIC_DAMAGE_RESOLUTION.md).
Changes remain local and unpushed.

Damage arithmetic follow-on: [starting damage and provisional prevention](../gameplay/CLASSIC_DAMAGE_RESOLUTION.md)
and candidate definition loading pass 176 core tests and workspace Clippy.
Candidate source/data/proof: `build/classic-damage-catalog-qualified-v1-20261101`.
Physical reference arithmetic and static stat-template prerequisites now also
pass (189 core tests); source/data/proof:
`build/classic-damage-physical-stats-qualified-v1-20261101`.
Explicit physical World and encrypted Renet now pass 189 core / 511 network passes
(ten skips) / 114 client tests and workspace Clippy. New-profile impaired two-peer
UDP verifies both damage directions, owner privacy and reliable continuity at
20/30/60 Hz; backpressure and kill-fact boundaries pass. Source/proof:
`build/classic-damage-transport-qualified-v1-20261101`. The normal playable
checkpoint above remains unchanged. Manifest/launcher/client/presentation/native
adoption is next; full attack tables, derived stats and spell coefficients follow.

Basic-melee transport, 1 November 2026:
[Explicit Renet engagement/state/events](../gameplay/CLASSIC_MELEE_TRANSPORT.md) now
pass focused encrypted UDP checks at 20/30/60 Hz under loss, jitter and
duplication, plus presentation-queue backpressure. Formatting, workspace Clippy,
153 core / 464 network passes (ten skips) / 113 client tests pass. Exact source
and proof: `build/classic-melee-transport-qualified-v1-20261101`.
Normal application right-click/animation adoption remains pending;
playable checkpoint and strict milestone remain unchanged. Local and unpushed.

Broader world-system direction, 1 November 2026:
[Classic systems, repo assessment and working defaults](../gameplay/CLASSIC_WORLD_SYSTEMS_REFERENCE.md)
now cover combat state/resolution, tagging/credit, spawns, linked encounters,
resources, control effects, navigation and corpse recovery. These are scoped
plans and policy choices; the assessment separates them from implemented code.
Finish the current strict combat slice before expanding full-zone content.
Current [headless melee authority](../gameplay/CLASSIC_AUTOATTACK_AUTHORITY.md) passes
153 core / 458 network / 113 client tests; secure transport/client adoption is
next. The playable targeting checkpoint and five-of-thirteen milestone remain.
Changes stay local and unpushed.

Headless basic-melee authority, 1 November 2026:
[World weapon-timed combat](../gameplay/CLASSIC_AUTOATTACK_AUTHORITY.md) passes
153 core tests, 458 network passes / ten skips, 113 client tests and workspace
Clippy. Thirteen new checks prove committed gear, range/facing/LOS/readiness
pause/resume, casts/GCD, removal, retaliation/death/respawn, stale request streams,
reward/XP facts and work/counter limits. Normal transport explicitly refuses this
unadopted profile; next is secure engage/cancel/state and client right-click
adoption. Playable checkpoint: `build/classic-targeting-qualified-v2-20261101`.
Full strict combat acceptance remains five of thirteen. Headless source/proof:
`build/classic-autoattack-authority-qualified-v1-20261101`.
Changes remain local and unpushed.

Headless combat prerequisite, 1 November 2026:
[weapon data and independent swing timing](../gameplay/CLASSIC_MELEE_CLOCK.md) pass
153 core tests and workspace Clippy. Seven new checks cover timing, pause/resume,
retarget/re-engage abuse and overflow. These primitives are not enabled by the
normal executables yet. The playable build remains
`build/classic-targeting-qualified-v2-20261101`, with five of thirteen strict
combat checks. Next: authoritative World integration, then engage/cancel
transport and right-click autoattack. Metric units and deferred dodge remain.
All changes stay local and unpushed.

Targeting HUD follow-up, 1 November 2026: shortened the cycle hint to prevent
an overlap with the action bar at 1280×720. The final binary passes 113 client
tests, workspace Clippy, formatting and a fresh normal native 720p controls/
targeting run with zero GPU diagnostics; its capture is visually inspected.
Shared core/network sources are byte-identical to the qualified 146/445 result.
The preceding checkpoint retains the three-size feature checks. Current source,
binaries and proof: `build/classic-targeting-qualified-v2-20261101`.
Weapon-timed autoattack is next. Changes remain local and unpushed.

Current classic targeting checkpoint, 1 November 2026:
[persistent selection and forward/reverse Tab](../gameplay/CLASSIC_TARGETING.md) pass
146 core tests, 445 network passes / ten skips, 113 client tests, 36 Python checks,
workspace Clippy and three final normal native starts with zero GPU diagnostics.
Selection survives interest/terrain unloading and turning; explicit removal and
clear remain authoritative. The classic profile identity advances to v2.
The strict combat milestone is five of thirteen checks; next is
[weapon-timed melee autoattack](../gameplay/CLASSIC_AUTOATTACK_PLAN.md), then ability
facing/interaction rules. Metric scale remains unchanged. Dodge stays deferred.
Qualified source/binaries/proof: `build/classic-targeting-qualified-v1-20261101`.
Changes remain local, uncommitted and unpushed. Earlier entries retain their
historical scope; they do not supersede this checkpoint.

Formula direction: [Classic fidelity with metric units](../gameplay/CLASSIC_FORMULAS.md)
is adopted. Existing development values require sourced replacements; the world
stays at 1 unit = 1 metre. This does not change frozen checkpoint evidence.

Current classic development checkpoint, 1 November 2026:
[classic controls/manual facing](../gameplay/CLASSIC_MOVEMENT.md) pass 111 client and
45 Python checks, workspace Clippy and seven final native starts with zero GPU
diagnostics. The unchanged shared sources retain 142 core / 444 network passes.
Use `--classic`; dodge/action camera are disabled there. Movement/UI checks pass
at all three sizes, including an A/D-strafe settings file at 720p. Next: persistent
targeting and forward/reverse Tab, then weapon-timed autoattack and combat-facing
validation. [Enemy AI reference](../gameplay/ENEMY_AI_REFERENCE.md) is recorded for
subsequent threat/evade work. The full combat milestone remains incomplete.
Changes remain local, uncommitted and unpushed.

# Current direction — strict WoW Classic foundation, 1 November 2026

The user adopted [THEIA-COMBAT-001 v1.0](../gameplay/COMBAT_TARGETING_MOVEMENT_SPEC.md),
superseding the hybrid camera/movement plan. Initial controls require
character-relative movement, manual authoritative facing, persistent explicit
targeting and weapon-timed autoattack independent of abilities. Dodge, action
camera and reticle targeting are deferred. Dodge implementation remains stopped.

The [repository gap assessment and migration order](../gameplay/MOVEMENT_CAMERA_TARGET.md)
start with the combat-loop contract, then classic controls/facing, persistent
selection, melee autoattack and the thirteen-check one-hostile milestone.
The `--classic` profile now supplies qualified manual movement/camera controls;
persistent selection and weapon-timed combat remain before strict-prototype acceptance. Existing movement/network/terrain, NPC, abilities,
equipment and UI foundations are retained. Earlier checkpoints below record
experimental behavior and evidence; their old “next” steps are superseded.
The local dodge animation candidate is preserved with incomplete native checks.
Changes remain local, uncommitted and unpushed.

# Retained experimental checkpoint — 2026-11-01: predicted dodge

P2-04 / P2-05 / P2-07 / P3-06 / initial P3-14: V requests one server-owned,
collision-swept dodge in either camera mode, with bounded expiring input,
profile-bound correction replay and HUD cooldown feedback. The sealed schema-4
bundle enables the opt-in normal client/server path. **100 client tests**,
**436 network passes / 10 explicit skips / 66 groups**, **43 Python checks**,
formatting and workspace/all-target denied-warning Clippy pass.
All **seven final native starts have zero GPU diagnostics**, including actual
OIDC/PostgreSQL OS input at 1280×720, 1920×1200 and 3440×1440 fullscreen, plus
two-client melee/projectile regressions. Stationary dodge measures 3 m in both
camera modes at each size; panels and held-key/cooldown checks pass.
[Controls, proof and limits](../archive/experiments/DODGE_MOVEMENT.md).
Exact source/binaries/art/proof: `build/dodge-qualified-v1-20261101`.
Earlier checkpoints remain. No authored roll, invulnerability/endurance system,
new FPS/capacity, full-workspace or Windows claim. Next: authored movement
presentation and facing/tuning. Changes remain local and unpushed.

# Historical candidate — 2026-11-01: normal-client dodge adoption

P2-04 / P2-05 / P2-07 / P3-06: normal client/server profile selection, V input,
HUD cooldown hints and a sealed schema-4 gameplay bundle are implemented in the
local candidate. The final application build passes **100 client tests**;
the validator passes **18 checks**. Full regressions and native qualification
are in progress. The playable checkpoint remains
`build/camera-panels-qualified-v1-20261101`; dodge has no native acceptance yet.
[Current behavior and remaining checks](../archive/experiments/DODGE_MOVEMENT.md).
Changes remain local and unpushed.

# Headless checkpoint — 2026-11-01: dodge driver and expiring input

P2-04 / P2-05 / P2-07: the shared prediction driver selects profile-bound
completed-tick dodge replay, with an input edge that expires after 200 ms or
acknowledgement and clears on focus/panel/readiness loss, disconnect or changed
actor/stream. **41 targeted checks / six groups**, formatting and workspace/
all-target denied-warning Clippy pass. Actual encrypted impaired-UDP tests carry
one expiring tap through the driver and authority at 20/30/60 Hz.
[Evidence and remaining normal-client gates](../archive/experiments/DODGE_MOVEMENT.md).
Exact headless source/proof: `build/dodge-driver-qualified-v1-20261101`.
The prior full-network result remains 427 passes / 10 explicit skips / 65 groups;
this is a targeted rerun. Normal gameplay bundles and client controls still do
not enable dodge. Playable camera: `build/camera-panels-qualified-v1-20261101`.
Next: normal client/server configuration, gameplay bundle and native controls.
Changes remain local and unpushed; no new GPU/FPS/capacity or Windows claim.

# Headless checkpoint — 2026-11-01: dodge authority and encrypted UDP

P2-04 / P2-07 / P3-06: opt-in World dodge authority and matching TC02/TP02
Renet selection pass **427 network tests / 10 explicit skips / 65 groups**,
formatting and workspace/all-target denied-warning Clippy. Eleven new checks
cover actual authority/prediction agreement at 20/30/60 Hz, readiness/collision
loss, teleport, death/respawn, stationary casts, and real encrypted impaired UDP.
[Behavior, evidence and remaining gates](../archive/experiments/DODGE_MOVEMENT.md).
Exact headless source/proof: `build/dodge-authority-qualified-v1-20261101`.
The normal gameplay client/launcher still does not enable dodge; the playable
camera checkpoint remains `build/camera-panels-qualified-v1-20261101`.
Next: bind the live prediction driver and bounded client input edges, then
normal gameplay adoption and native checks. No new GPU/FPS/capacity, Windows
or whole-workspace test claim. Changes remain local and unpushed.

# Current playable checkpoint — 2026-11-01: camera panels and HUD

P2-05 / P2-14: Escape closes dialogue, then backpack, before quitting;
classic world dragging works around open panels and HUD hints reflect the mode.
**99 client tests**, **416 network passes / 10 explicit skips / 64 groups**,
**41 Python checks**, formatting and workspace/all-target denied-warning Clippy
pass. All **three final native OS-input starts** at 1280×720, 1920×1200 and
3440×1440 fullscreen have **zero GPU diagnostics** on Linux RX 7900 XTX / RADV
NAVI31, Vulkan, Mesa 26.2.6 kisak. Exact source/binaries/art/proof:
`build/camera-panels-qualified-v1-20261101`.
[Controls, evidence and limits](../client/PLAYER_CONTROLS.md).
The previous camera checkpoint separately retains actual two-client melee and
projectile proof; those starts were not rerun against this panel revision.
Shared dodge replay is headless-qualified; live dodge remains uninstalled.
No new full-workspace, sustained FPS/capacity, Windows or physical-input claim.
Changes stay local and unpushed. Historical entries below retain their dates.

# Headless prerequisite qualified — 2026-11-01: dodge replay

P2-04 / P2-07 / P3-06: immutable profile-bound prepared-terrain dodge prediction
and tick-aware replay pass nine new checks, with **416 network passes / 10 explicit
skips / 64 groups**, formatting and workspace/all-target denied-warning Clippy.
[Exact behavior, proof and remaining authority/transport gates](../archive/experiments/DODGE_MOVEMENT.md).
This does not enable live dodge. The panel/HUD candidate has 99 passing client
tests and built binaries at `build/camera-panels-candidate-v1-20261101`; native
checks await an agreed desktop window. The last qualified playable build remains
`build/camera-mode-qualified-v1-20261101`. Changes stay local.

# Active refinement — 2026-11-01: panel priority and control hints

P2-05 / P2-14: the source now gives dialogue/backpack priority over quitting,
allows classic world dragging around open panels, routes wheel ownership by
actual UI hover, and displays mode-specific HUD controls. **99 client tests**,
formatting and denied-warning workspace/all-target Clippy pass. Native rendering/
OS checks for this refinement remain pending; the qualified playable build is
still `build/camera-mode-qualified-v1-20261101` (97 client tests / seven native
starts). Desktop input has been released to the user; no new synthetic desktop
input will run until coordinated. Next independent work is shared dodge replay.
Changes stay local and unpushed.

# Current playable checkpoint — 2026-11-01: optional action camera

P2-04 / P2-05 / P2-07 / P2-11, P3-06 / P3-14: F8 toggles action camera,
Left Ctrl temporarily releases the cursor, panels/focus suspend mouse-look,
and a raised collision-bounded aiming pivot keeps the player below the reticle.
Classic left-orbit preserves held travel; reticle clicks reuse checked targeting.
**97 client tests**, **407 network passes / 10 explicit skips / 63 groups**,
formatting, denied-warning workspace/all-target Clippy and **41 Python checks**
pass. All **seven final native starts have zero GPU diagnostics**, including
OS-synthetic input at 1280×720, 1920×1200, 3440×1440 fullscreen and actual
OIDC/PostgreSQL two-client melee/projectile regressions.
[Behavior, exact evidence and limits](../client/PLAYER_CONTROLS.md).
Matched source/binaries/art/proof: `build/camera-mode-qualified-v1-20261101`.
Earlier checkpoints remain. No new full-workspace, FPS/capacity, Windows or
physical-hardware claim. Live dodge remains uninstalled. Next: panel/input
refinements and shared dodge prediction. Changes are local and unpushed.

# Current alignment — 2026-11-01: WoW/GW2 controls

The user adopted GW2-oriented responsive movement/camera plus optional action
camera and familiar WoW/GW2 play. Retain server-owned tab-target/mobile combat
and standard Bevy; no renderer/network/physics replacement.
[Concrete scope and implementation boundary](../gameplay/MOVEMENT_CAMERA_TARGET.md).
Camera modes are a 97-test source candidate awaiting native qualification;
dodge edges/codecs pass the 407-test network suite (10 explicit skips).
The qualified mouse-control checkpoint is preserved.

# Active slice — 2026-11-01: restorable dodge state qualified

P2-04 / P2-05 / P2-07 / P3-06 / P3-14: checked cooldown/active-motion snapshots
resume with identical remaining distance at 20/30/60 Hz. **138 core tests / 21 groups**,
nine filtered kinematic checks, formatting and denied-warning workspace/all-target
Clippy pass. [Exact scope, proof and upcoming wire/authority gates](../archive/experiments/DODGE_MOVEMENT.md).
No live runtime currently selects dodge. The runnable mouse-control checkpoint
remains `build/world-input-qualified-v1-20261101`. Changes remain local.

# Active slice — 2026-11-01: shared dodge capsule prerequisite qualified

P2-04 / P2-05 / P2-07 / P3-06 / P3-14: eight new actual-Avian dodge-controller
checks pass, with **394 network all-target passes / 10 explicit skips in 61 groups**,
formatting and denied-warning workspace/all-target Clippy. [Behavior and remaining
adoption gates](../DODGE_MOVEMENT.md). Pure policy remains 130 core passes. No server, wire,
prediction or client currently selects dodge. Restorable state and protocol are
next. Playable controls remain `build/world-input-qualified-v1-20261101`.

# Active slice — 2026-11-01: bounded dodge policy qualified

P2-04 / P2-05 / P2-07 / P3-06 / P3-14: eight new pure fixed-tick movement-policy
checks pass within **130 core tests / 20 groups**, with formatting and denied-
warning workspace/all-target Clippy. [Policy, exact proof and next gates](../archive/experiments/DODGE_MOVEMENT.md).
The profile is not selected by any runtime bundle; server/controller/protocol/
client adoption and native dodge checks remain. Playable mouse controls and quest
markers stay preserved in `build/world-input-qualified-v1-20261101`.

# Current playable checkpoint — 2026-11-01: mouse controls and quest markers

P2-05 / P2-11 / P2-12 / P3-06 / P3-11 / P3-12 / initial P3-14:
mouse enemy/friendly selection, right-click basic sword/NPC interaction, F and
five ability slots now accompany committed floating quest markers. Standard Bevy
picking/UI, bounded hierarchy/intent handling and static occlusion preserve server
validation. Camera dragging waits for the click threshold and respects UI ownership.
**91 client tests**, formatting, denied-warning workspace/all-target Clippy and
**41 Python tests** pass. **14 final native starts have zero GPU diagnostics**,
including synthetic X11 OS input at 1280×720, 1920×1200 and 3440×1440 fullscreen,
actual OIDC/PostgreSQL/rejoin/restart, mouse melee and travelling-magic regressions.
[Behavior, exact evidence and limits](../client/PLAYER_CONTROLS.md). Matched source/binaries/art/proof:
`build/world-input-qualified-v1-20261101`. The previous whole-workspace result
remains 608 passes / 40 explicit skips; it is not a new whole-workspace run.
Earlier checkpoints remain preserved. No new FPS/capacity or Windows claim.
Dodge is the next separate authoritative movement slice. Changes remain local;
no commit or push was made.

# Active slice — 2026-11-01: floating quest markers

P3-11 / P3-12 / initial P3-14: standard Bevy guide markers now derive from
committed private quest state, with bounded distance, residency and static
occlusion checks. Four new checks / 86 client tests, formatting and denied-warning
workspace/all-target Clippy pass. Native validation is in progress.
[Behavior, acceptance and current evidence](../client/QUEST_MARKERS.md). The preserved playable
checkpoint remains `build/projectile-qualified-v1-20261031`. Development resumed
at the user’s request; changes remain local and unpushed.

# Current playable checkpoint — 2026-10-31: travelling magic

P3-06 / initial P5-15: wand-gated homing magic has finite speed/range/lifetime,
static collision and server damage/hit outcomes only at impact. Standard Bevy
shows the travelling bolt. **608 workspace passes / 40 explicit fixture skips in
115 groups**, formatting, denied-warning workspace/all-target Clippy and
**41 Python tests** pass. Real OIDC/PostgreSQL/two-client hit/miss/deflect travel,
legacy melee/miss-feedback and 3440×1440 fullscreen launcher fixture cleanup pass.
All **12 final native starts have zero GPU diagnostics**.
[Behavior, exact evidence, launch and limits](../gameplay/PROJECTILE_TRAVEL.md).
Matched source/binaries/art/proof: `build/projectile-qualified-v1-20261031`.
No new FPS, Windows, crowd or streaming-capacity claim. Earlier checkpoints remain.
Work stopped at the user's request after this slice; all changes remain local,
uncommitted and unpushed. Remaining requested features stay on the working list.

# Qualified playable checkpoint — 2026-10-31: hit/miss/deflect

P3-06 / initial P4-08: checked server-owned hit/miss/deflect now drives player
direct damage, versioned encrypted outcomes and actual visible Bevy labels.
**589 workspace passes / 40 fixture skips in 114 groups**, formatting,
denied-warning workspace/all-target Clippy and **41 Python tests** pass.
Real OIDC/PostgreSQL/two-client outcome cases, old melee/grip/life/legacy regressions
and 3440×1440 fullscreen launcher cleanup pass; all **31 final native starts have
zero GPU diagnostics**. [Behavior, evidence, launch and limits](../gameplay/HIT_OUTCOMES.md).
Matched source/binaries/art/proof: `build/outcomes-qualified-v1-20261031`.
No new FPS, Windows, crowd or streaming-capacity claim. Earlier checkpoints remain.

# Current playable checkpoint — 2026-10-31: player sword melee

P2-12 / P3-06 / P3-08 / initial P3-14: committed sword equipment now gates a 3 m
mobile melee action with authoritative windup, range/life/LOS and queue checks.
Standard Bevy upper-body attacks preserve standing/walking/running locomotion
locally and remotely. Terrain readiness follows actual terrain pipelines rather
than cosmetic compilation. [Behavior, proof, launch command and limits](../gameplay/PLAYER_MELEE.md).

Final unchanged source: **571 workspace passes / 40 explicit fixture skips in
113 groups**, formatting, denied-warning workspace/all-target Clippy and
**41 Python tests**. Real two-account OIDC/PostgreSQL/native melee, moving grip,
rewarded life/restart/backend-loss and legacy regressions pass; normal launcher
cleanup passes at captured 3440×1440 fullscreen. All 25 final starts record zero
GPU diagnostics. Quiet one-client near-spawn cadence is **711/713 FPS** at
1920×1200/3440×1440: [measurement and limits](../archive/validation/PLAYER_MELEE_PERFORMANCE.md).
Matched source/binaries/art/proof: `build/melee-qualified-v1-20261031`.
Earlier checkpoints remain preserved. No crowd/streaming or Windows claim.
Changes remain local. Hit/miss/deflect resolution is the next small slice.

# Performance follow-up — 2026-10-31

Unchanged pursuit checkpoint: one native client with the combat rig and active
wolf/pursuit records **713 FPS at 1920×1200** and **712 FPS at 3440×1440 fullscreen**
near spawn. Each uses 15 steady one-second windows, 81 resident chunks and no
unloads; external validation is off. [Exact evidence and limits](../archive/validation/CREATURE_PURSUIT_PERFORMANCE.md).
This is not population/streaming capacity. Player sword melee is the next slice.

# Current playable checkpoint — 2026-10-31: enemy perception, pursuit and return

P3-07 / P4-03 / initial P3-08 and P3-14: the opt-in wolf perceives a live player,
runs on checked navigation, attacks within reach, breaks off at its leash,
returns to its captured patrol position and resumes the saved route.
[Behavior, exact native evidence, launch command and limits](../gameplay/CREATURE_PURSUIT_NATIVE.md).

Final unchanged source: **557 workspace passes / 40 explicit fixture skips in
113 groups**, formatting, denied-warning workspace/all-target Clippy and
**41 Python tests**. Actual two-account OIDC/PostgreSQL/native pursuit passes at
1920×1200; moving sword grip, rewarded life/rejoin/restart/backend-loss and legacy
1280×720 regressions pass. Normal new-bundle launcher cleanup passes all three
modes at captured 3440×1440 fullscreen. All final starts have zero GPU diagnostics.
Matched source/binaries/art/proof: `build/pursuit-qualified-v1-20261031`.
Earlier checkpoints remain preserved. This is one NPC in an eight-player prototype,
not population/streamed-navigation capacity. Public NPC attack timing, player
melee/ranged enemy expansion and native Windows remain open. No standalone FPS
claim is made in this checkpoint. Changes remain local.

# Headless slice qualified — 2026-10-31: perception, chase, melee and return

P3-07 / P4-03: opt-in NPC perception/chase/attack/leash/return now drives real
collision/grounding and resumes saved patrol progress. 89 network unit tests,
workspace denied-warning Clippy, formatting and both content bundles pass.
Actual encrypted two-peer pursuit passes at 30 Hz; controller/lifecycle tests run
at 20/30/60 Hz. [Implemented behavior, exact proof and limits](../gameplay/CREATURE_PURSUIT.md).
Matched headless source/proof: `build/pursuit-authority-qualified-v1-20261031`.
Native OIDC/PostgreSQL/wolf qualification is in progress. The runnable grip
checkpoint stays preserved. No new whole-workspace, FPS/capacity or Windows claim.

# Active slice — 2026-10-31: pursuit policy qualified, server integration next

P3-07 / P4-03: pure perception/chase/attack/leash/return policy passes 108 core
all-target tests, denied-warning core Clippy and formatting. No gameplay profile
or server creature consumes it yet. [Contract, exact evidence and next gates](../gameplay/CREATURE_PURSUIT.md).
Matched source/proof: `build/pursuit-policy-qualified-v1-20261031`.
The checked navigation prerequisite and runnable grip checkpoint remain preserved.

# Checked prerequisite — 2026-10-31: bounded creature path worker

P3-07 / P4-03: the reviewed static Landmass query is shared with a dedicated
background worker. One outstanding request, bounded package/routes, exact actor /
target-life / destination-revision matching and stale-result expiry pass.
[Implemented contract, proof and limits](../gameplay/CREATURE_PATH_WORKER.md).

Final workspace: **539 passes / 40 explicit fixture skips in 112 groups**,
formatting and denied-warning workspace/all-target Clippy. The server's normal
dependency graph remains headless; library/engine versions are unchanged.
Matched source/proof: `build/navigation-worker-qualified-v1-20261031`.
No creature consumes dynamic paths yet; perception/chase/leash is next.
The runnable `build/grip-qualified-v1-20261031` remains preserved. No new native,
FPS, population-capacity or Windows claim is made. Changes remain local.

# Current playable checkpoint — 2026-10-31: equipped sword stance and moving grip

P2-09 / P3-08 / initial P3-14: server-owned public appearance now selects standing
SwordIdle on local and remote players. While moving, standard Bevy masks retain
the authored closed grip on eleven right-hand digit joints; the original gait
keeps the wrist, prop socket, arm, torso and legs. Wand replacement and unequip
remove the layer; death retains precedence. [Behavior, proof and limits](../client/EQUIPPED_PLAYER_STANCE.md).

Final workspace: **537 passes / 40 explicit fixture skips in 111 groups**,
formatting, denied-warning workspace/all-target Clippy and **41 Python tests**.
Actual native local and remote Walk/Run poses match the source closed fingers and
original locomotion on every other sampled target. Two-account OIDC/PostgreSQL
rewarded life/rejoin/restart/backend-loss passes at 1920×1200; legacy rig at
1280×720; focused replacement, unequip and equipped movement at 1920×1200.
Normal launcher cleanup passes all three modes at captured 3440×1440 fullscreen.
All final starts have zero GPU diagnostics. Matched source/binaries/art/proof:
`build/grip-qualified-v1-20261031`. The socket checkpoint remains preserved.
Source art and the failed 5 mm production skin gate are unchanged. Upper-body
combat layers, authored equipped locomotion, public remote-player death and native
Windows remain open. No new FPS/capacity claim is made. Changes remain local.

# Current playable checkpoint — 2026-10-31: authored prop sockets and player death

P1-10 / P2-09 / P3-08 / initial P3-14: the opt-in POLYGON combat conversion
preserves `Prop_L` / `Prop_R`, attaches development equipment to the authored
right-hand socket, and plays the local player's authoritative death once before
restarting animation for a fresh life. Actual two-account OIDC/PostgreSQL/native
gameplay passes at 1920×1200, the legacy rig passes at 1280×720, and normal
launcher cleanup passes all three modes at captured 3440×1440 fullscreen.
[Behavior, exact evidence and limits](../client/PLAYER_ANIMATION_SOCKETS.md).

Final workspace: **532 passes / 40 explicit fixture skips in 111 groups**,
formatting, denied-warning workspace/all-target Clippy and **41 Python tests**.
All final native starts have zero GPU diagnostics. Exact matched source,
executables, art and proof: `build/sword-qualified-v1-20261031`. The wolf checkpoint
remains preserved. Remote-player death replication, equipped combat stance /
layering, actual sword mesh adoption, the failed 5 mm production skin-fidelity
gate and native Windows remain open. No new FPS or MMO-capacity claim is made.
Changes remain local.

# Current playable checkpoint — 2026-10-31: animated development wolf

P1-10 / P2-08 / P2-09 / initial P3-14: the opt-in MeshTint wolf now follows
existing authority patrol, incoming windup, hit, death and fresh respawn states
through standard Bevy animation. Actual two-account OIDC/PostgreSQL/native gameplay
passes with current and legacy bundles; normal launching passes all three cleanup
modes at captured 3440×1440 fullscreen. [Behavior, qualification and limits](../gameplay/WOLF_CREATURE.md).

Final workspace: **529 passes / 40 explicit fixture skips in 111 groups**, formatting,
denied-warning workspace/all-target Clippy and 28 Python tests. Quiet single-client
near-spawn baselines are **719 FPS at 1920×1200** and **720 FPS at 3440×1440
fullscreen**; these are not crowd/streaming-capacity results. Exact source,
executables, art and proof: `build/wolf-qualified-v1-20261031`. Prior checkpoints
remain preserved. Public NPC attack timing, general models, player death animation,
production skin fidelity and native Windows remain open. Changes remain local.

# Current playable checkpoint — 2026-10-31: transient player life and retaliation

P3-04 / P3-07: the opt-in thirteen-profile bundle now has authoritative player
health, first-attacker melee retaliation, dead-input suppression and supported
respawn with fresh life/movement streams. Standard Bevy health and incoming /
death / respawn text pass two-account OIDC/PostgreSQL/native gameplay, rewarded
quests, rejoin, server/database restart and backend-loss checks at 1280×720,
1920×1200 and 3440×1440 fullscreen. Normal launcher cleanup passes all three modes.
[Implemented behavior, exact GPU diagnostics and limits](../gameplay/PLAYER_LIFE_NATIVE.md).

Final unchanged-source checks: **525 workspace passes / 40 explicit fixture skips
in 111 groups**, formatting, denied-warning workspace/all-target Clippy and
28 Python tests. Exact matched binaries / source / proof:
`build/player-life-qualified-v1-20261031`. Health remains transient; production
combat logout policy, chasing/general threat, death animation and native Windows
remain open. Native validation ran with concurrent compilation; no standalone FPS
or MMO-capacity claim is made. Prior playable checkpoints remain preserved.
Changes stay local; no commits or pushes were made.

# Active development — 2026-10-31: shared life-aware prediction qualified

P3-04 / P3-07: initial/dead/unmatched life states now hold the opt-in shared driver,
clear old input/clock debt and keep completed authority corrections visible.
Actual impaired encrypted UDP resumes authoritative movement after respawn at
20/30/60 Hz. **108 relevant network tests**, formatting and denied-warning
workspace/all-target Clippy pass on unchanged final source. [Behavior and limits](../gameplay/PLAYER_LIFE_PREDICTION.md).
Exact source/proof: `build/player-life-prediction-qualified-v1-20261031`.
Prior full workspace evidence remains 519 passes / 40 skips, not rerun here.
Normal executable/bundle and Bevy/native adoption remain open. Changes stay local.

# Active development — 2026-10-31: encrypted player-life runtime qualified

P3-04 / P3-07 owner-only health, incoming windup, death and respawn now pass actual
two-peer encrypted UDP at 20/30/60 Hz under delay/loss/reordering. Full workspace:
**519 passed / 40 explicit skips in 111 groups**, formatting and denied-warning
workspace/all-target Clippy on unchanged final source. Five new runtime checks
include one specifically identified server-queue unit test. [Contract, evidence scope and next acceptance](../gameplay/PLAYER_LIFE_RUNTIME.md).
Exact source/proof: `build/player-life-runtime-qualified-v1-20261031`. Normal
executable/bundle and Bevy/native adoption remain open; new-mode OIDC, SQL health
durability and native rendering are not claimed. The preserved playable checkpoint
remains `build/character-menu-qualified-v1-20261031`. Changes stay local.

# Active development — 2026-10-31: life codec/receive barrier qualified

P3-04 / P3-07: bounded owner-only PL01 frames and life/movement correction gating
pass eight wire tests, 100 core / 76 network-library tests, formatting and denied-
warning workspace/all-target Clippy on unchanged final source. Real completed
World health/death/respawn states round-trip through this codec. [Contract and
remaining adoption gates](../PLAYER_LIFE_PROTOCOL.md). Exact source/proof:
`build/player-life-wire-qualified-v1-20261031`. New-mode Renet publication/client
bridge, executable/bundle and Bevy/native adoption remain open. No new-mode
multiplayer/native result is claimed; prior playable checkpoints stay preserved.
Changes remain local.

# Active development — 2026-10-31: player life/retaliation headless authority qualified

P3-04 / P3-07: the new opt-in World mode now runs checked retaliation, transient
health/death and supported streamed respawn with fresh life/movement streams.
Thirteen new World tests, all 100 core / 75 network-library tests, formatting and
denied-warning workspace/all-target Clippy pass on unchanged final source.
[Implemented behavior, ordering and remaining gates](../gameplay/PLAYER_LIFE_AUTHORITY.md). Source/proof:
`build/player-life-authority-qualified-v1-20261031`. Private wire/client/Bevy and
normal executable/bundle adoption remain open. Normal launching still uses the
preserved playable behavior; no new-mode multiplayer/native claim is made. Prior
checkpoints remain preserved; changes stay local.

# Active development — 2026-10-31: player health/life prerequisite qualified

P3-04 / P3-07: checked transient health, one scheduled respawn and nonzero per-actor
life generation pass eight new tests / 100 total core passes, formatting and denied-
warning workspace/all-target Clippy. Retaliation and damage application both refuse
old lives. [Contract and runtime acceptance](../gameplay/PLAYER_LIFE.md). Source/proof:
`build/player-life-core-qualified-v1-20261031`. World/transport/Bevy adoption remains
open; the current server still reports configured maximum player health. No new
full-workspace/native result is claimed. Prior playable checkpoints are preserved;
all changes remain local.

# Active development — 2026-10-31: creature retaliation policy prerequisite

P3-07 / P3-04: a bounded immutable recipe and fixed-tick retaliation state machine
now pass eight new tests / 92 total core passes, formatting and denied-warning
workspace/all-target Clippy. [Contract, acceptance and limits](../gameplay/CREATURE_RETALIATION.md). Source/proof:
`build/retaliation-core-qualified-v1-20261031`. This emits intents only; player
health/death/respawn and runtime/Bevy adoption are next. No new full-workspace or
native result is claimed. Prior playable checkpoints below stay preserved; all
changes remain local.

# Current checkpoint — 2026-10-31: existing-account character menu qualified

P3-03: the console launcher lists existing characters and offers N to create
another below the eight-character cap. A known incompatible-profile refusal returns
to selection without rewriting saves; temporary retirement conflicts keep their
bounded retry. Actual OIDC creation on an existing account, incompatible-to-compatible
menu recovery, two native players, rewarded gameplay and database/server restart
pass at 1920×1200 windowed with zero Vulkan diagnostics. Normal eleven-profile
launcher startup/cleanup passes all three modes. [Contract and proof](../client/CHARACTER_LAUNCHER_MENU.md).

Thirty focused Python checks, formatting and denied-warning workspace/all-target
Clippy pass. Rust/content/binaries are byte-for-byte unchanged from the previous
476-pass / 40-skip workspace and 30-contract SQL checkpoint; those suites were not
rerun for the five Python-file changes. Matched binaries/source/evidence:
`build/character-menu-qualified-v1-20261031`. This is console workflow; physical
terminal/browser input, a complete Bevy login UI and native Windows remain open.
Changes remain local. Prior checkpoints stay preserved.

# Prior checkpoint — 2026-10-31: character gameplay-profile preflight qualified

P3-03 / P3-02: enabled saved inventory/XP/quest profiles are checked in a read-only
transaction while the Selecting reservation is held, before issuing a game ticket.
Expected content incompatibility returns a clear nonretryable HTTP 409 and leaves
the SQL worker available. Missing optional state remains compatible. No saved data
is initialized, migrated or reseeded by this operation; active-owner checks remain.

Actual OIDC/native/SQL at 1920×1200 windowed passes refusal with no ticket, unchanged
legacy journal data through database/server restart, then fresh rewarded training,
loot/barter/equipment and rejoin. Zero Vulkan diagnostics on Linux RX 7900 XTX/RADV.
The client/core/network/content source is unchanged from the prior three-size
reward checkpoint; a new three-size server test is not claimed.
Final unchanged-source workspace: **476 tests / 40 explicit skips**
in 108 groups. Formatting, denied-warning Clippy, 24 focused Python checks
and 30 actual SQL contracts / 33 commands pass, including cancelled-answer and
bounded-queue preflight tests. [Contract and proof](../accounts/CHARACTER_PROFILE_PREFLIGHT.md). Matched binaries,
source, validator and evidence: `build/gameplay-profiles-qualified-v1-20261031`.
All changes remain local. General migrations, complete saved-value validation,
physical OS input and native Windows remain open. Prior checkpoints are preserved.

# Prior checkpoint — 2026-10-31: optional quest completion XP qualified

P3-10 / P3-11 / initial P3-16: the opt-in rewarded training quest now accepts at
the guide, counts three authoritative kills, then commits quest completion,
25 XP and its action receipt atomically. Ready at 75 XP becomes 100 XP / level 2
on the default XP curve. Recovered commands and rejoin/restart never award twice.
Standard Bevy guide controls display the configured reward. Item turn-in grants,
abandonment/repeatables, groups and a complete authored production zone remain open.

Actual two-account OIDC/encrypted/SQL native flows pass at 1280×720 and 1920×1200
windowed (zero Vulkan diagnostics), plus 3440×1440 borderless fullscreen (one
previously documented upstream surface-resize diagnostic per startup). Private
progress, personal loot, barter, equipment, reconnect, database/server restart and
backend-loss checks pass. Current binaries also pass the retained journal-only
native flow. The normal eleven-profile schema-2 launcher passes all three cleanup
modes; schema-1 ten-profile validation identity is preserved. Fresh compatible
characters are required; saved content profiles are never silently migrated.

Final unchanged-source workspace passes **475 tests / 37 explicit skips**
in 107 groups. Formatting, denied-warning workspace/all-target Clippy and
23 focused Python checks pass. Separately retained prerequisites cover 27 actual
SQL contracts / 32 commands and three actual OIDC/ticket/SQL retirement modes.
[Exact scope, prerequisites and proof](../gameplay/QUEST_TURN_IN_XP.md). Immutable source, matched optimized
binaries, validator and public evidence: `build/quest-turn-in-xp-qualified-v1-20261031`.
Native Windows, physical 4K, physical OS input and MMO population/performance
capacity are not qualified. All changes remain local; no commit/push this session.
Earlier journal-only and automatic checkpoints remain preserved.

# Stopped safely — 2026-10-30: initial persistent training-zone integration qualified

The combined two-account OIDC/encrypted/PostgreSQL native run passes at
1920×1200 on Linux (RX 7900 XTX, RADV/Vulkan). Each character independently
completes three kills, earns XP, claims one reward, barters and equips a distinct
item. Exact bags, hands, progress and latest item receipts survive reconnect and
database/server restart; ownership/replay fencing and backend-loss checks pass.
[Scope, fixture settings and limits](../accounts/PERSISTENT_ZONE_INTEGRATION.md).

**441 workspace tests pass / 30 explicit skips**, with unchanged final source.
Formatting, denied-warning workspace/all-target Clippy and nine Python helper tests
pass. Exact source, binaries and proof are preserved in
`build/zone-qualified-v1-20261030`; prior vendor and content checkpoints remain.
This combined flow is qualified at 1920×1200 only; prior vendor checks cover
1280×720 and 3440×1440 separately. Physical OS input, native Windows, 4K and
MMO-scale capacity remain unqualified. Accelerated qualification fixtures do not
change default gameplay balance.

Development is stopped at the user's request; all current repository changes are
prepared for commit and push, including concurrent story/Obsidian edits. Private
conversation exports stay local and ignored. This is initial P3-16 training
integration, not a completed authored production zone. P3-17/18 remain unspecified.
Earlier notes below are historical.

# Active development — 2026-10-30: initial P3-15 offline gameplay validator qualified

The ten-profile development bundle now has an offline validator using the actual
core/runtime schemas. It checks item/NPC/creature references and ability/resource/
status compatibility, bounds file reads/paths and reports deterministic exact-byte
hashes. [Tool, acceptance and limits](../gameplay/GAMEPLAY_CONTENT_VALIDATION.md). Runtime profile loading stays as
qualified; this manifest is an authoring check, not an authoritative world identity.

**441 workspace tests pass / 30 explicit skips**, with unchanged final source.
Formatting, denied-warning workspace/all-target Clippy, eight focused tool tests
and eight actual CLI refusal cases pass. Source inputs remain unchanged. Exact
source, tool/test executables, docs and proof: `build/gameplay-content-qualified-v1-20261030`.
All previously qualified vendor/gameplay source files remain byte-identical; the
playable checkpoint remains `build/vendor-qualified-v1-20261030` (actual SQL and
native purchasing at 1280×720, 1920×1200 and 3440×1440). No new runtime/native,
performance or MMO-capacity claim is made for this offline tool.

Next is a bounded P3-16 persistent training-zone integration check combining the
existing initial gameplay systems through login, play, logout and reconnect;
its acceptance still needs implementation/verification. Production authoring UI,
navigation/terrain/assets, general quest acceptance/turn-in and other remaining
systems stay open. P3-17/18 remain unspecified. Changes remain local/uncommitted;
concurrent story edits are untouched. Earlier notes below are historical.

# Active development — 2026-10-30: initial P3-12 live vendor barter qualified

The guide offers one positive-cost barter through the existing shared item
owner/sequence: one Training Token for three Training Stones. Live guide/session/
range checks precede acceptance; accepted queued/executing work survives logout.
The Bevy shop retains displayed offer/revisions and acknowledges committed items.
[Exact current behavior, evidence and limitations](../gameplay/VENDOR_BARTER_FOUNDATION.md).

**433 workspace tests pass / 30 explicit skips**, with unchanged final source.
Formatting, denied-warning workspace/all-target Clippy, nine Python helper tests,
twenty actual SQL contracts/twenty-six commands, actual item/reward/vendor retirement
and mixed-launcher cleanup pass. Two actual OIDC/native accounts pass purchases,
own SQL/UI comparison, close, reconnect, database/server restart, distant restore
and backend failure at **1280×720, 1920×1200 and 3440×1440 fullscreen**. Actual
widgets were inspected. Windowed GPU validation is clean; fullscreen records only
one specifically allowed upstream wgpu resize diagnostic per startup. Physical
4K, physical OS input and native Windows remain unqualified.

Exact source, five executed binaries, non-story docs and proof are frozen at
`build/vendor-qualified-v1-20261030`; earlier checkpoints remain preserved. Currency,
selling, stock/buyback, general quest acceptance/turn-in and production NPC/player
lifecycle remain open. No new frame-rate or MMO-population claim is made.
Next is a small P3-15 offline gameplay-content validation slice using the existing
checked schemas. P3-17/18 remain unspecified. Changes remain local/uncommitted;
concurrent story edits are untouched. Earlier notes below are historical.

# Active development — 2026-10-30: P3-12 barter database prerequisite qualified

The positive-cost barter now has an atomic backpack cost/output/receipt transaction
and uses the existing bounded critical worker. Exact latest retries recover without
another charge; superseded/conflicting input rejects. [Exact scope/proof](../gameplay/VENDOR_BARTER_FOUNDATION.md).

**Twenty actual SQL contracts/twenty-six commands pass**, including three new
purchase contracts: rollback, owner/world/byte binding, shared-revision races,
full-bag recovery, cancelled answers, queue saturation, backend loss and actual
process/database restart. Eight barter/36 core regression tests remain qualified;
core source is unchanged. Workspace check, formatting and denied-warning Clippy
pass. Exact prerequisite source/probe/proof: `build/vendor-store-qualified-v1-20261030`.

Live NPC/range entitlement, accepted item-owner retention, encrypted purchase
commands and shop UI remain open. No native purchase or new full-workspace claim
is made. The prior playable NPC/display remains frozen at
`build/dialogue-qualified-v1-20261030`: 418 workspace passes/27 skips and actual
OIDC/native dialogue at 1280×720, 1920×1200 and 3440×1440. P3-17/18 remain unspecified.
All changes remain local/uncommitted; story edits are untouched. Earlier notes
below are historical.

# Active development — 2026-10-30: initial P3-12 informational dialogue qualified

One noncombat guide now supports private authoritative branches, bounded Renet
requests/acknowledgements and a standard Bevy panel. E talks, F1–F4 or buttons choose,
Esc closes without exiting, and walking away closes the session. Clicks retain the
observed choice/revision. [Exact source/evidence/limits](../gameplay/NPC_DIALOGUE_FOUNDATION.md).

**418 workspace tests pass / 27 explicit skips**, with unchanged final source.
All seventeen SQL contracts/twenty-three commands separately pass; ten private-asset
cases remain skipped. Formatting, denied-warning workspace/all-target Clippy and
nine helper tests pass. Two actual OIDC accounts/native encrypted clients pass at
**1280×720, 1920×1200 and 3440×1440 fullscreen**: distinct branches, actual Bevy
keyboard/picking, close/reopen/walkaway, fresh sessions after reconnect/database/
server restart, distant restore and backend loss. Informational dialogue creates
no item/reward/XP/objective records. Actual panels were inspected. Windowed GPU
validation is clean; fullscreen has one or two specifically allowed upstream wgpu
resize diagnostics per startup and no other errors. Physical 4K/Windows remain open.

The mixed Scorch/resources/statuses/creature/equipment/reward/XP/objective/dialogue
launcher passes all three cleanup modes. Exact source, three executed binaries,
docs and proof: `build/dialogue-qualified-v1-20261030`. Previous checkpoints stay
preserved. This is the initial informational slice: vendors, quest acceptance/
turn-in, production NPC art, occlusion and real player-death closure remain open.
No new frame-rate or MMO-population claim is made. P3-17/18 remain unspecified.
All changes stay local/uncommitted; story edits are untouched. Earlier notes below
are historical.

# Active development — 2026-10-30: initial P3-11 quest objective slice qualified

One opt-in three-kill objective now uses trusted current-life facts, an atomic
XP/objective transaction, accepted-work retirement, private committed observations
and a standard Bevy journal. Completion grants no extra items or XP.
[Exact behavior, evidence and limits](../gameplay/QUEST_OBJECTIVES_FOUNDATION.md).

**396 workspace tests pass / 27 explicit skips**, with unchanged final source.
All seventeen actual PostgreSQL contracts/twenty-three commands separately pass;
ten private-asset skips remain skips. Formatting, denied-warning workspace/all-target
Clippy and nine Python helper tests pass. Actual OIDC/encrypted-ticket/SQL lease
checks retain accepted objective work through logout without duplicate credit.

Two actual accounts/native encrypted clients pass at **1920×1200 windowed** and
**3440×1440 fullscreen**: distinct own 1/3 versus 3/3 journals, completion after
XP caps, reconnect, database/server restart, distant restore and backend failure.
Actual widgets were inspected. Windowed GPU validation is clean; fullscreen has
one documented upstream wgpu resize diagnostic per startup and no other errors.
The ordinary 1280×720 mixed Scorch/resources/statuses/equipment/reward/XP/objective
launcher passes all three cleanup modes. Physical 4K and native Windows remain
unqualified. No new performance or MMO population capacity claim is made.

Exact source, four executables, documentation and proofs:
`build/quests-qualified-v1-20261030`. Prior checkpoints remain preserved. Next is
the bounded [P3-12 dialogue foundation](../gameplay/NPC_DIALOGUE_FOUNDATION.md), currently
plan only. General quest acceptance, dialogue/turn-in rewards and vendors remain
open. P3-17/18 remain unspecified. All changes remain local/uncommitted; concurrent
story edits are untouched. Nothing was pushed. Earlier notes below are historical.

# Active development — 2026-10-30: P3-11 objective core/database prerequisite qualified

One checked development objective and its durable kill receipts now share an
atomic transaction with enabled XP. Completion stays finite; unfinished objectives
can advance after XP caps. Existing XP-only callers retain their own transaction.
[Exact scope and next acceptance](../gameplay/QUEST_OBJECTIVES_FOUNDATION.md).

Thirty focused core/item tests pass, including five objective tests. All seventeen
actual PostgreSQL contracts/twenty-three commands pass: coupled rollback, old-event
replay, competing recipients, cancelled answers, queue saturation, terminated
backend and actual database/process restart. Formatting, workspace/all-target
check and denied-warning Clippy pass. Exact prerequisite source, probe and proof:
`build/quests-store-qualified-v1-20261030`.

Live quest credit, accepted-work retirement integration, private observations and
the Bevy journal remain open. No new full-workspace or native quest result is
claimed. The qualified P3-10 game/display source and executables remain frozen at
`build/progression-qualified-v1-20261030` (388 tests/24 skips, native 1920×1200 and
3440×1440, 808.60 FPS empty-world baseline). Changes are local/uncommitted; story
edits remain untouched. Earlier notes below are historical.

# Active development — 2026-10-30: initial earned XP and display slice qualified

P3-10's first opt-in slice now connects authoritative fatal-hit facts to atomic
victim-life receipts, committed private XP observations and a standard Bevy
level/bar. Accepted executing/distinct queued XP survives logout and prevents
character reuse until completion. Item pickup and item revisions are independent.
[Exact behavior and limits](../gameplay/EXPERIENCE_LEVELING_FOUNDATION.md).

**388 workspace tests pass / 24 explicit skips**. All fourteen SQL contracts/twenty
commands separately pass; ten private-asset skips remain skips. Formatting,
denied-warning workspace/all-target Clippy, five account-helper tests and four
GPU-policy tests pass. Actual OIDC/encrypted-ticket/SQL retirement proof passes.

Two actual OIDC/native encrypted clients pass kill-to-level, each own UI,
rejoin/database/server restart, distant restore and backend-loss checks at both
**1920×1200 windowed** and **3440×1440 borderless fullscreen**. The normal window
now defaults to 1920×1200; `--window-size` selects dimensions and F11 toggles
fullscreen. Mixed Scorch/resources/equipment/reward/XP launcher checks retain
1280×720 and pass all three cleanup modes. 3840×2160 is accepted configuration;
this 3440×1440 desktop clamps oversized windows, so physical 4K is unqualified.
[Window options and exact display evidence](../world/DEVELOPMENT_WORLD.md).

Linux RX 7900 XTX / RADV / Mesa 26.2.6 / Vulkan was inspected. Windowed validation
is clean; fullscreen records one specifically documented wgpu resize diagnostic
per startup and rejects other errors. The same release client passes a validation-
off, single-client empty-world tour at **808.60 FPS uncapped, 1920×1200**, with
834 loaded / 753 retired chunks and zero missed server simulation deadlines.
This is not crowded MMO capacity or a native Windows result.

Exact source, binaries and evidence: `build/progression-qualified-v1-20261030`.
Prior reward/core-store checkpoints remain preserved. Next is the bounded
[P3-11 objective foundation](../gameplay/QUEST_OBJECTIVES_FOUNDATION.md); no quest
code or journal is implemented yet. P3-17/18 remain unspecified. Changes are local/
uncommitted; concurrent story edits are untouched. Nothing was pushed.
Earlier checkpoint notes below are historical.

# Paused — 2026-10-30: P3-10 experience core/database prerequisite qualified

Stopped at the user's request after finishing this prerequisite. Checked progression
profiles, integer level/XP proposals and durable atomic victim-life receipts are
implemented on the existing bounded async worker. Old-event replay returns current
committed progress without another award; cap, rollback, cancelled replies, queue
saturation, competing recipients, backend loss and real restart checks pass.
[Exact scope and remaining acceptance](../gameplay/EXPERIENCE_LEVELING_FOUNDATION.md).

**25 focused core/item tests pass**, including six progression tests. All fourteen
actual PostgreSQL contracts/twenty qualification commands pass. Formatting,
workspace/all-target checks and denied-warning Clippy pass. Exact source, store
probe and evidence: `build/progression-store-qualified-v1-20261030`.
Live kill-to-XP integration, admission/retirement integration, encrypted XP
observations and Bevy XP UI remain open. No new full-workspace or native XP result
is claimed; this prerequisite does not establish playable progression.

The qualified P3-09 source/executables remain frozen at
`build/rewards-qualified-v1-20261030` (**379 tests / 21 skips**, actual SQL,
native two-account reward/rejoin/restart, ordinary launchers and 805.97 FPS empty-
world baseline). Changes remain local/uncommitted; concurrent story edits are
untouched. Nothing was pushed. Earlier checkpoint notes below are historical.

# Active development — 2026-10-30: initial personal reward slice qualified

P3-09's first opt-in training-kill reward is qualified: authoritative fatal-hit
credit, durable nonrepeatable availability, explicit ordered pickup, atomic items/
consumption/receipt and a standard Bevy widget. Two actual OIDC/native encrypted
clients retain each own items through rejoin, real database/server restart,
distant restore and backend-loss fail-closed behavior. Scorch-to-reward pickup
and ordinary CLI interruption/child-failure/cancelled-login cleanup pass too.
[Exact behavior and limits](../gameplay/LOOT_REWARDS_FOUNDATION.md).

**379 workspace tests pass / 21 explicit skips**, formatting and denied-warning
workspace/all-target Clippy pass. All eleven SQL contracts/seventeen commands
separately execute successfully, including full-bag retention, rollback and
latest-receipt recovery; ten private-asset skips remain skips. Accepted executing
and distinct queued offers, as well as pickup, retain character ownership through
logout/retirement. The ordinary legacy backpack launcher also passes.

Native screenshots were inspected on Linux RX 7900 XTX / RADV / Mesa 26.2.6,
1280×720, with Vulkan validation. The same release binaries pass an empty-world
one-client movement baseline at **805.97 FPS uncapped**, validation off. This is
not MMO capacity or a native Windows result. Exact source/binaries/evidence:
`build/rewards-qualified-v1-20261030`. Prior equipment/store checkpoints remain
preserved. Changes stay local/uncommitted; story edits remain untouched.

Next is [P3-10 experience and leveling](../gameplay/EXPERIENCE_LEVELING_FOUNDATION.md):
its proposed small curve, durable kill receipts, retirement and independent own-
character UI contract are documented. No progression code/award/UI is implemented
in the reward checkpoint. Broader loot/groups/instances and production balance
remain separate work; P3-17/18 stay unspecified.

Earlier checkpoint notes below are historical.

# Active development — 2026-10-29: initial status-effect ability qualified

P3-06's first opt-in Scorch slice is qualified: checked definitions, server-owned
periodic damage and refresh, bounded independent sources, source/target cleanup,
encrypted status observations and standard Bevy selected-target indicators.
[Behavior, exact evidence and limitations](../gameplay/STATUS_EFFECTS_FOUNDATION.md).

**336 workspace tests pass**, with fifteen explicit skips. All five PostgreSQL
contracts separately execute and pass; ten private-asset skips remain skips.
Formatting, workspace/all-target denied-warning Clippy and five HTTP helper tests
pass. The standalone server dependency graph remains headless.

Two native encrypted clients pass impaired UDP, Vulkan validation, moving casts,
mana depletion/recovery, 84 periodic hits and four deaths/respawns each, with
protected hit cues under 32,768 cosmetic requests per client. Own/other status
labels and cleared state are visible; screenshots were inspected on Linux
RX 7900 XTX / RADV / Mesa 26.2.5 kisak, 1280×720. Ordinary status/resource/zero-cost
launchers and the actual OIDC/PostgreSQL mixed backpack launcher pass cleanup.
Exact source, binaries and evidence: `build/status-qualified-v1-20261029`.

This is an initial periodic-damage slice, not all of P3-06 or persistent combat.
Player damage/death, healing, dispels, crowd control, class scaling, durable combat
and native Windows remain open. P3-07 creature AI and its minimum P4-03 navigation
prerequisite are now in [offline bake/route prerequisite work](../gameplay/CREATURE_AI_FOUNDATION.md);
offline central/far saved-terrain packages and headless patrol timing/replication
checks pass; client integration and native qualification are in progress. P3-17/18 stay unspecified. Changes remain local
and concurrent story edits are untouched. Earlier checkpoints below are historical.

# Active development — 2026-10-29: initial durable backpack qualified

P3-05's first opt-in backpack slice is qualified: checked item definitions and
sixteen slots, conserved move/merge/swap/split proposals, durable atomic mutations,
latest-intent recovery and standard Bevy widgets. Neither queue acceptance nor a
client-side proposal is acknowledged as a committed item change.
[Exact behavior, proof and limits](../gameplay/INVENTORY_FOUNDATION.md).

**322 full workspace tests pass**, with fifteen explicit skips; formatting and
workspace/all-target denied-warning Clippy pass. All five PostgreSQL contracts
are separately executed on the final source, including dropped-response recovery,
concurrent conflicts, queue saturation, actual blocked-backend loss and clean
process restart. The other ten skips require private assets. Five HTTP helper tests
pass. Skips are never counted as passes.

Actual OIDC/encrypted-ticket/PostgreSQL lease checks retain both joined and
never-joined characters until accepted item work finishes. An already committed
pose alone cannot release a pending item transaction. Two real native encrypted
clients perform six durable changes and one rejected split each through Bevy
widgets; distinct arrangements match each own character's SQL contents through
rejoin, actual database/authority restart, changed spawn and backend loss.
Screenshots were inspected; Vulkan validation and 4×4 cell-layout checks pass on
Linux RX 7900 XTX / RADV NAVI31 / Mesa 26.2.5 kisak, 1280×720.

`python3 tools/play.py --account-login --inventory` opts in using the configured
local OIDC/PostgreSQL boundary. Press I, select an item then a destination; Split
one changes the next operation. Add `--resources --spell-feedback` to load those
profiles too. The ordinary mixed launcher passes interruption/child failure and
pending-browser cancellation, with owned children/tickets removed and database
ownership closed. Exact source/binaries/evidence:
`build/inventory-qualified-v1-20261029`. Prior resource/admission checkpoints remain
preserved. [Resources and their separate performance proof](../gameplay/STATS_RESOURCES.md).

This is the first development backpack, not all of P3-05: equipment, instances,
item use/destruction, currency, trade, vendors and rewards remain open. Durable
items do not persist transient vitals/combat or complete the persistent zone.
Production account hardening and native Windows remain open. Next is the scoped
[P3-06 status-effect ability](../gameplay/STATUS_EFFECTS_FOUNDATION.md); its checked definitions, authoritative timing and encrypted two-client replication
pass focused tests. Native presentation and integrated regression qualification are
in progress. Engineering changes remain local/unpushed and concurrent story
edits are untouched. Earlier checkpoint notes below are historical.

# Current development checkpoint — 2026-10-29: persistence qualified

P3-02's initial ordinary-position persistence slice is qualified against actual
PostgreSQL 16.15. Two native encrypted clients save authoritative checked f64
positions, restart both database and server, reconnect in reversed order and
restore their own positions around 15 km despite a changed default spawn. Stable
character/owner IDs survive; runtime actor/world identity is fresh. Wrong-world
startup rejects before listen, and actual database backend loss fails the session
closed. [Exact behavior and evidence](../accounts/PERSISTENCE_FOUNDATION.md).

**284 workspace tests pass**, with 12 explicit skips (ten private fixtures and two
actual-PostgreSQL tests separately executed successfully); formatting and denied-
warning all-target Clippy pass. Native integrated persistence/combat/UI/feedback
passes under impaired UDP with 9,728 cosmetic requests per client and all critical
cues delivered. Launcher interruption/child-failure cleanup closes database
ownership too. The persistence-disabled one-client empty-world baseline passes at
821.84 FPS uncapped, validation off; this does not establish MMO capacity.
Qualified artifacts: `build/persistence-qualified-v1-20261029`.

`python3 tools/play.py --persistence` opts into the development database boundary
using private `THEIA_DATABASE_URL` (numeric loopback only); add `--spell-feedback`
for combat/UI/effects. Ordinary launch still works without database configuration.
This uses trusted development issuer slots, not external accounts. Character
creation/selection, inventory/economy durability, power-loss recovery, process
handoff, native Windows and production database transport remain open. Owned test
clusters/processes stopped and plaintext password files were removed.

Next is P3-01 provider-neutral OIDC, validated against an owned local Keycloak
fixture, as selected by the user. Its initial scope and acceptance checks are in
[AUTHENTICATION_FOUNDATION.md](../accounts/AUTHENTICATION_FOUNDATION.md). The provider
fixture has passed discovery and a real authorization-page/PKCE code exchange;
application verification, internal sessions and game admission remain unimplemented.
Production identity-provider selection stays open. Engineering changes remain
local/uncommitted; nothing was pushed and story edits remain untouched.
Earlier checkpoints below are historical.

# Current development checkpoint — 2026-10-29

P2-14's initial action-slot/health/cast/cooldown UI is qualified. Standard Bevy
widgets and the Digit 1 shortcut share the existing bounded cast-request path;
all values come from authoritative health/tick deadlines. Two actual clients pass
impaired encrypted UDP, five pointer presses/five widget requests plus five
keyboard requests each, <0.47 px actual fill-width error and integrated
movement/targeting/damage/death/respawn/critical cues. [Exact evidence](../client/COMBAT_UI.md).

**280 workspace tests pass**, ten private-fixture skips, denied-warning
workspace/all-target Clippy and formatting. A first full-build Rust linker
segmentation fault is retained; the serial retry completed successfully.
Native critical-only quality, isolated PCM, same-binary ordinary baseline
(832.17 FPS uncapped, one empty-world client, validation off) and real two-client
UI-only/feedback launcher interruption/child-failure cleanup pass. Binaries and
original data are preserved in `build/combat-ui-qualified-v1-20261029`.

Run `python3 tools/play.py --combat` for the clickable slot and bars, or
`--spell-feedback` for the original spatial effects/audio too. Tab selects,
Backspace clears; press the slot or Digit 1 to cast. This is one development slot,
not a production multi-bar editor, full accessibility/responsive UI, player HP,
physical OS input, Windows execution or population-capacity qualification.

P3-02 persistence is now in progress. Actual PostgreSQL store/migration/worker
checks pass, including ownership, stale/invalid writes, transactional rollback,
bounded coalescing and cancellation/backend-loss behavior. The server adapter is
wired; live save/restore acceptance is pending. See `docs/accounts/PERSISTENCE_FOUNDATION.md`. No PostgreSQL system service was
installed; the owned test server is stopped. External identity-provider choice
remains open. All changes stay local/uncommitted; story edits remain untouched.
Earlier checkpoints below are historical.

# Current development checkpoint — 2026-10-28

The initial P2-13 spell feedback slice is qualified: original standard Bevy
meshes/materials and spatial audio follow actual encrypted server outcomes,
including damage/death after target retirement. Combat profile 2 binds checked
global cue positions and ability IDs; old combat-profile clients fail admission.
The full workspace run passed **278 tests** (ten private-fixture skips); final
client tests, denied-warning all-target Clippy and formatting also pass.
[Exact native evidence, hashes, prior failure and limits](../client/SPELL_FEEDBACK.md).

Run `python3 tools/play.py --spell-feedback` (optionally `--clients 2`): Tab selects,
Digit 1 casts, Backspace clears. The normal saved-terrain/prediction launch,
selection-only `--targeting` and UI-only `--combat` remain available; these modes
keep audio disabled. Two native Linux/Vulkan clients passed impaired UDP with
10,240 synthetic cosmetic requests each: all 18 critical cues per client played
and appeared under concurrent cosmetic load, with zero critical overflow/event
gaps/large movement displacements. Peak visuals/voices were 50/26, within 64/32.
Critical-only quality and live visual/audio origin shifts also pass.

Owned isolated audio captures contain actual cue PCM, no foreign streams or
default-sink changes; private sinks were removed. The same-binary one-client empty
baseline passed at 826.78 FPS uncapped with validation off; this is not MMO
capacity. Actual two-client feedback launcher interruption/child-failure cleanup
passed. Binaries/data are preserved in `build/spell-feedback-qualified-v1-20261028`.

Stopped safely after this completed slice at the user's request. Next planned
work is P2-14 clickable action-slot and clearer health/cast presentation; it has
not started. Broader combat/AI/navigation, persistence/rewards, native Windows,
physical keyboard/mouse delivery, production sound design and population scale
remain open. All engineering changes remain local and uncommitted; nothing was
pushed. Story edits were left untouched. Earlier checkpoints below are historical.

# Current development checkpoint — 2026-10-26

Resumed after user commit `9497a18`. The input-agreement diagnostic gate now passes
236 full workspace tests (ten private-fixture skips), denied-warning Clippy/fmt,
actual saved/generated impaired UDP and an uncontended 600-second eight-peer soak.
Both simulation and I/O record zero missed deadlines in the uncontended run;
identity return, bounded terrain residency, diagnostic counts and cleanup pass.
[Input evidence](../networking/PREDICTION_INPUT_DIAGNOSTICS.md), [soak evidence](../world/SAVED_TERRAIN_SOAK.md).
Severe-link errors up to 1.6085 m remain documented; stopped convergence is not a
smoothness guarantee. Native Windows and MMO population capacity remain open.

P1-11's bounded ability-data prerequisite is now qualified: immutable validated
JSON, mobile-casting defaults, off-GCD options and ceiling simulation-tick timing.
All 16 core tests, workspace/all-target Clippy/fmt and actual offline validation at
20/30/60 Hz pass. [Ability data](../gameplay/ABILITY_DATA.md). These checks follow the movement
checkpoint; no combined 241-test result is claimed. Live targeting/casts/damage
and the rest of P1-11/P2-11–14 remain open. All new changes stay local.

## Previous checkpoint

# Current checkpoint — stopped safely, 2026-10-26

The user requested stopping. No soak is running; the final diagnostic full-suite
relink was safely interrupted. Changes remain local and uncommitted.

The actual 600-second, eight-peer saved-terrain soak passes identity return,
bounded residency and zero missed simulation deadlines. Separate I/O pump misses
under concurrent builds remain recorded. [Soak evidence](../world/SAVED_TERRAIN_SOAK.md).
The poor-link test passes movement/convergence at 20/30 Hz and safe suspension
outside the 60 Hz latency window. [Envelope](../networking/PREDICTION_LATENCY.md). That checkpoint
passes 235 workspace tests (ten private-fixture skips), denied-warning Clippy/fmt,
221 asset Python tests and four GLB alignment tests.

The subsequent bounded input-agreement diagnostics are implemented; all 11 focused
history tests and workspace/all-target denied-warning Clippy pass. Their final
full-suite/real-UDP run was interrupted, so these new counters have no completed
runtime qualification. [Diagnostic checkpoint](../networking/PREDICTION_CONTRACT.md). Resume with
that verification before interpreting the remaining correction outliers. No next
feature is active; no native Windows or MMO population capacity is qualified.

Current continuation, 2026-10-23 — P1-10/P2-06/07 and initial P3-13:
[saved continental terrain](../world/SAVED_TERRAIN.md), with the existing coordinate,
controller, readiness and prediction prerequisites. Acceptance is recorded there;
saved terrain now passes full runtime/default adoption checks. The user resumed work.
The matched-tick/render diagnostics and bounded rate prediction clock also pass
234 Rust tests and native Linux comparisons; [clock evidence](../networking/PREDICTION_CONTRACT.md).
The actual eight-peer, 180-second headless saved-terrain soak passes;
[scope, remaining checks and safe stop](../world/SAVED_TERRAIN_SOAK.md). Work is stopped
at the user’s request; changes remain local and uncommitted.
Earlier queues/stops below are dated historical context. No region/shard service
or complete P3-13 acceptance is implied.

Current target correction, 2026-10-22: the user adopted a 16 km × 16 km graybox
world with the POLYGON development player. See [scope and evidence](../world/GRAYBOX_WORLD.md).
This keeps Bevy/Avian/Renet and authoritative movement, freezes forest reproduction,
and introduces bounded procedural terrain residency rather than expanding the old
fixed-frame imported-package experiment to claim continental streaming. Future
persistent terrain remains offline-generated/authored and saved as versioned chunks.

# Active architecture alignment

P1-06/08 and P2-04 continuation, 2026-10-22: completed-step command timing and
the bounded headless reconciliation core now use the qualified shared controller.
Per-actor movement streams are distinct from world incarnations; replay is capped
at 64 steps with explicit readiness/teleport/collision/overflow resets. Scheduled
delivery tests exercise Avian seam/jump correction at 20/30/60 Hz. The actual Renet authority/client now select the explicit prediction profile for
the graybox launcher. Real encrypted impairment, native camera/animation and
teleport/held-jump resets pass; the retained path remains available through
`--no-prediction`. Wider latency/load and native Windows remain unqualified. [Contract](../networking/PREDICTION_CONTRACT.md).

The [shared image continuation](../assets/SHARED_IMAGES.md) implements immutable PNG
dependencies and variant-aware standard Bevy image paths. Actual town extraction
preserves geometry/materials/PNG bytes and leaves shared images outside its new
GLB. This is not terrain partitioning or measured streaming capacity; real graph
pruning, terrain/collision partitioning and measured budgets remain before
default adoption. Current executed qualification is recorded in status.

The [geometry contributor continuation](../world/CHUNK_CONTRIBUTORS.md) now implements
schema-2 bound package envelopes, complete-cell residency/readiness and actual
collider/Bevy hierarchy checks. Current qualification is separate in status.
Measured embedded images dominate the town package, so shared immutable image
bindings precede real terrain/collision partitioning. The launcher remains
monolithic; this does not establish source-model fidelity or production budgets.

The [paired handover continuation](../world/CHUNK_HANDOVER.md) implements opt-in authority
lookahead/offers, bounded hidden Bevy preparation, exact retirement barriers,
retained local/remote/recovery coverage and matching live Avian generation
publication. Original-fixture qualification does not establish geometry ownership
for the imported town. The default remains monolithic; contributor geometry,
partitioning and wider content/streaming budgets remain row-5 work.

The [movement-boundary continuation](../world/CHUNK_BOUNDARIES.md) now constrains input
and gravity projections to authoritative/client coverage, including missing
corners. Support validation/fallback preserves ordinary capsule contacts and
fixes the large-convex-floor regression. Actual paired rendered retirement is
still open; initial chunk startup and the monolithic launcher remain in place.

The 2026-10-20 [readiness continuation](../world/CHUNK_READINESS.md) adds wire/ALPN 9
acknowledgements bound to the exact accepted report and a fixed simulation tick.
Client confirmation also waits for a post-application snapshot. Rendering remains
initial-only; actual retained presentation, paired replacement and tile ownership
are still row-5 work. See [current qualification](../STATUS.md).

Updated 2026-10-19, Australia/Sydney. The user instructed: “Make all changes needed
to align.” The handoff is now the active target for this repository. This record
supersedes unresolved policy notes in the earlier audit; it does not label future
game features as implemented. Work stays local in `theia-mmo`.

## Resolved direction

- Keep the repository and migrate tested foundations in place. The actual remote
  is `https://github.com/code-studio-au/theia-mmo.git`; the handoff's old engine URL
  is a source-document error, not an implementation destination.
- Renet with authenticated/encrypted `renet_netcode` transport is the initial
  target. Existing Quinn code is the migration baseline. No Renet failure or
  fallback decision has occurred.
- Avian is the initial physics target. Global positions use f64 and local
  rendering/physics frames use bounded f32; the existing tile controller remains
  a compatibility fixture until the runtime migration passes its tests.
- Predominantly static collision replaces the old absolute static-world rule.
  Scripted authoritative elevators/platforms are allowed. Vegetation wind/bending
  is presentation-only unless a gameplay collider is explicitly required. Doors,
  buildings and ordinary props remain static. Character pass-through remains.
- Use the supplied Pn-nn task identifiers, overlapping workstreams and delivery
  gates. Keep P3-17/18 blocked and refine actual prerequisites before each slice.
  Do not resume house-by-house collision authoring as the general solution.

## Qualified schema-3 content/default adoption — 2026-10-20

General static meshes, explicit spawns and zero-spawn chunks pass actual native
mesh/map and chunk lifecycle checks. The launcher defaults to town revision 2;
actual default-launch tests verify ID/revision and cleanup. Zero-delta Avian
refresh and mesh-room camera regressions are fixed. [Scope](../world/GENERAL_COLLISION.md).
Moving-actor chunk activation, normal residency, skeleton contracts and source
collision fidelity remain open.

## Normal imported-map movement adoption

Normal imported authority now uses the [shared controller](../world/KINEMATIC_CONTROLLER.md)
with validated cached development spawns, finite-world-only collision barriers,
local body support and observable per-actor recovery. Highest-surface selection
is confined to trusted legacy spawn initialization. The four content/physics
world-boundary walls are not introduced into individual residency chunks.
General collision mesh authoring, explicit spawn metadata and moving-actor/chunk
activation remain open; conservative authored routes stay regression fixtures.

## Shared graybox kinematic controller

[One static-world capsule controller](../world/KINEMATIC_CONTROLLER.md) now drives
fixed-step graybox authority and offline motion. Actual Avian geometry qualifies
walls, headroom, steps/slopes, stacked floors, falling/jumping and nonblocking
actors. Wire v7 adds held-level jump; authority owns motion state. Imported map
controller migration and live chunk/actor activation remain open. Existing map
routes remain compatibility regressions.

## Actual Bevy chunk publication diagnostic

[The real client diagnostic](../world/CHUNK_PRESENTATION.md) now consumes bounded
residency with actual GLB scenes, hidden hierarchy staging, retained roots and live
Avian bodies published together. Pixel checks and live BVH/capsule queries qualify
replacement, failed glTF rollback and unload at the origin and distant signed
frames. The normal map remains monolithic. Next is general shared movement and
explicit moving-actor/authority activation before production chunk adoption.

## Bounded chunk-residency precursor

[Original chunk fixtures](../world/CHUNK_RESIDENCY.md) now exercise actual bounded
package reads and Avian load/unload, checked global ownership/query frames and
protected-owner/corrupt-candidate rollback. The normal tile remains monolithic;
visual descriptors do not count as rendered roots. Next is a bounded standard-
Bevy consumer/publication proof before live adoption and the general controller.

## Versioned content-package continuation

[Bounded package manifests](../world/CONTENT_PACKAGES.md) now bind stable logical IDs,
revisions and collision/visual bytes in normal map development. The headless
server verifies collision without visual I/O; clients additionally stream visual
verification. Real secure admission rejects a stale package revision. Existing
monolithic map/collision limits remain. Continue with bounded chunk ownership/
residency and general controller contracts; no streaming or general multi-floor
movement is implied by a content fingerprint.

## Bounded scheduler qualification continuation

The [actual Renet scheduler qualifier](../networking/SCHEDULER_QUALIFICATION.md) exercises eight
authenticated peers at 20/30/60 Hz, bounded burst/replay inputs, simulation-time
expiry, a controlled authority executor stall and recovery, and budget removal.
Fixed-memory timing histograms distinguish simulation and pump work. The server
retains its skip policy and prototype capacity. Full-map/render/crowd/soak and
broader action commands remain open; continue with general content/controller
contracts rather than expanding bespoke houses.

## Client render/static-physics rebase continuation

[Client render and Avian rebasing](../world/FLOATING_ORIGIN.md) now reprojects canonical
scenery roots and actual collider Positions/Transforms in one frame, with stable
global interpolation and converted camera queries. Server query scenes remain
fixed to the bounded fixture. Multi-chunk ownership and dynamic-body rebasing are
not delivered. Earlier fixed-client-anchor notes below record the prior slice.

## Earlier runtime coordinate/identity continuation

[The bounded coordinate/identity migration](../world/COORDINATES_IDENTITY.md) now uses
checked global authority poses, epoch/origin wire v6 and consistent relative
presentation in both transports. Snapshot wire frames rebase live. Client render
and Avian content anchors remain fixed for the fixture; automatic render/physics
origin shifting, content ownership and general region/entity replication remain
open. Earlier foundation-contract-only descriptions below record previous stages.

## Earlier executable continuation

The user now prioritizes foundations over playability. Follow the
[dependency-based execution order](../archive/engineering/EXECUTION_ORDER.md). The
[Renet executable bridge](../networking/NETWORKING_RENET.md) now carries real application
sessions with local short-lived tickets and world-checked welcomes; existing wire
v5/local fixture poses are retained. The
[bounded local network qualification](../networking/RENET_QUALIFICATION.md) now passes and
Renet is the launcher default; live coordinates/identity are the next gate. This
does not close the full P1-07/P2-02 task scopes or introduce external account authentication.

## Earlier initial foundation slice

**P1-02/P1-03:** `theia-core` is a renderer- and transport-independent crate with
checked `GlobalPosition`, bounded `LocalPosition`, `LocalFrame`, integer `ChunkId`
and 128 m initial chunk convention. Frame subtraction occurs in f64 before the
f32 conversion. Invalid/out-of-frame positions are rejected rather than clamped.
Rebasing derives local state from global truth. Tests cover positive/negative
billion-metre origins, centimetre offsets, round trips, origin changes and
half-open chunk ownership across negative and positive seams. These are domain
contracts; no large-world client/server pose or streamed terrain integration is
claimed. Region ownership and automatic origin shifting remain later work.

**P1-05/P1-06/P1-12:** simulation supports 20, 30 and 60 Hz, defaulting to 30.
Configuration is locked once actors join or simulation starts. Movement uses
the configured fixed dt; input expiry preserves approximately one third of a
second, rounded up to a whole tick. `TickRate::ticks_for` provides checked
simulation-time duration conversion for future ability timers. Input sampling
remains independently at 30 Hz; rendering stays independent.

The server uses skipped missed deadlines, not an unbounded catch-up burst.
Gameplay time slows if deadlines are missed; skipped wall time does not advance
cooldowns or movement. `TickMetrics` records steps, work duration, lateness and
missed-deadline observations; shutdown emits `simulation_summary`. This is
instrumentation, not loaded scheduler qualification. Full overload/queue-pressure
and adverse-network benchmarking remain open.

Snapshots now carry validated server `tick_hz`. Client movement-speed estimates
and remote interpolation use that rate. Wire and ALPN are version 4; old and new
executables must not be mixed. Existing bounded intents, applied sequence numbers,
authority checks and eight-peer prototype cap are retained.

**P1-07/P1-08:** Renet and `renet_netcode` are pinned at 2.0.0. The transport
contract has separate unreliable movement and prioritized reliable event channels,
8 KiB per-channel queue limits and a 2,400-byte per-update sending budget. Secure
constructors use server-side private keys and signed/encrypted connect tokens;
no unsecure-mode shortcut is exposed by these helpers. Tests use two real UDP
clients against the existing authority, verify replicated movement/acknowledgement,
reliable welcome delivery and disconnect cleanup, and reject a wrong issuer.
Test tokens/keys stay in memory and are not logged or saved.

This is the first transport proof. The desktop launcher still uses Quinn. General
session admission, an external identity provider, short-lived single-use tickets,
ticket replay handling, world handshake, full client migration, rate enforcement,
loss/delay/reorder/reconnect and measured bandwidth acceptance remain unfinished.
The bounded test harness is not the production Renet server implementation.

## Avian runtime migration

The user has adopted the development revision. Avian `0.8.0-dev` is pinned at
`1070759b2145dc078abedace91dc7fe78013a45c` with exact Bevy `0.20.0` and is now active
in the normal client, shared movement queries and headless authority. Published
Avian 0.7 is not used. Standard plugins/colliders, capsule casts and mesh ground
rays replace custom box sweeps and the runtime terrain grid. Renderer features
are confined to the client manifest. Wire/ALPN is now 5.

See [physics migration](../world/PHYSICS_AVIAN.md) for acceptance evidence and the retained
grounded/profile limitations. A precise all-building importer, general multi-floor
controller, gravity/jumping and prediction remain open. No Rapier fallback occurred.

## Commands and evidence

Normal development launch remains `python3 tools/play.py`. To select another
server rate use `python3 tools/play.py --tick-hz 60`, or run the server directly:

```sh
cargo run --locked -p theia-server -- 127.0.0.1:5000 build/server-cert.der --tick-hz 60
cargo run --release --locked -p theia-network --example simulation_baseline
```

The CPU baseline advances eight synthetic graybox actors and encodes snapshots
for ten simulated seconds at each rate. It does not measure wall-clock scheduling,
live network clients, terrain, rendering or MMO capacity. One **pre-Avian** release run produced:

| Hz | Steps | p50 step+encode | p95 | Maximum |
|---|---|---|---|---|
| 20 | 200 | 1,613 ns | 1,774 ns | 7,505 ns |
| 30 | 300 | 1,553 ns | 1,803 ns | 4,128 ns |
| 60 | 600 | 1,613 ns | 1,724 ns | 43,403 ns |

Recorded on AMD Ryzen 7 7800X3D; the concurrent native rendering qualification
can affect timings. Raw results are local in `build/alignment-baseline.jsonl`.

The first foundation run passed formatting, denied-warning Clippy, tests and build.
That pre-Avian run had 51 Rust tests: 19 client, 5 core, 17 network unit, 8 QUIC loopback and
2 Renet loopback. Python checks pass: 31 asset tests plus 4 GLB repair tests.
The earlier audit's dependency blockers were resolved using the existing ignored
SDK and asset-tool environment, without system installation:

```sh
PKG_CONFIG_PATH="$PWD/build/native-sdk/usr/lib/x86_64-linux-gnu/pkgconfig" \
LIBRARY_PATH="$PWD/build/native-sdk/usr/lib/x86_64-linux-gnu" \
  cargo clippy --locked --workspace --all-targets -- -D warnings
# Use the same environment for cargo test/build --locked --workspace.
build/asset-tools/bin/python -m unittest discover -s tools/asset_tests
build/asset-tools/bin/python -m unittest discover -s tools -p test_align_glb.py
```

Native integration results are recorded in [VALIDATION](VALIDATION.md).
Native Windows execution and MMO-scale capacity remain unqualified.

## Next acceptance gates

The [foundation execution order](../archive/engineering/EXECUTION_ORDER.md) refines these dependencies.
The [real Renet bridge](../networking/NETWORKING_RENET.md) now connects the applications by
default after local qualification; Quinn remains an explicit regression option.

1. Complete coordinate/identity/collision/content contracts and integrate global
   truth/local frames into authority, replication and presentation coherently.
2. The bounded local Renet replacement gate now passes; the launcher defaults to
   Renet. Retain explicit Quinn regressions and qualify future production admission,
   broader security and loaded networking separately.
3. Qualify general collision authoring/explicit spawns and live chunk/actor
   activation using shared movement; preserve authored route regressions.
4. Add prediction/reconciliation, then the first data-driven two-player combat
   loop. Expand terrain streaming/navigation and persistence through their actual
   dependencies rather than scaffolding all six phases upfront.

See [live task status](../archive/engineering/TASK_STATUS.md). Architectural adoption is complete;
implementation of the full MMO roadmap is not.

## Moving-actor authority activation continuation — 2026-10-20

[Bounded authority activation](../world/CHUNK_ACTIVATION.md) now connects residency to
actual fixed-step actors and the real secure Renet loop. Publication revalidates
current footprints/support/clearance and epoch/generation, retaining active state
on failure. One owner-side transaction prepares collision off-tick; unknown
neighbors hold horizontal motion while preserving jump/gravity. Original Avian
fixtures and actual two-client secure UDP checks pass. Normal development map
selection remains monolithic. Continue row 5 with paired Bevy/authority residency
and actual tile ownership/partitioning; prediction follows that acceptance gate.

## Shared normal initial chunk startup — 2026-10-20

[The shared startup descriptor](../world/CHUNK_STARTUP.md) now connects normal executable
server/client startup, trusted global spawns, initial standard GLB scenes, live
Avian/camera and actual encrypted sessions. Client and server query frames may
differ without changing physical content; the initial selection is bound in the
version-2 session fingerprint to reject mismatched initial-only clients. Normal
loading remains initial-only and the launcher remains the monolithic town. Next:
paired dynamic readiness/publication, then actual tile geometry ownership and
partitioning with measured budgets. Do not infer complete streaming from these
bounded original fixtures or move to prediction before the row-5 adoption gate.


## Offline actual-world partition continuation — 2026-10-20

P1-10/P2-06/P2-07/P2-08, row 5: actual terrain/collision clipping, whole model
ownership and per-package graph pruning now have independent source comparisons.
The town produces 26 packages; all 2,532 model mesh instances and original
transforms/buffers/materials remain, with terrain UV/height/winding and collision
surface/box checks. Each actual package passes the Rust verifier. Generated
original partition output also passes two actual two-client Bevy/Avian cases,
including signed distant/independent frames and delayed publication.
[Contract and measured budgets](../world/WORLD_PARTITIONING.md).

The town needs nine providers per cell and ten initially, so only a candidate
index is emitted under the four-package proof budget. This closes the offline
partition slice, not actual-town runtime adoption or a whole task. Next: measure
combined actor/lookahead/recovery/staging demand and resource costs, qualify an
appropriate bounded runtime budget and world-edge policy, remaining handover
lifecycle cases, then real town publication/map regressions before default
adoption. Keep prediction behind the relevant row-5 gate. Current checks and
limitations remain separate in [validation](VALIDATION.md).


## Verified content-budget analysis — 2026-10-20

P1-03/P1-10/P2-06/P2-07/P2-08: source-verified recovery, actual package/image
costs and conservative actor footprint/lookahead unions now have executable
offline analysis. Town union maxima are 18/22/26 packages for one/two/up-to-eight
actors including recovery. All-indexed content has 4,001 static colliders and
1,514,491,904 estimated base RGBA8 bytes; these are not measured live allocations.
A 32-package hard ceiling / 26-package town budget is proposed with concrete
protocol/admission/world-edge/staging/native acceptance in
[the budget contract](../world/CHUNK_BUDGETS.md). Runtime remains limited to four;
actual town adoption, full task/phase completion and Windows/MMO capacity remain
open. Continue the runtime gate in execution order, retaining map regressions.


## Qualified bounded runtime capacity — 2026-10-20

P1-03/P1-06/P1-08/P1-10/P2-06/P2-07/P2-08 now qualify a 32-package hard
ceiling, unchanged smaller session budgets, checked control addresses,
budget-bound admission identity v3 and wire/ALPN 11. Actual secure UDP carries
full sets; disk/Avian tests protect the 33rd unloaded cell. The opt-in private
town authority loads ten packages then publishes all 26 against a live actor.
Eight actual two-client native cases qualify 32 initial roots, six-provider
delayed publication, independent negative frames, failed-image retention and
normal map/Quinn regressions. [Contract and evidence](../world/CHUNK_CAPACITY.md).

Continue row 5 with explicit finite-world bounds and edge/corner qualification,
then actual-town client loading/memory/staging measurements and remaining
reversal/supersession/asymmetric-failure checks before promotion. Preserve the
monolithic default at 30 Hz. Native Windows, full task/phase completion and MMO
capacity remain open. New Unity/Synty asset inspection can proceed independently
without changing the adopted runtime architecture or promoting an unqualified map.

## Isolated Elven source import checkpoint — 2026-10-20

P1-10/P2-08 now have hash-bound Unity metadata/dependency inspection and one
source-preserving static geometry/palette preview through standard Bevy GLB
loading. Full-scene prefab mapping and materials remain explicit gates; this
introduces no Unity runtime or custom renderer. [Scope](../archive/forest/SYNTY_ELVEN_IMPORT.md).
Core world-edge, actual-town resources and remaining handover work stay open.

The Elven model-identity continuation now checks source-derived/explicit metadata
IDs against serialized references and reports missing payloads. Source pointers
are not assets: 30 FBXs/two PNGs in this package are LFS text, with 27 reachable
from the demo. This leaves the full-scene import gate open; core foundation work
remains available. No Unity runtime/custom renderer or runtime pin change follows.

## Explicit finite chunk-world bounds — 2026-10-20

Schema-2 startup rectangles now bind checked global gameplay limits separately
from package/contributor extents. Conservative local sweeps share the existing
controller, preserve vertical motion/internal seams and bound lookahead. Schema-1
identities remain unchanged; finite worlds use identity v4 with wire/ALPN 11.
[Contract and evidence](../world/WORLD_EDGES.md). Actual-town client resources and
remaining handover lifecycle/adoption gates stay open; no phase is complete.

## Actual-town standard client/resource evidence — 2026-10-20

Actual partitioned town startup now loads ten or all 26 standard GLB roots in
two encrypted Bevy clients, with bound shared images and matching live Avian.
Offline conservative AABB envelopes now match the unchanged runtime validator;
new metadata leaves packages/images intact. Linux RSS/PSS and deduplicated DRM
counters are measured with explicit scope. [Evidence](../archive/validation/TOWN_CLIENT_RESOURCES.md).
This retains the adopted standard renderer/asset path. Live candidate/staging
resource qualification and remaining handover gates stay open before adoption.

Actual-town live-publication continuation (row 5, P1-10/P1-12/P2-06/07/08):
shared startup preparation now exposes authority-resolved recovery feet, and exact
round-trip JSON parsing protects admission identity for decimal source heights.
Bounded Bevy lifecycle traces and synchronized two-client captures support source
primitive, retained-root/image and rejected-candidate cleanup checks.
See [the contract and qualification scope](../archive/validation/TOWN_LIVE_PUBLICATION.md).
Broader handover lifecycle checks and default adoption remain open.

Environment-source steering, 2026-10-20: the user selected
[Enchanted Forest](../archive/forest/SYNTY_ENCHANTED_FOREST_IMPORT.md) instead of Elven Realm.
Forest conversion/qualification is the active asset branch; do not wait for Elven
LFS recovery. Preserve town regressions until forest adoption passes.

Forest P1-10/P2-08 continuation: reusable opaque Standard material adaptation
and one actual ruins prefab now pass independent geometry/pixel/material checks
and native Bevy Vulkan inspection. Full scene/foliage/hierarchy/collision gates
remain; see [qualification](../archive/forest/SYNTY_ENCHANTED_FOREST_IMPORT.md).

Forest P1-10/P2-08 source-placement continuation now resolves ordinary prefab
hierarchy/overrides/LOD selection with independently checked emitted source
matrices. Four FBX-backed variants, effects, geometry axes, custom materials and
assembled-scene/collision acceptance remain open.
[Scope and evidence](../archive/forest/UNITY_STATIC_PLACEMENTS.md).

Forest P1-10/P2-08 basic-foliage continuation qualifies real tree/vine cards
through source-derived masked standard PBR, independent pixels/geometry and two
native captures. Explicit preview LOD selection preserves the entire default
highest-detail scene plan. Full vegetation, custom normals, geometry coordinates
and assembled scene/collision adoption remain open. [Scope](../archive/forest/FOREST_FOLIAGE.md).

Forest P1-10/P2-08 model-variant continuation now resolves the four branch
variants through checked inherited aliases and complete authored root TRS. All
179 placements pass independent completeness/binding/matrix checks; old records
are unchanged. Geometry/importer coordinates, full materials and assembled
scene/collision adoption remain open. [Evidence](../archive/forest/UNITY_MODEL_VARIANTS.md).


Forest P1-10/P2-08 geometry continuation: independent mesh-local calibration
matches 52/54 source LOD bounds with two explicit centre mismatches. A shared
standard-glTF assembler preserves shear and mirrored winding; five authored ruins
placements and an asymmetric fixture pass native Bevy/Vulkan checks. Binary
TerrainData, full vegetation, assembled-scene/collision/multiplayer adoption
remain open; preserve town regressions. [Contract](../archive/forest/UNITY_GEOMETRY.md).


Forest P1-10/P2-06/P2-07/P2-08 terrain prerequisite now preserves all 263,169
binary source height samples, five control/layer bindings and 1,365 patch extrema.
Full-grid ground and ground-plus-five-ruins render in native Bevy; the finite
colour bake/geometric normals remain explicit approximations. Partition matching
collision under current budgets, complete full vegetation/source assembly and
qualify multiplayer before adoption. [Contract](../archive/forest/UNITY_TERRAIN.md).


Forest P1-10/P2-06/P2-07/P2-08 ground collision continuation now qualifies four
full-sample packages, independent complete source coverage, real Avian probes/
seam/jump checks and two encrypted native two-client cases. An opt-in launcher
loads the ground; the default town and old map routes remain qualified. Complete
vegetation/materials, authored object collision and representation/budget review
still precede forest adoption. [Contract](../archive/forest/FOREST_TERRAIN_COLLISION.md).


Forest P1-10/P2-08 highest-detail foliage continuation qualifies a static full-
shader PBR profile, actual tree/fern geometry/normal/cutout checks and three native
cases. Three trees and 612 exact-binding ferns now join the visual subset; eight
of twelve used full-shader property profiles are eligible, four remain explicit.
Batch remaining mesh/material overrides and shader families, then complete scene/
collision/resource/multiplayer acceptance before adoption. [Scope](../archive/forest/FULL_FOREST_FOLIAGE.md).


Forest P1-10/P2-08 bulk foliage continuation now qualifies 15,156 source draws in
46 exact mesh/material bindings, actual scene overrides and a shared-image visual
assembly. Independent complete source/category/material/tangent checks and two
native Bevy/Vulkan views pass; 3,503 draws retain explicit unresolved reasons.
Continue remaining Standard/other shader families and mixed slots, then review
object collision and resource budgets before full multiplayer/default adoption.
Town and opt-in forest-ground remain available. [Evidence](../archive/forest/FOREST_FOLIAGE_BATCH.md).


Forest P1-10/P2-08 Standard-material continuation qualifies another 66 bindings /
2,744 source draws, bringing the static subset to 17,900 draws with 31 shared
image variants. Canonical mesh-local export excludes imported FBX node placement;
source normal directions, exact palettes, full scene poses and two native Bevy/
Vulkan views qualify. 759 draws remain explicit. Continue four model variants,
other shader families/mixed slots, then object collision and resource/multiplayer
acceptance before adoption. [Evidence](../archive/forest/FOREST_STATIC_BATCH.md).


Forest P1-10/P2-08 canonical model-variant continuation now qualifies all four
branch models / 179 poses, with inherited IDs, raw nested/outer material bindings,
independent ufbx/source geometry and byte-preserved prior content. The combined
18,079-draw scene passes complete source and native Bevy/Vulkan checks. 580 draws
remain explicit; continue triplanar cliffs/rocks and other shader/mixed-slot work,
then object collision and resource/multiplayer acceptance before adoption.
[Contract](../archive/forest/FOREST_VARIANT_GEOMETRY.md). The user queues the new Elven Realms
folder under Downloads / Synty / Biomes only after forest completion; its contents
have not yet been verified.


Forest P1-10/P2-08/P2-10 triplanar prerequisite now has a source-hash-bound world
projection profile and opt-in Bevy StandardMaterial extension. Actual canonical/
transformed mesh cases pass native lit/diagnostic rendering and independent GPU
pixel checks. The main subset remains 18,079 draws with 580 unresolved. Before
batch adoption, calibrate the exposed FBX mesh/root-pivot offset (including existing
LOD-bound evidence), then integrate multiple profiles, f64 rebase texture phases,
resources/mips and complete scene/object collision acceptance. No automatic mesh
centering or default-map change. [Contract](../archive/forest/FOREST_TRIPLANAR.md). Elven folder
inspection remains queued after forest completion.

Forest P1-10/P2-08 importer checkpoint: actual Linux Unity 6000.6.6f1 compilation/
export and independent recorded-frame point sets pass for all 112 scene FBXs /
214 meshes, with original metadata unchanged. Thirteen existing batch draws need
frame correction. All jobs are terminal; the user requested a safe stop before
converter changes. Resume with source-bound frame adaptation and independent/
native replacement checks, then remaining material/collision/resource gates.
[Findings and acceptance](../archive/forest/FOREST_UNITY_REFERENCE.md).

Resumed 2026-10-21: P1-10/P2-08 now applies recorded Unity mesh frames to ten
bindings / thirteen placements while retaining 106 prototype/placement pairs.
All 116 prototypes and complete rebuilt scene pass source/native checks; town/
farmhouse regressions remain. Corrected moss/all-85 source poses pass as a
standalone single-profile material group, not main-scene adoption. Continue
multi-profile/rebased texture phase/resources/mips, remaining materials, then
object collision/runtime gates. [Evidence](../archive/forest/FOREST_MESH_FRAMES.md).

P1-10/P2-08/P2-10 catalog continuation now qualifies actual mixed Standard and
two-profile rendering, shared typed image handles, complete source composition,
negative mappings and per-profile pixel samples. Legacy and map regressions pass
on the final client. Continue eligible binding batches/full-scene composition,
then rebased texture phase/resources/mips and remaining material/collision/runtime
gates. [Evidence](../archive/forest/FOREST_MATERIAL_CATALOG.md). Main subset counts are unchanged.

## Forest triplanar batch continuation — 2026-10-21

Forest triplanar batch continuation, 2026-10-21: seventeen new bindings / 518
placements now join the corrected visual subset: **18,597 source draws / 62
unresolved**. Fresh independent source/Editor/placement and full composition checks,
four combined native Vulkan views, three dirt-profile modes and 304 pixel checks
pass. Three profiles share eight extension images; 31 Standard image variants
remain distinct. Khronos: 35 files, zero errors, seven runtime-tangent warnings.
Fresh fmt, denied-warning Clippy and 173 Python tests pass. Runtime binaries stay
unchanged; collision/rebase/mips/resource and adoption gates remain. Next: actual
Editor sampler defaults for ten grass draws. All work stays local.
[Evidence and limits](../archive/forest/FOREST_TRIPLANAR_BATCH.md).


## Forest texture-default continuation — 2026-10-21

Forest texture-default continuation, 2026-10-21: actual Linux Unity 6000.6.6f1
resolves four Grass/Mud textures to bilinear/repeat with original PNGs/metadata
unchanged. The ten grass draws now join the qualified subset: **18,607 source
draws / 52 unresolved**. Fresh eighteen-binding source/Editor/placement checks,
four combined native Vulkan views, three grass modes and 274 pixel checks pass.
Fresh fmt, denied-warning Clippy and 175 Python tests pass. Runtime binaries remain
unchanged. Next: independent leaf-colour UV tiling for seventeen giant-tree draws;
remaining materials, rebase/mips/resources, collision and adoption remain open.
All work stays local. [Evidence](../archive/forest/FOREST_TEXTURE_DEFAULTS.md).


## Forest colour-UV continuation — 2026-10-21

Forest colour-UV continuation, 2026-10-21: two exact giant-tree bindings /
seventeen placements now join the qualified visual subset: **18,624 source draws /
35 unresolved**. A second standard glTF channel preserves leaf colour tiling while
normal/AO retain UV0. Source/Editor/exact-placement/full composition checks and six
native Vulkan cases pass; actual loaded materials select the expected channels.
Legacy rendering and encrypted town/farmhouse regressions pass on the new client.
Fresh fmt, denied-warning Clippy, 35 client Rust and 179 Python tests pass. Remaining
materials, rebase/resources/mips/lighting, collision and adoption stay open. All work
is local. [Evidence](../archive/forest/FOREST_COLOUR_UV.md).

## Forest glass continuation — 2026-10-21

Forest glass continuation, 2026-10-21: an explicit untextured Standard-to-glTF
BLEND adaptation adds the lantern glass: **18,625 source draws / 34 unresolved**.
Source geometry/material, actual Editor frame, exact placement/full composition
and four native Vulkan cases pass. The adaptation records Unity premultiplied
lighting/colour-space differences; no runtime shader/binary change is introduced.
Fresh fmt, denied-warning Clippy and 181 Python tests pass. Next: actual mixed
submesh-slot coverage for 25 crystal/geode draws. Remaining materials, lighting,
rebase/resources/mips, collision and adoption remain open. All work stays local.
[Evidence](../archive/forest/FOREST_GLASS.md).

## Forest mixed-material continuation — 2026-10-21

Forest mixed-material continuation, 2026-10-21: nine crystal/geode bindings /
25 draws join the qualified subset: **18,650 source draws / nine unresolved**.
Actual Editor submesh triangles prove source-slot fidelity; four differing quad
diagonals use Editor topology with original corner normals/UVs. Crystal appearance
is an explicit static standard-PBR preview, with refraction/view effects omitted.
Full composition, nine native Vulkan cases, five rebound faults and 19 Khronos
files pass (zero errors/seven retained warnings). Fresh fmt, denied-warning Clippy
and 189 Python tests pass. Water/sky/emissive willow, lighting, rebase/resources/mips,
collision and adoption remain open. All work stays local.
[Evidence](../archive/forest/FOREST_MIXED_MATERIALS.md).

## Forest source sky — 2026-10-21

Forest sky continuation, 2026-10-21: the source skydome now joins the qualified
subset: **18,651 source draws / eight unresolved**. Actual Editor geometry, source
world-height gradient and placement pass independent checks. Standard unlit and
explicit Bevy shadow markers pass four native Vulkan cases; three legacy modes,
two native failure paths and encrypted town/farmhouse regressions pass. Fresh fmt,
denied-warning Clippy, 38 client Rust and 193 Python tests pass. Three Khronos
files have zero errors/seven retained warnings. Seven water draws and one emissive
willow remain, followed by lighting, rebase/resources/mips, collision and adoption.
All work stays local. [Evidence](../archive/forest/FOREST_SKY.md).

## Forest static water — 2026-10-21

Forest water continuation, 2026-10-21: four bindings / seven source water draws
join the qualified visual subset: **18,658 source draws / one unresolved**. Actual
Linux Unity proves built-in Plane identity/geometry; exact Editor FBX triangles,
raw source poses and explicit static PBR factors pass independent checks. Full
composition, eleven native Vulkan cases and four rehashed faults pass. Ten Khronos
files have zero errors/seven retained warnings. Fresh fmt, denied-warning Clippy
and 197 Python tests pass; runtime binaries remain unchanged. Emissive willow,
source water effects, lighting, rebase/resources/mips, collision and adoption remain
open. All work stays local. [Evidence](../archive/forest/FOREST_WATER.md).

## Forest emissive/static coverage — 2026-10-21

Forest emissive continuation, 2026-10-21: the willow completes **18,659 planned
static source draws / zero unresolved static draws**. Source mask HDR emission
uses standard glTF strength 2.6 with an explicit base-floor preview omitting spatial
colour noise. Exact source/Editor geometry, full composition, seven native Vulkan
cases, four rehashed faults and encrypted town/farmhouse regressions pass. Fresh
fmt, denied-warning Clippy, 38 client Rust and 201 Python tests pass; four Khronos
files have zero errors/seven retained warnings. Source effects/particles, lighting,
resources/rebase/mips, object collision and normal map adoption remain open. Next:
qualify shared images against the measured duplicate-image inventory. All work
stays local. [Evidence](../archive/forest/FOREST_EMISSIVE.md).

## Forest shared image resources — 2026-10-21

Forest resource continuation, 2026-10-21: the complete static scene now shares
**37 actual core image handles instead of 77** across 298 slots. Loaded CPU Image
payloads reduce 3,124,764,672 → 1,421,877,248 bytes; both paired native views are
pixel-identical outside the HUD. Complete 944-accessor/material/PNG/role/sampler
checks, four rehashed faults and three legacy modes pass. Fresh fmt, denied-warning
Clippy, 38 client Rust and 202 Python tests pass; Khronos has zero errors/seven
retained warnings. All 18,659 static source draws remain covered. This is inspector
sharing; package admission stays unchanged. Lighting, authored collision, rebase/
mips and runtime adoption remain open. All work stays local.
[Evidence](../archive/forest/FOREST_RESOURCES.md).

## Forest source lighting boundary — 2026-10-21

Forest lighting continuation, 2026-10-21: actual Unity imports qualify source
renderer layers and cookie alpha; all 26 offline source lights are preserved.
Native pixels expose unsupported selective receiver masks and a disabled cookie
feature. The client enables standard Bevy light textures and rejects selective
masks; a separately verified inspector copy explicitly omits three masked suns,
retaining 22 point lights, one spotlight, ambient and fog. Two full-scene and two
cookie GPU cases, three legacy modes, three failure paths and encrypted town/
farmhouse regressions pass. Four rehashed faults reject. Fresh fmt, denied-warning
Clippy, 41 client Rust and 204 Python tests pass. This is an explicit lighting
approximation; selective suns, authored collision, rebase/mips and normal forest
adoption remain open. Next: source collider geometry and measured package capacity.
All work stays local. [Evidence](../archive/forest/FOREST_LIGHTING.md).

## Forest authored collision reference — 2026-10-21

Forest authored-collision reference, 2026-10-21: actual Linux Unity now covers
all 79 raw prefab mesh references, including 39 new collision FBXs and 17 exact
serialized meshes. The actual scene and independent raw hierarchy agree on all
2,776 collider components, with 2,763 active/enabled and maximum matrix difference
0.046 mm. Native targeted rays provide 16,578 reference cases. Four rebound
pose/mesh/state/capsule faults reject; 213 Python tests pass. The invisible downward
water collider, nonuniform primitives, mirrored/sheared meshes and full terrain
budgets remain explicit constraints. Next: native Avian object-query comparison
and measured representation/capacity. Runtime object admission and forest adoption
remain open. All work stays local. [Evidence](../archive/forest/FOREST_COLLIDER_REFERENCE.md).

## Forest Avian source geometry — 2026-10-21

Forest Avian geometry continuation, 2026-10-21: a real headless Bevy/Avian
world matches 2,762 active source object colliders across 16,572 targeted rays,
maximum distance difference 0.27 mm. A float64 source-surface oracle separately
proves all 17 convex inputs are closed hulls. Four rehashed expected-hit/distance/
normal/mesh faults reject in actual Avian. Strict Unity ray equality remains a
recorded diagnostic failure because cooking, backfaces and sheared-mesh behaviour
differ; it is not promoted as parity. Fresh format/diff checks, denied-warning
workspace/all-target Clippy and 215 Python tests pass. Terrain, package budgets,
water policy, movement/camera and forest adoption remain separate gates. Next:
measure the source representation against existing runtime package limits. All
work stays local. [Evidence](../archive/forest/FOREST_COLLISION_GEOMETRY.md).

## Forest full-sample heightfield prerequisite — 2026-10-21

Forest heightfield continuation, 2026-10-21: standard Avian full/adjoining
heightfields retain every source sample and oriented triangle surface. All
2,362,371 source-vertex/centroid queries and 54 capsule seam route runs at 20/30/60
Hz pass against retained triangle packages; maximum heightfield error is 7.16
micrometres. Rectangular axis/diagonal checks pass; two rehashed sample/scale faults
reject. Fresh fmt, denied-warning workspace/all-target Clippy and 217 Python tests
pass. Offline collision-only layout measures at most 47,245 pooled input triangles,
259,623 instantiated triangles, 66,049 height samples per provider and eight
contributors per finite terrain cell. These are not runtime capacity/publication
claims. Next: bounded versioned shape/heightfield admission; existing packages and
defaults remain preserved. All work stays local. [Evidence](../archive/forest/FOREST_HEIGHTFIELDS.md).

## Bounded static-shape admission — 2026-10-21

Static-shape admission continuation, 2026-10-21: collision schema 4 now uses
standard Avian shared mesh inputs, oriented boxes, capsules and full-sample fields
through the normal package/client/server paths. Complete source binding covers
1,731,286 mesh vertices and 263,169 unique heights; all 804,029 source object/
terrain rays pass. Four actual Avian faults and five independent geometry faults
reject. Original encrypted two-client, ±128-billion-metre contributor, town and
farmhouse cases pass on Linux RX 7900 XTX with Vulkan validation. Fresh format,
denied-warning Clippy, complete default network suite, 41 client and 226 Python
tests pass. Existing budgets/defaults remain preserved. Forest visual/material
publication, rebase/resources, water policy and actual-map adoption remain open.
All work stays local. [Contract and evidence](../world/STATIC_SHAPES.md).

## Forest complete reference packaging — 2026-10-21

Forest package continuation, 2026-10-21: ten source-preserving candidate packages
retain all 18,660 draws, 18,925 primitive instances, 6,137,378 triangles and complete
object/full-sample collision, with at most eight cell contributors. Independent
stream/pose/material/collision checks and four rebound faults pass; actual package
loading plus all 804,029 source rays pass. Ten Khronos files have zero errors and
22 retained generated-tangent warnings. Standard unlit/HDR-emissive shared-image
admission also passes native encrypted material/town/farmhouse cases, ten semantic
faults, the complete default network suite and 41 client tests. Fresh fmt/diff,
denied-warning Clippy and 227 Python tests pass. No forest session/default is
published; custom material rebasing/admission, flags/lighting, resources/mips,
water and actual map movement/camera remain open. All work stays local.
[Packages](../archive/forest/FOREST_SHAPE_PACKAGES.md), [standard materials](../assets/STATIC_MATERIALS.md).

## Forest source texture phase — 2026-10-21

Forest texture-phase continuation, 2026-10-21: the standard Bevy material
extension now accepts a bounded source translation and uploads only its periodic
texture phase. Fifteen native Vulkan views pass: 1,056 independent source-pixel
checks, nine paired colour/normal/lit cases with at most one RGB8 level difference,
a deliberately wrong origin rejected, and both complete forest views pixel-exact
outside HUD. Three translated GLBs have zero Khronos errors/warnings. Fresh fmt/
diff, denied-warning Clippy, 42 client and 218 asset Python tests pass. This is
bounded inspection qualification; normal-world automatic frame updates and bound
runtime material/image admission remain next, followed by flags/lighting,
resources/mips, water and actual-map movement/camera/adoption. All work stays local.
[Evidence and scope](../assets/TRIPLANAR_PHASE.md).

## Bound runtime projection materials — 2026-10-21

Forest runtime-material continuation, 2026-10-21: package schema 3 now binds
self-contained projection parameters, global f64 source anchors and canonical
PNG dependencies; a saved older reader rejects it before startup. The normal
client gates root readiness, shares actual materials/images and updates bounded
phase uniforms with live render rebasing. Six encrypted two-client fixture views
at ±128 billion metres pass, including 828 independent source pixels (colour ≤1
RGB8 level, normals exact). Five native failure paths, fresh town/farmhouse and
three retained handover cases pass. Position-based gait diagnostics preserve the
existing movement/animation acceptance checks. Complete default network tests,
44 client tests, 221 asset Python tests, fresh fmt/diff and denied-warning Clippy
pass. This qualifies the original runtime slice; forest embedding, actual forest
resources/rebase, flags/lighting/mips, water and movement/camera/adoption remain
open. All work stays local. [Contract and evidence](../assets/RUNTIME_MATERIALS.md).

## Complete forest runtime candidate — 2026-10-21

Forest normal-runtime continuation, 2026-10-21: ten bound material packages
preserve complete source geometry/collision; independent comparisons, four
rehashed faults, all 804,029 source rays and glTF validation pass. A separate
candidate excludes exactly one invisible water collider. Two real encrypted
Linux/Vulkan clients load the full scene, share four projection materials and
47 actual images, and pass visibility/readiness/rebase checks. Per-client base
RGBA CPU image data is 1,589,649,408 bytes (not total memory). The actual-map
survey records 27 clear starts and 41 rejected routes; movement, lighting,
mips/resources, water and broader camera/adoption remain open. Town stays the
default. All work stays local. [Evidence and limits](../archive/forest/FOREST_RUNTIME.md).
