//! Server-only fixed-step authority. Inputs never choose timestep, speed or position.
mod classic;
pub mod combat;
pub mod creatures;
#[cfg(test)]
mod development_tests;
pub mod dialogue;
mod dodging;
mod follow;
mod parties;
pub mod population;
pub mod progression;
pub mod quest_journal;
pub mod quests;
pub mod rewards;
use crate::wire::{Input, Intent, MAX_PLAYERS, Player, Snapshot, TICK_HZ, VERSION};
use std::collections::BTreeMap;
use std::time::Duration;
use theia_core::{
    coordinates::{GlobalPosition, LocalFrame, LocalPosition},
    identity::{EntityId, EntityKey, WorldEpoch},
    time::TickRate,
};

pub const INPUT_TIMEOUT_TICKS: u64 = 10;
pub struct World {
    epoch: WorldEpoch,
    frame: LocalFrame,
    replication: LocalFrame,
    replication_span: f32,
    rate: TickRate,
    tick: u64,
    next_id: u64,
    has_admitted_players: bool,
    movement_recoveries: u64,
    players: BTreeMap<u64, Actor>,
    targets: BTreeMap<u64, crate::targeting::Target>,
    targeting_enabled: bool,
    local_chat: Option<theia_core::chat::Area>,
    parties: Option<theia_core::party::Authority>,
    dialogue: Option<dialogue::Authority>,
    follow: follow::Authority,
    vendor: Option<std::sync::Arc<crate::vendor_wire::Profile>>,
    combat: Option<combat::Authority>,
    patrol: Option<creatures::Patrol>,
    patrol_identity: Option<[u8; 32]>,
    population: Option<crate::navigation::spawn_preparation::Prepared>,
    population_binding: Option<population::Binding>,
    population_motion: Vec<population::motion::Actor>,
    field: Option<population::Field>,
    population_slots: BTreeMap<u64, usize>,
    population_identity: Option<[u8; 32]>,
    population_demand: Vec<GlobalPosition>,
    population_navigation: Option<crate::navigation::worker::Worker>,
    quest_journal: Option<std::sync::Arc<crate::quest_journal::Profile>>,
    quest: Option<std::sync::Arc<crate::quest_wire::Profile>>,
    quest_lifecycle: Option<std::sync::Arc<crate::quest_lifecycle_wire::Profile>>,
    progression: Option<std::sync::Arc<crate::progression_wire::Profile>>,
    rewards: Option<std::sync::Arc<crate::reward_wire::Profile>>,
    terrain: Option<crate::terrain::Terrain>,
    chunks: Option<crate::chunk_world::ChunkWorld>,
    client_chunks_required: bool,
    procedural: Option<crate::procedural::Runtime>,
    terrain_teleport: Option<(u64, [f64; 2])>,
    pub dev_tour: bool,
    tour_stage: usize,
    tour_started: Option<std::time::Instant>,
    predicted: bool,
    classic: bool,
    development_speed_enabled: bool,
    dodge: Option<std::sync::Arc<crate::dodging::Profile>>,
}
struct Actor {
    id: EntityId,
    position: GlobalPosition,
    applied_sequence: u64,
    intent: Intent,
    input_tick: u64,
    body: crate::kinematic::Motion,
    spawn: LocalPosition,
    development_home: Option<GlobalPosition>,
    ready: Option<std::collections::BTreeSet<theia_core::coordinates::ChunkId>>,
    ready_sequence: u64,
    commands: Option<crate::commands::Timeline>,
    selected_target: Option<EntityKey>,
    facing: Option<theia_core::facing::Facing>,
    dodge: Option<crate::dodging::Controller>,
}
impl Default for World {
    fn default() -> Self {
        use ring::rand::{SecureRandom, SystemRandom};
        let epoch = loop {
            let mut bytes = [0u8; 8];
            SystemRandom::new()
                .fill(&mut bytes)
                .expect("OS randomness for world incarnation");
            if let Some(epoch) = WorldEpoch::new(u64::from_le_bytes(bytes)) {
                break epoch;
            }
        };
        let frame = LocalFrame::new(GlobalPosition::new([0.; 3]).unwrap());
        Self {
            epoch,
            frame,
            replication: frame,
            replication_span: 128.,
            rate: TickRate::default(),
            tick: 0,
            next_id: 0,
            has_admitted_players: false,
            movement_recoveries: 0,
            players: BTreeMap::new(),
            targets: BTreeMap::new(),
            targeting_enabled: false,
            local_chat: None,
            parties: None,
            dialogue: None,
            follow: follow::Authority::default(),
            vendor: None,
            combat: None,
            patrol: None,
            patrol_identity: None,
            population: None,
            population_binding: None,
            population_motion: Vec::new(),
            field: None,
            population_slots: BTreeMap::new(),
            population_identity: None,
            population_demand: Vec::new(),
            population_navigation: None,
            quest_journal: None,
            quest: None,
            quest_lifecycle: None,
            progression: None,
            rewards: None,
            terrain: None,
            chunks: None,
            client_chunks_required: false,
            procedural: None,
            terrain_teleport: None,
            dev_tour: false,
            tour_stage: 0,
            tour_started: None,
            predicted: false,
            classic: false,
            development_speed_enabled: false,
            dodge: None,
        }
    }
}
impl World {
    pub fn enable_prediction(&mut self) -> crate::Result<()> {
        if self.procedural.is_none() || !self.players.is_empty() {
            return Err("Prediction profile requires an inactive procedural world".into());
        }
        self.predicted = true;
        Ok(())
    }
    pub(crate) fn has_players(&self) -> bool {
        !self.players.is_empty()
    }
    pub fn prediction_enabled(&self) -> bool {
        self.predicted
    }
    pub fn command(&mut self, id: u64, packet: &crate::prediction_wire::Commands) -> usize {
        if packet.epoch != self.epoch()
            || !self.player_alive(id)
            || (self.dodge.is_none() && packet.commands.iter().any(|c| c.intent.dodge.is_some()))
            || packet
                .commands
                .iter()
                .any(|c| c.intent.facing.is_some() != self.classic)
        {
            return 0;
        }
        let Some(actor) = self.players.get_mut(&id) else {
            return 0;
        };
        if packet.ready_sequence > actor.ready_sequence {
            return 0;
        }
        let Some(timeline) = &mut actor.commands else {
            return 0;
        };
        packet
            .commands
            .iter()
            .filter(|&&command| {
                matches!(
                    timeline.offer(packet.stream_epoch, command),
                    Ok(crate::commands::Receipt::Queued)
                )
            })
            .count()
    }
    pub fn correction(&self, id: u64) -> Option<crate::prediction_wire::Corrected> {
        let actor = self.players.get(&id)?;
        let mut feet = actor.position.metres();
        feet[1] -= f64::from(crate::world::PAWN_Y);
        Some(crate::prediction_wire::Corrected {
            speed: self.procedural.as_ref()?.speed as u8,
            state: crate::prediction::Correction {
                world: self.identity(),
                actor: self.entity_key(id)?,
                rate: self.rate,
                input: actor.commands.as_ref()?.state(),
                pose: crate::prediction::Pose {
                    facing: actor.facing,
                    feet: GlobalPosition::new(feet)?,
                    motion: actor.body.snapshot(),
                    dodge: actor.dodge.map(|d| d.snapshot()),
                },
                ready_sequence: actor.ready_sequence,
            },
        })
    }
    pub fn with_procedural(spawn: [f64; 2], speed: f32) -> crate::Result<Self> {
        Self::with_terrain_source(spawn, speed, crate::procedural::Source::Procedural)
    }
    pub fn with_terrain_source(
        spawn: [f64; 2],
        speed: f32,
        source: crate::procedural::Source,
    ) -> crate::Result<Self> {
        Ok(Self {
            procedural: Some(crate::procedural::Runtime::with_source(
                spawn, speed, source,
            )?),
            client_chunks_required: true,
            ..Self::default()
        })
    }
    pub fn enable_development_speed(&mut self) -> crate::Result<()> {
        if !self.classic
            || !self.predicted
            || self.tick != 0
            || !self.players.is_empty()
            || self.dev_tour
            || self.procedural.is_none()
        {
            return Err(
                "Developer speed requires an inactive predicted Classic terrain world".into(),
            );
        }
        self.development_speed_enabled = true;
        Ok(())
    }
    pub fn development_speed_enabled(&self) -> bool {
        self.development_speed_enabled
    }
    fn development_fall_recovery_enabled(&self) -> bool {
        self.development_speed_enabled
            && self.procedural.as_ref().is_some_and(|r| {
                matches!(
                    r.source,
                    crate::procedural::Source::Saved(_) | crate::procedural::Source::Procedural
                )
            })
    }
    /// Trusted owner operation; clients have no request message for this.
    pub fn set_development_speed(&mut self, speed: u8) -> bool {
        if !self.development_speed_enabled || !crate::development::valid(speed) {
            return false;
        }
        self.procedural.as_mut().unwrap().speed = f32::from(speed);
        true
    }
    pub fn procedural(&self) -> Option<&crate::procedural::Runtime> {
        self.procedural.as_ref()
    }
    /// Trusted owner request for one local player. No destination is accepted
    /// from the client, including when the character has a saved checkpoint.
    pub fn reset_development_position(&mut self) -> bool {
        if !self.development_speed_enabled || self.players.len() != 1 {
            return false;
        }
        let (&id, actor) = self.players.iter().next().unwrap();
        if self
            .procedural()
            .is_some_and(|r| matches!(r.source, crate::procedural::Source::Authored(_)))
        {
            // The runtime keeps the package spawn patch resident. Resolve the
            // saved XYZ on that layer so an overhead roof never becomes home.
            let Some(home) = self.development_player_spawn(1) else {
                return false;
            };
            if self.terrain_teleport.is_some()
                || !self.player_alive(id)
                || self.validate_restored_player(home).is_err()
                || self.reset_life_controls(id, Some(home)).is_err()
            {
                return false;
            }
            if let Some(combat) = &mut self.combat {
                combat.interrupt(id);
            }
            eprintln!("development_reset actor={id} home={:?}", home.metres());
            return true;
        }
        let Some(home) = actor.development_home else {
            return false;
        };
        let [x, _, z] = home.metres();
        if self.terrain_teleport == Some((id, [x, z])) {
            return true;
        }
        self.teleport_development(id, [x, z])
    }

