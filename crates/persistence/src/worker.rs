//! Latest-per-character ordinary checkpoints and a bounded account-command queue. SQL
//! belongs to this asynchronous owner;
//! producers copy at most one bounded roster and never await a database operation.
mod accounts;
#[cfg(test)]
mod document_tests;
mod inventory;
mod progression;
mod quest_items;
mod quest_journal;
mod quest_lifecycle;
mod quests;
mod rewards;
mod vendors;
use crate::{Error, Result, Saved, SavedCharacter, Store, store::MAX_BATCH};
use accounts::Request;
use std::sync::{
    Arc,
    atomic::{AtomicU64, Ordering},
};
use theia_core::party::MAX_ACTORS;
use tokio::{
    sync::{mpsc, watch},
    task::JoinHandle,
};

// A watch receiver only borrows the slot. Take the records while holding that
// borrow, leaving the generation in place for the next publisher. No lock is
// held over a database operation.
#[derive(Default)]
struct Mailbox {
    generation: u64,
    records: std::sync::Mutex<Vec<SavedCharacter>>,
}
impl Mailbox {
    fn merge(&mut self, incoming: &[SavedCharacter]) -> Result<u64> {
        let next = self
            .generation
            .checked_add(1)
            .ok_or(Error::Invalid("Checkpoint mailbox generation exhausted"))?;
        let records = self.records.get_mut().expect("checkpoint mailbox poisoned");
        let mut merged = records.clone();
        for record in incoming {
            if let Some(old) = merged
                .iter_mut()
                .find(|old| old.binding.character == record.binding.character)
            {
                if old.binding != record.binding
                    || old.world != record.world
                    || record.sequence < old.sequence
                    || (record.sequence == old.sequence && old != record)
                {
                    return Err(Error::Invalid("Conflicting pending checkpoint"));
                }
                *old = *record;
            } else {
                if merged.len() >= MAX_ACTORS {
                    return Err(Error::Invalid("Checkpoint mailbox full"));
                }
                merged.push(*record);
            }
        }
        *records = merged;
        self.generation = next;
        Ok(next)
    }
    fn take(&self) -> (u64, Vec<SavedCharacter>) {
        (
            self.generation,
            std::mem::take(&mut *self.records.lock().expect("checkpoint mailbox poisoned")),
        )
    }
}
#[derive(Clone)]
pub struct Publisher {
    latest: watch::Sender<Mailbox>,
    submitted: Arc<AtomicU64>,
    accounts: mpsc::Sender<Request>,
    inventory: mpsc::Sender<inventory::Request>,
}
impl Publisher {
    /// Queue acceptance only. Successful publication never means database commit.
    pub fn publish(&self, records: &[SavedCharacter]) -> Result<u64> {
        if records.is_empty() || records.len() > MAX_ACTORS {
            return Err(Error::Invalid("Checkpoint batch outside bounded capacity"));
        }
        if self.latest.is_closed() {
            return Err(Error::Invalid("Persistence worker is closed"));
        }
        // Validate the bounded copy before changing the mailbox/generation.
        for (i, record) in records.iter().enumerate() {
            if record.sequence == 0
                || record.sequence > i64::MAX as u64
                || record.world == [0; 32]
                || records[..i]
                    .iter()
                    .any(|old| old.binding.character == record.binding.character)
            {
                return Err(Error::Invalid("Invalid or duplicate checkpoint record"));
            }
        }
        let mut result = Err(Error::Invalid("Checkpoint publication failed"));
        self.latest.send_if_modified(|slot| {
            result = slot.merge(records);
            result.is_ok()
        });
        if result.is_ok() {
            self.submitted.fetch_add(1, Ordering::Relaxed);
        }
        result
    }
    pub fn submissions(&self) -> u64 {
        self.submitted.load(Ordering::Relaxed)
    }
}
#[derive(Clone, Debug, Default, serde::Serialize)]
pub struct WorkerStatus {
    pub completed_generation: u64,
    pub processed_batches: u64,
    pub committed_records: u64,
    pub stale_records: u64,
    pub coalesced_batches: u64,
    pub resolved_owners: u64,
    pub processed_account_requests: u64,
    pub rejected_account_requests: u64,
    pub created_characters: u64,
    pub character_lists: u64,
    pub character_selections: u64,
    pub gameplay_profile_checks: u64,
    pub incompatible_gameplay_profiles: u64,
    pub processed_inventory_requests: u64,
    pub inventory_ensures: u64,
    pub inventory_loads: u64,
    pub inventory_committed: u64,
    pub inventory_replayed: u64,
    pub inventory_rejected: u64,
    pub vendor_committed: u64,
    pub vendor_replayed: u64,
    pub vendor_rejected: u64,
    pub reward_offers: u64,
    pub reward_lists: u64,
    pub reward_committed: u64,
    pub reward_replayed: u64,
    pub reward_rejected: u64,
    pub quest_ensures: u64,
    pub quest_loads: u64,
    pub quest_advances: u64,
    pub quest_completions: u64,
    pub quest_replayed: u64,
    pub quest_noops: u64,
    pub quest_rejected: u64,
    pub journal_ensures: u64,
    pub journal_loads: u64,
    pub journal_commands: u64,
    pub journal_events: u64,
    pub journal_replayed: u64,
    pub journal_rejected: u64,
    pub journal_experience_units: u64,
    pub lifecycle_ensures: u64,
    pub lifecycle_loads: u64,
    pub lifecycle_actions: u64,
    pub lifecycle_turn_ins: u64,
    pub lifecycle_advances: u64,
    pub lifecycle_replayed: u64,
    pub lifecycle_noops: u64,
    pub lifecycle_rejected: u64,
    pub lifecycle_xp_awards: u64,
    pub lifecycle_xp_units: u64,
    pub lifecycle_xp_capped: u64,
    pub progression_ensures: u64,
    pub progression_loads: u64,
    pub experience_committed: u64,
    pub experience_replayed: u64,
    pub experience_capped: u64,
    pub progression_rejected: u64,
    pub failed: bool,
    pub error: Option<String>,
}
pub struct Worker {
    stop: watch::Sender<bool>,
    status: watch::Receiver<WorkerStatus>,
    task: Option<JoinHandle<Result<WorkerStatus>>>,
}
impl Drop for Worker {
    fn drop(&mut self) {
        self.stop.send_replace(true);
        if let Some(task) = self.task.take() {
            task.abort();
        }
    }
}
impl Worker {
    pub fn start(store: Store) -> (Publisher, Self) {
        let (latest, receiver) = watch::channel(Mailbox::default());
        let (stop, shutdown) = watch::channel(false);
        let (report, status) = watch::channel(WorkerStatus::default());
        let (accounts, requests) = mpsc::channel(16);
        let (inventory, inventory_requests) = mpsc::channel(16);
        let task = tokio::spawn(run(
            store,
            receiver,
            requests,
            inventory_requests,
            shutdown,
            report,
        ));
        (
            Publisher {
                latest,
                submitted: Arc::new(AtomicU64::new(0)),
                accounts,
                inventory,
            },
            Self {
                stop,
                status,
                task: Some(task),
            },
        )
    }
    pub fn subscribe_status(&self) -> watch::Receiver<WorkerStatus> {
        self.status.clone()
    }
    pub fn status(&self) -> WorkerStatus {
        self.status.borrow().clone()
    }
    /// Flush the most recent accepted snapshot and close the owning connection.
    /// Call after stopping publication, outside any simulation step.
    pub async fn shutdown(mut self) -> Result<WorkerStatus> {
        self.stop.send_replace(true);
        let result = self
            .task
            .as_mut()
            .unwrap()
            .await
            .map_err(|_| Error::Invalid("Persistence worker stopped unexpectedly"))?;
        self.task.take();
        result
    }
}
async fn apply(
    store: &mut Store,
    (generation, records): (u64, Vec<SavedCharacter>),
    status: &mut WorkerStatus,
    report: &watch::Sender<WorkerStatus>,
) -> Result<()> {
    if records.is_empty() {
        return Ok(());
    }
    // Each transaction remains bounded. Only acknowledge a generation when
    // every chunk has committed. A later error must not release a logout.
    for chunk in records.chunks(MAX_BATCH) {
        match store.checkpoint(chunk).await {
            Ok(outcomes) => {
                status.committed_records = status.committed_records.saturating_add(
                    outcomes.iter().filter(|o| **o == Saved::Committed).count() as u64,
                );
                status.stale_records = status
                    .stale_records
                    .saturating_add(outcomes.iter().filter(|o| **o == Saved::Stale).count() as u64);
            }
            Err(error) => {
                status.failed = true;
                status.error = Some(error.to_string());
                report.send_replace(status.clone());
                return Err(error);
            }
        }
    }
    status.coalesced_batches = status
        .coalesced_batches
        .saturating_add(generation - status.completed_generation - 1);
    status.completed_generation = generation;
    status.processed_batches = status.processed_batches.saturating_add(1);
    report.send_replace(status.clone());
    Ok(())
}
async fn run(
    mut store: Store,
    mut latest: watch::Receiver<Mailbox>,
    mut requests: mpsc::Receiver<Request>,
    mut inventory_requests: mpsc::Receiver<inventory::Request>,
    mut stop: watch::Receiver<bool>,
    report: watch::Sender<WorkerStatus>,
) -> Result<WorkerStatus> {
    let mut status = WorkerStatus::default();
    loop {
        // Check stop before another job; fair selection between account requests
        // and superseding checkpoints prevents either queue monopolizing SQL.
        let ending = if *stop.borrow() {
            true
        } else {
            tokio::select! {
                _=stop.changed()=>true,
                error=store.connection_stopped()=>{
                    status.failed=true;status.error=Some(error.to_string());report.send_replace(status);
                    return Err(error);
                }
                request=requests.recv()=>match request {
                    Some(request)=>{
                        let result=request.run(&mut store,&mut status).await;
                        report.send_replace(status.clone());
                        result?;
                        continue;
                    }
                    None=>true,
                },
                request=inventory_requests.recv()=>match request {
                    Some(request)=>{
                        let result=request.run(&mut store,&mut status).await;
                        report.send_replace(status.clone());
                        result?;
                        continue;
                    }
                    None=>true,
                },
                result=latest.changed()=>result.is_err(),
            }
        };
        let batch = { latest.borrow_and_update().take() };
        apply(&mut store, batch, &mut status, &report).await?;
        if ending {
            break;
        }
    }
    // Stop accepting before draining: accepted critical work is retained even
    // when its response receiver or the originating session has gone away.
    inventory_requests.close();
    while let Some(request) = inventory_requests.recv().await {
        let result = request.run(&mut store, &mut status).await;
        report.send_replace(status.clone());
        result?;
    }
    if let Err(error) = store.close().await {
        status.failed = true;
        status.error = Some(error.to_string());
        report.send_replace(status);
        return Err(error);
    }
    Ok(status)
}

