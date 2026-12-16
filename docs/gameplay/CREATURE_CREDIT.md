## Covenant enemy credit — 15 December 2026

P3-09 / P3-10 / P3-11. The same authoritative pursuit and retaliation
definition supports the original wolves, additional enemies and named bosses.
The server resolves a fatal life to its authored group before producing XP,
journal or loot opportunities. The shared behavior template grants no credit
by itself. The original tag owner, exact victim life and durable receipt rules
still apply.

| Authored source | Kill identity | Covenant XP per eligible kill |
| --- | --- | --- |
| Original wolf or escort wolf | `theia.dev.training-creature` | 25 |
| `theia.foe.<species>.<level>` | `theia.foe.enemy` | 25 |
| `theia.foe.<species>.<level>.boss` | `theia.foe.boss` | 100 |
| Neutral wildlife | Its own `theia.wildlife.<species>` | No matching XP recipe |

The XP amounts come from the Covenant package's `world/gameplay/progression.json`.
Defeating a non-wolf enemy cannot advance a wolf objective or earn a wolf-only drop.
Quest objectives and loot recipes must name the relevant kill identity. Boss
names and species are presentation data. All named bosses share one kill
category, so a boss objective using this identity counts any named boss.

The enemy model key selects a known rig and an integer level from 1 to 32.
A boss group must have exactly one member. With level `L`, ordinary health is
`26 + 15 × L + L²` and boss health is three times that amount. These values
are Theia playtest tuning. Incoming ordinary melee uses the existing combat
profile with the authored level. Group and rank stay fixed across respawn,
while the retired entity key can no longer qualify for another award.

The [regional observer check](../client/PUBLIC_CREATURE_ATTACKS.md) verifies
an eligible ordinary kill with one opportunity, a higher boss XP recipe and
a fresh life at the same home after respawn. It does not exercise a durable
boss grant or qualify the encounter balance. Earlier account and persistence
evidence follows.

P3-09 / P3-11 population kill and possession journal integration,
14 November 2026: the frozen account/native qualifier now optionally combines
one accepted kill objective with the one-pelt possession objective. A bounded
opt-in driver marker pauses ordinary pickup after death; it never writes gameplay
state. The pre-acceptance kill leaves no journal entry. After acceptance all
counts start at zero. The next population death produces kill 1/1 and pelt 0/1,
Active, 50 XP and unchanged backpack revision 3. Only explicit pickup advances
possession to 1/1/Ready. Visible turn-in consumes the pelt, awards XP and completes
the quest. PostgreSQL restart/same-character rejoin retains both counts at 1,
Completed revision 4, 75 XP and backpack revision 6 with 102 tokens/no pelts.
Original conditional generation rights and four consumed claims remain unchanged.

Evidence: build/population-kill-journal-native-v1/qualification.json,
accepted/kill-before-pickup.json, phase journal-sql.txt and screenshots. Normal
five-NPC pursuit, equipment/mana/facing/range/casts and private pickups apply;
quest acceptance/turn-in use PID-bound OS buttons. Explicit one-kill/one-pelt,
guaranteed-loot fixture, native Linux 1280x720 RX 7900 XTX / RADV NAVI31 / Vulkan /
Mesa 26.2.6, zero GPU diagnostics. This proves ordinary population journal credit
separately from item possession, not party credit, authored quest publishing,
Windows or capacity. All 265 client tests (four ignored), fmt, strict workspace/
all-target Clippy, Python compile and diff checks pass; logs:
build/population-kill-journal-{client-tests,clippy}.log. Gameplay server and existing
network contracts are unchanged. Next: publish a checked authored guide and quest
snapshot beside a population, retaining exact world/contact identity. Local only.

P3-06 / P3-09 / P3-10 / P5-17 authenticated native population competition,
14 November 2026: two distinct OIDC accounts now qualify the ordinary pursuing
editor population together through one normal authoritative server. The owner
lands one Arcane cast, stops attacking, then the other player lands four casts
and finishes the NPC. Shared damage threat transfers once; both clients observe
the public windup toward the finisher, its private incoming windup and remote-victim
wolf animation. Actual health lost totals 100; four neighbouring NPCs remain
undamaged. Normal equipment, mana, facing/range checks and cast timing apply.

Only the original tagger receives 25 XP, the training reward and both corpse
pickups: inventory revision 4, one pelt and 101 tokens. The finisher retains zero
XP/rewards and equipment revision 1. Actual SQL has one XP receipt, three consumed
owner claims and two corpse claims for one victim life. PostgreSQL process restart,
fresh server, separate account login and both character rejoins preserve exact
inventories/XP without additional grants. Fresh health is 62/85; health is transient.

