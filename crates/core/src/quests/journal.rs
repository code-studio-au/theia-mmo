//! Pure multi-quest proposals. The durable owner authorizes characters/world
//! facts, deduplicates original event receipts and commits rewards before ack.
use super::catalog::{Catalog, Completion, Definition, EventKey, Homeland, MAX_QUESTS, Stage, foe};
use crate::content::ContentId;
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
mod areas;
mod documents;
mod items;
pub use areas::{MAX_REACHED_AREA_GOALS, ReachedAreaGoal, ReachedAreas};
pub use documents::{DocumentRead, DocumentReadGoal, MAX_DOCUMENT_READ_GOALS};
pub use items::PossessionTurnIn;
pub const ITEM_PROFILE_DOMAIN: &[u8] = b"theia-quest-journal-inventory-v1\0";
pub const PROFILE_DOMAIN: &[u8] = b"theia-quest-journal-catalog-v1\0";
pub const KILL_OCCURRENCE_DOMAIN: &[u8] = b"theia-journal-kill-occurrence-v1\0";
pub const MAX_ACTIVE_QUESTS: usize = 16;
/// Combined snapshot, including the retained objective IDs of completed quests.
/// Individual SQL rows still contain at most one quest with 64 objectives.
pub const MAX_JOURNAL_BYTES: usize = 256 * 1024;
/// An authoritative action proposal; construction grants no NPC entitlement.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Action {
    Accept,
    TurnIn,
}
impl Action {
    pub fn code(self) -> i16 {
        match self {
            Self::Accept => 1,
            Self::TurnIn => 2,
        }
    }
}
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Command {
    pub request_id: std::num::NonZeroU128,
    pub quest: ContentId,
    pub npc: ContentId,
    pub expected_revision: u64,
    pub action: Action,
}
#[derive(Clone, Copy, Debug, Deserialize, Serialize, PartialEq, Eq)]
#[serde(rename_all = "snake_case")]
pub enum Status {
    Active,
    Ready,
    Completed,
}
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Progress {
    version: u32,
    revision: u64,
    status: Status,
    stage: ContentId,
    counts: BTreeMap<ContentId, u32>,
}
impl Progress {
    /// Logical adapter reconstruction only; the outer owner still establishes
    /// exact content identity, actor ownership and durable acknowledgement.
    pub fn from_parts(
        definition: &Definition,
        revision: u64,
        status: Status,
        stage: ContentId,
        counts: Vec<(ContentId, u32)>,
    ) -> Result<Self, Error> {
        if counts.len() > super::catalog::MAX_STAGES * super::catalog::MAX_OBJECTIVES {
            return Err(Error::Capacity);
        }
        let mut unique = BTreeMap::new();
        for (id, count) in counts {
            if unique.insert(id, count).is_some() {
                return Err(Error::InvalidSnapshot);
            }
        }
        let progress = Self {
            version: definition.version(),
            revision,
            status,
            stage,
            counts: unique,
        };
        validate_progress(definition, &progress)?;
        Ok(progress)
    }
    pub fn version(&self) -> u32 {
        self.version
    }
    pub fn revision(&self) -> u64 {
        self.revision
    }
    pub fn status(&self) -> Status {
        self.status
    }
    pub fn stage(&self) -> &ContentId {
        &self.stage
    }
    pub fn count(&self, objective: &ContentId) -> Option<u32> {
        self.counts.get(objective).copied()
    }
}
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct Journal {
    // Bound by the character owner on restore. Never trust a race in saved progress.
    homeland: Option<Homeland>,
    quests: BTreeMap<ContentId, Progress>,
}
/// Untrusted persistence envelope; `restore_quests` checks metadata and bytes
/// together before accepting it as logical progress. It grants no ownership.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct QuestSnapshot {
    pub quest: ContentId,
    pub definition_version: u32,
    pub revision: u64,
    pub status: Status,
    pub bytes: Vec<u8>,
}
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct CompletionReward {
    pub quest: ContentId,
    pub definition_version: u32,
    pub completed_revision: u64,
    pub experience: u32,
}
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Proposal {
    pub journal: Journal,
    pub changed: Vec<ContentId>,
    pub reward: Option<CompletionReward>,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Error {
    InvalidSnapshot,
    DefinitionMismatch,
    InvalidProgress,
    UnknownQuest,
    AlreadyAccepted,
    Prerequisite,
    Capacity,
    WrongNpc,
    StaleRevision,
    NotReady,
    RevisionExhausted,
}
#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct SavedJournal {
    schema: u32,
    catalog: String,
    catalog_revision: u32,
    quests: Vec<SavedQuest>,
}
#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct SavedQuest {
    quest: String,
    definition_version: u32,
    revision: u64,
    status: Status,
    stage: String,
    objectives: Vec<SavedCount>,
}
#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct SavedCount {
    objective: String,
    count: u32,
}
fn content(raw: &str) -> Result<ContentId, Error> {
    ContentId::new(raw).ok_or(Error::InvalidSnapshot)
}
fn quorum(stage: &Stage) -> usize {
    match stage.completion() {
        Completion::All => stage.objectives().len(),
        Completion::Any => 1,
        Completion::AtLeast { count } => count as usize,
    }
}
fn completed(stage: &Stage, state: &Progress) -> usize {
    stage
        .objectives()
        .iter()
        .filter(|o| state.counts.get(o.id()) == Some(&o.required()))
        .count()
}
fn validate_progress(definition: &Definition, state: &Progress) -> Result<(), Error> {
    if state.version != definition.version() {
        return Err(Error::DefinitionMismatch);
    }
    let objectives: Vec<_> = definition.stages().flat_map(|s| s.objectives()).collect();
    if state.counts.len() != objectives.len()
        || objectives
            .iter()
            .any(|o| state.counts.get(o.id()).is_none_or(|c| *c > o.required()))
    {
        return Err(Error::InvalidProgress);
    }
    let historical: u64 = objectives
        .iter()
        .filter(|o| !matches!(o.event(), EventKey::PossessItem(_)))
        .map(|o| u64::from(state.counts[o.id()]))
        .sum();
    let nonzero_possession = objectives
        .iter()
        .filter(|o| matches!(o.event(), EventKey::PossessItem(_)) && state.counts[o.id()] > 0)
        .count() as u64;
    let minimum =
        1 + historical + nonzero_possession + u64::from(state.status == Status::Completed);
    // Schema-3 possession changes are monotonic mutation versions even when
    // quantities go down. Historical-only definitions retain exact old checks.
    let valid_revision = if definition.has_possession_objectives() {
        state.revision >= minimum
    } else {
        state.revision == minimum
    };
    if !valid_revision || state.revision > super::MAX_REVISION {
        return Err(Error::InvalidProgress);
    }
    let mut current = Some(definition.start_stage());
    let mut seen_current = false;
    while let Some(id) = current {
        let stage = definition.stage(id).ok_or(Error::DefinitionMismatch)?;
        if id == &state.stage {
            seen_current = true;
            match state.status {
                Status::Active if completed(stage, state) < quorum(stage) => {}
                Status::Ready | Status::Completed
                    if stage.next().is_none() && completed(stage, state) == quorum(stage) => {}
                _ => return Err(Error::InvalidProgress),
            }
        } else if !seen_current {
            if completed(stage, state) != quorum(stage) {
                return Err(Error::InvalidProgress);
            }
        } else if stage.objectives().iter().any(|o| state.counts[o.id()] != 0) {
            return Err(Error::InvalidProgress);
        }
        current = stage.next();
    }
    if !seen_current {
        return Err(Error::InvalidProgress);
    }
    Ok(())
}
impl Journal {
    /// Typed logical reconstruction for bounded adapters. No permission or
    /// receipt identity is inferred from these entries.
    pub fn from_progress(
        catalog: &Catalog,
        entries: Vec<(ContentId, Progress)>,
    ) -> Result<Self, Error> {
        Self::from_progress_for(catalog, entries, None)
    }
    pub fn from_progress_for(
        catalog: &Catalog,
        entries: Vec<(ContentId, Progress)>,
        homeland: Option<Homeland>,
    ) -> Result<Self, Error> {
        if entries.len() > MAX_QUESTS {
            return Err(Error::Capacity);
        }
        let mut quests = BTreeMap::new();
        for (id, progress) in entries {
            if quests.insert(id, progress).is_some() {
                return Err(Error::InvalidSnapshot);
            }
        }
        let journal = Self { quests, homeland };
        journal.validate(catalog)?;
        Ok(journal)
    }
    pub fn quest_snapshots(&self, catalog: &Catalog) -> Result<Vec<QuestSnapshot>, Error> {
        self.validate(catalog)?;
        self.quests
            .iter()
            .map(|(id, q)| {
                let saved = SavedQuest {
                    quest: id.as_str().to_owned(),
                    definition_version: q.version,
                    revision: q.revision,
                    status: q.status,
                    stage: q.stage.as_str().to_owned(),
                    objectives: q
                        .counts
                        .iter()
                        .map(|(id, count)| SavedCount {
                            objective: id.as_str().to_owned(),
                            count: *count,
                        })
                        .collect(),
                };
                let bytes = serde_json::to_vec(&saved).map_err(|_| Error::InvalidSnapshot)?;
                Ok(QuestSnapshot {
                    quest: id.clone(),
                    definition_version: q.version,
                    revision: q.revision,
                    status: q.status,
                    bytes,
                })
            })
            .collect()
    }
    pub fn restore_quests(catalog: &Catalog, rows: &[QuestSnapshot]) -> Result<Self, Error> {
        Self::restore_quests_for(catalog, rows, None)
    }
    pub fn restore_quests_for(
        catalog: &Catalog,
        rows: &[QuestSnapshot],
        homeland: Option<Homeland>,
    ) -> Result<Self, Error> {
        if rows.len() > MAX_QUESTS
            || rows
                .iter()
                .try_fold(0usize, |n, r| n.checked_add(r.bytes.len()))
                .is_none_or(|n| n > MAX_JOURNAL_BYTES)
        {
            return Err(Error::InvalidSnapshot);
        }
        let mut quests = Vec::new();
        for row in rows {
            let saved: SavedQuest =
                serde_json::from_slice(&row.bytes).map_err(|_| Error::InvalidSnapshot)?;
            if saved.quest != row.quest.as_str()
                || saved.definition_version != row.definition_version
                || saved.revision != row.revision
                || saved.status != row.status
            {
                return Err(Error::InvalidSnapshot);
            }
            quests.push(saved);
        }
        let saved = SavedJournal {
            schema: 1,
            catalog: catalog.id().as_str().to_owned(),
            catalog_revision: catalog.revision(),
            quests,
        };
        Self::restore_for(
            catalog,
            &serde_json::to_vec(&saved).map_err(|_| Error::InvalidSnapshot)?,
            homeland,
        )
    }
    /// A committed snapshot version, not an event count. A single bounded
    /// observation may advance several objectives in one quest, so keep the
    /// outer head at least as high as every contained logical revision.
    pub fn next_head_revision(&self, previous: u64) -> Result<u64, Error> {
        let next = previous
            .checked_add(1)
            .filter(|v| *v <= super::MAX_REVISION)
            .ok_or(Error::RevisionExhausted)?;
        Ok(self
            .quests
            .values()
            .map(|q| q.revision)
            .max()
            .unwrap_or(0)
            .max(next))
    }
    pub fn progress(&self, quest: &ContentId) -> Option<&Progress> {
        self.quests.get(quest)
    }
    pub fn quests(&self) -> impl Iterator<Item = (&ContentId, &Progress)> {
        self.quests.iter()
    }
    pub fn homeland(&self) -> Option<Homeland> {
        self.homeland
    }
    pub fn prerequisites_met(&self, quest: &Definition) -> bool {
        let completed = |id: &ContentId| {
            self.progress(id)
                .is_some_and(|p| p.status == Status::Completed)
        };
        quest
            .alliance()
            .is_none_or(|required| self.homeland.map(Homeland::alliance) == Some(required))
            && quest.prerequisites().iter().all(completed)
            && (!quest.has_race_finales()
                || self
                    .homeland
                    .and_then(|race| quest.race_finale(race))
                    .is_some_and(completed))
    }
    pub fn offer<'a>(&self, catalog: &'a Catalog, quest: &'a Definition) -> Option<&'a ContentId> {
        if self.quests.contains_key(quest.id()) || !self.prerequisites_met(quest) {
            return None;
        }
        catalog.giver_for(quest, self.homeland)
    }
    pub fn validate(&self, catalog: &Catalog) -> Result<(), Error> {
        if catalog.schema() < 7
            && self
                .homeland
                .is_some_and(|h| Homeland::DOMINION.contains(&h))
        {
            return Err(Error::DefinitionMismatch);
        }
        if self.quests.len() > MAX_QUESTS
            || self
                .quests
                .values()
                .filter(|q| q.status != Status::Completed)
                .count()
                > MAX_ACTIVE_QUESTS
        {
            return Err(Error::Capacity);
        }
        for (quest, state) in &self.quests {
            validate_progress(
                catalog.quest(quest).ok_or(Error::DefinitionMismatch)?,
                state,
            )?;
        }
        // Even restored active/completed quests must have their prerequisites
        // completed in this same character journal; no free unlock on restore.
        for quest in self.quests.keys() {
            if !self.prerequisites_met(catalog.quest(quest).unwrap()) {
                return Err(Error::Prerequisite);
            }
        }
        Ok(())
    }
    pub fn snapshot(&self, catalog: &Catalog) -> Result<Vec<u8>, Error> {
        self.validate(catalog)?;
        let saved = SavedJournal {
            schema: 1,
            catalog: catalog.id().as_str().to_owned(),
            catalog_revision: catalog.revision(),
            quests: self
                .quests
                .iter()
                .map(|(id, q)| SavedQuest {
                    quest: id.as_str().to_owned(),
                    definition_version: q.version,
                    revision: q.revision,
                    status: q.status,
                    stage: q.stage.as_str().to_owned(),
                    objectives: q
                        .counts
                        .iter()
                        .map(|(id, count)| SavedCount {
                            objective: id.as_str().to_owned(),
                            count: *count,
                        })
                        .collect(),
                })
                .collect(),
        };
        let bytes = serde_json::to_vec(&saved).map_err(|_| Error::InvalidSnapshot)?;
        if bytes.len() > MAX_JOURNAL_BYTES {
            return Err(Error::Capacity);
        }
        Ok(bytes)
    }
    /// Logical restore only. The owner must first verify the exact definition
    /// digest and stable character binding; versions alone do not authenticate it.
    pub fn restore(catalog: &Catalog, bytes: &[u8]) -> Result<Self, Error> {
        Self::restore_for(catalog, bytes, None)
    }
    pub fn restore_for(
        catalog: &Catalog,
        bytes: &[u8],
        homeland: Option<Homeland>,
    ) -> Result<Self, Error> {
        if bytes.len() > MAX_JOURNAL_BYTES {
            return Err(Error::InvalidSnapshot);
        }
        let saved: SavedJournal =
            serde_json::from_slice(bytes).map_err(|_| Error::InvalidSnapshot)?;
        if saved.schema != 1
            || saved.catalog != catalog.id().as_str()
            || saved.catalog_revision != catalog.revision()
        {
            return Err(Error::DefinitionMismatch);
        }
        if saved.quests.len() > MAX_QUESTS {
            return Err(Error::Capacity);
        }
        let mut quests = BTreeMap::new();
        for quest in saved.quests {
            let mut counts = BTreeMap::new();
            for objective in quest.objectives {
                if counts
                    .insert(content(&objective.objective)?, objective.count)
                    .is_some()
                {
                    return Err(Error::InvalidSnapshot);
                }
            }
            let progress = Progress {
                version: quest.definition_version,
                revision: quest.revision,
                status: quest.status,
                stage: content(&quest.stage)?,
                counts,
            };
            if quests.insert(content(&quest.quest)?, progress).is_some() {
                return Err(Error::InvalidSnapshot);
            }
        }
        let journal = Self { quests, homeland };
        journal.validate(catalog)?;
        Ok(journal)
    }
    pub fn propose_accept(
        &self,
        catalog: &Catalog,
        quest: &ContentId,
        npc: &ContentId,
    ) -> Result<Proposal, Error> {
        self.validate(catalog)?;
        let definition = catalog.quest(quest).ok_or(Error::UnknownQuest)?;
        if catalog
            .giver_for(definition, self.homeland)
            .ok_or(Error::Prerequisite)?
            != npc
        {
            return Err(Error::WrongNpc);
        }
        if self.quests.contains_key(quest) {
            return Err(Error::AlreadyAccepted);
        }
        if self
            .quests
            .values()
            .filter(|q| q.status != Status::Completed)
            .count()
            >= MAX_ACTIVE_QUESTS
        {
            return Err(Error::Capacity);
        }
        if !self.prerequisites_met(definition) {
            return Err(Error::Prerequisite);
        }
        let counts = definition
            .stages()
            .flat_map(|s| s.objectives())
            .map(|o| (o.id().clone(), 0))
            .collect();
        let mut journal = self.clone();
        journal.quests.insert(
            quest.clone(),
            Progress {
                version: definition.version(),
                revision: 1,
                status: Status::Active,
                stage: definition.start_stage().clone(),
                counts,
            },
        );
        Ok(Proposal {
            journal,
            changed: vec![quest.clone()],
            reward: None,
        })
    }
    /// One normalized already-authorized occurrence. Event receipt deduplication
    /// is outside this pure proposal; replaying it as a new occurrence can count
    /// again. Match against the ORIGINAL stage, so one event never cascades.
    pub fn propose_trusted_event(
        &self,
        catalog: &Catalog,
        event: &EventKey,
    ) -> Result<Proposal, Error> {
        // Occupancy needs eligibility sealed at observation. A raw selector
        // cannot be replayed against a newly accepted quest or later stage.
        if matches!(
            event,
            EventKey::ReachArea(_) | EventKey::PossessItem(_) | EventKey::ReadDocument(_)
        ) || matches!(event, EventKey::Kill(id) if foe::group(id).is_some())
        {
            return Err(Error::InvalidProgress);
        }
        self.propose_occurrence(catalog, event, None)
    }
    /// One authority-observed victim life. Group and type may advance separate
    /// quests, but never two stages of a quest or two counters in a single quest.
    pub fn propose_group_kill(
        &self,
        catalog: &Catalog,
        event: &crate::progression::KillEvent,
        group: std::num::NonZeroU64,
    ) -> Result<Proposal, Error> {
        let scoped = EventKey::Kill(foe::selector(group));
        if !matches!(event.creature.as_str(), foe::ORDINARY_ID | foe::BOSS_ID)
            || catalog.matching(&scoped).is_empty()
        {
            return Err(Error::InvalidProgress);
        }
        self.propose_occurrence(
            catalog,
            &scoped,
            Some(&EventKey::Kill(event.creature.clone())),
        )
    }
    fn propose_occurrence(
        &self,
        catalog: &Catalog,
        event: &EventKey,
        fallback: Option<&EventKey>,
    ) -> Result<Proposal, Error> {
        self.validate(catalog)?;
        let mut journal = self.clone();
        let mut changed = Vec::new();
        for reference in catalog
            .matching(event)
            .iter()
            .chain(fallback.into_iter().flat_map(|key| catalog.matching(key)))
        {
            // A specific incomplete objective takes precedence over a broad
            // objective for the same victim in this original active stage.
            if fallback.is_some() && changed.contains(&reference.quest) {
                continue;
            }
            let Some(before) = self
                .quests
                .get(&reference.quest)
                .filter(|q| q.status == Status::Active && q.stage == reference.stage)
            else {
                continue;
            };
            let definition = catalog
                .quest(&reference.quest)
                .ok_or(Error::DefinitionMismatch)?;
            let stage = definition
                .stage(&reference.stage)
                .ok_or(Error::DefinitionMismatch)?;
            let objective = stage
                .objectives()
                .iter()
                .find(|o| o.id() == &reference.objective)
                .ok_or(Error::DefinitionMismatch)?;
            if before.counts[objective.id()] >= objective.required() {
                continue;
            }
            let state = journal.quests.get_mut(&reference.quest).unwrap();
            *state.counts.get_mut(objective.id()).unwrap() += 1;
            state.revision = state
                .revision
                .checked_add(1)
                .filter(|v| *v <= super::MAX_REVISION)
                .ok_or(Error::RevisionExhausted)?;
            if stage
                .completion()
                .satisfied(completed(stage, state), stage.objectives().len())
            {
                if let Some(next) = stage.next() {
                    state.stage = next.clone();
                } else {
                    state.status = Status::Ready;
                }
            }
            changed.push(reference.quest.clone());
        }
        if fallback.is_some() {
            changed.sort_unstable();
        }
        journal.validate(catalog)?;
        Ok(Proposal {
            journal,
            changed,
            reward: None,
        })
    }
    pub fn propose_turn_in(
        &self,
        catalog: &Catalog,
        quest: &ContentId,
        npc: &ContentId,
        expected_revision: u64,
    ) -> Result<Proposal, Error> {
        self.turn_in_checked(catalog, quest, npc, expected_revision, false)
    }
    fn turn_in_checked(
        &self,
        catalog: &Catalog,
        quest: &ContentId,
        npc: &ContentId,
        expected_revision: u64,
        possession_checked: bool,
    ) -> Result<Proposal, Error> {
        self.validate(catalog)?;
        let definition = catalog.quest(quest).ok_or(Error::UnknownQuest)?;
        if definition.has_possession_objectives() && !possession_checked {
            return Err(Error::InvalidProgress);
        }
        if definition.turn_in() != npc {
            return Err(Error::WrongNpc);
        }
        let before = self.quests.get(quest).ok_or(Error::NotReady)?;
        if before.revision != expected_revision {
            return Err(Error::StaleRevision);
        }
        if before.status != Status::Ready {
            return Err(Error::NotReady);
        }
        let mut journal = self.clone();
        let state = journal.quests.get_mut(quest).unwrap();
        state.revision = state
            .revision
            .checked_add(1)
            .filter(|v| *v <= super::MAX_REVISION)
            .ok_or(Error::RevisionExhausted)?;
        state.status = Status::Completed;
        let reward = CompletionReward {
            quest: quest.clone(),
            definition_version: definition.version(),
            completed_revision: state.revision,
            experience: definition.experience(),
        };
        Ok(Proposal {
            journal,
            changed: vec![quest.clone()],
            reward: Some(reward),
        })
    }
}
