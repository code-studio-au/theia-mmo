//! Atomic admission of checked creature placements before players/combat.
//! Optional prepared pursuit reuses the ordinary AI and static-world controller.
pub mod authoring;
pub mod configuration;
pub(super) mod motion;
#[cfg(test)]
mod realm_tests;
#[cfg(test)]
mod wildlife_tests;
use super::{World, creatures::Definition};
use crate::{
    Result,
    navigation::spawn_preparation::Prepared,
    targeting::{Kind, MAX_POPULATION, Target},
};
use std::collections::BTreeMap;
use theia_core::{
    content::ContentId,
    coordinates::GlobalPosition,
    identity::{EntityId, EntityKey},
};

/// One resolved creature type and its authored group respawn policy.
/// Presentation/model resolution remains separate.
#[derive(Clone)]
pub struct Binding {
    definition: super::creatures::Definition,
    respawn_ms: u32,
    roaming: Vec<Vec<Vec<GlobalPosition>>>,
    escorts: std::collections::BTreeMap<ContentId, EscortPack>,
    wildlife: BTreeMap<usize, Wildlife>,
    ranks: BTreeMap<usize, Kind>,
    enemy_names: BTreeMap<Kind, String>,
    inputs: Option<[u8; 32]>,
    field_start: Option<usize>,
}

#[derive(Clone)]
struct Wildlife {
    kind: Kind,
    definition: Definition,
    respawn_ms: u32,
}

#[derive(Clone)]
pub(super) struct EscortPack {
    pub assist: theia_core::npc::Assist,
    pub slots: std::ops::Range<usize>,
    pub approaches: Vec<Vec<GlobalPosition>>,
}
impl Binding {
    pub fn new(
        requested: &theia_core::content::ContentId,
        definition: super::creatures::Definition,
        respawn_seconds: u32,
    ) -> Result<Self> {
        if definition.id() != requested {
            return Err("Population creature reference does not match its definition".into());
        }
        if !(1..=super::combat::MAX_RESPAWN_MS / 1000).contains(&respawn_seconds) {
            return Err("Population respawn delay must be 1..86400 seconds".into());
        }
        Ok(Self {
            definition,
            respawn_ms: respawn_seconds * 1000,
            roaming: Vec::new(),
            escorts: Default::default(),
            wildlife: BTreeMap::new(),
            ranks: BTreeMap::new(),
            enemy_names: BTreeMap::new(),
            inputs: None,
            field_start: None,
        })
    }
    pub fn definition(&self) -> &super::creatures::Definition {
        &self.definition
    }
    pub fn respawn_ms(&self) -> u32 {
        self.respawn_ms
    }
    pub fn profile_identity(&self, base: [u8; 32]) -> [u8; 32] {
        let routes = self.route_identity(base);
        self.inputs.map_or(routes, |inputs| {
            let population = configuration::published_identity(routes, inputs);
            // Observe the digests already computed at installation. Avoid
            // serializing every excursion again just to time startup.
            if std::env::var_os("THEIA_STARTUP_PROFILE").is_some() {
                println!(
                    "population_identity {}",
                    serde_json::json!({"inputs":inputs,"routes":routes,"population":population})
                );
            }
            population
        })
    }
    fn route_identity(&self, base: [u8; 32]) -> [u8; 32] {
        let mut bytes = b"theia-population-life-world-v1\0".to_vec();
        bytes.extend(self.definition.profile_identity(base));
        bytes.extend(self.respawn_ms.to_le_bytes());
        if !self.roaming.is_empty() {
            bytes.extend(b"roaming-v1");
            bytes.extend(
                serde_json::to_vec(
                    &self
                        .roaming
                        .iter()
                        .map(|routes| {
                            routes
                                .iter()
                                .map(|route| route.iter().map(|p| p.metres()).collect::<Vec<_>>())
                                .collect::<Vec<_>>()
                        })
                        .collect::<Vec<_>>(),
                )
                .expect("checked roaming positions"),
            );
        }
        for (&slot, wildlife) in &self.wildlife {
            bytes.extend(b"wildlife-v1");
            bytes.extend((slot as u64).to_le_bytes());
            bytes.extend(wildlife.definition.identity());
            bytes.extend(wildlife.respawn_ms.to_le_bytes());
        }
        for (&slot, rank) in &self.ranks {
            bytes.extend(b"creature-rank-v2");
            bytes.extend((slot as u64).to_le_bytes());
            bytes.extend(rank.encode());
        }
        for (kind, name) in &self.enemy_names {
            bytes.extend(b"enemy-name-v1");
            bytes.extend(kind.encode());
            bytes.extend((name.len() as u64).to_le_bytes());
            bytes.extend(name.as_bytes());
        }
        crate::terrain::sha256(&bytes)
    }
}

