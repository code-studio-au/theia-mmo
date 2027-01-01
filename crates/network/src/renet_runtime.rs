//! Executable Renet bridge. Transport polling and fixed simulation are separate;
//! only superseding inputs/snapshots cross the presentation boundary.
mod admissions;
pub mod avatar_life;
mod checkpoints;
mod combat_interest;
mod confirmation;
pub mod creature_attacks;
pub mod dialogue;
pub mod inventory;
mod local_chat;
mod parties;
mod player_identity;
pub mod player_life;
pub mod progression;
pub mod quest_journal;
pub mod quest_lifecycle;
#[cfg(test)]
mod rc_admission;
mod target_updates;
pub mod test_players;
mod tickets;
mod timing;
use crate::{
    Result,
    client::{State, TransportStats},
    renet_transport::*,
    simulation::World,
    wire::*,
};
pub use admissions::{AccountAdmissions, AdmissionLease, PlayerAdmission};
pub use checkpoints::{ActorCheckpoint, AuthorityCheckpoint, CheckpointBridge};
use renet::{RenetClient, ServerEvent};
#[cfg(feature = "r17l-stress")]
#[cfg_attr(test, allow(dead_code))]
mod worker;
#[cfg(any(not(feature = "r17l-stress"), test))]
use renet::RenetServer;
use renet_netcode::{ConnectToken, NetcodeServerTransport};
use std::{
    collections::{BTreeMap, BTreeSet},
    io::Write,
    net::{SocketAddr, UdpSocket},
    path::Path,
    time::{Duration, SystemTime, UNIX_EPOCH},
};
use theia_core::time::{TickMetrics, TickRate};
pub use tickets::{
    IssuedTicket, TicketIssuer, is_hosted_endpoint, secure_hosted_issuer, secure_issuer,
};
use tokio::{
    sync::{Semaphore, mpsc, oneshot, watch},
    time::{Instant, MissedTickBehavior},
};
#[cfg(all(feature = "r17l-stress", not(test)))]
use worker::Server as RenetServer;

pub fn now() -> Result<Duration> {
    Ok(SystemTime::now().duration_since(UNIX_EPOCH)?)
}

/// Local development issuer. Private signing key stays in memory. Files contain
/// bearer tickets, never the signing key, and must stay outside version control.
pub fn issue_local(socket: UdpSocket, directory: &Path) -> Result<NetcodeServerTransport> {
    let address = socket.local_addr()?;
    issue_local_advertised(socket, directory, vec![address])
}

/// Trusted loopback qualification only: issue per-client tickets for bounded
/// relay endpoints while keeping the private server key in this process.
pub fn issue_local_advertised(
    socket: UdpSocket,
    directory: &Path,
    advertised: Vec<SocketAddr>,
) -> Result<NetcodeServerTransport> {
    let (transport, issuer) = secure_issuer(socket, advertised)?;
    std::fs::create_dir_all(directory)?;
    for id in 1..=MAX_PLAYERS as u64 {
        let ticket = issuer.issue(id, None, 120)?;
        let mut options = std::fs::OpenOptions::new();
        options.write(true).create_new(true);
        #[cfg(unix)]
        {
            use std::os::unix::fs::OpenOptionsExt;
            options.mode(0o600);
        }
        let mut file = options.open(directory.join(format!("client-{id}.token")))?;
        file.write_all(ticket.bytes())?;
        file.flush()?;
    }
    Ok(transport)
}

pub fn read_ticket(bytes: &[u8], address: SocketAddr) -> Result<ConnectToken> {
    if !address.ip().is_loopback() {
        return Err("Invalid local ticket/address".into());
    }
    read_admission_ticket(bytes, address)
}

fn read_admission_ticket(bytes: &[u8], address: SocketAddr) -> Result<ConnectToken> {
    if bytes.len() > 2048 || (!address.ip().is_loopback() && !is_hosted_endpoint(address)) {
        return Err("Invalid game admission ticket/address".into());
    }
    let mut cursor = std::io::Cursor::new(bytes);
    let token = ConnectToken::read(&mut cursor)?;
    if cursor.position() != bytes.len() as u64 {
        return Err("Trailing ticket bytes".into());
    }
    if token.protocol_id != PROTOCOL_ID
        || token
            .server_addresses
            .iter()
            .flatten()
            .any(|a| *a != address)
        || !token.server_addresses.contains(&Some(address))
        || token.expire_timestamp <= now()?.as_secs()
    {
        return Err("Expired or mismatched Renet ticket".into());
    }
    Ok(token)
}

struct Peer {
    party: parties::Peer,
    display_name: Option<theia_core::character_name::CharacterName>,
    appearance: theia_core::appearance::Appearance,
    motion: crate::wire::packed::Sender,
    identity_pending: Option<player_identity::Pending>,
    identity_sent: Option<crate::player_identity_wire::State>,
    avatar_life_sent: Option<crate::avatar_life_wire::Observation>,
    public_attack_sent: Option<crate::creature_attack_wire::Observation>,
    public_population_attack_sent: Option<crate::creature_attack_wire::population::Frame>,
    public_presentation_ready: bool,
    life_sent: Option<crate::simulation::combat::player_life::Observation>,
    lifecycle_requests: u32,
    dialogue: Option<dialogue::Peer>,
    admission: Option<Box<dyn AdmissionLease>>,
    progression: Option<progression::Peer>,
    inventory: Option<inventory::Peer>,
    inventory_requests: u32,
    actor: u64,
    latest: Option<Input>,
    received: u32,
    period: Instant,
    pending_chunk_ack: Option<ChunkReady>,
    offered_generation: u64,
    target_sequence: u64,
    target_accepted: bool,
    target_sent: Option<crate::targeting_wire::State>,
    combat_sent: Option<crate::combat_wire::State>,
    melee_sent: Option<crate::simulation::combat::autoattack::Snapshot>,
    status_sent: Option<crate::status_wire::State>,
    appearance_sent: Option<crate::appearance_wire::State>,
    combat_event_sequence: u64,
    cast_requests: u32,
}

#[derive(Clone, Debug, Default, serde::Serialize)]
pub struct ServerStats {
    pub movement_frames: u64,
    pub movement_bytes: u64,
    pub movement_max_bytes: usize,
    pub movement_skipped: u64,
    pub max_identity_queue_bytes: usize,
    pub party: parties::Stats,
    pub local_chat: local_chat::Stats,
    pub connection_confirmation: confirmation::Stats,
    pub avatar_life_states_sent: u64,
    pub avatar_life_uploads_rejected: u64,
    pub avatar_life_backpressure_disconnects: u64,
    pub avatar_life_max_frame_bytes: usize,
    pub avatar_life_max_queue_bytes: usize,
    pub public_attack_states_sent: u64,
    pub public_attack_uploads_rejected: u64,
    pub public_attack_backpressure_disconnects: u64,
    pub public_attack_max_frame_bytes: usize,
    pub public_attack_max_queue_bytes: usize,
    pub hit_outcomes: Option<crate::simulation::combat::OutcomeMetrics>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub physical_damage: Option<crate::simulation::combat::physical::Metrics>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub white_melee: Option<crate::simulation::combat::white_melee::Metrics>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub ability_damage: Option<crate::simulation::combat::ability_damage::Metrics>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub projectiles: Option<crate::simulation::combat::ProjectileMetrics>,
    pub player_life: Option<crate::simulation::combat::player_life::Metrics>,
    pub creature_pursuit: Option<crate::simulation::combat::player_life::PursuitMetrics>,
    pub creature_threat: Option<crate::simulation::combat::threat::Metrics>,
    pub life_states_sent: u64,
    pub life_states_rejected: u64,
    pub life_backpressure_disconnects: u64,
    pub life_max_frame_bytes: usize,
    pub journal_states_sent: u64,
    pub journal_replies_sent: u64,
    pub journal_requests_forwarded: u64,
    pub journal_requests_ignored: u64,
    pub journal_kills_forwarded: u64,
    pub journal_area_batches_forwarded: u64,
    pub lifecycle_states_sent: u64,
    pub lifecycle_replies_sent: u64,
    pub lifecycle_requests_forwarded: u64,
    pub lifecycle_requests_ignored: u64,
    pub dialogue_requests_accepted: u64,
    pub dialogue_requests_rejected: u64,
    pub dialogue_views_sent: u64,
    pub guide_presences_sent: u64,
    pub dialogue_replies_sent: u64,
    pub dialogue_backpressure_disconnects: u64,
    pub experience_opportunities_forwarded: u64,
    pub progression_states_sent: u64,
    pub quest_states_sent: u64,
    pub reward_opportunities_forwarded: u64,
    pub reward_states_sent: u64,
    pub appearance_states_sent: u64,
    pub player_identity_states_sent: u64,
    pub player_identity_deferred: u64,
    pub patrol: Option<crate::simulation::creatures::Snapshot>,
    pub status_states_sent: u64,
    pub status_backpressure_disconnects: u64,
    pub inventory_states_sent: u64,
    pub inventory_requests_forwarded: u64,
    pub inventory_requests_ignored: u64,
    pub inventory_backpressure_disconnects: u64,
    pub checkpoint_publications: u64,
    pub persistent_spawn_admissions: u64,
    pub test_player_admissions: u64,
    pub test_player_refusals: u64,
    pub combat_states_sent: u64,
    pub melee_states_sent: u64,
    pub melee_requests_accepted: u64,
    pub melee_requests_ignored: u64,
    pub melee_requests_rejected: u64,
    pub combat_events_sent: u64,
    pub combat_backpressure_disconnects: u64,
    pub cast_requests_accepted: u64,
    pub cast_requests_rejected: u64,
    pub cast_requests_ignored: u64,
    pub target_states_sent: u64,
    pub target_states_deferred: u64,
    pub target_selections_accepted: u64,
    pub target_selections_rejected: u64,
    pub terrain_peak_resident: usize,
    pub terrain_generated: u64,
    pub terrain_retired: u64,
    pub terrain_resident: usize,
    pub queued_commands: u64,
    pub max_movement_queue_bytes: usize,
    pub max_event_queue_bytes: usize,
    pub max_pending_inputs: usize,
    pub max_input_batch: usize,
    pub received_inputs: u64,
    pub rejected_inputs: u64,
    pub applied_inputs: u64,
    pub max_players: usize,
    pub skipped_intervals: u64,
    pub wall_seconds: f64,
    pub tick_hz: u32,
    pub chunk_generation: u64,
    pub chunk_rejections: u64,
    pub chunk_blocked_steps: u64,
    pub movement_recoveries: u64,
    pub chunk_unready_steps: u64,
    pub accepted_chunk_ready: u64,
    pub chunk_ready_acks_sent: u64,
    pub chunk_offers_sent: u64,
    pub rejected_chunk_ready: u64,
    pub max_control_batch: usize,
    pub simulation: TimingStats,
    pub io: TimingStats,
}

/// Quantile values are logarithmic histogram upper bounds; maxima are exact.
#[derive(Clone, Debug, Default, serde::Serialize)]
pub struct TimingStats {
    pub samples: u64,
    pub missed_deadlines: u64,
    pub work_p50_upper_us: f64,
    pub work_p95_upper_us: f64,
    pub work_max_us: f64,
    pub lateness_p95_upper_us: f64,
    pub lateness_max_us: f64,
}
impl From<&TickMetrics> for TimingStats {
    fn from(metrics: &TickMetrics) -> Self {
        let micros = |d: Duration| d.as_secs_f64() * 1_000_000.;
        Self {
            samples: metrics.steps,
            missed_deadlines: metrics.missed_deadlines,
            work_p50_upper_us: micros(metrics.work.percentile_upper(50)),
            work_p95_upper_us: micros(metrics.work.percentile_upper(95)),
            work_max_us: micros(metrics.max_work),
            lateness_p95_upper_us: micros(metrics.lateness.percentile_upper(95)),
            lateness_max_us: micros(metrics.max_lateness),
        }
    }
}
impl ServerStats {
    fn observe(&mut self, server: &RenetServer, peers: &BTreeMap<u64, Peer>) {
        self.max_pending_inputs = self
            .max_pending_inputs
            .max(peers.values().filter(|p| p.latest.is_some()).count());
        for id in server.clients_id() {
            self.max_identity_queue_bytes = self
                .max_identity_queue_bytes
                .max(CHANNEL_MEMORY_BYTES - server.channel_available_memory(id, IDENTITY_CHANNEL));
            self.max_movement_queue_bytes = self
                .max_movement_queue_bytes
                .max(CHANNEL_MEMORY_BYTES - server.channel_available_memory(id, MOVEMENT_CHANNEL));
            self.max_event_queue_bytes = self
                .max_event_queue_bytes
                .max(CHANNEL_MEMORY_BYTES - server.channel_available_memory(id, EVENT_CHANNEL));
        }
    }
}

/// Local owner-side world management only; these requests are never client messages.
/// One transaction and one queued command per controller. Loading happens on a
/// blocking worker; publication is serialized with authoritative actor updates.
#[derive(Clone)]
pub struct WorldControl {
    requests: mpsc::Sender<WorldRequest>,
    gate: std::sync::Arc<Semaphore>,
}
pub struct WorldRequests(mpsc::Receiver<WorldRequest>);
pub type ChunkControl = WorldControl;
pub type ChunkRequests = WorldRequests;
enum WorldRequest {
    DevelopmentSpeed(u8, oneshot::Sender<bool>),
    DevelopmentReset(oneshot::Sender<bool>),
    Plan(
        Vec<theia_core::coordinates::ChunkId>,
        oneshot::Sender<Result<crate::chunk_world::LoadPlan>>,
    ),
    Publish(crate::chunk_world::Prepared, oneshot::Sender<Result<u64>>),
    RemoveTarget(theia_core::identity::EntityKey, oneshot::Sender<bool>),
}
pub fn chunk_control() -> (ChunkControl, ChunkRequests) {
    world_control()
}
pub fn world_control() -> (WorldControl, WorldRequests) {
    let (requests, receiver) = mpsc::channel(1);
    (
        WorldControl {
            requests,
            gate: std::sync::Arc::new(Semaphore::new(1)),
        },
        WorldRequests(receiver),
    )
}
impl WorldControl {
    pub async fn development_reset(&self) -> Result<bool> {
        let _permit = self
            .gate
            .clone()
            .try_acquire_owned()
            .map_err(|_| "World transaction already in flight")?;
        let (reply, receive) = oneshot::channel();
        self.requests
            .send(WorldRequest::DevelopmentReset(reply))
            .await?;
        Ok(receive.await?)
    }
    pub async fn development_speed(&self, speed: u8) -> Result<bool> {
        let _permit = self
            .gate
            .clone()
            .try_acquire_owned()
            .map_err(|_| "World transaction already in flight")?;
        let (reply, receive) = oneshot::channel();
        self.requests
            .send(WorldRequest::DevelopmentSpeed(speed, reply))
            .await?;
        Ok(receive.await?)
    }

    /// Trusted local management only; not a client message or combat hot path.
    pub async fn remove_target(&self, key: theia_core::identity::EntityKey) -> Result<bool> {
        let _permit = self
            .gate
            .clone()
            .try_acquire_owned()
            .map_err(|_| "World transaction already in flight")?;
        let (reply, receive) = oneshot::channel();
        self.requests
            .send(WorldRequest::RemoveTarget(key, reply))
            .await?;
        Ok(receive.await?)
    }
    pub async fn replace(&self, required: &[theia_core::coordinates::ChunkId]) -> Result<u64> {
        if required.len() > crate::chunks::MAX_RESIDENT {
            return Err("Chunk request exceeds bounded budget".into());
        }
        let _permit = self
            .gate
            .clone()
            .try_acquire_owned()
            .map_err(|_| "Chunk transaction already in flight")?;
        let (reply, receive) = oneshot::channel();
        self.requests
            .send(WorldRequest::Plan(required.to_vec(), reply))
            .await?;
        let plan = receive.await??;
        // Retain the permit inside the blocking task even if the caller cancels.
        let (candidate, _permit) =
            tokio::task::spawn_blocking(move || (plan.load(), _permit)).await?;
        let (reply, receive) = oneshot::channel();
        self.requests
            .send(WorldRequest::Publish(candidate?, reply))
            .await?;
        receive.await?
    }
}

