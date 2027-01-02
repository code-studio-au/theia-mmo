//! In-process development account HTTP boundary. Optional account-owned ticket
//! admission shares sessions; provider/SQL work stays outside simulation steps.
mod routes;
pub(crate) mod starts;
mod transport;
use axum::{
    Router,
    extract::DefaultBodyLimit,
    http::StatusCode,
    middleware,
    routing::{get, post},
};
use ring::{
    digest::{SHA256, digest},
    rand::{SecureRandom, SystemRandom},
};
use serde::{Deserialize, Serialize};
use std::{
    collections::{BTreeMap, VecDeque},
    fmt,
    net::SocketAddr,
    sync::{
        Arc, Mutex, MutexGuard,
        atomic::{AtomicU64, Ordering},
    },
    time::{Duration, Instant},
};
use theia_auth::cognito;
use theia_auth::{LoginAttempt, Provider, SessionAuthorization, Sessions, VerifiedIdentity};
use theia_core::coordinates::GlobalPosition;
use theia_persistence::{OwnerId, Publisher, WorkerStatus};
use tokio::{
    net::TcpListener,
    sync::{Semaphore, watch},
};
const MAX_FLOWS: usize = 16;
const FLOW_LIFETIME: Duration = Duration::from_secs(120);
const WEBSITE_ORIGIN: &str = "https://theiaonline.com";
const WEBSITE_ROSTER_PATH: &str = "/v1/me/characters";
pub type Result<T> = std::result::Result<T, ApiError>;
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Config {
    pub listen: SocketAddr,
    pub issuer: String,
    pub client_id: String,
    #[serde(default)]
    pub website_client_id: Option<String>,
    #[serde(default = "default_session_seconds")]
    pub session_seconds: u64,
}
pub const fn default_session_seconds() -> u64 {
    300
}

impl Config {
    pub fn hosted(&self) -> bool {
        self.issuer.starts_with("https://")
    }
}