#[cfg(test)]
mod checkpoint_tests {
    use super::*;
    use crate::{Binding, CharacterId, OwnerId};
    fn record() -> SavedCharacter {
        SavedCharacter {
            binding: Binding {
                character: CharacterId::random(),
                owner: OwnerId::random(),
            },
            world: [1; 32],
            sequence: 1,
            position: theia_core::coordinates::GlobalPosition::new([1., 2., 3.]).unwrap(),
        }
    }
    #[test]
    fn partial_updates_preserve_other_characters_and_reject_overflow_atomically() {
        let mut pending = Mailbox::default();
        let mut rows: Vec<_> = (0..MAX_ACTORS).map(|_| record()).collect();
        assert_eq!(pending.merge(&rows).unwrap(), 1);
        rows[0].sequence = 2;
        assert_eq!(pending.merge(&rows[..1]).unwrap(), 2);
        let mut newer = rows[0];
        newer.sequence = 3;
        assert!(pending.merge(&[newer, record()]).is_err());
        let mut stale = rows[0];
        stale.sequence = 1;
        assert!(pending.merge(&[stale]).is_err());
        newer.binding.owner = OwnerId::random();
        assert!(pending.merge(&[newer]).is_err());
        assert_eq!(pending.take(), (2, rows));
        assert_eq!(pending.merge(&[record()]).unwrap(), 3);
    }
}
