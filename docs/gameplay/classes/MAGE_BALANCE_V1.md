# Mage numerical balance prototype — proposed v1

30 December 2026. Uses [Mage catalogue](MAGE_V1.md), [specialisation trees](MAGE_SPECIALISATION_TREES_V1.md), [progression curves](../PROGRESSION_CURVES_V1.md), [equipment](../EQUIPMENT_ITEMISATION_V1.md), [stats](../CHARACTER_STATS_AND_MODIFIERS_V1.md), [damage](../UNIFIED_DAMAGE_MODEL_V1.md) and [threat](../THREAT_GENERATION_V1.md). All 25 active family names and rank gates preserved; 24 passive numerical candidates below. No final values, runtime or full balance validation. Confirm exact damage-type identifiers against canonical magic taxonomy before implementation. Form/Mind and Energy design tags not assumed separate runtime resistance IDs. Perfect Equation's effect and preparation are explicitly new proposed details, not creator-approved.

## Common casting and Mana reference
Mana only; pattern and preparation are bounded timed markers, not extra resource pools. Reference max M=100+12(L−1), with actual derived Mana from intrinsic/class Intellect, elective and gear contributions calibrated to M, not M plus all gains. Proposed in-combat regeneration 1% of max Mana per second under standard Spirit, out-of-combat 4%; fit Spirit-dependent coefficient and caps later (avoid unlimited sustain). Cost is fixed by learned rank at indicated gate, round half-up from rank-gate M times cost fraction, not a growing per-level cost of untrained rank. Free channel Quiet Study ticks only if completed/eligible; damage interrupts remaining ticks, no retroactive gains. Spend once at authoritative cast start, reject too low Mana/range/eligibility, no free refunds on failed casts (align existing resource rules). Cast times and shared candidate 1.5s GCD independent; GCD starts at cast start, cannot start next while casting/channeling. Interrupt eligible casts, movement cancels ordinary cast unless explicitly allowed; no auto-facing or dodge. Instant spells obey GCD. Cooldown starts on committed cast, validate existing runtime. Provisional cast pushback policy: no extra generic pushback in first fixture, explicit interrupts, movement cancellation; test before implementation.
Reference raw target DPS D*=effective reference DPS/0.8. Each damage component budget weight w in seconds; base rank damage round(.60×D* at rank gate×w) and spell power coefficient .50w. Reference effective spell power candidate .80×D* (derive from Intellect and gear later), so damage at rank gate is approximately D*×w raw before modifiers. These are independent, no blanket level multiplier. Spell power already includes its generic/typed derivation only once. DoT rank base/coefficient shown as total full-duration budget, divide across scheduled ticks; do not allocate full base to every tick. Secondary target caps and modifiers explicit. Positive floor for ordinary landed damage, finite barriers, eventual threat from actual loss. Baseline spell critical candidate 1.5× direct only; periodic crit eligibility open, first fixture no crit, not Classic claim.

## Active candidate table
Each slash-separated base and Mana list aligns with gate list. Range is cast range, radius separately; self spells omit range in UI. All values provisional.