/// Static/redacted errors only. Never format provider/SQL errors, bearer headers,
/// raw callback queries or request bodies in responses/diagnostics.
#[derive(Clone, Copy)]
pub struct ApiError(StatusCode, &'static str);
impl ApiError {
    fn bad() -> Self {
        Self(StatusCode::BAD_REQUEST, "Invalid request")
    }
    fn unauthorized() -> Self {
        Self(StatusCode::UNAUTHORIZED, "Account authorization required")
    }
    fn busy() -> Self {
        Self(
            StatusCode::SERVICE_UNAVAILABLE,
            "Account service busy; try again",
        )
    }
    fn internal() -> Self {
        Self(
            StatusCode::INTERNAL_SERVER_ERROR,
            "Account service unavailable",
        )
    }
}
impl fmt::Display for ApiError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(self.1)
    }
}
impl fmt::Debug for ApiError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        fmt::Display::fmt(self, f)
    }
}
impl std::error::Error for ApiError {}
impl axum::response::IntoResponse for ApiError {
    fn into_response(self) -> axum::response::Response {
        (self.0, axum::Json(serde_json::json!({"error":self.1}))).into_response()
    }
}
enum Outcome {
    Waiting(LoginAttempt),
    Exchanging,
    Ready {
        identity: VerifiedIdentity,
        owner: OwnerId,
    },
    Failed,
}
struct Flow {
    proof: [u8; 32],
    state: [u8; 32],
    deadline: Instant,
    outcome: Outcome,
}
#[derive(Default)]
struct Flows {
    pending: BTreeMap<String, Flow>,
    starts: VecDeque<Instant>,
}
#[derive(Default)]
struct Counters {
    connections: AtomicU64,
    refused: AtomicU64,
    peak_connections: AtomicU64,
    requests: AtomicU64,
    host_rejections: AtomicU64,
    origin_rejections: AtomicU64,
    overload: AtomicU64,
    login_starts: AtomicU64,
    logins: AtomicU64,
    login_failures: AtomicU64,
    expired_flows: AtomicU64,
    cancelled_flows: AtomicU64,
    polls: AtomicU64,
    lists: AtomicU64,
    creations: AtomicU64,
    selections: AtomicU64,
    logouts: AtomicU64,
}
#[derive(Serialize)]
pub struct Stats {
    pub connections: u64,
    pub refused_connections: u64,
    pub peak_connections: u64,
    pub requests: u64,
    pub host_rejections: u64,
    pub origin_rejections: u64,
    pub overloaded_requests: u64,
    pub login_starts: u64,
    pub verified_logins: u64,
    pub failed_logins: u64,
    pub expired_challenges: u64,
    pub cancelled_challenges: u64,
    pub consumed_polls: u64,
    pub character_lists: u64,
    pub created_characters: u64,
    pub selected_characters: u64,
    pub logouts: u64,
    pub pending_logins: usize,
    pub active_account_sessions: usize,
}
struct Inner {
    provider: Option<Arc<Provider>>,
    cognito: Option<cognito::Verifier>,
    website_cognito: Option<cognito::Verifier>,
    lifecycle: bool,
    publisher: Publisher,
    sessions: Arc<Mutex<Sessions<OwnerId>>>,
    game: Mutex<Option<Arc<crate::admissions::GameAdmissions>>>,
    flows: Mutex<Flows>,
    request_slots: Arc<Semaphore>,
    connection_slots: Arc<Semaphore>,
    counters: Counters,
    base: String,
    host: String,
    world: [u8; 32],
    starts: starts::Starts,
    fatal: watch::Sender<bool>,
}
type Shared = Arc<Inner>;
impl Inner {
    fn flows(&self) -> Result<MutexGuard<'_, Flows>> {
        self.flows.lock().map_err(|_| {
            self.fatal.send_replace(true);
            ApiError::internal()
        })
    }
    fn sessions(&self) -> Result<MutexGuard<'_, Sessions<OwnerId>>> {
        self.sessions.lock().map_err(|_| {
            self.fatal.send_replace(true);
            ApiError::internal()
        })
    }
    fn prune(&self, flows: &mut Flows) {
        let now = Instant::now();
        let before = flows.pending.len();
        flows.pending.retain(|_, flow| flow.deadline > now);
        self.counters
            .expired_flows
            .fetch_add((before - flows.pending.len()) as u64, Ordering::Relaxed);
        while flows
            .starts
            .front()
            .is_some_and(|time| now.duration_since(*time) >= Duration::from_secs(60))
        {
            flows.starts.pop_front();
        }
    }
    fn authorize(&self, headers: &axum::http::HeaderMap) -> Result<SessionAuthorization<OwnerId>> {
        let value = credential(headers)?;
        self.sessions()?
            .authorize(value)
            .map_err(|_| ApiError::unauthorized())
    }
    fn validate(&self, context: &SessionAuthorization<OwnerId>) -> Result<OwnerId> {
        self.sessions()?
            .validate(context)
            .map_err(|_| ApiError::unauthorized())
    }
    fn stats(&self) -> Result<Stats> {
        let pending_logins = {
            let mut flows = self.flows()?;
            self.prune(&mut flows);
            flows.pending.len()
        };
        let active_account_sessions = self.sessions()?.active();
        let c = &self.counters;
        let n = |a: &AtomicU64| a.load(Ordering::Relaxed);
        Ok(Stats {
            connections: n(&c.connections),
            refused_connections: n(&c.refused),
            peak_connections: n(&c.peak_connections),
            requests: n(&c.requests),
            host_rejections: n(&c.host_rejections),
            origin_rejections: n(&c.origin_rejections),
            overloaded_requests: n(&c.overload),
            login_starts: n(&c.login_starts),
            verified_logins: n(&c.logins),
            failed_logins: n(&c.login_failures),
            expired_challenges: n(&c.expired_flows),
            cancelled_challenges: n(&c.cancelled_flows),
            consumed_polls: n(&c.polls),
            character_lists: n(&c.lists),
            created_characters: n(&c.creations),
            selected_characters: n(&c.selections),
            logouts: n(&c.logouts),
            pending_logins,
            active_account_sessions,
        })
    }
}
fn credential(headers: &axum::http::HeaderMap) -> Result<&str> {
    let token = bearer(headers)?;
    if token.len() != 64 {
        return Err(ApiError::unauthorized());
    }
    Ok(token)
}