/// Actual Renet loop with bounded local chunk management. Normal executable map
/// selection is unchanged until the paired client residency gate is qualified.
pub async fn run_server_with_chunks(
    transport: NetcodeServerTransport,
    shutdown: watch::Receiver<bool>,
    world: World,
    requests: ChunkRequests,
) -> Result<ServerStats> {
    run_server_inner(transport, shutdown, world, requests, None, None, None, None).await
}

/// Production owner loop with bounded trusted management; requests are not wire data.
pub async fn run_server_with_world_control(
    transport: NetcodeServerTransport,
    shutdown: watch::Receiver<bool>,
    world: World,
    requests: WorldRequests,
) -> Result<ServerStats> {
    run_server_inner(transport, shutdown, world, requests, None, None, None, None).await
}

type Demand = Option<Vec<theia_core::coordinates::ChunkId>>;
/// Opt-in bounded lookahead policy. One owner task loads off-thread; actor and
/// recovery coverage still revalidate at publication in the authoritative loop.
pub async fn run_server_streaming(
    transport: NetcodeServerTransport,
    shutdown: watch::Receiver<bool>,
    world: World,
) -> Result<ServerStats> {
    if world.chunks().is_none() {
        return Err("Chunk streaming requires a chunk world".into());
    }
    let (control, requests) = chunk_control();
    let (updates, mut demand) = watch::channel::<Demand>(None);
    let mut stop = shutdown.clone();
    let owner = tokio::spawn(async move {
        loop {
            tokio::select! {
                biased;
                _=stop.changed()=>break,
                result=demand.changed()=>{
                    if result.is_err() {break;}
                    let next=demand.borrow_and_update().clone();
                    if let Some(ids)=next {
                        match control.replace(&ids).await {
                            Ok(generation)=>println!("chunk_policy_published generation={generation}"),
                            Err(error)=>eprintln!("chunk_policy_rejected {error}"),
                        }
                    }
                }
            }
        }
    });
    let result = run_server_inner(
        transport,
        shutdown,
        world,
        requests,
        Some(updates),
        None,
        None,
        None,
    )
    .await;
    owner.abort();
    let _ = owner.await;
    let stats = result?;
    println!("transport_summary {}", serde_json::to_string(&stats)?);
    Ok(stats)
}

pub async fn run_server(
    transport: NetcodeServerTransport,
    shutdown: watch::Receiver<bool>,
    world: World,
) -> Result<()> {
    let stats = run_server_measured(transport, shutdown, world).await?;
    println!("transport_summary {}", serde_json::to_string(&stats)?);
    Ok(())
}

/// Same executable loop with returned diagnostics for controlled-network qualification.
pub async fn run_server_measured(
    transport: NetcodeServerTransport,
    shutdown: watch::Receiver<bool>,
    world: World,
) -> Result<ServerStats> {
    let (_, requests) = chunk_control();
    run_server_inner(transport, shutdown, world, requests, None, None, None, None).await
}
/// Opt-in local-issuer persistence bridge. The application owns DB work and
/// stable identities; this authority only restores validated poses and emits
/// checked f64 snapshots through one bounded latest-value channel.
pub async fn run_server_with_checkpoints(
    transport: NetcodeServerTransport,
    shutdown: watch::Receiver<bool>,
    world: World,
    bridge: CheckpointBridge,
) -> Result<ServerStats> {
    if world.procedural().is_none() {
        return Err("Checkpoint bridge requires streamed terrain".into());
    }
    let (_, requests) = world_control();
    let stats = run_server_inner(
        transport,
        shutdown,
        world,
        requests,
        None,
        Some(bridge),
        None,
        None,
    )
    .await?;
    println!("transport_summary {}", serde_json::to_string(&stats)?);
    Ok(stats)
}

/// Account-authorized entry is opt-in; legacy tickets keep their lifetime replay
/// guard. The application must monitor database health and retire leases durably.
pub async fn run_server_with_admissions(
    transport: NetcodeServerTransport,
    shutdown: watch::Receiver<bool>,
    world: World,
    authority: std::sync::Arc<dyn AccountAdmissions>,
) -> Result<ServerStats> {
    let (_, requests) = world_control();
    run_server_with_admissions_and_world_control(transport, shutdown, world, authority, requests)
        .await
}

/// Account admission and trusted in-process owner operations share the simulation loop.
pub async fn run_server_with_admissions_and_world_control(
    transport: NetcodeServerTransport,
    shutdown: watch::Receiver<bool>,
    world: World,
    authority: std::sync::Arc<dyn AccountAdmissions>,
    requests: WorldRequests,
) -> Result<ServerStats> {
    if world.procedural().is_none() || !world.prediction_enabled() || world.dev_tour {
        return Err("Account admission requires normal predicted streamed terrain".into());
    }
    run_server_inner(
        transport,
        shutdown,
        world,
        requests,
        None,
        None,
        Some(authority),
        None,
    )
    .await
}
/// Trusted local editor-test admission. Client identity chooses a checked spawn;
/// no accounts, database or client-supplied coordinates are involved.
pub async fn run_server_with_test_players(
    transport: NetcodeServerTransport,
    shutdown: watch::Receiver<bool>,
    world: World,
    players: test_players::Prepared,
) -> Result<ServerStats> {
    players.validate(&world)?;
    let (_, requests) = world_control();
    let stats = run_server_inner(
        transport,
        shutdown,
        world,
        requests,
        None,
        None,
        None,
        Some(players),
    )
    .await?;
    println!("transport_summary {}", serde_json::to_string(&stats)?);
    Ok(stats)
}

fn admit_peer(
    world: &mut World,
    server: &mut RenetServer,
    client: u64,
    position: Option<theia_core::coordinates::GlobalPosition>,
    admission: Option<Box<dyn AdmissionLease>>,
    current: Instant,
) -> Result<Option<Peer>> {
    let display_name = admission
        .as_ref()
        .map(|a| a.display_name())
        .transpose()?
        .flatten();
    let appearance = admission
        .as_ref()
        .map(|a| a.appearance())
        .transpose()?
        .unwrap_or_default();
    if world.parties_enabled() && display_name.is_none() {
        server.disconnect(client);
        return Ok(None);
    }
    let actor = if let Some(position) = position {
        world.join_restored(position)
    } else {
        world.join()
    };
    let Some(actor) = actor else {
        server.disconnect(client);
        return Ok(None);
    };
    let inventory = admission
        .as_ref()
        .map(|a| a.inventory())
        .transpose()?
        .flatten()
        .map(inventory::Peer::new)
        .transpose()?;
    match (
        world.quest_journal_profile().and_then(|j| j.documents()),
        inventory.as_ref().and_then(|p| p.port.documents.as_deref()),
    ) {
        (None, None) => {}
        (Some(a), Some(b)) if a.hash() == b.hash() => {}
        _ => return Err("Admitted document profile differs from authoritative world".into()),
    }
    match (
        world.reward_profile(),
        inventory.as_ref().and_then(|p| p.port.rewards.as_ref()),
    ) {
        (None, None) => {}
        (Some(a), Some(b)) if a.hash() == b.hash() => {}
        _ => return Err("Admitted reward profile differs from authoritative world".into()),
    }
    match (
        world.vendor_profile(),
        inventory.as_ref().and_then(|p| p.port.vendor.as_ref()),
    ) {
        (None, None) => {}
        (Some(a), Some(b)) if a.hash() == b.hash() => {}
        _ => return Err("Admitted vendor profile differs from authoritative world".into()),
    }
    let mut progression = admission
        .as_ref()
        .map(|a| a.progression())
        .transpose()?
        .flatten()
        .map(progression::Peer::new)
        .transpose()?;
    match (world.progression_profile(), progression.as_ref()) {
        (None, None) => {}
        (Some(a), Some(b)) if a.hash() == b.port.profile.hash() => {}
        _ => return Err("Admitted XP profile differs from authoritative world".into()),
    }
    match (
        world.quest_profile(),
        progression.as_ref().and_then(|p| p.port.quest.as_ref()),
    ) {
        (None, None) => {}
        (Some(a), Some(b)) if a.hash() == b.hash() => {}
        _ => return Err("Admitted objective profile differs from authority".into()),
    }
    match (
        world.quest_lifecycle_profile(),
        progression.as_ref().and_then(|p| p.port.lifecycle.as_ref()),
    ) {
        (None, None) => {}
        (Some(a), Some(b)) if a.hash() == b.hash() => {}
        _ => return Err("Admitted explicit quest profile differs from authority".into()),
    }
    match (
        world.quest_journal_profile(),
        progression.as_ref().and_then(|p| p.port.journal),
    ) {
        (None, None) => {}
        (Some(a), Some(b)) if a.hash() == b => {}
        _ => return Err("Admitted journal profile differs from authoritative World".into()),
    }
    if let Some(owner) = &mut progression {
        owner.journal = quest_journal::Peer::new(
            world,
            world
                .entity_key(actor)
                .ok_or("Journal admission actor missing")?,
        )?;
    }
    let peer = Peer {
        party: parties::Peer::default(),
        display_name,
        appearance,
        motion: Default::default(),
        identity_pending: None,
        identity_sent: None,
        avatar_life_sent: None,
        public_attack_sent: None,
        public_population_attack_sent: None,
        public_presentation_ready: false,
        life_sent: None,
        lifecycle_requests: 0,
        dialogue: world.dialogue_profile().map(|_| dialogue::Peer::default()),
        progression,
        inventory,
        inventory_requests: 0,
        admission,
        actor,
        latest: None,
        received: 0,
        period: current,
        pending_chunk_ack: None,
        offered_generation: 0,
        target_sequence: 0,
        target_accepted: false,
        target_sent: None,
        combat_sent: None,
        melee_sent: None,
        status_sent: None,
        appearance_sent: None,
        combat_event_sequence: 0,
        cast_requests: 0,
    };
    admissions::capture(world, &peer)?;
    if peer.admission.is_some() {
        println!(
            "account_admit {}",
            serde_json::json!({"actor":actor,"epoch":world.epoch(),"position":world.global_position(actor).unwrap().metres(),"input_stream":world.correction(actor).map(|c|c.state.input.stream_epoch)})
        );
    }
    server.send_message(
        client,
        EVENT_CHANNEL,
        Welcome {
            terrain_stream: world.procedural().is_some(),
            id: actor,
            epoch: world.epoch(),
            world: world.identity(),
            origin: world.origin(),
        }
        .encode(),
    );
    println!("player_join id={actor} transport=renet");
    Ok(Some(peer))
}

// Only record the ephemeral world actor and transport metrics. Never log
// admission data, endpoint addresses, account identifiers or message contents.
fn log_close(server: &RenetServer, id: u64, actor: u64, cause: &'static str) {
    let available = server.channel_available_memory(id, EVENT_CHANNEL);
    eprintln!(
        "peer_close actor={actor} cause={cause} event_free_bytes={available} rtt_ms={:.1}",
        server.rtt(id) * 1000.
    );
}

// Combat events are ordered gameplay data. A full reliable queue closes that
// peer instead of silently dropping an event or coalescing through a death.
fn retire_peers(
    server: &mut RenetServer,
    peers: &mut BTreeMap<u64, Peer>,
    world: &mut World,
    ids: &[u64],
) -> Result<()> {
    for &id in ids {
        server.disconnect(id);
        if let Some(peer) = peers.remove(&id) {
            admissions::capture(world, &peer)?;
            world.leave(peer.actor);
            println!("player_leave id={} transport=renet", peer.actor);
        }
    }
    Ok(())
}
fn publish_progression(
    server: &mut RenetServer,
    peers: &mut BTreeMap<u64, Peer>,
    world: &mut World,
    stats: &mut ServerStats,
) -> Result<()> {
    let mut retired = Vec::new();
    for (&id, peer) in peers.iter_mut() {
        let Some(owner) = &mut peer.progression else {
            continue;
        };
        let view = owner.port.state.borrow().clone();
        if view.failed {
            return Err("Earned progression owner failed".into());
        }
        if view.closed {
            log_close(server, id, peer.actor, "progression_closed");
            retired.push(id);
            continue;
        }
        let Some(progress) = view.progress else {
            continue;
        };
        match (&owner.port.quest, &view.quest) {
            (None, None) | (Some(_), Some(_)) => {}
            (Some(_), None) => continue,
            (None, Some(_)) => return Err("Unexpected committed objective state".into()),
        }
        match (&owner.port.lifecycle, &view.lifecycle) {
            (None, None) | (Some(_), Some(_)) => {}
            (Some(_), None) => continue,
            (None, Some(_)) => return Err("Unexpected committed explicit quest state".into()),
        }
        match (owner.port.journal, &view.journal) {
            (None, None) => {}
            (Some(_), None) => continue,
            (Some(expected), Some(journal)) if expected == journal.catalog => {}
            _ => return Err("Unexpected committed expanded journal profile".into()),
        }
        let actor = world
            .entity_key(peer.actor)
            .ok_or("Progression actor missing")?;
        if owner.sent.as_ref() != Some(&progress) {
            let level = owner
                .port
                .profile
                .profile()
                .progress(&progress)
                .map_err(|_| "Invalid committed progression level")?
                .level;
            world.observe_combat_level(peer.actor, level);
            let state = crate::progression_wire::State {
                actor,
                profile_hash: owner.port.profile.hash(),
                progress: progress.clone(),
            };
            let bytes = state.encode(&owner.port.profile)?;
            if !server.can_send_message(id, EVENT_CHANNEL, bytes.len()) {
                log_close(server, id, peer.actor, "progression_backpressure");
                retired.push(id);
                continue;
            }
            server.send_message(id, EVENT_CHANNEL, bytes);
            owner.sent = Some(progress);
            stats.progression_states_sent += 1;
        }
        // XP can stay capped while an objective still advances. Its observation
        // must not be hidden behind an unchanged XP revision/coalescing guard.
        if let (Some(profile), Some(progress)) = (&owner.port.quest, view.quest)
            && owner.quest_sent.as_ref() != Some(&progress)
        {
            let state = crate::quest_wire::State {
                actor,
                profile_hash: profile.hash(),
                progress: progress.clone(),
            };
            let bytes = state.encode(profile)?;
            if !server.can_send_message(id, EVENT_CHANNEL, bytes.len()) {
                log_close(server, id, peer.actor, "quest_backpressure");
                retired.push(id);
                continue;
            }
            server.send_message(id, EVENT_CHANNEL, bytes);
            owner.quest_sent = Some(progress);
            stats.quest_states_sent += 1;
        }
        if let Some(mode) = &mut owner.journal
            && !mode.publish(server, id, world, actor, &owner.port, stats)?
        {
            log_close(server, id, peer.actor, "journal_backpressure");
            retired.push(id);
        }
        if let (Some(mode), Some(profile), Some(progress)) =
            (&mut owner.lifecycle, &owner.port.lifecycle, &view.lifecycle)
            && !mode.publish(
                server,
                id,
                actor,
                profile,
                progress,
                view.lifecycle_reply,
                stats,
            )?
        {
            log_close(server, id, peer.actor, "quest_lifecycle_backpressure");
            retired.push(id);
        }
    }
    retire_peers(server, peers, world, &retired)
}
fn forward_experience_opportunity(
    world: &World,
    peer: &Peer,
    stats: &mut ServerStats,
    fact: crate::simulation::progression::Opportunity,
) -> Result<()> {
    if world.entity_key(peer.actor) != Some(fact.actor) {
        return Err("XP source binding mismatch".into());
    }
    let port = &peer
        .progression
        .as_ref()
        .ok_or("XP fact requires character owner")?
        .port;
    if world
        .progression_profile()
        .is_none_or(|p| p.hash() != port.profile.hash())
    {
        return Err("XP fact profile mismatch".into());
    }
    port.input
        .try_send(progression::Input::Kill(fact.event))
        .map_err(|_| "XP fact queue unavailable")?;
    stats.experience_opportunities_forwarded += 1;
    Ok(())
}
fn forward_experience_opportunities(
    world: &mut World,
    peers: &mut BTreeMap<u64, Peer>,
    stats: &mut ServerStats,
    events: &[crate::simulation::combat::Event],
) -> Result<()> {
    if world.quest_journal_profile().is_some() {
        for peer in peers.values_mut() {
            let owner = peer
                .progression
                .as_mut()
                .ok_or("Journal kill requires owner")?;
            let mode = owner
                .journal
                .as_mut()
                .ok_or("Journal kill requires installed router")?;
            stats.journal_kills_forwarded += mode.kills(world, events, &owner.port)? as u64;
            stats.journal_area_batches_forwarded += u64::from(mode.areas(world, &owner.port)?);
        }
        return Ok(());
    }
    for fact in world.experience_opportunities(events)? {
        let peer = peers
            .values()
            .find(|p| world.entity_key(p.actor) == Some(fact.actor))
            .ok_or("XP source has no admitted peer")?;
        forward_experience_opportunity(world, peer, stats, fact)?;
    }
    Ok(())
}
fn publish_inventory(
    server: &mut RenetServer,
    peers: &mut BTreeMap<u64, Peer>,
    world: &mut World,
    stats: &mut ServerStats,
) -> Result<()> {
    let mut retired = Vec::new();
    for (&id, peer) in peers.iter_mut() {
        let Some(inventory) = &mut peer.inventory else {
            continue;
        };
        if !inventory.needs_publication() {
            continue;
        }
        match inventory.view(
            world
                .entity_key(peer.actor)
                .ok_or("Inventory actor missing")?,
        )? {
            inventory::View::Loading => {}
            inventory::View::Closed => {
                log_close(server, id, peer.actor, "inventory_closed");
                retired.push(id);
            }
            inventory::View::State(state) => {
                let bytes = match &inventory.port.documents {
                    Some(documents) => state.encode_with_documents(documents)?,
                    None => state.encode(&inventory.port.catalog, inventory.port.hash)?,
                };
                if !server.can_send_message(id, EVENT_CHANNEL, bytes.len()) {
                    log_close(server, id, peer.actor, "inventory_backpressure");
                    stats.inventory_backpressure_disconnects += 1;
                    retired.push(id);
                    continue;
                }
                server.send_message(id, EVENT_CHANNEL, bytes);
                inventory.sent(*state);
                stats.inventory_states_sent += 1;
            }
        }
        let actor = world.entity_key(peer.actor).ok_or("Reward actor missing")?;
        if let Some(view) = inventory.rewards_view(actor)? {
            let profile = inventory
                .port
                .rewards
                .as_ref()
                .ok_or("Reward profile missing")?;
            let bytes = view.encode(profile.catalog(), profile.hash())?;
            if !server.can_send_message(id, EVENT_CHANNEL, bytes.len()) {
                log_close(server, id, peer.actor, "rewards_backpressure");
                stats.inventory_backpressure_disconnects += 1;
                retired.push(id);
                continue;
            }
            server.send_message(id, EVENT_CHANNEL, bytes);
            inventory.rewards_sent(view);
            stats.reward_states_sent += 1;
        }
    }
    retire_peers(server, peers, world, &retired)
}
fn forward_reward_opportunity(
    world: &World,
    peer: &Peer,
    stats: &mut ServerStats,
    fact: crate::simulation::rewards::Opportunity,
) -> Result<()> {
    if world.entity_key(peer.actor) != Some(fact.actor) {
        return Err("Earned reward source mismatch".into());
    }
    let port = &peer
        .inventory
        .as_ref()
        .ok_or("Earned reward requires item owner")?
        .port;
    if port
        .rewards
        .as_ref()
        .zip(world.reward_profile())
        .is_none_or(|(a, b)| a.hash() != b.hash())
    {
        return Err("Earned reward profile mismatch".into());
    }
    port.opportunities
        .as_ref()
        .ok_or("Reward opportunity port missing")?
        .try_send(fact)
        .map_err(|_| "Earned reward queue unavailable")?;
    stats.reward_opportunities_forwarded += 1;
    Ok(())
}
fn forward_reward_opportunities(
    world: &World,
    peers: &BTreeMap<u64, Peer>,
    stats: &mut ServerStats,
    events: &[crate::simulation::combat::Event],
) -> Result<()> {
    for fact in world.reward_opportunities(events)? {
        let peer = peers
            .values()
            .find(|p| world.entity_key(p.actor) == Some(fact.actor))
            .ok_or("Earned reward has no admitted peer")?;
        forward_reward_opportunity(world, peer, stats, fact)?;
    }
    Ok(())
}

