# P3-16 · Combined stress rehearsal

Run this example only on a private loopback network with the disposable PostgreSQL fixture from the persistence tests. It cannot use account tickets or accept a public bind. The fixture checks the database directory and ownership marker before the store opens. Use a fresh scratch directory for each run.

1. Build with `cargo build --release --locked --features theia-server/r17l-stress -p theia-server --example combined`.
2. In a scratch directory containing the complete Covenant revision 17 server Runtime, start an empty owned PostgreSQL fixture. Export THEIA_TEST_DATABASE_URL and THEIA_TEST_POSTGRES_DATA from the fixture. Copy the example to the scratch directory.
3. From Runtime run `../combined 600`. The parent holds private tickets and a synthetic expected-state manifest. Discard them after verification.
4. Stop and restart the same fixture. From Runtime run `../combined 0` to reload all 80 records and compare their exact coordinate bits and sequences. Stop the fixture and discard the scratch directory.

The 20 Hz simulation runs in the parent process. A child process runs the 80 Renet clients and impairment relays. The ten-minute timer begins after all peers acknowledge the terrain and receive combat and targeting state. Server metrics include staggered joins. The checkpoint worker receives the actual simulated poses every five seconds, including a first and last checkpoint. Storage verification covers position checkpoints only.

Peers share one field encounter, alternate short runs and cast a one-damage spell on nearby live targets. The deliberately low damage keeps targets available across many casts. This uses the complete authored terrain and population with the development spell profile. Account login, quests, player death and retaliation, production builds, external network conditions and a separate load generator are outside this profile.

Check each sample for 80 ready peers and advancing snapshots. Inspect damage by distinct attacker, committed count, transport errors, skipped intervals and actual completed ticks per second. A successful process exit verifies the data path. It is insufficient to establish a sustainable player cap.

## Latency and loss qualification

Each ticket points to a separate private UDP relay. Both directions receive a
40 ms minimum delay and approximately one percent independently sampled loss
before forwarding encrypted packets. Seeds are fixed per peer. Task scheduling
affects ordering, so repeats need not lose the same messages. End-of-run relay
counts include connection setup and the two-second cast drain. In-flight packets
still queued at teardown are counted separately from simulated loss by subtraction.

The example requests a 2 MiB receive buffer on its loopback server socket. Check
the actual printed value since kernels can double or clamp that request. To
compare against the standard 2400-byte Renet allowance per I/O update, set
R17L_COMPARE_BUDGET=1 for a 4800-byte allowance only in the stress server using
the checkpoint bridge. The movement payload limit remains 1200 bytes.

The age histogram counts each ready client's latest snapshot tick subtracted
from the latest server checkpoint tick at each 50 ms poll. This samples state
freshness, including delivery and scheduling, not ping. Compare it to receive
errors from the private namespace, missing baseline counts, and the final
simulation and I/O summaries. Cast totals count requests from the active phase
and decisions through drain. Damage counts stop at the end of the active phase.

For the jitter profile, set R17L_BURSTS=1. Each datagram receives a seeded
30–50 ms delay, so delivery order may change. Loss events drop three packets in
one direction, including the trigger packet. Loss averages about 1% in each
direction. Set R17L_CLIENT_10MS=1 to compare 10 ms and default 5 ms client
polling in stress builds on loopback. Keep the 5 ms server pump unchanged.

The pump counters partition missed deadlines by whether work alone consumed
the 5 ms budget or whether starting late contributed to the miss. The
due_by_sim_end count overlaps both groups. It counts missed polls whose
scheduled instant was at or before completion of the previous simulation
step. This includes polls already late when that step started.

R17L_ISOLATE_SERVER=1 runs the simulation and its network loop together on
a separate current-thread Tokio runtime. Database
tasks remain on the main runtime. This separates scheduling within one process
without reserving a CPU or changing production thread counts. All comparisons
start bots at the next valid cast slot. Sequence 2 must no longer collide with
the artificial burst that used to occur on joining.

## Split-step experiment

With R17L_SPLIT_STEP=1 the stress checkpoint server moves the world into
one Tokio blocking-pool job per simulation tick. The server continues Renet
update, encrypted receive and send every 5 ms while that job runs. The job
returns the world and snapshot before any gameplay dispatch or publication.
There is never a queue of future world steps. This adds a handoff each tick.
The default server and hosted account path do not opt into this experiment.