Evidence: build/population-competing-accounts-native-v3/qualification.json, matching
binary hashes, fresh/transfer-sample.json, both native screenshots and fresh/resumed
SQL records. Linux RX 7900 XTX / RADV NAVI31 / Vulkan / Mesa 26.2.6, zero GPU
diagnostics. The test-only client driver can request an exact currently live target
and wait for another player's kill before collecting; it still sends ordinary
selection, equipment, cast and pickup requests. No OS input or prepared damage.
The initial harness cutoff was too strict at the 2.9 m NPC stopping boundary;
match existing 2.95 m selection and await committed diagnostic publication after
pickup. All 265 client tests pass (four fixture-dependent ignored), strict workspace/
all-target Clippy, fmt, Python compile and diff checks pass. Evidence:
build/population-competing-driver-tests.log and population-competing-driver-checks.log.
This is native Linux/30 Hz normal grants and loot, not a new gameplay policy,
Windows or MMO capacity claim. Multi-rate impaired transport and SQL contracts
remain separate. Next: close the remaining normal population quest-only loot
integration gate, preserving exact journal/owner eligibility. Local only.

P3-06 / P3-09 / P3-10 / P3-11 pursuing population durable competition,
14 November 2026: extend the retained owned World/PostgreSQL qualifier with an
explicit --threat population mode and 20/30/60 Hz selection. It uses the normal
configured navigation, retaliation, reset, shared damage threat and public NP01
observation. Accepted Arcane casts move the victim from the first tagger to the
finisher; exact public/private windups agree and an incoming ordinary strike reaches
the finisher. Every live sample checks damage-threat totals against actual health
lost and unchanged tag ownership. Death clears the table; neighbouring NPC health
is unchanged. The existing no-cost/unequipped Arcane and synthetic account/accepted
legacy quest fixtures remain explicit, without production gameplay changes.

At all three rates the first tagger alone receives 25 XP, one accepted quest count
and one unconsumed training claim. SQL lock withholding, continued fixed steps,
replay idempotency, wrong-recipient refusal, fresh Store connection and PostgreSQL
process restart all pass. Passive-population and singleton receipt regressions
also pass. Evidence: build/population-threat-receipts-{20,30,60,passive,singleton}-v1/
verification.json. Strict workspace/all-target Clippy, fmt, 25 server tests, Python
compile and diff checks pass; see population-threat-receipt-final-checks.log and
population-threat-receipt-server-tests.log. Socket-dependent tests were rerun outside
the restricted sandbox. This adds no OIDC, encrypted-client, corpse-consumption,
native Windows or MMO capacity claim. Next: competing authenticated native clients
with normal durable grants/loot, retaining these separate receipt contracts. Local only.

Population durability follow-up, 13 November 2026: the owned qualifier accepts
`--population PACKAGE` and checks one contested NPC among five checked passive actors.
First tag owns the durable XP, legacy quest count and training claim; the finisher's
replay is refused. Both old singleton and population modes survive PostgreSQL process
restart. This uses explicit unequipped/no-cost Arcane and synthetic account/quest
fixtures, not normal population quest interaction or SQL-backed encrypted clients.
Evidence: `build/population-credit-durable-v1/verification.json`.

# Ordinary creature ownership and credit — 2 November 2026

P3-09 / P3-10 / P3-11 / P4-08. Prerequisites: typed authoritative outgoing
ordinary/special/spell health-loss facts, exact player life and NPC lifetime,
central combat membership, and the existing durable economy adapters. This is a
pure-core prerequisite; normal rewards still use the qualified last-hit fixture.
No gameplay, transport, account or persistence behavior changes in this slice.

## Adopted direction and explicit fixture policy

Follow the first qualifying effective damaging contribution decision in
[DECISIONS](../DECISIONS.md). Tag ownership, contributions and downstream XP, quest
and loot decisions remain distinct. This implements Theia's selected policy,
not a verified reproduction of every Classic party/range/death rule. Distances
remain metric; this slice has no dimensional coefficient or range conversion.

`development-creature-credit.json` declares schema 1,
`creature_credit_fixture_v1` and a bounded maximum of 32 contributors. Strict
parsing rejects unknown fields, unsupported versions, invalid content IDs,
zero/oversized capacity and input over 4 KiB. No dependency is added.

