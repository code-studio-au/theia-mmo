//! Presentation bridge. Transport I/O runs on a bounded background worker, never in Update.
use crate::{
    movement::{LocalPawn, Motion, MoveIntent},
    scene::{NetworkHud, PawnAssets},
};
use bevy::prelude::*;
use std::{net::SocketAddr, path::PathBuf, thread::JoinHandle, time::Instant};
use theia_core::coordinates::GlobalPosition;
use theia_network::{
    client::{self, State},
    wire::{Intent, TICK_HZ},
};
use tokio::sync::watch;

#[derive(Resource)]
pub struct Network {
    chat_actions: Option<tokio::sync::mpsc::Sender<theia_network::chat_client::Compose>>,
    party_actions: Option<tokio::sync::mpsc::Sender<theia_network::party_client::Intent>>,
    pub(crate) avatar_pose_resets: u64,
    avatar_life_events:
        Option<tokio::sync::mpsc::Receiver<theia_network::avatar_life_wire::Observation>>,
    public_attack_events:
        Option<tokio::sync::mpsc::Receiver<theia_network::creature_attack_wire::Observation>>,
    public_population_events:
        Option<tokio::sync::mpsc::Receiver<theia_network::creature_attack_wire::population::Frame>>,
    physical_profile: Option<std::sync::Arc<theia_network::simulation::combat::physical::Profile>>,
    white_profile: Option<std::sync::Arc<theia_network::simulation::combat::white_melee::Profile>>,
    pub(crate) dodge_input: Option<theia_network::dodge_input::Input>,
    pub(crate) dodge_request: Option<theia_network::dodging::Request>,
    life_events: Option<
        tokio::sync::mpsc::Receiver<theia_network::simulation::combat::player_life::Observation>,
    >,
    journal_actions:
        Option<tokio::sync::mpsc::Sender<theia_network::renet_runtime::quest_journal::Intent>>,
    quest_actions:
        Option<tokio::sync::mpsc::Sender<theia_network::renet_runtime::quest_lifecycle::Intent>>,
    dialogue: Option<tokio::sync::mpsc::Sender<theia_network::renet_runtime::dialogue::Intent>>,
    items: Option<tokio::sync::mpsc::Sender<theia_core::inventory::ItemCommand>>,
    pickups: Option<tokio::sync::mpsc::Sender<theia_network::renet_runtime::inventory::Pickup>>,
    /// Reserves one UI intent across panels until a later item reply arrives.
    item_reservation: std::sync::atomic::AtomicU64,
    input: watch::Sender<Intent>,
    pub(crate) loading_blocked: bool,
    chunk_ready: watch::Sender<Option<Vec<theia_core::coordinates::ChunkId>>>,
    state: watch::Receiver<State>,
    stop: watch::Sender<bool>,
    worker: Option<JoinHandle<()>>,
    latest_tick: u64,
    tick_hz: u32,
    pub smoke: Option<Smoke>,
    started: Instant,
    transport: &'static str,
    render_origin: Option<[f64; 3]>,
    local_global: Option<GlobalPosition>,
    local_track: Option<RemotePawn>,
    pub(crate) prediction: Option<theia_network::prediction_driver::Driver>,
    prediction_commands:
        Option<tokio::sync::mpsc::Sender<theia_network::prediction_wire::Commands>>,
    predicted_tick: u64,
    target_choice: Option<watch::Sender<Option<theia_network::targeting::Choice>>>,
    casts: Option<tokio::sync::mpsc::Sender<theia_network::renet_runtime::CastChoice>>,
    melee: Option<watch::Sender<Option<theia_network::renet_runtime::MeleeChoice>>>,
    combat_events: Option<tokio::sync::mpsc::Receiver<theia_network::combat_wire::Batch>>,
}
fn target_choice_matches(
    selected: theia_core::identity::EntityId,
    desired: Option<theia_network::targeting::Choice>,
) -> bool {
    desired.is_none_or(|choice| choice.target == Some(selected))
}

fn portrait_target(
    view: &theia_network::targeting_wire::State,
    desired: Option<theia_network::targeting::Choice>,
) -> Option<theia_core::identity::EntityId> {
    let entity = desired.map_or(view.selected, |choice| choice.target)?;
    view.targets
        .iter()
        .any(|t| t.key.entity == entity)
        .then_some(entity)
}

pub struct Smoke {
    output: PathBuf,
    direction: [i16; 2],
    gaits: bool,
    gait_actors: usize,
    gait_stage: u8,
    jump_demo: bool,
    chunk_route: bool,
    jump_peak: f32,
    remote_jump_peak: f32,
    full_map: bool,
    map_inside: bool,
    map_goals: Option<[[f32; 2]; 6]>,
    map_samples: Vec<theia_network::wire::Player>,
    house: bool,
    camera_blocked: bool,
    camera_restored: bool,
    interior: bool,
    route: bool,
    route_stage: usize,
    stage_started: Option<Instant>,
    entered: Option<theia_network::wire::Player>,
    exited: Option<theia_network::wire::Player>,
    wall: Option<theia_network::wire::Player>,
    inside_camera: bool,
    ready: Option<Instant>,
    ready_announced: bool,
    start_gate: Option<PathBuf>,
    capture_gate: Option<PathBuf>,
    finish_gate: Option<PathBuf>,
    first: Option<theia_network::wire::Snapshot>,
    max_players: usize,
    capture_requested: bool,
}
impl Network {
    pub(crate) fn can_act(&self) -> bool {
        let state = self.state.borrow();
        !self.loading_blocked
            && state.error.is_none()
            && (self.life_events.is_none()
                || state.player_life.as_ref().is_some_and(|life| {
                    state
                        .correction
                        .is_some_and(|correction| life.movement_allowed(&correction.state))
                }))
    }
    pub(crate) fn next_avatar_life_event(
        &mut self,
    ) -> Option<theia_network::avatar_life_wire::Observation> {
        self.avatar_life_events.as_mut()?.try_recv().ok()
    }
    pub(crate) fn next_public_attack_event(
        &mut self,
    ) -> Option<theia_network::creature_attack_wire::Observation> {
        self.public_attack_events.as_mut()?.try_recv().ok()
    }
    pub(crate) fn next_public_population_event(
        &mut self,
    ) -> Option<theia_network::creature_attack_wire::population::Frame> {
        self.public_population_events.as_mut()?.try_recv().ok()
    }
    pub(crate) fn next_life_event(
        &mut self,
    ) -> Option<theia_network::simulation::combat::player_life::Observation> {
        self.life_events.as_mut()?.try_recv().ok()
    }
    pub(crate) fn request_quest_journal(
        &self,
        intent: theia_network::renet_runtime::quest_journal::Intent,
    ) -> bool {
        if !self.can_act() {
            return false;
        }
        let state = self.state.borrow();
        if state.error.is_some() || state.quest_journal_pending || state.quest_journal.is_none() {
            return false;
        }
        self.journal_actions
            .as_ref()
            .is_some_and(|queue| queue.try_send(intent).is_ok())
    }
    pub(crate) fn request_quest(
        &self,
        intent: theia_network::renet_runtime::quest_lifecycle::Intent,
    ) -> bool {
        if !self.can_act() {
            return false;
        }
        let state = self.state.borrow();
        if state.error.is_some() || state.quest_lifecycle_pending || state.quest_lifecycle.is_none()
        {
            return false;
        }
        self.quest_actions
            .as_ref()
            .is_some_and(|queue| queue.try_send(intent).is_ok())
    }

