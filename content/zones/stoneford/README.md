# Stoneford rocky terrain study

`rocky-study.commands.jsonl` places eight pine clusters, rocks and ferns near
the Stoneford landmark on the Covenant heightfield. It saves the corresponding
models as the Stoneford scenery set. This draft uses the summer Alpine profile
for Stoneford as a visual study of rocky ground and sparse grass.

Start with a clean draft of the Covenant seven-zone heightfield. Import its
matching `overview.json` and `regions.png` through F7, select Stoneford and
set its region biome to Alpine. The qualified draft uses a 64 m transition
and the Meadow base profile. Save the base draft and apply the command file
as a new editor session with `build/biome-scenery-v2/catalog.json` available.
The ordinary authored world export carries the placed meshes and region
surface materials into the game.

The local editor draft is `build/terrain-materials/stoneford.zone.json`. The
standalone export is `build/terrain-materials/stoneford-world`. This study
covers terrain and scenery. Settlement layout, water and quests are future
authoring work.

Apply `wildlife.commands.jsonl` to the saved study to add five foxes in two
areas and two wolves on the east ridge. Foxes respawn after 45 seconds. Export
the draft through the population exporter with the pursuing wolf definition,
wolf model, and biome scenery catalogue with `wildlife/fox.glb`.

`approach.commands.jsonl` adds the curved dirt track, exposed rock bands and
eight solid boulder and cliff placements. It also aligns the ridge wildlife
groups along the new approach. Apply it after `wildlife.commands.jsonl` in a
new editor session. The scenery set includes the larger Kingdom rocks from
`build/biome-scenery-v3/catalog.json`. The editor draft is
`build/terrain-materials/stoneford-approach-final.zone.json` and the population
export is `build/terrain-materials/stoneford-approach-final`.
