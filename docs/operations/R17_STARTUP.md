# Covenant R17 server startup qualification

**Hold merge and deployment.** This is an offline build step and a Linux
qualification procedure for P4-03, P4-07 and P5-23. Keep the current release,
its binary, independent pins and rollback artifacts intact. Qualify the five additional
products and review the evidence before considering a release.

See the [four-mode Linux measurements and limitations](R17_STARTUP_EVIDENCE.md).

## What the three runs measure

| Mode | Server input | Work at startup |
| --- | --- | --- |
| Uncached (`none`) | Clean SHARED with no pin or server artifacts | Run strict placement, projection and route generation |
| Pinned V2 | V2 server copy and its external SHA-256 | Replay checked patrols and successful group anchors, project field homes and check clearance |
| Pinned V3 | V3 server copy and a different external SHA-256 | Also reuse the checked field positions in proposal order |

V2 and V3 identify file formats. Both runs use one executable. V3 adds the 32-byte executable SHA-256, a
little-endian u32 count and three f64 coordinates per field home. With identical
routes and 66,726 homes the increase is `32 + 4 + 66,726 × 24 = 1,601,460` bytes
(1.53 MiB). The total depends on excursion lengths. Each artifact must fit
64 MiB. The build prints both sizes. PostgreSQL stores no cache data.

The server hashes the bounded file against the independently supplied pin,
checks input identity before consuming the body and compares the reconstructed
route identity before returning a population. Both loaders retain ordered
spacing checks, population limits, checked group admission and collision patch
availability. Only strict, uncached preparation may write either format.
The group index checks whole batches against prior groups before inserting
them. The field pass uses its own minimum distance. Neither index changes
slot order or participates in the hash.

## Build runner

Use the full MMO checkout with its Rust toolchain, locked dependencies and
Python 3.11+ on Linux. Start from the reviewed Covenant R17 export. Use a fresh
build directory on a filesystem supporting hard links. A new staging directory
must be outside the shared tree. Keep a single writer per destination.

```sh
set -eu
cargo fmt --all -- --check
cargo clippy --locked -p theia-network -p theia-server --all-targets -- -D warnings
cargo test --locked -p theia-network -p theia-server
python3 -m unittest -v tools.asset_tests.test_prepare_covenant_server_release \
  tools.asset_tests.test_benchmark_r17_startup
cargo build --release --locked -p theia-server --bin theia-server

: "${PLAYTEST:?reviewed R17 export}" "${VERSION:?immutable candidate identifier}"
mkdir -p build
python3 tools/covenant_world_payload.py "$PLAYTEST" build/r17-shared
export THEIA_COVENANT_PACKAGE="$PWD/build/r17-shared"
cargo test --release --locked -p theia-server --bin theia-server \
  prepared_patrols_match_the_full_authority_and_client -- --ignored --nocapture
cargo test --release --locked -p theia-network \
  publishing_filtered_homes_and_strict_admission_agree_on_feet_and_identity -- --ignored --nocapture
```

Check each ignored-test invocation actually ran one test. The first replays
both codecs and compares counts, excursions, input and route digests and the
client presentation identity. The second checks ordered admission and feet.
The Python process test uses a synthetic listener. Run the repository's full
CI matrix separately for the combined change.

Obtain `SERVER_SHA` from the reviewed build record. Preserve the source revision,
patch digest, lockfile, compiler and dependency provenance with this binary.
Run the following command once to build both controls from the same SHARED.
For an already staged SHARED, reuse it without re-exporting. Never stage from
the raw editor tree. The exporter rewrites the heightfield path.

```sh
: "${SERVER_SHA:?reviewed executable SHA-256}"
python3 tools/prepare_covenant_server_release.py build/r17-shared build/r17-controls \
  --server-binary target/release/theia-server --server-version "$VERSION" \
  --server-sha256 "$SERVER_SHA" --format both
```

This runs strict preparation twice, once per format, and only exposes the
pair after the checks agree. V3 alone is the default for a single build.
The command reports preparation wall time separately from startup. Preserve
the `v2` and `v3` subdirectories privately. Keep the files read-only during
qualification. No automatic workflow, remote upload or activation is performed.

