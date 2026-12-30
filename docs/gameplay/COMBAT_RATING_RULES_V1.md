# Theia combat rating rules — candidate numerical pass v1

30 December 2026. P3-06 and P6-04. Creator requested all four passes:
level-aware diminishing returns, temporary immunity, typed outgoing modifiers
and penetration, and extreme elective allocation regression. This is a
versioned **offline design and Python fixture**, not a final PvP/PvE tuning
approval, Rust gameplay authority or deployment. See [unified damage model](UNIFIED_DAMAGE_MODEL_V1.md)
and [school inventory](TYPED_DAMAGE_RESISTANCE_AUDIT_V1.md). Existing simulator
modes remain qualified references; opt into rating_rules to use these rules.

## 1. Armour and resistance

Let R be a nonnegative defender rating in the damage component's single
school, and L the defender level (1–80). Physical uses armour and the other
ten schools use their own resistance. Initial level scales are K_armour =
40 + 8L and K_school = 20 + 2L. These are candidate values grounded in the
existing equipment proxy scales, not imported game formula constants. With
x = R/K, the new fraction is:

- x <= 1.5: x/(1+x), the standard hyperbolic rating conversion.
- x > 1.5: 0.60 + 0.20 × (1 − exp(−0.8 × (x − 1.5))).

At the knee both sides give 60%, and both slopes equal 0.16 per normalized
rating unit. The marginal benefit decreases monotonically; finite positive
rating approaches 80% without an arbitrary discontinuity. The original
fraction-based fixture retains its 75% armour and 25% school caps; the new
rating profile replaces those provisional caps, rather than stacking with
them. In both new rating directions the **combined ordinary prevention
ceiling remains 80%**, including guard, block and ward. Actual live rating
budgets and coefficients remain to be tuned against enemy and PvP profiles.

| Rating / level scale (R/K) | Ordinary rating reduction |
| ---: | ---: |
| 0 | 0% |
| 0.25 | 20.000% |
| 0.5 | 33.333% |
| 1 | 50.000% |
| 1.5 | 60.000% |
| 2 | 66.594% |
| 3 | 73.976% |
| 4 | 77.293% |
| 5 | 78.784% |
| 10 | 79.978% |

Scale examples: level 20 K=200 armour / 60 resistance; level 80 K=680 armour /
180 resistance. A level-80 60% rating requires 1,020 armour or 270 of a
specific resistance; a character never receives a second generic magic
reduction for the same component. The candidate uses defender level; actual
attacker/defender level difference and boss rules remain a later calibration.

Expose the Seam reduces the physical rating, not raw damage. Penetration
applies after rating exposure: remaining rating = max(0, rating ×
(1 − exposure) × (1 − percent penetration) − flat penetration). Percent
penetration candidate cap 60%; nonnegative flat penetration may reduce
rating to zero but cannot make it negative. Applied only to the component's
school, never against a second mitigation stat. Vulnerability is a distinct
modifier, not negative rating.

Apply the rating reduction, then allowed independent guards; block is
eligible for physical direct damage only in the isolated reference (actual
shield/facing/category eligibility must come from runtime). Consume finite
barriers in authored priority order with stable source-ID tie-break. Block
and barrier consumption share the remaining ordinary mitigation room above
20% of original post-source-modifier damage. Mixed events partition the
budget, use a component-specific floor, and consume shared block/barrier and
remaining health only once. Overkill does not inflate damage dealt/threat.
Group adapter keeps its existing strongest eligible group-ward selection
and actual personal-ward/companion protections, with the same original floor.
No automatic refills or duplicate debit. Fixed precision and integer
rounding remain runtime design gates.

## 2. Explicit temporary invulnerability

A designated immunity is not a rating or ward, and is the only ordinary
landed positive-damage exception to the floor (avoidance/misses are distinct).
Candidate defaults: three- or five-second authored windows, five-second
absolute maximum, 90-second shared actor cooldown from activation (maximum
long-run uptime 5/90 = 5.56%). Four ticks per second are the simulator clock;
production 30 Hz uses explicit authoritative timing. Scope can cover all or
specific damage schools. Start inclusive; expiry exclusive. An overlapping
or early reactivation request is rejected and cannot refresh/extend the
window. A shared cooldown cannot be bypassed with another source, reset,
gear change or group rotation on the same actor. The fixture uses one
per-actor state throughout each encounter/expedition and no resets on waves.

