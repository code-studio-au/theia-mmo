# Persistent caching standard

Adopted 28 December 2026 for the server, client, launcher, authoring tools and release infrastructure.

**Calculate once, cache persistently and reuse whenever the underlying inputs remain unchanged.**

Each change adding expensive deterministic work must specify its inputs, cache owner, construction stage, failure behaviour, byte and row budgets, deletion policy, evidence of equivalence and measurable cost. Record a reason for any runtime-only step. Prefer a verified build product shared across restarts. A canonical baked source that already supports cheap direct access needs no second copy.

## Required contract

1. Construct deterministic records in a private build job before rollout. Include every material input, algorithm revision, compatible software identity, schema and settings. Default to an exact binary. Cross-version reuse requires recorded compatibility tests for both readers and identical outputs.
2. Give unrelated products separate digests and keys. Bound reads and allocations. Verify independent trusted release pins before parsing authority products. Reject unexpected domains, malformed records, unsupported versions, stale dependencies and digest mismatches. Never promote a checksum supplied by the same untrusted file to a trust root.
3. Use a private temporary sibling, check output and publish atomically. Keep the previous qualified release with its own binary and pins. Delete superseded candidates only after confirming that no installation, rollback or benchmark references them. Retain only the active local derived index and bounded rolling diagnostics. Clean interrupted staging files while the owner is stopped.
4. On safe misses run the original validator or reacquire verified content. Refuse activation if verification fails. Record bytes, hit/miss counts, load, validation and recomputation cost. Report warm and cold startup separately, including hardware, software, content, available memory, sample count, cloud and process boundaries. Keep secrets and user identifiers out of logs.
5. Never freeze accounts, authentication, player data, runtime NPCs, cooldowns, combat, live path decisions or persistence results. Keep position admission, world authority, content compatibility, consent and release signing independent of cache availability.

## Ownership and boundaries

| Owner | Reusable work | Retained work and reason |
| --- | --- | --- |
| Server and tools | Offline field homes and excursions, ordered group placement, static travel, edge slots, collision candidates, quest dependency order and dialogue station lookups | Spacing, collision ownership, patch checks, actor creation, navigation connectivity, live queries, quest and inventory authority, wire and persistence agreement depend on current inputs or process handles |
| World export | Baked height tiles, collision and navigation data, authored object meshes, static data and minimap sources | Validate trusted manifests and tile digests. Never infer integrity from timestamps. Profile costs before duplicating canonical data |
| Client | Stable spatial row ordering bound to binary and GLB JSON, one 128 + 4N byte index. Validate the exact sorted permutation against current cells. Per-open verified height samples are bounded to 256 tiles | GLB pose validation, mesh bounds, visibility, lighting, entity handles, streaming priorities and player-dependent terrain remain current. An untrusted index cannot change placement or cell membership |
| Graphics | Allow vendor and driver-managed shader caches | Do not serialise opaque device handles. Any future explicit pipeline cache must bind backend, GPU architecture and device, driver, shader bytes, all permutations, render settings, engine and schema. Require supported import validation and cold fallback |
| Launcher and release | Signed manifest delivery, verified file reuse, bounded downloads and isolated version folders | Recheck actual executable and runtime bytes at launch. Never cache a sign-in, ticket or decision. Keep candidates private until signing, rollback and platform acceptance |

## Release evidence

For P4-03, P4-07, P5-23 and P6-09 run [R17 qualification](../operations/R17_STARTUP.md).
Record raw receipts and timings. Prove independent invalidation for every product, rejection of wrong binary and bad digests, population and route equality and a matching client world. Prove cold and warm client selection, entry and interaction on native Windows and Linux. Verify clean prerequisite setup, repair, cancellation, rollback, crash recovery and log redaction. Compare memory, bytes and timings with controls. Require review before making performance claims or advancing release channels.

### Population admission follow-up

Population configuration and zone identities use the exact buffers admitted.
Height files remain the canonical binary source. Check their hashes, layout,
seams and edit journal on every load. Reuse validation only within the same
immutable zone or tile load. The navigation product uses compact edge slots
bound to each verified source tile. Link islands in manifest order.

Share terrain collider shapes and exact seam bits within a single population
admission, bounded by the 125 × 125 domain. Adjacent owner patches retain
independent transforms, object filters and physics scenes. Release the index
after admission. Never persist Avian handles. Retain original spacing priority
and commit field points only after all required patches succeed. See the
[R17 timings and requalification steps](../operations/R17_STARTUP.md).