fn observe_combat_equipment(world: &mut World, peer: &Peer) {
    let Some(actor) = world.entity_key(peer.actor) else {
        return;
    };
    let committed = peer
        .inventory
        .as_ref()
        .and_then(inventory::Peer::combat_equipment);
    world.observe_combat_equipment(actor, committed);
}

fn publish_appearance(
    server: &mut RenetServer,
    peers: &mut BTreeMap<u64, Peer>,
    world: &mut World,
    stats: &mut ServerStats,
) -> Result<()> {
    if world.completed_tick() == 0 {
        return Ok(());
    }
    let mut committed = BTreeMap::new();
    for peer in peers.values() {
        let Some(inventory) = &peer.inventory else {
            continue;
        };
        if !inventory.port.catalog.equipment_enabled() {
            continue;
        }
        let state = inventory.port.state.borrow();
        if state.failed || state.closed {
            continue;
        }
        if let Some(bag) = &state.bag {
            let hand = bag
                .main_hand()
                .map(|s| {
                    inventory
                        .port
                        .catalog
                        .definition(s.item())
                        .and_then(|d| d.main_hand_appearance())
                        .cloned()
                        .ok_or("Committed item has no appearance")
                })
                .transpose()?;
            committed.insert(peer.actor, (inventory.port.hash, hand));
        }
    }
    let mut slow = Vec::new();
    for (&id, peer) in peers.iter_mut() {
        let Some(inventory) = &peer.inventory else {
            continue;
        };
        if !inventory.port.catalog.equipment_enabled() {
            continue;
        }
        let mut actors = Vec::new();
        for player in world.snapshot_for(peer.actor).players {
            if let Some((hash, hand)) = committed.get(&player.id) {
                if hash != &inventory.port.hash {
                    return Err("Visible equipment catalogs differ".into());
                }
                actors.push(crate::appearance_wire::Actor {
                    key: world
                        .entity_key(player.id)
                        .ok_or("Appearance actor missing")?,
                    main_hand: hand.clone(),
                });
            }
        }
        let view = crate::appearance_wire::State {
            epoch: world.epoch(),
            tick: world.completed_tick(),
            catalog_hash: inventory.port.hash,
            actors,
        };
        if peer
            .appearance_sent
            .as_ref()
            .is_some_and(|old| old.same_view(&view))
        {
            continue;
        }
        let bytes = view.encode(&inventory.port.catalog, inventory.port.hash)?;
        if !server.can_send_message(id, EVENT_CHANNEL, bytes.len()) {
            log_close(server, id, peer.actor, "appearance_backpressure");
            stats.inventory_backpressure_disconnects += 1;
            slow.push(id);
            continue;
        }
        server.send_message(id, EVENT_CHANNEL, bytes);
        peer.appearance_sent = Some(view);
        stats.appearance_states_sent += 1;
    }
    retire_peers(server, peers, world, &slow)
}
fn publish_combat_events(
    server: &mut RenetServer,
    peers: &mut BTreeMap<u64, Peer>,
    world: &mut World,
    stats: &mut ServerStats,
    events: &[crate::simulation::combat::Event],
) -> Result<()> {
    if events.is_empty() {
        return Ok(());
    }
    let catalog = world
        .combat_catalog()
        .ok_or("Combat event without catalog")?;
    let tick = world.completed_tick();
    let mut slow = Vec::new();
    let audience: Vec<_> = events
        .iter()
        .map(|e| combat_interest::Audience::new(world, e))
        .collect();
    // Only this publication shares a catalog, tick, epoch and event array.
    let limit = crate::combat_wire::max_batch_events(catalog);
    let mut cache = vec![combat_interest::Encoded::default(); events.len().div_ceil(limit)];
    let mut visible = Vec::with_capacity(events.len());
    for (&id, peer) in peers.iter_mut() {
        let (Some(observer), Some(at)) = (
            world.entity_key(peer.actor),
            world.global_position(peer.actor),
        ) else {
            continue;
        };
        let selected = world.replication_target(peer.actor);
        let party = world
            .party_view(peer.actor)
            .and_then(|v| v.membership.party);
        let members = party.as_ref().map_or(&[][..], |p| p.members.as_slice());
        visible.clear();
        visible.extend(
            audience.iter().enumerate().filter_map(|(index, a)| {
                a.includes(observer, selected, members, at).then_some(index)
            }),
        );
        for (chunk, slot) in visible.chunks(limit).zip(&mut cache) {
            let sequence = peer
                .combat_event_sequence
                .checked_add(1)
                .ok_or("Combat event sequence exhausted")?;
            let bytes = slot.get_or_encode(sequence, chunk, || {
                let batch = crate::combat_wire::Batch {
                    epoch: world.epoch(),
                    sequence,
                    tick,
                    events: chunk.iter().map(|&index| events[index].clone()).collect(),
                };
                let bytes = if let Some(profile) = world.ability_damage_profile() {
                    batch.encode_abilities(
                        world
                            .autoattack_catalog()
                            .ok_or("Ability events require melee profile")?,
                        profile,
                    )?
                } else if let Some(profile) = world.white_melee_profile() {
                    batch.encode_white(
                        catalog,
                        world
                            .autoattack_catalog()
                            .ok_or("Ordinary events require melee profile")?,
                        profile,
                    )?
                } else if let Some(profile) = world.physical_damage_profile() {
                    batch.encode_physical(
                        catalog,
                        world
                            .autoattack_catalog()
                            .ok_or("Physical events require melee profile")?,
                        profile,
                    )?
                } else if let Some(weapons) = world.autoattack_catalog() {
                    batch.encode_melee(catalog, weapons)?
                } else {
                    batch.encode(catalog)?
                };
                Ok(bytes)
            })?;
            if !server.can_send_message(id, EVENT_CHANNEL, bytes.len()) {
                log_close(server, id, peer.actor, "combat_events_backpressure");
                slow.push(id);
                break;
            }
            server.send_message(id, EVENT_CHANNEL, bytes);
            peer.combat_event_sequence = sequence;
            stats.combat_events_sent += chunk.len() as u64;
        }
    }
    stats.combat_backpressure_disconnects += slow.len() as u64;
    retire_peers(server, peers, world, &slow)?;
    Ok(())
}
fn publish_status_state(
    server: &mut RenetServer,
    peers: &mut BTreeMap<u64, Peer>,
    world: &mut World,
    stats: &mut ServerStats,
) -> Result<()> {
    let Some(catalog) = world.combat_status_catalog() else {
        return Ok(());
    };
    let mut slow = Vec::new();
    for (&id, peer) in peers.iter_mut() {
        let view = crate::status_wire::State {
            epoch: world.epoch(),
            tick: world.completed_tick(),
            rate: world.tick_rate(),
            statuses: world
                .combat_status_snapshot(peer.actor)
                .ok_or("Status peer without actor")?,
        };
        if peer
            .status_sent
            .as_ref()
            .is_some_and(|old| old.same_view(&view))
        {
            continue;
        }
        let bytes = view.encode(catalog)?;
        if !server.can_send_message(id, EVENT_CHANNEL, bytes.len()) {
            log_close(server, id, peer.actor, "status_backpressure");
            slow.push(id);
            continue;
        }
        server.send_message(id, EVENT_CHANNEL, bytes);
        peer.status_sent = Some(view);
        stats.status_states_sent += 1;
    }
    stats.status_backpressure_disconnects += slow.len() as u64;
    retire_peers(server, peers, world, &slow)
}
fn publish_melee_state(
    server: &mut RenetServer,
    peers: &mut BTreeMap<u64, Peer>,
    world: &mut World,
    stats: &mut ServerStats,
) -> Result<()> {
    let Some(catalog) = world.autoattack_catalog() else {
        return Ok(());
    };
    let mut slow = Vec::new();
    for (&id, peer) in peers.iter_mut() {
        let view = world
            .autoattack_snapshot(peer.actor)
            .ok_or("Melee peer without actor")?;
        let same = peer.melee_sent.as_ref().is_some_and(|old| {
            let mut previous = old.clone();
            previous.tick = view.tick;
            previous == view
        });
        if same {
            continue;
        }
        let bytes = crate::combat_wire::melee::encode_state(&view, catalog)?;
        if !server.can_send_message(id, EVENT_CHANNEL, bytes.len()) {
            log_close(server, id, peer.actor, "melee_backpressure");
            slow.push(id);
            continue;
        }
        server.send_message(id, EVENT_CHANNEL, bytes);
        peer.melee_sent = Some(view);
        stats.melee_states_sent += 1;
    }
    stats.combat_backpressure_disconnects += slow.len() as u64;
    retire_peers(server, peers, world, &slow)
}
fn publish_combat_state(
    server: &mut RenetServer,
    peers: &mut BTreeMap<u64, Peer>,
    world: &mut World,
    stats: &mut ServerStats,
) -> Result<()> {
    let Some(catalog) = world.combat_catalog() else {
        return Ok(());
    };
    let mut slow = Vec::new();
    for (&id, peer) in peers.iter_mut() {
        let view = crate::combat_wire::State::new(
            world.epoch(),
            world
                .combat_snapshot(peer.actor)
                .ok_or("Combat peer without actor")?,
            catalog,
        )?;
        if peer
            .combat_sent
            .as_ref()
            .is_some_and(|old| old.same_view(&view))
        {
            continue;
        }
        let bytes = view.encode(catalog)?;
        if !server.can_send_message(id, EVENT_CHANNEL, bytes.len()) {
            log_close(server, id, peer.actor, "combat_state_backpressure");
            slow.push(id);
            continue;
        }
        server.send_message(id, EVENT_CHANNEL, bytes);
        peer.combat_sent = Some(view);
        stats.combat_states_sent += 1;
    }
    stats.combat_backpressure_disconnects += slow.len() as u64;
    retire_peers(server, peers, world, &slow)?;
    Ok(())
}
#[allow(clippy::too_many_arguments)]
async fn run_server_inner(
    transport: NetcodeServerTransport,
    mut shutdown: watch::Receiver<bool>,
    mut world: World,
    mut requests: ChunkRequests,
    demand: Option<watch::Sender<Demand>>,
    mut checkpoints: Option<CheckpointBridge>,
    authority: Option<std::sync::Arc<dyn AccountAdmissions>>,
    test_players: Option<test_players::Prepared>,
) -> Result<ServerStats> {
    world.require_client_chunks()?;
    if (world.local_chat_area().is_some() || world.parties_enabled()) && authority.is_none() {
        return Err("Social features require authorized named admissions".into());
    }
    let mut chat = local_chat::Bridge::new(&world)?;
    let public_presentation_enabled = world.public_creature_attack_profile().is_some()
        || world.public_population_attack_profile().is_some()
        || world.public_avatar_life_profile().is_some();
    let config = if public_presentation_enabled {
        connection_config_with_public_presentation()
    } else {
        connection_config()
    };
    #[cfg(feature = "r17l-stress")]
    let config =
        if checkpoints.is_some() && std::env::var("R17L_COMPARE_BUDGET").as_deref() == Ok("1") {
            println!("stress_server_budget=4800");
            renet::ConnectionConfig {
                available_bytes_per_tick: 4800,
                ..config
            }
        } else {
            config
        };
    #[cfg(any(not(feature = "r17l-stress"), test))]
    let (mut server, mut transport) = (RenetServer::new(config), transport);
    #[cfg(all(feature = "r17l-stress", not(test)))]
    let (mut server, mut transport) = worker::Transport::setup(
        config,
        transport,
        checkpoints.is_some()
            && authority.is_none()
            && std::env::var("R17L_NETWORK_WORKER").as_deref() == Ok("1"),
    )?;
    let mut stats = ServerStats::default();
    let mut identity_tick = None;
    let mut peers = BTreeMap::<u64, Peer>::new();
    let mut pending = BTreeMap::<u64, admissions::Pending>::new();
    let mut confirmations = confirmation::Gate::default();
    // A local ticket may create only one session in this server lifetime.
    let mut spent = BTreeSet::new();
    let mut io = tokio::time::interval(Duration::from_millis(5));
    io.set_missed_tick_behavior(MissedTickBehavior::Skip);
    let rate = world.tick_rate();
    let mut tick = tokio::time::interval(rate.period());
    tick.set_missed_tick_behavior(MissedTickBehavior::Skip);
    let mut last = Instant::now();
    let mut metrics = TickMetrics::default();
    let mut io_metrics = TickMetrics::default();
    #[cfg(feature = "r17l-stress")]
    let (mut delayed, mut expensive, mut overlapped, mut sim_end) =
        (0u64, 0u64, 0u64, None::<Instant>);
    let mut combat_events = Vec::with_capacity(crate::simulation::combat::MAX_STEP_EVENTS);
    let mut trace = timing::Trace::enabled();
    let wall_start = Instant::now();
    let mut previous_scheduled: Option<Instant> = None;
    #[cfg(feature = "r17l-stress")]
    let split = checkpoints.is_some()
        && std::env::var("R17L_NETWORK_WORKER").as_deref() != Ok("1")
        && std::env::var("R17L_SPLIT_STEP").as_deref() == Ok("1");
    #[cfg(feature = "r17l-stress")]
    let (mut in_step, mut during_misses) = (0u64, 0u64);
    #[cfg(feature = "r17l-stress")]
    let mut slot = Some(Box::new(world));
    let result: Result<()> = async {
        loop {
        #[cfg(not(feature="r17l-stress"))]
        let world=&mut world;
        #[cfg(feature="r17l-stress")]
        let world=slot.as_deref_mut().expect("world returned before dispatch");
        tokio::select! {
            biased;
            _ = shutdown.changed() => break,
            scheduled = tick.tick() => {
                let started = Instant::now();
                if let Some(t)=&mut trace {t.begin(started,scheduled,peers.len());}
                if let Some(previous) = previous_scheduled {
                    let intervals = scheduled.duration_since(previous).as_nanos() / rate.period().as_nanos();
                    stats.skipped_intervals = stats.skipped_intervals.saturating_add(intervals.saturating_sub(1) as u64);
                }
                previous_scheduled = Some(scheduled);
                let mut revoked = Vec::new();
                for (&id, peer) in &peers {
                    if let Some(admission) = &peer.admission && !admission.live()? {
                        log_close(&server, id, peer.actor, "admission_revoked");
                        revoked.push(id);
                    }
                }
                retire_peers(&mut server, &mut peers, world, &revoked)?;
                for peer in peers.values_mut() {
                    if let Some(input) = peer.latest.take() && world.input(peer.actor, input) { stats.applied_inputs += 1; }
                }
                for peer in peers.values() { observe_combat_equipment(world, peer); }
                if let Some(t)=&mut trace {t.mark(3);}
                #[cfg(not(feature="r17l-stress"))]
                let snapshot=if let Some(t)=&mut trace {
                    let mut phase=3;
                    world.step_observed(|| {phase+=1;t.mark(phase);})
                } else {world.step()};
                #[cfg(feature="r17l-stress")]
                let snapshot = if split {
                    let mut owned=slot.take().expect("one world step in flight");
                    let mut step=tokio::task::spawn_blocking(move || {
                        let frame=owned.step();
                        (owned,frame)
                    });
                    // Renet retains inbound messages until the normal dispatch path.
                    // Always recover the world before propagating a transport error.
                    let mut failure=None;
                    let (returned,frame)=loop {
                        tokio::select! {
                            biased;
                            value=&mut step => break value?,
                            due=io.tick(), if failure.is_none() => {
                                let now=Instant::now();
                                let delta=now.saturating_duration_since(last);
                                last=now;
                                server.update(delta);
                                if let Err(e)=transport.update(delta,&mut server) {
                                    failure=Some(e);
                                } else {
                                    transport.send_packets(&mut server);
                                }
                                let work=now.elapsed();
                                let late=now.saturating_duration_since(due);
                                let budget=Duration::from_millis(5);
                                io_metrics.record_budget(budget,work,late);
                                in_step+=1;
                                if work+late>=budget {
                                    during_misses+=1;
                                    if work>=budget { expensive+=1; } else { delayed+=1; }
                                }
                            }
                        }
                    };
                    slot=Some(returned);
                    if let Some(e)=failure {
                        #[cfg(test)]
                        let e=e.into();
                        return Err(e);
                    }
                    frame
                } else {world.step()};
                #[cfg(feature="r17l-stress")]
                let world=slot.as_deref_mut().expect("world returned before replication");
                if let Some(t)=&mut trace {t.mark(6);}
                world.prepare_views();
                avatar_life::publish(&mut server,&mut peers,world,&mut stats)?;
                creature_attacks::publish(&mut server,&mut peers,world,&mut stats)?;
                player_life::publish(&mut server,&mut peers,world,&mut stats)?;
                stats.patrol = world.patrol_snapshot();
                stats.hit_outcomes = world.combat_outcome_metrics();
                stats.physical_damage = world.physical_damage_metrics();
                stats.white_melee=world.white_melee_metrics();stats.ability_damage=world.ability_damage_metrics();
                stats.projectiles = world.projectile_metrics();
                if !crate::optimise::enabled(crate::optimise::METRICS) {
                    stats.creature_pursuit = world.creature_pursuit_metrics();
                    stats.creature_threat = world.creature_threat_metrics();
                }
                if let Some(t)=&mut trace {t.mark(7);}
                for peer in peers.values() { admissions::capture(world, peer)?; }
                if let Some(bridge)=&mut checkpoints {
                    stats.checkpoint_publications+=u64::from(bridge.capture(world,&peers));
                }
                if world.combat_enabled() {
                    let events = world.combat_events().to_vec();
                    forward_reward_opportunities(world, &peers, &mut stats, &events)?;
                    forward_experience_opportunities(world, &mut peers, &mut stats, &events)?;
                    publish_combat_events(&mut server, &mut peers, world, &mut stats, &events)?;
                }
                if let Some(t)=&mut trace {t.mark(8);}
                let grid = world.interest();
                for (&id,peer) in &mut peers {
                    let view=if world.procedural().is_some(){grid.view(peer.actor)}else{snapshot.clone()};
                    let Ok(bytes)=peer.motion.encode(view,peer.actor,world.replication_target(peer.actor),grid.incoming(peer.actor)) else {
                        log_close(&server,id,peer.actor,"movement_encoding");
                        server.disconnect(id);
                        continue;
                    };
                    if server.can_send_message(id,MOVEMENT_CHANNEL,bytes.len()){
                        stats.movement_frames+=1;
                        stats.movement_bytes+=bytes.len() as u64;
                        stats.movement_max_bytes=stats.movement_max_bytes.max(bytes.len());
                        server.send_message(id,MOVEMENT_CHANNEL,bytes);
                    } else {stats.movement_skipped+=1;}
                    if world.procedural().is_some() && let Some(correction)=world.correction(peer.actor) {
                        let bytes=if world.development_speed_enabled() {crate::development::encode(correction)?} else if world.classic_enabled() {crate::classic_wire::encode_correction(correction)?} else {correction.encode()?};
                        server.send_message(id,MOVEMENT_CHANNEL,bytes);
                    }
                }
                if let Some(t)=&mut trace {t.mark(9);}
                for (&id, peer) in &mut peers {
                    if world.targeting_enabled() {
                        let view = crate::targeting_wire::State::new(world.epoch(), snapshot.tick,
                            peer.target_sequence, peer.target_accepted, world.targeting_snapshot(peer.actor).unwrap());
                        target_updates::publish(&mut server, id, &mut peer.target_sent, view, &mut stats)?;
                    }
                    if let Some(report) = &peer.pending_chunk_ack {
                        let bytes = encode(&ChunkEvent::Ack(ChunkAck::new(report, snapshot.tick)))?;
                        if server.can_send_message(id, EVENT_CHANNEL, bytes.len()) {
                            server.send_message(id, EVENT_CHANNEL, bytes);
                            peer.pending_chunk_ack = None;
                            stats.chunk_ready_acks_sent += 1;
                        }
                    }
                }
                publish_combat_state(&mut server, &mut peers, world, &mut stats)?;
                world.clear_views();
                publish_melee_state(&mut server, &mut peers, world, &mut stats)?;
                publish_status_state(&mut server,&mut peers,world,&mut stats)?;
                dialogue::publish(&mut server,&mut peers,world,&mut stats)?;
                parties::publish(&mut server,&mut peers,world,&mut stats.party)?;
                if let Some(chat)=&mut chat {
                    chat.sync(&peers,world)?;
                    chat.flush(&mut server,&peers,&mut stats.local_chat)?;
                }
                if let Some(t)=&mut trace {t.mark(10);}
                stats.observe(&server, &peers);
                let elapsed=started.elapsed();
                metrics.record(rate, elapsed, started.saturating_duration_since(scheduled));
                if let Some(t)=&mut trace {t.mark(11);t.finish(elapsed);}
                #[cfg(feature = "r17l-stress")]
                { sim_end=Some(Instant::now()); }
            }
            Some(request) = requests.0.recv() => {
                match request {
                    WorldRequest::DevelopmentSpeed(speed,reply)=>{let _=reply.send(world.set_development_speed(speed));}
                    WorldRequest::DevelopmentReset(reply)=>{let _=reply.send(world.reset_development_position());}
                    WorldRequest::RemoveTarget(key,reply)=>{let _=reply.send(world.remove_development_target(key));}
                    WorldRequest::Plan(ids, reply) => { let _ = reply.send(world.plan_chunks(&ids)); }
                    WorldRequest::Publish(candidate, reply) => {
                        let result = world.activate_chunks(candidate).map(|()| world.chunks().unwrap().residency().generation());
                        let _ = reply.send(result);
                    }
                }
            }
            scheduled = io.tick() => {
                let terrain_start=trace.as_ref().map(|_| Instant::now());
                if let Some(authority) = &authority {
                    let retained = authority.retained_positions()?;
                    world.poll_terrain_keeping(&retained.into_iter().flatten().collect::<Vec<_>>())?;
                } else if let Some(bridge)=&checkpoints {world.poll_terrain_keeping(&bridge.pending())?;}
                else if let Some(players)=&test_players {world.poll_terrain_keeping(&players.positions())?;}
                else {world.poll_terrain();}
                if let Some(error) = world.procedural().and_then(|t| t.error.as_ref()) { return Err(error.clone().into()); }
                if let Some(terrain) = world.procedural() {
                    stats.terrain_peak_resident=stats.terrain_peak_resident.max(terrain.patches.len());
                    stats.terrain_generated=terrain.generated;
                    stats.terrain_retired=terrain.retired;
                    stats.terrain_resident=terrain.patches.len();
                }
                let current = Instant::now();
                if let (Some(t),Some(start))=(&mut trace,terrain_start) {t.io(0,start);}
                let delta = current.saturating_duration_since(last); last = current;
                server.update(delta);
                transport.update(delta, &mut server)?;
                while let Some(event) = server.get_event() {
                    match event {
                        ServerEvent::ClientConnected { client_id } => {
                            confirmations.connected(client_id, current, &mut server);
                        }
                        ServerEvent::ClientDisconnected { client_id, reason } => {
                            confirmations.disconnected(client_id);
                            pending.remove(&client_id);
                            if let Some(bridge)=&mut checkpoints {stats.checkpoint_publications+=u64::from(bridge.capture(world,&peers));}
                            if let Some(peer) = peers.remove(&client_id) {
                                eprintln!("peer_closed actor={} transport=renet reason={reason:?}", peer.actor);
                                admissions::capture(world,&peer)?;
                                world.leave(peer.actor); println!("player_leave id={} transport=renet", peer.actor);
                            }
                        }
                    }
                }
                for client_id in confirmations.poll(&mut server, current) {
                    if let Some(authority) = &authority {
                        if peers.contains_key(&client_id) || pending.contains_key(&client_id) {server.disconnect(client_id);continue;}
                        let Some(data) = transport.user_data(client_id) else {server.disconnect(client_id);continue;};
                        let Some(admission) = authority.clone().consume(client_id, &data)? else {server.disconnect(client_id);continue;};
                        pending.insert(client_id, admissions::Pending {admission, deadline:current+Duration::from_secs(10)});
                        continue;
                    }
                    if !spent.insert(client_id) {server.disconnect(client_id);continue;}
                    let restored=if let Some(players)=&test_players {
                        let Some(position)=players.position(client_id) else {
                            stats.test_player_refusals+=1;
                            server.disconnect(client_id);
                            continue;
                        };
                        Some(position)
                    } else {checkpoints.as_ref().and_then(|b|b.position(client_id))};
                    if let Some(peer) = admit_peer(world, &mut server, client_id, restored, None, current)? {
                        if let Some(bridge)=&mut checkpoints {
                            bridge.admitted(client_id);
                            println!("persistent_admit {}",serde_json::json!({"client_id":client_id,"actor":peer.actor,"epoch":world.epoch(),"position":world.global_position(peer.actor).unwrap().metres()}));
                        }
                        if test_players.is_some() {
                            stats.test_player_admissions+=1;
                            println!("test_player_admit {}",serde_json::json!({"client_id":client_id,"actor":peer.actor,"position":world.global_position(peer.actor).unwrap().metres()}));
                        } else {stats.persistent_spawn_admissions+=u64::from(restored.is_some());}
                        peers.insert(client_id, peer);
                    }
                }
                stats.connection_confirmation = confirmations.stats.clone();
                // Connected peers wait for the saved pose's collision publication;
                // no Welcome or actor is created against unprepared geometry.
                let mut completed = Vec::new();
                for (&id, reservation) in &pending {
                    if !server.is_connected(id) || current >= reservation.deadline || !reservation.admission.lease.live()? {
                        server.disconnect(id); completed.push((id, false));
                    } else if world.terrain_prepared_for(reservation.admission.position) {
                        completed.push((id, true));
                    }
                }
                for (id, ready) in completed {
                    let reservation = pending.remove(&id).unwrap();
                    if ready {
                        let PlayerAdmission {position, lease} = reservation.admission;
                        if let Some(peer) = admit_peer(world, &mut server, id, Some(position), Some(lease), current)? {
                            stats.persistent_spawn_admissions += 1;
                            peers.insert(id, peer);
                        }
                    }
                }
                if let Some(chat)=&mut chat { chat.sync(&peers,world)?; }
                let tail=trace.as_mut().map(|t| {t.io(1,current);Instant::now()});
                let mut retired_combat_peers = Vec::new();
                for (&id, peer) in &mut peers {
                    if let Some(admission) = &peer.admission && !admission.live()? {
                        log_close(&server, id, peer.actor, "admission_revoked"); server.disconnect(id); retired_combat_peers.push(id); continue;
                    }
                    if current.duration_since(peer.period) >= Duration::from_secs(1) { peer.period = current; peer.received = 0; peer.cast_requests = 0; peer.inventory_requests = 0; peer.lifecycle_requests = 0; }
                    if public_presentation_enabled && let Some(bytes)=server.receive_message(id, CRITICAL_PRESENTATION_CHANNEL) {
                        if crate::avatar_life_wire::is_state(&bytes) {stats.avatar_life_uploads_rejected+=1;} else {stats.public_attack_uploads_rejected+=1;}
                        log_close(&server, id, peer.actor, "invalid_presentation"); server.disconnect(id); retired_combat_peers.push(id); continue;
                    }
                    let mut controls = 0;
                    let mut invalid_control = false;
                    for _ in 0..8 {
                        let Some(bytes) = server.receive_message(id, EVENT_CHANNEL) else { break; };
                        controls += 1; peer.received += 1;
                        if peer.received > 180 || (world.chunks().is_none() && world.procedural().is_none()) {
                            invalid_control = true; stats.rejected_chunk_ready += 1; break;
                        }
                        if bytes.starts_with(crate::party_wire::REQUEST_TAG) {
                            if parties::request(peer,world,&bytes,&mut stats.party).is_err() {invalid_control=true;break;}
                            continue;
                        }
                        if bytes.starts_with(crate::party_wire::STATE_TAG) {
                            stats.party.invalid_uploads+=1;invalid_control=true;break;
                        }
                        if bytes.starts_with(crate::chat_wire::REQUEST_TAG) {
                            let Some(chat)=&mut chat else {stats.local_chat.disabled_uploads+=1;invalid_control=true;break;};
                            if chat.request(peer,world,&bytes,&mut stats.local_chat).is_err() {invalid_control=true;break;}
                            continue;
                        }
                        if bytes.starts_with(crate::chat_wire::DELIVERY_TAG) || bytes.starts_with(crate::chat_wire::REPLY_TAG) {
                            stats.local_chat.forged_deliveries+=1;invalid_control=true;break;
                        }
                        if crate::avatar_life_wire::is_state(&bytes) {
                            stats.avatar_life_uploads_rejected+=1;invalid_control=true;break;
                        }
                        if crate::creature_attack_wire::is_state(&bytes) || crate::creature_attack_wire::population::is_state(&bytes) {
                            stats.public_attack_uploads_rejected+=1;invalid_control=true;break;
                        }
                        if crate::player_life_wire::is_any_state(&bytes) {
                            stats.life_states_rejected+=1;invalid_control=true;break;
                        }
                        if bytes.starts_with(crate::dialogue_wire::REQUEST_TAG) {
                            let Some(dialogue)=&mut peer.dialogue else {stats.dialogue_requests_rejected+=1;invalid_control=true;break;};
                            if dialogue.request(world,peer.actor,&bytes,&mut stats,peer.progression.as_mut()).is_err() {invalid_control=true;break;}
                            continue;
                        }
                        if bytes.starts_with(crate::quest_journal_wire::REQUEST_TAG) {
                            peer.lifecycle_requests+=1;
                            if peer.lifecycle_requests>8 {invalid_control=true;break;}
                            let Some(owner)=&mut peer.progression else {invalid_control=true;break;};
                            let Some(mode)=&mut owner.journal else {invalid_control=true;break;};
                            match mode.request(world,&bytes,&owner.port) {
                                Ok(true)=>stats.journal_requests_forwarded+=1,
                                Ok(false)=>stats.journal_requests_ignored+=1,
                                Err(_)=>{invalid_control=true;break;},
                            }
                            continue;
                        }
                        if bytes.starts_with(crate::quest_lifecycle_wire::REQUEST_TAG) {
                            peer.lifecycle_requests+=1;
                            if peer.lifecycle_requests>8 {invalid_control=true;break;}
                            let Some(owner)=&mut peer.progression else {invalid_control=true;break;};
                            let Some(mode)=&mut owner.lifecycle else {invalid_control=true;break;};
                            match mode.request(world,peer.actor,&bytes,&owner.port) {
                                Ok(true)=>stats.lifecycle_requests_forwarded+=1,
                                Ok(false)=>stats.lifecycle_requests_ignored+=1,
                                Err(_)=>{invalid_control=true;break;},
                            }
                            continue;
                        }
                        if bytes.starts_with(crate::inventory_wire::REQUEST_TAG) || bytes.starts_with(crate::inventory_wire::ITEM_REQUEST_TAG) || bytes.starts_with(crate::reward_wire::REQUEST_TAG) || bytes.starts_with(crate::reward_wire::PICKUP_TAG) || bytes.starts_with(crate::vendor_wire::REQUEST_TAG) || bytes.starts_with(crate::document_wire::REQUEST_TAG) {
                            peer.inventory_requests+=1;
                            if peer.inventory_requests>8 {invalid_control=true;break;}
                            let Some(inventory)=&mut peer.inventory else {invalid_control=true;break;};
                            match inventory.request_in_world(world,peer.actor,&bytes) {
                                Ok(true)=>stats.inventory_requests_forwarded+=1,
                                Ok(false)=>stats.inventory_requests_ignored+=1,
                                Err(_)=>{invalid_control=true;break;},
                            }
                            continue;
                        }
                        if bytes.starts_with(crate::combat_wire::melee::REQUEST_TAG) {
                            peer.cast_requests += 1;
                            if !world.autoattack_enabled() || peer.cast_requests > 10 {
                                stats.melee_requests_rejected += 1; invalid_control=true; break;
                            }
                            let command = match crate::combat_wire::melee::decode_request(&bytes) {
                                Ok(command)=>command,
                                Err(_)=>{stats.melee_requests_rejected+=1;invalid_control=true;break;}
                            };
                            observe_combat_equipment(world,peer);
                            match world.request_autoattack(peer.actor,command).outcome {
                                crate::simulation::combat::autoattack::Outcome::Ignored=>stats.melee_requests_ignored+=1,
                                crate::simulation::combat::autoattack::Outcome::Rejected(_)=>stats.melee_requests_rejected+=1,
                                _=>stats.melee_requests_accepted+=1,
                            }
                            continue;
                        }
                        if bytes.starts_with(crate::combat_wire::REQUEST_TAG) {
                            peer.cast_requests += 1;
                            if !world.combat_enabled() || peer.cast_requests > 10 || combat_events.len()+2 > world.combat_step_event_budget() {
                                stats.cast_requests_rejected += 1; invalid_control=true; break;
                            }
                            let command = match crate::combat_wire::Request::decode(&bytes, world.combat_catalog().unwrap())
                                .and_then(|message| message.command(world.combat_catalog().unwrap())) {
                                Ok(command)=>command,
                                Err(_)=>{stats.cast_requests_rejected+=1;invalid_control=true;break;}
                            };
                            observe_combat_equipment(world,peer);
                            let result=world.cast(peer.actor,command);
                            use crate::simulation::combat::Outcome;
                            match result.reply.outcome {
                                Outcome::Ignored=>stats.cast_requests_ignored+=1,
                                Outcome::Rejected(reason)=>{
                                    #[cfg(feature="r17l-stress")]
                                    println!("reject peer={id} sequence={} reason={reason:?}",result.reply.sequence);
                                    let _ = reason;
                                    stats.cast_requests_rejected+=1;
                                },
                                Outcome::Started {..} | Outcome::Queued {..}=>stats.cast_requests_accepted+=1,
                            }
                            // Route the bounded result batch after the peer loop:
                            // a solo tag owner can differ from the final caster.
                            combat_events.extend(result.events);
                            continue;
                        }
                        if bytes.starts_with(crate::targeting_wire::SELECTION_TAG) {
                            if !world.targeting_enabled() { invalid_control=true; stats.target_selections_rejected+=1; break; }
                            let message = match crate::targeting_wire::Selection::decode(&bytes) {
                                Ok(message)=>message,
                                Err(_)=>{invalid_control=true;stats.target_selections_rejected+=1;break;}
                            };
                            if message.epoch!=world.epoch() || message.sequence<=peer.target_sequence
                                || message.sequence.saturating_sub(peer.target_sequence)>128 {
                                stats.target_selections_rejected+=1;continue;
                            }
                            peer.target_sequence=message.sequence;
                            peer.target_accepted=world.select_target(peer.actor,message.target.map(|entity|
                                theia_core::identity::EntityKey {epoch:theia_core::identity::WorldEpoch::new(message.epoch).unwrap(),entity}));
                            if peer.target_accepted {stats.target_selections_accepted+=1;} else {stats.target_selections_rejected+=1;}
                            continue;
                        }
                        match ChunkReady::decode(&bytes) {
                            Ok(message) => {
                                if world.client_ready(peer.actor, &message) {
                                    stats.accepted_chunk_ready += 1;
                                    peer.public_presentation_ready = true;
                                    println!("chunk_ready actor={} sequence={} chunks={}", peer.actor, message.sequence, message.chunks.len());
                                    peer.pending_chunk_ack = Some(message);
                                } else { stats.rejected_chunk_ready += 1; }
                            }
                            Err(_) => { invalid_control = true; stats.rejected_chunk_ready += 1; break; }
                        }
                    }
                    stats.max_control_batch = stats.max_control_batch.max(controls);
                    if invalid_control { peer.latest = None; log_close(&server, id, peer.actor, "invalid_control"); server.disconnect(id); if world.combat_enabled() { retired_combat_peers.push(id); } continue; }
                    let mut batch = 0;
                    for _ in 0..32 {
                        let Some(bytes) = server.receive_message(id, MOVEMENT_CHANNEL) else { break; };
                        peer.received += 1;
                        batch += 1; stats.received_inputs += 1;
                        if peer.received > 180 { stats.rejected_inputs += 1; peer.latest = None; log_close(&server, id, peer.actor, "input_limit"); server.disconnect(id); break; }
                        if peer.motion.acknowledge(&bytes){continue;}
                        if world.prediction_enabled() {
                            match if world.classic_enabled() {crate::classic_wire::decode_commands(&bytes)} else {crate::prediction_wire::Commands::decode(&bytes)} {
                                Ok(packet) => {stats.queued_commands += world.command(peer.actor,&packet) as u64;}
                                Err(_) => {stats.rejected_inputs += 1; log_close(&server, id, peer.actor, "invalid_command"); server.disconnect(id); break;}
                            }
                            continue;
                        }
                        match Input::decode(&bytes) {
                            Ok(input) => {
                                if input.epoch != world.epoch() { stats.rejected_inputs += 1; continue; }
                                if peer.latest.is_none_or(|old| input.sequence > old.sequence) { peer.latest = Some(input); }
                            }
                            Err(_) => { stats.rejected_inputs += 1; peer.latest = None; log_close(&server, id, peer.actor, "invalid_input"); server.disconnect(id); break; }
                        }
                    }
                    stats.max_input_batch = stats.max_input_batch.max(batch);
                    if let Some(chunks)=world.chunks() {
                        let generation=chunks.residency().generation();
                        if peer.offered_generation!=generation {
                            let offer=ChunkOffer {version:VERSION,epoch:world.epoch(),generation,chunks:chunks.residency().loaded().iter().map(|id|[id.x,id.z]).collect()};
                            let bytes=encode(&ChunkEvent::Offer(offer))?;
                            if server.can_send_message(id,EVENT_CHANNEL,bytes.len()) {
                                server.send_message(id,EVENT_CHANNEL,bytes);peer.offered_generation=generation;stats.chunk_offers_sent+=1;
                            }
                        }
                    }
                }
                {
                    retired_combat_peers.extend(peers.keys().copied().filter(|id| !server.is_connected(*id)));
                    retired_combat_peers.sort_unstable(); retired_combat_peers.dedup();
                    if !combat_events.is_empty() {
                    forward_reward_opportunities(world,&peers,&mut stats,&combat_events)?;
                    forward_experience_opportunities(world,&mut peers,&mut stats,&combat_events)?;
                }
                retire_peers(&mut server,&mut peers,world,&retired_combat_peers)?;
                    if world.combat_enabled() {publish_combat_events(&mut server,&mut peers,world,&mut stats,&combat_events)?;}
                    publish_inventory(&mut server,&mut peers,world,&mut stats)?;
                    publish_progression(&mut server,&mut peers,world,&mut stats)?;
                    publish_appearance(&mut server,&mut peers,world,&mut stats)?;
                    dialogue::publish(&mut server,&mut peers,world,&mut stats)?;
                    // Re-evaluate labels once per authority step. Do not rebuild
                    // identical rosters on every high-frequency transport poll.
                    if identity_tick!=Some(world.completed_tick()){
                        player_identity::publish(&mut server,&mut peers,world,&mut stats)?;
                        identity_tick=Some(world.completed_tick());
                    }
                    parties::publish(&mut server,&mut peers,world,&mut stats.party)?;
                    combat_events.clear();
                }
                stats.observe(&server, &peers);
                stats.max_players = stats.max_players.max(peers.len());
                if let Some(updates)=&demand
                    && let Some(next)=world.chunk_demand()
                    && world.chunks().is_some_and(|c|c.residency().loaded()!=next)
                    && updates.borrow().as_ref()!=Some(&next)
                {updates.send_replace(Some(next));}
                transport.send_packets(&mut server);
                // The I/O pump has a 5ms budget, independent of simulation rate.
                let work=current.elapsed();
                let late=current.saturating_duration_since(scheduled);
                let budget=Duration::from_millis(5);
                if let (Some(t),Some(start))=(&mut trace,tail) {t.io(2,start);}
                io_metrics.record_budget(budget, work, late);
                #[cfg(feature = "r17l-stress")]
                if work+late>=budget {
                    if work>=budget { expensive+=1; } else { delayed+=1; }
                    if sim_end.is_some_and(|end|scheduled<=end) { overlapped+=1; }
                }
            }
        }}
        Ok(())
    }.await;
    #[cfg(feature = "r17l-stress")]
    let Some(world) = slot else {
        #[cfg(any(not(feature = "r17l-stress"), test))]
        transport.disconnect_all(&mut server);
        #[cfg(all(feature = "r17l-stress", not(test)))]
        transport.finish(&mut server)?;
        return Err(result
            .err()
            .unwrap_or_else(|| "simulation worker terminated before returning world".into()));
    };
    if let Some(bridge) = &mut checkpoints {
        stats.checkpoint_publications += u64::from(bridge.capture(&world, &peers));
    }
    let final_capture = peers
        .values()
        .try_for_each(|peer| admissions::capture(&world, peer));
    if !peers.is_empty() {
        eprintln!(
            "realm_close active_peers={} failed={}",
            peers.len(),
            result.is_err()
        );
    }
    #[cfg(any(not(feature = "r17l-stress"), test))]
    transport.disconnect_all(&mut server);
    #[cfg(all(feature = "r17l-stress", not(test)))]
    transport.finish(&mut server)?;
    if let Some(t) = trace {
        t.report();
    }
    pending.clear();
    peers.clear();
    println!(
        "simulation_summary transport=renet tick_hz={} steps={} missed_deadlines={} max_work_us={} max_lateness_us={}",
        rate.hz(),
        metrics.steps,
        metrics.missed_deadlines,
        metrics.max_work.as_micros(),
        metrics.max_lateness.as_micros()
    );
    println!(
        "movement_summary frames={} bytes={} max_bytes={} skipped={} movement_queue={} identity_queue={} event_queue={}",
        stats.movement_frames,
        stats.movement_bytes,
        stats.movement_max_bytes,
        stats.movement_skipped,
        stats.max_movement_queue_bytes,
        stats.max_identity_queue_bytes,
        stats.max_event_queue_bytes
    );
    result?;
    final_capture?;
    stats.creature_pursuit = world.creature_pursuit_metrics();
    stats.creature_threat = world.creature_threat_metrics();
    if let Some(metrics) = &stats.creature_pursuit {
        eprintln!(
            "{}",
            serde_json::json!({"creature_pursuit_summary":metrics})
        );
    }
    if let Some(metrics) = &stats.creature_threat {
        eprintln!("{}", serde_json::json!({"creature_threat_summary":metrics}));
    }
    if let Some(metrics) = world.creature_reset_metrics() {
        eprintln!("{}", serde_json::json!({"creature_reset_summary":metrics}));
    }
    if let Some(chunks) = world.chunks() {
        stats.chunk_generation = chunks.residency().generation();
        stats.chunk_rejections = chunks.rejected();
        stats.chunk_blocked_steps = chunks.blocked();
        stats.chunk_unready_steps = chunks.unready_steps();
    }
    if let Some(terrain) = world.procedural() {
        eprintln!(
            "{}",
            serde_json::json!({"terrain_summary":{"saved_terrain":match &terrain.source {crate::procedural::Source::Saved(s)=>Some(s.stats()), _=>None},"generated":terrain.generated,"retired":terrain.retired,"resident":terrain.patches.len(),"movement_recoveries":world.movement_recoveries()}})
        );
    }
    stats.movement_recoveries = world.movement_recoveries();
    stats.wall_seconds = wall_start.elapsed().as_secs_f64();
    stats.tick_hz = rate.hz();
    stats.simulation = (&metrics).into();
    stats.io = (&io_metrics).into();
    #[cfg(feature = "r17l-stress")]
    if checkpoints.is_some() {
        println!("split enabled={split} network_polls={in_step} missed={during_misses}");
        println!(
            "pump work_over_budget={expensive} late_plus_work={delayed} due_by_sim_end={overlapped}"
        );
    }
    Ok(stats)
}

