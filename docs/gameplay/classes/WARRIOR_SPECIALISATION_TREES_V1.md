# Warrior specialisation trees — prototype v1

30 December 2026. Creator-approved direction: choose a specialisation at level 10, then present a single tree containing its existing five active unlocks and branching passive talents. The Warrior is the prototype; do not extend to other classes until reviewed. The tree below is a recommendation, not implemented or numerically balanced.

## Shared progression contract

- The ten shared Warrior abilities and existing rank schedules in [Warrior v1](WARRIOR_V1.md) do not change. The first ability is granted at creation; subsequent abilities and ranks are learned from class trainers when eligible. Trainer costs and respecialisation rules remain open.
- At level 10, choose Bastion, Breaker or Skirmisher. Only the selected pathway's active abilities and talents are usable. The five active milestones retain levels 10, 25, 40, 60 and 80; each successive active requires the preceding active. Talent choice tiers at levels 20, 35, 55 and 70 each present two mutually exclusive one-rank passives, with choices reconverging on the next active milestone. Earlier branch selections never lock the player out of later options or active progression. No points, new active buttons or separate mastery currency.
- Passive selection is proposed to be available in the specialisation tree after eligibility is reached; whether confirmation requires visiting a trainer is still open. Unspent choices must not prevent training later active abilities. Existing proposed level-35/55 talents are incorporated or adapted in these rows rather than granted a second time.
- Ability Book displays learned racial actives/passives, shared class abilities, chosen-path abilities and selected talent modifiers. Learned active families are draggable to the bar; the learned highest rank replaces the prior rank without creating a new slot. Unlearned candidates may be previewed, not cast.
- No tuning values are approved. Modifiers resolve from the learned rank and authoritative stats; use bounded, non-stacking modifiers where appropriate. Avoid multiplicative resource loops, guaranteed critical outcomes and double counting the same modifier.

## Bastion — tank

Personal resilience versus protecting the group.

| Level | Active training milestone | Personal resilience talent | Party protection talent |
| ---: | --- | --- | --- |
| 10 | Shield Drive | — | — |
| 20 | — | Braced Footing — Settling Guard reduces a little more eligible physical damage while braced. | Holding Threat — Shield Drive generates additional threat against its struck enemy. |
| 25 | Covering Stand | — | — |
| 35 | — | Steady Footing — Settling Guard lasts longer. | Shieldmate — Covering Stand protects its selected ally more effectively within its existing limits. |
| 40 | Rampart | — | — |
| 55 | — | Deep Rampart — Rampart costs less Momentum. | Rallying Steel — Rally of Steel lasts longer for affected allies. |
| 60 | Hold the Line | — | — |
| 70 | — | Hardened Line — Last Stand recovers faster, retaining its existing mitigation and stacking restrictions. | Shared Resolve — Hold the Line provides slightly stronger protection within its existing range and target cap. |
| 80 | Unbroken Bastion | — | — |

## Breaker — heavy melee damage

Specialise in breaking one hardened enemy or controlling a concentrated group.

| Level | Active training milestone | Precision impact talent | Sweeping pressure talent |
| ---: | --- | --- | --- |
| 10 | Splintering Blow | — | — |
| 20 | — | Keen Edge — Slash generates additional Momentum on a landed attack. | Wide Stroke — Broad Sweep deals more damage to secondary eligible targets, within its existing frontal arc and target cap. |
| 25 | Hammerfall | — | — |
| 35 | — | Tempered Impact — Splintering Blow gains damage against its primary target. | Controlled Fall — Hammerfall gains damage against secondary eligible targets without expanding its area or target cap. |
| 40 | Expose the Seam | — | — |
| 55 | — | Finisher's Discipline — Hammerfall costs less Momentum. | Arc Preparation — Broad Sweep recovers faster, subject to the existing swing/cooldown rules. |
| 60 | Crushing Arc | — | — |
| 70 | — | Seam Reader — Expose the Seam's existing armour vulnerability lasts longer; its strength does not stack. | Cleaving Rhythm — Crushing Arc costs less Momentum. |
| 80 | Earthsplitter | — | — |

## Skirmisher — fast melee damage

Invest in sustained offensive tempo or mobile, resource-efficient attacks.

| Level | Active training milestone | Sustained tempo talent | Mobile efficiency talent |
| ---: | --- | --- | --- |
| 10 | Twin Cut | — | — |
| 20 | — | Paired Blades — Twin Cut generates more Momentum on successful hits, bounded per action. | Fleet Steps — Press Forward lasts longer without changing facing or attack eligibility. |
| 25 | Running Edge | — | — |
| 35 | — | Quickened Cut — Twin Cut gains damage on landed attacks. | Low Effort — Running Edge costs less Momentum. |
| 40 | Crosscut | — | — |
| 55 | — | Crosscut Precision — Crosscut deals more damage following its eligible landed-strike condition. | Finisher's Discipline — Crosscut costs less Momentum only if its reviewed cost profile includes a spend; otherwise improve recovery instead, never generate free Momentum. |
| 60 | Measured Flurry | — | — |
| 70 | — | Sustained Flurry — Measured Flurry lasts longer without changing its authoritative cadence constraints. | Free Footwork — Press Forward recovers faster; no immunity, dodge or forced movement is added. |
| 80 | Steel Tempest | — | — |

## Validation and review

A complete Warrior retains 15 active class ability families and selects four passive talents from eight candidates in one path. All candidates modify an available ability at or before their tier; the Skirmisher Crosscut cost alternative is explicitly provisional until its profile is known. Choice rows reconverge with the shared active spine, allowing mixed builds and preventing mandatory passive picks. Show locked/eligible/learned states and preview applicable effects; no unlearned cast. Test exclusivity, level gates, prior active prerequisites, respec and saved character migration, tooltip/rank refresh, resource accounting, mitigation and threat, PvP control, and solo/group balance before adopting numbers or gameplay implementation. No existing catalogue is superseded mechanically until reviewed.