| Ability | Rank gates | Base total raw damage | Spell coefficient | Mana cost | Cast/channel | Cooldown | Range | Effect |
|---|---|---|---|---|---|---|---|---|
| Arc Spark | 1, 12, 28, 48, 68 | 10 / 22 / 40 / 62 / 84 | 0.75 | 6 / 14 / 25 / 40 / 54 | 1.5s | 0s | 25m | Energy; direct |
| Kindle | 2, 14, 30, 50, 70 | 26 / 57 / 101 / 155 / 207 | 1.8 | 13 / 31 / 54 / 83 / 111 | 0s | 0s | 25m | Fire periodic; 5 ticks every 2s, 10s; unique own effect |
| Rime Thread | 3, 16, 32, 52, 72 | 6 / 14 / 24 / 36 / 47 | 0.4 | 7 / 17 / 28 / 43 / 57 | 0s | 6s | 25m | Frost; slow 25/27/29/31/33%, 4s |
| Pattern Shield | 4, 18, 34, 54, 74 | — | — | 18 / 40 / 64 / 96 / 127 | 0s | 24s | Self | Self absorb 12/13/14/15/16% reference HP at rank gate; 8s |
| Disrupt Pattern | 6 | — | — | 5 | 0s | 15s | 20m | Eligible interrupt; 3s lockout |
| Conflux Bolt | 8, 24, 40, 60, 78 | 31 / 64 / 98 / 139 / 174 | 1.375 | 24 / 49 / 74 / 105 / 133 | 2.5s | 0s | 25m | Energy; direct |
| Unbind | 12 | — | — | 14 | 0s | 20s | 25m | Remove one eligible enemy ward |
| Prism Burst | 16, 32, 52, 72 | 25 / 43 / 65 / 85 | 0.725 | 42 / 71 / 107 / 143 | 1.5s | 10s | 20m | Energy; target point radius 5m, up to 3 targets; additional targets 70% |
| Quiet Study | 20 | — | — | 0 | 4s | 60s | Self | Self channel: 4 ticks, 5% max Mana per tick at 1s; interrupted by damage; no banked ticks |
| Folded Ward | 30, 48, 68 | — | — | 54 / 80 / 108 | 0s | 30s | 20m | One ally; 8/10/12% eligible reduction for 6s; no immunity |
| Cinder Lance | 10, 26, 46, 66 | 30 / 59 / 94 / 129 | 1.175 | 25 / 48 / 77 / 106 | 2s | 6s | 25m | Fire; direct; no automatic Kindle |
| Heatwake | 25, 45, 65 | 77 / 126 / 173 | 1.6 | 66 / 107 / 148 | 1.5s | 12s | 20m | Fire area; 4 ticks every 2s, 8s; radius 5m, max3; secondary 70% |
| Burning Lattice | 40, 60, 76 | 25 / 35 / 43 | 0.35 | 57 / 81 / 100 | 0s | 10s | 25m | Fire; consume own Kindle; add 85% remaining attacker-side burn potential, no repeated source scaling |
| Furnace Pulse | 60, 76 | 111 / 136 | 1.1 | 162 / 200 | 1.5s | 18s | Self | Fire; radius 6m, max4; secondary 70% |
| Crown of Embers | 80 | 271 | 2.1 | 252 | 2.5s | 45s | 25m | Fire; requires two successful Cinder Lance casts in previous 20s; consumes preparation |
| Rime Lance | 10, 26, 46, 66 | 23 / 44 / 70 / 96 | 0.875 | 21 / 40 / 64 / 88 | 1.5s | 5s | 25m | Frost; +20% vs eligible already-slowed target |
| Shiver Field | 25, 45, 65 | — | — | 47 / 75 / 104 | 1s | 18s | 20m | Radius 5m, max3; 35/37/39% slow 6s |
| Frost Lattice | 40, 60, 76 | 50 / 71 / 86 | 0.7 | 74 / 105 / 130 | 1s | 15s | 25m | Frost; eligible root 2/2.5/3s, breaks on subsequent damage |
| Glacial Ward | 60, 76 | — | — | 145 / 180 | 0s | 45s | Self | Self absorb 22/25% rank-gate reference HP; 8s; replaces weaker own Pattern Shield |
| Winter Pattern | 80 | 206 | 1.6 | 241 | 2s | 45s | 20m | Frost; radius 6m, max4, secondary 70%; 40% slow 5s |
| Fracture Script | 10, 26, 46, 66 | 23 / 45 / 72 / 98 | 0.9 | 21 / 40 / 64 / 88 | 1.5s | 5s | 25m | Form/Mind; direct; successful cast establishes own pattern 8s (no automatic interrupt) |
| Mirrored Thread | 25, 45, 65 | — | — | 47 / 75 / 104 | 1s | 25s | 20m | Eligible single distraction 3/3.5/4s; breaks on next damage; no player forced targeting |
| Resonant Bolt | 40, 60, 76 | 71 / 101 / 123 | 1 | 74 / 105 / 130 | 2s | 8s | 25m | Form/Mind; +25% if own pattern active; consumes pattern on successful hit |
| Pattern Cascade | 60, 76 | 101 / 123 | 1 | 154 / 190 | 2s | 15s | 25m | Form/Mind; 3 distinct targets within 6m of preceding target; secondary 65% |
| Perfect Equation | 80 | 284 | 2.2 | 252 | 2.5s | 45s | 25m | PROPOSED Form/Energy capstone: requires own active pattern plus successful Resonant Bolt within 15s; consume preparation; player review needed |