    pub(crate) fn request_dialogue(
        &self,
        revision: u64,
        action: theia_network::dialogue::Action,
    ) -> bool {
        if !self.can_act() {
            return false;
        }
        let state = self.state.borrow();
        if state.error.is_some() || state.dialogue_pending {
            return false;
        }
        if state.dialogue.is_none() {
            return false;
        }
        self.dialogue.as_ref().is_some_and(|queue| {
            queue
                .try_send(theia_network::renet_runtime::dialogue::Intent {
                    expected_revision: revision,
                    action,
                })
                .is_ok()
        })
    }
    pub(crate) fn request_pickup(
        &self,
        claim: theia_core::rewards::ClaimId,
        life: theia_core::progression::KillId,
    ) -> bool {
        let state = self.state.borrow();
        let Some(view) = &state.inventory else {
            return false;
        };
        if self.loading_blocked
            || !self.connected()
            || !state.rewards.as_ref().is_some_and(|r| {
                r.available
                    .iter()
                    .any(|r| r.claim == claim && r.corpse.is_some_and(|c| c.life == life))
            })
            || !self.reserve_item(&state)
        {
            return false;
        }
        let accepted = self.pickups.as_ref().is_some_and(|queue| {
            queue
                .try_send(theia_network::renet_runtime::inventory::Pickup {
                    command: theia_core::rewards::ClaimCommand {
                        claim,
                        expected_revision: view.bag.revision(),
                    },
                    life,
                })
                .is_ok()
        });
        if !accepted {
            self.item_reservation
                .store(0, std::sync::atomic::Ordering::Release);
        }
        accepted
    }
    fn reserve_item(&self, state: &State) -> bool {
        reserve_item_slot(
            &self.item_reservation,
            state.inventory_pending,
            state
                .inventory
                .as_ref()
                .and_then(|i| i.reply)
                .map_or(0, |r| r.sequence),
        )
    }
    pub(crate) fn request_reward(&self, claim: theia_core::rewards::ClaimId) -> bool {
        if !self.state.borrow().rewards.as_ref().is_some_and(|s| {
            s.available
                .iter()
                .any(|r| r.claim == claim && r.corpse.is_none())
        }) {
            return false;
        }
        self.request_item(|revision| {
            theia_core::rewards::ClaimCommand {
                claim,
                expected_revision: revision,
            }
            .into()
        })
    }
    pub(crate) fn request_vendor(&self, command: theia_core::vendors::Command) -> bool {
        if self
            .state
            .borrow()
            .inventory
            .as_ref()
            .is_none_or(|v| v.bag.revision() != command.expected_revision)
        {
            return false;
        }
        self.request_item(|_| command.into())
    }
    pub(crate) fn request_document(&self, command: theia_core::documents::OpenCommand) -> bool {
        self.request_item(|_| command.into())
    }
    pub(crate) fn request_inventory(&self, operation: theia_core::inventory::Operation) -> bool {
        self.request_item(|revision| {
            theia_core::inventory::Command {
                expected_revision: revision,
                operation,
            }
            .into()
        })
    }
    /// Destruction stays bound to the stack/revision explicitly confirmed by
    /// the player; never substitute a newer observed revision during enqueue.
    pub(crate) fn request_destruction(
        &self,
        expected_revision: u64,
        from: u8,
        amount: u32,
    ) -> bool {
        self.request_item(|_| {
            theia_core::inventory::Command {
                expected_revision,
                operation: theia_core::inventory::Operation::Destroy { from, amount },
            }
            .into()
        })
    }
    pub(crate) fn request_equipment(
        &self,
        operation: theia_core::inventory::EquipmentOperation,
    ) -> bool {
        if !self
            .state
            .borrow()
            .inventory
            .as_ref()
            .is_some_and(|s| s.bag.equipment_enabled())
        {
            return false;
        }
        self.request_item(|revision| {
            theia_core::inventory::EquipmentCommand {
                expected_revision: revision,
                operation,
            }
            .into()
        })
    }
    fn request_item(
        &self,
        command: impl FnOnce(u64) -> theia_core::inventory::ItemCommand,
    ) -> bool {
        if self.loading_blocked || !self.connected() {
            return false;
        }
        let state = self.state.borrow();
        let Some(view) = &state.inventory else {
            return false;
        };
        if !self.reserve_item(&state) {
            return false;
        }
        let accepted = self
            .items
            .as_ref()
            .is_some_and(|sender| sender.try_send(command(view.bag.revision())).is_ok());
        if !accepted {
            self.item_reservation
                .store(0, std::sync::atomic::Ordering::Release);
        }
        accepted
    }
    pub(crate) fn white_profile(
        &self,
    ) -> Option<&theia_network::simulation::combat::white_melee::Profile> {
        self.white_profile.as_deref()
    }
    pub(crate) fn physical_profile(
        &self,
    ) -> Option<&theia_network::simulation::combat::physical::Profile> {
        self.physical_profile.as_deref()
    }
    pub(crate) fn autoattack_enabled(&self) -> bool {
        self.melee.is_some()
    }
    pub(crate) fn request_autoattack(
        &self,
        target: Option<theia_core::identity::EntityKey>,
    ) -> bool {
        if !self.can_act() {
            return false;
        }
        let state = self.state.borrow();
        let Some(correction) = state.correction else {
            return false;
        };
        if target.is_some_and(|t| t.epoch != correction.state.actor.epoch) {
            return false;
        }
        self.melee.as_ref().is_some_and(|sender| {
            sender
                .send(Some(theia_network::renet_runtime::MeleeChoice {
                    stream_epoch: correction.state.input.stream_epoch,
                    target,
                }))
                .is_ok()
        })
    }
    pub(crate) fn request_cast(
        &self,
        ability: theia_core::content::ContentId,
        target: theia_core::identity::EntityId,
    ) -> bool {
        if !self.can_act() {
            return false;
        }
        self.casts.as_ref().is_some_and(|s| {
            s.try_send(theia_network::renet_runtime::CastChoice { ability, target })
                .is_ok()
        })
    }
    pub(crate) fn next_combat_events(&mut self) -> Option<theia_network::combat_wire::Batch> {
        self.combat_events.as_mut()?.try_recv().ok()
    }
    pub(crate) fn request_target(&self, target: Option<theia_core::identity::EntityId>) {
        if self.loading_blocked {
            return;
        }
        if let Some(choices) = &self.target_choice {
            choices.send_replace(Some(theia_network::targeting::Choice { target }));
        }
    }
    /// Suppress the old hostile immediately when a newer choice is waiting for
    /// acknowledgement. The mailbox retains the latest intent across old replies.
    pub(crate) fn confirmed_hostile_target(
        &self,
        state: &State,
    ) -> Option<theia_core::identity::EntityId> {
        let selected = state.targeting.as_ref()?.selected?;
        let desired = self.target_choice.as_ref().and_then(|s| *s.borrow());
        target_choice_matches(selected, desired).then_some(selected)
    }
    /// Only presentation can use a pending choice from the checked hostile list.
    pub(crate) fn hostile_portrait_target(
        &self,
        state: &State,
    ) -> Option<theia_core::identity::EntityId> {
        let view = state.targeting.as_ref()?;
        portrait_target(view, self.target_choice.as_ref().and_then(|s| *s.borrow()))
    }
    pub(crate) fn target_intent_matches(&self, selected: theia_core::identity::EntityId) -> bool {
        target_choice_matches(
            selected,
            self.target_choice.as_ref().and_then(|s| *s.borrow()),
        )
    }
    pub(crate) fn current_intent(&self) -> Intent {
        *self.input.borrow()
    }
    pub(crate) fn movement_measurement_context(
        &self,
        patch: Option<theia_core::coordinates::ChunkId>,
    ) -> Option<crate::movement_metrics::Context> {
        // A transport correction can arrive between Update presentation and
        // Last diagnostics. Do not sample the hidden startup placeholder before
        // a first admitted global pose has actually been rendered.
        self.local_global?;
        let state = self.state.borrow();
        let correction = state.correction?;
        Some(crate::movement_metrics::Context {
            intent: self.current_intent(),
            speed: correction.speed,
            stream: correction.state.input.stream_epoch,
            accepted_ready: correction.state.ready_sequence,
            reported_ready: state.chunk_report.as_ref().map_or(0, |r| r.sequence),
            patch,
            clock_resets: self.prediction.as_ref().map_or(0, |p| p.stats.clock_resets),
        })
    }
    pub(crate) fn publish_chunks(&self, ids: Vec<theia_core::coordinates::ChunkId>) {
        self.chunk_ready.send_if_modified(|previous| {
            if previous.as_ref() == Some(&ids) {
                false
            } else {
                *previous = Some(ids);
                true
            }
        });
    }
    pub(crate) fn rendered_global(&self) -> Option<GlobalPosition> {
        self.local_global
    }
    pub(crate) fn local_motion_segment(&self) -> Option<[GlobalPosition; 2]> {
        self.local_track.as_ref().map(RemotePawn::global_endpoints)
    }
    pub(crate) fn local_actor_id(&self) -> Option<u64> {
        self.state.borrow().id
    }
    pub(crate) fn state(&self) -> State {
        self.state.borrow().clone()
    }
    pub(crate) fn chat_action(&self, compose: theia_network::chat_client::Compose) -> bool {
        let state = self.state.borrow();
        if self.loading_blocked
            || state.error.is_some()
            || state
                .chat
                .as_ref()
                .is_none_or(|view| view.pending || view.exhausted)
        {
            return false;
        }
        self.chat_actions
            .as_ref()
            .is_some_and(|actions| actions.try_send(compose).is_ok())
    }
    pub(crate) fn party_action(&self, intent: theia_network::party_client::Intent) -> bool {
        if self.loading_blocked {
            return false;
        }
        self.party_actions
            .as_ref()
            .is_some_and(|actions| actions.try_send(intent).is_ok())
    }
    pub fn camera_test_blocked(&self) -> bool {
        self.smoke.as_ref().is_some_and(|s| {
            s.house
                && s.ready
                    .is_some_and(|t| (2.8..3.2).contains(&t.elapsed().as_secs_f32()))
        })
    }
    pub fn connected(&self) -> bool {
        let state = self.state.borrow();
        state.snapshot.is_some() && state.error.is_none()
    }
    #[allow(clippy::too_many_arguments)]
    pub fn from_args(
        args: &[String],
        frontend: Option<std::path::PathBuf>,
        prediction: bool,
        expected_world: [u8; 32],
        targeted: bool,
        player_life_profile: Option<std::sync::Arc<theia_network::player_life_wire::Profile>>,
        public_attack_profile: Option<std::sync::Arc<theia_network::creature_attack_wire::Profile>>,
        public_population_profile: Option<
            std::sync::Arc<theia_network::creature_attack_wire::population::PopulationProfile>,
        >,
        public_avatar_profile: Option<std::sync::Arc<theia_network::avatar_life_wire::Profile>>,
        combat_catalog: Option<std::sync::Arc<theia_core::abilities::Catalog>>,
        inventory_profile: Option<theia_network::renet_runtime::inventory::Profile>,
        status_catalog: Option<std::sync::Arc<theia_core::statuses::Catalog>>,
        progression_profile: Option<std::sync::Arc<theia_network::progression_wire::Profile>>,
        quest_profile: Option<std::sync::Arc<theia_network::quest_wire::Profile>>,
        lifecycle_profile: Option<std::sync::Arc<theia_network::quest_lifecycle_wire::Profile>>,
        journal_profile: Option<std::sync::Arc<theia_network::quest_journal::Profile>>,
        dialogue_profile: Option<std::sync::Arc<theia_network::dialogue::Profile>>,
        dodge_profile: Option<std::sync::Arc<theia_network::dodging::Profile>>,
        classic: bool,
        parties: bool,
        chat_area: Option<theia_core::chat::Area>,
        melee_catalog: Option<std::sync::Arc<theia_core::melee::Catalog>>,
        physical_profile: Option<
            std::sync::Arc<theia_network::simulation::combat::physical::Profile>,
        >,
        white_profile: Option<
            std::sync::Arc<theia_network::simulation::combat::white_melee::Profile>,
        >,
        ability_profile: Option<
            std::sync::Arc<theia_network::simulation::combat::ability_damage::Profile>,
        >,
        membership_profile: Option<std::sync::Arc<theia_network::combat_membership_wire::Profile>>,
    ) -> Result<Self, Box<dyn std::error::Error>> {
        if membership_profile.is_some()
            && (ability_profile.is_none() || player_life_profile.is_none())
        {
            return Err("Combat membership requires ability damage and player life".into());
        }
        if player_life_profile.is_some() && (!prediction || combat_catalog.is_none()) {
            return Err("Player life requires predicted combat".into());
        }
        if journal_profile.is_some()
            && (lifecycle_profile.is_some()
                || quest_profile.is_some()
                || progression_profile.is_none()
                || dialogue_profile.is_none()
                || !prediction)
        {
            return Err(
                "Journal requires exclusive predicted quest mode, progression and dialogue".into(),
            );
        }
        if lifecycle_profile.is_some()
            && (quest_profile.is_some()
                || progression_profile.is_none()
                || dialogue_profile.is_none())
        {
            return Err(
                "Explicit quests require exclusive objective mode, progression and dialogue".into(),
            );
        }
        let renet = args.first().is_some_and(|arg| arg.starts_with("--renet-"));
        if (inventory_profile.is_some()
            || progression_profile.is_some()
            || dialogue_profile.is_some())
            && (!renet || !prediction)
        {
            return Err("Inventory requires predicted secure Renet".into());
        }
        if targeted && !renet {
            return Err("Targeting requires secure Renet".into());
        }
        if combat_catalog.is_some() && !targeted {
            return Err("Combat requires targeting".into());
        }
        if dodge_profile.is_some() && (!renet || !prediction) {
            return Err("Dodge requires predicted secure Renet".into());
        }
        let source_world = expected_world;
        if classic && (!renet || !prediction || dodge_profile.is_some()) {
            return Err(
                "Classic controls require exclusive predicted secure Renet movement".into(),
            );
        }
        let expected_world = if classic {
            theia_network::classic::profile_identity(source_world)
        } else {
            dodge_profile.as_ref().map_or(source_world, |p| {
                theia_network::dodging::profile_identity(source_world, p)
            })
        };
        let chat_source = expected_world;
        let expected_world = crate::chat::world_identity(expected_world, chat_area);
        let party_source = expected_world;
        let expected_world = crate::party::world_identity(expected_world, parties);
        let dodge_input = dodge_profile
            .as_ref()
            .map(|p| theia_network::dodge_input::Input::new(source_world, p.clone()));
        let dodge_mode =
            dodge_profile
                .as_ref()
                .map(|p| theia_network::renet_runtime::DodgeClient {
                    source_world,
                    profile: p.clone(),
                });
        let smoke = args
            .first()
            .is_some_and(|arg| matches!(arg.as_str(), "--network-smoke" | "--renet-smoke"));
        if (!smoke && args.len() != 3) || (smoke && args.len() != 5) {
            return Err("Use --connect <address> <public-cert.der>, --renet-connect <address> <ticket>, or the corresponding --network-smoke/--renet-smoke form with <output> <x|z>".into());
        }
        let address: SocketAddr = args[1].parse()?;
        if !address.ip().is_loopback() {
            return Err("Only loopback connections qualified in this prototype".into());
        }
        let ticket_path = std::path::PathBuf::from(&args[2]);
        let cert = if frontend.is_none() {
            std::fs::read(&ticket_path)?
        } else {
            Vec::new()
        };
        let smoke = if smoke {
            let house = args[4] == "house";
            let jump_demo = args[4].ends_with("-jump");
            let chunk_route = args[4] == "x-chunks";
            let map_inside = args[4] == "map-inside";
            let interior = matches!(
                args[4].as_str(),
                "inside" | "x-interior" | "map-inside" | "map-outside"
            );
            let route = args[4] == "inside";
            let full_map = args[4].ends_with("-map");
            let gaits = args[4].ends_with("-gaits")
                || matches!(args[4].as_str(), "x-interior" | "map-outside");
            let direction = match args[4].strip_suffix("-gaits").or_else(|| args[4].strip_suffix("-map")).or_else(|| args[4].strip_suffix("-jump")).unwrap_or(&args[4]) {
                "house" => [-1000, 0],
                "inside" => [0, -1000],
                "map-inside" => [0, -1000],
                "map-outside" => [0, 1000],
                "x-interior" => [1000, 0],
                "x"|"x-chunks" => [1000, 0],
                "z" => [0, -1000],
                _ => return Err("Smoke direction must be x, z, x-gaits, z-gaits, x-map, z-map, inside, x-interior or house".into()),
            };
            let output = PathBuf::from(&args[3]);
            std::fs::create_dir_all(&output)?;
            for name in ["network.json", "scene.png", "ready"] {
                let path = output.join(name);
                if path.exists() {
                    std::fs::remove_file(path)?;
                }
            }
            Some(Smoke {
                output,
                direction,
                gaits,
                gait_actors: if args[4] == "map-outside" { 1 } else { 2 },
                gait_stage: 0,
                jump_demo,
                chunk_route,
                jump_peak: 0.,
                remote_jump_peak: 0.,
                full_map,
                map_inside,
                map_goals: None,
                map_samples: Vec::new(),
                house,
                camera_blocked: false,
                camera_restored: false,
                interior,
                route,
                route_stage: 0,
                stage_started: None,
                entered: None,
                exited: None,
                wall: None,
                inside_camera: false,
                ready: None,
                ready_announced: false,
                start_gate: std::env::var_os("THEIA_SMOKE_START_GATE").map(PathBuf::from),
                capture_gate: std::env::var_os("THEIA_SMOKE_CAPTURE_GATE").map(PathBuf::from),
                finish_gate: std::env::var_os("THEIA_SMOKE_FINISH_GATE").map(PathBuf::from),
                first: None,
                max_players: 0,
                capture_requested: false,
            })
        } else {
            None
        };
        let (input, inputs) = watch::channel(Intent::default());
        let (chunk_ready, ready) = watch::channel(None);
        let (prediction_commands, command_queue) = tokio::sync::mpsc::channel(8);
        let (target_choice, target_choices) = watch::channel(None);
        let melee_enabled = melee_catalog.is_some();
        let (melee, melee_choices) = watch::channel(None);
        let (casts, cast_queue) = tokio::sync::mpsc::channel(8);
        let (events, combat_events) = tokio::sync::mpsc::channel(16);
        let (life_events, life_queue) = tokio::sync::mpsc::channel(
            theia_network::renet_runtime::player_life::PRESENTATION_CAPACITY,
        );
        let life_enabled = player_life_profile.is_some();
        let avatar_enabled = public_avatar_profile.is_some();
        let (avatar_life_events, avatar_life_queue) = tokio::sync::mpsc::channel(
            theia_network::renet_runtime::avatar_life::PRESENTATION_CAPACITY,
        );
        if public_attack_profile.is_some() && public_population_profile.is_some() {
            return Err("Choose one public creature timing mode".into());
        }
        let public_attacks_enabled = public_attack_profile.is_some();
        let public_population_enabled = public_population_profile.is_some();
        let (public_population_events, public_population_queue) = tokio::sync::mpsc::channel(
            theia_network::renet_runtime::creature_attacks::population::PRESENTATION_CAPACITY,
        );
        let (public_attack_events, public_attack_queue) = tokio::sync::mpsc::channel(
            theia_network::renet_runtime::creature_attacks::PRESENTATION_CAPACITY,
        );
        let combat_enabled = combat_catalog.is_some();
        let inventory_enabled = inventory_profile.is_some();
        let dialogue_enabled = dialogue_profile.is_some();
        let journal_enabled = journal_profile.is_some();
        let (journal_actions, journal_queue) = tokio::sync::mpsc::channel(4);
        let lifecycle_enabled = lifecycle_profile.is_some();
        let (quest_actions, quest_queue) = tokio::sync::mpsc::channel(4);
        let (dialogue_actions, dialogue_queue) = tokio::sync::mpsc::channel(4);
        let (items, item_queue) = tokio::sync::mpsc::channel(1);
        let (chat_actions, chat_queue) = tokio::sync::mpsc::channel(1);
        let (party_actions, party_queue) = tokio::sync::mpsc::channel(4);
        let (pickups, pickup_queue) = tokio::sync::mpsc::channel(1);
        let loot_enabled = inventory_profile
            .as_ref()
            .and_then(|p| p.rewards())
            .is_some_and(|p| {
                p.catalog()
                    .definitions()
                    .any(|d| d.scope() == theia_core::rewards::Scope::PerCreatureLife)
            });
        let (states, state) = watch::channel(State::default());
        let (stop, shutdown) = watch::channel(false);
        let runtime = tokio::runtime::Builder::new_current_thread()
            .enable_all()
            .build()?;
        let physical_presentation = physical_profile.clone();
        let white_presentation = white_profile.clone();
        let hosted_address = std::env::var_os("THEIA_HOSTED_GAME_ADDRESS")
            .map(|value| {
                value
                    .to_str()
                    .and_then(|value| value.parse().ok())
                    .filter(|address| {
                        frontend.is_some()
                            && theia_network::renet_runtime::is_hosted_endpoint(*address)
                    })
                    .ok_or("Hosted game endpoint requires a native front-end session")
            })
            .transpose()?;
        let worker = std::thread::Builder::new()
            .name("theia-network".into())
            .spawn(move || {
                let result = runtime.block_on(async {
                    let (address, cert) = if let Some(directory) = frontend {
                        crate::frontend::admission(&directory, &ticket_path, hosted_address, shutdown.clone()).await?
                    } else { (address, cert) };
                    if classic
                        || dodge_mode.is_some()
                        || inventory_profile.is_some()
                        || player_life_profile.is_some()
                        || dialogue_profile.is_some()
                        || status_catalog.is_some()
                        || progression_profile.is_some()
                    {
                        theia_network::renet_runtime::run_client_gameplay(
                            address,
                            &cert,
                            inputs,
                            states.clone(),
                            shutdown,
                            expected_world,
                            theia_network::renet_runtime::GameplayClient {
                                party: if parties { Some(theia_network::party_client::Client::new(party_source, party_queue)?) } else { None },
                                chat: chat_area.map(|area| theia_network::chat_client::Client::new(chat_source, area, chat_queue)).transpose()?,
                                avatar_life: public_avatar_profile.map(|profile| {
                                    theia_network::renet_runtime::avatar_life::Client {
                                        profile,
                                        events: avatar_life_events,
                                    }
                                }),
                                public_attacks: public_population_profile.map(|profile| theia_network::renet_runtime::creature_attacks::Mode::Population(theia_network::renet_runtime::creature_attacks::population::Client { profile, events:public_population_events })).or_else(|| public_attack_profile.map(|profile| {
                                    theia_network::renet_runtime::creature_attacks::Mode::Singleton(
                                        theia_network::renet_runtime::creature_attacks::Client {
                                            profile,
                                            events: public_attack_events,
                                        },
                                    )
                                })),
                                journal: journal_profile.map(|profile| {
                                    theia_network::renet_runtime::quest_journal::Client {
                                        profile,
                                        actions: journal_queue,
                                    }
                                }),
                                classic_source: classic.then_some(source_world),
                                dodge: dodge_mode,
                                player_life: player_life_profile.map(|profile| {
                                    theia_network::renet_runtime::player_life::Client {
                                        membership: membership_profile,
                                        profile,
                                        events: life_events,
                                    }
                                }),
                                lifecycle: lifecycle_profile.map(|profile| {
                                    theia_network::renet_runtime::quest_lifecycle::Client {
                                        profile,
                                        actions: quest_queue,
                                    }
                                }),
                                dialogue: dialogue_profile.map(|profile| {
                                    theia_network::renet_runtime::dialogue::Client {
                                        profile,
                                        actions: dialogue_queue,
                                    }
                                }),
                                progression: progression_profile,
                                quest: quest_profile,
                                ready,
                                commands: prediction.then_some(command_queue),
                                choices: targeted.then_some(target_choices),
                                combat: combat_catalog.map(|catalog| {
                                    theia_network::renet_runtime::CombatActions {
                                        melee: melee_catalog.map(|catalog| {
                                            theia_network::renet_runtime::MeleeActions {
                                                catalog,
                                                physical: physical_profile,
                                                white: white_profile,
                                                ability: ability_profile,
                                                choices: melee_choices,
                                            }
                                        }),
                                        catalog,
                                        casts: cast_queue,
                                        events,
                                    }
                                }),
                                statuses: status_catalog,
                                inventory: inventory_profile.map(|profile| {
                                    theia_network::renet_runtime::inventory::Client {
                                        pickups: loot_enabled.then_some(pickup_queue),
                                        profile,
                                        commands: item_queue,
                                    }
                                }),
                            },
                        )
                        .await
                    } else if let Some(catalog) = combat_catalog {
                        theia_network::renet_runtime::run_client_combat(
                            address,
                            &cert,
                            inputs,
                            states.clone(),
                            shutdown,
                            expected_world,
                            theia_network::renet_runtime::CombatClient {
                                targeting: theia_network::renet_runtime::TargetingClient {
                                    ready,
                                    commands: prediction.then_some(command_queue),
                                    choices: target_choices,
                                },
                                catalog,
                                casts: cast_queue,
                                events,
                            },
                        )
                        .await
                    } else if targeted {
                        theia_network::renet_runtime::run_client_targeted(
                            address,
                            &cert,
                            inputs,
                            states.clone(),
                            shutdown,
                            expected_world,
                            theia_network::renet_runtime::TargetingClient {
                                ready,
                                commands: prediction.then_some(command_queue),
                                choices: target_choices,
                            },
                        )
                        .await
                    } else if prediction {
                        theia_network::renet_runtime::run_client_predicted(
                            address,
                            &cert,
                            inputs,
                            states.clone(),
                            shutdown,
                            expected_world,
                            ready,
                            command_queue,
                        )
                        .await
                    } else if renet {
                        theia_network::renet_runtime::run_client_with_chunks(
                            address,
                            &cert,
                            inputs,
                            states.clone(),
                            shutdown,
                            expected_world,
                            ready,
                        )
                        .await
                    } else {
                        client::run_in_world(
                            address,
                            &cert,
                            inputs,
                            states.clone(),
                            shutdown,
                            expected_world,
                        )
                        .await
                    }
                });
                if let Err(error) = result {
                    states.send_modify(|state| {
                        state.error = Some(error.to_string());
                        state.snapshot = None;
                    });
                }
            })?;
        Ok(Self {
            chat_actions: chat_area.map(|_| chat_actions),
            party_actions: parties.then_some(party_actions),
            physical_profile: physical_presentation,
            white_profile: white_presentation,
            dodge_input,
            dodge_request: None,
            journal_actions: journal_enabled.then_some(journal_actions),
            quest_actions: lifecycle_enabled.then_some(quest_actions),
            dialogue: dialogue_enabled.then_some(dialogue_actions),
            items: inventory_enabled.then_some(items),
            pickups: loot_enabled.then_some(pickups),
            item_reservation: std::sync::atomic::AtomicU64::new(0),
            input,
            loading_blocked: false,
            chunk_ready,
            state,
            stop,
            worker: Some(worker),
            latest_tick: 0,
            tick_hz: TICK_HZ,
            smoke,
            started: Instant::now(),
            transport: if renet { "renet" } else { "quinn" },
            render_origin: None,
            local_global: None,
            local_track: None,
            prediction: prediction.then(|| {
                if classic {
                    theia_network::prediction_driver::Driver::with_classic_social(
                        source_world,
                        life_enabled,
                        chat_area,
                        parties,
                    )
                    .with_development_speed(
                        std::env::var_os(theia_network::development::ENV).is_some(),
                    )
                } else if let Some(profile) = dodge_profile {
                    theia_network::prediction_driver::Driver::with_dodge(
                        source_world,
                        profile,
                        life_enabled,
                    )
                } else if life_enabled {
                    theia_network::prediction_driver::Driver::with_player_life()
                } else {
                    theia_network::prediction_driver::Driver::default()
                }
            }),
            prediction_commands: prediction.then_some(prediction_commands),
            predicted_tick: 0,
            target_choice: targeted.then_some(target_choice),
            casts: combat_enabled.then_some(casts),
            melee: melee_enabled.then_some(melee),
            combat_events: combat_enabled.then_some(combat_events),
            life_events: life_enabled.then_some(life_queue),
            public_attack_events: public_attacks_enabled.then_some(public_attack_queue),
            public_population_events: public_population_enabled.then_some(public_population_queue),
            avatar_life_events: avatar_enabled.then_some(avatar_life_queue),
            avatar_pose_resets: 0,
        })
    }
    pub fn configure_map_access(
        &mut self,
        directory: &std::path::Path,
    ) -> Result<(), Box<dyn std::error::Error>> {
        if let Some(smoke) = &mut self.smoke
            && smoke.map_inside
        {
            let report: serde_json::Value =
                serde_json::from_slice(&std::fs::read(directory.join("access.json"))?)?;
            let goals: [[f32; 2]; 6] = serde_json::from_value(report["route"].clone())?;
            if goals
                .iter()
                .flatten()
                .any(|v| !v.is_finite() || v.abs() > 1023.)
            {
                return Err("Invalid map-access smoke goals".into());
            }
            smoke.map_goals = Some(goals);
        }
        Ok(())
    }
}
impl Drop for Network {
    fn drop(&mut self) {
        let _ = self.stop.send(true);
        if let Some(worker) = self.worker.take() {
            let _ = worker.join();
        }
    }
}

