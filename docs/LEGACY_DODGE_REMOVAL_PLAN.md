# Legacy dodge removal — implementation checklist

Status: dependency audit in progress; no gameplay behavior removed yet.

Decision: dodge is no longer an intended gameplay mechanic. Remove its runtime feature and test coverage without altering normal movement, jumping, collision, prediction/correction, or Classic-style combat.

## Confirmed dependencies
- `apps/client/src/main.rs`: `--dodge-profile` parsing, policy injection, client input and animation registration.
- `apps/client/src/dodge.rs`, `apps/client/src/dodge/animation.rs`: client-only feature.
- `crates/core/src/dodge.rs`, `crates/core/src/dodge/snapshot.rs`: core dodge types.
- `crates/network/src/lib.rs`: exports dodge input/prediction/wire modules.
- `crates/network/src/simulation.rs`: world/actor dodge state, command admission, tick handling and corrections.
- `crates/network/src/kinematic.rs`: dodge-specific horizontal movement path; preserve ordinary collision solver.
- `crates/network/src/prediction_wire.rs` and `crates/network/src/renet_runtime.rs`: command/correction compatibility and gameplay client bindings.
- `content/gameplay/development-dodge.json`, `content/gameplay/development-gameplay-dodge.json`: obsolete development profiles.
- Dedicated dodge test files in core/network; inspect other tests for references before deletion.
- Preserve `docs/archive/experiments/DODGE_MOVEMENT.md` as historical context.

## Implementation sequence
1. Search all source, tests, examples, docs and workflow scripts for dodge symbols, including `Intent.dodge`, `pose.dodge`, `DodgeClient`, `enable_dodge`, and `--dodge-profile`. Record non-dodge consumers before editing.
2. Remove dodge client startup flags, resources, animation and input systems while keeping Classic and normal controls.
3. Remove dodge transport negotiation and codec selection; retain ordinary prediction/correction and Classic protocol handling.
4. Remove dodge state and transitions from simulation, core types and kinematic movement without weakening movement validation or collision.
5. Delete dodge-only runtime modules, development profiles and tests after shared consumers compile; update documentation and references.
6. Run formatting, clippy and workspace tests on Linux and Windows. Verify movement, jump, network correction and Classic combat regression tests.
7. Merge only after both platform workflows pass and review confirms no gameplay regression.

## CI evidence
Run 50165780063: Linux Rust, Linux asset/lore, Windows asset/lore passed. Windows Rust failed in `crates/network/tests/dodge_renet.rs`, test `encrypted_impaired_dodge_commands_and_corrections_preserve_distance_nonce_and_cooldown_at_all_rates`, with `Dodge did not complete` at 60 Hz.

Do not disable unrelated tests or mark CI green before a fresh verified run.

## Verified shared-interface coupling (18 December 2026)
- `crates/network/src/wire.rs:29-35`: `Intent.dodge` is part of the shared input representation and validation. Do not remove without updating every constructor, encoder and test fixture.
- `crates/network/src/simulation.rs:71,87,168,211,560-582`: both `World` and actor state carry dodge state; command admission and correction snapshots depend on it.
- `crates/network/src/renet_runtime.rs:1376,1671`: server chooses dodge-specific correction and command codecs when the profile is active; removal must retain Classic and standard codecs.
- `crates/network/src/renet_runtime.rs:2027-2106`: client mode carries `DodgeClient` and transport admission; remove its fields and branches with call sites.
- `crates/network/src/commands.rs`: no direct dodge references in current branch; avoid unnecessary edits.
- Do not delete `development-dodge.json` yet: surviving runtime and test sources still load it. Delete after all consumers are removed.

Cleanup branch has removed six dedicated dodge tests and the obsolete dodge gameplay manifest; these changes do not constitute a successful build or complete runtime removal.