**Independent pins.** Review the runner output against the trusted build and
export. Record the binary, version, shared tree and two labelled file digests in
an access-controlled or signed record outside both packages. Verify that record
independently on the test host. Never generate expected pins by hashing the
files being admitted, sourcing a sidecar, or trusting a client. The harness
cross-checks the sidecar against the supplied values. The tree digest covers
sorted relative paths and individual file hashes, excluding the two server
files. Rebuild and requalify on changes to code, binary, dependencies, schema,
settings, content, terrain or navigation. Fail closed on incompatible data.

## Isolated qualification host

Use the same release executable and immutable inputs, an idle representative
Linux host with /proc, a dedicated migrated loopback PostgreSQL fixture and a
loopback OIDC provider. See [account setup](../accounts/AUTHENTICATED_ADMISSION.md).
Provide `THEIA_DATABASE_URL` as a PostgreSQL URL with host 127.0.0.1,
`THEIA_OIDC_ISSUER` as an HTTP URL at 127.0.0.1, and `THEIA_OIDC_CLIENT_ID` through
the fixture environment. An optional `THEIA_DEV_REALM_ID` selects the test realm.
Use no production data or credentials. The harness strips other THEIA settings,
including inherited pins and hosted lifecycle variables. It uses ephemeral
loopback ports and does not sign anyone in.

Load `VERSION`, `SERVER_SHA`, `SHARED_SHA`, `V2_SHA`, `V3_SHA` from the
independent record. Set `CLIENT_WORLD` to the matching packaged client's
configuration-report world identity (64 lowercase hex digits or JSON array of
32 bytes). Do not substitute the terrain identity or a value copied from the
first timed server. Use the same relative layout or adjust the paths below.

```sh
set -eu
python3 tools/benchmark_r17_startup.py \
  build/r17-shared build/r17-controls/v2 build/r17-controls/v3 \
  --server-binary target/release/theia-server --server-version "$VERSION" \
  --server-sha256 "$SERVER_SHA" --shared-sha256 "$SHARED_SHA" \
  --v2-sha256 "$V2_SHA" --v3-sha256 "$V3_SHA" --world "$CLIENT_WORLD" \
  --runs 3 --timeout 1800 --output build/r17-startup.jsonl
```

Only accept a successful exit with a final `complete` record. Use a new output
path for every matrix. Three rounds rotate mode order and start nine separate
processes. Record host model, CPU limits and credits, storage, memory, background
load and service versions alongside the JSONL. Keep them fixed. Six or more
rounds give more repeat measurements. Uncached means no Theia artifact.
Verification warms filesystem pages. This does not measure an EC2 boot or an
empty OS page cache.

- Each sample requires 67,944 prepared and installed actors, 66,726 field
  homes, 606 contacts, the actual decoded mode and exact 32-byte inputs,
  routes, population and final world identities. The tree and cache digests
  are rechecked after all runs. The server verifies the cache on every load.
- `population_ms` covers the population loader including pinned file checks.
  `population_load_ms` contains cumulative offsets within the loader after
  input parsing, navigation, primary and escort work, additional groups,
  field admission and routes. Subtract adjacent offsets to compare phases.
- `startup_ms` records cumulative offsets from server main. Use differences
  to inspect actor installation, contact setup, follow validation and the
  database connection. `world` includes earlier argument and world setup.
  These offsets overlap the population timer. Avoid summing nested timings.
- `account_game_ready_ms` measures spawn to the authority marker. `ready_ms`
  continues through an HTTP 200 and exact ready response. `peak_rss_kib` is
  Linux VmHWM sampled at readiness. Every sample requires SIGINT shutdown,
  a successful persistence summary and exit code zero. Summary rows separate
  the first sample, all-run median, restart median, minimum and maximum.
- On disposable copies test absent files, swapped pins, byte corruption,
  truncated V3 positions and stale map or navigation inputs. Expect refusal
  before readiness. Test wrong pins against the actual Rust loader as well
  as harness preflight. Reject a run on identity drift, missing milestones,
  timeout, failed flush or partial output. Inspect failed starts privately.
- Before release, separately exercise login, spawn, patrol and pursuit,
  interactions, escort/follow, movement and save/reconnect on the approved
  test realm. Check rollback with its original pins and compatible schema.
  A ready listener alone cannot establish gameplay equivalence.

## Five additional products for candidate 0.1.0.19

Use the same executable for all modes. The server release and its running readiness record must agree with VERSION. V2 and V3 are field file formats. Schema 1 below belongs to independent preparation records. The pinned V3 control excludes all five.