#[derive(Component)]
pub struct RemotePawn {
    life_key: Option<theia_core::player_life::LifeKey>,
    heading: Option<[f64; 2]>,
    id: u64,
    from: GlobalPosition,
    to: GlobalPosition,
    elapsed: f32,
    duration: f32,
}

impl RemotePawn {
    pub(crate) fn stationary(id: u64, position: GlobalPosition) -> Self {
        Self {
            life_key: None,
            heading: None,
            id,
            from: position,
            to: position,
            elapsed: 0.,
            duration: 1. / 30.,
        }
    }
    /// A new public life starts at its own authoritative pose, never at the
    /// previous life's interpolation endpoints. Ordinary samples keep blending.
    fn sync_life(
        &mut self,
        key: theia_core::player_life::LifeKey,
        position: GlobalPosition,
        facing: Option<theia_core::facing::Facing>,
    ) -> bool {
        if self.life_key == Some(key) {
            return false;
        }
        self.life_key = Some(key);
        self.from = position;
        self.to = position;
        self.elapsed = 0.;
        self.heading = facing.map(|f| [f.radians(); 2]);
        true
    }
    pub(crate) fn advance_presentation(&mut self, seconds: f32) {
        self.elapsed += seconds.clamp(0., 0.25);
    }
    fn heading_sample(&self) -> Option<f64> {
        self.heading.map(|[from, to]| {
            from + (to - from)
                * f64::from((self.elapsed / self.duration.max(1. / 120.)).clamp(0., 1.))
        })
    }
    fn retarget_heading(&mut self, heading: Option<theia_core::facing::Facing>) {
        self.heading = heading.map(|f| {
            let to = f.radians();
            let from = self.heading_sample().unwrap_or(to);
            let delta = (to - from + std::f64::consts::PI).rem_euclid(std::f64::consts::TAU)
                - std::f64::consts::PI;
            [from, from + delta]
        });
    }
    pub(crate) fn actor_id(&self) -> u64 {
        self.id
    }
    pub(crate) fn global_endpoints(&self) -> [GlobalPosition; 2] {
        [self.from, self.to]
    }