fn bearer(headers: &axum::http::HeaderMap) -> Result<&str> {
    let mut values = headers.get_all(axum::http::header::AUTHORIZATION).iter();
    let value = values
        .next()
        .ok_or_else(ApiError::unauthorized)?
        .to_str()
        .map_err(|_| ApiError::unauthorized())?;
    if values.next().is_some() {
        return Err(ApiError::unauthorized());
    }
    let (scheme, token) = value.split_once(' ').ok_or_else(ApiError::unauthorized)?;
    if !scheme.eq_ignore_ascii_case("Bearer") || token.is_empty() {
        return Err(ApiError::unauthorized());
    }
    Ok(token)
}
fn hash(value: &str) -> [u8; 32] {
    digest(&SHA256, value.as_bytes())
        .as_ref()
        .try_into()
        .unwrap()
}
fn random(bytes: usize) -> Result<String> {
    // Only fixed small sizes are used for public challenge IDs/private proofs.
    let mut data = [0; 32];
    if bytes > data.len() {
        return Err(ApiError::internal());
    }
    SystemRandom::new()
        .fill(&mut data[..bytes])
        .map_err(|_| ApiError::internal())?;
    Ok(data[..bytes].iter().map(|b| format!("{b:02x}")).collect())
}
/// Store/wire pairs validated before the account service starts accepting entry.
#[derive(Default)]
pub struct GameProfiles {
    /// Explicit wire agreement for reward-bearing journals only.
    pub reward_journal: Option<Arc<theia_network::quest_journal::Profile>>,
    pub documents: Option<Arc<theia_network::documents::Profile>>,
    pub quest_journal: Option<theia_persistence::QuestJournalCatalog>,
    pub inventory: Option<theia_persistence::InventoryCatalog>,
    pub rewards: Option<(
        theia_persistence::RewardCatalog,
        Arc<theia_network::reward_wire::Profile>,
    )>,
    pub progression: Option<(
        theia_persistence::ProgressionCatalog,
        Arc<theia_network::progression_wire::Profile>,
    )>,
    pub quest: Option<(
        theia_persistence::QuestCatalog,
        Arc<theia_network::quest_wire::Profile>,
    )>,
    pub quest_lifecycle: Option<(
        theia_persistence::QuestLifecycleCatalog,
        Arc<theia_network::quest_lifecycle_wire::Profile>,
    )>,
    pub vendor: Option<(
        theia_persistence::VendorCatalog,
        Arc<theia_network::vendor_wire::Profile>,
    )>,
}
impl GameProfiles {
    pub(crate) fn check_reward_context(&self) -> Result<()> {
        let reward_journal = &self.reward_journal;
        let quest_journal = &self.quest_journal;
        if reward_journal.is_some()
            != quest_journal
                .as_ref()
                .is_some_and(|j| j.item_rewards().is_some())
            || reward_journal.as_ref().is_some_and(|w| {
                w.item_rewards().is_none()
                    || quest_journal.as_ref().is_none_or(|j| j.hash() != w.hash())
            })
        {
            return Err(ApiError::internal());
        }
        Ok(())
    }
}

