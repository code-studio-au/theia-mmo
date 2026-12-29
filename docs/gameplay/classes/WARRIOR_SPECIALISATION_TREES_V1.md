# Warrior specialisation trees — proposed v1

30 December 2026. Creator-approved direction: choose a specialisation at level 10, then present a single tree containing its existing five active unlocks and branching passive talents. The Warrior is the prototype; extension to other classes requires creator direction. The creator reviewed the proposed version-one tree and requested player-facing descriptions and modest trade-offs on stronger talents. Effects remain proposals for numerical balancing and implementation.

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
| 35 | — | Steady Footing — Settling Guard lasts longer but has a modestly longer cooldown. | Shieldmate — Covering Stand protects its selected ally more effectively within its existing limits. |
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
| 35 | — | Devastating Hammerfall — Hammerfall deals more damage but costs more Momentum. | Sweeping Reach — Broad Sweep has a wider frontal arc without raising its target cap. |
| 40 | Expose the Seam | — | — |
| 55 | — | Finisher's Discipline — Hammerfall costs less Momentum. | Arc Preparation — Broad Sweep recovers faster, subject to the existing swing/cooldown rules. |
| 60 | Crushing Arc | — | — |
| 70 | — | Seam Reader — Expose the Seam's existing armour vulnerability lasts longer but the ability takes modestly longer to recover; its strength does not stack. | Cleaving Rhythm — Crushing Arc costs less Momentum. |
| 80 | Earthsplitter | — | — |

## Skirmisher — fast melee damage

Invest in sustained offensive tempo or mobile, resource-efficient attacks.

| Level | Active training milestone | Sustained tempo talent | Mobile efficiency talent |
| ---: | --- | --- | --- |
| 10 | Twin Cut | — | — |
| 20 | — | Paired Blades — Twin Cut generates more Momentum on successful hits, bounded per action. | Fleet Steps — Press Forward lasts longer without changing facing or attack eligibility. |
| 25 | Running Edge | — | — |
| 35 | — | Quickened Cut — Twin Cut gains damage on landed attacks but generates slightly less Momentum per successful action. | Low Effort — Running Edge costs less Momentum. |
| 40 | Crosscut | — | — |
| 55 | — | Crosscut Precision — Crosscut deals more damage following its eligible landed-strike condition. | Follow-through — Crosscut recovers faster, retaining its landed-strike condition. |
| 60 | Measured Flurry | — | — |
| 70 | — | Sustained Flurry — Measured Flurry lasts longer but has a modestly longer cooldown, without changing its authoritative cadence constraints. | Free Footwork — Press Forward recovers faster; no immunity, dodge or forced movement is added. |
| 80 | Steel Tempest | — | — |

## Player-facing talent tooltips and tuning placeholders

Each talent is a passive, one-rank, mutually exclusive choice at its displayed level within the chosen specialisation. Show its affected existing ability, required level, selected/available/locked state, benefit and any drawback. Show resolved actual values from the current learned ability rank; unresolved placeholders are design fields, not literal UI text. Numerical values are open. Percent bonuses here refer to the existing effect unless explicitly specified as a percentage point; final coefficient semantics require review. No drawback is required for every talent; powerful modifications may have a modest cost increase, cooldown or resource-generation trade-off. A stronger talent must remain useful in its intended situation. Test combined choices, not only isolated modifiers; enforce positive costs, bounded cooldowns and generation, sensible uptime and damage-per-resource. No additional active ability is created.