/// Neighbourhood is in global metres. Dormancy is reserved for distant,
/// unengaged actors and never interrupts return, attack or death handling.
pub(super) fn nearby(a: GlobalPosition, b: GlobalPosition) -> bool {
    let [ax, _, az] = a.metres();
    let [bx, _, bz] = b.metres();
    (ax - bx).powi(2) + (az - bz).powi(2) <= 160_f64.powi(2)
}

#[derive(Default)]
pub(super) struct Scratch {
    threats: Vec<GlobalPosition>,
    neighbours: Vec<(EntityKey, GlobalPosition)>,
    wildlife: Vec<usize>,
}
struct Window {
    used: bool,
    slots: Vec<usize>,
}
/// Spawn indices stay stable across respawns. The search margin includes
/// movement away from home, so dormant creatures never need a per-tick scan.
pub(super) struct Field {
    windows: BTreeMap<[i32; 4], Window>,
    start: usize,
    cells: BTreeMap<(i32, i32), Vec<usize>>,
    awake: Vec<usize>,
}
impl Field {
    fn cell(metres: f64) -> i32 {
        (metres / 64.).floor() as i32
    }
    pub(in crate::simulation) fn new(start: usize, points: &[GlobalPosition]) -> Self {
        let mut cells = BTreeMap::<_, Vec<_>>::new();
        for (slot, home) in points.iter().enumerate().skip(start) {
            let [x, _, z] = home.metres();
            cells
                .entry((Self::cell(x), Self::cell(z)))
                .or_default()
                .push(slot);
        }
        Self {
            start,
            cells,
            awake: Vec::new(),
            windows: BTreeMap::new(),
        }
    }
    fn bounds(at: GlobalPosition) -> [i32; 4] {
        let [x, _, z] = at.metres();
        [
            Self::cell(x - 288.),
            Self::cell(x + 288.),
            Self::cell(z - 288.),
            Self::cell(z + 288.),
        ]
    }
    fn near(&self, at: GlobalPosition) -> impl Iterator<Item = usize> + '_ {
        let key = Self::bounds(at);
        let cached = self.windows.get(&key).map(|window| &window.slots);
        cached.into_iter().flatten().copied().chain(
            cached
                .is_none()
                .then_some(key)
                .into_iter()
                .flat_map(|k| self.scan(k)),
        )
    }
    fn scan(&self, [x0, x1, z0, z1]: [i32; 4]) -> impl Iterator<Item = usize> + '_ {
        (x0..=x1).flat_map(move |cx| {
            self.cells
                .range((cx, z0)..=(cx, z1))
                .flat_map(|(_, slots)| slots.iter().copied())
        })
    }
}