pub struct AccountService {
    listener: TcpListener,
    router: Router,
    state: Shared,
    fatal: watch::Receiver<bool>,
}
impl AccountService {
    /// The caller owns the realm's database worker and must provide the real saved
    /// world identity and a prepared, supported default body-centre spawn.
    pub async fn prepare(
        config: Config,
        publisher: Publisher,
        world: [u8; 32],
        spawn: GlobalPosition,
    ) -> Result<Self> {
        Self::prepare_starts(config, publisher, world, starts::Starts::single(spawn)).await
    }
    pub(crate) async fn prepare_starts(
        config: Config,
        publisher: Publisher,
        world: [u8; 32],
        starts: starts::Starts,
    ) -> Result<Self> {
        if !config.listen.ip().is_loopback() || world == [0; 32] {
            return Err(ApiError::bad());
        }
        let sessions = Sessions::with_max_age(Duration::from_secs(config.session_seconds))
            .map_err(|_| ApiError::bad())?;
        let listener = TcpListener::bind(config.listen)
            .await
            .map_err(|_| ApiError::internal())?;
        let address = listener.local_addr().map_err(|_| ApiError::internal())?;
        let base = format!("http://{address}");
        let host = address.to_string();
        let (provider, cognito) = if config.hosted() {
            let verifier = cognito::Verifier::discover(&config.issuer, &config.client_id)
                .await
                .map_err(|_| ApiError::internal())?;
            (None, Some(verifier))
        } else {
            let provider = Provider::discover_loopback(
                &config.issuer,
                &config.client_id,
                &format!("{base}/callback"),
            )
            .await
            .map_err(|_| ApiError::internal())?;
            (Some(provider), None)
        };
        let (fatal, fatal_receiver) = watch::channel(false);
        let hosted = cognito.is_some();
        let website_cognito = if let Some(client_id) = config.website_client_id.as_deref() {
            if !hosted || client_id == config.client_id {
                return Err(ApiError::bad());
            }
            Some(
                cognito::Verifier::discover_website(&config.issuer, client_id)
                    .await
                    .map_err(|_| ApiError::internal())?,
            )
        } else {
            None
        };
        let state = Arc::new(Inner {
            provider,
            cognito,
            website_cognito,
            lifecycle: hosted && std::env::var_os("THEIA_REALM_LIFECYCLE_DIR").is_some(),
            publisher,
            sessions: Arc::new(Mutex::new(sessions)),
            game: Mutex::new(None),
            flows: Mutex::new(Flows::default()),
            request_slots: Arc::new(Semaphore::new(16)),
            connection_slots: Arc::new(Semaphore::new(64)),
            counters: Counters::default(),
            base,
            host,
            world,
            starts,
            fatal,
        });
        let router = if hosted {
            Router::new().route("/auth/hosted", post(routes::hosted))
        } else {
            Router::new()
                .route("/auth/start", post(routes::start))
                .route("/callback", get(routes::callback))
                .route("/auth/poll", post(routes::poll))
                .route("/auth/cancel", post(routes::cancel))
                .route("/development/auth-metrics", get(routes::metrics))
        };
        let router = if state.website_cognito.is_some() {
            router.route(
                WEBSITE_ROSTER_PATH,
                get(routes::website_roster).options(routes::website_preflight),
            )
        } else {
            router
        };
        let router = router
            .route("/ready", get(routes::ready))
            .route("/auth/logout", post(routes::logout))
            .route("/characters", get(routes::list).post(routes::create))
            .route("/characters/select", post(routes::select))
            .route("/characters/enter", post(routes::enter))
            .layer(DefaultBodyLimit::max(4096))
            .layer(middleware::from_fn_with_state(
                state.clone(),
                transport::guard,
            ))
            .with_state(state.clone());
        Ok(Self {
            listener,
            router,
            state,
            fatal: fatal_receiver,
        })
    }
    /// Install before serving. Account-only qualification/ordinary development
    /// remain valid without a game ticket issuer.
    pub fn enable_game(
        &mut self,
        issuer: theia_network::renet_runtime::TicketIssuer,
    ) -> Result<Arc<crate::admissions::GameAdmissions>> {
        self.enable_game_with_inventory(issuer, None)
    }
    pub fn enable_game_with_inventory(
        &mut self,
        issuer: theia_network::renet_runtime::TicketIssuer,
        inventory: Option<theia_persistence::InventoryCatalog>,
    ) -> Result<Arc<crate::admissions::GameAdmissions>> {
        self.enable_game_with_rewards(issuer, inventory, None)
    }
    pub fn enable_game_with_rewards(
        &mut self,
        issuer: theia_network::renet_runtime::TicketIssuer,
        inventory: Option<theia_persistence::InventoryCatalog>,
        rewards: Option<(
            theia_persistence::RewardCatalog,
            Arc<theia_network::reward_wire::Profile>,
        )>,
    ) -> Result<Arc<crate::admissions::GameAdmissions>> {
        self.enable_game_with_progression(issuer, inventory, rewards, None)
    }
    pub fn enable_game_with_progression(
        &mut self,
        issuer: theia_network::renet_runtime::TicketIssuer,
        inventory: Option<theia_persistence::InventoryCatalog>,
        rewards: Option<(
            theia_persistence::RewardCatalog,
            Arc<theia_network::reward_wire::Profile>,
        )>,
        progression: Option<(
            theia_persistence::ProgressionCatalog,
            Arc<theia_network::progression_wire::Profile>,
        )>,
    ) -> Result<Arc<crate::admissions::GameAdmissions>> {
        self.enable_game_with_objectives(issuer, inventory, rewards, progression, None)
    }
    pub fn enable_game_with_objectives(
        &mut self,
        issuer: theia_network::renet_runtime::TicketIssuer,
        inventory: Option<theia_persistence::InventoryCatalog>,
        rewards: Option<(
            theia_persistence::RewardCatalog,
            Arc<theia_network::reward_wire::Profile>,
        )>,
        progression: Option<(
            theia_persistence::ProgressionCatalog,
            Arc<theia_network::progression_wire::Profile>,
        )>,
        quest: Option<(
            theia_persistence::QuestCatalog,
            Arc<theia_network::quest_wire::Profile>,
        )>,
    ) -> Result<Arc<crate::admissions::GameAdmissions>> {
        self.enable_game_with_vendors(issuer, inventory, rewards, progression, quest, None)
    }
    #[allow(clippy::too_many_arguments)]
    pub fn enable_game_with_vendors(
        &mut self,
        issuer: theia_network::renet_runtime::TicketIssuer,
        inventory: Option<theia_persistence::InventoryCatalog>,
        rewards: Option<(
            theia_persistence::RewardCatalog,
            Arc<theia_network::reward_wire::Profile>,
        )>,
        progression: Option<(
            theia_persistence::ProgressionCatalog,
            Arc<theia_network::progression_wire::Profile>,
        )>,
        quest: Option<(
            theia_persistence::QuestCatalog,
            Arc<theia_network::quest_wire::Profile>,
        )>,
        vendor: Option<(
            theia_persistence::VendorCatalog,
            Arc<theia_network::vendor_wire::Profile>,
        )>,
    ) -> Result<Arc<crate::admissions::GameAdmissions>> {
        self.enable_game_with_profiles(
            issuer,
            GameProfiles {
                reward_journal: None,
                documents: None,
                quest_journal: None,
                inventory,
                rewards,
                progression,
                quest,
                vendor,
                quest_lifecycle: None,
            },
        )
    }
    pub fn enable_game_with_profiles(
        &mut self,
        issuer: theia_network::renet_runtime::TicketIssuer,
        profiles: GameProfiles,
    ) -> Result<Arc<crate::admissions::GameAdmissions>> {
        profiles.check_reward_context()?;
        let GameProfiles {
            reward_journal,
            documents,
            quest_journal,
            inventory,
            rewards,
            progression,
            quest,
            vendor,
            quest_lifecycle,
        } = profiles;
        if documents.as_ref().is_some_and(|d| {
            quest_journal
                .as_ref()
                .and_then(|j| j.documents())
                .is_none_or(|bound| bound.hash() != d.hash())
        }) {
            return Err(ApiError::internal());
        }
        if usize::from(quest.is_some())
            + usize::from(quest_lifecycle.is_some())
            + usize::from(quest_journal.is_some())
            > 1
        {
            return Err(ApiError::internal());
        }
        let mut slot = self.state.game.lock().map_err(|_| ApiError::internal())?;
        if slot.is_some() {
            return Err(ApiError::internal());
        }
        let (rewards, quest_loot) = match rewards {
            Some((profile, wire)) if profile.quest_journal().is_some() => {
                (None, Some((profile, wire)))
            }
            other => (other, None),
        };
        let mut gate = if let Some((rewards, wire)) = rewards {
            if inventory
                .as_ref()
                .is_none_or(|i| i.hash() != rewards.items().hash())
            {
                return Err(ApiError::internal());
            }
            crate::admissions::GameAdmissions::new_rewards(
                self.state.sessions.clone(),
                issuer,
                self.state.world,
                rewards,
                wire,
                self.state.publisher.clone(),
            )
            .map_err(|_| ApiError::internal())?
        } else if let Some(profile) = inventory {
            crate::admissions::GameAdmissions::new_inventory(
                self.state.sessions.clone(),
                issuer,
                self.state.world,
                profile,
                self.state.publisher.clone(),
            )
            .map_err(|_| ApiError::internal())?
        } else {
            crate::admissions::GameAdmissions::new(
                self.state.sessions.clone(),
                issuer,
                self.state.world,
            )
        };
        if let Some((profile, wire)) = progression {
            crate::admissions::GameAdmissions::with_progression(
                &mut gate,
                profile,
                wire,
                self.state.publisher.clone(),
            )
            .map_err(|_| ApiError::internal())?;
        }
        if let Some((profile, wire)) = quest {
            crate::admissions::GameAdmissions::with_quest(&mut gate, profile, wire)
                .map_err(|_| ApiError::internal())?;
        }
        if let Some((profile, wire)) = quest_lifecycle {
            crate::admissions::GameAdmissions::with_quest_lifecycle(&mut gate, profile, wire)
                .map_err(|_| ApiError::internal())?;
        }
        if let Some(profile) = quest_journal {
            match (reward_journal, documents) {
                (Some(wire), _) => {
                    crate::admissions::GameAdmissions::with_item_reward_quest_journal(
                        &mut gate, profile, wire,
                    )
                }
                (None, Some(documents)) => {
                    crate::admissions::GameAdmissions::with_document_quest_journal(
                        &mut gate, profile, documents,
                    )
                }
                (None, None) => {
                    crate::admissions::GameAdmissions::with_quest_journal(&mut gate, profile)
                }
            }
            .map_err(|_| ApiError::internal())?;
        }
        if let Some((profile, wire)) = quest_loot {
            crate::admissions::GameAdmissions::with_quest_loot(&mut gate, profile, wire)
                .map_err(|_| ApiError::internal())?;
        }
        if let Some((profile, wire)) = vendor {
            crate::admissions::GameAdmissions::with_vendor(&mut gate, profile, wire)
                .map_err(|_| ApiError::internal())?;
        }
        *slot = Some(gate.clone());
        Ok(gate)
    }
    pub fn address(&self) -> &str {
        &self.state.base
    }
    pub async fn run(
        self,
        shutdown: watch::Receiver<bool>,
        database: watch::Receiver<WorkerStatus>,
    ) -> Result<Stats> {
        transport::run(self, shutdown, database).await
    }
}

#[cfg(test)]
mod session_config_tests {
    use super::*;
    #[test]
    fn old_account_configuration_retains_default_and_explicit_lifetimes_are_checked() {
        let mut raw = serde_json::json!({"listen":"127.0.0.1:0","issuer":"http://127.0.0.1:123/realm","client_id":"native"});
        let config: Config = serde_json::from_value(raw.clone()).unwrap();
        assert_eq!(config.session_seconds, 300);
        for seconds in [60, 3600, 43200] {
            raw["session_seconds"] = serde_json::json!(seconds);
            let config: Config = serde_json::from_value(raw.clone()).unwrap();
            assert!(
                Sessions::<u64>::with_max_age(Duration::from_secs(config.session_seconds)).is_ok()
            );
        }
        for value in [
            serde_json::json!(-1),
            serde_json::json!(1.5),
            serde_json::json!("3600"),
        ] {
            raw["session_seconds"] = value;
            assert!(serde_json::from_value::<Config>(raw.clone()).is_err());
        }
    }
}