| Specialisation | Level | Talent | Benefit (draft tooltip) | Drawback / limitation |
| --- | ---: | --- | --- | --- |
| Bastion | 20 | Braced Footing | Settling Guard reduces incoming eligible physical damage by an additional `{mitigation_pct}`%. | None |
| Bastion | 20 | Holding Threat | Shield Drive generates `{threat_bonus_pct}`% more threat on its target. | None |
| Bastion | 35 | Steady Footing | Settling Guard lasts `{duration_bonus_s}` seconds longer. | Cooldown increases by `{cooldown_increase_s}` seconds. |
| Bastion | 35 | Shieldmate | Covering Stand protects your selected ally for `{protection_bonus_pct}`% more of its existing mitigation effect. | None |
| Bastion | 55 | Deep Rampart | Rampart costs `{momentum_reduction}` less Momentum. | None |
| Bastion | 55 | Rallying Steel | Rally of Steel lasts `{duration_bonus_s}` seconds longer. | None |
| Bastion | 70 | Hardened Line | Last Stand's cooldown is reduced by `{cooldown_reduction_s}` seconds. | None |
| Bastion | 70 | Shared Resolve | Hold the Line grants `{protection_bonus_pct}`% more of its existing group protection effect. | None |
| Breaker | 20 | Keen Edge | Slash generates `{momentum_bonus}` more Momentum when your attack lands. | None |
| Breaker | 20 | Wide Stroke | Broad Sweep deals `{secondary_damage_bonus_pct}`% more damage to secondary targets. | None; existing target cap remains. |
| Breaker | 35 | Devastating Hammerfall | Hammerfall deals `{damage_bonus_pct}`% more damage. | Costs `{momentum_increase}` additional Momentum. |
| Breaker | 35 | Sweeping Reach | Broad Sweep's frontal attack arc increases by `{arc_bonus_deg}` degrees. | None; existing target cap remains. |
| Breaker | 55 | Finisher's Discipline | Hammerfall costs `{momentum_reduction}` less Momentum. | None |
| Breaker | 55 | Arc Preparation | Broad Sweep's cooldown is reduced by `{cooldown_reduction_s}` seconds. | None |
| Breaker | 70 | Seam Reader | Expose the Seam's armour vulnerability lasts `{duration_bonus_s}` seconds longer. | Cooldown increases by `{cooldown_increase_s}` seconds. |
| Breaker | 70 | Cleaving Rhythm | Crushing Arc costs `{momentum_reduction}` less Momentum. | None |
| Skirmisher | 20 | Paired Blades | Twin Cut generates `{momentum_bonus}` more Momentum on a successful attack. | None; bounded per action. |
| Skirmisher | 20 | Fleet Steps | Press Forward lasts `{duration_bonus_s}` seconds longer. | None |
| Skirmisher | 35 | Quickened Cut | Twin Cut deals `{damage_bonus_pct}`% more damage. | Generates `{momentum_reduction}` less Momentum per successful action. |
| Skirmisher | 35 | Low Effort | Running Edge costs `{momentum_reduction}` less Momentum. | None |
| Skirmisher | 55 | Crosscut Precision | Crosscut deals `{damage_bonus_pct}`% more damage after an eligible landed attack. | None |
| Skirmisher | 55 | Follow-through | Crosscut's cooldown is reduced by `{cooldown_reduction_s}` seconds. | None; landed-strike requirement remains. |
| Skirmisher | 70 | Sustained Flurry | Measured Flurry lasts `{duration_bonus_s}` seconds longer. | Cooldown increases by `{cooldown_increase_s}` seconds. |
| Skirmisher | 70 | Free Footwork | Press Forward's cooldown is reduced by `{cooldown_reduction_s}` seconds. | None |

## Validation and review

A complete Warrior retains 15 active class ability families and selects four passive talents from eight candidates in one path. All candidates modify an available ability at or before their tier; Crosscut uses a recovery modifier rather than inventing a resource cost. Choice rows reconverge with the shared active spine, allowing mixed builds and preventing mandatory passive picks. Show locked/eligible/learned states and preview applicable effects; no unlearned cast. Test exclusivity, level gates, prior active prerequisites, respec and saved character migration, tooltip/rank refresh, resource accounting, mitigation and threat, PvP control, and solo/group balance before adopting numbers or gameplay implementation. No existing catalogue is superseded mechanically until reviewed.