Absorb pools fixed from rank reference HP in this initial draft (no spell-power coefficient until tuned); apply combined mitigation floor to actual pool consumption, don't grant free Mana or full immunity. Kindle snapshots attacker-side values; target resistance each tick. Burning Lattice consumes own active Kindle instance exactly once; calculate remaining scheduled attacker-side tick total without rerunning its outgoing damage modifiers; add independently budgeted Lattice base/SP component, apply eligible defender mitigation once, no further ticks after consumption. No shared global burn with another Mage, no refresh tick duplication. Heatwake/Winter etc validate caps per application and eligibility at every tick. Crown/Equation markers need explicit expiration, death/respec cleanup, no duplicate consumption, no additional resource bar. No automatic hit plus DoT introduced for Cinder Lance since catalogue specifies a bolt only. Pattern setup/release details, CC break conditions and typed damage mapping pending review.

## Passive numerical candidates
Apply unique effect once, percentages relative unless specified. Cost adjustments are percentages of learned rank base cost, round once, positive for paid actions; no flat cost making early ranks free. Two choices mutually exclusive at each gate (20,35,55,70).

| Path | Gate | Talent | Provisional benefit/drawback |
|---|---:|---|---|
| Emberwright | 20 | Hot Lance | +15% Cinder Lance damage; +10% Mana cost |
| Emberwright | 20 | Lasting Kindle | +2s Kindle duration (one additional tick; same tick budget) |
| Emberwright | 35 | Flaring Wake | +15% Heatwake tick damage |
| Emberwright | 35 | Efficient Spark | −15% Arc Spark Mana cost |
| Emberwright | 55 | Lattice Compression | +15% independent Burning Lattice component; +3s cooldown; inherited burn component not re-multiplied |
| Emberwright | 55 | Smouldering Pattern | +15% Kindle tick damage |
| Emberwright | 70 | Furnace Heart | +15% Furnace Pulse damage; +3s cooldown |
| Emberwright | 70 | Wide Heatwake | +1m radius, cap unchanged |
| Frostbinder | 20 | Cold Precision | +15% Rime Lance damage against slowed targets (on declared conditional portion, tune total) |
| Frostbinder | 20 | Thick Pattern | +15% Pattern Shield pool |
| Frostbinder | 35 | Measured Rime | −15% Rime Thread Mana cost |
| Frostbinder | 35 | Lasting Shiver | +2s duration, +3s cooldown |
| Frostbinder | 55 | Fracturing Frost | +15% Frost Lattice damage |
| Frostbinder | 55 | Precise Lattice | −3s Frost Lattice cooldown |
| Frostbinder | 70 | Glacial Resolve | +20% Glacial Ward pool, +5s cooldown |
| Frostbinder | 70 | Lingering Rime | +2s Rime Thread slow |
| Arcanist | 20 | Sharp Fracture | +15% Fracture Script damage |
| Arcanist | 20 | Quiet Disruption | −3s Disrupt Pattern cooldown |
| Arcanist | 35 | Measured Conflux | −15% Conflux Bolt Mana cost |
| Arcanist | 35 | Extended Mirror | +1s distraction, +4s cooldown |
| Arcanist | 55 | Resonant Precision | +20% of existing Resonant Bolt pattern bonus (25%→30%, not +20pp) |
| Arcanist | 55 | Unbinder's Craft | −4s Unbind cooldown |
| Arcanist | 70 | Lattice Cascade | +15% secondary damage, +3s cooldown |
| Arcanist | 70 | Refined Fracture | −1s Fracture Script cooldown |

## Validation plan
Build a common standalone simulator adapter for ranged/cast/Mana classes, using Warrior target curves and seven elective distributions. Simulate at every level/rank gate, all 3 paths, max-level talent combinations, trained rank delay, multiple enemies (scaled pack and full-pressure), start at range and enemy closes, rooted/slowed target eligibility, moving/cancelling/interrupting casts, caster opponent, sustained consecutive fights with recovery and depletion. Check damage, Mana reserve/costs, regeneration in/out combat, OOM recovery, time-to-kill, incoming damage, barrier floor and cap, DoT tick timing/snapshot/consumption and target death cleanup, threats from direct/periodic and actual healing/ward effects (only defined flat threat). Avoid immunity via infinite rooting or barrier regen; check control limits in PvP. Separate ranged group threat and positioning from purely scripted reference. All numeric values are proposed, no simulation run as part of this document. Mage prototype review before applying caster assumptions to other classes.