Compare with R17L_SPLIT_STEP=0 on the same host, binary and network profile.
Keep R17L_ISOLATE_SERVER unset. Use R17L_BURSTS=1, R17L_CLIENT_10MS=1
and R17L_COMPARE_BUDGET=1 for both. The split summary counts transport polls
during simulation. These polls contribute to the overall I/O metrics but do
less work than full dispatch polls. Compare absolute misses and tick skips as
well as percentage, snapshot ages, combat decisions and durable readback.

Independent network worker (private checkpoint benchmark)

Set R17L_NETWORK_WORKER=1 instead of R17L_SPLIT_STEP for a separate 5 ms
Renet and Netcode loop. Leave the other comparison settings above unchanged.
The worker owns the socket, encryption, acknowledgements and packet sends.
Gameplay drains messages and publishes state on the original thread. World
updates still run at 20 Hz. Account-backed hosting is excluded.

Each channel in each direction holds at most 64 messages or 8 KiB per peer.
These limits are additional to Renet's own buffers. A data queue overflow
disconnects that peer. The shared lifecycle queue holds twice MAX_PLAYERS
notices and fails the experiment on saturation. Shutdown signals and joins
the worker without promising delivery of remaining outbound data.

Compare snapshot ages and decision counts first. With the worker enabled,
transport_summary.io measures gameplay dispatch, while network_worker
reports independent transport timing, skipped slots, contested mailbox
polls, overflow and queue residence maxima. Incoming counts and queue
peaks are sampled from peers still present at shutdown. Require all configured
peers throughout before comparing runs.

Idle flush comparison (P1-07, R17L private experiment)

After the worker control (R17L_NETWORK_WORKER=1) and inline control (=0),
repeat the worker with R17L_BATCH_IDLE=1. The worker continues to receive
every 5 ms. If no messages were transferred to Renet this poll, it can
defer send_packets once. The next poll always flushes, even when idle.
ACKs, retransmissions and any Renet backlog can therefore wait one extra
poll plus scheduling jitter. This does not change channel or wire formats.

The relay reports encrypted UDP payload bytes and datagrams up to 96 bytes
before simulated loss, ordered upstream then downstream. Small datagrams
are not necessarily ACKs. The sweep histogram uses a separate 7 ms observer
to sample snapshot age across the 50 ms simulation cycle. Compare it with
the original 50 ms sample, alongside traffic, deadlines, cast outcomes,
queue occupancy, and durable readback. Require fewer downstream packets
and bytes with no regression in sweep p95/p99, no simulation skips, queue
overflow or disconnects and complete 80-player save verification.

Adaptive idle flushing (P1-07, private R17L worker)

With R17L_NETWORK_WORKER=1 and R17L_BATCH_IDLE=1, compare
R17L_ADAPTIVE_FLUSH=0 (fixed idle batching) with =1. Keep the same world,
client polling, jitter, bursts and byte allowance. A blocked outbound
queue or 2.5 ms elapsed from the scheduled start forces an idle flush.
After spending at least 4 ms of the 5 ms budget, flush for at least the
next five polls. A full budget extends recovery to 20 polls. Fresh messages
always flush and consecutive idle deferrals remain prohibited. The worker
summary counts otherwise deferred flushes as forced and polls at or above
4 ms as pressure when adaptive mode is active.

Check that the policy activates and returns to idle batching. Compare
network deadline misses, bytes and packets, queue waits and 7 ms sweep
ages. Require no simulation skips, disconnects or queue overflow and
verify every position after restarting the disposable database. Do not
infer a production default from one paired run.

P1-07 fixed batching load profile

The second argument selects the number of bots (default 80, at most
MAX_PLAYERS). Use the same count in the duration run and restart check.
The 8-column starting grid grows by rows. Additional cast offsets wrap
inside the four-second cycle. Availability, sight lines and competition for
targets vary with the crowd. Treat rejections separately from transport loss.