    fn recover_development_fall(&mut self) {
        if !self.development_fall_recovery_enabled() || self.terrain_teleport.is_some() {
            return;
        }
        // Only enabled for saved/generated single-surface terrain walkthroughs.
        // Authored caves/buildings and ordinary/account gameplay are excluded.
        let below = self.players.values().any(|actor| {
            let Some(patch) = self
                .procedural
                .as_ref()
                .and_then(|r| r.patch(actor.position))
            else {
                return false;
            };
            let Some(local) = patch.frame.to_local(actor.position) else {
                return false;
            };
            let [x, y, z] = local.metres();
            patch
                .scene
                .ground([x, z], 2048.)
                .is_some_and(|(ground, _)| y - crate::world::PAWN_Y < ground - 2.)
        });
        if below && self.reset_development_position() {
            self.movement_recoveries += 1;
            eprintln!("development_fall_recovery queued=true");
        }
    }
    /// Offline quest rehearsal only. Use the NPC's supported floor in a
    /// multi-storey building. A top-down terrain cast can land on its roof.
    #[cfg(feature = "quest-playthrough")]
    pub fn enter_playthrough_floor(&mut self, id: u64, guide: GlobalPosition) -> crate::Result<()> {
        if !self.player_alive(id) || self.terrain_teleport.is_some() {
            return Err("Quest checkpoint requires a live player outside transit".into());
        }
        // Guide::position is the supported body centre, as for the player.
        let mut feet = guide.metres();
        feet[1] -= f64::from(crate::world::PAWN_Y);
        let feet = GlobalPosition::new(feet).ok_or("Invalid contact feet")?;
        let mut point = self
            .procedural()
            .and_then(|runtime| runtime.patch(feet))
            .and_then(|patch| patch.try_spawn_near(feet))
            .ok_or("No supported player position at the authored checkpoint")?
            .metres();
        point[1] += f64::from(crate::world::PAWN_Y);
        let position = GlobalPosition::new(point).ok_or("Invalid checkpoint")?;
        self.validate_restored_player(position)?;
        self.reset_life_controls(id, Some(position))?;
        if let Some(combat) = &mut self.combat {
            combat.interrupt(id);
        }
        Ok(())
    }