pub type ChunkReadiness = watch::Receiver<Option<Vec<theia_core::coordinates::ChunkId>>>;

pub async fn run_client(
    address: SocketAddr,
    ticket: &[u8],
    input: watch::Receiver<Intent>,
    state: watch::Sender<State>,
    shutdown: watch::Receiver<bool>,
    expected_world: [u8; 32],
) -> Result<()> {
    run_client_inner(
        address,
        ticket,
        input,
        state,
        shutdown,
        expected_world,
        ClientMode::default(),
    )
    .await
}

/// Readiness is superseding local state, not a queue of asset completion events.
/// Only publish a set after actual visual/collision publication on the client.
pub async fn run_client_with_chunks(
    address: SocketAddr,
    ticket: &[u8],
    input: watch::Receiver<Intent>,
    state: watch::Sender<State>,
    shutdown: watch::Receiver<bool>,
    expected_world: [u8; 32],
    ready: ChunkReadiness,
) -> Result<()> {
    run_client_inner(
        address,
        ticket,
        input,
        state,
        shutdown,
        expected_world,
        ClientMode {
            party: None,
            chat: None,
            avatar_life: None,
            public_attacks: None,
            classic_source: None,
            player_life: None,
            ready: Some(ready),
            ..ClientMode::default()
        },
    )
    .await
}

