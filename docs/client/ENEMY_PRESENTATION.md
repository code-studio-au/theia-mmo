# Authored enemy presentation

15 December 2026 — P3-07, P3-14, P4-08.

A [population](../../crates/network/src/simulation/population/configuration.rs)
binds an enemy species, group ID, level, disposition and boss flag to the live
target. The group’s name is its in-game display name. Several groups may use the
same rig with different names and levels. On respawn the new entity key gets
fresh animation state. The server owns movement, targeting, health, attack
timing and rewards.

## Preparing the art

The client loads one model per referenced species from the population package.
For example, a group bound to `theia.foe.pirate.7` uses `enemies/pirate.glb`
and optionally `enemies/pirate.png`. A model ending in `.boss` adds a boss
badge and scales its presentation and selection ring by 1.2 around the feet.
The same authored species may also appear as a regular enemy.

Each model uses the [checked creature GLB format](../../apps/common/creature_asset.rs).
Keep the GLB self-contained and within 8 MiB. Use one scene at index zero, one
skin, one mesh, one material and one embedded buffer. Set feet to the origin
and make the model face +Z in metres. Use one animation player per scene.
Enemies and the existing [wolf](../gameplay/WOLF_CREATURE.md) have six in-place
clips named Idle, Walk, Run, Attack, Hit and Death. Each lasts up to six seconds.

The wildlife files live under `wildlife/`. Deer, boar, goats, sheep, squirrels,
hens, reindeer and foxes have Idle, Walk and Run clips. The existing rabbit
uses its Preview clip. All clips require finite, positive durations. Wildlife
supports longer cycles, including the fox’s 7.08-second idle.

Optional portraits are 192 × 192 PNGs up to 256 KiB. Use the model’s file
stem and keep the face inside the circular frame. The target frame uses its
standard HUD silhouette when a portrait is absent.

## Runtime behavior

The [client](../../apps/client/src/creature_visual.rs) takes an immutable snapshot
of the selected assets and shares one Bevy scene and animation graph per
species. Each visible enemy has its own animation player. The position track
follows the authoritative target and the gait follows the observed speed.
Each life gets its own start time within idle and movement cycles to avoid
groups walking in lockstep.
Death, [public attack timing](PUBLIC_CREATURE_ATTACKS.md), hit reactions and
locomotion have descending priority. Recent deaths retain their model while
a committed private corpse claim is available. On reconnect, a claim with
no locally observed species still has a selectable loot surface and motes.

The HUD reserves one label per slot in the 16-target observation. It gives
selected enemies and bosses priority, suppresses obstructed labels and leaves
space for nearby residents. Ordinary labels reach 30 metres from the camera.
Selected targets and bosses reach 56 metres. Wildlife labels appear on
selection. The target frame shows the
authored name and level. The boss badge and scale have no effect on combat
reach or damage.

## Local validation

Set `THEIA_ENEMY_RIGS` and `THEIA_FAUNA_RIGS` to the two private directories
of converted GLBs and portraits. Run from the repository root with the
native build environment configured.

```sh
THEIA_ENEMY_RIGS="$PWD/build/covenant-realm/foes" \
THEIA_FAUNA_RIGS="$PWD/build/covenant-realm/fauna" \
  cargo test --locked --offline --release -p theia-client --bin theia-client \
  -- creature_visual creature_asset changing_targets zone_map --include-ignored --nocapture
```

The licensed-asset check instantiates each rig in Bevy, verifies a single
animation player, samples changing finite transforms for each clip and checks
loaded portraits. On 15 December 2026 the CPU check passed on Linux with 20
enemy rigs, 7 wildlife rigs, 141 clips and 27 portraits. Native rendering,
movement in the connected world and combat outcomes need their own qualification.