    pub(crate) fn global_sample(&self) -> GlobalPosition {
        let from = self.from.metres();
        let to = self.to.metres();
        let t = f64::from((self.elapsed / self.duration.max(1. / 120.)).clamp(0., 1.));
        GlobalPosition::new(std::array::from_fn(|i| from[i] + (to[i] - from[i]) * t)).unwrap()
    }
    fn global_in_frame(
        &self,
        frame: &crate::floating_origin::Frame,
        authority: Option<GlobalPosition>,
    ) -> Option<GlobalPosition> {
        let sample = self.global_sample();
        if frame.render.to_local(sample).is_some() {
            Some(sample)
        } else {
            // A teleport snapshot and its independent correction can arrive in
            // either order. Old interpolation must not project into a new frame.
            authority.filter(|p| frame.render.to_local(*p).is_some())
        }
    }
    pub(crate) fn retarget(&mut self, to: GlobalPosition, interval: f32) -> f32 {
        let a = self.to.metres();
        let b = to.metres();
        let distance = (b[0] - a[0]).hypot(b[2] - a[2]);
        let discontinuity = distance > 64. || (b[1] - a[1]).abs() > 32.;
        self.from = if discontinuity {
            to
        } else {
            self.global_sample()
        };
        self.to = to;
        self.elapsed = 0.;
        self.duration = interval.clamp(1. / 120., 0.25);
        if discontinuity {
            0.
        } else {
            distance as f32 / interval.max(1. / 120.)
        }
    }
    fn sample(&self, frame: &crate::floating_origin::Frame) -> Vec3 {
        frame
            .render
            .to_local(self.global_sample())
            .or_else(|| frame.render.to_local(self.to))
            .map(|p| Vec3::from_array(p.metres()))
            .unwrap_or(Vec3::new(0., -1000., 0.))
    }
}