/// Opt-in profile 1. Commands originate from the fixed-step prediction owner,
/// with a bounded queue; the I/O worker never invents gameplay steps.
#[allow(clippy::too_many_arguments)]
pub async fn run_client_predicted(
    address: SocketAddr,
    ticket: &[u8],
    input: watch::Receiver<Intent>,
    state: watch::Sender<State>,
    shutdown: watch::Receiver<bool>,
    expected_world: [u8; 32],
    ready: ChunkReadiness,
    commands: mpsc::Receiver<crate::prediction_wire::Commands>,
) -> Result<()> {
    run_client_inner(
        address,
        ticket,
        input,
        state,
        shutdown,
        expected_world,
        ClientMode {
            party: None,
            chat: None,
            avatar_life: None,
            public_attacks: None,
            classic_source: None,
            player_life: None,
            ready: Some(ready),
            commands: Some(commands),
            choices: None,
            combat: None,
            journal: None,
            lifecycle: None,
            dialogue: None,
            quest: None,
            progression: None,
            inventory: None,
            statuses: None,
        },
    )
    .await
}

pub type TargetChoices = watch::Receiver<Option<crate::targeting::Choice>>;
/// The opt-in profile owns its readiness, optional prediction and target mailbox.
pub struct TargetingClient {
    pub ready: ChunkReadiness,
    pub commands: Option<mpsc::Receiver<crate::prediction_wire::Commands>>,
    pub choices: TargetChoices,
}
#[derive(Default)]
struct ClientMode {
    party: Option<crate::party_client::Client>,
    chat: Option<crate::chat_client::Client>,
    avatar_life: Option<avatar_life::Client>,
    public_attacks: Option<creature_attacks::Mode>,
    classic_source: Option<[u8; 32]>,
    player_life: Option<player_life::Client>,
    journal: Option<quest_journal::Client>,
    lifecycle: Option<quest_lifecycle::Client>,
    dialogue: Option<dialogue::Client>,
    ready: Option<ChunkReadiness>,
    commands: Option<mpsc::Receiver<crate::prediction_wire::Commands>>,
    choices: Option<TargetChoices>,
    combat: Option<CombatActions>,
    quest: Option<std::sync::Arc<crate::quest_wire::Profile>>,
    progression: Option<std::sync::Arc<crate::progression_wire::Profile>>,
    inventory: Option<inventory::Client>,
    statuses: Option<std::sync::Arc<theia_core::statuses::Catalog>>,
}
/// expected_world includes targeting::profile_identity; baseline wrappers remain unchanged.
pub async fn run_client_targeted(
    address: SocketAddr,
    ticket: &[u8],
    input: watch::Receiver<Intent>,
    state: watch::Sender<State>,
    shutdown: watch::Receiver<bool>,
    expected_world: [u8; 32],
    mode: TargetingClient,
) -> Result<()> {
    run_client_inner(
        address,
        ticket,
        input,
        state,
        shutdown,
        expected_world,
        ClientMode {
            party: None,
            chat: None,
            avatar_life: None,
            public_attacks: None,
            classic_source: None,
            player_life: None,
            ready: Some(mode.ready),
            commands: mode.commands,
            choices: Some(mode.choices),
            combat: None,
            journal: None,
            lifecycle: None,
            dialogue: None,
            quest: None,
            progression: None,
            inventory: None,
            statuses: None,
        },
    )
    .await
}

