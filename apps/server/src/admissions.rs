//! Account-owned reservations and final-pose retirement. All synchronous work is
//! bounded by eight slots; only `flush` publishes to the asynchronous SQL owner.
#[path = "admissions/inventory.rs"]
mod inventory;
#[path = "admissions/progression.rs"]
mod progression;
#[path = "admissions/quest_items.rs"]
mod quest_items;
use ring::rand::{SecureRandom, SystemRandom};
use std::{
    fmt,
    sync::{Arc, Mutex, MutexGuard},
    time::{Duration, Instant},
};
use subtle::ConstantTimeEq;
use theia_auth::{SessionAuthorization, Sessions};
use theia_core::{coordinates::GlobalPosition, identity::EntityKey};
use theia_network::{
    Result,
    renet_runtime::{
        AccountAdmissions, AdmissionLease, IssuedTicket, PlayerAdmission, TicketIssuer,
    },
    wire::MAX_PLAYERS,
};
use theia_persistence::{Binding, OwnerId, Publisher, SavedCharacter, WorkerStatus};

const TICKET_SECONDS: u64 = 20;
const TAG: &[u8; 8] = b"THEIA-A1";
type AccountSessions = Arc<Mutex<Sessions<OwnerId>>>;
#[derive(Clone, Copy, Debug)]
pub enum Error {
    Unauthorized,
    Conflict,
    HostedJoinExpired,
    Busy,
    Unavailable,
}
impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(match self {
            Self::Unauthorized => "Account authorization required",
            Self::Conflict => "Account or character already reserved",
            Self::HostedJoinExpired => "Join reservation expired; launch the game again",
            Self::Busy => "Game admission capacity reached",
            Self::Unavailable => "Game admission unavailable",
        })
    }
}
impl std::error::Error for Error {}
type GateResult<T> = std::result::Result<T, Error>;
#[derive(Clone, Copy, PartialEq, Eq)]
enum Phase {
    Selecting,
    Reserved,
    Consumed,
    Active,
    Retiring,
}
struct Entry {
    display_name: Option<theia_core::character_name::CharacterName>,
    appearance: theia_core::appearance::Appearance,
    progression: Option<progression::Session>,
    inventory: Option<inventory::Session>,
    generation: u64,
    binding: Binding,
    hosted_join: Option<HostedJoin>,
    context: SessionAuthorization<OwnerId>,
    deadline: Instant,
    phase: Phase,
    nonce: [u8; 32],
    saved: Option<SavedCharacter>,
    actor: Option<EntityKey>,
    tick: u64,
    version: u64,
    queued: Option<(u64, u64)>, // exact pose version and SQL mailbox generation
}
impl Default for State {
    fn default() -> Self {
        Self {
            slots: std::array::from_fn(|_| None),
            generation: 0,
            sequence: 0,
            failed: false,
            draining: false,
            hosted_joins: Default::default(),
            hosted_snapshot_at: 0,
        }
    }
}
struct State {
    slots: [Option<Entry>; MAX_PLAYERS],
    generation: u64,
    sequence: u64,
    failed: bool,
    draining: bool,
    hosted_joins: std::collections::BTreeMap<OwnerId, HostedJoin>,
    hosted_snapshot_at: u64,
}

#[derive(Clone, serde::Serialize)]
pub(crate) struct HostedJoin {
    pub id: String,
    pub subject: String,
}
impl State {
    fn register_hosted_join(
        &mut self,
        owner: OwnerId,
        join: HostedJoin,
        snapshot_at: u64,
        allows: impl Fn(&HostedJoin) -> bool,
    ) -> GateResult<()> {
        if self.draining {
            return Err(Error::Busy);
        }
        // A delayed request must not prune leases learned from a newer snapshot.
        if snapshot_at < self.hosted_snapshot_at || !allows(&join) {
            return Err(Error::HostedJoinExpired);
        }
        self.hosted_snapshot_at = snapshot_at;
        self.hosted_joins.retain(|_, pending| allows(pending));
        if !self.hosted_joins.contains_key(&owner) && self.hosted_joins.len() >= MAX_PLAYERS {
            return Err(Error::Busy);
        }
        self.hosted_joins.insert(owner, join);
        Ok(())
    }
}