#[allow(clippy::too_many_arguments)]
pub fn send_input(
    intent: Res<MoveIntent>,
    mut network: ResMut<Network>,
    terrain: Option<Res<crate::terrain_scene::Config>>,
    visuals: Query<&crate::reference_scene::Visual>,
    mut pursuit: Option<ResMut<crate::pursuit_qualification::Run>>,
    melee: Option<Res<crate::melee_qualification::Run>>,
    projectile: Option<Res<crate::projectile_qualification::Run>>,
    classic: Option<Res<crate::classic_controls::Controller>>,
) {
    let mut value = Intent {
        facing: classic.as_ref().map(|c| c.facing()),
        jump: intent.jump,
        axes: [
            (intent.direction.x.clamp(-1., 1.) * 1000.) as i16,
            (intent.direction.y.clamp(-1., 1.) * 1000.) as i16,
        ],
        sprint: intent.sprint,
        dodge: network.dodge_request,
    };
    let state = network
        .state
        .borrow()
        .local_view()
        .expect("Validated admitted frame");
    let player = state
        .snapshot
        .as_ref()
        .and_then(|s| s.players.iter().find(|p| Some(p.id) == state.id))
        .cloned();
    if let Some(smoke) = &mut network.smoke {
        value = Intent::default();
        if let Some(ready) = smoke.ready {
            let elapsed = ready.elapsed().as_secs_f32();
            value.jump = smoke.jump_demo && (0.3..1.5).contains(&elapsed);
            if smoke.map_inside {
                if let Some(player) = player {
                    value = smoke.map_intent(player);
                }
            } else if smoke.route {
                if let Some(player) = player {
                    value = smoke.interior_intent(player);
                }
            } else if smoke.full_map {
                if elapsed < 7. {
                    value.axes = smoke.direction;
                    value.sprint = elapsed >= 1.6;
                }
            } else if smoke.house {
                value.axes = if elapsed < 1.6 {
                    [-1000, 0]
                } else if elapsed < 3.8 {
                    [0, -1000]
                } else {
                    [0, 0]
                };
            } else if !smoke.gaits {
                // Stop this short diagnostic at an observed 4 m displacement.
                // A wall-clock window varies with render cadence and transport
                // delivery, and can put the other pawn outside the screenshot.
                let initial = smoke
                    .first
                    .as_ref()
                    .and_then(|s| s.players.iter().find(|p| Some(p.id) == state.id));
                if let (Some(initial), Some(player)) = (initial, player.as_ref())
                    && Vec2::from_array(initial.xz).distance(Vec2::from_array(player.xz))
                        < if smoke.chunk_route { 6. } else { 4. }
                {
                    value.axes = smoke.direction;
                }
            } else if let (Some(first), Some(player)) = (
                smoke
                    .first
                    .as_ref()
                    .and_then(|s| s.players.iter().find(|p| Some(p.id) == state.id)),
                player.as_ref(),
            ) {
                // Exercise walk/run/stand using observed authority displacement.
                // Keep both moving phases forward: a late sampled stop may
                // overshoot, but cannot undo already demonstrated travel.
                let direction =
                    Vec2::new(f32::from(smoke.direction[0]), f32::from(smoke.direction[1])) / 1000.;
                let forward =
                    (Vec2::from_array(player.xz) - Vec2::from_array(first.xz)).dot(direction);
                // Participating skeletons must sample the phase before leaving
                // it; a heavy render frame can otherwise skip a short run.
                let sampled = |gait: usize| {
                    let mut actors = 0;
                    let mut changed = 0;
                    for visual in visuals
                        .iter()
                        .filter(|v| v.kind == 0 && !v.players.is_empty())
                    {
                        actors += 1;
                        changed += usize::from(visual.pose_changes[gait] > 0);
                    }
                    actors == 0 || changed >= smoke.gait_actors
                };
                match smoke.gait_stage {
                    0 if forward >= 4. && sampled(1) => smoke.gait_stage = 1,
                    1 if forward >= 7. && sampled(2) => smoke.gait_stage = 2,
                    _ => {}
                }
                if smoke.gait_stage < 2 {
                    value.sprint = smoke.gait_stage == 1;
                    value.axes = smoke.direction;
                }
            }
        }
        if smoke.jump_demo && terrain.is_some() {
            value.axes = [0, 0];
        }
    }
    if let Some(run) = pursuit.as_mut() {
        value = run.intent(&state);
    }
    if let Some(run) = melee {
        value = run.intent();
    }
    if let Some(run) = projectile {
        value = run.intent();
    }
    if network.loading_blocked {
        value = Intent {
            facing: state
                .correction
                .and_then(|c| c.state.pose.facing)
                .or(value.facing),
            ..default()
        };
    }
    network.input.send_replace(value);
}

impl Smoke {
    fn map_intent(&mut self, player: theia_network::wire::Player) -> Intent {
        let mut intent = Intent::default();
        let goals = self.map_goals.expect("Map access goals configured");
        let goal = goals[self.route_stage.min(5)];
        let delta = (Vec2::from_array(goal) - Vec2::from_array(player.xz)) / 0.5;
        if self.route_stage >= 6 {
            // Keep the final diagnostic waypoint settled through ordinary input.
            // A stop sent after the first arrival can leave a previous intent
            // in flight, especially while the imported scene is rendering.
            if delta.length() < 0.06 {
                return intent;
            }
        } else if self.route_stage == 2 {
            if self
                .stage_started
                .get_or_insert_with(Instant::now)
                .elapsed()
                .as_secs_f32()
                > 2.5
            {
                self.map_samples.push(player);
                self.route_stage += 1;
                return intent;
            }
        } else if delta.length() < 0.24 {
            self.map_samples.push(player);
            self.route_stage += 1;
            self.stage_started = None;
            return intent;
        }
        let direction = if self.route_stage == 2 {
            // Press into the wall while correcting sideways error against the
            // approach line. A distant point beyond the wall dilutes that
            // correction and makes contact samples depend on arrival timing.
            let inside = Vec2::from_array(goals[1]);
            let normal = (Vec2::from_array(goals[2]) - inside).normalize_or_zero();
            let tangent = Vec2::new(-normal.y, normal.x);
            let sideways = (inside - Vec2::from_array(player.xz)).dot(tangent);
            (normal + tangent * (sideways / 0.5).clamp(-1., 1.)).clamp_length_max(1.)
        } else {
            delta.clamp_length_max(1.)
        };
        intent.axes = [(direction.x * 1000.) as i16, (direction.y * 1000.) as i16];
        intent
    }
    fn interior_intent(&mut self, player: theia_network::wire::Player) -> Intent {
        let mut value = Intent::default();
        if self.route_stage >= 7 {
            return value;
        }
        if self.route_stage == 3 {
            let started = self.stage_started.get_or_insert_with(Instant::now);
            if started.elapsed().as_secs_f32() < 1.8 {
                value.axes = [1000, 0];
            } else {
                self.wall = Some(player);
                self.route_stage = 4;
            }
            return value;
        }
        let goal = match self.route_stage {
            0 => [0., 3.],
            1 | 5 => [-8.913, 3.],
            2 | 4 | 6 => [-8.913, -7.],
            _ => unreachable!(),
        };
        let delta = Vec2::new(goal[0] - player.xz[0], goal[1] - player.xz[1]);
        if delta.length() < 0.12 {
            if self.route_stage == 2 {
                self.entered = Some(player.clone());
                self.stage_started = Some(Instant::now());
            }
            if self.route_stage == 5 {
                self.exited = Some(player);
            }
            self.route_stage += 1;
        } else {
            // Intent only; the server still decides every position and height.
            // Ease into diagnostic waypoints so a final queued 30 Hz input
            // cannot overshoot a goal after the client has requested a stop.
            let direction = (delta / 0.5).clamp_length_max(1.);
            value.axes = [(direction.x * 1000.) as i16, (direction.y * 1000.) as i16];
        }
        value
    }
}

#[derive(bevy::ecs::system::SystemParam)]
pub struct SceneState<'w> {
    classic: Option<Res<'w, crate::classic_controls::Controller>>,
    fantasy_skin: Option<Res<'w, crate::fantasy_ui::Skin>>,
    camera_mode: Option<Res<'w, crate::camera::mode::Mode>>,
    inventory: Option<Res<'w, crate::inventory::Ui>>,
    loot: Option<Res<'w, crate::loot::Ui>>,
    dialogue: Option<Res<'w, crate::dialogue::Ui>>,
    graybox: Option<Res<'w, crate::graybox::Graybox>>,
    frame: Res<'w, crate::floating_origin::Frame>,
    pipelines: Res<'w, crate::capture_ready::CaptureReady>,
    time: Res<'w, Time>,
    real_time: Res<'w, Time<Real>>,
    references: Option<Res<'w, crate::reference_scene::Config>>,
    ready: Option<Res<'w, crate::reference_scene::Ready>>,
    terrain: Option<Res<'w, crate::terrain_scene::Config>>,
    terrain_ready: Option<Res<'w, crate::terrain_scene::Ready>>,
    chunks: Option<Res<'w, crate::chunk_world::Config>>,
    chunks_ready: Option<Res<'w, crate::chunk_world::Ready>>,
}