| Product | Prepared data | Current checks and costs |
| --- | --- | --- |
| placement | Ordered group feet, patch owners and placement reports | Required patches, capacity, spacing and admission |
| travel | Contact support work, static access, escort and follow samples | Contact binding, terrain and live quest decisions |
| navigation | Dense edge slot assignments | Tile integrity, topology, connections, workers |
| collision | Static broad-phase candidates per owner | Bounds, process-owned physics and runtime bodies |
| catalogue | Quest dependency order and public dialogue lift lookup | Current item, status, ability, inventory, vendor and quest rules, persistence and wire parity |

Each product has a 64 MiB and 131,072-row ceiling. Exceeding either is a failed build. Check all limits on real data. Exact binary, domain, schema and key checks apply. Pin only the products being exercised in selective tests. Remove an individual pin to force the validated cold path for that domain. Deliberately wrong pins must fail. Do not use the mutable database as cache storage.

```sh
export VERSION=0.1.0.19
python3 tools/prepare_startup.py build/r17-shared build/r17-prepared \
  --server-binary target/release/theia-server --server-sha256 "$SERVER_SHA" \
  --shared-sha256 "$SHARED_SHA" > build/preparation-review.json
```

The runner executes the offline account profile, exits before database or listener startup and returns sizes, pins and the world digest. Compare against the independently approved client, binary and package. Supply STARTUP_PINS as the externally reviewed JSON object mapping all five names to their digests. Repeat the benchmark command above with a fresh output path, four or more rounds and these extra arguments.

```sh
--prepared build/r17-prepared --startup-pins "$STARTUP_PINS"
```

The fourth mode uses V3 plus these products. Each pinned domain must report a hit. Investigate any misses using the per-domain timings. Compare the terrain_start to terrain_collision interval, population phases, registry completion, persistence and HTTP readiness. Record cloud request, VM running, agent ready and process creation timestamps separately from the harness. Do not start a production realm for this test.

To generate private candidate manifests, supply an independently approved JSON file with version, binary, shared, v2, v3, world, startup and realm_sha256. Digests are lowercase SHA-256 hex. The last binds a copy of the prior realm record. The nested startup object holds the five independently reviewed digests.

```sh
python3 tools/stage_r17_candidate.py build/candidate "$PREVIOUS_REALM" "$APPROVED_RECORD" \
  target/release/theia-server build/r17-shared build/r17-controls build/r17-prepared
```

The output preserves launcher minimum, client, protocol and content and changes the server field only. The sibling server-candidate.json records expected identities, pins and pending qualification. It cannot authorise activation. Keep previous releases intact. Review [cache boundaries and remaining runtime work](../engineering/PERSISTENT_CACHING.md) before any promotion.

## R17 follow-up measurements (P4-03, P4-07, P5-22)

Rebuild all five products and controls for the exact reviewed executable. The
navigation rows now contain base64-encoded little-endian u16 edge slots keyed
by the verified tile SHA-256 and codec revision. The outer schema and limits
are unchanged. A missing row computes slots from validated polygons. A damaged
pin, malformed row or incompatible topology fails preparation. Keep the prior
binary and its own pins together for rollback.

With THEIA_STARTUP_PROFILE enabled, each sample records detail_us in addition
to the existing milestones. Each summary contains detail_median_us by mode.
These are component wall times in microseconds, not cumulative timestamps.

| Interval | Measurements and boundaries |
| --- | --- |
| Inputs | zone_parse, zone_ground (verified tiles, seams and edits), zone_validate, population_assets (binding, navigation manifest and model hashes), field_proposals (read, template checks and hash) |
| Navigation | navigation_tiles (read, hash, JSON and validation), navigation_meshes (including edge slots), navigation_links (ordered island insertion and update) |
| Field | field_projection (index setup and any cold projection, including support patches), field_spacing (ordered arbitration and owner collection), field_patches (remaining owner lookups and construction) |

The enclosing milestones also include file reads, cache decoding and other
bookkeeping outside the detail timers. Compare each component on like modes.
Both control and prepared runs now use at most four workers per new batch.
Keep the prior review measurements separate from results for this executable.
Verify all counts and digests, readiness, shutdown, peak RSS and product sizes.
A successful build alone provides no new timing or gameplay evidence.