pub(crate) struct LifecycleStatus {
    pub players: usize,
    pub occupied: bool,
    pub admitted: Vec<HostedJoin>,
    pub draining: bool,
}
pub struct GameAdmissions {
    progression: Option<progression::Config>,
    inventory: Option<inventory::Config>,
    state: Mutex<State>,
    sessions: AccountSessions,
    issuer: TicketIssuer,
    world: [u8; 32],
}
/// Held across character SELECT so concurrent requests cannot read an old pose
/// before a previous admission's retirement commit. Cancellation frees the slot.
pub struct Reservation {
    gate: Arc<GameAdmissions>,
    slot: usize,
    generation: u64,
    armed: bool,
}
struct Lease {
    gate: Arc<GameAdmissions>,
    slot: usize,
    generation: u64,
}
impl GameAdmissions {
    pub(crate) fn new(
        sessions: AccountSessions,
        issuer: TicketIssuer,
        world: [u8; 32],
    ) -> Arc<Self> {
        Arc::new(Self {
            progression: None,
            inventory: None,
            state: Mutex::new(State::default()),
            sessions,
            issuer,
            world,
        })
    }
    pub(crate) fn new_inventory(
        sessions: AccountSessions,
        issuer: TicketIssuer,
        world: [u8; 32],
        profile: theia_persistence::InventoryCatalog,
        publisher: Publisher,
    ) -> Result<Arc<Self>> {
        let config = inventory::Config::new(profile, publisher)?;
        let mut gate = Self::new(sessions, issuer, world);
        Arc::get_mut(&mut gate)
            .expect("Unshared new gate")
            .inventory = Some(config);
        Ok(gate)
    }
    pub(crate) fn new_rewards(
        sessions: AccountSessions,
        issuer: TicketIssuer,
        world: [u8; 32],
        rewards: theia_persistence::RewardCatalog,
        wire: Arc<theia_network::reward_wire::Profile>,
        publisher: Publisher,
    ) -> Result<Arc<Self>> {
        let mut config =
            inventory::Config::new(rewards.items().clone(), publisher)?.with_rewards(rewards)?;
        config.set_reward_wire(wire)?;
        let mut gate = Self::new(sessions, issuer, world);
        Arc::get_mut(&mut gate)
            .expect("Unshared new gate")
            .inventory = Some(config);
        Ok(gate)
    }
    pub(crate) fn with_progression(
        gate: &mut Arc<Self>,
        profile: theia_persistence::ProgressionCatalog,
        wire: Arc<theia_network::progression_wire::Profile>,
        publisher: Publisher,
    ) -> Result<()> {
        Arc::get_mut(gate)
            .ok_or("XP configuration requires unshared admission gate")?
            .progression = Some(progression::Config::new(profile, wire, publisher)?);
        Ok(())
    }
    pub(crate) fn with_vendor(
        gate: &mut Arc<Self>,
        profile: theia_persistence::VendorCatalog,
        wire: Arc<theia_network::vendor_wire::Profile>,
    ) -> Result<()> {
        Arc::get_mut(gate)
            .ok_or("Vendor configuration requires unshared gate")?
            .inventory
            .as_mut()
            .ok_or("Vendor requires item owner")?
            .set_vendor(profile, wire)
    }
    pub(crate) fn progression_catalog(&self) -> Option<&theia_persistence::ProgressionCatalog> {
        self.progression.as_ref().map(progression::Config::catalog)
    }
    pub(crate) fn with_quest(
        gate: &mut Arc<Self>,
        profile: theia_persistence::QuestCatalog,
        wire: Arc<theia_network::quest_wire::Profile>,
    ) -> Result<()> {
        Arc::get_mut(gate)
            .ok_or("Objective configuration requires unshared admission gate")?
            .progression
            .as_mut()
            .ok_or("Objectives require progression owner")?
            .set_quest(profile, wire)
    }
    pub(crate) fn with_quest_journal(
        gate: &mut Arc<Self>,
        profile: theia_persistence::QuestJournalCatalog,
    ) -> Result<()> {
        if profile.documents().is_some() {
            return Err("Document journal owner is not installed".into());
        }
        Self::install_quest_journal(gate, profile, None, false)
    }
    pub(crate) fn with_document_quest_journal(
        gate: &mut Arc<Self>,
        profile: theia_persistence::QuestJournalCatalog,
        documents: Arc<theia_network::documents::Profile>,
    ) -> Result<()> {
        if profile
            .documents()
            .is_none_or(|d| d.hash() != documents.hash())
        {
            return Err("Document owner profile mismatch".into());
        }
        Self::install_quest_journal(gate, profile, Some(documents), false)
    }
    /// Explicit fixed-reward ownership after exact stored/wire policy agreement.
    /// Normal journal constructors remain closed to reward-bearing profiles.
    pub(crate) fn with_item_reward_quest_journal(
        gate: &mut Arc<Self>,
        profile: theia_persistence::QuestJournalCatalog,
        wire: Arc<theia_network::quest_journal::Profile>,
    ) -> Result<()> {
        if profile.item_rewards().is_none()
            || wire.item_rewards().is_none()
            || profile.hash() != wire.hash()
        {
            return Err("Quest item reward owner requires exact stored/wire policy".into());
        }
        let documents = wire.documents().cloned().map(Arc::new);
        Self::install_quest_journal(gate, profile, documents, true)
    }
    fn install_quest_journal(
        gate: &mut Arc<Self>,
        profile: theia_persistence::QuestJournalCatalog,
        documents: Option<Arc<theia_network::documents::Profile>>,
        item_reward_mode: bool,
    ) -> Result<()> {
        if profile.item_rewards().is_some() != item_reward_mode {
            return Err("Quest item reward owner is not installed".into());
        }
        let gate = Arc::get_mut(gate).ok_or("Journal configuration requires unshared gate")?;
        if let Some(items) = profile.inventory() {
            let inventory = gate
                .inventory
                .as_mut()
                .ok_or("Item journal requires inventory owner")?;
            if inventory.profile_hash() != items.hash() {
                return Err("Item journal/inventory profile mismatch".into());
            }
            inventory.set_journal(profile.clone(), documents, item_reward_mode)?;
        }
        gate.progression
            .as_mut()
            .ok_or("Journal requires progression owner")?
            .set_journal(profile)
    }
    /// Explicit conditional adoption after exact item-journal installation.
    pub(crate) fn with_quest_loot(
        gate: &mut Arc<Self>,
        profile: theia_persistence::RewardCatalog,
        wire: Arc<theia_network::reward_wire::Profile>,
    ) -> Result<()> {
        let gate = Arc::get_mut(gate).ok_or("Quest loot requires unshared gate")?;
        if profile.hash() != wire.hash()
            || wire.quest_journal_hash().is_none()
            || gate.progression.as_ref().and_then(|p| p.journal_hash()) != wire.quest_journal_hash()
        {
            return Err("Quest loot store/wire/owner binding mismatch".into());
        }
        let inventory = gate
            .inventory
            .as_mut()
            .ok_or("Quest loot requires inventory")?;
        inventory.set_quest_loot(profile)?;
        inventory.set_reward_wire(wire)
    }
    pub(crate) fn with_quest_lifecycle(
        gate: &mut Arc<Self>,
        profile: theia_persistence::QuestLifecycleCatalog,
        wire: Arc<theia_network::quest_lifecycle_wire::Profile>,
    ) -> Result<()> {
        Arc::get_mut(gate)
            .ok_or("Explicit quest configuration requires unshared admission gate")?
            .progression
            .as_mut()
            .ok_or("Explicit quests require progression owner")?
            .set_lifecycle(profile, wire)
    }
    fn lock(&self) -> GateResult<MutexGuard<'_, State>> {
        let state = self.state.lock().map_err(|_| Error::Unavailable)?;
        if state.failed {
            return Err(Error::Unavailable);
        }
        Ok(state)
    }
    fn authorized(&self, entry: &Entry) -> GateResult<bool> {
        let mut sessions = self.sessions.lock().map_err(|_| Error::Unavailable)?;
        Ok(sessions.validate(&entry.context).is_ok())
    }
    fn prune(&self, state: &mut State) -> GateResult<()> {
        for slot in &mut state.slots {
            if let Some(entry) = slot.as_ref()
                && matches!(entry.phase, Phase::Selecting | Phase::Reserved)
                && (Instant::now() >= entry.deadline || !self.authorized(entry)?)
            {
                *slot = None;
            }
        }
        Ok(())
    }
    pub fn reserve(
        self: &Arc<Self>,
        context: SessionAuthorization<OwnerId>,
        binding: Binding,
    ) -> GateResult<Reservation> {
        self.reserve_with_join(context, binding, None)
    }
    pub(crate) fn reserve_hosted(
        self: &Arc<Self>,
        context: SessionAuthorization<OwnerId>,
        binding: Binding,
        allows: impl Fn(&HostedJoin) -> bool,
    ) -> GateResult<Reservation> {
        self.reserve_with_join(context, binding, Some(&allows))
    }
    fn reserve_with_join(
        self: &Arc<Self>,
        context: SessionAuthorization<OwnerId>,
        binding: Binding,
        allows: Option<&dyn Fn(&HostedJoin) -> bool>,
    ) -> GateResult<Reservation> {
        let mut state = self.lock()?;
        self.prune(&mut state)?;
        if state.draining {
            return Err(Error::Unavailable);
        }
        if self
            .sessions
            .lock()
            .map_err(|_| Error::Unavailable)?
            .validate(&context)
            .ok()
            != Some(binding.owner)
        {
            return Err(Error::Unauthorized);
        }
        if state
            .slots
            .iter()
            .flatten()
            .any(|e| e.binding.owner == binding.owner || e.binding.character == binding.character)
        {
            return Err(Error::Conflict);
        }
        let hosted_join = allows
            .map(|allows| {
                state
                    .hosted_joins
                    .get(&binding.owner)
                    .filter(|join| allows(join))
                    .cloned()
                    .ok_or(Error::HostedJoinExpired)
            })
            .transpose()?;
        let slot = state
            .slots
            .iter()
            .position(Option::is_none)
            .ok_or(Error::Busy)?;
        let generation = state.generation.checked_add(1).ok_or(Error::Unavailable)?;
        let mut nonce = [0; 32];
        SystemRandom::new()
            .fill(&mut nonce)
            .map_err(|_| Error::Unavailable)?;
        state.generation = generation;
        state.slots[slot] = Some(Entry {
            display_name: None,
            appearance: Default::default(),
            progression: None,
            inventory: None,
            generation,
            binding,
            hosted_join,
            context,
            deadline: Instant::now() + Duration::from_secs(10),
            phase: Phase::Selecting,
            nonce,
            saved: None,
            actor: None,
            tick: 0,
            version: 0,
            queued: None,
        });
        Ok(Reservation {
            gate: self.clone(),
            slot,
            generation,
            armed: true,
        })
    }
    /// Called by the async owner outside the simulation. Every pending final pose
    /// stays in every superseding batch until its exact version is committed.
    pub fn flush(&self, publisher: &Publisher, status: &WorkerStatus) -> GateResult<usize> {
        let mut state = self.lock()?;
        if status.failed || status.stale_records != 0 {
            state.failed = true;
            return Err(Error::Unavailable);
        }
        self.prune(&mut state)?;
        for slot in &mut state.slots {
            let release = slot.as_ref().is_some_and(|entry| {
                entry.phase == Phase::Retiring
                    && entry.inventory.as_ref().is_none_or(|s| s.finished())
                    && entry.progression.as_ref().is_none_or(|s| s.finished())
                    && (entry.actor.is_none()
                        || entry.queued.is_some_and(|(version, generation)| {
                            version == entry.version && generation <= status.completed_generation
                        }))
            });
            if release {
                *slot = None;
            }
        }
        let dirty = state.slots.iter().flatten().any(|entry| {
            entry.actor.is_some()
                && entry
                    .queued
                    .is_none_or(|(version, _)| version != entry.version)
        });
        if dirty {
            state.sequence = state
                .sequence
                .checked_add(1)
                .filter(|n| *n <= i64::MAX as u64)
                .ok_or(Error::Unavailable)?;
            let sequence = state.sequence;
            let records: Vec<_> = state
                .slots
                .iter_mut()
                .flatten()
                .filter(|entry| entry.actor.is_some())
                .map(|entry| {
                    let saved = entry
                        .saved
                        .as_mut()
                        .expect("Joined entries have a selected record");
                    saved.sequence = sequence;
                    *saved
                })
                .collect();
            let generation = publisher.publish(&records).map_err(|_| {
                state.failed = true;
                Error::Unavailable
            })?;
            for entry in state
                .slots
                .iter_mut()
                .flatten()
                .filter(|entry| entry.actor.is_some())
            {
                if entry
                    .queued
                    .is_none_or(|(version, _)| version != entry.version)
                {
                    entry.queued = Some((entry.version, generation));
                }
            }
        }
        Ok(state
            .slots
            .iter()
            .flatten()
            .filter(|e| matches!(e.phase, Phase::Consumed | Phase::Active | Phase::Retiring))
            .count())
    }
    pub fn fail_closed(&self) {
        if let Ok(mut state) = self.state.lock() {
            state.failed = true;
        }
    }
    pub(crate) fn hosted_join(
        &self,
        owner: OwnerId,
        join: HostedJoin,
        snapshot_at: u64,
        allows: impl Fn(&HostedJoin) -> bool,
    ) -> GateResult<()> {
        self.lock()?
            .register_hosted_join(owner, join, snapshot_at, allows)
    }

    pub(crate) fn lifecycle(&self, request_drain: bool) -> GateResult<LifecycleStatus> {
        let mut state = self.lock()?;
        self.prune(&mut state)?;
        let occupied = state.slots.iter().any(Option::is_some);
        let mut players = 0;
        let admitted = state
            .slots
            .iter()
            .flatten()
            .filter(|entry| entry.phase == Phase::Active)
            .filter_map(|entry| {
                players += 1;
                entry.hosted_join.clone()
            })
            .collect();
        if request_drain && !occupied {
            state.draining = true;
        }
        Ok(LifecycleStatus {
            players,
            occupied,
            admitted,
            draining: state.draining,
        })
    }

    fn abandon(&self, slot: usize, generation: u64) {
        if let Ok(mut state) = self.state.lock()
            && let Some(entry) = state.slots[slot].as_mut()
            && entry.generation == generation
        {
            if let Some(session) = &entry.progression {
                session.stop();
            }
            if let Some(session) = &entry.inventory {
                session.stop();
            }
            if entry.actor.is_some()
                || entry.inventory.as_ref().is_some_and(|s| !s.finished())
                || entry.progression.as_ref().is_some_and(|s| !s.finished())
            {
                entry.phase = Phase::Retiring;
            } else {
                state.slots[slot] = None;
            }
        }
    }
}
impl Reservation {
    fn selecting_binding(&self) -> GateResult<Binding> {
        let state = self.gate.lock()?;
        let entry = state.slots[self.slot]
            .as_ref()
            .filter(|e| e.generation == self.generation && e.phase == Phase::Selecting)
            .ok_or(Error::Unavailable)?;
        if !self.gate.authorized(entry)? || Instant::now() >= entry.deadline {
            return Err(Error::Unauthorized);
        }
        Ok(entry.binding)
    }
    /// Retain the selecting reservation across read-only SQL, before any ticket.
    /// Content incompatibility is expected; SQL failure remains unavailable.
    pub async fn check_gameplay_profiles(
        &self,
        publisher: &Publisher,
    ) -> GateResult<theia_persistence::ProfileCompatibility> {
        let binding = self.selecting_binding()?;
        let (xp, objective, lifecycle) = self
            .gate
            .progression
            .as_ref()
            .map(|config| {
                let (xp, objective, lifecycle) = config.admission_profiles();
                (Some(xp), objective, lifecycle)
            })
            .unwrap_or((None, None, None));
        let mut profiles = theia_persistence::GameplayProfiles::new(
            self.gate
                .inventory
                .as_ref()
                .map(|config| config.profile_hash()),
            xp,
            objective,
            lifecycle,
        )
        .map_err(|_| Error::Unavailable)?;
        if let Some(hash) = self
            .gate
            .progression
            .as_ref()
            .and_then(|p| p.journal_hash())
        {
            profiles = profiles
                .with_quest_journal(hash)
                .map_err(|_| Error::Unavailable)?;
        }
        let result = publisher
            .check_gameplay_profiles(binding, self.gate.world, profiles)
            .await
            .map_err(|_| Error::Unavailable)?;
        self.selecting_binding()?;
        Ok(result)
    }

