## Covenant regional population — 16 December 2026

P3-06 / P3-09 / P3-14 / P5-17. The admission bounds allow 12,288 group
lives and 196,608 individual homes. The R9 package uses 54,987 lives.
In a population larger than 16, the server selects up to
16 targets for each player within 160 metres horizontally. An existing Classic
selection keeps its place when out of range. Remaining places go to the nearest
actors, with entity ID breaking distance ties. Target health and public attack
timings follow the same local view. A standing actor on immutable ground keeps
its checked support. Distant idle actors can sleep while engagements, returns,
escort activity and respawn deadlines continue.

| Profile | Purpose | Maximum frame |
| --- | --- | --- |
| `TG04` | Target life, position, kind, hostile species, level, group ID, boss and neutral flags | 46 + 16 × 43 = 734 bytes |
| `NP02` | Public attack timing for visible hostile lives | 54 + 32 × 33 = 1,110 bytes |

The `NP02` codec admits at most 32 rows. The current player view sends at most
16. Each new frame fully replaces the previous visible set. Omission ends the
effect. A living actor can return in a later frame under the same key. Stale
frames cannot restore earlier windups. Death retires that key and a respawn
always gets a fresh one. Existing private health, public timing and explicit
manual targeting rules apply. The singleton public timing profile stays `NA01`.

The authority checks the complete spawn, clearance and roaming routes against
the immutable world and navigation package before admission. The schema-4
client verifies the world, zone, configuration, creature, model and portrait
inputs, all navigation tiles and the exported population identity. This lets
it use the published route digest without rebuilding the pathfinding graph.
Packages without this digest still run the full loader. The server always
recomputes the identity independently. The input and route digests bind both
peers to the same content. They provide no publisher authentication.

The local Linux check uses real fixed steps, two or eight simulated observers,
the path worker and wire codecs. It checks selected actors, public boss windups,
normal melee damage, one XP opportunity and off-screen respawn. Run it against
a published Covenant package with the normal release build environment.

```sh
export THEIA_COVENANT_PACKAGE="$PWD/build/covenant-realm/seven-roads-r9/playtest"
THEIA_COVENANT_OBSERVERS=8 cargo test --locked --offline --release \
  -p theia-network --lib -- covenant_population_observers covenant_group_diagnostics \
  covenant_rank_controls covenant_r9_field_enemies_patrol --ignored --nocapture --test-threads=1
```

The R9 patrol check verifies closed routes inside all 84 guard posts across
21 camps. It then uses eight observers for 18 seconds and decodes their
target frames. Ten individual enemies and 30 guards walked out and returned.
The three observed bosses stayed in place. The closest pair of observed
individual enemies was 15.31 m apart during movement. This is a sample.
The roster survey separately measures every individual home against all
other hostile homes. The 2,083 navigation tiles support both the group
patrols and the individual excursions.

Omit `THEIA_COVENANT_OBSERVERS` for the two-observer combat case. The runs below
used eight simulated observers over 240 steps and reached the 16-target cap.
The R8 checks verified 2,089 tiles, a public boss attack, ordinary melee
damage, a single XP award and a new life at home after 30 seconds. An
ordinary hit can kill the target before a wounded snapshot is available.
The test uses the authoritative hit result and checks the subsequent view.
R3 and R5 used 884 tiles and 3,666 actors.

| Export | Median | p95 | Maximum | Log under `build/covenant-realm` |
| --- | ---: | ---: | ---: | --- |
| seven-roads-r9 | 21.24 ms | 28.22 ms | 30.52 ms | `r9-quiet.log` |
| seven-roads-r9 during other builds | 28.99 ms | 38.07 ms | 41.35 ms | `r9-authority.log` |
| seven-roads-r8 | 7.07 ms | 8.43 ms | 48.18 ms | `r8-quiet.log` |
| seven-roads-r8 during other builds | 10.43 ms | 13.82 ms | 81.22 ms | `r8-authority.log` |
| seven-roads-r5 | 7.74 ms | 10.27 ms | 11.26 ms | `authority-r5.log` |
| seven-roads-r3 | 9.05 ms | 20.47 ms | 37.75 ms | `seven-roads-r3-authority.log` |

The R9 run after the editor exports and the private game exited stayed
within 33.33 ms per step at 30 Hz. The concurrent R9 run and both R8
samples include steps over budget. These
short simulations do not establish sustained server or player capacity.
The R3 check overlapped a release build and its longest tick exceeded the
30 Hz interval. The R5 check ran after the connected sessions had closed.
The different workloads preclude attributing the timing change to the map.