impl World {
    pub(crate) fn field_start(&self) -> usize {
        self.field
            .as_ref()
            .map_or(self.population_slots.len(), |f| f.start)
    }
    pub(crate) fn has_field(&self) -> bool {
        self.field.is_some()
    }
    pub(crate) fn nearby_field_slots(
        &self,
        at: GlobalPosition,
    ) -> impl Iterator<Item = usize> + '_ {
        self.field.iter().flat_map(move |field| field.near(at))
    }
    pub(super) fn awake_field_slots(&self) -> impl Iterator<Item = usize> + '_ {
        self.field
            .iter()
            .flat_map(|field| field.awake.iter().copied())
    }
    pub(super) fn awake_population_slots(&self, count: usize) -> impl Iterator<Item = usize> + '_ {
        (0..self.field.as_ref().map_or(count, |f| f.start)).chain(self.awake_field_slots())
    }
    fn wake_population(&mut self, combat: &super::combat::Authority) {
        let Some(field) = self.field.as_mut() else {
            return;
        };
        // Only immutable home candidates are cached. Retain at most one window per player.
        if crate::optimise::enabled(crate::optimise::WINDOW) {
            for player in self.players.values() {
                let k = Field::bounds(player.position);
                if let Some(window) = field.windows.get_mut(&k) {
                    window.used = true;
                } else {
                    let slots = field.scan(k).collect();
                    field.windows.insert(k, Window { used: true, slots });
                }
            }
            field
                .windows
                .retain(|_, window| std::mem::take(&mut window.used));
        }
        let mut awake = std::mem::take(&mut field.awake);
        awake.clear();
        for player in self.players.values() {
            let [x, _, z] = player.position.metres();
            awake.extend(field.near(player.position).filter(|&slot| {
                let [cx, _, cz] = self.population_motion[slot].position().metres();
                (cx - x).powi(2) + (cz - z).powi(2) <= 100_f64.powi(2)
            }));
        }
        // Threat, reset and return must continue even if the last observer
        // disconnects, dies or teleports to another zone mid-fight.
        awake.extend(
            combat
                .engaged_field_lives()
                .filter_map(|npc| self.population_slots.get(&npc.entity.value()).copied()),
        );
        awake.sort_unstable();
        awake.dedup();
        field.awake = awake;
    }
    pub(super) fn population_actor(&self, key: EntityKey) -> Option<&motion::Actor> {
        let slot = *self.population_slots.get(&key.entity.value())?;
        self.population_motion
            .get(slot)
            .filter(|actor| actor.key == key)
    }

    pub(super) fn awake_near(&self, position: GlobalPosition) -> bool {
        self.population_slots.len() <= crate::targeting::MAX_TARGETS
            || self.players.values().any(|p| nearby(p.position, position))
    }

    pub(crate) fn creature_kind(&self, key: EntityKey) -> Kind {
        self.targets
            .get(&key.entity.value())
            .filter(|t| t.key == key)
            .map(|t| t.kind)
            .or_else(|| self.population_actor(key).map(|actor| actor.kind))
            .unwrap_or_default()
    }

    pub(super) fn wildlife_keys(&self) -> impl Iterator<Item = EntityKey> + '_ {
        self.population_binding
            .iter()
            .flat_map(|binding| {
                binding
                    .wildlife
                    .range(..self.field_start())
                    .map(|(&slot, _)| slot)
            })
            .chain(
                self.awake_field_slots()
                    .filter(|&slot| self.population_motion[slot].kind.wildlife_id().is_some()),
            )
            .filter_map(|slot| self.population_motion.get(slot).map(|p| p.key))
    }
    pub(super) fn wildlife_respawn_ms(&self, key: EntityKey) -> Option<u32> {
        let slot = *self.population_slots.get(&key.entity.value())?;
        self.population_actor(key)?;
        self.population_binding
            .as_ref()?
            .wildlife
            .get(&slot)
            .map(|a| a.respawn_ms)
    }

    fn population_definition(&self, key: EntityKey) -> Option<&Definition> {
        let binding = self.population_binding.as_ref()?;
        let wildlife = self
            .population_slots
            .get(&key.entity.value())
            .and_then(|slot| binding.wildlife.get(slot));
        Some(wildlife.map_or(binding.definition(), |entry| &entry.definition))
    }

    pub(super) fn escort_pack(&self, npc: &ContentId) -> Option<&EscortPack> {
        self.population_binding.as_ref()?.escorts.get(npc)
    }

    pub(super) fn escort_wolf(&self, slot: usize) -> Option<EntityKey> {
        self.population_motion.get(slot).map(|actor| actor.key)
    }
    /// Content references are type IDs, independent of live/dead actor instances.
    pub(super) fn has_creature_definition(&self, id: &theia_core::content::ContentId) -> bool {
        self.patrol
            .as_ref()
            .is_some_and(|patrol| patrol.definition() == id)
            || self.population_binding.as_ref().is_some_and(|binding| {
                binding.definition().id() == id
                    || binding.wildlife.values().any(|a| a.definition.id() == id)
                    || binding
                        .enemy_names
                        .keys()
                        .any(|kind| kind.enemy_id() == Some(id.as_str()))
            })
    }
    /// Group selectors are journal-only. Admission requires an authored,
    /// installed hostile, even if a supplemental field home shares its model.
    pub(super) fn has_quest_creature(&self, id: &ContentId) -> bool {
        let Some(group) = theia_core::quests::catalog::foe::group(id) else {
            return self.has_creature_definition(id);
        };
        self.population_motion.iter().take(self.field_start()).any(|actor| {
            matches!(actor.kind, Kind::Enemy { group: original, .. } if original == group.get())
        })
    }
    /// A field wanderer borrows the template's group ID but does not inhabit
    /// that camp. Resolve the original slot and exact incarnation on death.
    pub(crate) fn quest_kill_group(&self, key: EntityKey) -> Option<std::num::NonZeroU64> {
        let slot = *self.population_slots.get(&key.entity.value())?;
        if slot >= self.field_start() {
            return None;
        }
        let Kind::Enemy { group, .. } = self.population_actor(key)?.kind else {
            return None;
        };
        std::num::NonZeroU64::new(group)
    }
    /// A wolf, another hostile and a named boss may share combat behavior
    /// without crediting one another's quests, loot or XP.
    pub(super) fn kill_definition(&self, key: EntityKey) -> Option<ContentId> {
        let definition = self.combat_creature_definition(key)?;
        Some(
            self.creature_kind(key)
                .enemy_id()
                .and_then(ContentId::new)
                .unwrap_or_else(|| definition.id().clone()),
        )
    }
    /// Resolve trusted combat facts even after targetability ends on death.
    /// Retired lives after respawn, unbound targets and player IDs do not resolve.
    pub(super) fn combat_creature_definition(
        &self,
        key: EntityKey,
    ) -> Option<&super::creatures::Definition> {
        if !self.has_combat_incarnation(key) {
            return None;
        }
        if let Some(patrol) = self.patrol.as_ref().filter(|p| p.key == key) {
            return Some(patrol.profile().definition());
        }
        self.population_definition(key)
    }
    /// Exact live creature orientation. Stationary definitions spawn facing -Z;
    /// pursuing creatures face their movement or their own current attack target.
    pub fn creature_facing(&self, key: EntityKey) -> Option<theia_core::facing::Facing> {
        self.creature_definition(key)?;
        if self.patrol.is_some() {
            self.patrol_facing(key)
        } else {
            self.population.as_ref()?;
            Some(
                self.population_actor(key)
                    .map_or_else(theia_core::facing::Facing::default, |p| p.facing),
            )
        }
    }
    /// Publish stationary definitions. Pursuing definitions must use the
    /// prepared-navigation installer rather than silently losing their behavior.
    pub fn enable_defined_population(
        &mut self,
        prepared: Prepared,
        binding: Binding,
    ) -> Result<Vec<EntityKey>> {
        if binding.definition().aggro().is_some() || !binding.wildlife.is_empty() {
            return Err("Aggressive population requires prepared pursuit navigation".into());
        }
        let keys = self.enable_prepared_population(prepared)?;
        self.population_identity = self
            .population_identity
            .map(|base| binding.profile_identity(base));
        self.population_binding = Some(binding);
        Ok(keys)
    }
    /// Prepare all collision bodies and one shared worker before publishing actors.
    /// Matching player-life installation subsequently binds the ordinary AI policy.
    pub fn enable_navigating_population(
        &mut self,
        prepared: Prepared,
        binding: Binding,
        worker: crate::navigation::worker::Worker,
    ) -> Result<Vec<EntityKey>> {
        if binding.definition().aggro().is_none()
            || worker.navigation() != prepared.navigation_identity()
        {
            return Err("Population pursuit requires matching settings and navigation".into());
        }
        let mut motion = Vec::with_capacity(prepared.points().len());
        let patches: BTreeMap<_, _> = prepared.patches().iter().map(|p| (p.owner, p)).collect();
        let field = binding
            .field_start
            .map(|start| Field::new(start, prepared.points()));
        for (index, feet) in prepared.points().iter().enumerate() {
            let owner = crate::procedural::owner(*feet).ok_or("Invalid population patch owner")?;
            let patch = patches
                .get(&owner)
                .copied()
                .ok_or("Missing prepared population collision")?
                .clone();
            let mut position = feet.metres();
            position[1] += f64::from(crate::world::PAWN_Y);
            let key = EntityKey {
                epoch: self.epoch,
                entity: EntityId::new(
                    self.next_id
                        .checked_add(index as u64 + 1)
                        .ok_or("Population IDs exhausted")?,
                )
                .ok_or("Invalid population ID")?,
            };
            motion.push(
                motion::Actor::new(
                    key,
                    GlobalPosition::new(position).ok_or("Invalid population position")?,
                    patch,
                    binding.roaming.get(index).cloned().unwrap_or_default(),
                )?
                .with_kind(binding.wildlife.get(&index).map_or_else(
                    || binding.ranks.get(&index).copied().unwrap_or_default(),
                    |a| a.kind,
                )),
            );
        }
        let keys = self.enable_prepared_population(prepared)?;
        self.population_identity = self
            .population_identity
            .map(|base| binding.profile_identity(base));
        self.population_binding = Some(binding);
        self.population_slots = motion
            .iter()
            .enumerate()
            .map(|(slot, actor)| (actor.key.entity.value(), slot))
            .collect();
        self.population_motion = motion;
        self.field = field;
        for actor in &self.population_motion {
            self.targets
                .get_mut(&actor.key.entity.value())
                .expect("Prepared target")
                .kind = actor.kind;
        }
        self.population_navigation = Some(worker);
        Ok(keys)
    }
    pub(super) fn advance_population_pursuit(&mut self) {
        if self.population_motion.is_empty() {
            return;
        }
        let Some(mut combat) = self.combat.take() else {
            return;
        };
        self.wake_population(&combat);
        let directives = combat.advance_population_pursuit(self);
        let mut scratch = std::mem::take(&mut self.population_scratch);
        let Scratch {
            threats,
            neighbours,
            wildlife,
        } = &mut scratch;
        threats.clear();
        neighbours.clear();
        wildlife.clear();
        if self
            .population_binding
            .as_ref()
            .is_some_and(|binding| !binding.wildlife.is_empty())
        {
            threats.extend(
                self.players
                    .iter()
                    .filter(|&(&id, _)| combat.player_alive(id))
                    .map(|(_, actor)| actor.position)
                    .chain(
                        self.awake_population_slots(self.population_motion.len())
                            .map(|slot| &self.population_motion[slot])
                            .filter(|actor| {
                                actor.kind.hunts_wildlife()
                                    && self.targets.contains_key(&actor.key.entity.value())
                                    && self.awake_near(actor.position())
                            })
                            .map(motion::Actor::position),
                    ),
            );
        }
        self.combat = Some(combat);
        neighbours.extend(directives.iter().filter_map(|(key, directive)| {
            matches!(
                directive.mode,
                theia_core::pursuit::Mode::Chase | theia_core::pursuit::Mode::Attack
            )
            .then(|| {
                self.population_actor(*key)
                    .map(|actor| (*key, actor.position()))
            })
            .flatten()
        }));
        let mut actors = std::mem::take(&mut self.population_motion);
        for (key, directive) in directives {
            if let Some(&slot) = self.population_slots.get(&key.entity.value()) {
                actors[slot].advance(self, directive, neighbours);
            }
        }
        if let Some(binding) = self.population_binding.as_ref() {
            wildlife.extend(
                binding
                    .wildlife
                    .range(..self.field_start())
                    .map(|(&slot, _)| slot)
                    .chain(
                        self.awake_field_slots()
                            .filter(|slot| binding.wildlife.contains_key(slot)),
                    ),
            );
            for &slot in wildlife.iter() {
                let actor = &mut actors[slot];
                if self.targets.contains_key(&actor.key.entity.value())
                    && self.awake_near(actor.position())
                {
                    let directive = actor.wildlife_directive(threats);
                    actor.advance(self, directive, &[]);
                }
            }
        }
        if crate::optimise::enabled(crate::optimise::SCRATCH) {
            self.population_scratch = scratch;
        }
        self.population_motion = actors;
    }
    pub(super) fn population_respawn(
        &mut self,
        previous: EntityKey,
        next: EntityKey,
    ) -> Option<GlobalPosition> {
        self.population_actor(previous)?;
        let slot = self.population_slots.remove(&previous.entity.value())?;
        self.population_slots.insert(next.entity.value(), slot);
        Some(self.population_motion[slot].respawn(next))
    }
    /// Definition for an exact live actor incarnation, independent of its route.
    /// Unbound development targets and retired incarnations return None.
    pub fn creature_definition(&self, key: EntityKey) -> Option<&super::creatures::Definition> {
        if self
            .targets
            .get(&key.entity.value())
            .is_none_or(|t| t.key != key)
        {
            return None;
        }
        if let Some(patrol) = self.patrol.as_ref().filter(|p| p.key == key) {
            return Some(patrol.profile().definition());
        }
        self.population_definition(key)
    }
    /// Consume complete navigation/collision preparation. No file I/O, collision
    /// construction or navigation search occurs here or in the fixed step.
    /// Existing combat installs health and respawn timing afterward.
    pub fn enable_prepared_population(&mut self, prepared: Prepared) -> Result<Vec<EntityKey>> {
        if self.tick != 0
            || !self.players.is_empty()
            || self.combat.is_some()
            || self.patrol.is_some()
            || self.population.is_some()
            || !self.targets.is_empty()
            || prepared.points().is_empty()
            || prepared.points().len() > MAX_POPULATION
        {
            return Err(format!("Population requires inactive empty targeting world and at most {MAX_POPULATION} checked points").into());
        }
        let runtime = self
            .procedural
            .as_ref()
            .ok_or("Population requires authored terrain")?;
        if runtime.source.identity() != prepared.source_identity() {
            return Err("Population prepared for another world".into());
        }
        let next_id = self
            .next_id
            .checked_add(prepared.points().len() as u64)
            .ok_or("Population entity identities exhausted")?;
        let targets = prepared
            .points()
            .iter()
            .enumerate()
            .map(|(index, feet)| {
                let mut position = feet.metres();
                position[1] += f64::from(crate::world::PAWN_Y);
                Ok(Target {
                    key: EntityKey {
                        epoch: self.epoch,
                        entity: EntityId::new(self.next_id + index as u64 + 1).unwrap(),
                    },
                    position: GlobalPosition::new(position)
                        .ok_or("Invalid population body position")?,
                    kind: Kind::Creature,
                })
            })
            .collect::<Result<Vec<_>>>()?;
        // All fallible admission checks precede publication of any patch or actor.
        let runtime = self.procedural.as_mut().unwrap();
        for patch in prepared.patches() {
            if runtime.patches.insert(patch.owner, patch.clone()).is_some() {
                runtime.retired = runtime.retired.saturating_add(1);
            }
            runtime.generated = runtime.generated.saturating_add(1);
        }
        let keys = targets.iter().map(|t| t.key).collect();
        for target in targets {
            self.targets.insert(target.key.entity.value(), target);
        }
        self.next_id = next_id;
        self.targeting_enabled = true;
        // The immutable population and its reviewed routes never change
        // with a live incarnation. Do not re-serialize all routes on each
        // progression or membership identity check.
        self.population_identity = Some(prepared.profile_identity(
            crate::targeting::profile_identity(prepared.source_identity()),
        ));
        let mut homes = std::collections::BTreeSet::new();
        self.population_demand = prepared
            .points()
            .iter()
            .copied()
            .filter(|point| homes.insert(crate::procedural::owner(*point)))
            // Preserve ordinary streaming for any home without its own patch.
            .filter(|point| !runtime.pin_population_home(*point))
            .collect();
        self.population = Some(prepared);
        Ok(keys)
    }
}