    pub fn issue(self, saved: SavedCharacter) -> GateResult<IssuedTicket> {
        self.issue_with_name(saved, None, Default::default())
    }
    /// Accept the whole SQL-selected record so the name and saved binding travel
    /// together. Neither public gameplay input nor ticket userdata supplies it.
    pub fn issue_character(
        self,
        selected: theia_persistence::Character,
    ) -> GateResult<IssuedTicket> {
        self.issue_with_name(selected.saved, Some(selected.name), selected.appearance)
    }
    fn issue_with_name(
        mut self,
        saved: SavedCharacter,
        name: Option<theia_core::character_name::CharacterName>,
        appearance: theia_core::appearance::Appearance,
    ) -> GateResult<IssuedTicket> {
        let mut state = self.gate.lock()?;
        let entry = state.slots[self.slot]
            .as_mut()
            .filter(|e| e.generation == self.generation && e.phase == Phase::Selecting)
            .ok_or(Error::Unavailable)?;
        if !self.gate.authorized(entry)? || Instant::now() >= entry.deadline {
            return Err(Error::Unauthorized);
        }
        if saved.binding != entry.binding
            || saved.world != self.gate.world
            || saved.sequence > i64::MAX as u64
        {
            return Err(Error::Unavailable);
        }
        let [x, _, z] = saved.position.metres();
        let radius = f64::from(theia_network::kinematic::FOOTPRINT_RADIUS);
        if !(radius..=16000. - radius).contains(&x) || !(radius..=16000. - radius).contains(&z) {
            return Err(Error::Unavailable);
        }
        let mut data = [0; 256];
        data[..8].copy_from_slice(TAG);
        data[8..16].copy_from_slice(&entry.generation.to_le_bytes());
        data[16..48].copy_from_slice(&entry.nonce);
        let ticket = self
            .gate
            .issuer
            .issue(self.slot as u64 + 1, Some(&data), TICKET_SECONDS)
            .map_err(|_| Error::Unavailable)?;
        entry.saved = Some(saved);
        entry.display_name = name;
        entry.appearance = appearance;
        entry.phase = Phase::Reserved;
        entry.deadline = Instant::now() + Duration::from_secs(TICKET_SECONDS);
        state.sequence = state.sequence.max(saved.sequence);
        self.armed = false;
        Ok(ticket)
    }
}
impl Drop for Reservation {
    fn drop(&mut self) {
        if self.armed {
            self.gate.abandon(self.slot, self.generation);
        }
    }
}
impl AdmissionLease for Lease {
    fn appearance(&self) -> Result<theia_core::appearance::Appearance> {
        let state = self.gate.lock()?;
        let entry = state.slots[self.slot]
            .as_ref()
            .filter(|e| {
                e.generation == self.generation
                    && matches!(e.phase, Phase::Consumed | Phase::Active)
            })
            .ok_or(Error::Unavailable)?;
        if !self.gate.authorized(entry)? {
            return Err(Error::Unauthorized.into());
        }
        Ok(entry.appearance)
    }
    fn display_name(&self) -> Result<Option<theia_core::character_name::CharacterName>> {
        let state = self.gate.lock()?;
        let entry = state.slots[self.slot]
            .as_ref()
            .filter(|e| {
                e.generation == self.generation
                    && matches!(e.phase, Phase::Consumed | Phase::Active)
            })
            .ok_or(Error::Unavailable)?;
        if !self.gate.authorized(entry)? {
            return Err(Error::Unauthorized.into());
        }
        Ok(entry.display_name.clone())
    }