    /// Trusted owner-side developer operation. No wire message can set coordinates.
    pub fn teleport_development(&mut self, id: u64, xz: [f64; 2]) -> bool {
        if self.procedural.is_none()
            || !self.players.contains_key(&id)
            || self.terrain_teleport.is_some()
            || self
                .procedural
                .as_ref()
                .is_some_and(|r| !r.source.valid_spawn_xz(xz))
            || xz
                .iter()
                .any(|v| !v.is_finite() || !(1. ..=crate::procedural::SIDE - 1.).contains(v))
        {
            return false;
        }
        self.terrain_teleport = Some((id, xz));
        true
    }
    pub fn poll_terrain(&mut self) {
        self.poll_terrain_inner(&[]);
    }
    /// Trusted owner-side preparation, outside the fixed step. Pending restored
    /// admissions retain bounded collision demand until their peer joins.
    pub fn poll_terrain_keeping(&mut self, additional: &[GlobalPosition]) -> crate::Result<()> {
        self.poll_terrain_positions(additional, MAX_PLAYERS)
    }
    /// All catalogue contacts can be prepared together before player admission.
    pub fn poll_contact_terrain(&mut self, contacts: &[GlobalPosition]) -> crate::Result<()> {
        if self.tick != 0 {
            return Err("Contact terrain preparation requires an inactive world".into());
        }
        self.poll_terrain_positions(contacts, theia_core::dialogue::catalog::MAX_CONTACTS)
    }
    fn poll_terrain_positions(
        &mut self,
        additional: &[GlobalPosition],
        limit: usize,
    ) -> crate::Result<()> {
        if self.procedural.is_none() || additional.len() > limit {
            return Err("Additional terrain demand exceeds supported backend/capacity".into());
        }
        let r = f64::from(crate::kinematic::FOOTPRINT_RADIUS);
        if additional.iter().any(|p| {
            let [x, y, z] = p.metres();
            [-r, r].into_iter().any(|dx| {
                [-r, r].into_iter().any(|dz| {
                    GlobalPosition::new([x + dx, y, z + dz])
                        .and_then(crate::procedural::owner)
                        .is_none()
                })
            })
        }) {
            return Err("Additional terrain footprint outside finite terrain".into());
        }
        self.poll_terrain_inner(additional);
        if let Some(error) = self.procedural.as_ref().and_then(|r| r.error.as_ref()) {
            return Err(error.clone().into());
        }
        Ok(())
    }
    fn poll_terrain_inner(&mut self, additional: &[GlobalPosition]) {
        self.recover_development_fall();
        if let Some(combat) = &mut self.combat {
            combat.poll_pursuit(self.tick);
        }
        if self.dev_tour
            && let Some(&id) = self.players.keys().next()
        {
            let started = self
                .tour_started
                .get_or_insert_with(std::time::Instant::now);
            let destinations = [
                [100., 100.],
                [15850., 100.],
                [15850., 15850.],
                [100., 15850.],
                [8000., 8000.],
            ];
            if self.tour_stage < destinations.len()
                && started.elapsed().as_secs() >= 10 * (self.tour_stage as u64 + 1)
                && self.terrain_teleport.is_none()
            {
                let xz = destinations[self.tour_stage];
                self.tour_stage += 1;
                self.teleport_development(id, xz);
            }
        }
        let respawns = self
            .combat
            .as_ref()
            .map_or_else(Vec::new, |c| c.respawn_demands());
        if let Some(runtime) = &mut self.procedural {
            let mut positions: Vec<_> = self.players.values().map(|a| a.position).collect();
            if let Some((_, [x, z])) = self.terrain_teleport {
                positions.push(GlobalPosition::new([x, 0., z]).unwrap());
            }
            positions.extend_from_slice(additional);
            positions.extend(respawns);
            positions.extend_from_slice(&self.population_demand);
            if let Some(patrol) = &self.patrol {
                positions.push(patrol.home());
            }
            runtime.poll(&positions);
            if let Some((id, [x, z])) = self.terrain_teleport {
                let p = GlobalPosition::new([x, 0., z]).unwrap();
                if let Some(patch) = runtime.patches.get(&crate::procedural::owner(p).unwrap()) {
                    if let Some(actor) = self.players.get_mut(&id) {
                        let Some(feet) = patch.try_spawn(x, z) else {
                            runtime.error =
                                Some("Saved terrain teleport has no supported spawn".into());
                            return;
                        };
                        let mut p = feet.metres();
                        p[1] += f64::from(crate::world::PAWN_Y);
                        actor.position = GlobalPosition::new(p).unwrap();
                        actor.body.reset(actor.intent.jump);
                        if let Some(dodge) = &mut actor.dodge {
                            dodge.cancel();
                        }
                        actor.ready = Some(Default::default());
                        if let Some(commands) = &actor.commands {
                            let stream = commands
                                .state()
                                .stream_epoch
                                .checked_add(1)
                                .expect("Movement stream exhausted");
                            actor.commands = Some(
                                crate::commands::Timeline::new(stream, self.rate, self.tick)
                                    .unwrap(),
                            );
                            actor.intent = Intent::default();
                        }
                    }
                    self.terrain_teleport = None;
                    if let Some(combat) = &mut self.combat {
                        combat.interrupt(id);
                    }
                    eprintln!("terrain_teleport actor={id} x={x} z={z}");
                }
            }
        }
    }
    pub fn snapshot_for(&self, id: u64) -> Snapshot {
        let focus = self
            .players
            .get(&id)
            .map_or(self.frame.origin(), |a| a.position);
        let [x, _, z] = focus.metres();
        let frame = LocalFrame::new(
            GlobalPosition::new([(x / 128.).floor() * 128., 0., (z / 128.).floor() * 128.])
                .unwrap(),
        );
        Snapshot {
            version: VERSION,
            epoch: self.epoch(),
            origin: frame.origin().metres(),
            tick: self.tick,
            tick_hz: self.rate.hz(),
            players: self
                .players
                .values()
                .filter_map(|a| {
                    if !crate::targeting::relevant(focus, a.position) {
                        return None;
                    }
                    let p = frame.to_local(a.position)?.metres();
                    Some(Player {
                        facing: a.facing,
                        id: a.id.value(),
                        xz: [p[0], p[2]],
                        y: p[1],
                        applied_sequence: a.applied_sequence,
                    })
                })
                .collect(),
        }
    }
    fn step_procedural(&mut self, timeout: u64) -> Snapshot {
        let terrain = self.procedural.as_ref().unwrap();
        for actor in self.players.values_mut() {
            if let Some(commands) = &mut actor.commands {
                let applied = commands.advance().expect("Simulation tick exhausted");
                debug_assert_eq!(applied.tick, self.tick);
                actor.intent = applied.effective_intent(actor.body.snapshot());
                actor.input_tick = applied.fresh_tick;
                actor.applied_sequence = applied.applied_sequence;
            }
            if self
                .terrain_teleport
                .is_some_and(|(id, _)| id == actor.id.value())
            {
                actor.intent = Intent::default();
                actor.body.reset(false);
                continue;
            }
            let request = actor.intent.dodge;
            let alive = self
                .combat
                .as_ref()
                .is_none_or(|c| c.player_alive(actor.id.value()));
            if !alive {
                actor.intent = Intent::default();
            }
            if alive && let Some(facing) = actor.intent.facing {
                actor.facing = Some(facing);
            }
            if actor.commands.is_none() && self.tick - actor.input_tick > timeout {
                actor.intent = Intent::default();
            }
            let Some(patch) = terrain.patch(actor.position) else {
                if let Some(dodge) = &mut actor.dodge {
                    dodge
                        .advance(
                            self.dodge.as_ref().unwrap(),
                            self.rate,
                            self.tick,
                            request,
                            theia_core::dodge::Gate {
                                alive,
                                grounded: actor.body.grounded(),
                                terrain_ready: false,
                            },
                        )
                        .expect("Bound fixed-step dodge authority");
                }
                continue;
            };
            let centre = patch.frame.to_local(actor.position).unwrap().metres();
            let start =
                LocalPosition::new([centre[0], centre[1] - crate::world::PAWN_Y, centre[2]])
                    .unwrap();
            // Shared swept coverage holds XZ at unknown geometry/permission,
            // including gravity slides, while vertical falling/jumping continues.
            let coverage = crate::chunks::Coverage::procedural_cells(
                patch.frame,
                patch
                    .ids
                    .iter()
                    .copied()
                    .filter(|id| actor.ready.as_ref().is_none_or(|ready| ready.contains(id))),
            )
            .expect("Bounded procedural patch coverage");
            let movement =
                actor
                    .dodge
                    .as_mut()
                    .map_or(crate::dodging::Movement::Ordinary, |dodge| {
                        dodge
                            .advance(
                                self.dodge.as_ref().unwrap(),
                                self.rate,
                                self.tick,
                                request,
                                theia_core::dodge::Gate {
                                    alive,
                                    grounded: actor.body.grounded(),
                                    terrain_ready: coverage
                                        .contains(patch.frame.to_global(start).unwrap()),
                                },
                            )
                            .expect("Bound fixed-step dodge authority")
                            .movement
                    });
            let before = actor.body;
            let mut intent = actor.intent;
            intent.dodge = None;
            intent.facing = None;
            let result = match movement {
                crate::dodging::Movement::None => continue,
                crate::dodging::Movement::Ordinary if self.classic => {
                    intent.facing = actor.facing;
                    crate::kinematic::advance_classic_development(
                        &patch.scene,
                        &mut actor.body,
                        start,
                        intent,
                        self.rate,
                        Some(&coverage),
                        terrain.speed,
                    )
                }
                crate::dodging::Movement::Ordinary => crate::kinematic::advance_development(
                    &patch.scene,
                    &mut actor.body,
                    start,
                    intent,
                    self.rate,
                    Some(&coverage),
                    terrain.speed,
                ),
                crate::dodging::Movement::Dodge(step) => crate::kinematic::advance_dodge(
                    &patch.scene,
                    &mut actor.body,
                    start,
                    intent,
                    self.rate,
                    Some(&coverage),
                    step,
                ),
            };
            match result {
                Ok(feet) => {
                    let p = feet.metres();
                    let feet_global = patch.frame.to_global(feet).unwrap();
                    if patch.covers(feet_global, None) {
                        actor.position = patch
                            .frame
                            .to_global(
                                LocalPosition::new([p[0], p[1] + crate::world::PAWN_Y, p[2]])
                                    .unwrap(),
                            )
                            .unwrap();
                    } else {
                        actor.body = before;
                        if let Some(dodge) = &mut actor.dodge {
                            dodge.cancel();
                        }
                    }
                }
                Err(_) => {
                    actor.body = before;
                    if let Some(dodge) = &mut actor.dodge {
                        dodge.cancel();
                    }
                    self.movement_recoveries += 1;
                    if let Some(commands) = &actor.commands {
                        let stream = commands
                            .state()
                            .stream_epoch
                            .checked_add(1)
                            .expect("Movement stream exhausted");
                        actor.commands = Some(
                            crate::commands::Timeline::new(stream, self.rate, self.tick).unwrap(),
                        );
                        actor.intent = Intent::default();
                    }
                }
            }
        }
        self.snapshot_for(self.players.keys().next().copied().unwrap_or(0))
    }
    pub fn movement_recoveries(&self) -> u64 {
        self.movement_recoveries
    }
    pub fn epoch(&self) -> u64 {
        self.epoch.value()
    }
    pub fn completed_tick(&self) -> u64 {
        self.tick
    }
    pub fn origin(&self) -> [f64; 3] {
        self.frame.origin().metres()
    }
    pub fn entity_key(&self, id: u64) -> Option<EntityKey> {
        self.players.get(&id).map(|actor| EntityKey {
            epoch: self.epoch,
            entity: actor.id,
        })
    }
    pub fn global_position(&self, id: u64) -> Option<GlobalPosition> {
        self.players.get(&id).map(|actor| actor.position)
    }
    pub fn set_origin(&mut self, origin: GlobalPosition) -> bool {
        if self.tick != 0
            || !self.players.is_empty()
            || self.chunks.is_some()
            || self.procedural.is_some()
        {
            return false;
        }
        let frame = LocalFrame::new(origin);
        let limit = theia_core::coordinates::MAX_LOCAL_METRES as f32;
        if [-limit, limit].into_iter().any(|v| {
            frame
                .to_global(LocalPosition::new([v; 3]).unwrap())
                .is_none()
        }) {
            return false;
        }
        self.frame = frame;
        self.replication = frame;
        true
    }
    pub fn set_replication_span(&mut self, span: f32) -> bool {
        if self.tick != 0
            || !self.players.is_empty()
            || !span.is_finite()
            || !(1. ..=1024.).contains(&span)
        {
            return false;
        }
        self.replication_span = span;
        true
    }
    pub fn at_rate(rate: TickRate) -> Self {
        Self {
            rate,
            ..Self::default()
        }
    }
    pub fn set_tick_rate(&mut self, rate: TickRate) -> bool {
        // Rate changes are configuration, never a live change to gameplay time.
        if self.tick != 0
            || !self.players.is_empty()
            || self.combat.is_some()
            || self.patrol_identity.is_some()
            || self.population.is_some()
            || self.parties.is_some()
        {
            return false;
        }
        self.rate = rate;
        true
    }
    pub fn tick_rate(&self) -> TickRate {
        self.rate
    }
    pub fn with_terrain(terrain: crate::terrain::Terrain) -> Self {
        Self {
            terrain: Some(terrain.into_world()),
            ..Self::default()
        }
    }
    /// Prepare initial collision before starting the runtime. Future loads use
    /// plan_chunks on the owner and LoadPlan::load on a bounded worker.
    pub fn with_residency(
        residency: crate::chunks::Residency,
        spawns: &[GlobalPosition],
        fall_plane: f64,
    ) -> crate::Result<Self> {
        let chunks = crate::chunk_world::ChunkWorld::new(residency, spawns, fall_plane)?;
        let frame = chunks.frame();
        Ok(Self {
            frame,
            replication: frame,
            chunks: Some(chunks),
            ..Self::default()
        })
    }
    pub fn with_chunk_config(config: &crate::chunk_world::Config) -> crate::Result<Self> {
        let chunks = crate::chunk_world::ChunkWorld::with_bounds(
            config.prepare()?,
            config.spawns(),
            config.fall_plane(),
            config.world_bounds(),
        )?;
        let frame = chunks.frame();
        Ok(Self {
            frame,
            replication: frame,
            chunks: Some(chunks),
            ..Self::default()
        })
    }
    /// Runtime admission policy; headless controller callers may remain trusted.
    pub fn require_client_chunks(&mut self) -> crate::Result<()> {
        if self.chunks.is_some() {
            if self.tick != 0 || !self.players.is_empty() {
                return Err("Chunk readiness policy must precede admission".into());
            }
            self.client_chunks_required = true;
        }
        Ok(())
    }
    pub fn client_ready(&mut self, id: u64, message: &crate::wire::ChunkReady) -> bool {
        if !self.client_chunks_required || !message.valid() || message.epoch != self.epoch() {
            return false;
        }
        let ids: std::collections::BTreeSet<_> = message
            .chunks
            .iter()
            .map(|&[x, z]| theia_core::coordinates::ChunkId { x, z })
            .collect();
        if ids.iter().any(|&id| {
            self.chunks.as_ref().map_or_else(
                || {
                    self.procedural.as_ref().map_or_else(
                        || !crate::procedural::contains(id),
                        |runtime| !runtime.source.contains(id),
                    )
                },
                |chunks| !chunks.residency().index().contains(id),
            )
        }) {
            return false;
        }
        let Some(actor) = self.players.get_mut(&id) else {
            return false;
        };
        if message.sequence <= actor.ready_sequence {
            return false;
        }
        actor.ready_sequence = message.sequence;
        actor.ready = Some(ids);
        true
    }
    pub fn chunks(&self) -> Option<&crate::chunk_world::ChunkWorld> {
        self.chunks.as_ref()
    }
    pub fn chunk_demand(&self) -> Option<Vec<theia_core::coordinates::ChunkId>> {
        let actors: Vec<_> = self
            .players
            .values()
            .map(|a| (a.position, a.intent, a.body.vertical_speed() < 0.))
            .collect();
        self.chunks.as_ref()?.demand(&actors)
    }
    pub fn plan_chunks(
        &self,
        required: &[theia_core::coordinates::ChunkId],
    ) -> crate::Result<crate::chunk_world::LoadPlan> {
        self.chunks
            .as_ref()
            .ok_or("World has no chunk backend")?
            .plan(self.epoch(), required)
    }
    /// Publish against current actors, never the positions captured when loading
    /// began. This operation performs no file reads and does not advance time.
    pub fn activate_chunks(&mut self, prepared: crate::chunk_world::Prepared) -> crate::Result<()> {
        let actors: Vec<_> = self
            .players
            .values()
            .map(|actor| {
                let p = actor.position.metres();
                crate::chunk_world::Occupant {
                    feet: GlobalPosition::new([p[0], p[1] - f64::from(crate::world::PAWN_Y), p[2]])
                        .expect("Validated actor feet"),
                    grounded: actor.body.grounded(),
                }
            })
            .collect();
        let epoch = self.epoch();
        self.chunks
            .as_mut()
            .ok_or("World has no chunk backend")?
            .activate(epoch, prepared, &actors)
    }
    /// Explicit candidate profile: one authored chat area for this local world.
    /// Names/admission and routing remain outside the fixed simulation step.
    pub fn enable_local_chat(&mut self, area: theia_core::chat::Area) -> crate::Result<()> {
        if self.tick != 0
            || !self.players.is_empty()
            || self.procedural.is_none()
            || self.local_chat.is_some()
            || self.dev_tour
        {
            return Err("Local chat requires an inactive normal procedural world".into());
        }
        self.local_chat = Some(area);
        Ok(())
    }
    pub fn local_chat_area(&self) -> Option<theia_core::chat::Area> {
        self.local_chat
    }
    pub fn identity(&self) -> [u8; 32] {
        let identity = self.identity_without_chat();
        let identity = self.local_chat.map_or(identity, |area| {
            crate::chat::profile_identity(identity, area)
        });
        if self.parties.is_some() {
            parties::profile_identity(identity)
        } else {
            identity
        }
    }
    fn identity_without_chat(&self) -> [u8; 32] {
        if let Some(terrain) = &self.procedural {
            let identity = terrain.source.identity();
            let identity = if self.targeting_enabled {
                crate::targeting::profile_identity(identity)
            } else {
                identity
            };
            let identity = self.patrol_identity.unwrap_or(identity);
            let identity = self.population_identity.unwrap_or(identity);
            let identity = self
                .combat
                .as_ref()
                .map_or(identity, |c| c.identity(identity));
            let identity = self
                .rewards
                .as_ref()
                .map_or(identity, |r| rewards::profile_identity(identity, r.hash()));
            let identity = self.progression.as_ref().map_or(identity, |p| {
                crate::progression_wire::profile_identity(identity, p.hash())
            });
            let identity = self.quest.as_ref().map_or(identity, |p| {
                crate::quest_wire::profile_identity(identity, p.hash())
            });
            let identity = self.quest_lifecycle.as_ref().map_or(identity, |p| {
                crate::quest_lifecycle_wire::profile_identity(identity, p.hash())
            });
            let identity = self.quest_journal.as_ref().map_or(identity, |p| {
                crate::quest_journal::profile_identity(identity, p.hash())
            });
            let identity = self
                .dialogue
                .as_ref()
                .map_or(identity, |d| d.identity(identity));
            let identity = self.vendor.as_ref().map_or(identity, |v| {
                crate::vendor_wire::profile_identity(identity, v.hash())
            });
            let identity = self
                .dodge
                .as_ref()
                .map_or(identity, |d| crate::dodging::profile_identity(identity, d));
            return if self.classic {
                crate::classic::profile_identity(identity)
            } else {
                identity
            };
        }
        self.chunks.as_ref().map_or_else(
            || {
                self.terrain
                    .as_ref()
                    .map_or(crate::terrain::GRAYBOX_ID, |t| t.identity)
            },
            |chunks| chunks.identity(),
        )
    }
    pub fn terrain_prepared_for(&self, position: GlobalPosition) -> bool {
        self.procedural
            .as_ref()
            .and_then(|r| r.patch(position))
            .is_some_and(|p| p.covers(position, None))
    }
    /// Body-centre placement from the shared static controller, for a trusted
    /// development fixture slot. No account or transport identity is created.
    pub fn development_player_spawn(&self, slot: u8) -> Option<GlobalPosition> {
        if !(1..=MAX_PLAYERS as u8).contains(&slot) {
            return None;
        }
        let runtime = self.procedural.as_ref()?;
        let mut p = runtime.spawn_feet(usize::from(slot - 1))?.metres();
        p[1] += f64::from(crate::world::PAWN_Y);
        GlobalPosition::new(p)
    }
    /// Stored body centres are never trusted without prepared world collision.
    /// Controller velocity, held input, target and casts are deliberately fresh.
    pub fn validate_restored_player(&self, position: GlobalPosition) -> crate::Result<()> {
        let runtime = self
            .procedural
            .as_ref()
            .ok_or("Restored admission requires streamed terrain")?;
        let patch = runtime
            .patch(position)
            .ok_or("Restored admission collision is not prepared")?;
        if !patch.covers(position, None) {
            return Err("Restored footprint lacks finite terrain coverage".into());
        }
        let mut feet = position.metres();
        feet[1] -= f64::from(crate::world::PAWN_Y);
        let local = patch
            .frame
            .to_local(GlobalPosition::new(feet).ok_or("Invalid restored feet")?)
            .ok_or("Restored pose outside bounded collision frame")?;
        crate::kinematic::validate_pose(&patch.scene, local, false)?;
        if crate::kinematic::support_below(&patch.scene, local).is_none() {
            return Err("Restored pose has no bounded landing support".into());
        }
        Ok(())
    }
    pub fn join_restored(&mut self, position: GlobalPosition) -> Option<u64> {
        self.validate_restored_player(position).ok()?;
        self.join_inner(Some(position))
    }
    pub fn join(&mut self) -> Option<u64> {
        self.join_inner(None)
    }
    fn join_inner(&mut self, restored: Option<GlobalPosition>) -> Option<u64> {
        if self.players.len() >= MAX_PLAYERS {
            return None;
        }
        self.next_id = self.next_id.checked_add(1)?;
        let id = self.next_id;
        let x = ((id - 1) % 4) as f32 * 2.;
        let global_spawn = if let Some(position) = restored {
            Some(position)
        } else if let Some(runtime) = &self.procedural {
            let mut p = runtime.spawn_feet((id - 1) as usize)?.metres();
            p[1] += f64::from(crate::world::PAWN_Y);
            Some(GlobalPosition::new(p)?)
        } else {
            None
        };
        let spawn = if let Some(position) = global_spawn {
            // Local spawn storage is unused for this backend. Keep the already
            // validated full global position instead of resolving XZ a second time.
            [0., position.metres()[1] as f32, 0.]
        } else if let Some(chunks) = &self.chunks {
            let [x, y, z] = chunks.spawn((id - 1) as usize).metres();
            [x, y + crate::world::PAWN_Y, z]
        } else if let Some(terrain) = &self.terrain {
            let feet = terrain.spawn((id - 1) as usize)?;
            let [x, y, z] = feet.metres();
            [x, y + crate::world::PAWN_Y, z]
        } else {
            let feet = crate::kinematic::spawn(
                crate::world::physics_scene(),
                LocalPosition::new([x, 0., 0.]).unwrap(),
            )
            .ok()?
            .metres();
            [feet[0], feet[1] + crate::world::PAWN_Y, feet[2]]
        };
        self.players.insert(
            id,
            Actor {
                id: EntityId::new(id).expect("Monotonic nonzero actor ID"),
                position: self
                    .frame
                    .to_global(LocalPosition::new(spawn).unwrap())
                    .expect("Validated world anchor"),
                applied_sequence: 0,
                selected_target: None,
                facing: self.classic.then(theia_core::facing::Facing::default),
                dodge: self
                    .dodge
                    .as_ref()
                    .map(|profile| crate::dodging::Controller::new(profile, self.rate, self.tick)),
                commands: self
                    .predicted
                    .then(|| crate::commands::Timeline::new(1, self.rate, self.tick).unwrap()),
                ready: self
                    .client_chunks_required
                    .then(std::collections::BTreeSet::new),
                ready_sequence: 0,
                intent: Intent::default(),
                input_tick: self.tick,
                body: crate::kinematic::Motion::default(),
                spawn: LocalPosition::new([spawn[0], spawn[1] - crate::world::PAWN_Y, spawn[2]])
                    .expect("Validated capsule spawn"),
                development_home: global_spawn,
            },
        );
        if let Some(position) = global_spawn {
            self.players.get_mut(&id).unwrap().position = position;
        }
        if !self.initialize_player_life(id) {
            self.players.remove(&id);
            self.follow.leave(id);
            return None;
        }
        if let Some(parties) = &mut self.parties {
            parties
                .admit(EntityKey {
                    epoch: self.epoch,
                    entity: EntityId::new(id).unwrap(),
                })
                .expect("Party capacity and incarnation match admitted World actors");
        }
        self.has_admitted_players = true;
        Some(id)
    }
    /// Trusted developer placement on prepared graybox geometry, before admission.
    /// No collision object is constructed for a targetable entity.
    pub fn spawn_development_target(&mut self, xz: [f64; 2]) -> crate::Result<EntityKey> {
        if self.tick != 0
            || !self.players.is_empty()
            || self.combat.is_some()
            || self.population.is_some()
            || self.targets.len() >= crate::targeting::MAX_TARGETS
        {
            return Err(
                "Targets require inactive graybox world and available target budget".into(),
            );
        }
        let runtime = self
            .procedural
            .as_ref()
            .ok_or("Development targets require graybox terrain")?;
        let focus = GlobalPosition::new([xz[0], 0., xz[1]]).ok_or("Invalid target position")?;
        if crate::procedural::owner(focus).is_none() {
            return Err("Target outside graybox world".into());
        }
        let patch = runtime
            .patch(focus)
            .ok_or("Target collision is not prepared")?;
        let feet = patch
            .try_spawn(xz[0], xz[1])
            .ok_or("Target has no supported placement")?;
        self.spawn_prepared_target(feet)
    }
    /// Trusted, already collision-validated feet; preserve the selected floor.
    fn spawn_prepared_target(&mut self, feet: GlobalPosition) -> crate::Result<EntityKey> {
        if self.tick != 0
            || !self.players.is_empty()
            || self.combat.is_some()
            || self.population.is_some()
            || self.targets.len() >= crate::targeting::MAX_POPULATION
        {
            return Err("Targets require inactive world and available target budget".into());
        }
        let mut position = feet.metres();
        position[1] += f64::from(crate::world::PAWN_Y);
        let position = GlobalPosition::new(position).ok_or("Invalid supported target position")?;
        let next_id = self
            .next_id
            .checked_add(1)
            .ok_or("Entity identity exhausted")?;
        let key = EntityKey {
            epoch: self.epoch,
            entity: EntityId::new(next_id).unwrap(),
        };
        self.next_id = next_id;
        self.targeting_enabled = true;
        self.targets.insert(
            next_id,
            crate::targeting::Target {
                key,
                position,
                kind: Default::default(),
            },
        );
        Ok(key)
    }
    pub fn targeting_enabled(&self) -> bool {
        self.targeting_enabled
    }
    /// The caller binds actor_id from its admitted session, never from payload data.
    pub fn select_target(&mut self, actor_id: u64, target: Option<EntityKey>) -> bool {
        if !self.players.contains_key(&actor_id)
            || target.is_some_and(|key| !self.valid_selection(actor_id, key, true))
        {
            return false;
        }
        let actor = self.players.get_mut(&actor_id).unwrap();
        let changed = actor.selected_target != target;
        actor.selected_target = target;
        if changed && let Some(combat) = &mut self.combat {
            combat.stop_autoattack(actor_id, self.tick);
        }
        true
    }
    /// Party-wide friendly selection is independent of spatial interest. This
    /// grants no combat eligibility, positions or authority over another actor.
    fn is_member_target(&self, actor: u64, key: EntityKey) -> bool {
        self.entity_key(key.entity.value()) == Some(key)
            && self.entity_key(actor) != Some(key)
            && self.party_view(actor).is_some_and(|view| {
                view.membership
                    .party
                    .is_some_and(|p| p.members.contains(&key))
            })
    }
    fn valid_selection(&self, actor: u64, key: EntityKey, requested: bool) -> bool {
        self.is_member_target(actor, key)
            || self.targets.get(&key.entity.value()).is_some_and(|target| {
                target.key == key
                    && ((!requested && self.classic)
                        || self.players.get(&actor).is_some_and(|owner| {
                            self.target_relevant(owner.position, target.position)
                        }))
            })
    }
    fn retire_invalid_selections(&mut self) {
        let retired: Vec<_> = self
            .players
            .iter()
            .filter_map(|(&id, actor)| {
                actor
                    .selected_target
                    .filter(|key| !self.valid_selection(id, *key, false))
                    .map(|_| id)
            })
            .collect();
        for id in retired {
            self.select_target(id, None);
        }
    }
    pub fn remove_development_target(&mut self, key: EntityKey) -> bool {
        // Field slots are stable across death and respawn and cannot be compacted.
        if self.has_field() {
            return false;
        }
        let patrol = self.patrol.as_ref().is_some_and(|p| p.key == key);
        if patrol {
            self.patrol = None;
        }
        let removed = self.retire_target(key);
        let forgotten = self
            .combat
            .as_mut()
            .is_some_and(|c| c.forget(key, self.tick));
        removed || forgotten || patrol
    }
    fn retire_target(&mut self, key: EntityKey) -> bool {
        if self
            .targets
            .get(&key.entity.value())
            .is_none_or(|target| target.key != key)
        {
            return false;
        }
        self.targets.remove(&key.entity.value());
        if let Some(parties) = &mut self.parties {
            parties
                .retain_mark_targets(|target| target != key)
                .expect("Bounded party marker retirement");
        }
        for actor in self.players.values_mut() {
            if actor.selected_target == Some(key) {
                actor.selected_target = None;
            }
        }
        true
    }
    /// Use the same bounded local neighbourhood for target lists, health
    /// and attack presentation. Preserve classic selection across the boundary.
    fn target_relevant(&self, from: GlobalPosition, to: GlobalPosition) -> bool {
        if self.population_motion.len() <= crate::targeting::MAX_TARGETS {
            return crate::targeting::relevant(from, to);
        }
        population::nearby(from, to)
    }
    fn visible_targets(&self, actor: &Actor) -> Vec<crate::targeting::Target> {
        if let Some(slots) = self.field_view_slots(actor) {
            return slots
                .into_iter()
                .filter_map(|slot| {
                    let key = self.population_motion[slot].key;
                    self.targets
                        .get(&key.entity.value())
                        .filter(|t| t.key == key)
                        .copied()
                })
                .collect();
        }
        let mut targets: Vec<_> = self
            .targets
            .values()
            .filter(|target| {
                (self.classic && actor.selected_target == Some(target.key))
                    || self.target_relevant(actor.position, target.position)
            })
            .copied()
            .collect();
        if targets.len() > crate::targeting::MAX_TARGETS {
            let [x, _, z] = actor.position.metres();
            let priority = |target: &crate::targeting::Target| {
                let [tx, _, tz] = target.position.metres();
                (
                    actor.selected_target != Some(target.key),
                    (x - tx).powi(2) + (z - tz).powi(2),
                    target.key.entity.value(),
                )
            };
            targets.sort_by(|a, b| {
                let a = priority(a);
                let b = priority(b);
                a.0.cmp(&b.0).then(a.1.total_cmp(&b.1)).then(a.2.cmp(&b.2))
            });
            targets.truncate(crate::targeting::MAX_TARGETS);
            targets.sort_unstable_by_key(|target| target.key.entity.value());
        }
        targets
    }
    pub fn targeting_snapshot(&self, actor_id: u64) -> Option<crate::targeting::Snapshot> {
        let actor = self.players.get(&actor_id)?;
        let targets = self.visible_targets(actor);
        Some(crate::targeting::Snapshot {
            selected: actor
                .selected_target
                .filter(|key| !self.is_member_target(actor_id, *key)),
            selected_member: actor
                .selected_target
                .filter(|key| self.is_member_target(actor_id, *key)),
            targets,
        })
    }
    pub fn leave(&mut self, id: u64) {
        if let Some(key) = self.entity_key(id)
            && let Some(parties) = &mut self.parties
        {
            parties
                .retire(key)
                .expect("Admitted party incarnation retirement");
        }
        self.follow.leave(id);
        self.players.remove(&id);
        if let Some(dialogue) = &mut self.dialogue {
            dialogue.leave(id);
        }
        if let Some(combat) = &mut self.combat {
            combat.leave(id, self.rate);
        }
        self.retire_invalid_selections();
    }
    pub fn input(&mut self, id: u64, input: Input) -> bool {
        if !self.player_alive(id) {
            return false;
        }
        if self.predicted {
            return false;
        }
        let Some(actor) = self.players.get_mut(&id) else {
            return false;
        };
        if input.version != VERSION
            || input.epoch != self.epoch.value()
            || !input.intent.valid()
            || input.intent.dodge.is_some()
            || input.intent.facing.is_some()
            || input.sequence <= actor.applied_sequence
        {
            return false;
        }
        actor.applied_sequence = input.sequence;
        actor.intent = input.intent;
        actor.input_tick = self.tick;
        true
    }
    pub fn step(&mut self) -> Snapshot {
        self.advance_player_lives(self.tick.checked_add(1).expect("Simulation tick exhausted"));
        let before = self.combat.as_ref().map(|_| {
            self.players
                .iter()
                .map(|(&id, a)| (id, a.position))
                .collect()
        });
        let snapshot = self.step_movement();
        if let Some(parties) = &mut self.parties {
            parties
                .advance(snapshot.tick)
                .expect("Monotonic World party clock");
        }
        self.advance_creature_threat();
        self.advance_patrol();
        self.advance_population_pursuit();
        self.advance_creature_credit();
        self.advance_creature_reset();
        if let Some(before) = before {
            self.advance_combat(before);
        }
        self.advance_follow();
        self.sync_patrol_life();
        self.advance_combat_membership();
        self.advance_creature_credit();
        self.advance_dialogue();
        self.retire_invalid_selections();
        self.retire_invalid_marks();
        snapshot
    }
    fn step_movement(&mut self) -> Snapshot {
        self.tick += 1;
        // Preserve the old 10/30 second timeout at every configured rate.
        let timeout = self
            .rate
            .ticks_for(Duration::from_secs_f64(
                INPUT_TIMEOUT_TICKS as f64 / f64::from(TICK_HZ),
            ))
            .expect("Bounded input timeout");
        if self.procedural.is_some() {
            return self.step_procedural(timeout);
        }
        for actor in self.players.values_mut() {
            if self.tick - actor.input_tick > timeout {
                actor.intent = Intent::default();
            }
            let local = self
                .frame
                .to_local(actor.position)
                .expect("Actor within content frame")
                .metres();
            let start = LocalPosition::new([local[0], local[1] - crate::world::PAWN_Y, local[2]])
                .expect("Actor within content frame");
            let result = if let Some(chunks) = &mut self.chunks {
                chunks
                    .advance_ready(
                        &mut actor.body,
                        start,
                        actor.intent,
                        self.rate,
                        actor.ready.as_ref(),
                    )
                    .map_err(|_| "Rejected chunk movement or unsupported fall")
            } else if let Some(terrain) = &self.terrain {
                crate::kinematic::advance(
                    &terrain.physics,
                    &mut actor.body,
                    start,
                    actor.intent,
                    self.rate,
                )
                .and_then(|feet| {
                    if terrain.below_world(feet) {
                        Err("Unsupported fall below world recovery plane")
                    } else {
                        Ok(feet)
                    }
                })
            } else {
                crate::kinematic::advance(
                    crate::world::physics_scene(),
                    &mut actor.body,
                    start,
                    actor.intent,
                    self.rate,
                )
            };
            let feet = match result {
                Ok(feet) => feet,
                Err(reason) => {
                    self.movement_recoveries += 1;
                    eprintln!(
                        "movement_recovery actor={} reason={reason}",
                        actor.id.value()
                    );
                    actor.body.reset(actor.intent.jump);
                    actor.spawn
                }
            }
            .metres();
            let xz = if self.terrain.is_some() || self.chunks.is_some() {
                [feet[0], feet[2]]
            } else {
                [
                    feet[0].clamp(-crate::wire::WORLD_LIMIT, crate::wire::WORLD_LIMIT),
                    feet[2].clamp(-crate::wire::WORLD_LIMIT, crate::wire::WORLD_LIMIT),
                ]
            };
            let y = feet[1] + crate::world::PAWN_Y;
            actor.position = self
                .frame
                .to_global(LocalPosition::new([xz[0], y, xz[1]]).unwrap())
                .expect("Validated world anchor");
        }
        // Every actor fits the canonical content frame, but a frame following
        // one actor can exclude a distant newly admitted peer.
        if self
            .players
            .values()
            .any(|a| self.replication.to_local(a.position).is_none())
        {
            self.replication = self.frame;
        }
        if let Some(first) = self.players.values().next() {
            let relative = self
                .replication
                .to_local(first.position)
                .expect("Bounded fixture extent")
                .metres();
            if relative[0].abs() > self.replication_span
                || relative[2].abs() > self.replication_span
            {
                let p = self.frame.to_local(first.position).unwrap().metres();
                let span = self.replication_span;
                let origin = self
                    .frame
                    .to_global(
                        LocalPosition::new([
                            (p[0] / span).floor() * span,
                            0.,
                            (p[2] / span).floor() * span,
                        ])
                        .unwrap(),
                    )
                    .unwrap();
                let candidate = LocalFrame::new(origin);
                if self
                    .players
                    .values()
                    .all(|a| candidate.to_local(a.position).is_some())
                {
                    self.replication = candidate;
                }
            }
        }
        Snapshot {
            version: VERSION,
            epoch: self.epoch.value(),
            origin: self.replication.origin().metres(),
            tick: self.tick,
            tick_hz: self.rate.hz(),
            players: self
                .players
                .values()
                .map(|actor| {
                    let p = self
                        .replication
                        .to_local(actor.position)
                        .expect("Bounded snapshot frame")
                        .metres();
                    Player {
                        facing: actor.facing,
                        id: actor.id.value(),
                        xz: [p[0], p[2]],
                        y: p[1],
                        applied_sequence: actor.applied_sequence,
                    }
                })
                .collect(),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::wire::WORLD_LIMIT;
    #[test]
    fn rates_preserve_speed_timeout_and_forbid_live_clock_changes() {
        for hz in [20, 30, 60] {
            let rate = TickRate::from_hz(hz).unwrap();
            let mut world = World::at_rate(rate);
            let id = world.join().unwrap();
            assert!(!world.set_tick_rate(TickRate::Hz60));
            for seq in 1..=hz {
                world.input(id, moving(&world, u64::from(seq), [1000, 0]));
                let snapshot = world.step();
                assert_eq!(snapshot.tick_hz, hz);
                assert_eq!(snapshot.players[0].applied_sequence, u64::from(seq));
            }
            assert!((world.step().players[0].xz[0] - (5. + 5. / hz as f32)).abs() < 0.00001);
            for _ in 0..hz {
                world.step();
            }
            let stopped = world.step().players[0].xz;
            for _ in 0..hz {
                world.step();
            }
            assert_eq!(world.step().players[0].xz, stopped);
            assert!(stopped[0] > 6. && stopped[0] < 7.);
        }
    }
    fn moving(world: &World, sequence: u64, axes: [i16; 2]) -> Input {
        Input {
            version: VERSION,
            epoch: world.epoch(),
            sequence,
            intent: Intent {
                facing: None,
                jump: false,
                axes,
                sprint: false,
                dodge: None,
            },
        }
    }
    #[test]
    fn invalid_actor_state_recovers_independently_and_keeps_sequence_progress() {
        let mut world = World::default();
        let a = world.join().unwrap();
        let b = world.join().unwrap();
        world.players.get_mut(&a).unwrap().position = world
            .frame
            .to_global(LocalPosition::new([-8., 1., -8.]).unwrap())
            .unwrap();
        assert!(world.input(a, moving(&world, 7, [0, 0])));
        assert!(world.input(b, moving(&world, 8, [1000, 0])));
        let snapshot = world.step();
        let first = snapshot.players.iter().find(|p| p.id == a).unwrap();
        let second = snapshot.players.iter().find(|p| p.id == b).unwrap();
        assert!(first.xz[0].abs() < 0.001 && first.xz[1].abs() < 0.001);
        assert_eq!(first.applied_sequence, 7);
        assert!(second.xz[0] > 2.16);
        assert_eq!(second.applied_sequence, 8);
        assert_eq!(world.movement_recoveries(), 1);
        world.step();
        assert_eq!(world.movement_recoveries(), 1);
    }
    #[test]
    fn terrain_players_pass_through_and_snapshots_follow_surface_height() {
        let a = [-24., -7.2, -24.];
        let b = [24., 7.2, -24.];
        let c = [24., 7.2, 24.];
        let d = [-24., -7.2, 24.];
        let bytes=serde_json::to_vec(&serde_json::json!({"schema":1,"source_origin":[0,0,0],"visual_sha256":vec![0;32],"triangles":[[a,c,b],[a,d,c]]})).unwrap();
        let mut world = World::with_terrain(crate::terrain::Terrain::decode(&bytes).unwrap());
        let a = world.join().unwrap();
        let b = world.join().unwrap();
        let mut crossed = false;
        for sequence in 1..=30 {
            world.input(b, moving(&world, sequence, [-1000, 0]));
            let s = world.step();
            for p in &s.players {
                // Independent perpendicular capsule-plane clearance on slope 0.3.
                let clearance = (p.y - 0.9 - p.xz[0] * 0.3 + 0.35) / 1.09_f32.sqrt() - 0.35;
                assert!((0.006..0.010).contains(&clearance), "{p:?}; {clearance}");
            }
            let first = s.players.iter().find(|p| p.id == a).unwrap();
            let second = s.players.iter().find(|p| p.id == b).unwrap();
            crossed |= (second.xz[0] - first.xz[0]).abs() < 0.1;
            if sequence == 30 {
                assert!(second.xz[0] < first.xz[0] - 2.9);
            }
        }
        assert!(crossed, "Players share terrain without blocking each other");
    }
    #[test]
    fn speed_diagonal_stale_timeout_and_bounds_are_server_owned() {
        let mut world = World::default();
        let a = world.join().unwrap();
        let b = world.join().unwrap();
        for sequence in 1..=30 {
            assert!(world.input(a, moving(&world, sequence, [1000, 1000])));
            assert!(world.input(b, moving(&world, sequence, [1000, 0])));
            // Even arbitrarily many accepted/replayed packets cannot run an extra step.
            assert!(!world.input(a, moving(&world, sequence, [-1000, 0])));
            world.step();
        }
        let snapshot = world.step();
        let diagonal = snapshot.players[0].xz;
        assert!((diagonal[0].hypot(diagonal[1]) - 5. * 31. / 30.).abs() < 0.001);
        let before = snapshot.players[1].xz;
        for _ in 0..30 {
            world.step();
        }
        let stopped = world.step().players[1].xz;
        for _ in 0..30 {
            world.step();
        }
        assert_eq!(stopped, world.step().players[1].xz);
        assert!(stopped[0] - before[0] < 2.);
        for seq in 31..1000 {
            world.input(a, moving(&world, seq, [1000, 1000]));
            world.step();
        }
        assert_eq!(world.step().players[0].xz, [WORLD_LIMIT; 2]);
    }
    #[test]
    fn capacity_disconnect_non_reused_ids_and_invalid_inputs() {
        let mut world = World::default();
        let first = world.join().unwrap();
        assert!(!world.input(first, moving(&world, 1, [1001, 0])));
        assert!(!world.input(999, moving(&world, 1, [0, 0])));
        for _ in 1..MAX_PLAYERS {
            world.join().unwrap();
        }
        assert!(world.join().is_none());
        world.leave(first);
        assert!(world.join().unwrap() > MAX_PLAYERS as u64);
        assert!(world.step().players.iter().all(|p| p.id != first));
    }

    #[test]
    fn players_can_overlap_and_pass_through_each_other() {
        let mut world = World::default();
        let a = world.join().unwrap();
        let b = world.join().unwrap();
        for sequence in 1..=12 {
            world.input(a, moving(&world, sequence, [1000, 0]));
            world.input(b, moving(&world, sequence, [-1000, 0]));
            let snapshot = world.step();
            if sequence == 6 {
                assert!((snapshot.players[0].xz[0] - snapshot.players[1].xz[0]).abs() < 0.00001);
            }
            if sequence == 12 {
                assert!((snapshot.players[0].xz[0] - 2.).abs() < 0.00001);
                assert!(snapshot.players[1].xz[0].abs() < 0.00001);
            }
        }
    }
    #[test]
    fn large_signed_origins_rebase_wire_frames_without_changing_authority_motion() {
        for sign in [-1., 1.] {
            let origin = GlobalPosition::new([
                sign * 1.0e9 + 0.01,
                sign * 1.0e9 + 0.02,
                sign * 1.0e9 - 0.03,
            ])
            .unwrap();
            let mut distant = World::default();
            let mut reference = World::default();
            assert!(distant.set_origin(origin));
            assert!(distant.set_replication_span(2.));
            assert!(reference.set_replication_span(2.));
            let id = distant.join().unwrap();
            let other = reference.join().unwrap();
            assert!(!distant.set_origin(origin));
            assert!(!distant.set_replication_span(4.));
            let anchor = LocalFrame::new(origin);
            let mut changes = 0;
            let mut last = origin.metres();
            for sequence in 1..=90 {
                distant.input(id, moving(&distant, sequence, [0, 1000]));
                reference.input(other, moving(&reference, sequence, [0, 1000]));
                let snapshot = distant.step();
                let expected = reference.step();
                if snapshot.origin != last {
                    changes += 1;
                    last = snapshot.origin;
                }
                let decoded =
                    crate::wire::Snapshot::decode(&crate::wire::encode(&snapshot).unwrap())
                        .unwrap();
                let local = decoded.projected(anchor).unwrap();
                let expected = expected.projected(reference.frame).unwrap();
                assert!((local.players[0].xz[1] - expected.players[0].xz[1]).abs() < 0.00002);
                let canon = distant.global_position(id).unwrap().metres();
                let received = decoded
                    .global_position(&decoded.players[0])
                    .unwrap()
                    .metres();
                for axis in 0..3 {
                    assert!((canon[axis] - received[axis]).abs() < 0.000002);
                }
                assert!(
                    anchor
                        .to_local(distant.global_position(id).unwrap())
                        .is_some()
                );
            }
            assert!(changes >= 5, "Actual replication frames must change");
            let key = distant.entity_key(id).unwrap();
            distant.leave(id);
            assert!(distant.entity_key(id).is_none());
            let replacement = distant.join().unwrap();
            assert_ne!(distant.entity_key(replacement).unwrap(), key);
        }
    }

    #[test]
    fn restart_epoch_rejects_stale_commands_even_when_entity_numbers_match() {
        let mut old = World::default();
        let old_id = old.join().unwrap();
        let stale = moving(&old, u64::MAX, [1000, 0]);
        let old_snapshot = old.step();
        let mut new = World::default();
        let new_id = new.join().unwrap();
        assert_eq!(new_id, old_id);
        assert_ne!(old.epoch(), new.epoch());
        assert!(!new.input(new_id, stale));
        assert!(new.input(new_id, moving(&new, 1, [0, 0])));
        assert_eq!(new.step().players[0].applied_sequence, 1);
        let welcome = crate::wire::Welcome {
            terrain_stream: false,
            id: new_id,
            epoch: new.epoch(),
            world: new.identity(),
            origin: new.origin(),
        };
        assert!(!welcome.accepts(&old_snapshot));
    }
}