`theia_core::creature_credit::Ledger` accepts trusted resolved damage facts only.
The first positive health loss tags the exact NPC encounter to the player's
session identity; avoided, prevented, overkill and zero effective damage cannot
establish ownership. A competitor's fatal hit does not transfer ownership.
Contributions aggregate actual health lost separately from ownership. A later
policy must decide eligibility and distribution; the ledger grants no entitlement.

White-melee and ability damage have separate source-life sequence spaces.
Duplicates/backward sequences and earlier source lives refuse atomically.
Connected player death alone does not clear ownership; a newer life contributes
to the same session total. Durable character IDs belong to the existing admission
adapter outside the simulation. This is not a cross-session/account claim.

Authoritative evade or tag-owner departure abandons the encounter and clears its
claim/contributions. This is an explicit initial Theia departure policy. A checked
encounter generation advances so delayed old facts cannot retag the reset NPC.
NPC respawn requires a fresh entity key and a fresh ledger. Finishing a confirmed
death yields one immutable ownership/contribution fact; repeated finishes refuse.
An untagged death produces no implicit owner. Death facts do not acknowledge XP,
quest or loot success; their separate durable transactions remain necessary.

A future World adapter must validate source admission/liveness and the current
encounter, convert immutable resolved damage, preflight a bounded ledger clone
before committing health/RNG, and commit both together. The ledger itself cannot
authenticate callers, prove death or infer final-hit eligibility. All refusals,
including full contributor capacity and counter exhaustion, leave it unchanged.
Zero damage allocates no slot and advances no sequence or observation watermark.
The authority must not reinterpret a previously immutable zero-damage fact as a
later positive-damage event with the same identity.

## Qualification and remaining acceptance

Eight focused checks cover competing hitters, zero damage, independent event
namespaces, duplicate/old-life rejection, connected-life replacement, capacity,
reset generations, fresh NPC identity, stale ticks/epochs/self hits, once-only
finish, untagged death and checked damage/generation exhaustion.
All 258 core tests, formatting and workspace/all-target denied-warning Clippy
pass. Source/proof: `build/creature-credit-core-qualified-v1-20261102`.
Network/client baselines are inherited from the preserved playable checkpoint;
this headless prerequisite has no rendering change or new native GPU claim.

Next: opt-in World adoption with pre-admission exact policy identity and atomic
ordinary/ability damage integration; competing-player, zero-damage, reset,
disconnect and respawn tests at 20/30/60 Hz. Then bind separate XP/quest/loot
eligibility adapters and actual durable competing-player acceptance before
replacing the normal last-hit fixture. Party/shared-target eligibility, range,
level filtering and disconnect/reconnect claims remain separate work.

## Opt-in World qualification

P3-09 / P3-10 / P3-11 / P4-08: pre-admission `enable_creature_credit` requires the
explicit typed-damage/membership World. The exact validated policy bytes wrap
World identity after membership and before later reward/progression wrappers.
Older Worlds, manifests and normal rewards remain unchanged.

Ordinary outgoing melee and typed Sword/Arcane resolution preview a bounded
ledger candidate before health, private damage RNG, retaliation, membership and
combat facts commit. Incoming NPC damage cannot tag the creature. A fatal hit
finishes one immutable ownership/contribution fact retained for the exact NPC
life; this is available to later policy adapters, with no grant or durable I/O
in the simulation step.

A server-issued resolution serial, separate from cast/request and autoattack
sequences, supplies contribution ordering. A legitimate slow spell can land
after a later instant cast. Cast start captures the encounter generation; that
capture travels with the projectile through impact. Owner departure and pursuit
Return/Blocked clear the ledger and advance its generation before damage runs.
Old in-flight contributions refuse without health/RNG or fact commits. This
opt-in refuses outgoing damage while Return/Blocked so a new attack cannot
immediately restore a cleared claim; older generic damageable-return fixtures remain preserved; ordinary/typed
paths already rejected return damage independently of credit. This is an explicit initial Theia reset boundary, not full
Classic evade/heal/immunity behavior. A fresh NPC life starts an empty ledger.
Connected player death alone keeps the session claim; a subsequent pursuit reset
can independently abandon it. Fatal facts remain available after owner departure
until NPC replacement; downstream eligibility remains a separate decision.