    fn progression(&self) -> Result<Option<theia_network::renet_runtime::progression::Port>> {
        let state = self.gate.lock()?;
        let entry = state.slots[self.slot]
            .as_ref()
            .filter(|e| e.generation == self.generation)
            .ok_or(Error::Unavailable)?;
        Ok(entry.progression.as_ref().map(|s| s.port.clone()))
    }

    fn inventory(&self) -> Result<Option<theia_network::renet_runtime::inventory::Port>> {
        let state = self.gate.lock()?;
        let entry = state.slots[self.slot]
            .as_ref()
            .filter(|e| e.generation == self.generation)
            .ok_or(Error::Unavailable)?;
        Ok(entry.inventory.as_ref().map(|s| s.port.clone()))
    }
    fn live(&self) -> Result<bool> {
        let state = self.gate.lock()?;
        let Some(entry) = state.slots[self.slot].as_ref().filter(|e| {
            e.generation == self.generation && matches!(e.phase, Phase::Consumed | Phase::Active)
        }) else {
            return Ok(false);
        };
        Ok(self.gate.authorized(entry)?)
    }
    fn record(&self, actor: EntityKey, position: GlobalPosition, tick: u64) -> Result<()> {
        let mut state = self.gate.lock()?;
        let entry = state.slots[self.slot]
            .as_mut()
            .filter(|e| {
                e.generation == self.generation
                    && matches!(e.phase, Phase::Consumed | Phase::Active)
            })
            .ok_or(Error::Unavailable)?;
        if entry.actor.is_some_and(|old| old != actor) || tick < entry.tick {
            state.failed = true;
            return Err(Error::Unavailable.into());
        }
        if entry.actor.is_none() || entry.saved.as_ref().is_none_or(|r| r.position != position) {
            entry.version = entry.version.checked_add(1).ok_or(Error::Unavailable)?;
        }
        entry.saved.as_mut().ok_or(Error::Unavailable)?.position = position;
        entry.actor = Some(actor);
        entry.tick = tick;
        entry.phase = Phase::Active;
        Ok(())
    }
}
impl Drop for Lease {
    fn drop(&mut self) {
        self.gate.abandon(self.slot, self.generation);
    }
}
/// The Arc owns consumed leases, keeping their reservation manager alive until
/// every removal path (including authority cancellation) has retired its pose.
impl AccountAdmissions for GameAdmissions {
    fn consume(
        self: Arc<Self>,
        client_id: u64,
        data: &[u8; 256],
    ) -> Result<Option<PlayerAdmission>> {
        if !(1..=MAX_PLAYERS as u64).contains(&client_id)
            || &data[..8] != TAG
            || data[48..].iter().any(|b| *b != 0)
        {
            return Ok(None);
        }
        let slot = client_id as usize - 1;
        let mut state = self.lock()?;
        let Some(entry) = state.slots[slot].as_mut() else {
            return Ok(None);
        };
        if entry.phase != Phase::Reserved
            || Instant::now() >= entry.deadline
            || entry.generation != u64::from_le_bytes(data[8..16].try_into().unwrap())
            || !bool::from(entry.nonce.ct_eq(&data[16..48]))
            || !self.authorized(entry)?
        {
            return Ok(None);
        }
        entry.phase = Phase::Consumed;
        if let Some(config) = &self.inventory {
            entry.inventory = Some(config.start(
                Arc::downgrade(&self),
                slot,
                entry.generation,
                entry.binding,
                self.world,
            ));
        }
        if let Some(config) = &self.progression {
            entry.progression = Some(config.start(
                Arc::downgrade(&self),
                slot,
                entry.generation,
                entry.binding,
                self.world,
                entry.inventory.as_ref().map(|i| i.port.state.clone()),
            ));
        }
        let position = entry.saved.as_ref().ok_or(Error::Unavailable)?.position;
        Ok(Some(PlayerAdmission {
            position,
            lease: Box::new(Lease {
                gate: self.clone(),
                slot,
                generation: entry.generation,
            }),
        }))
    }
    fn retained_positions(&self) -> Result<[Option<GlobalPosition>; MAX_PLAYERS]> {
        let mut state = self.lock()?;
        self.prune(&mut state)?;
        Ok(std::array::from_fn(|i| {
            state.slots[i]
                .as_ref()
                .filter(|e| e.phase != Phase::Active)
                .and_then(|e| e.saved.map(|r| r.position))
        }))
    }
}