An immune component reports immune damage, zero health loss, no ordinary
rating/ward/block debit, and no damage-derived threat or resource credit.
A partial-school immunity leaves other components ordinary. Existing DoT
ticks keep their original schedule; immune ticks skip and are not banked or
replayed. Applying new non-damage debuffs/control, offensive actions during
immunity, dispel, flags for already-applied non-damage statuses, PvP rules
and actual ability cooldowns still require authored policy. No current
Paladin/Guardian ability is silently converted to invulnerability: group
tests use explicit synthetic activation requests, not imported ability
definitions. Persistence/reconnect/reset authority remains a runtime gate.

## 3. Offensive school modifiers

Elemental is a selector for Fire, Frost, Lightning and Nature, not another
damage school. Poison/Venom is separate; Arcane, Radiant, Necrotic, Psychic
and Shadow are independently selectable. An additive outgoing bucket
collects applicable general and school/tag bonuses with stable source IDs:
one source matching multiple tags applies once, identical source replay
deduplicates, conflicting definitions reject. Tag lists in this fixture
are OR selectors; more specific conjunction conditions will require an
explicit authored predicate. Independent sources add. Provisional bucket
bounds −80% to +100%; they are not final gear/talent caps.

Example: 100 Fire damage, +10% fire/elemental talent (one source, even
though two tags match) and +20% independently authored fire gear yields
130 before defence, not 143 or 145.2. A +10% elemental modifier affects
lightning, not poison. Periodic source modifiers can be snapshotted once
from rank/stat inputs; defender rating and immunity are rechecked per
scheduled tick. An already source-resolved component rejects source
modifiers again. A school-specific penetration path only changes the
matching rating. Group profile supports school-wide additive selectors;
delivery/companion-specific and dynamic-source snapshot tests are isolated
arithmetic fixtures, not fully wired into the reduced group adapters.

Flat Elemental Power / Venom Power / school power may be independent bonus
stats or part of a derived effective power. The rank_budget fixture
requires explicit, non-overlapping source provenance for every authored
coefficient, rejecting a derived effective total plus its contributing
stats. Existing AP/SP action scaling remains the baseline; don't treat
typed Power as a second generic AP/SP multiplier. Per-ability flat typed
coefficients remain to author before runtime use. The new group rating
mode narrows Warlock Fractured Seal's previous broad owner damage proxy
to Arcane attacks only (one 12% bonus); its final party-wide vulnerability
implementation is still a separate authority/modifier task. Old mode
retains historical behavior for comparison.

Character-screen candidate derived fields: display rating and effective
reduction for each school, school-specific penetration (flat/percent),
and relevant outgoing school/elemental/venom power and percentage bonuses.
Keep target-dependent penetration previews conditional, separate from
character-wide reduction. Report immune, rating prevented, guard/block/
absorb, actual health loss and overkill distinctly. No new UI implemented.

## 4. Extreme elective build validation

Existing target curves include the automatic class foundation; the new
test ledger checks the documented four automatic and two elective points
per level and does not re-add automatic gains to those anchors. Fixed
standard gear is generated once per level/path; all elective alternatives
use identical item budgets, armour/resistance and weapon stats, changing
only spent/banked character points: all-in Strength, Agility, Stamina,
Intellect, Spirit, unspent, balanced and role-recommended. The candidate
conversions remain those of equipment_sim: health delta from Stamina;
physical AP from Strength/Agility; spell power/Mana from Intellect;
recovery from Spirit. Stamina raises health, not armour or resistance.
Role-recommended = guard for tank, sustain for healer, offensive for DPS.

