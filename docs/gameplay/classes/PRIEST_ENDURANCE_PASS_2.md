# Priest active kit and endurance calibration — pass 2 (30 December 2026)

Extends PRIEST_PARTY_PASS_1.md on the class-progression design branch.
All 25 active families from PRIEST_V1.md have provisional effect implementations
and isolated effect checks; all three path rotations and the 24 optional passive
choices have numerical candidates, with two choices at each of four gated tiers.
No new active families or rank gates. Candidate values live in priest_sim.py;
no engine, live combat, or final balance approval. Direct heal and ward mechanics
retain effective-heal threat and combined 20% raw damage floor. Examples of
provisional details: 5% direct heal crit chance at 1.5x; 1% of maximum Mana
per combat second, 4% during explicit recovery; wards use rank-gate reference HP;
one removable affliction, capped AoE, bounded channel and own mark effects.
Healing positions use fixed party formation and assume eligible targets and LOS;
Hallowed Refuge uses a provisional radius of 15m and capped three-person group.
Still Mind resists one eligible explicit interruption of the next cast.

## Continuous encounter test
Run from tools/balance:

    python -m unittest mage_encounter priest_sim threat_sim priest_endurance -q
    python priest_endurance.py

18 focused tests passed, including isolated application of all 25 active families,
rank/role/resource rejection, healing and ward accounting and deterministic
continuous encounter replay.

Each of 360 endurance scenarios comprises up to five waves (3 or 5 enemies
each); levels 10,20,40,60,80, three Mage paths, three Priest paths, mixed
reference stats, fixed seed, 1x or 1.5x enemy HP and incoming damage, zero or
10s recovery. Enemy threat identities are new each wave; Mana, health,
Momentum, ability cooldowns, surviving wards and timed effects retain state.
Between waves there is no new casting or passive health regeneration;
existing Priest periodic healing/affliction effects tick and the candidate
out-of-combat Mana regeneration applies. No free reset or refill.
Penitent attempts offense and emergency healing; Mender/Sanctuary prioritize
healing. The Mage/Bastion fixture's simplified tank rotation remains.

| Priest path | Normal, 0s | Normal, 10s | 1.5x, 0s | 1.5x, 10s |
| --- | ---: | ---: | ---: | ---: |
| Mender | 26/30 | 30/30 | 15/30 | 15/30 |
| Sanctuary | 25/30 | 30/30 | 15/30 | 15/30 |
| Penitent | 12/30 | 28/30 | 2/30 | 15/30 |

At normal scale with zero recovery, median final Mage Mana was 2.70%, 2.77%
and 2.36% respectively. Median Priest Mana was 46.57%, 30.32% and 2.01%.
At normal scale with 10s recovery, median final Priest Mana was 82.2%, 78.9%,
and 8.6%. These medians include failures as well as successful clears.
Three successive five-enemy waves at level 80 across all 16 talent builds per
path: Mender 16/16, Sanctuary 16/16, Penitent 0/16. Penitent is a DPS/support
path; it is not required to match a dedicated healer's endurance.

## Decision and limitations

Creator observation: sustained pressure is acceptable to assess before
health/Mana potions, food buffs or similar consumables have been introduced.
Retain present resource costs as provisional **consumable-free baseline**;
do not increase regeneration or reduce costs solely on these results.
Next: separately validate consumable item rules and budget, test with/without
consumables, expand solo/Penitent and full Bastion integration, healer-specific
targeting and range/LOS, larger parties, diverse seeds, target-level and
allocation sweeps, damage/crit policy, PvP and actual server authority.
No live tuning or deployment.
