# Covenant R17 startup evidence

P4-03, P4-07, P5-23 and P6-09 • 28 December 2026 • review only

[Source b59e6bd](https://github.com/code-studio-au/theia-mmo/commit/b59e6bd26dea6fb4c808daf9102fc46a73b333cb)
builds on 2474148. [Sanitized samples](R17_STARTUP_SAMPLES.json) contain per-process measurements and domain counters. The [runbook](R17_STARTUP.md) describes the commands, trusted inputs and checks. The receipts here cannot authorize activation or serve as release pins.

## Scope and method

* Linux 6.18.64 x86-64, Intel Xeon Platinum 8573C, four CPU equivalents, 16 GiB cgroup limit, overlay filesystem, Rust 1.99.0, locked release server with debug info disabled. Local PostgreSQL 17, empty migrated database and HTTP discovery fixture on numeric loopback. No sign-in, real accounts, hosted infrastructure, production state or distribution changes.
* Checked the private runtime archive against the size and digest in the game approval, then checked each additional approved file. Used the packaged Covenant revision 17 layout with 15,625 height tiles, 4,609 navigation tiles and 773 groups. No Story source export or authoring revision was used. The copies shared immutable files via hard links with separate server artifacts. Local build digests were recorded separately before replay. This is an engineering experiment without an independently signed promotion record.
* Four rotations, four fresh processes per mode, no concurrent builds. Uncached means strict application recomputation. Content verification warms the OS file cache. Time starts at process creation and ends at the successful loopback HTTP readiness response. Peak RSS is Linux VmHWM at readiness. Cloud boot, network wake, login and gameplay are outside this measurement.
* Each sample checked the actual mode and release, 66,726 homes, 67,944 actors, 606 contacts, input, route and population digests, world identity against the client configuration report, clean SIGINT exit and persistence flush. The release tests independently compared both control decoders with strict excursions and client presentation, checked the wrong executable, and compared ordered projected feet and identity with the exported set. A forced overlapping replay was rejected without partial publication.

## Results

| Mode | First ready (s) | Median ready (s) | Restart median (s) | Population median (s) | Median peak RSS (MiB) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Strict | 93.58 | 99.21 | 100.66 | 94.61 | 2,911 |
| V2 | 21.11 | 21.08 | 21.06 | 16.61 | 2,905 |
| V3 | 15.76 | 15.75 | 15.75 | 11.90 | 2,906 |
| V3 plus five | 13.59 | 14.19 | 14.54 | 10.36 | 2,925 |

The four-run medians differ by 85.02 s between strict and fully prepared, and 1.57 s between V3 and fully prepared. Peak RSS increased by about 18 MiB over V3. Maximum observed VmHWM was 2,995,064 KiB. These comparisons are between modes of one executable. They cannot isolate a change from the previous commit or predict performance on a production host.

| Phase median (s) | Strict | V2 | V3 | V3 plus five |
| --- | ---: | ---: | ---: | ---: |
| Terrain admission | 1.247 | 1.492 | 1.144 | 1.103 |
| Ground verification | 0.886 | 1.011 | 0.694 | 0.623 |
| Navigation tile reads and validation | 2.377 | 2.757 | 2.017 | 1.878 |
| Mesh preparation | 0.986 | 0.991 | 0.718 | 0.676 |
| Island links | 4.150 | 3.887 | 3.740 | 3.857 |
| Additional groups | 6.346 | 1.745 | 1.820 | 0.590 |
| Field projection and setup | 4.854 | 4.574 | 0.005 | 0.004 |
| Field spacing | 0.083 | 0.087 | 0.057 | 0.066 |
| Remaining owner patches | 0.006 | 0.011 | 1.718 | 1.746 |
| Field binding and routes | 72.025 | 0.123 | 0.114 | 0.099 |

Cold projection constructs patches as it goes. V3 pays the remaining owner construction cost separately. Product verification took a median 132 ms. The strongest benefit comes from field patrol reuse. Navigation links remain the largest measured prepared component. Edge slots still require source and topology verification, and four samples do not establish a separate speedup for each product. R17 had no explicit group patrol path references. This run provides no separate evidence for a broader persistent route, registry or GPU cache.

## Independent reuse

The additional six selective process checks ran during builds. Use their counters and correctness results only. Each omission produced zero hits in the omitted domain and zero misses in every retained domain. All six produced the same checked identities. Recomputing travel requested nine additional collision lookups, all hits.

| Product | Bytes | Full hits | Misses when omitted |
| --- | ---: | ---: | ---: |
| Placement | 801,452 | 774 | 774 |
| Travel | 20,414 | 9 | 9 |
| Navigation | 22,809,861 | 4,609 | 4,609 |
| Collision | 626,080 | 4,491 | 4,491 |
| Catalogue | 7,280 | 4 | 4 |

Wrong independent pins were rejected by the actual server for each product. Swapping the two field pins also failed before readiness. Synthetic tests cover independent key changes, corruption, executable/schema/domain binding, omitted domains, malformed homes and invalid ordering. V2 was 9,728,271 bytes and V3 was 11,329,731 bytes. The 1,601,460-byte delta includes the executable SHA-256. V3 skips projection only and still checks spacing and collision owners. All artifacts are disposable and specific to the reviewed build.

## Client and remaining limits

The Linux debug client with the public-client feature passed the full configuration check. Two separate configuration-only processes took 27.04 and 25.80 s with peak RSS of 671,884 and 671,004 KiB. Both matched the server world. OS pages were already warm.
The report starts neither renderer nor network. The world GLB, creature scene requests and portrait decoding now wait for entry. Admission, checked model source reads and preview assets remain before entry. The change can shift latency to entry. No explicit graphics cache was added. Backend, GPU and driver-managed caches remain local.

A standalone optimized Rust probe ran the actual dressing index against 617,807 rows, using spans derived from GLB position accessor bounds as a proxy for Bevy bounds. Index build took 476 ms, hits took 41, 56, 16 and 14 ms during competing builds. All permutations equalled a fresh stable sort. Timings exclude GLB parsing, key generation, GPU work and roster rendering. The on-disk index was 2,471,356 bytes. Concurrent synthetic LOD requests used one verified tile read versus four uncached reads. A new store rejected corrupted bytes and accepted a repaired tile on retry.

No native Windows or Linux interactive roster, world-entry, movement, save/reconnect or rollback qualification is claimed. Keep publication on hold. Retest a clean install and restart, repair interrupted or damaged content, idle on the roster past both deadlines, select/create a character and enter. Check terrain, nearby creatures, portraits, movement, interaction, combat, escort and reconnect. Record hardware, driver/backend, phase times, peak memory and redacted cache outcomes.


## Verification

[Linux and Windows checks](https://github.com/code-studio-au/theia-mmo/actions/runs/52284103441) passed on b59e6bd. Local formatting, denied-warning all-target Clippy for core, network, server and client, ten Python staging and benchmark tests, three focused client tests, and the five-domain subprocess test passed. The local core/network/server run during compilation and preparation had 1,384 passes, 45 ignored and two timing failures. Both affected suites passed on an idle rerun with unchanged deadlines (navigation_worker 6/6, scheduler_qualification 1/1). Both R17 release tests above ran explicitly, one test each.
