# Dungeon and exploratory raid encounter calibration — 30 December 2026

Design/simulator only, not server authority, live raid sizes, boss content or
final balance approval. The existing runtime party cap is five
(crates/core/src/party.rs). Five is the dungeon fixture; 10/20 are exploratory
multi-party tests, 40 is a single optional stress fixture. No party cap changed.
The creator approved tank-swapping for raid profiles and a single-tank
alternative for dungeons. Clear success and casualty-free clear are separate:
good preparation, coordination and placement should improve odds without
guaranteeing survival; some losses and bounded luck are acceptable.

## Fixture
From tools/balance:

    python -m unittest raid_encounter mage_encounter priest_sim threat_sim priest_endurance consumable_calibration -q
    python raid_encounter.py
    python raid_encounter.py --placement

26 focused tests passed, including original three-player tests, independent
healer threat identities, subgroup-limited healing, roster construction,
deterministic replay and variation under a different seed. No changes to final
class numbers or consumable budgets. One tank / one Priest / three Mages in a
five-person group. First two subgroups have a tank in larger cases; one healer
per group, remaining members mixed Mage pathways. Two tanks total in multi-group
profiles, not an approved universal raid composition. Health/Mana/consumables,
threat, cooldowns and death are independent per member. Healing may target
other raid members; group pulses limited to healer subgroup and maximum 3
eligible allies. In the fixture, strongest eligible ward owner resolves
overlapping protection; no multiplying absorb pools across Priests. Fixed
formations assume eligible friendly range and LOS, not actual navigation.

Boss and add HP/pressure are fixed to the planned roster and reference curves;
do not scale downward when players die. Three phases at 70% and 35% boss HP,
with spawned adds and escalating pressure. Adds have independent threat; boss
and adds telegraph interruptible casts, and periodic unavoidable raid damage
requires healing. Damage causes real HP loss; defeated players leave threat
tables and cannot return. Hard pressure is 1.25x health and incoming damage.
Enrage pressure increases after 80% of finite encounter limit.

Legacy fixture deliberately applies accumulating tank vulnerability even to
five-player groups; retained to show why it is the wrong dungeon mechanic.
Role-specific variant replaces that with a periodic heavy strike (every sixth
boss swing) for the single tank; multi-party bosses retain the stacking
vulnerability and coordinated taunt swaps at three stacks with actual
taunt/eligibility rules. No Warrior-wide health or armour increase.

Role-specific variant uses bounded seeded direct outgoing ±5% and incoming ±10%
variation in addition to the Priest critical-heal roll. Every 16s the boss
selects a living target's position and telegraphs a radius-4m hazard for 3s.
Static spread versus clustered formation affects exposure, with reaction
probabilities .85 coordinated / .35 uncoordinated; moving out cancels ordinary
casts without refund. This is a proxy for placement, reaction timing and
movement skill; not live navigation or individual player decision AI.
No forced success or deliberate casualty quota, and no probability claim
from only three seeds per cell.

Uses existing Priest/consumable/threat adapters, but only representative
Warrior and Mage abilities/rotations (not full integrated classes). One
prepared meal and tonic plus finite potions; mid-boss no food/drink recovery.
Buffs and potion costs/cooldowns retain prior candidates. Priest healing
modifier applies once. Several other tank/healer/DPS classes remain unmodeled.

## Results
### Initial legacy matrix
72 scenarios: levels 20/40/80, 5/10/20 players, normal/1.25x, none/full
consumables, coordinated/uncoordinated. Coordinated runs summarized below;
each cell contains 3 levels.

| Size | Normal no/full clear | Normal no/full clean | Hard no/full clear | Hard no/full clean |
| --- | --- | --- | --- | --- |
| 5 | 2/3 → 3/3 | 0/3 → 0/3 | 0/3 → 2/3 | 0/3 → 0/3 |
| 10 | 3/3 → 3/3 | 2/3 → 3/3 | 2/3 → 3/3 | 1/3 → 2/3 |
| 20 | 3/3 → 3/3 | 2/3 → 3/3 | 0/3 → 3/3 | 0/3 → 0/3 |

At level 80 normal prepared, the legacy five cleared in 64.25s but lost its
tank; ten cleared in 92s and twenty in 123s without deaths. Keeping all other
coordinated actions enabled, disabling taunt swaps produced two tank deaths
in each of 10/20/40 tests versus zero with swaps, with boss clears in all
six cases. This measures the effect of the stacking fixture, not a mandate
that all future raid bosses must use tank swapping.

### Role-specific placement/variance matrix
144 level-80 scenarios: 3 sizes × 2 pressures × 2 prep states × 2 coordination
states × 2 placements × 3 seeds. Coordinated, spread outcomes:

| Size | Normal no/full clear | Normal no/full clean | Hard no/full clear | Hard no/full clean |
| --- | --- | --- | --- | --- |
| 5 | 3/3 → 3/3 | 3/3 → 3/3 | 0/3 → 3/3 | 0/3 → 1/3 |
| 10 | 3/3 → 3/3 | 1/3 → 3/3 | 0/3 → 3/3 | 0/3 → 0/3 |
| 20 | 3/3 → 3/3 | 1/3 → 2/3 | 0/3 → 2/3 | 0/3 → 0/3 |

At hard pressure, prepared coordinated **clustered** groups cleared none of
the 9 seeded cases across sizes, versus 8/9 when spread. Normal prepared spread
coordinated clears 9/9, clean 8/9; normal prepared clustered coordinated clears
9/9, clean 5/9. These are preliminary outcomes for deliberately different
hazard exposures, not live difficulty rates. The hard 20-player prepared
spread clear lost players in both successful runs; one run failed.

## Decision / next
Retain these as unapproved numerical candidates and a creator-approved
direction for distinct one-/two-tank encounter mechanics and meaningful
placement/coordination. No global health, Mana or potion adjustment solely on
this basis. Next: enlarge seed count before fixing difficulty tolerances,
introduce additional tank and healer classes and melee DPS, full rotations,
explicit raid targeting/LOS and movement, group-specific debuffs, boss
archetypes and role compositions. Check realism of encounter length, threat,
heal overlap, resource sustain, positional tradeoffs and economy. Keep group
size and raid membership implementation separate until reviewed.
