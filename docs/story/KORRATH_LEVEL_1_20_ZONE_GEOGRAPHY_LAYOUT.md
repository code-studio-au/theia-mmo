# Korrath 1–20 — Zone Geography and Settlement Layouts (Draft V1)

**Status:** Proposed *internal* spatial design only. **Zone boundaries are already defined in the Covenant zone map and must be reused unchanged.** This is not a surveyed heightmap, boundary proposal or approved placement of new zone polygons. Companion to [approved story](KORRATH_LEVEL_1_20_APPROVED_ARC.md), [NPC roster](KORRATH_LEVEL_1_20_ZONE_NPC_ROSTER.md), and [settlements/characters](KORRATH_LEVEL_1_20_SETTLEMENTS_AND_CHARACTERS.md).

## Authoritative boundary constraint (2026-12-01)
- **Do not redefine, redraw, resize or move any existing Covenant zone boundary.** The Covenant zone map is the source of truth for zone extents and adjacency.
- K1/K2/K3 are narrative labels pending explicit mapping to the established map's region IDs. Do not assume that the three narrative chapters correspond one-to-one with three new map polygons.
- Place hubs, roads, NPCs and quest locations **inside the existing mapped regions** after confirming their IDs and terrain data; conceptual compass directions and diagrams below are not authoritative.
- The repository's `content/zones/covenant/README.md` confirms a shared seven-zone Covenant heightfield and retained region boundaries; it does not, by itself, identify the Korrath chapter-to-zone mapping. Resolve that against the actual map asset before assigning coordinates.

## Spatial design principles
- All zones occupy a continuous, traversable terrain. Use ridges, rivers, ravines and engineered gates to guide progression; avoid invisible walls.
- Physical travel is meaningful: roads, footpaths, mounts and established ships/flightpaths where appropriate; **no teleport waypoints**.
- Every major quest destination should be visually legible from a road, lookout or landmark. Avoid arbitrary backtracking.
- Existing world-map geography, terrain scale, biome boundaries and race placements take precedence. **No coordinates or distances are canonised here.**
- Settlement and encounter placement should use manually authored 16-bit heightmaps and the zone editor, not runtime procedural terrain.
- Preserve separate peaceful Unbound meeting areas and hostile militant camps.

## K1 — Fractured Faith: sheltered starting highlands (levels 1–7)
**Topology:** Inhabited valley floor enclosed by two ridges; farms and memorials near village; hunting slopes east; northern caves; watchtower on a road-facing spur; old mountain gate beyond.

### Hub layout (conceptual, not to scale)
```text
                    NORTH RIDGE / CUSTODIAN CAVES [K1-06]
                                 |
          MEMORIAL RISE ---- VILLAGE COMMONS ---- WATCH BARRACKS
           [K1-03]          [Urodan]              [Captain]
                \               |                  /
                 STONEWRIGHT LANE -- FARM TERRACES [K1-01, S01, S02]
                          |                |
                   EAST HUNTER TRAIL [K1-02]
                          |
                    RUINED WATCH [K1-04]
                          |
                   OLD ROAD GATE [K1-08] ---> K2
```
The diagram represents quest adjacency, not fixed compass directions or actual road geometry.

### Player movement and unlocks
| Phase | Access / change | Player-facing purpose |
|---|---|---|
| Arrival K1-01 | Commons, farm terraces, training area | Quick first combat with safe return |
| K1-02 | Eastern hunting trail | First rescue; expands the player's known world |
| K1-03 | Memorial rise / three markers | Peaceful ritual; explains markers before sabotage |
| K1-04 | Watchtower spur | First evidence of deliberate damage |
| K1-05 | Village gathering | Non-hostile Unbound viewpoint |
| K1-06 | Northern caves | Missing custodians, damaged component |
| K1-07 | Village defence state | Evacuation, waves, repair aftermath |
| K1-08 | Old road gate / K2 approach | Pursuit and natural transition |

**Population/encounters:** Concentrate civilian NPCs inside village and farm belt. Keep predator spawns beyond patrolled boundaries. Militant saboteurs appear only where the plot establishes hostility. Reserve optional ridge-stalker lair away from the mandatory road.

**Terrain/visibility:** Ridge watchtower should be a recognisable skyline landmark. The ward markers need clear sightlines for K1-03 and visible damage states later. Village defence should use multiple physical approaches, not spawning enemies inside homes.

## K2 — Divided Truth: exposed mountain expedition (levels 8–14)
**Topology:** Switchback ascent from K1 into a high saddle; forward camp on defensible shelf; two outposts above supply road; bridge crossing over ravine; lower sanctuary; deeper unstable chambers; militant-controlled upper spur.

### Hub layout (conceptual)
```text
 K1 OLD ROAD ---> SWITCHBACKS ---> FORWARD CAMP [Tarek, quartermaster]
                                      |       \
                           SIGNAL RIDGE       BRIDGE CROSSING [K2-03, S05]
                         /           \               |
                   OUTPOST A       OUTPOST B      SUPPLY ROAD
                         \           /               |
                         LOWER SANCTUARY [K2-04, K2-05]
                                   |
                         MANA CHAMBERS [K2-07]
                                   |
                      MILITANT RITUAL SITE [K2-06]
                                   |
                        FORTIFIED OUTPOST [K2-08] ---> K3 ROAD
```
Peaceful Unbound gatherings should have a distinct, accessible path rather than sharing an aggro corridor with militants.