#[cfg(test)]
mod hosted_join_tests {
    use super::*;

    fn join(index: usize) -> HostedJoin {
        HostedJoin {
            id: format!("reservation-{index}"),
            subject: format!("tester-{index}"),
        }
    }

    #[test]
    fn expired_or_released_reservations_reclaim_capacity_for_new_accounts() {
        let mut state = State::default();
        for index in 0..MAX_PLAYERS {
            state
                .register_hosted_join(OwnerId::random(), join(index), 1, |_| true)
                .unwrap();
        }
        assert!(matches!(
            state.register_hosted_join(OwnerId::random(), join(MAX_PLAYERS), 1, |_| true),
            Err(Error::Busy)
        ));

        for index in MAX_PLAYERS..MAX_PLAYERS + 2 {
            let current = join(index);
            state
                .register_hosted_join(OwnerId::random(), current.clone(), index as u64, |join| {
                    join.id == current.id
                })
                .unwrap();
            assert_eq!(state.hosted_joins.len(), 1);
        }
    }

    #[test]
    fn older_snapshot_cannot_evict_a_newly_registered_join() {
        let mut state = State::default();
        let current = OwnerId::random();
        state
            .register_hosted_join(current, join(1), 2, |_| true)
            .unwrap();
        assert!(matches!(
            state.register_hosted_join(OwnerId::random(), join(2), 1, |join| join.id
                == "reservation-2"),
            Err(Error::HostedJoinExpired)
        ));
        assert_eq!(
            state.hosted_joins.get(&current).unwrap().id,
            "reservation-1"
        );
    }
}