/// A bounded action queue, unlike superseding movement/selection mailboxes.
#[derive(Clone, Debug)]
pub struct CastChoice {
    pub ability: theia_core::content::ContentId,
    pub target: theia_core::identity::EntityId,
}
pub struct CombatClient {
    pub targeting: TargetingClient,
    pub catalog: std::sync::Arc<theia_core::abilities::Catalog>,
    pub casts: mpsc::Receiver<CastChoice>,
    pub events: mpsc::Sender<crate::combat_wire::Batch>,
}
/// Latest explicit attack intent, stamped by the prediction stream at input time.
#[derive(Clone, Copy, Debug)]
pub struct MeleeChoice {
    pub stream_epoch: u64,
    pub target: Option<theia_core::identity::EntityKey>,
}
pub struct MeleeActions {
    pub catalog: std::sync::Arc<theia_core::melee::Catalog>,
    pub physical: Option<std::sync::Arc<crate::simulation::combat::physical::Profile>>,
    pub white: Option<std::sync::Arc<crate::simulation::combat::white_melee::Profile>>,
    pub ability: Option<std::sync::Arc<crate::simulation::combat::ability_damage::Profile>>,
    pub choices: watch::Receiver<Option<MeleeChoice>>,
}
pub struct CombatActions {
    pub melee: Option<MeleeActions>,
    pub catalog: std::sync::Arc<theia_core::abilities::Catalog>,
    pub casts: mpsc::Receiver<CastChoice>,
    pub events: mpsc::Sender<crate::combat_wire::Batch>,
}
pub async fn run_client_combat(
    address: SocketAddr,
    ticket: &[u8],
    input: watch::Receiver<Intent>,
    state: watch::Sender<State>,
    shutdown: watch::Receiver<bool>,
    expected_world: [u8; 32],
    mode: CombatClient,
) -> Result<()> {
    if mode.casts.max_capacity() > 8 || mode.events.max_capacity() > 16 {
        return Err("Combat action/event queue exceeds prototype budget".into());
    }
    run_client_inner(
        address,
        ticket,
        input,
        state,
        shutdown,
        expected_world,
        ClientMode {
            party: None,
            chat: None,
            avatar_life: None,
            public_attacks: None,
            classic_source: None,
            player_life: None,
            ready: Some(mode.targeting.ready),
            commands: mode.targeting.commands,
            choices: Some(mode.targeting.choices),
            combat: Some(CombatActions {
                melee: None,
                catalog: mode.catalog,
                casts: mode.casts,
                events: mode.events,
            }),
            journal: None,
            lifecycle: None,
            dialogue: None,
            quest: None,
            progression: None,
            inventory: None,
            statuses: None,
        },
    )
    .await
}
pub struct GameplayClient {
    pub party: Option<crate::party_client::Client>,
    pub chat: Option<crate::chat_client::Client>,
    pub avatar_life: Option<avatar_life::Client>,
    pub public_attacks: Option<creature_attacks::Mode>,
    pub classic_source: Option<[u8; 32]>,
    pub player_life: Option<player_life::Client>,
    pub journal: Option<quest_journal::Client>,
    pub lifecycle: Option<quest_lifecycle::Client>,
    pub dialogue: Option<dialogue::Client>,
    pub ready: ChunkReadiness,
    pub commands: Option<mpsc::Receiver<crate::prediction_wire::Commands>>,
    pub choices: Option<TargetChoices>,
    pub combat: Option<CombatActions>,
    pub quest: Option<std::sync::Arc<crate::quest_wire::Profile>>,
    pub progression: Option<std::sync::Arc<crate::progression_wire::Profile>>,
    pub inventory: Option<inventory::Client>,
    pub statuses: Option<std::sync::Arc<theia_core::statuses::Catalog>>,
}
/// Combined opt-in gameplay profiles. Existing baseline wrappers remain valid.
pub async fn run_client_gameplay(
    address: SocketAddr,
    ticket: &[u8],
    input: watch::Receiver<Intent>,
    state: watch::Sender<State>,
    shutdown: watch::Receiver<bool>,
    expected_world: [u8; 32],
    mode: GameplayClient,
) -> Result<()> {
    run_client_inner(
        address,
        ticket,
        input,
        state,
        shutdown,
        expected_world,
        ClientMode {
            chat: mode.chat,
            party: mode.party,
            avatar_life: mode.avatar_life,
            public_attacks: mode.public_attacks,
            classic_source: mode.classic_source,
            player_life: mode.player_life,
            ready: Some(mode.ready),
            commands: mode.commands,
            choices: mode.choices,
            combat: mode.combat,
            journal: mode.journal,
            lifecycle: mode.lifecycle,
            dialogue: mode.dialogue,
            quest: mode.quest,
            progression: mode.progression,
            inventory: mode.inventory,
            statuses: mode.statuses,
        },
    )
    .await
}
async fn run_client_inner(
    address: SocketAddr,
    ticket: &[u8],
    input: watch::Receiver<Intent>,
    state: watch::Sender<State>,
    mut shutdown: watch::Receiver<bool>,
    expected_world: [u8; 32],
    mode: ClientMode,
) -> Result<()> {
    let ClientMode {
        chat,
        party,
        avatar_life,
        public_attacks,
        classic_source,
        player_life,
        ready,
        mut commands,
        mut choices,
        mut combat,
        inventory,
        journal,
        lifecycle,
        dialogue,
        progression,
        quest,
        statuses,
    } = mode;
    let before_party = party.as_ref().map_or(expected_world, |c| c.source_world);
    let gameplay_world = chat.as_ref().map_or(before_party, |c| c.source_world);
    let mut party = party
        .map(|client| parties::Driver::new(client, expected_world))
        .transpose()?;
    let mut chat = chat
        .map(|client| local_chat::Driver::new(client, expected_world, party.is_some()))
        .transpose()?;
    if let Some(items) = &inventory {
        items
            .profile
            .check_quest_journal(journal.as_ref().map(|j| j.profile.as_ref()))?;
    } else if journal
        .as_ref()
        .is_some_and(|j| j.profile.inventory_hash().is_some())
    {
        return Err("Item-bound journal requires client inventory".into());
    }
    if let Some(source) = classic_source
        && (commands.is_none()
            || ready.is_none()
            || gameplay_world != crate::classic::profile_identity(source))
    {
        return Err("Unbound classic transport profile".into());
    }
    if let Some(melee) = combat.as_ref().and_then(|c| c.melee.as_ref())
        && let Some(white) = &melee.white
        && (melee
            .physical
            .as_ref()
            .is_none_or(|p| p.context_hash() != white.physical().context_hash())
            || melee.catalog.weapons().len()
                != white
                    .physical()
                    .catalog()
                    .attacks()
                    .filter(|(_, a)| {
                        matches!(a, theia_core::damage::catalog::Attack::Weapon { .. })
                    })
                    .count()
            || melee.catalog.weapons().any(|w| {
                white
                    .physical()
                    .weapon(w.item())
                    .is_none_or(|(_, damage)| damage.base_speed_ms() != w.period_ms())
            }))
    {
        return Err("Unbound ordinary-melee transport profile".into());
    }
    if let Some(mode) = &combat
        && let Some(melee) = &mode.melee
        && let Some(ability) = &melee.ability
        && (melee
            .white
            .as_ref()
            .is_none_or(|w| w.context_hash() != ability.ordinary().context_hash())
            || mode.catalog.as_ref() != ability.catalog())
    {
        return Err("Unbound ability-damage transport profile".into());
    }
    let physical_active = combat
        .as_ref()
        .and_then(|c| c.melee.as_ref())
        .is_some_and(|m| m.physical.is_some());
    if physical_active
        && (classic_source.is_none()
            || player_life.is_none()
            || inventory.is_none()
            || combat.as_ref().is_some_and(|c| c.catalog.schema() != 7))
    {
        return Err("Physical results require classic prediction, life, inventory and explicit ability rules".into());
    }
    if let Some(life) = &player_life {
        life.validate()?;
        if life.membership.is_some()
            && combat
                .as_ref()
                .and_then(|c| c.melee.as_ref())
                .and_then(|m| m.ability.as_ref())
                .is_none()
        {
            return Err("Membership observations require explicit ability-damage combat".into());
        }
        if commands.is_none() || combat.is_none() || ready.is_none() {
            return Err("Player life requires predicted combat and readiness".into());
        }
    }
    if let Some(mode) = &avatar_life {
        mode.validate()?;
        if classic_source.is_none()
            || commands.is_none()
            || ready.is_none()
            || player_life
                .as_ref()
                .is_none_or(|life| life.profile.hash() != mode.profile.life().hash())
        {
            return Err(
                "Public avatar life requires matching Classic player life and readiness".into(),
            );
        }
    }
    if let Some(mode) = &public_attacks {
        mode.validate()?;
        if classic_source.is_none()
            || commands.is_none()
            || ready.is_none()
            || player_life
                .as_ref()
                .is_none_or(|life| life.profile.hash() != mode.life().hash())
        {
            return Err(
                "Public creature attacks require matching Classic player life and readiness".into(),
            );
        }
    }
    if let Some(mode) = &journal {
        if lifecycle.is_some()
            || quest.is_some()
            || progression.is_none()
            || dialogue.is_none()
            || commands.is_none()
        {
            return Err(
                "Journal requires exclusive mode, prediction, progression and dialogue".into(),
            );
        }
        mode.profile
            .check_progression(progression.as_ref().ok_or("Journal requires XP policy")?)?;
    }
    if lifecycle.is_some()
        && (quest.is_some() || progression.is_none() || dialogue.is_none() || commands.is_none())
    {
        return Err(
            "Explicit quests require exclusive quest mode, prediction, progression and dialogue"
                .into(),
        );
    }
    if quest.is_some() && progression.is_none() {
        return Err("Objectives require progression profile".into());
    }
    if let Some(mode) = &lifecycle {
        mode.profile.check_progression(
            progression
                .as_ref()
                .ok_or("Explicit quests require progression")?,
        )?;
    }
    if statuses.is_some() && combat.is_none() {
        return Err("Statuses require the combat profile".into());
    }
    let mut journal = journal.map(quest_journal::ClientState::new).transpose()?;
    let mut lifecycle = lifecycle
        .map(quest_lifecycle::ClientState::new)
        .transpose()?;
    let mut dialogue = dialogue.map(dialogue::ClientState::new).transpose()?;
    let mut inventory = inventory.map(inventory::ClientState::new).transpose()?;
    if combat
        .as_ref()
        .is_some_and(|m| m.casts.max_capacity() > 8 || m.events.max_capacity() > 16)
    {
        return Err("Combat action/event queue exceeds prototype budget".into());
    }
    if combat.as_ref().is_some_and(|m| m.melee.is_some())
        && (classic_source.is_none() || commands.is_none() || choices.is_none())
    {
        return Err("Melee requires classic prediction and targeting".into());
    }
    let token = read_admission_ticket(ticket, address)?;
    let bind = if !address.ip().is_loopback() {
        "0.0.0.0:0"
    } else if address.is_ipv4() {
        "127.0.0.1:0"
    } else {
        "[::1]:0"
    };
    let mut transport = secure_client(UdpSocket::bind(bind)?, now()?, token)?;
    let config = client_connection_config(public_attacks.is_some() || avatar_life.is_some());
    let mut client = RenetClient::new(config);
    let period = Duration::from_millis(5);
    #[cfg(feature = "r17l-stress")]
    let period =
        if address.ip().is_loopback() && std::env::var("R17L_CLIENT_10MS").as_deref() == Ok("1") {
            Duration::from_millis(10)
        } else {
            period
        };
    let mut io = tokio::time::interval(period);
    io.set_missed_tick_behavior(MissedTickBehavior::Skip);
    let mut last = Instant::now();
    let started = last;
    let mut next_input = last;
    let mut sequence = 0u64;
    let mut target_sequence = 0u64;
    let mut cast_sequence = 0u64;
    let mut melee_sequence = 0u64;
    let mut melee_state: Option<crate::simulation::combat::autoattack::Snapshot> = None;
    let mut combat_event_sequence = 0u64;
    let mut presentation_full_since = None;
    let mut deferred_combat = None;
    let mut combat_state: Option<crate::combat_wire::State> = None;
    let mut quest_state: Option<crate::quest_wire::State> = None;
    let mut progression_state: Option<crate::progression_wire::State> = None;
    let mut status_state: Option<crate::status_wire::State> = None;
    let mut identity_state: Option<crate::player_identity_wire::State> = None;
    let mut targeting: Option<crate::targeting_wire::State> = None;
    let mut avatar_life_state: Option<crate::avatar_life_wire::ClientState> = None;
    let mut public_attack_state: Option<crate::creature_attack_wire::ClientState> = None;
    let mut public_population_attack_state: Option<
        crate::creature_attack_wire::population::PopulationState,
    > = None;
    let mut player_life_state: Option<crate::player_life_wire::ClientState> = None;
    let mut ready_sequence = 0u64;
    let mut last_ready = None;
    let mut last_report: Option<ChunkReady> = None;
    let mut last_ack: Option<ChunkAck> = None;
    let mut last_offer: Option<ChunkOffer> = None;
    let mut id = None;
    let mut admission: Option<Welcome> = None;
    let mut connection_confirmed = false;
    let mut last_origin = None;
    let mut rebases = 0;
    let mut latest_tick = 0;
    let mut motion = crate::wire::packed::Receiver::default();
    let mut pages = player_identity::Pages::default();
    let mut correction: Option<crate::prediction_wire::Corrected> = None;
    let mut correction_received = None;
    let mut correction_ready = None;
    let mut ready_history = BTreeMap::<u64, ChunkReady>::new();
    let mut stats = TransportStats::default();
    let result: Result<()> = async {
        loop { tokio::select! {
            biased;
            _ = shutdown.changed() => break,
            _ = io.tick() => {
                let current = Instant::now();
                let delta = current.saturating_duration_since(last); last = current;
                client.update(delta);
                transport.update(delta, &mut client)?;
                confirm_connection(&mut client, &mut connection_confirmed)?;
                if id.is_none() && started.elapsed() > Duration::from_secs(5) { return Err("Renet welcome timed out".into()); }
                if commands.is_some() && id.is_some() && correction.is_none() && started.elapsed()>Duration::from_secs(8) {return Err("Server did not enable the requested prediction profile".into());}
                if combat.is_some() && id.is_some() && combat_state.is_none() && started.elapsed()>Duration::from_secs(8) {return Err("Server did not enable combat profile 2".into());}
                if choices.is_some() && id.is_some() && targeting.is_none() && started.elapsed()>Duration::from_secs(8) {return Err("Server did not enable targeting profile 1".into());}
                if id.is_some() && let Some(mode)=&inventory {mode.check_deadline(current,started)?;}
                if let Some(mode)=&dialogue {mode.check(started.elapsed(),id.is_some(),current)?;}
                if quest.is_some() && id.is_some() && quest_state.is_none() && started.elapsed()>Duration::from_secs(8) {return Err("Server did not publish committed objective".into());}
                if progression.is_some() && id.is_some() && progression_state.is_none() && started.elapsed()>Duration::from_secs(8) {return Err("Server did not publish committed XP".into());}
                if statuses.is_some() && id.is_some() && status_state.is_none() && started.elapsed()>Duration::from_secs(8) {return Err("Server did not enable status profile 1".into());}
                if let Some(mode)=&journal {mode.check(started.elapsed(),id.is_some(),current)?;}
                if let Some(mode)=&lifecycle {mode.check(started.elapsed(),id.is_some(),current)?;}
                for _ in 0..8 {
                    // Retry the same ordered message before reading another.
                    // Movement and other channels still run on this poll.
                    let Some(bytes) = deferred_combat.take().or_else(||client.receive_message(EVENT_CHANNEL)) else { break; };
                    if id.is_none() {
                        let welcome=Welcome::decode(&bytes, expected_world)?;
                        if commands.is_some() && !welcome.terrain_stream {return Err("Prediction requires streamed terrain".into());}
                        id=Some(welcome.id); last_origin=Some(welcome.origin);
                        admission=Some(welcome.clone());
                        state.send_replace(State {id,welcome:Some(welcome.clone()),..State::default()});
                        if let Some(chat)=&mut chat {chat.admit(&welcome,&state)?;}
                        if let Some(party)=&mut party {party.admit(&welcome,current)?;}
                    } else {
                        if bytes.starts_with(crate::party_wire::STATE_TAG) {
                            let Some(party)=&mut party else {return Err("Unexpected party observation".into());};
                            party.receive(&bytes,&state,&mut stats)?;
                            continue;
                        }
                        if bytes.starts_with(crate::chat_wire::DELIVERY_TAG) || bytes.starts_with(crate::chat_wire::REPLY_TAG) {
                            let Some(chat)=&mut chat else {return Err("Unexpected chat observation".into());};
                            chat.receive(&bytes,&state,&mut stats)?;
                            continue;
                        }
                        if crate::player_life_wire::is_any_state(&bytes) {
                            let mode=player_life.as_ref().ok_or("Unexpected player-life observation")?;
                            let welcome=admission.as_ref().unwrap();
                            let snapshot_rate=state.borrow().snapshot.as_ref().and_then(|s|TickRate::from_hz(s.tick_hz));
                            let correction_rate=correction.map(|c|c.state.rate);
                            player_life::receive(mode,welcome,[snapshot_rate,correction_rate],&bytes,&mut player_life_state,&mut stats)?;
                            state.send_modify(|value|{value.player_life=player_life_state.clone();value.transport=Some(stats.clone());});
                            continue;
                        }
                        if quest_journal::is_frame(&bytes) {
                            let mode=journal.as_mut().ok_or("Unexpected expanded journal observation")?;
                            mode.receive(&bytes,admission.as_ref().unwrap(),&mut stats)?;
                            state.send_modify(|s|{mode.copy_to(s);s.transport=Some(stats.clone());});
                            continue;
                        }
                        if quest_lifecycle::is_frame(&bytes) {
                            let mode=lifecycle.as_mut().ok_or("Unexpected explicit quest observation")?;
                            mode.receive(&bytes,admission.as_ref().ok_or("Quest before admission")?,&mut stats)?;
                            state.send_modify(|s|{mode.copy_to(s);s.transport=Some(stats.clone());});
                            continue;
                        }
                        if dialogue::is_frame(&bytes) {
                            let mode=dialogue.as_mut().ok_or("Unexpected dialogue observation")?;
                            mode.receive(&bytes,admission.as_ref().ok_or("Dialogue before admission")?,&mut stats)?;
                            state.send_modify(|s|{mode.copy_to(s);s.transport=Some(stats.clone());});
                            continue;
                        }
                        if bytes.starts_with(crate::quest_wire::STATE_TAG) {
                            let profile=quest.as_ref().ok_or("Unexpected objective observation")?;
                            let view=crate::quest_wire::State::decode(&bytes,profile)?;
                            let welcome=admission.as_ref().unwrap();
                            let actor=theia_core::identity::EntityKey {epoch:theia_core::identity::WorldEpoch::new(welcome.epoch).unwrap(),entity:theia_core::identity::EntityId::new(welcome.id).unwrap()};
                            view.validate_successor(actor,quest_state.as_ref())?;
                            quest_state=Some(view);stats.quest_states_received+=1;
                            state.send_modify(|s|{s.quest=quest_state.clone();s.transport=Some(stats.clone());});
                            continue;
                        }
                        if bytes.starts_with(crate::progression_wire::STATE_TAG) {
                            let profile=progression.as_ref().ok_or("Unexpected XP observation")?;
                            let view=crate::progression_wire::State::decode(&bytes,profile)?;
                            let welcome=admission.as_ref().unwrap();
                            let actor=theia_core::identity::EntityKey {epoch:theia_core::identity::WorldEpoch::new(welcome.epoch).unwrap(),entity:theia_core::identity::EntityId::new(welcome.id).unwrap()};
                            view.validate_successor(actor,progression_state.as_ref())?;
                            progression_state=Some(view);stats.progression_states_received+=1;
                            state.send_modify(|s|{s.progression=progression_state.clone();s.transport=Some(stats.clone());});
                            continue;
                        }
                        if bytes.starts_with(crate::status_wire::STATE_TAG) {
                            let catalog=statuses.as_ref().ok_or("Unexpected opt-in status state")?;
                            let view=crate::status_wire::State::decode(&bytes,catalog)?;
                            if view.epoch!=admission.as_ref().unwrap().epoch {return Err("Foreign status epoch".into());}
                            if state.borrow().snapshot.as_ref().is_some_and(|s|s.tick_hz!=view.rate.hz()) {return Err("Status tick rate disagrees with authority snapshot".into());}
                            if status_state.as_ref().is_some_and(|old|view.tick<old.tick) {continue;}
                            status_state=Some(view);stats.status_states_received+=1;
                            state.send_modify(|s|{s.statuses=status_state.clone();s.transport=Some(stats.clone());});
                            continue;
                        }
                        if bytes.starts_with(crate::reward_wire::STATE_TAG) || bytes.starts_with(crate::reward_wire::LOOT_STATE_TAG) {
                            let mode=inventory.as_mut().ok_or("Unexpected opt-in reward state")?;
                            let welcome=admission.as_ref().unwrap();
                            let actor=theia_core::identity::EntityKey {epoch:theia_core::identity::WorldEpoch::new(welcome.epoch).unwrap(),entity:theia_core::identity::EntityId::new(welcome.id).unwrap()};
                            mode.receive_rewards(&bytes,actor)?;
                            state.send_modify(|s|{s.rewards=mode.rewards.clone();s.transport=Some(stats.clone());});
                            continue;
                        }
                        if bytes.starts_with(crate::appearance_wire::STATE_TAG) {
                            let mode=inventory.as_mut().ok_or("Unexpected opt-in appearance state")?;
                            let welcome=admission.as_ref().unwrap();
                            let actor=theia_core::identity::EntityKey {epoch:theia_core::identity::WorldEpoch::new(welcome.epoch).unwrap(),entity:theia_core::identity::EntityId::new(welcome.id).unwrap()};
                            mode.receive_appearance(&bytes,actor)?;stats.appearance_states_received+=1;
                            state.send_modify(|s|{s.appearance=mode.appearance.clone();s.transport=Some(stats.clone());});
                            continue;
                        }
                        if bytes.starts_with(crate::inventory_wire::STATE_TAG) || bytes.starts_with(crate::inventory_wire::ITEM_STATE_TAG) || bytes.starts_with(crate::inventory_wire::COIN_STATE_TAG) || bytes.starts_with(crate::inventory_wire::DOCUMENT_STATE_TAG) {
                            let mode=inventory.as_mut().ok_or("Unexpected opt-in inventory state")?;
                            let welcome=admission.as_ref().unwrap();
                            let actor=theia_core::identity::EntityKey {epoch:theia_core::identity::WorldEpoch::new(welcome.epoch).unwrap(),entity:theia_core::identity::EntityId::new(welcome.id).unwrap()};
                            mode.receive(&bytes,actor)?;stats.inventory_states_received+=1;
                            state.send_modify(|s|{s.inventory=mode.view.clone();s.inventory_pending=mode.pending();s.approved_document=mode.approved_document;s.document_reply=mode.document_reply;s.transport=Some(stats.clone());});
                            continue;
                        }
                        if bytes.starts_with(crate::combat_wire::melee::STATE_TAG) {
                            let mode=combat.as_ref().and_then(|m| m.melee.as_ref()).ok_or("Unexpected melee state")?;
                            let view=crate::combat_wire::melee::decode_state(&bytes,&mode.catalog)?;
                            let welcome=admission.as_ref().unwrap();
                            if view.actor.epoch.value()!=welcome.epoch || view.actor.entity.value()!=welcome.id
                                || view.reply.is_some_and(|r| r.sequence>melee_sequence) {
                                return Err("Foreign or unsent melee acknowledgement".into());
                            }
                            if melee_state.as_ref().is_some_and(|old| view.tick<old.tick
                                || view.stream_epoch<old.stream_epoch || view.swing_sequence<old.swing_sequence
                                || view.reply.map_or(0,|r|r.sequence)<old.reply.map_or(0,|r|r.sequence)) {continue;}
                            melee_state=Some(view);stats.melee_states_received+=1;
                            state.send_modify(|value| {value.autoattack=melee_state.clone();value.transport=Some(stats.clone());});
                            continue;
                        }
                        if crate::combat_wire::is_state(&bytes) {
                            let mode=combat.as_ref().ok_or("Unexpected opt-in combat state")?;
                            let view=crate::combat_wire::State::decode(&bytes,&mode.catalog)?;
                            if view.epoch!=admission.as_ref().unwrap().epoch || view.reply.is_some_and(|r| r.sequence>cast_sequence) {
                                return Err("Foreign or unsent combat acknowledgement".into());
                            }
                            if combat_state.as_ref().is_some_and(|old| view.tick<old.tick || view.reply.map_or(0,|r| r.sequence)<old.reply.map_or(0,|r| r.sequence)) {continue;}
                            combat_state=Some(view);stats.combat_states_received+=1;
                            state.send_modify(|value| {value.combat=combat_state.clone();value.transport=Some(stats.clone());});
                            continue;
                        }
                        if bytes.starts_with(crate::combat_wire::EVENTS_TAG) || bytes.starts_with(crate::combat_wire::OUTCOME_EVENTS_TAG) || bytes.starts_with(crate::combat_wire::PROJECTILE_EVENTS_TAG) || bytes.starts_with(crate::combat_wire::melee::EVENTS_TAG) || bytes.starts_with(crate::combat_wire::physical::EVENTS_TAG) || bytes.starts_with(crate::combat_wire::white_melee::EVENTS_TAG) || bytes.starts_with(crate::combat_wire::ability_damage::EVENTS_TAG) {
                            let mode=combat.as_ref().ok_or("Unexpected opt-in combat events")?;
                            if !combat_interest::can_read(&mode.events,&mut presentation_full_since,current)? {
                                deferred_combat=Some(bytes);
                                break;
                            }
                            let batch=if let Some(melee)=&mode.melee {
                                if let Some(profile)=&melee.ability {
                                    crate::combat_wire::Batch::decode_abilities(&bytes,&melee.catalog,profile)?
                                } else if let Some(profile)=&melee.white {
                                    crate::combat_wire::Batch::decode_white(&bytes,&mode.catalog,&melee.catalog,profile)?
                                } else if let Some(profile)=&melee.physical {
                                    crate::combat_wire::Batch::decode_physical(&bytes,&mode.catalog,&melee.catalog,profile)?
                                } else {crate::combat_wire::Batch::decode_melee(&bytes,&mode.catalog,&melee.catalog)?}
                            } else {crate::combat_wire::Batch::decode(&bytes,&mode.catalog)?};
                            if batch.epoch!=admission.as_ref().unwrap().epoch || batch.sequence!=combat_event_sequence.checked_add(1).ok_or("Combat event sequence exhausted")? {
                                return Err("Foreign or discontinuous combat event stream".into());
                            }
                            let welcome=admission.as_ref().unwrap();
                            if batch.events.iter().any(|event|event.private_player_victim().is_some_and(|victim|victim.entity.value()!=welcome.id)) {
                                return Err("Foreign private physical result".into());
                            }
                            let next=batch.sequence;let count=batch.events.len();
                            mode.events.try_send(batch).map_err(|error| match error {
                                mpsc::error::TrySendError::Full(_) => "Combat presentation queue full",
                                mpsc::error::TrySendError::Closed(_) => "Combat presentation queue closed",
                            })?;
                            combat_event_sequence=next;stats.combat_events_received+=count as u64;
                            state.send_modify(|value| value.transport=Some(stats.clone()));
                            continue;
                        }
                        if bytes.starts_with(crate::targeting_wire::STATE_TAG) {
                            if choices.is_none() {return Err("Unexpected opt-in targeting state".into());}
                            let view=crate::targeting_wire::State::decode(&bytes)?;
                            if view.epoch!=admission.as_ref().unwrap().epoch || view.request_sequence>target_sequence {
                                return Err("Foreign or unsent target acknowledgement".into());
                            }
                            if targeting.as_ref().is_some_and(|old| view.tick<old.tick || view.request_sequence<old.request_sequence) {continue;}
                            targeting=Some(view);stats.target_states_received+=1;
                            state.send_modify(|value| {value.targeting=targeting.clone();value.transport=Some(stats.clone());});
                            continue;
                        }
                        let ack=match ChunkEvent::decode(&bytes)? {
                            ChunkEvent::Ack(ack)=>ack,
                            ChunkEvent::Offer(offer)=>{
                                if offer.epoch!=admission.as_ref().unwrap().epoch {return Err("Foreign chunk offer".into());}
                                if last_offer.as_ref().is_some_and(|old| offer.generation<=old.generation) {continue;}
                                last_offer=Some(offer);stats.chunk_offers_received+=1;
                                state.send_modify(|value| {value.chunk_offer=last_offer.clone(); value.transport=Some(stats.clone());});
                                continue;
                            }
                        };
                        if ack.epoch != admission.as_ref().unwrap().epoch || ack.sequence > ready_sequence {
                            return Err("Unsent or foreign chunk acknowledgement".into());
                        }
                        // A superseded report cannot release geometry for the
                        // current request. Ordered delivery can still lag it.
                        if ack.sequence < ready_sequence { continue; }
                        if !last_report.as_ref().is_some_and(|report| ack.matches(report))
                            || last_ack.as_ref().is_some_and(|old| ack.tick < old.tick)
                        {
                            return Err("Mismatched chunk acknowledgement".into());
                        }
                        if last_ack.as_ref() != Some(&ack) {
                            last_ack=Some(ack);
                            stats.chunk_ready_acks_received += 1;
                            state.send_modify(|value| {
                                value.chunk_ack=last_ack.clone();
                                value.transport=Some(stats.clone());
                            });
                        }
                    }
                }
                if public_attacks.is_some() || avatar_life.is_some() {
                    for _ in 0..8 {
                        let Some(bytes) = client.receive_message(CREATURE_ATTACK_CHANNEL) else {break;};
                        let welcome = admission.as_ref().ok_or("Public attack before Welcome")?;
                        let snapshot_rate=state.borrow().snapshot.as_ref().and_then(|s|TickRate::from_hz(s.tick_hz));
                        if crate::avatar_life_wire::is_state(&bytes) {
                            let mode=avatar_life.as_ref().ok_or("Unexpected public avatar life")?;
                            avatar_life::receive(mode,welcome,[snapshot_rate,correction.map(|c|c.state.rate)],&bytes,&mut avatar_life_state,&mut stats)?;
                            state.send_modify(|value|{value.public_avatar_life=avatar_life_state.clone();value.transport=Some(stats.clone());});
                            continue;
                        }
                        let mode=public_attacks.as_ref().ok_or("Unexpected public NPC timing")?;
                        match mode {
                            creature_attacks::Mode::Singleton(mode) => creature_attacks::receive(mode,welcome,[snapshot_rate,correction.map(|c|c.state.rate)],&bytes,&mut public_attack_state,&mut stats)?,
                            creature_attacks::Mode::Population(mode) => creature_attacks::population::receive(mode,welcome,[snapshot_rate,correction.map(|c|c.state.rate)],&bytes,&mut public_population_attack_state,&mut stats)?,
                        }
                        state.send_modify(|value|{value.public_creature_attack=public_attack_state.clone();value.public_population_attack=public_population_attack_state.clone();value.transport=Some(stats.clone());});
                    }
                }
                if id.is_some(){
                    while let Some(page)=client.receive_message(IDENTITY_CHANNEL){
                        let Some(bytes)=pages.push(&page)? else {continue;};
                            let welcome=admission.as_ref().ok_or("Identity before admission")?;
                            let view=crate::player_identity_wire::State::decode(&bytes)?;
                            let owner=theia_core::identity::EntityKey {
                                epoch:theia_core::identity::WorldEpoch::new(welcome.epoch).ok_or("Invalid owner epoch")?,
                                entity:theia_core::identity::EntityId::new(welcome.id).ok_or("Invalid owner ID")?,
                            };
                            view.validate_successor(owner,welcome.world,identity_state.as_ref())?;
                            identity_state=Some(view);
                            stats.player_identity_states_received+=1;
                            state.send_modify(|s|{s.player_identity=identity_state.clone();s.transport=Some(stats.clone());});
                    }
                }
                // Snapshots may arrive before reliable welcome; discard those
                // rather than publishing an identity-less presentation state.
                while let Some(bytes) = client.receive_message(MOVEMENT_CHANNEL) {
                    if bytes.starts_with(crate::development::CORRECTION_TAG) || bytes.starts_with(crate::classic_wire::CORRECTION_TAG) || bytes.starts_with(crate::prediction_wire::CORRECTION_TAG) {
                        if commands.is_none() {return Err("Server requires the opt-in prediction profile".into());}
                        let packet=if classic_source.is_some() {
                            if bytes.starts_with(crate::development::CORRECTION_TAG) {
                                if std::env::var_os(crate::development::ENV).is_none() {return Err("Developer correction requires explicit local opt-in".into());}
                                crate::development::decode(&bytes)?
                            } else {crate::classic_wire::decode_correction(&bytes)?}
                        } else {crate::prediction_wire::Corrected::decode(&bytes)?};
                        if avatar_life_state.as_ref().is_some_and(|s|s.rate()!=packet.state.rate) {return Err("Correction disagrees with public avatar rate".into());}
                        if public_attack_state.as_ref().is_some_and(|s|s.rate()!=packet.state.rate) || public_population_attack_state.as_ref().is_some_and(|s|s.rate()!=packet.state.rate) {return Err("Correction disagrees with public attack rate".into());}
                        if player_life_state.as_ref().is_some_and(|s|s.rate()!=packet.state.rate) {return Err("Correction disagrees with player-life rate".into());}
                        let Some(welcome)=&admission else {continue;};
                        if packet.state.world!=welcome.world || packet.state.actor.epoch.value()!=welcome.epoch || packet.state.actor.entity.value()!=welcome.id || packet.state.ready_sequence>ready_sequence || crate::procedural::owner(packet.state.pose.feet).is_none() || packet.state.pose.feet.metres()[1].abs()>1023. {return Err("Foreign prediction correction".into());}
                        if correction.is_some_and(|old|packet.state.input.stream_epoch<old.state.input.stream_epoch || packet.state.input.tick<old.state.input.tick || (packet.state.input.stream_epoch==old.state.input.stream_epoch && packet.state.input.tick==old.state.input.tick)) {continue;}
                        correction_ready=ready_history.get(&packet.state.ready_sequence).cloned();
                        correction=Some(packet);correction_received=Some(current.into_std());
                        state.send_modify(|value| {value.correction=correction;value.correction_received=correction_received;value.correction_ready=correction_ready.clone();});
                        continue;
                    }
                    let Some(observer)=id else {continue;};
                    let Some((snapshot,ack))=motion.decode(&bytes,observer)? else {stats.stale_snapshots_discarded+=1;continue;};
                    if let Some(ack)=ack && client.can_send_message(MOVEMENT_CHANNEL,ack.len()) {client.send_message(MOVEMENT_CHANNEL,ack);}
                    if avatar_life_state.as_ref().is_some_and(|s|s.rate().hz()!=snapshot.tick_hz) {return Err("Snapshot disagrees with public avatar rate".into());}
                    if public_attack_state.as_ref().is_some_and(|s|s.rate().hz()!=snapshot.tick_hz) || public_population_attack_state.as_ref().is_some_and(|s|s.rate().hz()!=snapshot.tick_hz) {return Err("Snapshot disagrees with public attack rate".into());}
                    if player_life_state.as_ref().is_some_and(|s|s.rate().hz()!=snapshot.tick_hz) {return Err("Snapshot disagrees with player-life rate".into());}
                    if status_state.as_ref().is_some_and(|s|s.rate.hz()!=snapshot.tick_hz) {return Err("Authority snapshot disagrees with status tick rate".into());}
                    stats.snapshots_received += 1;
                    if snapshot.tick <= latest_tick { stats.stale_snapshots_discarded += 1; }
                    if let Some(actor) = id && snapshot.tick > latest_tick {
                        let welcome=admission.as_ref().expect("Identity requires welcome");
                        if !welcome.accepts(&snapshot) {return Err("Snapshot epoch, actor or frame mismatch".into());}
                        if Some(snapshot.origin)!=last_origin { rebases+=1; last_origin=Some(snapshot.origin); }
                        debug_assert_eq!(welcome.id,actor);
                        latest_tick = snapshot.tick;
                        let info = client.network_info();
                        stats.rtt_ms = info.rtt * 1000.; stats.packet_loss = info.packet_loss;
                        stats.bytes_sent_per_second = info.bytes_sent_per_second;
                        stats.bytes_received_per_second = info.bytes_received_per_second;
                        let mut update=State { party:party.as_ref().and_then(|p|p.view()), chat:chat.as_ref().and_then(|c|c.view()), player_identity:identity_state.clone(), public_avatar_life:avatar_life_state.clone(), public_creature_attack:public_attack_state.clone(), public_population_attack:public_population_attack_state.clone(), quest_journal:None, quest_journal_reply:None, quest_journal_pending:false, player_life:player_life_state.clone(), quest_lifecycle:None, quest_lifecycle_reply:None, quest_lifecycle_pending:false, dialogue:None, guide:None, dialogue_reply:None, dialogue_pending:false, quest:quest_state.clone(), progression:progression_state.clone(), rewards:inventory.as_ref().and_then(|m|m.rewards.clone()), appearance:inventory.as_ref().and_then(|m|m.appearance.clone()), statuses:status_state.clone(), inventory:inventory.as_ref().and_then(|m|m.view.clone()), inventory_pending:inventory.as_ref().is_some_and(|m|m.pending()), approved_document:inventory.as_ref().and_then(|m|m.approved_document), document_reply:inventory.as_ref().and_then(|m|m.document_reply), combat:combat_state.clone(), autoattack:melee_state.clone(), targeting:targeting.clone(), id, snapshot: Some(snapshot), error: None, transport: Some(stats.clone()), welcome:admission.clone(), wire_rebases:rebases, chunk_report:last_report.clone(), chunk_ack:last_ack.clone(),chunk_offer:last_offer.clone(),correction,correction_received,correction_ready:correction_ready.clone() };
                        if let Some(mode)=&journal {mode.copy_to(&mut update);}
                        if let Some(mode)=&lifecycle {mode.copy_to(&mut update);}
                        if let Some(mode)=&dialogue {mode.copy_to(&mut update);}
                        state.send_replace(update);
                    }
                }
                if let (Some(mode),Some(welcome))=(&mut dialogue,&admission)
                    && mode.send(&mut client,welcome,current,&mut stats)? {
                    state.send_modify(|s|{mode.copy_to(s);s.transport=Some(stats.clone());});
                }
                if let (Some(mode),Some(welcome))=(&mut journal,&admission)
                    && mode.send(&mut client,welcome,current,&mut stats)? {
                    state.send_modify(|s|{mode.copy_to(s);s.transport=Some(stats.clone());});
                }
                if let (Some(mode),Some(welcome))=(&mut lifecycle,&admission)
                    && mode.send(&mut client,welcome,current,&mut stats)? {
                    state.send_modify(|s|{mode.copy_to(s);s.transport=Some(stats.clone());});
                }
                if commands.is_none() && id.is_some() && current >= next_input {
                    next_input = current + Duration::from_secs_f64(1. / f64::from(TICK_HZ));
                    sequence = sequence.checked_add(1).ok_or("Input sequence exhausted")?;
                    let intent = *input.borrow();
                    if !intent.valid() { return Err("Invalid local intent".into()); }
                    client.send_message(MOVEMENT_CHANNEL, encode(&Input { version: VERSION, epoch:admission.as_ref().unwrap().epoch, sequence, intent })?);
                }
                if let Some(queue)=&mut commands {
                    let mut latest=None;
                    for _ in 0..8 {match queue.try_recv() {Ok(packet)=>latest=Some(packet),Err(_)=>break,}}
                    if let (Some(welcome),Some(packet))=(&admission,latest) {
                        if packet.epoch!=welcome.epoch {return Err("Foreign local prediction commands".into());}
                        let bytes=if classic_source.is_some() {crate::classic_wire::encode_commands(&packet)?} else {packet.encode()?};
                        if client.can_send_message(MOVEMENT_CHANNEL,bytes.len()) {client.send_message(MOVEMENT_CHANNEL,bytes);}
                    }
                }
                if let (Some(welcome),Some(mode))=(&admission,&mut inventory)
                    && client.can_send_message(EVENT_CHANNEL,crate::reward_wire::REQUEST_BYTES) {
                    let actor=theia_core::identity::EntityKey {epoch:theia_core::identity::WorldEpoch::new(welcome.epoch).unwrap(),entity:theia_core::identity::EntityId::new(welcome.id).unwrap()};
                    if let Some(bytes)=mode.next(actor,current)? {
                        client.send_message(EVENT_CHANNEL,bytes);stats.inventory_requests_sent+=1;
                        state.send_modify(|s|{s.inventory_pending=true;s.approved_document=mode.approved_document;s.document_reply=mode.document_reply;s.transport=Some(stats.clone());});
                    }
                }
                if let (Some(welcome),Some(mode))=(&admission,combat.as_mut().and_then(|m|m.melee.as_mut()))
                    && mode.choices.has_changed().unwrap_or(false)
                    && client.can_send_message(EVENT_CHANNEL,crate::combat_wire::melee::REQUEST_BYTES)
                    && let Some(choice)=*mode.choices.borrow_and_update() {
                    // Consume stale local intents without re-stamping them into a new life.
                    if correction.is_some_and(|c| c.state.input.stream_epoch==choice.stream_epoch) {
                        let next=melee_sequence.checked_add(1).ok_or("Melee request sequence exhausted")?;
                        let request=crate::simulation::combat::autoattack::Request {
                            epoch:welcome.epoch,stream_epoch:choice.stream_epoch,sequence:next,target:choice.target,
                        };
                        client.send_message(EVENT_CHANNEL,crate::combat_wire::melee::encode_request(request)?);
                        melee_sequence=next;stats.melee_requests_sent+=1;
                    }
                }
                if let (Some(welcome),Some(mode))=(&admission,&mut combat) {
                    for _ in 0..4 {
                        if !client.can_send_message(EVENT_CHANNEL,crate::combat_wire::REQUEST_BYTES) {break;}
                        let Ok(choice)=mode.casts.try_recv() else {break;};
                        let next=cast_sequence.checked_add(1).ok_or("Cast request sequence exhausted")?;
                        let request=crate::combat_wire::Request::new(welcome.epoch,next,&choice.ability,choice.target,&mode.catalog)?;
                        client.send_message(EVENT_CHANNEL,request.encode()?);cast_sequence=next;stats.cast_requests_sent+=1;
                    }
                }
                if let Some(welcome)=&admission
                    && let Some(choices)=&mut choices
                    && (target_sequence==0 || choices.has_changed().unwrap_or(false))
                    && client.can_send_message(EVENT_CHANNEL,crate::targeting_wire::SELECTION_BYTES)
                    && let Some(choice)=*choices.borrow_and_update() {
                    // Consume the mailbox atomically only after capacity exists.
                    // Repeating an explicit choice is a fresh user request even
                    // if relevance previously cleared that same selected ID.
                    let next=target_sequence.checked_add(1).ok_or("Target sequence exhausted")?;
                    let message=crate::targeting_wire::Selection {epoch:welcome.epoch,sequence:next,target:choice.target};
                    client.send_message(EVENT_CHANNEL,message.encode()?);target_sequence=next;
                    stats.target_selections_sent+=1;
                }
                if let Some(welcome) = &admission
                    && let Some(chunks) = ready.as_ref().and_then(|r|r.borrow().clone())
                    && last_ready.as_ref() != Some(&chunks)
                {
                    let next = ready_sequence.checked_add(1).ok_or("Readiness sequence exhausted")?;
                    let message = ChunkReady {version:VERSION, epoch:welcome.epoch, sequence:next, chunks:chunks.iter().map(|id|[id.x,id.z]).collect()};
                    if !message.valid() { return Err("Invalid local chunk readiness".into()); }
                    let bytes = encode(&message)?;
                    if client.can_send_message(EVENT_CHANNEL, bytes.len()) {
                        client.send_message(EVENT_CHANNEL, bytes);
                        ready_sequence = next;
                        last_ready = Some(chunks);
                        stats.chunk_ready_reports_sent += 1;
                        ready_history.insert(next,message.clone());
                        while ready_history.len()>8 {ready_history.pop_first();}
                        last_report = Some(message);
                        state.send_modify(|value| {
                            value.chunk_report = last_report.clone();
                            value.transport = Some(stats.clone());
                        });
                    }
                }
                if let Some(chat)=&mut chat {chat.tick(&mut client,current,&state,&mut stats)?;}
                if let Some(party)=&mut party {party.tick(&mut client,current,&state,&mut stats)?;}
                stats.max_movement_queue_bytes = stats.max_movement_queue_bytes.max(CHANNEL_MEMORY_BYTES - client.channel_available_memory(MOVEMENT_CHANNEL));
                stats.max_event_queue_bytes = stats.max_event_queue_bytes.max(CHANNEL_MEMORY_BYTES - client.channel_available_memory(EVENT_CHANNEL));
                transport.send_packets(&mut client)?;
            }
        }}
        Ok(())
    }.await;
    transport.disconnect();
    result
}
