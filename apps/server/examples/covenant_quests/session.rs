use super::*;

impl Game {
    pub(super) fn publish(&mut self, reply: Option<u64>) {
        let level = self
            .port
            .profile
            .profile()
            .progress(&self.progress)
            .unwrap()
            .level;
        net::development::observe_playthrough_character(
            &mut self.world,
            self.key,
            self.inventory.hash(),
            &self.bag,
            level,
        );
        self.obs.send_replace(pg::Observation {
            progress: Some(self.progress.clone()),
            journal: Some(pg::JournalObservation {
                catalog: self.journal.hash(),
                revision: self.head,
                journal: self.j.clone(),
                reply: reply.map(|sequence| pg::JournalReply {
                    sequence,
                    rejection: None,
                }),
            }),
            ..Default::default()
        });
    }
    pub(super) async fn drain(&mut self) -> Result<u32> {
        use pg::JournalOperation::*;
        let mut xp = 0;
        while let Ok(op) = self.rx.try_recv() {
            let pg::Input::Journal(i) = op else {
                return Err("unexpected operation".into());
            };
            let reply = matches!(i.operation, Command(_)).then_some(i.sequence);
            let a = match i.operation {
                Command(c) => {
                    self.db
                        .command_quest_journal(self.b, self.w, &self.journal, &self.progression, &c)
                        .await?
                }
                Event { id, event } => {
                    self.db
                        .record_quest_event(self.b, self.w, &self.journal, id, &event)
                        .await?
                }
                Areas { id, observation } => {
                    self.db
                        .record_reached_areas(self.b, self.w, &self.journal, id, &observation)
                        .await?
                }
                GroupKill { event, group } => {
                    self.kills += 1;
                    println!("Group kill {} group {group} {event:?}", self.kills);
                    self.db
                        .award_group_progression_and_quest_journal(
                            self.b,
                            self.w,
                            &self.progression,
                            &self.journal,
                            &event,
                            Some(group),
                        )
                        .await?
                }
                Kill(k) => {
                    self.kills += 1;
                    println!("Kill {} {k:?}", self.kills);
                    self.db
                        .award_progression_and_quest_journal(
                            self.b,
                            self.w,
                            &self.progression,
                            &self.journal,
                            &k,
                        )
                        .await?
                }
            };
            if let Some(b) = a.inventory {
                self.bag = b
            }
            self.head = a.revision;
            self.j = a.journal;
            if let Some(p) = a.experience {
                self.progress = p
            }
            xp += a.experience_granted;
            self.publish(reply);
        }
        Ok(xp)
    }
    pub(super) async fn step(&mut self) -> Result<()> {
        self.world.poll_terrain();
        self.world.step();
        let drops = self
            .world
            .reward_opportunities(self.world.combat_events())?;
        self.router
            .forward_kills(&self.world, self.world.combat_events(), &self.port)?;
        self.router.observe_follows(&mut self.world, &self.port)?;
        self.router.observe_areas(&self.world, &self.port)?;
        self.drain().await?;
        for fact in drops {
            if fact.actor == self.key {
                let claim = self
                    .db
                    .generate_quest_loot_for_kill(
                        self.b,
                        self.w,
                        &self.rewards,
                        &fact.reward,
                        &fact.event,
                        fact.position,
                    )
                    .await?;
                if claim.is_some() {
                    println!("Offered {}", fact.reward.as_str())
                }
            }
        }
        Ok(())
    }
    pub(super) fn pos(&self) -> [f64; 3] {
        self.world.global_position(self.actor).unwrap().metres()
    }
    pub(super) fn ready(&mut self) -> Result<()> {
        let p = self.world.global_position(self.actor).unwrap();
        let chunks = self
            .world
            .procedural()
            .unwrap()
            .patch(p)
            .ok_or("no patch")?
            .ids
            .iter()
            .map(|i| [i.x, i.z])
            .collect();
        let sequence = self
            .world
            .correction(self.actor)
            .unwrap()
            .state
            .ready_sequence
            + 1;
        let msg = net::wire::ChunkReady {
            version: net::wire::VERSION,
            epoch: self.world.epoch(),
            sequence,
            chunks,
        };
        if !self.world.client_ready(self.actor, &msg) {
            return Err("ready denied".into());
        }
        Ok(())
    }
    pub(super) async fn go(&mut self, [x, z]: [f64; 2]) -> Result<()> {
        self.travel([x, z], None).await
    }
    pub(super) async fn go_to_feet(&mut self, [x, y, z]: [f64; 3]) -> Result<()> {
        // Target the authored storey and require collision support there.
        // A column search from the sky would land above enclosed halls.
        self.travel([x, z], Some(y + f64::from(net::world::PAWN_Y)))
            .await
    }