The timings cover local simulation and snapshot work. They exclude network
latency, database transactions, rendering and input. Earlier native
qualifications below used different content and protocol versions.

## Population adoption — 14 November 2026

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

The singleton contract and historical qualification below remain supported.

# Public creature attack timing — 3 November 2026

P3-07 / P3-14 / P4-08. Prerequisites are the existing authoritative retaliation,
exact NPC/player lifetimes, pursuit/return, damage threat and standard wolf
presentation. The latest explicit normal playable is
`build/creature-attack-client-qualified-v1-20261103`. Public transport and schema-14
normal CLI/bundle/Bevy adoption are qualified. Earlier bundles still use their
original owner-private windups.

## Current observation and wire prerequisite

`World::enable_public_creature_attacks` explicitly opts into a pre-admission
Classic World identity wrapper after damage threat. It requires ready pursuit/life
and refuses duplicate or post-admission activation without changing identity.
The immutable public profile binds the existing exact player-life/retaliation
profile plus a public-contract domain. Existing World modes retain `None`.

A read-only World query exposes only profile hash, exact NPC entity key, completed
tick and an optional public target entity key with windup start/contact ticks.
It checks the current living connected exact player life internally, but never
publishes that private life generation, health, damage, hit outcome or reward
state. Return, cancellation, unavailable victims and NPC death expose no pending
attack. NPC respawn has a fresh entity key. Authority failures refuse a stale
observation. No attack, damage, facing, camera, control or target decision changes.

`NA01` is a strict fixed-size public timing frame:

| Data | Bytes |
| --- | --- |
| Tag, supported tick rate, exact public profile hash | 37 |
| NPC epoch/entity, tick, pending flag | 25 |
| Optional target entity and start/contact ticks | 24 |
| Total | 62 idle; 86 pending |

The target shares the source's checked nonzero World epoch. Source/target IDs
must be nonzero and different; flags, exact length/profile/rate and timing window
are validated before state changes. Pending duration equals the existing profile's
ceiling conversion at 20/30/60 Hz. This presents the adopted Theia retaliation
windup/recovery policy; it introduces no new Classic swing formula or imperial
units. Profile sources and timing uncertainty remain in the existing combat docs.

Receive state retains one observation for this single development NPC. Foreign
profiles/epochs/rates, malformed frames and contradictory same-tick updates
refuse atomically. Duplicates and older ticks cannot replay a cancelled attack or
restore an older NPC after a fresh-life observation. Presentation can query the
current authority tick to suppress an expired late-arriving windup without
predicting a hit or changing the player's explicit target/manual facing.

Ten focused checks pass: six wire/context/clock cases and four actual World
activation/owner-vs-observer/transfer/death/respawn/error cases, including
20/30/60 Hz. All 650 network tests pass (ten service-dependent skips), along with
formatting and all-target denied-warning Clippy. Preserve
`build/creature-attack-codec-qualified-v1-20261103`. No actual public replication,
normal CLI/manifest, renderer or native adoption is claimed.

## Implemented optional reliable transport

`GameplayClient.public_attacks` explicitly selects the three-channel configuration.
Inactive callers retain the original two channels. Channel 2 has 8 KiB of reliable
ordered queue memory and precedes event channel 1 and pose channel 0 in Renet
packet-generation priority; the existing 2,400-byte per-tick budget is unchanged.
An accepted chunk-readiness report gates the first full public observation, so
the priority channel cannot overtake the client's validated Welcome. Subsequent
observations suppress tick-only changes. No simulation-step transport await or
new gameplay command is introduced.

Both transport queue saturation and the bounded 16-event presentation queue fail
explicitly. A full server channel retires the peer through the normal authority
cleanup; a full/closed presentation queue disconnects without advancing receive
state. Uploads on the public channel, and NA01 uploads on the event channel,
disconnect the sender. Diagnostics count sent/received frames, refusals, queue
high water and frame sizes. The client watch state preserves public timing across
pose updates and checks its tick rate against movement corrections/snapshots.

The focused actual encrypted victim/observer scenario passes at 20/30/60 Hz under
20 ms delay, 30 ms jitter, configured loss/duplication and observed reordering.
Both clients see the same attack/cancel/transfer sequence; private observer
health and incoming strike ownership remain intact. Four additional boundary
cases cover legacy/priority configuration, readiness, full transport/presentation
queues, invalid rate/queue context and encrypted forged uploads on both channels.
All 655 network tests pass (ten service-dependent skips), formatting and
workspace/all-target denied-warning Clippy pass. Preserve
`build/creature-attack-runtime-qualified-v1-20261103`.
Admission/inventory use synthetic committed ports; no SQL/OIDC, native rendering,
Windows execution or population-capacity evidence is claimed by these checks.