pub fn present(
    mut commands: Commands,
    mut network: ResMut<Network>,
    assets: Res<PawnAssets>,
    mut local: Query<(&mut Transform, &mut Visibility, &mut Motion), With<LocalPawn>>,
    mut remotes: Query<(Entity, &mut RemotePawn, &mut Transform, &mut Motion), Without<LocalPawn>>,
    mut hud: Query<&mut Text, With<NetworkHud>>,
    scene: SceneState,
) {
    let SceneState {
        classic,
        fantasy_skin,
        camera_mode,
        inventory,
        loot,
        dialogue,
        graybox,
        frame,
        pipelines,
        time,
        real_time,
        references,
        ready,
        terrain,
        terrain_ready,
        chunks,
        chunks_ready,
    } = scene;
    let raw = network.state();
    let state = raw.local_view().expect("Validated admitted frame");
    if network.render_origin != Some(frame.render.origin().metres()) {
        if let Some(global) = network.local_global
            && let Ok((mut transform, _, _)) = local.single_mut()
            && let Some(p) = frame.render.to_local(global)
        {
            transform.translation = Vec3::from_array(p.metres());
        }
        for (_, remote, mut transform, _) in &mut remotes {
            transform.translation = remote.sample(&frame);
        }
        network.render_origin = Some(frame.render.origin().metres());
    }
    if let Some(error) = &state.error {
        if let Ok(mut text) = hud.single_mut() {
            let value =
                format!("Disconnected: {error}\nClose this window and relaunch to reconnect.");
            if text.0 != value {
                **text = value;
            }
        }
        for (entity, _, _, _) in &remotes {
            commands.entity(entity).despawn();
        }
        if let Ok((_, mut visibility, _)) = local.single_mut() {
            *visibility = Visibility::Hidden;
        }
        if let Some(smoke) = &network.smoke {
            if smoke.capture_requested && smoke.output.join("network.json").exists() {
                // The independently scheduled peer may finish its verified run first.
                return;
            } else {
                panic!("Network smoke failed: {error}");
            }
        }
        return;
    }
    if let Some(snapshot) = &state.snapshot {
        let id = state.id.expect("Snapshot requires welcome");
        if let Ok(mut text) = hud.single_mut() {
            let value = if (terrain.is_some() && terrain_ready.is_none())
                || (chunks.is_some() && chunks_ready.is_none())
                || (references.is_some() && ready.is_none())
            {
                if fantasy_skin.is_some() {
                    "Loading world and characters...".into()
                } else {
                    format!("THEIA\nPlayer {id} | connected\nLoading world and characters...")
                }
            } else if fantasy_skin.is_some() {
                String::new()
            } else {
                let controls = if let Some(classic) = classic.as_ref() {
                    classic.hint()
                } else if let Some(mode) = camera_mode.as_ref() {
                    let panel = loot
                        .as_ref()
                        .is_some_and(|ui| ui.open || ui.closed_this_frame)
                        || inventory.as_ref().is_some_and(|ui| ui.open)
                        || dialogue
                            .as_ref()
                            .is_some_and(|ui| ui.open || ui.pending || ui.close_when_open);
                    let mouse = if mode.active {
                        "Mouse: look | LMB: basic | RMB: select | Wheel: zoom"
                    } else {
                        "LMB: look | RMB: steer | Wheel: zoom | Home: reset"
                    };
                    let dodge = if network.dodge_input.is_some() {
                        raw.correction.map_or_else(String::new, |c| {
                            c.state.pose.dodge.map_or_else(String::new, |d| {
                                if d.policy.active.is_some() {
                                    " | V: dodging".into()
                                } else if c.state.input.tick >= d.policy.ready_at {
                                    " | V: dodge ready".into()
                                } else {
                                    format!(
                                        " | V: {:.1}s",
                                        d.policy.ready_at.saturating_sub(c.state.input.tick) as f64
                                            / f64::from(c.state.rate.hz())
                                    )
                                }
                            })
                        })
                    } else {
                        String::new()
                    };
                    format!(
                        "WASD: move | Shift: run | Space: jump{dodge}\n{mouse}\n{}",
                        mode.hint(panel)
                    )
                } else {
                    "WASD / arrows: move | Shift: run | Space: jump | Esc: quit\nHold RMB: orbit | Wheel: zoom | Home: camera reset".into()
                };
                format!(
                    "THEIA | server authority\nPlayer {id} | {} connected | tick {}\n{controls}",
                    snapshot.players.len(),
                    snapshot.tick
                )
            };
            if text.0 != value {
                **text = value;
            }
        }
        if snapshot.tick > network.latest_tick {
            network.tick_hz = snapshot.tick_hz;
            let interval = (snapshot.tick - network.latest_tick) as f32 / snapshot.tick_hz as f32;
            network.latest_tick = snapshot.tick;
            if let Some(smoke) = &mut network.smoke {
                smoke.max_players = smoke.max_players.max(snapshot.players.len());
                if snapshot.players.len() >= 2
                    && smoke.ready.is_none()
                    && pipelines.ready()
                    && (references.is_none() || ready.is_some())
                    && (terrain.is_none() || terrain_ready.is_some())
                    && (chunks.is_none() || chunks_ready.is_some())
                {
                    if !smoke.ready_announced {
                        std::fs::write(smoke.output.join("ready"), b"ready\n")
                            .expect("Smoke readiness marker");
                        smoke.ready_announced = true;
                    }
                    if smoke.start_gate.as_ref().is_none_or(|p| p.is_file()) {
                        smoke.ready = Some(Instant::now());
                        smoke.first = Some(snapshot.clone());
                    }
                }
            }
            for (player, source) in snapshot
                .players
                .iter()
                .zip(&raw.snapshot.as_ref().unwrap().players)
            {
                let global = raw
                    .snapshot
                    .as_ref()
                    .unwrap()
                    .global_position(source)
                    .unwrap();
                let position = frame
                    .render
                    .to_local(global)
                    .map(|p| Vec3::from_array(p.metres()))
                    .unwrap_or(Vec3::new(0., -1000., 0.));
                if player.id == id {
                    if network.prediction.is_some() {
                        if let Ok((_, mut visibility, _)) = local.single_mut() {
                            *visibility = Visibility::Inherited;
                        }
                        continue;
                    }
                    let speed = if let Some(track) = &mut network.local_track {
                        track.retarget(global, interval)
                    } else {
                        network.local_track = Some(RemotePawn {
                            life_key: None,
                            heading: None,
                            id,
                            from: global,
                            to: global,
                            elapsed: 0.,
                            duration: interval,
                        });
                        0.
                    };
                    if let Ok((_, mut visibility, mut motion)) = local.single_mut() {
                        motion.0 = speed;
                        *visibility = Visibility::Inherited;
                    }
                } else if let Some((_, mut remote, _, mut motion)) = remotes
                    .iter_mut()
                    .find(|(_, remote, _, _)| remote.id == player.id)
                {
                    remote.retarget_heading(player.facing);
                    motion.0 = remote.retarget(global, interval);
                } else {
                    commands.spawn((
                        RemotePawn {
                            life_key: None,
                            heading: player.facing.map(|f| [f.radians(); 2]),
                            id: player.id,
                            from: global,
                            to: global,
                            elapsed: 0.,
                            duration: interval,
                        },
                        Mesh3d(assets.mesh.clone()),
                        MeshMaterial3d(assets.remote.clone()),
                        Transform::from_translation(position),
                        Motion::default(),
                    ));
                }
            }
            for (entity, remote, _, _) in &remotes {
                if !snapshot.players.iter().any(|p| p.id == remote.id) {
                    commands.entity(entity).despawn();
                }
            }
        }
    }
    let current_intent = *network.input.borrow();
    let driven = network.prediction.as_mut().and_then(|driver| {
        match driver.tick(
            &raw,
            current_intent,
            graybox.as_ref().and_then(|gray| gray.patch.as_deref()),
            // Sample at Bevy's frame timestamp, not at a variable point in the
            // Update schedule after asset/network work has consumed CPU time.
            real_time.last_update().unwrap_or_else(Instant::now),
        ) {
            Ok(value) => value,
            Err(error) => {
                warn!("Prediction paused: {error}");
                None
            }
        }
    });
    let mut clock_sampled = false;
    if let Some(driven) = driven {
        if let Some(packet) = driven.packet
            && network
                .prediction_commands
                .as_ref()
                .unwrap()
                .try_send(packet)
                .is_err()
        {
            network.prediction.as_mut().unwrap().stats.queue_drops += 1;
        }
        let mut p = driven.pose.feet.metres();
        p[1] += f64::from(theia_network::world::PAWN_Y);
        let global = GlobalPosition::new(p).unwrap();
        if let Some((feet, fraction)) = driven.presentation {
            // Use the same continuous clock as fixed prediction, including
            // frames that cross zero or multiple simulation ticks. Restarting
            // a one-tick tween each render frame produces a speed sawtooth.
            let [from, to] = feet.map(|p| {
                let mut p = p.metres();
                p[1] += f64::from(theia_network::world::PAWN_Y);
                GlobalPosition::new(p).unwrap()
            });
            let interval = 1. / network.tick_hz as f32;
            network.local_track = Some(RemotePawn {
                life_key: None,
                heading: None,
                id: state.id.unwrap_or(0),
                from,
                to,
                elapsed: fraction as f32 * interval,
                duration: interval,
            });
            network.predicted_tick = driven.tick;
            clock_sampled = true;
            if let Ok((_, _, mut motion)) = local.single_mut() {
                let a = from.metres();
                let b = to.metres();
                motion.0 = ((b[0] - a[0]).hypot(b[2] - a[2]) / f64::from(interval)) as f32;
            }
        } else if network.predicted_tick != driven.tick
            || driven.reset
            || network.local_track.is_none()
        {
            network.predicted_tick = driven.tick;
            let interval = 1. / network.tick_hz as f32;
            let speed = if let Some(track) = &mut network.local_track {
                track.retarget(global, interval)
            } else {
                network.local_track = Some(RemotePawn {
                    life_key: None,
                    heading: None,
                    id: state.id.unwrap_or(0),
                    from: global,
                    to: global,
                    elapsed: 0.,
                    duration: interval,
                });
                0.
            };
            if let Ok((_, _, mut motion)) = local.single_mut() {
                motion.0 = speed;
            }
        }
    }
    if let Some(track) = &mut network.local_track {
        if !clock_sampled {
            track.elapsed += time.delta_secs();
        }
        if let Some(global) = track.global_in_frame(&frame, state.authority_focus()) {
            if let Ok((mut transform, _, _)) = local.single_mut() {
                if let Some(classic) = classic.as_ref() {
                    transform.translation = frame.project(global);
                    transform.rotation = Quat::from_rotation_y(classic.yaw());
                } else {
                    face_and_move(&mut transform, frame.project(global));
                }
            }
            network.local_global = Some(global);
        }
    }
    for (_, mut remote, mut transform, mut motion) in &mut remotes {
        if let (Some(roster), Some(snapshot)) = (
            raw.public_avatar_life.as_ref().and_then(|s| s.current()),
            raw.snapshot.as_ref(),
        ) && snapshot.tick >= roster.tick
            && snapshot.epoch == roster.epoch.value()
            && let Some(life) = roster
                .actors
                .iter()
                .find(|a| a.key.actor.entity.value() == remote.id)
            && let Some(player) = snapshot.players.iter().find(|p| p.id == remote.id)
            && let Some(position) = snapshot.global_position(player)
            && remote.sync_life(life.key, position, player.facing)
        {
            motion.0 = 0.;
            network.avatar_pose_resets += 1;
        }
        remote.elapsed += time.delta_secs();
        let position = remote.sample(&frame);
        if let Some(yaw) = remote.heading_sample() {
            transform.translation = position;
            transform.rotation = Quat::from_rotation_y(yaw as f32);
        } else {
            face_and_move(&mut transform, position);
        }
    }
    assert!(
        network.smoke.is_none() || network.started.elapsed().as_secs() < 180,
        "Network smoke timed out"
    );
}
fn face_and_move(transform: &mut Transform, position: Vec3) {
    let direction = position - transform.translation;
    if direction.xz().length_squared() > 0.000001 {
        transform.rotation = Quat::from_rotation_y((-direction.x).atan2(-direction.z));
    }
    transform.translation = position;
}

#[derive(bevy::ecs::system::SystemParam)]
pub struct ReferenceArt<'w, 's> {
    physics: Res<'w, crate::physics::Backend>,
    frame: Res<'w, crate::floating_origin::Frame>,
    config: Option<Res<'w, crate::reference_scene::Config>>,
    visuals: Query<'w, 's, &'static crate::reference_scene::Visual>,
    houses: Query<'w, 's, Entity, With<crate::reference_scene::House>>,
    pipelines: Res<'w, crate::capture_ready::CaptureReady>,
    terrain: Option<Res<'w, crate::terrain_scene::Config>>,
    particles: Option<Res<'w, crate::particle_world::Metrics>>,
    chunks: Option<Res<'w, crate::chunk_world::Config>>,
    chunk_roots: Query<'w, 's, &'static crate::chunk_world::Root>,
    chunk_stream: Option<Res<'w, crate::chunk_world::Stream>>,
    shared_images: crate::shared_images::Bindings<'w, 's>,
    material_profiles: crate::runtime_materials::Evidence<'w, 's>,
    camera: Query<'w, 's, &'static Transform, crate::frontend::WorldCamera>,
    camera_projection: Query<
        'w,
        's,
        (&'static Projection, &'static GlobalTransform),
        crate::frontend::WorldCamera,
    >,
    scenery_stats: Res<'w, crate::camera::SceneryCameraStats>,
}