Twelve focused checked-terrain/Avian tests pass, including competing-player
ownership, zero-damage hostility, actual projectile impact and delayed old flight,
white incoming/outgoing distinction, exact identity/admission, atomic capacity
refusal, reset, life replacement and fresh NPC respawn. Multi-rate cases use
20/30/60 Hz. Specials deliberately have zero avoidance/critical probabilities
(or forced misses in the zero-damage case); deterministic Arcane draws retain
its existing landing rules. These are fixture World tests, not normal balance,
authenticated transport, native competing-player or durable reward evidence.
All 258 core / 621 network (ten skips) / 123 client tests, formatting and
workspace/all-target denied-warning Clippy pass. Source/proof:
`build/creature-credit-world-qualified-v1-20261102`. Existing UDP checks regress
older modes; new-profile encrypted/durable competing-player acceptance remains.
No new transport or normal launcher/client flag is adopted yet.

The next recipient slice must keep ownership and eligibility distinct: an
ineligible or departed owner must not silently hand rewards to the last hitter.
Bind an explicit versioned solo-recipient policy before changing adapters. The
initial quest currently shares the XP kill transaction/queue; that coupling must
be stated, with party/shared-quest distributions deferred until independently
versioned eligibility and receipts exist. Existing loot offers are nonrepeatable
training rewards, not a general per-corpse loot system. Preserve those durability
and consumption guarantees rather than relabeling them as completed MMO loot.

## Explicit solo-recipient qualification

Schema 2 `development-creature-credit-solo.json` declares
`solo_tag_credit_fixture_v1` with `recipient: solo_tag_owner`. Schema 1 remains
ownership-only and retains last-hit reward adapters. Missing/null policies,
wrong schema/ruleset pairs and unsupported recipients reject; no silent upgrade.
Both modes retain the bounded contribution and encounter contracts above.

The new mode retains the exact immutable fatal World event alongside the
ownership fact. XP and training reward adapters accept only that event for the
current creature lifetime, resolve its tag owner, and require the same admitted
session. A competitor's fatal hit changes neither recipient. Changed actor,
life, sequence or damage facts, nonfatal observations and old NPC lives cannot
authorize it. No current owner means no fallback to the final hitter. A connected
dead owner remains eligible in this initial Theia fixture; party, level/range and
shared-target eligibility are unimplemented. Existing accepted-quest rules still
apply in the XP/quest transaction. These remain coupled for this solo fixture;
independent quest-sharing distributions require a later versioned interface.
Training reward offers remain nonrepeatable per character/recipe, with no new
per-corpse loot system or loot-consumption claim.

Six focused World recipient checks and one actual encrypted UDP test pass. The
UDP test uses two separately bound synthetic XP/reward owner ports at 20/30/60 Hz,
20 ms delay / 30 ms jitter, periodic loss/duplication and observed reordering.
Only the first effective hitter receives one XP kill and one training offer;
the final hitter receives neither. Both see the same typed public combat facts.
Queueing does not publish committed XP: the synthetic owner still reports zero.
These are deliberately separate from PostgreSQL and normal OIDC/native evidence.
All 259 core / 628 network (ten skips) / 123 client tests, formatting and
workspace/all-target denied-warning Clippy pass. Source/proof:
`build/creature-credit-recipient-qualified-v1-20261102`. An owned
PostgreSQL/public-World qualifier follows to check actual commit, replay and
reload boundaries. No normal launcher/client adoption or new durable/native
claim is made by this checkpoint.


## Owned World/PostgreSQL qualification

`apps/server/examples/creature_credit_durable_qualification.rs` constructs the
public saved-terrain/Avian World with checked baked navigation and the explicit
solo policy. It drives two player sessions: one establishes the first effective
tag and the other lands the killing Arcane impact. Creature speed/perception and
an unequipped, zero-cost Arcane catalogue are explicit fixture data; no private
equipment setter or normal equipment rule is exposed. Synthetic accounts and
trusted Store quest acceptance are used. This does not claim OIDC, normal NPC
acceptance, encrypted transport or native player evidence in this process.

Actual World XP/training opportunities select the first player. The qualifier
maps its session to a created character and submits work through the existing
asynchronous persistence Publisher/Worker. A held XP row lock prevents completion
while ten further fixed steps advance. After release, XP and accepted-quest count
commit atomically; the training offer has its separate existing durable receipt.
Replaying both paths yields no duplicate. A fresh Store connection verifies
owner XP 25 / quest count 1 / one unconsumed claim and final hitter 0 / 0 / 0.