## Normal presentation acceptance (now qualified)

Renet 2.0.0 remains pinned in Cargo.lock. Its `ConnectionConfig` and
`remote_connection.rs` document/use channel-vector send priority; no dependency
change was needed. Normal CLI/bundle identity and standard Bevy presentation are now qualified
below; preserve the earlier transport checkpoint as component evidence.

Use standard Bevy wolf clips and existing
bounded global/local pose conversion for bystander animation. Late/expired
messages must not restart an old attack. No automatic player facing/targeting.
Version normal bundle/CLI identity explicitly and run owned native observer/victim
checks before changing the normal playable. Multi-NPC/region routing, population
capacity, public remote-player death and broader combat cosmetics remain later.

## Qualified normal adoption

`content/development-gameplay-classic-public-attacks.json` uses schema 14 and the
same 22 exact gameplay inputs as schema 13. The explicit manifest version selects
`--public-creature-attacks` for both normal binaries and binds the derived public
profile into the same World identity order. Earlier bundles keep their original
behavior. No new content-balance rules, Classic formula, controls or saved-quest
migration are introduced.

Standard Bevy wolf clips now prefer public timing when available, including idle
cancellation; they never fall back to an older private windup in that mode.
Presentation suppresses attacks expired at the latest known authority tick.
Wolf facing reconstructs the actual victim's checked global position from owner
correction or remote snapshots. An unavailable remote victim never substitutes
the local observer. The player's manual facing and selected target are unchanged.
The bounded public event queue is drained each presentation update and counted
separately from owner-private incoming windups; wolf diagnostics distinguish
public attack frames and remote-victim frames.

All 129 client, 46 actual gameplay-validator and 34 Python launcher checks pass,
as do formatting and workspace/all-target denied-warning Clippy. The new
presentation check covers remote-victim positions, missing targets, source
identity and expired/idle timing at 20/30/60 Hz. Optimized normal binaries and an owned two-account OIDC/PostgreSQL/native
check pass at 1920x1200: the unselected observer stays at 100 HP with zero private
incoming windups, receives public timing and renders attacks aimed at the remote
victim 7.53 m away. The victim takes actual damage. Screenshot and frame/stream
proof are in `build/public-attack-native-v2-20261103`; the first attempt stopped
at the PID/pointer ownership guard during an unsettled window focus switch, then
the harness waited for focus without weakening the guard.

The same unmodified schema-14 bundle passes normal two-quest/three-kill completion
and a PostgreSQL-process restart/rejoin: head 13, 125 XP, no duplicate rewards,
no player death. Fresh threat accounting is 23 facts / 300 actual HP lost / three
clears; rejoin adds none. Proof is
`build/public-attack-journal-native-v1-20261103`. All three successful native runs
have zero GPU diagnostics on Linux AMD RX 7900 XTX, RADV Vulkan, Mesa 26.2.6;
1920x1200 native windows on the connected 3440x1440 display. Input is synthetic
PID-bound X11, not physical hardware. Owned services/password files are cleaned.
No Windows or population-capacity claim. Final full workspace regression passes all 1,106 tests (50 explicit skips).
Formatting and workspace/all-target denied-warning Clippy pass. Preserve
`build/creature-attack-client-qualified-v1-20261103`: exact source and binary
fingerprints, optimized normal binaries, existing art, network/refusal logs,
validator/launcher checks and whitelisted native proof. No provider/database or
credential directories are copied into that checkpoint. All work stays local.

With normal account/PostgreSQL configuration and prepared player/wolf assets,
select this version explicitly through the existing launcher:

```sh
python3 tools/play.py --classic --account-login \
  --gameplay-manifest content/development-gameplay-classic-public-attacks.json \
  --binaries build/creature-attack-client-qualified-v1-20261103 \
  --players build/creature-attack-client-qualified-v1-20261103/art/player \
  --creature-asset build/creature-attack-client-qualified-v1-20261103/art/wolf/wolf.glb
```

Next bounded presentation gap: public remote-player death/fresh-life visuals.
That is not implemented by NA01. Preserve owner-private vitals and exact server
life authority when adding a separate public visual lifecycle contract. Broader
NPC counts/region routing and population qualification remain separate work.