### Player movement and unlocks
| Phase | Access / change | Player-facing purpose |
|---|---|---|
| K2-01 | Switchbacks and forward camp | Travel and expedition setup |
| K2-02 | Signal ridge / outposts | Secure routes, reveal vistas |
| K2-03 | Bridge supply crossing | Ambush and route defence |
| K2-04/05 | Lower sanctuary and peaceful meeting path | Contrast history and beliefs |
| K2-06 | Militant ritual spur | Combat escalation |
| K2-07 | Deeper mana chambers | Environmental hazard exploration |
| K2-08 | Fortified outpost and K3 exit | Evidence retrieval and transition |

**World-state changes:** Camp visibly grows, watch fires light, bridge is repaired and supplies move again. These changes must not permanently trap players who skipped optional content.

**Terrain/visibility:** Use cliff edges and ravines for dramatic elevation but maintain a navigable main road. Mana hazards are authored encounter volumes, not indiscriminate terrain-wide damage.

## K3 — Last Binding: Drom Kar and fortified approaches (levels 15–20)
**Topology:** Capital on tiered highland terraces; lower market and housing; elevated council precinct; archive beneath council; fortified supply road through mountain pass; Stonewatch; sanctuary ascent.

### Hub layout (conceptual)
```text
          K2 ROAD ---> LOWER CITY / MARKET / RESIDENCES
                              |            \
                        COUNCIL ASCENT     SUPPLY ROAD [K3-03, S03]
                              |                   |
                      DROMAK'S COUNCIL       STONEWATCH [K3-04]
                              |                   |
                        ARCHIVE [K3-05]     SANCTUARY ROAD [K3-06]
                                                  |
                                         FIRST SANCTUARY [K3-07]
```
Ceremonial hall adjoins the council; civilian reformers and ordinary commerce remain in the lower city.

### Player movement and unlocks
| Phase | Access / change | Player-facing purpose |
|---|---|---|
| K3-01/02 | Lower city, council, ceremonial hall | Civil unrest, political stakes |
| K3-03 | Supply road and militant depot | Outside assistance clue without identity reveal |
| K3-04 | Stonewatch | Large defence set piece |
| K3-05 | Restricted archive | Historic safeguard revelation |
| K3-06 | Sanctuary road | Final expedition push |
| K3-07 | First Sanctuary | Group dungeon, independent story completion route |
| K3-08 | Council return | Resolution and visible civic recovery |

**Civilian spaces:** Keep active markets, workshops, family residences, memorials and a neutral public square. Violence should be encounter-specific, not a permanently hostile city.

**Dungeon approach:** Main sanctuary road should provide a strong visual reveal of the complex. Group instance entrance and solo story route can share the approach while remaining clearly distinct.

## Placement matrix
| Content | Hub / approach | NPC anchors | Enemies / encounter | Quest links |
|---|---|---|---|---|
| K1 commons | Starting village | Urodan, provisioner | None | K1-01,03,05 |
| K1 watch barracks | Village edge | Watch Captain | Training / defence | K1-02,04,07 |
| K1 hunting slopes | Eastern trail | Missing hunters | Ridge predators | K1-02 |
| K1 caves | Northern path | Custodians | Cave wildlife | K1-06 |
| K1 watchtower | Ridge spur | Tarek investigation | Pack leader | K1-04 |
| K1 old road | Zone transition | Tarek | Saboteurs | K1-08 |
| K2 forward camp | Mountain shelf | Tarek, quartermaster | Ambush aftermath | K2-01,02,03 |
| K2 sanctuary | Lower ruins | Scholars, peaceful Unbound teacher | Guardians | K2-04,05 |
| K2 ritual spur | Restricted upper road | Militant officers | Ritual guardian | K2-06 |
| K2 deeper chambers | Sanctuary interior | Tarek / records | Mana hazards, sentinel | K2-07 |
| K2 fortified outpost | Upper spur | Captured scholars | Senior militant | K2-08 |
| K3 council | Drom Kar | Dromak, Urodan, Tarek | None | K3-01,02,08 |
| K3 supply road | Outer city | Commander, caravan staff | Militant supply defenders | K3-03 |
| K3 Stonewatch | Mountain pass | Highland Commander | Siege waves | K3-04 |
| K3 archive | Council sublevel | Archivist | Archive guardian | K3-05 |
| K3 sanctuary road | Fortified approach | Highland Commander | Field commander | K3-06 |
| K3 sanctuary | Final complex | Sect leader | Ritual defenders, hazards | K3-07 |

## Zone-editor handoff checklist
1. Read the existing Covenant zone map's exact boundaries and region IDs; map Korrath story chapters onto those regions without changing boundaries.
2. Mark traversable road spline and natural barrier lines on actual heightmap.
3. Sketch settlement footprints, vistas and combat-safe civilian zones.
4. Define named location IDs, NPC anchors, patrol loops and encounter bounds.
5. Assign encounter difficulty and respawn rules; avoid blocking mandatory travel.
6. Validate routes on foot before adding mounts or flightpath nodes.
7. Check that each main quest's giver, objective and turn-in form a plausible travel loop.
8. Add world-state variants for ward failure, camp expansion, siege and recovery.
9. Review solo accessibility for the level-20 story path.
10. Only then approve coordinates and implement spawn/quest data.

## Open decisions (do not silently lock)
- Final K1/K2 names, settlement names and homeland coordinates.
- Exact elevation profile, terrain footprint and biome transitions.
- Whether Drom Kar has a flightpath at launch; any transport must follow the established travel model.
- Final NPC names, population density and service distribution.
- Dungeon geometry, party size and combat tuning.

**Narrative lock remains intact:** 24 main and 16 optional quests, protective ancestral safeguards, nuanced Unbound Path, unresolved external manipulation and local level-20 resolution.