    async fn travel(&mut self, [x, z]: [f64; 2], floor: Option<f64>) -> Result<()> {
        let near = |[a, y, b]: [f64; 3]| {
            (x - a).hypot(z - b) < 0.05 && floor.is_none_or(|h| (h - y).abs() < 1.5)
        };
        if self.data["walking"] == true {
            return Err(format!("Unexpected travel shortcut at {:?}", self.pos()).into());
        }
        if !near(self.pos()) {
            let p = theia_core::coordinates::GlobalPosition::new([x, floor.unwrap_or(0.), z])
                .ok_or("out of bounds")?;
            for _ in 0..4000 {
                self.world.poll_terrain_keeping(&[p])?;
                if let Some(patch) = self
                    .world
                    .procedural()
                    .unwrap()
                    .patches
                    .get(&procedural::owner(p).unwrap())
                {
                    if floor.is_none() && patch.try_spawn(x, z).is_none() {
                        return Err(format!("unsupported {x},{z}").into());
                    }
                    break;
                }
                std::thread::sleep(std::time::Duration::from_millis(1));
            }
            if floor.is_some() {
                self.world.enter_playthrough_floor(self.actor, p)?;
            } else if !self.world.teleport_development(self.actor, [x, z]) {
                return Err(format!("travel refused {x},{z}").into());
            }
            self.world.poll_terrain();
            if !near(self.pos()) {
                return Err(format!("travel failed {x},{z} at {:?}", self.pos()).into());
            }
            self.ready()?;
        }
        self.step().await?;
        Ok(())
    }
    pub(super) async fn interact(&mut self, action: talk::Action) -> Result<()> {
        // Dialogue can close on its own while the NPC is walking away.
        for _ in 0..4 {
            self.step().await?;
        }
        for _ in 0..32 {
            let view = self.world.dialogue_view(self.actor).unwrap();
            if matches!(action, talk::Action::Close) && view.open.is_none() {
                return Ok(());
            }
            let expected_revision = view.revision;
            self.talk += 1;
            match self.router.interact(
                &mut self.world,
                &talk::Request {
                    sequence: self.talk,
                    expected_revision,
                    action: action.clone(),
                },
                &self.port,
            ) {
                Ok(_) => {
                    self.drain().await?;
                    return Ok(());
                }
                Err(talk::Rejection::RateLimited) => self.step().await?,
                Err(e) => {
                    return Err(
                        format!("{action:?} refused {e:?} standing at {:?}", self.pos()).into(),
                    );
                }
            }
        }
        Err("dialogue busy".into())
    }
    pub(super) async fn close(&mut self) -> Result<()> {
        if self.world.dialogue_view(self.actor).unwrap().open.is_some() {
            self.interact(talk::Action::Close).await?
        }
        Ok(())
    }
    pub(super) async fn open(&mut self, npc: &str) -> Result<EntityKey> {
        self.close().await?;
        if let Some(contact) = self
            .world
            .visible_contacts(self.actor)
            .into_iter()
            .find(|c| c.npc == id(npc))
        {
            let [x, y, z] = contact.guide.position.metres();
            let [a, h, b] = self.pos();
            if (x - a).hypot(z - b) < 2.5 && (y - h).abs() < 1.5 {
                self.interact(talk::Action::Open(contact.guide.key)).await?;
                return Ok(contact.guide.key);
            }
        }
        let guide = self
            .contacts
            .iter()
            .find(|c| c.npc == id(npc))
            .ok_or("unknown npc")?
            .guide;
        let [x, y, z] = guide.position.metres();
        self.travel([x, z], Some(y)).await?;
        let target = self
            .world
            .visible_contacts(self.actor)
            .into_iter()
            .find(|c| c.npc == id(npc))
            .ok_or_else(|| format!("hidden {npc} at {:?}", self.pos()))?;
        self.interact(talk::Action::Open(target.guide.key)).await?;
        Ok(target.guide.key)
    }
    pub(super) fn count(&self, item: &str) -> u32 {
        self.bag
            .slots()
            .iter()
            .flatten()
            .filter(|p| p.item() == &id(item))
            .map(|p| p.count())
            .sum()
    }
}