pub fn capture(
    mut commands: Commands,
    mut network: ResMut<Network>,
    local: Query<(&Transform, &Visibility), With<LocalPawn>>,
    remotes: Query<(&RemotePawn, &Transform)>,
    adapter: Res<bevy::render::renderer::RenderAdapterInfo>,
    mut exit: MessageWriter<bevy::app::AppExit>,
    art: ReferenceArt,
) {
    use bevy::render::view::window::screenshot::{Screenshot, ScreenshotCaptured};
    let raw = network.state.borrow().clone();
    let state = raw.local_view().expect("Validated admitted frame");
    let transport = network.transport;
    let raw_snapshot = raw.snapshot;
    let Some(smoke) = &mut network.smoke else {
        return;
    };
    if smoke.jump_demo
        && let Some(initial) = &smoke.first
    {
        if let Ok((pose, _)) = local.single()
            && let Some(base) = initial.players.iter().find(|p| Some(p.id) == state.id)
        {
            smoke.jump_peak = smoke
                .jump_peak
                .max(art.frame.content_point(pose.translation).y - base.y);
        }
        for (actor, pose) in &remotes {
            if let Some(base) = initial.players.iter().find(|p| p.id == actor.id) {
                smoke.remote_jump_peak = smoke
                    .remote_jump_peak
                    .max(art.frame.content_point(pose.translation).y - base.y);
            }
        }
    }
    if smoke.house
        && let Some(ready) = smoke.ready
    {
        let elapsed = ready.elapsed().as_secs_f32();
        if let (Ok((local, visibility)), Ok(camera)) = (local.single(), art.camera.single()) {
            let distance = camera.translation.distance(local.translation);
            if (2.85..3.15).contains(&elapsed) && distance < 1. && *visibility == Visibility::Hidden
            {
                smoke.camera_blocked = true;
            }
            if elapsed > 3.4 && distance > 2. && *visibility == Visibility::Inherited {
                smoke.camera_restored = true;
            }
        }
    }
    if smoke.capture_requested {
        // Keep this peer alive while the other client completes its own capture.
        if smoke.finish_gate.as_ref().map_or_else(
            || {
                smoke.ready.is_some_and(|t| {
                    t.elapsed().as_secs_f32()
                        > if smoke.interior {
                            30.
                        } else if smoke.full_map {
                            20.
                        } else {
                            9.
                        }
                })
            },
            |p| p.is_file(),
        ) && smoke.output.join("network.json").exists()
        {
            exit.write(bevy::app::AppExit::Success);
        }
        return;
    }
    if smoke.route
        && smoke.route_stage >= 3
        && let (Ok((local, _)), Ok(camera)) = (local.single(), art.camera.single())
    {
        let distance = camera.translation.distance(local.translation);
        if art.frame.content_point(local.translation).z < -5.
            && camera.translation.y < local.translation.y + 2.
            && distance > 1.
            && distance < 10.
        {
            smoke.inside_camera = true;
        }
    }
    if !smoke.ready.is_some_and(|t| {
        t.elapsed().as_secs_f32()
            > if smoke.interior {
                25.
            } else if smoke.full_map {
                13.
            } else {
                4.
            }
    }) {
        return;
    }
    if !art.pipelines.ready() {
        return;
    }
    if smoke.gaits && smoke.gait_stage < 2 {
        return;
    }
    if smoke.chunk_route
        && (art
            .chunk_stream
            .as_ref()
            .is_none_or(|s| !s.diagnostic_ready())
            || art
                .chunks
                .as_ref()
                .is_none_or(|c| !state.chunk_permission_confirmed(&c.active.loaded())))
    {
        return;
    }
    let reference_visuals = if let Some(config) = &art.config {
        let humans = art
            .visuals
            .iter()
            .filter(|v| v.kind == 0 && !v.players.is_empty())
            .count();
        let wolves = art
            .visuals
            .iter()
            .filter(|v| v.kind == 1 && !v.players.is_empty())
            .count();
        let environment_count = usize::from(!config.players_only);
        if humans != 2
            || wolves != environment_count
            || art.houses.iter().count() != environment_count
        {
            return;
        }
        Some(
            serde_json::json!({"humans":humans,"wolves":wolves,"houses":art.houses.iter().count()}),
        )
    } else {
        None
    };
    let snapshot = state.snapshot.as_ref().expect("Connected snapshot");
    assert_eq!(
        snapshot.players.len(),
        2,
        "Both clients must remain connected"
    );
    assert_eq!(remotes.iter().count(), 1, "One rendered remote required");
    let id = state.id.unwrap();
    let first = smoke.first.as_ref().unwrap();
    let initial = first.players.iter().find(|p| p.id == id).unwrap().xz;
    let final_position = snapshot.players.iter().find(|p| p.id == id).unwrap().xz;
    let axis = usize::from(smoke.direction[1] != 0);
    if smoke.jump_demo && art.terrain.is_some() {
        assert!(
            smoke.jump_peak > 1. && smoke.remote_jump_peak > 1.,
            "Stationary map jump must be observed in both actual render poses"
        );
        assert!(
            Vec2::from_array(final_position).distance(Vec2::from_array(initial)) < 0.01,
            "Stationary jump diagnostic must not walk"
        );
    } else {
        assert!(
            (final_position[axis] - initial[axis]).abs() > 3.,
            "Server movement must be observed: initial={initial:?}, final={final_position:?}"
        );
    }
    if let Some(gate) = &smoke.capture_gate {
        let marker = smoke.output.join("capture-ready");
        if !marker.is_file() {
            std::fs::write(marker, b"ready\n").expect("Smoke capture readiness marker");
        }
        if !gate.is_file() {
            return;
        }
    }
    let report = serde_json::json!({"schema":1,"completed":true,"offline":false,"id":id,
        "initial":first,"final":snapshot,"max_players":smoke.max_players,
        "local_render_position":local.single().unwrap().0.translation.to_array(),
        "local_visible":*local.single().unwrap().1 != Visibility::Hidden,
        "gait_diagnostic":smoke.gaits.then_some(serde_json::json!({"stage":smoke.gait_stage,"walk_goal_metres":4.,"run_goal_metres":7.,"pose_gated":true,"actors":smoke.gait_actors})),
        "remote_render_positions":remotes.iter().map(|(r,t)|serde_json::json!({"id":r.id,"position":t.translation.to_array()})).collect::<Vec<_>>(),
        "gpu":{"name":adapter.name,"backend":format!("{:?}",adapter.backend)},
        "reference_visuals":reference_visuals,
        "interior": smoke.route.then_some(serde_json::json!({"stage":smoke.route_stage,"entered":smoke.entered,"exited":smoke.exited,"wall":smoke.wall,"camera_inside":smoke.inside_camera})),
        "static_collision": smoke.house.then_some(serde_json::json!({"camera_blocked":smoke.camera_blocked,"camera_restored":smoke.camera_restored})),
        "human_animation":art.visuals.iter().filter(|v|v.kind==0).map(|v|serde_json::json!({"owner":format!("{:?}",v.owner),"pose_changes":v.pose_changes})).collect::<Vec<_>>(),
        "map_access":smoke.map_inside.then_some(serde_json::json!({"stage":smoke.route_stage,"samples":smoke.map_samples})),
        "scenery_camera":{"checks":art.scenery_stats.checks,"retractions":art.scenery_stats.retractions,"distance":art.camera.single().unwrap().translation.distance(local.single().unwrap().0.translation)},
        "terrain_world":art.terrain.as_ref().map(|t|t.terrain.identity),
        "clip_from_world":art.camera_projection.single().ok().map(|(p,t)|(p.get_clip_from_view()*t.to_matrix().inverse()).to_cols_array()),
        "chunk_world":art.chunks.as_ref().map(|c|serde_json::json!({"identity":c.data.identity(),"loaded":c.active.loaded().iter().map(|id|[id.x,id.z]).collect::<Vec<_>>(),"roots":art.chunk_roots.iter().map(|r|[r.0.x,r.0.z]).collect::<Vec<_>>(),"report":state.chunk_report,"ack":state.chunk_ack,"offer":state.chunk_offer,"generation":c.active.generation(),"stream":art.chunk_stream.as_ref().map(|s|s.report()),"authority_confirmed":state.chunk_permission_confirmed(&c.active.loaded()),"shared_images":art.shared_images.report(),"material_profiles":art.material_profiles.report()})),
        "jump":smoke.jump_demo.then_some(serde_json::json!({"local_peak":smoke.jump_peak,"remote_peak":smoke.remote_jump_peak})),
        "world_particles":art.particles.as_deref(),
        "content_package":art.terrain.as_ref().and_then(|t|t.terrain.package.as_ref()).map(|p|serde_json::json!({"content_id":p.content_id().as_str(),"revision":p.revision()})),
        "pipelines":{"pending":art.pipelines.pending,"failed":art.pipelines.failed,"compiled":art.pipelines.compiled,"clear_frames":art.pipelines.clear_frames},
        "physics_backend":{"engine":"avian","revision":theia_network::physics::AVIAN_REVISION,
            "static_colliders":art.physics.static_colliders,
            "frame_revision":art.physics.frame_revision,"probes":art.physics.probes,"max_ground_error":art.physics.max_ground_error,"generation":art.physics.generation,"probed_generation":art.physics.probed_generation,"residency_probes":art.physics.residency_probes},
        "transport":transport,
        "transport_metrics":state.transport,
        "coordinates":{
            "epoch":state.welcome.as_ref().unwrap().epoch,
            "content_origin":state.welcome.as_ref().unwrap().origin,
            "query_origin":art.frame.content.origin().metres(),
            "render_origin":art.frame.render.origin().metres(),"render_rebases":art.frame.revision,
            "wire_origin":raw_snapshot.as_ref().unwrap().origin,
            "wire_rebases":state.wire_rebases,
            "global_players":raw_snapshot.as_ref().unwrap().players.iter().map(|p| {
                serde_json::json!({"id":p.id,"position":raw_snapshot.as_ref().unwrap().global_position(p).unwrap().metres()})
            }).collect::<Vec<_>>()
        },
        "scope":"actual encrypted authority and two Bevy clients; Avian world queries; no prediction, NPC gameplay, combat or MMO capacity claim"});
    let output = smoke.output.clone();
    smoke.capture_requested = true;
    commands
        .spawn(Screenshot::primary_window())
        .observe(move |event: On<ScreenshotCaptured>| {
            event
                .image
                .clone()
                .try_into_dynamic()
                .unwrap()
                .save(output.join("scene.png"))
                .unwrap();
            std::fs::write(
                output.join("network.json"),
                serde_json::to_vec_pretty(&report).unwrap(),
            )
            .unwrap();
        });
}