`tools/qualify_creature_credit.py` requires a new owned output directory, the
existing disposable PostgreSQL SDK and checked terrain/navigation. It verifies
fsync, synchronous_commit and full_page_writes, then restarts PostgreSQL after
the example exits and reads recipient state and receipt counts again. Password
files are removed on exit. The initial run remains preserved. The final run in
`build/creature-credit-durable-v2-20261102` additionally rejects a wrong-character
replay without partially changing its XP/quest state. Formatting, workspace/all-
target denied-warning Clippy, the server test, qualifier build and Python compile
pass. Core/network/client code is unchanged from the 259 / 628 (ten skips) / 123
recipient checkpoint; those counts are inherited, not rerun for this example.
Exact source, executable and public proof:
`build/creature-credit-durable-qualified-v1-20261102`.
Loot consumption, general corpse loot and normal scene adoption remain separate.

## Normal application qualification

P2-14 / P3-04 / P3-09 / P3-10 / P3-11 / P4-08: schema-10
`development-gameplay-classic-credit.json` adds the explicit `creature_credit`
role to the twenty-role membership bundle. Rust validation requires the complete
schema/context, exact distinct files and a supported bounded solo-recipient
policy. Normal application loading refuses the ownership-only schema-1 policy.
Older manifests retain their behavior.

The normal launcher snapshots and forwards `--creature-credit` to server and
client. Both load at most 4 KiB plus a refusal byte and validate the exact policy;
client identity and authoritative World bind it immediately after membership,
before reward/progression and later Classic wrappers. Membership's existing
secure/predicted/classic context remains required. No new packet or cosmetic
inference of ownership is introduced: PL02 life/combat and CE08 typed damage
remain the existing transport contracts. XP, accepted-quest count and training
offers use the versioned authoritative solo-recipient adapter.

Three validator and two Python cases cover twenty-one-role staging, exact byte
hashing, complete context, unsupported/null policies, aliasing and byte/capacity
bounds. The native helper's `--solo-credit` mode selects the new bundle while
retaining its actual OS controls, combat/peace glyph, typed kill, durable XP/offer,
GPU diagnostic and passive-contact checks. All 259 core / 631 network (ten
skips) / 123 client / 47 Python tests, formatting, workspace/all-target denied-
warning Clippy and release pass. The legacy status UDP regression now uses an
explicit nine-second fixture and refreshes the remaining source before source
departure, distinguishing retirement from natural expiry under packet loss.
Normal status duration/data is unchanged.

Seven normal OIDC/PostgreSQL native cases pass: controls/casting and unmodified
wolf fights at actual 1920x1200, 3440x1440 fullscreen and 1280x720, plus a 35-second
passive contact check. Every full fight has one authoritative entry/exit, zero
returns, a typed ability fatal hit, one durable XP commit and one training offer.
Passive contact has one entry, zero exits, zero returns and no outgoing attacks.
Combat/peace glyphs render; combat-event gaps and GPU diagnostics are zero.
Captures were inspected at all three sizes. Device: Linux AMD Radeon RX 7900 XTX /
RADV Vulkan / Mesa 26.2.6, connected display. The reported user interruption did
not invalidate the assertions; no native rerun was needed.

Exact source, four normal executables, art and public proof:
`build/creature-credit-client-qualified-v1-20261102`. Earlier checkpoints remain
preserved. Competing-player routing and PostgreSQL restart/replay are covered
separately above; the native cases use one player. No native Windows, tag-color
UI, party/shared eligibility, loot consumption, general per-corpse loot or
MMO-capacity claim. Combat permission consumers remain ungated. Follow with
bounded encounter threat/reset before expanding NPC population.

## Passive population receipt prerequisite — 13 November 2026

`population_durable_qualification` and `tools/qualify_population_durability.py`
exercise a real exported five-actor World with one synthetic player and owned
PostgreSQL. Ten distinct creature lives across fresh-ID respawns yield matching
World XP/quest facts and ten receipts on each durable path. A ten-kill quest
variant without introduction/turn-in is explicitly fixture content. Total XP is
250 and count is ten; reverse/forward replay grants nothing. A held SQL row lock
blocks acknowledgement while fixed simulation continues. Fresh Store connections
and a PostgreSQL process restart retain the result. Evidence is
`build/population-durable-v2/verification.json`.

The recipient remains the development last-hit fixture; one player cannot
qualify contested ownership. Population CLI reward flags remain refused. Do not
replace the adopted first-tag policy with this receipt evidence. Per-creature
encounters, eligibility, departure/reset and delayed old-life damage still need
to be connected before normal population rewards are enabled. No OIDC, native
client, quest acceptance interaction, turn-in or loot claim is established here.
