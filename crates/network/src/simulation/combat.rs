//! Optional bounded server combat. No transport, renderer, file I/O or wall clock.
pub mod ability_damage;
pub mod autoattack;
pub mod credit;
pub(crate) mod level;
pub mod membership;
mod outcomes;
pub mod physical;
pub mod player_life;
mod projectiles;
pub mod reset;
mod statuses;
pub mod threat;
pub mod white_melee;
use super::World;
pub use outcomes::Metrics as OutcomeMetrics;
pub use projectiles::Metrics as ProjectileMetrics;
pub use statuses::{MAX_ACTIVE_STATUSES, MAX_TARGET_STATUSES, Status};
use std::{collections::BTreeMap, time::Duration};
use theia_core::{
    abilities::{Ability, Catalog, Effect},
    content::ContentId,
    coordinates::GlobalPosition,
    identity::EntityKey,
    resources::{Pool, Profile, Vitals},
};

pub const MAX_STEP_EVENTS: usize = 64;
pub const MAX_PROJECTILE_STEP_EVENTS: usize = 128;
pub const DEVELOPMENT_HEALTH: u32 = 100;
pub const DEVELOPMENT_RESPAWN_MS: u32 = 5000;
/// Theia authored spawn-group cap (24 hours), not a Classic formula.
pub const MAX_RESPAWN_MS: u32 = 86_400_000;
struct Configuration {
    resources_hash: Option<[u8; 32]>,
    catalog: Catalog,
    digest: [u8; 32],
    resources: Option<Profile>,
    statuses: Option<theia_core::statuses::Catalog>,
}
fn configuration(
    bytes: &[u8],
    health: u32,
    respawn_ms: u32,
    resources: Option<&[u8]>,
    statuses: Option<&[u8]>,
) -> crate::Result<Configuration> {
    if health == 0 || health > 1_000_000 || !(100..=MAX_RESPAWN_MS).contains(&respawn_ms) {
        return Err("Combat health/respawn configuration exceeds bounded prototype".into());
    }
    let catalog = Catalog::from_json(bytes)?;
    let profile = resources.map(Profile::from_json).transpose()?;
    let status_catalog = statuses
        .map(theia_core::statuses::Catalog::from_json)
        .transpose()?;
    if catalog.schema() != 1 && profile.is_none() {
        return Err("Resource-cost catalogs require an explicit stats profile".into());
    }
    if (catalog.schema() >= 3 && status_catalog.is_none())
        || (status_catalog.is_some() && profile.is_none())
    {
        return Err("Status abilities require explicit status and resource profiles".into());
    }
    if catalog.warrior_training() {
        use theia_core::abilities::warrior;
        let mixed = catalog.ability("theia.dev.sword-slash").is_some();
        if !(if mixed {
            catalog.abilities().len() == 11 && catalog.ability("theia.dev.arcane-bolt").is_some()
        } else {
            matches!(catalog.abilities().len(), 3 | 9)
        }) || catalog.ability(warrior::SLASH).is_none()
            || catalog.ability(warrior::CUT).is_none()
            || profile
                .as_ref()
                .is_none_or(|p| p.maximum_mana() != 100 || !p.level_scaling())
            || catalog.abilities().iter().any(|a| {
                if mixed {
                    let expected = match a.id().as_str() {
                        "theia.dev.sword-slash" => Some("theia.dev.training-sword"),
                        "theia.dev.arcane-bolt" => Some("theia.dev.training-wand"),
                        _ => None,
                    };
                    if expected.is_some() {
                        return a.requires_main_hand().map(|item| item.as_str()) != expected;
                    }
                }
                (catalog.abilities().len() >= 9
                    && a.requires_main_hand().map(|item| item.as_str())
                        != warrior::kit(a.id().as_str()))
                    || warrior::skill(a.id().as_str()).is_none_or(|s| s.cost != a.mana_cost())
                    || a.strike_ticks(theia_core::time::TickRate::Hz30).is_some()
                    || a.projectile().is_some()
            })
        {
            return Err("Invalid Warrior training loadout".into());
        }
    }
    for ability in catalog.abilities() {
        if let Effect::ApplyStatus { status } = ability.effect() {
            let definition = status_catalog
                .as_ref()
                .and_then(|c| c.definition(&status))
                .ok_or("Ability references an unknown status definition")?;
            if definition.effect().periodic()
                != (ability.target() == theia_core::abilities::Target::HostileAlive)
            {
                return Err("Status effect and ability target are incompatible".into());
            }
        }
    }
    if let Some(profile) = &profile
        && catalog
            .abilities()
            .iter()
            .any(|a| a.mana_cost() > profile.maximum_mana())
    {
        return Err("Ability cost exceeds the configured maximum mana".into());
    }
    let mut identity = b"theia-combat-profile-v2\0".to_vec();
    identity.extend(crate::terrain::sha256(bytes));
    identity.extend(health.to_le_bytes());
    identity.extend(respawn_ms.to_le_bytes());
    if let Some(bytes) = resources {
        identity.extend(b"theia-resource-profile-v1\0");
        identity.extend(crate::terrain::sha256(bytes));
    }
    if let Some(bytes) = statuses {
        identity.extend(b"theia-status-profile-v1\0");
        identity.extend(crate::terrain::sha256(bytes));
    }
    Ok(Configuration {
        resources_hash: resources.map(crate::terrain::sha256),
        catalog,
        digest: crate::terrain::sha256(&identity),
        resources: profile,
        statuses: status_catalog,
    })
}
fn world_digest(base: [u8; 32], config: [u8; 32]) -> [u8; 32] {
    let mut identity = b"theia-combat-world-v2\0".to_vec();
    identity.extend(base);
    identity.extend(config);
    crate::terrain::sha256(&identity)
}
/// Bind the validated catalog/configuration on both ends before admission.
/// `base` is the targeting-profile world identity, not the raw terrain digest.
pub fn profile_identity(
    base: [u8; 32],
    bytes: &[u8],
    health: u32,
    respawn_ms: u32,
) -> crate::Result<[u8; 32]> {
    let config = configuration(bytes, health, respawn_ms, None, None)?;
    Ok(world_digest(base, config.digest))
}
pub fn resource_profile_identity(
    base: [u8; 32],
    bytes: &[u8],
    health: u32,
    respawn_ms: u32,
    stats: &[u8],
) -> crate::Result<[u8; 32]> {
    let config = configuration(bytes, health, respawn_ms, Some(stats), None)?;
    Ok(world_digest(base, config.digest))
}
pub fn status_profile_identity(
    base: [u8; 32],
    bytes: &[u8],
    health: u32,
    respawn_ms: u32,
    stats: &[u8],
    statuses: &[u8],
) -> crate::Result<[u8; 32]> {
    Ok(world_digest(
        base,
        configuration(bytes, health, respawn_ms, Some(stats), Some(statuses))?.digest,
    ))
}
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Request {
    pub epoch: u64,
    pub sequence: u64,
    pub ability: ContentId,
    pub target: EntityKey,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Reason {
    UnknownAbility,
    UnknownTarget,
    Dead,
    OutOfRange,
    NotReady,
    Obstructed,
    Moving,
    Interrupted,
    Unavailable,
    Superseded,
    TimeExhausted,
    InsufficientMana,
    StatusCapacity,
    EquipmentRequired,
    NotFacing,
    TooClose,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Outcome {
    Ignored,
    Rejected(Reason),
    Started { completes: u64 },
    Queued { at: u64 },
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Reply {
    pub sequence: u64,
    pub outcome: Outcome,
}
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Cast {
    pub sequence: u64,
    pub ability: ContentId,
    pub target: EntityKey,
    pub started: u64,
    pub completes: u64,
}
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Queued {
    pub request: Request,
    pub at: u64,
}
#[derive(Clone, Debug, PartialEq)]
pub enum Event {
    ProjectileLaunched {
        ability: ContentId,
        actor: EntityKey,
        sequence: u64,
        target: EntityKey,
        position: GlobalPosition,
        target_position: GlobalPosition,
    },
    ProjectileEnded {
        ability: ContentId,
        actor: EntityKey,
        sequence: u64,
        target: EntityKey,
        position: GlobalPosition,
        reason: ProjectileEnd,
    },
    Avoided {
        ability: ContentId,
        actor: EntityKey,
        sequence: u64,
        target: EntityKey,
        position: GlobalPosition,
        kind: Avoidance,
    },
    Started {
        actor: EntityKey,
        cast: Cast,
        position: GlobalPosition,
    },
    Queued {
        actor: EntityKey,
        queued: Queued,
    },
    Cancelled {
        actor: EntityKey,
        sequence: u64,
        reason: Reason,
    },
    /// Explicit physical-profile facts; legacy event codecs reject this variant.
    PhysicalDamage(physical::Fact),
    WhiteMelee(white_melee::Fact),
    AbilityDamage(ability_damage::Fact),
    /// One authoritative basic-weapon hit, independent of ability cast events.
    MeleeDamage {
        weapon: ContentId,
        actor: EntityKey,
        sequence: u64,
        target: EntityKey,
        position: GlobalPosition,
        amount: u32,
        remaining: u32,
    },
    Damage {
        ability: ContentId,
        actor: EntityKey,
        sequence: u64,
        target: EntityKey,
        position: GlobalPosition,
        amount: u32,
        remaining: u32,
    },
    Died {
        target: EntityKey,
        position: GlobalPosition,
        respawn_at: u64,
    },
    Respawned {
        previous: EntityKey,
        target: EntityKey,
        position: GlobalPosition,
    },
}
impl Event {
    pub(crate) fn private_player_victim(&self) -> Option<EntityKey> {
        match self {
            Self::PhysicalDamage(fact) if fact.target_generation.is_some() => Some(fact.target),
            Self::WhiteMelee(fact) if fact.target_generation.is_some() => Some(fact.target),
            _ => None,
        }
    }
    /// Existing development last-hit policy. Incoming player damage is never
    /// a creature kill opportunity; durable idempotency remains with the owner.
    pub(super) fn fatal_player_hit(&self) -> Option<(EntityKey, EntityKey)> {
        match self {
            Self::AbilityDamage(fact)
                if fact.remaining == 0 && fact.result.damage.health_lost > 0 =>
            {
                Some((fact.actor, fact.target))
            }
            Self::Damage {
                actor,
                target,
                remaining: 0,
                ..
            }
            | Self::MeleeDamage {
                actor,
                target,
                remaining: 0,
                ..
            } => Some((*actor, *target)),
            Self::WhiteMelee(fact)
                if fact.remaining == 0
                    && fact.result.health_lost > 0
                    && fact.actor_generation.is_some()
                    && fact.target_generation.is_none() =>
            {
                Some((fact.actor, fact.target))
            }
            Self::PhysicalDamage(fact)
                if fact.remaining == 0
                    && fact.result.health_lost > 0
                    && fact.actor_generation.is_some()
                    && fact.target_generation.is_none() =>
            {
                Some((fact.actor, fact.target))
            }
            _ => None,
        }
    }
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum ProjectileEnd {
    Expired,
    Obstructed,
    Unavailable,
    SourceGone,
    TargetGone,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Avoidance {
    Miss,
    Deflect,
}
#[derive(Clone, Debug)]
pub struct CastResult {
    pub reply: Reply,
    /// Immediate command outcomes, at most cancellation + replacement/start.
    pub events: Vec<Event>,
}
#[derive(Clone, Debug, PartialEq)]
pub struct Health {
    pub key: EntityKey,
    pub position: GlobalPosition,
    pub current: u32,
    pub maximum: u32,
    pub mana: Option<Pool>,
    pub respawn_at: Option<u64>,
}
impl Health {
    fn restore(&mut self) {
        self.current = self.maximum;
        self.mana = self
            .mana
            .and_then(|pool| Pool::new(pool.maximum(), pool.maximum()));
    }
}
#[derive(Clone, Debug, PartialEq)]
pub struct Snapshot {
    pub vitals: Option<Vitals>,
    pub tick: u64,
    pub reply: Option<Reply>,
    pub cast: Option<Cast>,
    pub queued: Option<Queued>,
    pub gcd_until: u64,
    pub cooldowns: Vec<(ContentId, u64)>,
    pub targets: Vec<Health>,
}
#[derive(Default)]
struct Actor {
    autoattack: autoattack::Player,
    equipment: Equipment,
    life: Option<player_life::Player>,
    mana: Option<Pool>,
    sequence: u64,
    reply: Option<Reply>,
    cast: Option<Cast>,
    completed_strikes: usize,
    cast_credit_encounter: Option<theia_core::creature_credit::EncounterKey>,
    queued: Option<Queued>,
    gcd_until: u64,
    cooldowns: BTreeMap<ContentId, u64>,
    interrupted: bool,
    committed_level: u8,
    momentum_until: u64,
}
/// A trusted committed inventory observation. This has no client wire setter.
#[derive(Default)]
struct Equipment {
    committed: Option<([u8; 32], u64, Option<ContentId>)>,
    ready: bool,
}
impl Equipment {
    fn hand(&self) -> Option<&ContentId> {
        self.committed
            .as_ref()
            .and_then(|(_, _, item)| item.as_ref())
    }
    fn observe(&mut self, value: Option<([u8; 32], u64, Option<ContentId>)>) {
        self.ready = false;
        let Some((hash, revision, hand)) = value else {
            return;
        };
        if hash == [0; 32] {
            return;
        }
        if let Some((previous_hash, previous_revision, previous_hand)) = &self.committed
            && (hash != *previous_hash
                || revision < *previous_revision
                || (revision == *previous_revision && &hand != previous_hand))
        {
            return;
        }
        self.committed = Some((hash, revision, hand));
        self.ready = true;
    }
    fn permits(&self, ability: &Ability) -> bool {
        ability.requires_main_hand().is_none_or(|required| {
            self.ready
                && self
                    .committed
                    .as_ref()
                    .and_then(|(_, _, hand)| hand.as_ref())
                    == Some(required)
        })
    }
}
struct Hit {
    credit_encounter: Option<theia_core::creature_credit::EncounterKey>,
    ability: ContentId,
    actor: EntityKey,
    sequence: u64,
    target: EntityKey,
    amount: u32,
}
pub(super) struct Authority {
    autoattack: Option<autoattack::Profile>,
    physical: Option<physical::Runtime>,
    white_melee: Option<white_melee::Runtime>,
    ability_damage: Option<ability_damage::Runtime>,
    membership: Option<membership::Runtime>,
    credit: Option<credit::Runtime>,
    reset: Option<reset::Runtime>,
    threat: Option<threat::Runtime>,
    population_threat: Vec<threat::Runtime>,
    public_attack: Option<std::sync::Arc<crate::creature_attack_wire::Profile>>,
    public_population_attack:
        Option<std::sync::Arc<crate::creature_attack_wire::population::PopulationProfile>>,
    public_life: Option<std::sync::Arc<crate::avatar_life_wire::Profile>>,
    catalog_digest: [u8; 32],
    projectiles: Vec<projectiles::Active>,
    projectile_metrics: ProjectileMetrics,
    random: Option<outcomes::Random>,
    outcome_metrics: OutcomeMetrics,
    pve: Option<player_life::Authority>,
    retaliators: Vec<player_life::Authority>,
    pub(super) awake_slots: Vec<usize>,
    pub(super) field_retaliator_start: usize,
    retaliator_slots: BTreeMap<u64, usize>,
    pursuit_navigation: Option<crate::navigation::scheduler::Scheduler>,
    lives: Option<player_life::Lives>,
    resources_hash: Option<[u8; 32]>,
    statuses: Option<statuses::Registry>,
    resources: Option<Profile>,
    catalog: Catalog,
    digest: [u8; 32],
    respawn_ticks: u64,
    wildlife_count: usize,
    creatures: Vec<Health>,
    field_corpses: std::collections::BTreeSet<usize>,
    actors: BTreeMap<u64, Actor>,
    events: Vec<Event>,
}
impl Authority {
    fn escort_victim(&self, world: &World, wolf: EntityKey) -> Option<crate::dialogue::Guide> {
        let (guide, score) = world.follow.wolf_target(wolf)?;
        let wolf_position = self
            .creature_at(world, wolf)
            .filter(|c| c.current > 0)?
            .position;
        let nearby = |position: GlobalPosition| {
            position
                .metres()
                .into_iter()
                .zip(wolf_position.metres())
                .map(|(a, b)| (a - b).powi(2))
                .sum::<f64>()
                <= 24_f64.powi(2)
        };
        if !nearby(guide.position) {
            return None;
        }
        let player_outbids = self
            .retaliator_slots
            .get(&wolf.entity.value())
            .and_then(|&slot| self.population_threat.get(slot))
            .filter(|t| t.npc == wolf)
            .is_some_and(|runtime| {
                runtime.table.entries().iter().any(|entry| {
                    entry.damage_threat > u64::from(score)
                        && self
                            .actors
                            .get(&entry.life.actor.entity.value())
                            .and_then(|actor| actor.life.as_ref())
                            .is_some_and(|life| {
                                life.state.alive() && life.state.key() == entry.life
                            })
                        && world
                            .global_position(entry.life.actor.entity.value())
                            .is_some_and(nearby)
                })
            });
        (!player_outbids).then_some(guide)
    }
    fn resolve_damage(
        &mut self,
        world: &mut World,
        hit: Hit,
        table: Option<theia_core::hit_outcomes::Table>,
    ) -> bool {
        if self.ability_damage.is_some() {
            return self.resolve_ability_damage(world, hit);
        }
        use theia_core::hit_outcomes::{Eligibility, Outcome};
        let result = if let Some(table) = table {
            let Some(random) = &mut self.random else {
                self.cancel(hit.actor, hit.sequence, Reason::Unavailable);
                return false;
            };
            let deflect = world.creature_can_deflect(hit.target);
            let result = random.resolve(table, Eligibility { deflect });
            self.outcome_metrics.random_draws = random.draws();
            result
        } else {
            Outcome::Hit
        };
        self.outcome_metrics.resolved = self.outcome_metrics.resolved.saturating_add(1);
        match result {
            Outcome::Hit => {
                self.outcome_metrics.hits = self.outcome_metrics.hits.saturating_add(1);
                self.damage(world, hit);
            }
            Outcome::Miss | Outcome::Deflect => {
                let kind = if result == Outcome::Miss {
                    self.outcome_metrics.misses = self.outcome_metrics.misses.saturating_add(1);
                    Avoidance::Miss
                } else {
                    self.outcome_metrics.deflects = self.outcome_metrics.deflects.saturating_add(1);
                    Avoidance::Deflect
                };
                if let Some(creature) = world
                    .creature_health(&self.creatures, hit.target)
                    .filter(|c| c.current > 0)
                {
                    self.events.push(Event::Avoided {
                        ability: hit.ability,
                        actor: hit.actor,
                        sequence: hit.sequence,
                        target: hit.target,
                        position: creature.position,
                        kind,
                    });
                }
            }
        }
        true
    }
    fn damage(&mut self, world: &mut World, hit: Hit) {
        if !self.population_target_ready(hit.target)
            || (self.reset.is_some() && self.pve.is_some() && !self.ordinary_target_ready())
        {
            return;
        }
        self.apply_damage(
            world,
            hit.actor,
            hit.target,
            hit.amount,
            |amount, remaining, position| Event::Damage {
                ability: hit.ability,
                actor: hit.actor,
                sequence: hit.sequence,
                target: hit.target,
                position,
                amount,
                remaining,
            },
        );
    }
    fn apply_damage(
        &mut self,
        world: &mut World,
        actor: EntityKey,
        target: EntityKey,
        amount: u32,
        event: impl FnOnce(u32, u32, GlobalPosition) -> Event,
    ) {
        if let Some((applied, remaining)) = self.damage_creature(
            world,
            target,
            amount,
            |events, applied, remaining, position| {
                events.push(event(applied, remaining, position));
            },
        ) {
            self.note_retaliation_hit(world, actor, target, applied, remaining);
        }
    }
    fn damage_creature(
        &mut self,
        world: &mut World,
        target: EntityKey,
        amount: u32,
        report: impl FnOnce(&mut Vec<Event>, u32, u32, GlobalPosition),
    ) -> Option<(u32, u32)> {
        let slot = world.health_slot(&self.creatures, target)?;
        let creature = self.creatures.get_mut(slot).filter(|c| c.current > 0)?;
        let applied = amount.min(creature.current);
        creature.current -= applied;
        let remaining = creature.current;
        report(&mut self.events, applied, remaining, creature.position);
        if remaining == 0 {
            let delay = world
                .wildlife_respawn_ms(target)
                .map_or(self.respawn_ticks, |ms| {
                    world
                        .rate
                        .ticks_for(Duration::from_millis(u64::from(ms)))
                        .unwrap()
                });
            let at = world.tick.saturating_add(delay);
            creature.respawn_at = Some(at);
            if world.has_field() {
                self.field_corpses.insert(slot);
            }
            world.retire_target(target);
            self.events.push(Event::Died {
                target,
                position: creature.position,
                respawn_at: at,
            });
            if let Some(statuses) = &mut self.statuses {
                statuses.remove_target(target);
            }
        }
        Some((applied, remaining))
    }
    fn create(
        world: &World,
        bytes: &[u8],
        health: u32,
        respawn_ms: u32,
        stats: Option<&[u8]>,
        status_data: Option<&[u8]>,
    ) -> crate::Result<Self> {
        let Configuration {
            resources_hash,
            catalog,
            digest,
            resources,
            statuses,
        } = configuration(bytes, health, respawn_ms, stats, status_data)?;
        let random = catalog
            .abilities()
            .iter()
            .any(|a| a.hit_table().is_some())
            .then(outcomes::Random::new)
            .transpose()?;
        let event_capacity = if catalog.schema() >= 6 {
            MAX_PROJECTILE_STEP_EVENTS
        } else {
            MAX_STEP_EVENTS
        };
        Ok(Self {
            autoattack: None,
            physical: None,
            white_melee: None,
            ability_damage: None,
            membership: None,
            credit: None,
            reset: None,
            threat: None,
            population_threat: Vec::new(),
            public_attack: None,
            public_population_attack: None,
            public_life: None,
            catalog_digest: crate::terrain::sha256(bytes),
            projectiles: Vec::with_capacity(projectiles::MAX_ACTIVE),
            projectile_metrics: ProjectileMetrics::default(),
            random,
            outcome_metrics: OutcomeMetrics::default(),
            pve: None,
            retaliators: Vec::new(),
            awake_slots: Vec::new(),
            field_retaliator_start: usize::MAX,
            retaliator_slots: BTreeMap::new(),
            pursuit_navigation: None,
            lives: None,
            resources_hash,
            statuses: statuses.map(statuses::Registry::new),
            resources,
            catalog,
            digest,
            wildlife_count: world
                .targets
                .values()
                .filter(|t| t.kind.wildlife_id().is_some())
                .count(),
            respawn_ticks: world
                .rate
                .ticks_for(Duration::from_millis(u64::from(respawn_ms)))
                .unwrap(),
            field_corpses: Default::default(),
            creatures: world
                .targets
                .values()
                .map(|t| {
                    let health = t.kind.maximum_health().unwrap_or(health);
                    Health {
                        key: t.key,
                        position: t.position,
                        current: health,
                        maximum: health,
                        mana: None,
                        respawn_at: None,
                    }
                })
                .collect(),
            actors: BTreeMap::new(),
            events: Vec::with_capacity(event_capacity),
        })
    }
    fn landed(&mut self, actor: u64, tick: u64, rate: theia_core::time::TickRate, gain: u32) {
        if !self
            .catalog
            .uses_momentum(self.actors.get(&actor).and_then(|a| a.equipment.hand()))
        {
            return;
        }
        let a = self.actor(actor);
        a.momentum_until = tick.saturating_add(6 * u64::from(rate.hz()));
        if let Some(pool) = a.mana {
            a.mana = Pool::new(
                pool.current().saturating_add(gain).min(pool.maximum()),
                pool.maximum(),
            );
        }
    }
    fn actor(&mut self, id: u64) -> &mut Actor {
        let mana = self.resources.as_ref().map(|p| {
            Pool::new(
                if self.catalog.uses_momentum(None) {
                    0
                } else {
                    p.maximum_mana()
                },
                p.maximum_mana(),
            )
            .unwrap()
        });
        self.actors.entry(id).or_insert_with(|| Actor {
            mana,
            committed_level: 1,
            ..Default::default()
        })
    }
    pub(super) fn identity(&self, base: [u8; 32]) -> [u8; 32] {
        let base = world_digest(base, self.digest);
        let base = self.lives.as_ref().map_or(base, |p| {
            crate::player_life_wire::profile_identity(base, &p.profile)
        });
        let base = if self.retaliators.is_empty() {
            base
        } else {
            crate::player_life_wire::population_retaliation_identity(base)
        };
        let base = self.autoattack.as_ref().map_or(base, |p| p.identity(base));
        let base = self
            .physical
            .as_ref()
            .map_or(base, |p| p.profile.identity(base));
        let base = self
            .white_melee
            .as_ref()
            .map_or(base, |p| p.profile.identity(base));
        let base = self
            .ability_damage
            .as_ref()
            .map_or(base, |p| p.profile.identity(base));
        let base = self.membership.as_ref().map_or(base, |p| p.identity(base));
        let base = self.credit.as_ref().map_or(base, |p| p.identity(base));
        let base = self.reset.as_ref().map_or(base, |p| p.identity(base));
        let base = self
            .threat
            .as_ref()
            .or_else(|| self.population_threat.first())
            .map_or(base, |p| p.identity(base));
        let base = self
            .public_attack
            .as_ref()
            .map_or(base, |p| p.identity(base));
        let base = self
            .public_population_attack
            .as_ref()
            .map_or(base, |p| p.identity(base));
        self.public_life.as_ref().map_or(base, |p| p.identity(base))
    }
    pub(super) fn leave(&mut self, id: u64, rate: theia_core::time::TickRate) {
        if let Some(credit) = &mut self.credit {
            credit.leave(id);
        }
        if let Some(membership) = &mut self.membership {
            membership.leave(id);
        }
        if self.threat.is_none()
            && let Some(pve) = &mut self.pve
        {
            pve.retired_player(id, rate);
        }
        let count = self.retaliators.len();
        let retire = |slot: usize| {
            let pve = &mut self.retaliators[slot];
            if self
                .population_threat
                .get(slot)
                .is_none_or(|t| t.npc != pve.npc)
            {
                pve.retired_player(id, rate);
            }
        };
        if self.field_retaliator_start == usize::MAX {
            (0..count).for_each(retire);
        } else {
            self.awake_slots.iter().copied().for_each(retire);
        }
        self.actors.remove(&id);
        if let Some(statuses) = &mut self.statuses {
            statuses.remove_source(id);
        }
    }
    pub(super) fn interrupt(&mut self, id: u64) {
        if let Some(actor) = self.actors.get_mut(&id) {
            actor.interrupted = true;
        }
    }
    fn creature_at(&self, world: &World, key: EntityKey) -> Option<&Health> {
        world.creature_health(&self.creatures, key)
    }

    pub(super) fn move_population_target(
        &mut self,
        slot: Option<usize>,
        key: EntityKey,
        position: GlobalPosition,
    ) -> bool {
        if let Some(target) = slot.and_then(|i| self.creatures.get_mut(i))
            && target.key == key
        {
            if target.current == 0 {
                return false;
            }
            target.position = position;
            return true;
        }
        self.move_target(key, position)
    }
    pub(super) fn move_target(&mut self, key: EntityKey, position: GlobalPosition) -> bool {
        let Some(target) = self
            .creatures
            .iter_mut()
            .find(|c| c.key == key && c.current > 0)
        else {
            return false;
        };
        target.position = position;
        true
    }
    pub(super) fn forget(&mut self, key: EntityKey, now: u64) -> bool {
        self.invalidate_autoattack(key, now);
        if let Some(statuses) = &mut self.statuses {
            statuses.remove_target(key);
        }
        let count = self.creatures.len();
        self.creatures.retain(|c| c.key != key);
        self.creatures.len() != count
    }
    fn ready(world: &World, id: u64) -> bool {
        let Some(actor) = world.players.get(&id) else {
            return false;
        };
        world
            .procedural
            .as_ref()
            .and_then(|r| r.patch(actor.position))
            .is_some_and(|p| p.covers(actor.position, actor.ready.as_ref()))
    }
    fn validate(
        &self,
        world: &World,
        id: u64,
        target: EntityKey,
        ability: &Ability,
        moved: bool,
    ) -> std::result::Result<(), Reason> {
        let actor = world.players.get(&id).ok_or(Reason::Interrupted)?;
        let self_cast = ability.target() == theia_core::abilities::Target::SelfAlive;
        if !self_cast && !self.population_target_ready(target) {
            use theia_core::pursuit::Mode;
            if matches!(
                self.population_encounter(target),
                Some((Mode::Return | Mode::Blocked, _))
            ) {
                // Existing clients render this as "Target unavailable".
                return Err(Reason::UnknownTarget);
            }
            return Err(Reason::NotReady);
        }
        if !self.player_alive(id) {
            return Err(Reason::Interrupted);
        }
        if ability.requires_main_hand().is_some()
            && !self
                .actors
                .get(&id)
                .is_some_and(|a| a.equipment.permits(ability))
        {
            return Err(Reason::EquipmentRequired);
        }
        let health = if self_cast {
            if world.entity_key(id) != Some(target) {
                return Err(Reason::UnknownTarget);
            }
            None
        } else {
            let health = self
                .creature_at(world, target)
                .ok_or(Reason::UnknownTarget)?;
            if health.current == 0 {
                return Err(Reason::Dead);
            }
            Some(health)
        };
        if !Self::ready(world, id) {
            return Err(Reason::NotReady);
        }
        if !ability.cast_while_moving()
            && (moved || actor.intent.axes != [0, 0] || actor.body.vertical_speed().abs() > 0.001)
        {
            return Err(Reason::Moving);
        }
        let Some(health) = health else {
            return Ok(());
        };
        let a = actor.position.metres();
        let b = health.position.metres();
        let distance2: f64 = a.into_iter().zip(b).map(|(a, b)| (a - b) * (a - b)).sum();
        if let Some(rules) = ability.combat_rules() {
            if distance2 < rules.minimum_range_metres().powi(2) {
                return Err(Reason::TooClose);
            }
            if let Some(arc) = rules.arc()
                && !actor
                    .facing
                    .is_some_and(|f| arc.contains(f, actor.position, health.position))
            {
                return Err(Reason::NotFacing);
            }
        }
        if distance2 > ability.range_metres().powi(2) {
            return Err(Reason::OutOfRange);
        }
        let patch = world
            .procedural
            .as_ref()
            .and_then(|r| r.patch(actor.position))
            .ok_or(Reason::NotReady)?;
        if !patch.covers(health.position, None) {
            return Err(Reason::NotReady);
        }
        let from = patch
            .frame
            .to_local(actor.position)
            .ok_or(Reason::NotReady)?;
        let to = patch
            .frame
            .to_local(health.position)
            .ok_or(Reason::NotReady)?;
        if !patch.scene.line_clear(
            bevy::prelude::Vec3::from_array(from.metres()),
            bevy::prelude::Vec3::from_array(to.metres()),
        ) {
            return Err(Reason::Obstructed);
        }
        Ok(())
    }
    fn available(&self, id: u64, ability: &Ability, now: u64) -> u64 {
        self.actors.get(&id).map_or(now, |actor| {
            now.max(actor.cast.as_ref().map_or(now, |c| c.completes))
                .max(if ability.uses_global_cooldown() {
                    actor.gcd_until
                } else {
                    now
                })
                .max(actor.cooldowns.get(ability.id()).copied().unwrap_or(now))
        })
    }
    fn living_cast_target(
        &self,
        world: &World,
        actor: EntityKey,
        target: EntityKey,
        ability: &Ability,
    ) -> bool {
        match ability.target() {
            theia_core::abilities::Target::SelfAlive => {
                target == actor && self.player_alive(actor.entity.value())
            }
            theia_core::abilities::Target::HostileAlive => self
                .creature_at(world, target)
                .is_some_and(|c| c.current > 0),
        }
    }
    fn start(
        &mut self,
        world: &World,
        id: u64,
        request: Request,
    ) -> std::result::Result<Event, Reason> {
        let ability = self.catalog.ability(request.ability.as_str()).unwrap();
        if ability.id().as_str().starts_with("theia.warrior.") {
            let level = self.actors.get(&id).map_or(1, |a| a.committed_level.max(1));
            if self.ability_damage.is_none()
                || theia_core::abilities::warrior::skill(ability.id().as_str())
                    .is_none_or(|s| s.rank(level) == 0)
            {
                return Err(Reason::Unavailable);
            }
        }
        let mana_cost = ability.mana_cost();
        if ability.projectile().is_some() && !self.projectile_capacity(id) {
            self.projectile_metrics.capacity_refusals += 1;
            return Err(Reason::Unavailable);
        }
        let timing = self
            .catalog
            .timing(request.ability.as_str(), world.rate)
            .unwrap();
        let duration = ability
            .strike_ticks(world.rate)
            .map_or(timing.cast_ticks.max(1), |strikes| strikes[2]);
        let completes = world
            .tick
            .checked_add(duration)
            .ok_or(Reason::TimeExhausted)?;
        let gcd = world
            .tick
            .checked_add(timing.global_cooldown_ticks)
            .ok_or(Reason::TimeExhausted)?;
        let cooldown = world
            .tick
            .checked_add(timing.cooldown_ticks)
            .ok_or(Reason::TimeExhausted)?;
        if let Effect::ApplyStatus { status } = self
            .catalog
            .ability(request.ability.as_str())
            .unwrap()
            .effect()
        {
            let statuses = self.statuses.as_ref().ok_or(Reason::Unavailable)?;
            let source = world.entity_key(id).ok_or(Reason::Interrupted)?;
            statuses.can_apply(source, request.target, &status)?;
            let timing = statuses
                .catalog
                .definition(&status)
                .ok_or(Reason::Unavailable)?
                .timing(world.rate);
            theia_core::statuses::Schedule::start(completes, timing)
                .map_err(|_| Reason::TimeExhausted)?;
        }
        let cast = Cast {
            sequence: request.sequence,
            ability: request.ability,
            target: request.target,
            started: world.tick,
            completes,
        };
        let swing_plan = self.plan_ability_swing(
            world,
            id,
            self.catalog.ability(cast.ability.as_str()).unwrap(),
        )?;
        let actor = self.actor(id);
        if let Some(mana) = &mut actor.mana
            && !mana.spend(mana_cost)
        {
            return Err(Reason::InsufficientMana);
        }
        self.commit_ability_swing(id, swing_plan);
        let credit_encounter = self.capture_credit(cast.target);
        let actor = self.actor(id);
        actor.cast = Some(cast.clone());
        actor.completed_strikes = 0;
        actor.cast_credit_encounter = credit_encounter;
        if timing.global_cooldown_ticks > 0 {
            actor.gcd_until = gcd;
        }
        if timing.cooldown_ticks > 0 {
            actor.cooldowns.insert(cast.ability.clone(), cooldown);
        }
        Ok(Event::Started {
            actor: world.entity_key(id).unwrap(),
            cast,
            position: world.players[&id].position,
        })
    }
    fn request(&mut self, world: &World, id: u64, request: Request) -> CastResult {
        let ignored = CastResult {
            reply: Reply {
                sequence: request.sequence,
                outcome: Outcome::Ignored,
            },
            events: vec![],
        };
        let Some(actor_key) = world.entity_key(id) else {
            return ignored;
        };
        let previous = self.actors.get(&id).map_or(0, |a| a.sequence);
        if request.epoch != world.epoch()
            || request.target.epoch.value() != world.epoch()
            || request.sequence <= previous
            || request.sequence.saturating_sub(previous) > 128
        {
            return ignored;
        }
        self.actor(id).sequence = request.sequence;
        let mut events = Vec::with_capacity(2);
        let outcome = (|| {
            if self.actors[&id].interrupted {
                return Err(Reason::Interrupted);
            }
            let ability = self
                .catalog
                .ability(request.ability.as_str())
                .ok_or(Reason::UnknownAbility)?
                .clone();
            self.validate(world, id, request.target, &ability, false)?;
            let at = self.available(id, &ability, world.tick);
            if at > world.tick {
                let window = self
                    .catalog
                    .timing(request.ability.as_str(), world.rate)
                    .unwrap()
                    .queue_window_ticks;
                if at - world.tick > window {
                    return Err(Reason::Unavailable);
                }
                let actor = self.actors.get_mut(&id).unwrap();
                if let Some(old) = actor.queued.take() {
                    events.push(Event::Cancelled {
                        actor: actor_key,
                        sequence: old.request.sequence,
                        reason: Reason::Superseded,
                    });
                }
                let queued = Queued { request, at };
                actor.queued = Some(queued.clone());
                events.push(Event::Queued {
                    actor: actor_key,
                    queued,
                });
                Ok(Outcome::Queued { at })
            } else {
                let event = self.start(world, id, request)?;
                let completes = self.actors[&id].cast.as_ref().unwrap().completes;
                events.push(event);
                Ok(Outcome::Started { completes })
            }
        })()
        .unwrap_or_else(Outcome::Rejected);
        let reply = Reply {
            sequence: self.actors[&id].sequence,
            outcome,
        };
        self.actors.get_mut(&id).unwrap().reply = Some(reply);
        CastResult { reply, events }
    }
    fn cancel(&mut self, key: EntityKey, sequence: u64, reason: Reason) {
        self.events.push(Event::Cancelled {
            actor: key,
            sequence,
            reason,
        });
    }
    fn advance(&mut self, world: &mut World, before: &BTreeMap<u64, GlobalPosition>) {
        self.events.clear();
        if let Some(profile) = &self.resources {
            for (&id, actor) in &mut self.actors {
                if actor.life.as_ref().is_some_and(|p| !p.state.alive()) {
                    continue;
                }
                if let Some(mana) = &mut actor.mana {
                    if !self.catalog.uses_momentum(actor.equipment.hand()) {
                        mana.regenerate(world.rate, profile.mana_regeneration_per_second());
                    } else if self.membership.as_ref().is_some_and(|m| m.engaged(id)) {
                        actor.momentum_until =
                            world.tick.saturating_add(6 * u64::from(world.rate.hz()));
                    } else if world.tick >= actor.momentum_until {
                        // Five full seconds of grace, then five Momentum per elapsed second.
                        mana.spend(mana.current().min(5));
                        actor.momentum_until =
                            world.tick.saturating_add(u64::from(world.rate.hz()));
                    }
                }
                if let Some(life) = &mut actor.life {
                    life.state
                        .regenerate_health(world.rate, profile.health_regeneration_per_second());
                }
            }
        }
        // A field retains stable slots. Visit only its fallen creatures, in
        // slot order so simultaneous respawns still allocate IDs deterministically.
        let compact = if world.has_field() {
            0
        } else {
            self.creatures.len()
        };
        for slot in (0..compact).chain(self.field_corpses.iter().copied()) {
            let creature = &mut self.creatures[slot];
            if creature.respawn_at.is_some_and(|at| at <= world.tick) {
                let Some(next) = world.next_id.checked_add(1) else {
                    continue;
                };
                let previous = creature.key;
                let kind = world.creature_kind(previous);
                if let Some(navigation) = &mut self.pursuit_navigation {
                    navigation.retire(previous);
                }
                creature.key.entity = theia_core::identity::EntityId::new(next).unwrap();
                if let Some(home) = world
                    .patrol_respawn(previous, creature.key)
                    .or_else(|| world.population_respawn(previous, creature.key))
                {
                    creature.position = home;
                }
                if let Some(pve) = &mut self.pve {
                    pve.respawned_creature(previous, creature.key, world.rate);
                }
                if let Some(slot) = self.retaliator_slots.remove(&previous.entity.value()) {
                    self.retaliators[slot].respawned_creature(previous, creature.key, world.rate);
                    self.retaliator_slots.insert(next, slot);
                    if let Some(threat) = self.population_threat.get_mut(slot) {
                        threat.respawned(previous, creature.key);
                    }
                }
                if let Some(threat) = &mut self.threat {
                    threat.respawned(previous, creature.key);
                }
                creature.restore();
                if world.has_field()
                    && let Some(credit) = &mut self.credit
                {
                    credit.respawn(slot, previous, creature.key);
                }
                creature.respawn_at = None;
                world.next_id = next;
                world.targets.insert(
                    next,
                    crate::targeting::Target {
                        key: creature.key,
                        position: creature.position,
                        kind,
                    },
                );
                self.events.push(Event::Respawned {
                    previous,
                    target: creature.key,
                    position: creature.position,
                });
            }
        }
        self.field_corpses
            .retain(|&slot| self.creatures[slot].respawn_at.is_some());
        self.advance_projectiles(world);
        let ids: Vec<_> = self.actors.keys().copied().collect();
        for id in ids {
            let Some(key) = world.entity_key(id) else {
                self.actors.remove(&id);
                continue;
            };
            // Dead and interrupted actors still publish combat views. Expire
            // deadlines before either path can skip ordinary cast processing.
            self.actors
                .get_mut(&id)
                .unwrap()
                .cooldowns
                .retain(|_, at| *at > world.tick);
            if !self.player_alive(id) {
                continue;
            }
            let moved = before.get(&id).is_some_and(|old| {
                let a = old.metres();
                let b = world.players[&id].position.metres();
                a.into_iter()
                    .zip(b)
                    .map(|(a, b)| (a - b) * (a - b))
                    .sum::<f64>()
                    > 0.000001
            });
            if self.actors[&id].interrupted {
                let actor = self.actors.get_mut(&id).unwrap();
                let cast = actor.cast.take();
                let queued = actor.queued.take();
                actor.interrupted = false;
                if let Some(cast) = cast {
                    self.cancel(key, cast.sequence, Reason::Interrupted);
                }
                if let Some(queued) = queued {
                    self.cancel(key, queued.request.sequence, Reason::Interrupted);
                }
                continue;
            }
            if let Some(cast) = self.actors[&id].cast.clone() {
                let ability = self.catalog.ability(cast.ability.as_str()).unwrap();
                let impact_at =
                    ability
                        .strike_ticks(world.rate)
                        .map_or(cast.completes, |strikes| {
                            // Start checked the final deadline before accepting the action.
                            cast.started + strikes[self.actors[&id].completed_strikes]
                        });
                let failure = if !Self::ready(world, id) {
                    Some(Reason::NotReady)
                } else if !self.actors[&id].equipment.permits(ability) {
                    Some(Reason::EquipmentRequired)
                } else if !self.living_cast_target(world, key, cast.target, ability) {
                    Some(Reason::Dead)
                } else if !ability.cast_while_moving()
                    && (moved
                        || world.players[&id].intent.axes != [0, 0]
                        || world.players[&id].body.vertical_speed().abs() > 0.001)
                {
                    Some(Reason::Moving)
                } else if world.tick >= impact_at {
                    self.validate(world, id, cast.target, ability, moved).err()
                } else {
                    None
                };
                if let Some(reason) = failure {
                    self.actors.get_mut(&id).unwrap().cast = None;
                    self.cancel(key, cast.sequence, reason);
                } else if world.tick >= impact_at {
                    let hit_table = ability.hit_table();
                    let projectile = ability.projectile();
                    let mut resolved = true;
                    match ability.effect() {
                        Effect::Damage { amount } => {
                            let hit = Hit {
                                credit_encounter: self.actors[&id].cast_credit_encounter,
                                ability: cast.ability.clone(),
                                actor: key,
                                sequence: cast.sequence,
                                target: cast.target,
                                amount,
                            };
                            if let Some(profile) = projectile {
                                self.launch_projectile(world, hit, profile);
                            } else {
                                resolved = self.resolve_damage(world, hit, hit_table);
                            }
                        }
                        Effect::ApplyStatus { status } => {
                            let applied = self
                                .statuses
                                .as_mut()
                                .ok_or(Reason::Unavailable)
                                .and_then(|s| s.apply(world.tick, world.rate, key, &cast, &status));
                            if let Err(reason) = applied {
                                self.cancel(key, cast.sequence, reason);
                            }
                        }
                    }
                    let actor = self.actors.get_mut(&id).unwrap();
                    if !resolved || world.tick >= cast.completes {
                        actor.cast = None;
                    } else {
                        actor.completed_strikes += 1;
                    }
                }
            }
            if let Some(queued) = self.actors[&id].queued.clone() {
                let ability = self
                    .catalog
                    .ability(queued.request.ability.as_str())
                    .unwrap();
                let dead = !self.living_cast_target(world, key, queued.request.target, ability);
                if dead || !Self::ready(world, id) {
                    self.actors.get_mut(&id).unwrap().queued = None;
                    self.cancel(
                        key,
                        queued.request.sequence,
                        if dead { Reason::Dead } else { Reason::NotReady },
                    );
                } else if self.available(id, ability, world.tick) <= world.tick {
                    self.actors.get_mut(&id).unwrap().queued = None;
                    match self.validate(world, id, queued.request.target, ability, moved) {
                        Err(reason) => self.cancel(key, queued.request.sequence, reason),
                        Ok(()) => {
                            let sequence = queued.request.sequence;
                            match self.start(world, id, queued.request) {
                                Ok(event) => self.events.push(event),
                                Err(reason) => self.cancel(key, sequence, reason),
                            }
                        }
                    }
                } else if world.tick >= queued.at {
                    self.actors.get_mut(&id).unwrap().queued = None;
                    self.cancel(key, queued.request.sequence, Reason::Unavailable);
                }
            }
        }
        self.advance_statuses(world);
        self.advance_autoattack(world);
        self.advance_retaliation(world);
        self.retire_invalid_autoattacks(world);
        // A later actor may kill a target after an earlier actor was already
        // visited. Publish one coherent completed-step state, with every cast
        // on that retired life cancelled in this same step.
        self.retire_invalid_casts(world);
        debug_assert!(self.events.len() <= self.step_event_budget());
    }
    fn retire_invalid_casts(&mut self, world: &World) {
        for id in self.actors.keys().copied().collect::<Vec<_>>() {
            let actor = self.actors.get_mut(&id).unwrap();
            let dead_cast = actor.cast.as_ref().is_some_and(|cast| {
                world
                    .creature_health(&self.creatures, cast.target)
                    .is_none_or(|c| c.current == 0)
            });
            let dead_queue = actor.queued.as_ref().is_some_and(|queued| {
                world
                    .creature_health(&self.creatures, queued.request.target)
                    .is_none_or(|c| c.current == 0)
            });
            let cast = if dead_cast { actor.cast.take() } else { None };
            let queued = if dead_queue {
                actor.queued.take()
            } else {
                None
            };
            let key = world.entity_key(id).unwrap();
            if let Some(cast) = cast {
                self.cancel(key, cast.sequence, Reason::Dead);
            }
            if let Some(queued) = queued {
                self.cancel(key, queued.request.sequence, Reason::Dead);
            }
        }
    }
    fn npc_hit(&mut self, world: &mut World, target: EntityKey, damage: u32) -> Option<u32> {
        let health = self.creature_at(world, target)?.current;
        if damage >= health {
            let cancellations: usize = self
                .actors
                .values()
                .map(|a| {
                    usize::from(a.cast.as_ref().is_some_and(|cast| cast.target == target))
                        + usize::from(
                            a.queued
                                .as_ref()
                                .is_some_and(|queued| queued.request.target == target),
                        )
                })
                .sum();
            if self.events.len() + 1 + cancellations > self.step_event_budget()
                || world.tick.checked_add(self.respawn_ticks).is_none()
            {
                return None;
            }
        }
        // An NPC hit has no player source for normal kill, XP or loot credit.
        let (applied, remaining) = self.damage_creature(world, target, damage, |_, _, _, _| {})?;
        if remaining == 0 {
            self.invalidate_autoattack(target, world.tick);
            self.retire_invalid_casts(world);
        }
        Some(applied)
    }
}

impl World {
    /// Applied only from the character-bound progression owner's committed observation.
    pub(crate) fn observe_combat_level(&mut self, id: u64, level: u8) {
        let Some(combat) = self.combat.as_mut().filter(|c| {
            c.resources
                .as_ref()
                .is_some_and(theia_core::resources::Profile::level_scaling)
        }) else {
            return;
        };
        let actor = combat.actor(id);
        actor.committed_level = level.clamp(1, theia_core::progression::MAX_LEVELS as u8);
        if let Some(life) = &mut actor.life {
            life.state.apply_level(actor.committed_level);
        }
    }
}

impl Authority {
    fn attack_level(&self, id: u64) -> u8 {
        if self
            .resources
            .as_ref()
            .is_some_and(theia_core::resources::Profile::level_scaling)
        {
            self.actors.get(&id).map_or(1, |a| a.committed_level.max(1))
        } else {
            0
        }
    }
}
impl World {
    /// Population health and motion share stable slots, including wildlife.
    /// Reject a stale incarnation before accessing a newly respawned creature.
    fn health_slot(&self, creatures: &[Health], key: EntityKey) -> Option<usize> {
        if let Some(&slot) = self.population_slots.get(&key.entity.value())
            && creatures.get(slot).is_some_and(|c| c.key == key)
        {
            return Some(slot);
        }
        // Singleton and compacted development fixtures can have no slot map.
        if self.has_field() {
            None
        } else {
            creatures.iter().position(|c| c.key == key)
        }
    }
    fn creature_health<'a>(&self, creatures: &'a [Health], key: EntityKey) -> Option<&'a Health> {
        self.health_slot(creatures, key)
            .map(|slot| &creatures[slot])
    }
    pub(super) fn escort_hit(&mut self, target: EntityKey, damage: u32) -> u32 {
        if self
            .targets
            .get(&target.entity.value())
            .is_none_or(|entry| entry.key != target)
        {
            return 0;
        }
        let Some(mut combat) = self.combat.take() else {
            return 0;
        };
        let applied = combat.npc_hit(self, target, damage).unwrap_or(0);
        self.combat = Some(combat);
        applied
    }
    /// Includes defeated actors until their fresh-ID respawn replaces this life.
    pub(super) fn has_combat_incarnation(&self, key: EntityKey) -> bool {
        self.combat_creature_position(key).is_some()
    }
    /// Retain the authoritative corpse position until this exact life retires.
    pub(super) fn combat_creature_position(&self, key: EntityKey) -> Option<GlobalPosition> {
        self.combat
            .as_ref()?
            .creature_at(self, key)
            .map(|creature| creature.position)
    }
    pub fn enable_combat(
        &mut self,
        catalog: &[u8],
        health: u32,
        respawn_ms: u32,
    ) -> crate::Result<()> {
        self.enable_combat_config(catalog, health, respawn_ms, None, None)
    }
    pub fn enable_resource_combat(
        &mut self,
        catalog: &[u8],
        health: u32,
        respawn_ms: u32,
        stats: &[u8],
    ) -> crate::Result<()> {
        self.enable_combat_config(catalog, health, respawn_ms, Some(stats), None)
    }
    pub fn enable_status_combat(
        &mut self,
        catalog: &[u8],
        health: u32,
        respawn_ms: u32,
        stats: &[u8],
        statuses: &[u8],
    ) -> crate::Result<()> {
        self.enable_combat_config(catalog, health, respawn_ms, Some(stats), Some(statuses))
    }
    pub fn combat_status_catalog(&self) -> Option<&theia_core::statuses::Catalog> {
        self.combat.as_ref()?.statuses.as_ref().map(|s| &s.catalog)
    }
    pub fn combat_status_snapshot(&self, actor: u64) -> Option<Vec<Status>> {
        let authority = self.combat.as_ref()?;
        let statuses = authority.statuses.as_ref()?;
        let owner = authority
            .player_alive(actor)
            .then(|| self.entity_key(actor))
            .flatten();
        Some(statuses.views(
            self,
            owner,
            self.players.get(&actor)?.position,
            &authority.creatures,
        ))
    }
    fn enable_combat_config(
        &mut self,
        catalog: &[u8],
        health: u32,
        respawn_ms: u32,
        stats: Option<&[u8]>,
        statuses: Option<&[u8]>,
    ) -> crate::Result<()> {
        if self.tick != 0
            || !self.players.is_empty()
            || self.procedural.is_none()
            || self.targets.is_empty()
            || self.combat.is_some()
        {
            return Err(
                "Combat requires inactive graybox world with prepared development targets".into(),
            );
        }
        if self
            .population_binding
            .as_ref()
            .is_some_and(|binding| binding.respawn_ms() != respawn_ms)
        {
            return Err(
                "Combat respawn delay does not match the authored population binding".into(),
            );
        }
        let authority = Authority::create(self, catalog, health, respawn_ms, stats, statuses)?;
        if authority.catalog.schema() >= 7 && !self.classic {
            return Err("Explicit ability rules require classic independent facing".into());
        }
        self.combat = Some(authority);
        Ok(())
    }
    pub fn combat_enabled(&self) -> bool {
        self.combat.is_some()
    }
    pub fn combat_catalog(&self) -> Option<&Catalog> {
        self.combat.as_ref().map(|c| &c.catalog)
    }
    pub fn combat_outcome_metrics(&self) -> Option<OutcomeMetrics> {
        self.combat
            .as_ref()
            .filter(|c| c.catalog.schema() >= 5)
            .map(|c| c.outcome_metrics.clone())
    }
    /// Server-side bridge only: committed character inventory, never appearance
    /// or pending item commands. Exact session identity prevents reuse on rejoin.
    pub(crate) fn observe_combat_equipment(
        &mut self,
        actor: EntityKey,
        committed: Option<([u8; 32], u64, Option<ContentId>)>,
    ) {
        if self.entity_key(actor.entity.value()) != Some(actor) {
            return;
        }
        if let Some(authority) = self.combat.as_mut() {
            authority.observe_gear(actor.entity.value(), committed, self.tick, self.rate);
        }
    }
    pub fn cast(&mut self, actor: u64, request: Request) -> CastResult {
        let Some(mut authority) = self.combat.take() else {
            return CastResult {
                reply: Reply {
                    sequence: request.sequence,
                    outcome: Outcome::Ignored,
                },
                events: vec![],
            };
        };
        let result = authority.request(self, actor, request);
        self.combat = Some(authority);
        result
    }
    /// Events from the most recently completed fixed step; not a reliable outbox.
    /// A transport adopting combat must publish them before advancing again.
    pub fn combat_events(&self) -> &[Event] {
        self.combat.as_ref().map_or(&[], |c| &c.events)
    }
    /// Read only the admitted actor's authoritative resources, without cloning
    /// creature targets, casts or cooldowns for party presentation.
    pub fn combat_vitals(&self, actor: u64) -> Option<Vitals> {
        self.players.get(&actor)?;
        let authority = self.combat.as_ref()?;
        let profile = authority.resources.as_ref()?;
        let state = authority.actors.get(&actor);
        let life = state.and_then(|a| a.life.as_ref());
        Vitals::new(
            if authority.lives.is_some() {
                life.map_or(0, |p| p.state.health())
            } else {
                profile.maximum_health()
            },
            life.map_or(profile.maximum_health(), |p| p.state.maximum_health()),
            state.and_then(|a| a.mana).map_or_else(
                || {
                    if authority.catalog.uses_momentum(None) {
                        0
                    } else {
                        profile.maximum_mana()
                    }
                },
                |m| m.current(),
            ),
            profile.maximum_mana(),
        )
    }
    /// Field interest uses the same live set for targeting, vitals and public
    /// attacks. Dead creatures can fill unused health slots only. The grid
    /// contains home positions, so always check distance to the current pose.
    // Only shared during publication, after stepping and before further commands.
    pub(crate) fn prepare_views(&mut self) {
        debug_assert!(self.frame_views.is_empty());
        if crate::optimise::enabled(crate::optimise::VIEW) && self.has_field() {
            self.frame_views = self
                .players
                .iter()
                .filter_map(|(&id, a)| self.compute_field_view_slots(a).map(|slots| (id, slots)))
                .collect();
        }
    }
    pub(crate) fn clear_views(&mut self) {
        self.frame_views.clear();
    }
    pub(super) fn field_view_slots(&self, actor: &super::Actor) -> Option<Vec<usize>> {
        self.frame_views
            .get(&actor.id.value())
            .cloned()
            .or_else(|| self.compute_field_view_slots(actor))
    }
    pub(super) fn compute_field_view_slots(&self, actor: &super::Actor) -> Option<Vec<usize>> {
        let limit = crate::targeting::MAX_TARGETS;
        if !self.has_field() || self.population_motion.len() <= limit {
            return None;
        }
        let focus = actor.position;
        let [x, _, z] = focus.metres();
        let retained = actor
            .selected_target
            .filter(|_| self.classic)
            .and_then(|key| self.population_slots.get(&key.entity.value()).copied());
        let mut candidates: Vec<_> = (0..self.field_start())
            .chain(self.nearby_field_slots(focus))
            .filter(|slot| Some(*slot) != retained)
            .chain(retained)
            .filter_map(|slot| {
                let (key, position, dead) = if let Some(combat) = &self.combat {
                    let c = combat.creatures.get(slot)?;
                    (c.key, c.position, c.current == 0)
                } else {
                    let motion = self.population_motion.get(slot)?;
                    (motion.key, motion.position(), false)
                };
                let selected = actor.selected_target == Some(key);
                if !(self.classic && selected || self.target_relevant(focus, position)) {
                    return None;
                }
                let [tx, _, tz] = position.metres();
                let distance = (tx - x).powi(2) + (tz - z).powi(2);
                Some((dead, !selected, distance, key.entity, slot))
            })
            .collect();
        if candidates.len() > limit {
            candidates.select_nth_unstable_by(limit, |a, b| {
                a.0.cmp(&b.0)
                    .then(a.1.cmp(&b.1))
                    .then(a.2.total_cmp(&b.2))
                    .then(a.3.cmp(&b.3))
            });
            candidates.truncate(limit);
        }
        candidates.sort_unstable_by_key(|entry| entry.3);
        Some(candidates.into_iter().map(|entry| entry.4).collect())
    }
    pub fn combat_snapshot(&self, actor: u64) -> Option<Snapshot> {
        let observer = self.players.get(&actor)?;
        let focus = observer.position;
        let authority = self.combat.as_ref()?;
        let state = authority.actors.get(&actor);
        let mut targets: Vec<_> = if let Some(slots) = self.field_view_slots(observer) {
            slots
                .into_iter()
                .map(|slot| authority.creatures[slot].clone())
                .collect()
        } else {
            authority
                .creatures
                .iter()
                .filter(|c| {
                    self.target_relevant(focus, c.position)
                        || (self.classic && observer.selected_target == Some(c.key))
                })
                .cloned()
                .collect()
        };
        if targets.len() > crate::targeting::MAX_TARGETS {
            let visible: std::collections::BTreeSet<_> = self
                .targeting_snapshot(actor)?
                .targets
                .into_iter()
                .map(|target| target.key.entity)
                .collect();
            let [x, _, z] = focus.metres();
            let priority = |target: &Health| {
                let [tx, _, tz] = target.position.metres();
                (
                    !visible.contains(&target.key.entity),
                    (x - tx).powi(2) + (z - tz).powi(2),
                    target.key.entity,
                )
            };
            targets.sort_by(|a, b| {
                let a = priority(a);
                let b = priority(b);
                a.0.cmp(&b.0).then(a.1.total_cmp(&b.1)).then(a.2.cmp(&b.2))
            });
            targets.truncate(crate::targeting::MAX_TARGETS);
        }
        targets.sort_by_key(|c| c.key.entity);
        Some(Snapshot {
            vitals: self.combat_vitals(actor),
            tick: self.tick,
            reply: state.and_then(|a| a.reply),
            cast: state.and_then(|a| a.cast.clone()),
            queued: state.and_then(|a| a.queued.clone()),
            gcd_until: state.map_or(0, |a| a.gcd_until),
            cooldowns: state.map_or_else(Vec::new, |a| {
                a.cooldowns
                    .iter()
                    .map(|(id, at)| (id.clone(), *at))
                    .collect()
            }),
            targets,
        })
    }
    pub(super) fn advance_combat(&mut self, before: BTreeMap<u64, GlobalPosition>) {
        if let Some(mut authority) = self.combat.take() {
            authority.advance(self, &before);
            self.combat = Some(authority);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use bevy::prelude::Vec3;
    use std::sync::Arc;
    #[test]
    fn actual_world_sight_rejects_a_wall_at_start_and_rechecks_it_at_completion() {
        let mut world = World::with_procedural([8000., 8000.], 1.).unwrap();
        let target = world.spawn_development_target([8008., 8000.]).unwrap();
        world
            .enable_combat(
                include_bytes!("../../../../content/gameplay/development-abilities.json"),
                100,
                1000,
            )
            .unwrap();
        let actor = world.join().unwrap();
        let position = world.global_position(actor).unwrap();
        let original = world
            .procedural
            .as_ref()
            .unwrap()
            .patch(position)
            .unwrap()
            .clone();
        assert!(world.client_ready(
            actor,
            &crate::wire::ChunkReady {
                version: crate::wire::VERSION,
                epoch: world.epoch(),
                sequence: 1,
                chunks: original.ids.iter().map(|id| [id.x, id.z]).collect()
            }
        ));
        let from = Vec3::from_array(original.frame.to_local(position).unwrap().metres());
        let to = Vec3::from_array(
            original
                .frame
                .to_local(world.targets[&target.entity.value()].position)
                .unwrap()
                .metres(),
        );
        let mut geometry = original.scene.colliders.clone();
        geometry.push(crate::physics::PlacedCollider {
            shape: avian3d::prelude::Collider::cuboid(0.1, 8., 16.),
            center: (from + to) / 2.,
            layer: crate::physics::SOLID,
        });
        let wall = Arc::new(crate::procedural::Patch {
            owner: original.owner,
            frame: original.frame,
            ids: original.ids.clone(),
            scene: crate::physics::StaticScene::new(geometry),
        });
        world
            .procedural
            .as_mut()
            .unwrap()
            .patches
            .insert(original.owner, wall.clone());
        let request = |world: &World, sequence| Request {
            epoch: world.epoch(),
            sequence,
            ability: ContentId::new("theia.dev.arcane-bolt").unwrap(),
            target,
        };
        assert_eq!(
            world.cast(actor, request(&world, 1)).reply.outcome,
            Outcome::Rejected(Reason::Obstructed)
        );
        world
            .procedural
            .as_mut()
            .unwrap()
            .patches
            .insert(original.owner, original.clone());
        assert!(matches!(
            world.cast(actor, request(&world, 2)).reply.outcome,
            Outcome::Started { .. }
        ));
        world
            .procedural
            .as_mut()
            .unwrap()
            .patches
            .insert(original.owner, wall);
        for _ in 0..30 {
            world.step();
        }
        assert!(matches!(
            world.combat_events(),
            [Event::Cancelled {
                reason: Reason::Obstructed,
                ..
            }]
        ));
        assert_eq!(
            world.combat_snapshot(actor).unwrap().targets[0].current,
            100
        );
    }
}

#[cfg(test)]
mod melee_tests;
#[cfg(test)]
mod outcome_tests;
#[cfg(test)]
mod projectile_tests;