#[cfg(test)]
mod rebase_tests {
    use super::*;
    #[test]
    fn remote_fresh_life_resets_pose_without_resetting_ordinary_movement_samples() {
        use std::num::NonZeroU64;
        use theia_core::{
            identity::{EntityId, EntityKey, WorldEpoch},
            player_life::LifeKey,
        };
        let key = LifeKey {
            actor: EntityKey {
                epoch: WorldEpoch::new(1).unwrap(),
                entity: EntityId::new(1).unwrap(),
            },
            generation: NonZeroU64::MIN,
        };
        let old = GlobalPosition::new([8000., 2., 8000.]).unwrap();
        let moving = GlobalPosition::new([8004., 2., 8000.]).unwrap();
        let fresh = GlobalPosition::new([8001., 2., 8001.]).unwrap();
        let mut remote = RemotePawn::stationary(1, old);
        assert!(remote.sync_life(key, old, None));
        remote.retarget(moving, 0.1);
        remote.advance_presentation(0.05);
        let blended = remote.global_sample();
        assert!(!remote.sync_life(key, moving, None));
        assert_eq!(remote.global_sample(), blended);
        assert!(remote.sync_life(
            LifeKey {
                generation: NonZeroU64::new(2).unwrap(),
                ..key
            },
            fresh,
            None
        ));
        assert_eq!(remote.global_endpoints(), [fresh; 2]);
        assert_eq!(remote.global_sample(), fresh);
    }
    #[test]
    fn interpolation_preserves_global_path_and_camera_delta_across_rebases() {
        use crate::floating_origin::Frame;
        use theia_core::coordinates::LocalPosition;
        let mut frame = Frame::default();
        frame.span = 2.;
        frame.admit(&theia_network::wire::Welcome {
            terrain_stream: false,
            id: 1,
            epoch: 1,
            world: [0; 32],
            origin: [1e9 + 0.01, 1e9 + 0.02, -1e9 - 0.03],
        });
        let from = frame
            .content
            .to_global(LocalPosition::new([3., 0.9, -4.]).unwrap())
            .unwrap();
        let to = frame
            .content
            .to_global(LocalPosition::new([3.5, 0.9, -4.25]).unwrap())
            .unwrap();
        let remote = RemotePawn {
            life_key: None,
            heading: None,
            id: 2,
            from,
            to,
            elapsed: 1. / 60.,
            duration: 1. / 30.,
        };
        let before = remote.sample(&frame);
        let global_before = frame
            .render
            .to_global(LocalPosition::new(before.to_array()).unwrap())
            .unwrap();
        frame.focus(to);
        assert!(frame.revision > 0);
        let after = remote.sample(&frame);
        let global_after = frame
            .render
            .to_global(LocalPosition::new(after.to_array()).unwrap())
            .unwrap();
        for (a, b) in global_before
            .metres()
            .into_iter()
            .zip(global_after.metres())
        {
            assert!((a - b).abs() < 0.000002);
        }
        let camera_before = crate::camera::Orbit::default().unobstructed_eye(before) - before;
        let camera_after = crate::camera::Orbit::default().unobstructed_eye(after) - after;
        assert!(camera_before.distance(camera_after) < 0.000002);
    }
}

#[cfg(test)]
mod smoothing_tests {
    #[test]
    fn independent_remote_turn_takes_shortest_arc_without_moving_the_actor() {
        use super::*;
        use theia_core::facing::Facing;
        let position = GlobalPosition::new([8000., 3., 8000.]).unwrap();
        let mut track = RemotePawn::stationary(1, position);
        track.retarget_heading(Some(Facing::from_units(65500)));
        track.retarget(position, 1. / 30.);
        track.elapsed = 1. / 60.;
        track.retarget_heading(Some(Facing::from_units(36)));
        track.retarget(position, 1. / 30.);
        let [from, to] = track.heading.unwrap();
        assert!(to > from && to - from < 0.01);
        track.elapsed = 1. / 60.;
        let middle = track.heading_sample().unwrap();
        assert!((middle - std::f64::consts::TAU).abs() < 0.0001);
        assert_eq!(track.global_sample(), position);
        track.retarget_heading(None);
        assert!(track.heading_sample().is_none());
    }
    use super::*;
    fn p(x: f64) -> GlobalPosition {
        GlobalPosition::new([x, 1., 8000.]).unwrap()
    }
    #[test]
    fn thirty_hz_authority_is_presented_at_every_120_hz_render_frame() {
        let mut track = RemotePawn {
            life_key: None,
            heading: None,
            id: 1,
            from: p(8000.),
            to: p(8000.),
            elapsed: 0.,
            duration: 1. / 30.,
        };
        let mut previous = 8000.;
        for frame in 0..120 {
            if frame % 4 == 0 {
                track.retarget(p(8000. + f64::from(frame / 4 + 1) * 8. / 30.), 1. / 30.);
            }
            track.elapsed += 1. / 120.;
            let current = track.global_sample().metres()[0];
            assert!(
                (current - previous - 8. / 120.).abs() < 0.000001,
                "Held or stepped render pose at frame {frame}"
            );
            previous = current;
        }
    }
    #[test]
    fn skipped_snapshot_intervals_and_teleports_use_explicit_durations_and_snap() {
        let mut track = RemotePawn {
            life_key: None,
            heading: None,
            id: 1,
            from: p(8000.),
            to: p(8000.),
            elapsed: 0.,
            duration: 1. / 30.,
        };
        track.retarget(p(8001.), 2. / 30.);
        track.elapsed = 1. / 30.;
        assert!((track.global_sample().metres()[0] - 8000.5).abs() < 1e-6);
        assert_eq!(track.retarget(p(100.), 1. / 30.), 0.);
        assert_eq!(track.global_sample(), p(100.));
        let mut transform =
            Transform::from_xyz(1., 1., 1.).with_rotation(Quat::from_rotation_y(0.7));
        let rotation = transform.rotation;
        face_and_move(&mut transform, Vec3::new(1., 2., 1.));
        assert_eq!(
            transform.rotation, rotation,
            "Vertical jump must not change yaw"
        );
    }
    #[test]
    fn teleport_snapshot_before_correction_does_not_project_old_interpolation_into_new_frame() {
        let old = GlobalPosition::new([8000., 1., 8000.]).unwrap();
        let new = GlobalPosition::new([15800., 25., 180.]).unwrap();
        let mut frame = crate::floating_origin::Frame::default();
        frame.focus_large(new);
        let mut track = RemotePawn {
            life_key: None,
            heading: None,
            id: 1,
            from: old,
            to: old,
            elapsed: 0.,
            duration: 1. / 30.,
        };
        assert!(frame.render.to_local(old).is_none());
        assert_eq!(track.global_in_frame(&frame, Some(new)), Some(new));
        assert!(track.global_in_frame(&frame, None).is_none());
        track.retarget(new, 1. / 30.);
        assert_eq!(track.global_in_frame(&frame, Some(old)), Some(new));
    }
}

fn reserve_item_slot(
    reservation: &std::sync::atomic::AtomicU64,
    pending: bool,
    sequence: u64,
) -> bool {
    use std::sync::atomic::Ordering;
    if pending {
        return false;
    }
    let reserved = reservation.load(Ordering::Acquire);
    if reserved != 0 && sequence >= reserved {
        let _ = reservation.compare_exchange(reserved, 0, Ordering::AcqRel, Ordering::Acquire);
    }
    sequence.checked_add(1).is_some_and(|next| {
        reservation
            .compare_exchange(0, next, Ordering::AcqRel, Ordering::Acquire)
            .is_ok()
    })
}
#[cfg(test)]
mod item_reservation_tests {
    use super::reserve_item_slot;
    use std::sync::{Arc, atomic::AtomicU64};
    #[test]
    fn concurrent_panels_reserve_only_one_intent_and_wait_for_a_later_reply() {
        let reservation = Arc::new(AtomicU64::new(0));
        let start = Arc::new(std::sync::Barrier::new(9));
        let handles: Vec<_> = (0..8)
            .map(|_| {
                let r = reservation.clone();
                let start = start.clone();
                std::thread::spawn(move || {
                    start.wait();
                    reserve_item_slot(&r, false, 7)
                })
            })
            .collect();
        start.wait();
        assert_eq!(
            handles
                .into_iter()
                .map(|h| usize::from(h.join().unwrap()))
                .sum::<usize>(),
            1
        );
        assert!(!reserve_item_slot(&reservation, false, 7));
        assert!(!reserve_item_slot(&reservation, true, 8));
        assert!(reserve_item_slot(&reservation, false, 8));
        assert!(!reserve_item_slot(&reservation, false, 8));
        assert!(!reserve_item_slot(&reservation, false, u64::MAX));
    }
    #[test]
    fn newer_friendly_or_clear_choice_blocks_old_hostile_observations_until_matching_choice() {
        use super::target_choice_matches;
        use theia_core::identity::EntityId;
        use theia_network::targeting::Choice;
        let enemy = EntityId::new(1).unwrap();
        let friend = EntityId::new(2).unwrap();
        assert!(target_choice_matches(enemy, None));
        assert!(target_choice_matches(
            enemy,
            Some(Choice {
                target: Some(enemy)
            })
        ));
        assert!(!target_choice_matches(
            enemy,
            Some(Choice {
                target: Some(friend)
            })
        ));
        assert!(!target_choice_matches(enemy, Some(Choice { target: None })));
        // Older or repeated enemy observations cannot consume the latest intent.
        for _ in 0..3 {
            assert!(!target_choice_matches(
                enemy,
                Some(Choice {
                    target: Some(friend)
                })
            ));
        }
    }

    #[test]
    fn known_pending_hostile_supplies_portrait_before_authority_changes_selection() {
        use super::{portrait_target, target_choice_matches};
        use theia_core::{
            coordinates::GlobalPosition,
            identity::{EntityId, EntityKey, WorldEpoch},
        };
        use theia_network::targeting::{Choice, Target};
        let old = EntityId::new(10).unwrap();
        let next = EntityId::new(11).unwrap();
        let view = theia_network::targeting_wire::State {
            epoch: 1,
            tick: 10,
            request_sequence: 4,
            accepted: true,
            selected: Some(old),
            selected_member: None,
            targets: [old, next]
                .into_iter()
                .map(|entity| Target {
                    kind: Default::default(),
                    key: EntityKey {
                        entity,
                        epoch: WorldEpoch::new(1).unwrap(),
                    },
                    position: GlobalPosition::new([6., 1., 8.]).unwrap(),
                })
                .collect(),
        };
        let pending = Some(Choice { target: Some(next) });
        assert_eq!(portrait_target(&view, pending), Some(next));
        assert!(!target_choice_matches(old, pending));
        assert_eq!(portrait_target(&view, Some(Choice { target: None })), None);
        assert_eq!(
            portrait_target(
                &view,
                Some(Choice {
                    target: EntityId::new(12)
                })
            ),
            None
        );
    }
}
