# R17 patrol presentation and reliable events

28 December 2026 · P2-02, P2-03 and P3-07

The Windows test showed uneven patrols from a stationary viewpoint. A connected
sample showed 59 FPS and a 30 Hz world. A later screenshot showed a server
disconnect with the renderer still drawing. These captures do not identify the
disconnect cause or establish frame pacing. The earlier nonzero exit remains
unexplained.

## Changes and trade-offs

The client keeps at most three pending target poses per incarnation, builds one
tick of headroom on starting motion and spends frame time across segments. This
adds roughly 33 ms at 30 Hz. Overflow skips outdated poses. Teleports discard
history. The target remains at its last server position once the buffer drains.
Gameplay, attacks, gait observations and targeting range still use server facts.

On the existing ordered event channel, a position-only view may use space above
a reserve of three maximum wire messages (3,600 of 8,192 bytes). If space is
tight the server retries from current state. Selection replies, membership and
incarnation changes retain their previous priority. Other traffic can still
exhaust the queue. Session lifetime, critical event delivery and wire formats
are unchanged.

## Evidence and remaining checks

An isolated Rust 1.99 replay of the motion code delayed odd 30 Hz updates by
half a tick at 1.5 m/s. At 59 FPS, after one second of warm-up, stationary
frames over nine seconds fell from 126 of 531 to zero. Peak offset from the
latest known pose increased from 7.5 to 10.1 cm. Also check 60 and 120 FPS.
The local Renet 2.0 test withholds acknowledgements for 30 full views, checks
three additional maximum-size messages fit and verifies latest-state delivery
after acknowledgements resume. These are synthetic checks.

Run the workspace checks and compare the same Millhaven patrol from a stationary
camera on Linux and Windows, then move, fight and complete quests. Record build,
frame times, tick changes and wall time. For a disconnect, correlate peer_close,
peer_closed or realm_close with player_leave and the transport summary including
target_states_deferred, max_event_queue_bytes and skipped_intervals. A deferral
alone does not establish the cause of a disconnect. Never attach credentials or
account records. Verify the configured session duration independently.
