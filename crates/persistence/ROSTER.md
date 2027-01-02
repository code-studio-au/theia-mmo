# P3-16 · R17L checkpoint qualification

The worker accepts up to the configured actor cap per publication. Normal builds retain eight slots. The stress feature enables 128 slots. The pending mailbox merges positions by character, preserving unrelated entries when several producers publish before the worker runs. A conflicting identity, older pending sequence, duplicate character in one call or overflow rejects the entire incoming update.

The worker takes pending records before awaiting PostgreSQL. It commits at most eight records per transaction. A roster can span transactions. An error can leave earlier transactions committed, but the worker reports failure and does not advance the completed generation for that roster. The admission layer must also check for stale records. Stop publication before calling shutdown.

## Reproduction

Build the probe from the workspace root with `cargo build --locked --release -p theia-core -p theia-persistence --features theia-core/r17l-stress --example roster_qualification`. Use a fresh disposable cluster owned by the repository's private_postgres fixture, with THEIA_TEST_DATABASE_URL and THEIA_TEST_POSTGRES_DATA set by that fixture. The executable verifies ownership before writing.

Run the example executable with `write 32`, `write 48` and `write 64` once each, restart the same test cluster, then use `read` for the same counts. The first round blocks one row and submits the other characters in groups while the worker waits. The next 29 rounds publish full rosters. Timings cover publication through commit acknowledgement for those 29 rounds only. Each read checks the last position and sequence for every synthetic character.

Run worker_contract serially against an owned fixture with ignored tests enabled. In the stress build the failure test deliberately rejects the ninth record, after the first transaction commits. In normal builds the failure occurs in the first transaction.