The stat sweep covers all 30 paths at every level 1–80, including pre-unlock
foundation projections; group simulations use actual class adapters at
levels 10/20/40/60/80 (pre-level-10 specializations cannot be selected in
runtime). Each focal character is placed in an appropriate fixed five-player
role with identical companions/gear, action scaling and the existing opt-in
outcome rolls where supported. Standard level-80 runs use two seeds;
the harder +25% enemy profile uses one. Supplies are full. This measures
group viability and individual DPS, healing, min HP and threat; it is not
evidence of unaided solo progression, actual PvP, all race/gear/talent
combinations or an MMO runtime implementation. Review outlier allocations
and independent solo encounters before numerical lock.

Commands (repository root):
- cd tools/balance && python -m unittest discover -p '*calibration.py'
- python typed_group_calibration.py --workers 4
- python extreme_build_calibration.py --workers 4

## Regression evidence

Executed results (30 December 2026):

- 126 balance unit/integration tests passed, including 11 new rating-rule
  tests; 198 prior typed-group encounters (66 roster cases) retain 66/66
  uniform-fraction baseline equivalence.
- 19,200 fixed-gear stat rows (30 specs × 80 levels × eight allocation
  alternatives); point conservation, item invariance, positive health/Mana
  and nonnegative spell scaling passed. No zero bonus spell-power row.
- 1,680 five-player encounter/role/build cases: 1,677 cleared. All 1,440
  standard cases cleared without deaths. 237/240 harder level-80 cases
  cleared; 139 total deaths, 106 tank deaths. Every ordinary prevention
  assertion passed and all outgoing types remained classified.
- Three hard failures were the level-80 Lightwarden focal healer at
  all-in Strength, all-in Agility and unspent, seed 0 (each wiped).
  Follow-up replay: each healed 5,212.08 total and reached 0.05% minimum
  Mana; Intellect-only healed 10,953.97 and cleared with zero deaths;
  balanced healed 8,650.74 and also cleared with zero deaths. Stamina,
  Spirit and recommended allocations cleared but had deaths. These are
  meaningful difficult-content consequences, not evidence normal solo
  content is blocked; retain these cases as balance liabilities to
  recheck with additional seeds/solo progression rather than weaken the
  stress scenario or equalise all builds.
- Level-80 seed-0 Bastion: Strength-only 99.76 DPS / minimum health 39.58%;
  Stamina-only 83.42 DPS / minimum health 55.97%. Breaker: Strength-only
  90.44 DPS / minimum health 76.77%; Stamina-only 75.86 DPS / 78.98%.
  Emberwright: Intellect-only 98.56 DPS versus unspent 56.79 DPS.
- Focal DPS-to-balanced ratio extrema for standard DPS paths: 0.485×
  (Penitent L60 Intellect) and 1.458× (Penitent L80 Intellect). L60
  follow-up showed increased support healing (2,805.37 vs balanced 824.05),
  mana/rotation and encounter-time effects; this is not a controlled
  coefficient comparison. Flag hybrid rotation and endurance tuning
  before quantitative offensive envelopes are approved.

The group and stat matrices are executed preliminary regression evidence,
not a claim every allocation is appropriate for progression, endgame or
PvP. Remaining gates include true solo enemy/quest progression across
all classes/level/rank/talent/race variants, further role balance and
PvP/monster damage profiles, final rating budgets and per-ability flat
typed-power coefficients, status/immune ability authoring and runtime
authority/rounding/transport/UI. Nothing has been deployed.

Solo follow-up: see [Solo progression and elective attribute regression](SOLO_PROGRESSION_EXTREME_BUILDS_V1.md)
for the executed 20,160 single-pull PvE fixture runs across all 30 paths,
including unspent points, extreme allocations, healer solo-policy fixes
and the remaining risk watchlist. Sustained progression and live quest
validation remain separate gates; PvP is deferred.

PvE candidate level-difference follow-up: see
[Solo PvE balance priorities V2](SOLO_PVE_BALANCE_PRIORITIES_V2.md)
for the bounded hit/critical chance adjustment, direct/periodic
separation and paired level-outcome regression. It does not supersede
the ordinary mitigation caps or establish boss/PvP outcomes.