Set R17L_PROFILE=1 to print aggregate nanoseconds for Renet maintenance,
receive, peer queues and transmission on the independent worker. For a
deeper breakdown, run profile_transport.py with the local Cargo source
directory for renet_netcode-2.0.0 and a new scratch destination. Use the
scratch copy only in a disposable build with a Cargo patch override for
renet_netcode and the adjacent renet copy. It collects thread-local wall time and counts, reported on
server thread exit. Never edit the registry or ship this diagnostic copy.

Use R17L_NETWORK_WORKER=1 R17L_BATCH_IDLE=1 R17L_ADAPTIVE_FLUSH=0
R17L_BURSTS=1 R17L_COMPARE_BUDGET=1 R17L_CLIENT_10MS=1 throughout.
Record missed simulation deadlines even if no intervals were skipped.
A run that loses a client or fails durable readback is incomplete. Include
its diagnosis and partial timings separately from completed runs.

## Split load generator and replication comparison

The Linux stress executable defaults to **80**. This is a qualification target.
Use 96 only as a regression probe for the ordered event backlog. Keep the
fixture and server on one CPU set and set R17L_BOT_CPUS to a separate set,
for example run the parent with taskset -c 0,1 and R17L_BOT_CPUS=2,3.
The child receives no database settings. A private inherited Unix socket
carries readiness parameters, tick observations, actor IDs and save triggers.
Gameplay, confirmations and casts always traverse encrypted UDP. Measure
each PID separately. Both processes still share host resources and loopback.

Stress version 21 uses compact movement. Only the exact acknowledged roster
can replace an explicit ID list. Signed millimetre offsets refer directly to
an acknowledged key. Large offsets and sequences fall back to full values.
Beyond 48 m update every other pose, beyond 128 m every fourth, subject
to packet budget. Preserve the complete visible set, owner precision, selected
target and incoming combatants. Set R17L_OLD_MOVEMENT=1 for the control.
Keep both endpoints on the same stress build. Release version 22 uses compact movement and rejects stress peers.

The stress client's ordered event receiver allows 32 KiB for reordering.
R17L_OLD_QUEUE=1 restores the original 8 KiB receive limit. Server queues
and send limits stay fixed. In the instrumented copy, event_profile reports
peak requested bytes including slice reservations, message distance ahead
of the read cursor, longest observed stalled read in ms, allocations above
the old limit and rejected allocations. Filter by limit=32768 for clients.
The ordered_event_gap_recovery test in the scratch renet crate checks
reordering, exact delivery and the hard limit.

Run the profiler on a fresh directory. Patch both generated crates in an
isolated checkout and restore its lockfile afterwards. On Linux only, set
R17L_SENDMMSG=1 to batch up to 32 encrypted payloads per syscall. Each
flush drains its tail. A partial send retries only the unsent suffix using
send_to. Compare batch calls plus fallback against ordinary payload sends.
The send timer includes copying and final flushes. Handshakes and replies
from receive processing are outside this counter. The normal build uses send_to.

## P1-07 / P3-16 independent server comparisons

Use `--features theia-server/r17l-stress,theia-network/r17l-qualify` for
the combined example. Use only `--features theia-network/r17l-qualify`
for the regular server with synthetic loopback accounts. Both use release
optimisation. Set the decimal `R17L_OPT_MASK` before starting each process.
The mask is read once. Standard builds ignore it and enable all eight paths.

| Bit value | Behaviour |
| ---: | --- |
| 1 | Sample whole-population pursuit and threat counters on clean exit |
| 2 | Share field visibility during the post-step publication phase |
| 4 | Query immutable contact cells and include moving escorts |
| 8 | Reuse threat, neighbouring creature and wildlife vectors |
| 16 | Suppress redundant presence work, inventory polls and party roster copies |
| 32 | Retain occupied home-cell windows with fresh distance and engagement checks |
| 64 | Hold minor unselected target movement for at most one extra tick |
| 128 | Throttle routine patrol decisions while preserving per-tick movement and interruptions |

Compare zero with each single bit, then 255. Keep the same binary, world,
tick rate, CPU assignments, bot policy and impairment settings. The zero
mask controls algorithm choices within this binary. It retains the added
struct fields, so use an older binary to measure their memory cost.
Test contact and inventory publication with account peers, as the combined
harness focuses on movement, combat and persistence. Report missed
deadlines alongside throughput and verify every saved record after restart.
