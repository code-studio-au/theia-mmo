use super::*;

impl Game {
    pub(super) async fn quest_command(&mut self, q: &V, action: Action) -> Result<()> {
        let accept = action == Action::Accept;
        let qid = id(s(&q["id"]));
        let catalog = self.journal.catalog();
        let definition = catalog.quest(&qid).ok_or("Unknown quest")?;
        let npc = if accept {
            self.j
                .offer(catalog, definition)
                .ok_or("Missing quest offer")?
        } else {
            definition.turn_in()
        }
        .clone();
        println!("{action:?} {} at {}", s(&q["title"]), npc.as_str());
        let key = self.open(npc.as_str()).await?;
        let expected_revision = self.j.progress(&qid).map_or(0, |p| p.revision());
        self.seq += 1;
        let request = net::quest_journal_wire::Request {
            actor: self.key,
            profile_hash: self.journal.hash(),
            sequence: self.seq,
            npc: key,
            dialogue_revision: self.world.dialogue_view(self.actor).unwrap().revision,
            command: Command {
                request_id: NonZeroU128::new((1 << 96) + self.seq as u128).unwrap(),
                quest: qid.clone(),
                npc,
                expected_revision,
                action,
            },
        };
        let before = self.count("theia.dev.training-token");
        let xp0 = self.progress.total();
        let before_bag = self.bag.clone();
        self.router
            .command(&self.world, &request, &self.port)
            .map_err(|e| format!("{action:?} rejected {e:?}"))?;
        let xp = self.drain().await?;
        let r = self
            .router
            .take_reply(&self.world, &self.port)?
            .ok_or("missing receipt")?;
        if r.rejection.is_some() || r.sequence != self.seq || r.quest != qid {
            return Err(format!("bad receipt {r:?}").into());
        }
        self.close().await?;
        let status = self.j.progress(&qid).ok_or("no progress")?.status();
        if accept {
            if status == Status::Completed {
                return Err("already completed".into());
            }
        } else {
            let tokens = arr(&self.data["fixed"]["rewards"])
                .iter()
                .find(|r| r["quest"] == q["id"])
                .map_or(0, |r| r["grants"][0]["count"].as_u64().unwrap() as u32);
            if status != Status::Completed
                || xp
                    != (q["experience"].as_u64().unwrap() as u32)
                        .min(self.port.profile.profile().maximum_experience() - xp0)
                || self.progress.total() != xp0 + xp
                || self.count("theia.dev.training-token") != before + tokens
            {
                return Err(format!(
                    "invalid completion grant {status:?} {xp} XP, expected {} XP {tokens} tokens",
                    q["experience"]
                )
                .into());
            }
            for st in arr(&q["stages"]) {
                for o in arr(&st["objectives"]) {
                    if o["consume_on_turn_in"] == true {
                        let item = s(&o["item"]);
                        let count = before_bag
                            .slots()
                            .iter()
                            .flatten()
                            .filter(|p| p.item() == &id(item))
                            .map(|p| p.count())
                            .sum::<u32>();
                        let required = o["required"].as_u64().unwrap() as u32;
                        if self.count(item) + required != count {
                            return Err(format!("turn-in consumption mismatch {item}").into());
                        }
                        println!("Consumed {required} {item}, remaining {}", self.count(item));
                    }
                }
            }
            self.report.push(json!({"id":qid.as_str(),"title":q["title"],"status":"Completed","xp":xp,"tokens":tokens,"stages":arr(&q["stages"]).len(),"objectives":arr(&q["stages"]).iter().flat_map(|st|arr(&st["objectives"])).count(),"tick":self.world.completed_tick(),"journal_revision":self.head,"total_xp":self.progress.total()}));
            println!(
                "PASS {} (+{xp} XP +{tokens} tokens), {} XP",
                s(&q["title"]),
                self.progress.total()
            );
        }
        Ok(())
    }
    pub(super) async fn pickup(&mut self, claim: db::RewardClaim) -> Result<()> {
        let a = self
            .db
            .pickup_quest_reward(self.b, self.w, &self.rewards, claim.id, self.bag.revision())
            .await?;
        if a.replayed {
            return Err("unexpected pickup replay".into());
        }
        self.bag = a.bag;
        if let Some(j) = a.journal {
            self.j = j.journal;
            self.head = j.revision;
            self.publish(None)
        }
        println!("Picked up {:?}", claim.reward);
        Ok(())
    }
    pub(super) async fn ground(&mut self, q: &V) -> Result<()> {
        let loot = arr(&self.data["loot"]["rewards"])
            .iter()
            .find(|r| r["ground"]["quest"] == q["id"])
            .ok_or("no ground object")?
            .clone();
        let p = &loot["ground"]["position"];
        let [x, z] = point(p);
        if self.data["walking"] != true {
            self.go_to_feet([x, p[1].as_f64().unwrap(), z]).await?;
        }
        let pos =
            theia_core::coordinates::GlobalPosition::new([x, p[1].as_f64().unwrap(), z]).unwrap();
        if !self.world.ground_pickup_eligible(self.actor, pos) {
            return Err(format!("out of range at {:?}", self.pos()).into());
        }
        let claim = self
            .db
            .offer_reward(self.b, self.w, &self.rewards, &id(s(&loot["id"])))
            .await?;
        self.pickup(claim).await
    }
    pub(super) async fn complete(&mut self, q: &V) -> Result<()> {
        let qid = id(s(&q["id"]));
        if self.j.progress(&qid).is_none() {
            self.quest_command(q, Action::Accept).await?
        }
        for stage in arr(&q["stages"]) {
            let stage_id = id(s(&stage["id"]));
            let mut objs = arr(&stage["objectives"]).to_vec();
            if stage["completion"]["kind"] == "at_least" && std::env::args().any(|a| a == "--other")
            {
                objs.reverse();
            }
            for o in &objs {
                let p = self.j.progress(&qid).unwrap();
                if p.status() == Status::Ready || p.stage() != &stage_id {
                    break;
                }
                if p.count(&id(s(&o["id"]))).unwrap_or(0)
                    >= o["required"].as_u64().unwrap_or(1) as u32
                {
                    continue;
                }
                println!("  {}", o["label"]);
                match s(&o["kind"]) {
                    "npc_interaction" => {
                        println!("  dialogue {}", o["interaction"]);
                        self.open(s(&o["npc"])).await?;
                        let prefix = format!("{}.retry-", s(&o["id"]));
                        let retries: Vec<_> = arr(&self.data["dialogue"]["contacts"])
                            .iter()
                            .filter(|c| c["npc"] == o["npc"])
                            .flat_map(|c| arr(&c["nodes"]))
                            .flat_map(|n| arr(&n["choices"]))
                            .map(|a| s(&a["id"]))
                            .filter(|key| key.starts_with(&prefix))
                            .map(str::to_owned)
                            .collect();
                        for retry in retries {
                            self.interact(talk::Action::Choose(id(&retry))).await?;
                            self.close().await?;
                            let current = self.j.progress(&qid).unwrap();
                            assert_eq!(current.stage(), &stage_id);
                            assert_eq!(current.count(&id(s(&o["id"]))).unwrap_or(0), 0);
                            println!("Incorrect response left {retry} pending");
                            self.open(s(&o["npc"])).await?;
                        }
                        self.interact(talk::Action::Choose(id(s(&o["interaction"]))))
                            .await?;
                        self.close().await?;
                    }
                    "reach_area" => {
                        let area = arr(&self.data["areas"])
                            .iter()
                            .find(|a| a["id"] == o["area"])
                            .unwrap();
                        let [x, z] = point(&area["min"]);
                        let [xx, zz] = point(&area["max"]);
                        let center = [(x + xx) / 2., (z + zz) / 2.];
                        if s(&area["id"]).starts_with("theia.area.home.") {
                            let feet = (area["min"][1].as_f64().unwrap()
                                + area["max"][1].as_f64().unwrap())
                                / 2.;
                            self.go_to_feet([center[0], feet, center[1]]).await?;
                        } else {
                            self.go(center).await?;
                        }
                    }
                    "follow_npc" => self.follow(q, o).await?,
                    "kill" => self.hunt(q, o).await?,
                    "read_document" => self.read_document(o).await?,
                    "possess_item" => self.ground(q).await?,
                    other => return Err(format!("pending {other}").into()),
                }
            }
            let p = self.j.progress(&qid).unwrap();
            if p.status() == Status::Active && p.stage() == &stage_id {
                return Err(format!("stage incomplete {p:?}").into());
            }
        }
        if self.j.progress(&qid).unwrap().status() != Status::Ready {
            return Err("not ready".into());
        }
        self.quest_command(q, Action::TurnIn).await
    }
    pub(super) fn steer(
        &mut self,
        to: theia_core::coordinates::GlobalPosition,
        stop: f64,
    ) -> Result<f64> {
        let state = self.world.correction(self.actor).unwrap().state;
        let a = self.world.global_position(self.actor).unwrap();
        let [x, _, z] = a.metres();
        let [tx, _, tz] = to.metres();
        let dist = (x - tx).hypot(z - tz);
        let facing = theia_core::facing::Facing::towards(a, to).unwrap_or_else(|| {
            state
                .pose
                .facing
                .unwrap_or_else(|| theia_core::facing::Facing::from_radians(0.).unwrap())
        });
        let axes = if dist > stop {
            let scale = 1000. / dist;
            [
                ((tx - x) * scale).round() as i16,
                ((tz - z) * scale).round() as i16,
            ]
        } else {
            [0, 0]
        };
        let intent = net::wire::Intent {
            axes,
            facing: Some(facing),
            sprint: true,
            ..Default::default()
        };
        let packet = net::prediction_wire::Commands {
            epoch: self.world.epoch(),
            stream_epoch: state.input.stream_epoch,
            ready_sequence: state.ready_sequence,
            commands: vec![net::commands::Command {
                sequence: state.input.applied_sequence + 1,
                tick: state.input.tick + 1,
                intent,
            }],
        };
        if self.world.command(self.actor, &packet) != 1 {
            return Err(format!(
                "movement denied at {:?}, alive={}",
                self.pos(),
                self.world.player_alive(self.actor)
            )
            .into());
        }
        Ok(dist)
    }
    pub(super) async fn follow(&mut self, q: &V, o: &V) -> Result<()> {
        let npc = id(s(&o["npc"]));
        let quest = id(s(&q["id"]));
        let mut peak = 0f64;
        for tick in 0..2100 {
            if self.j.progress(&quest).unwrap().status() == Status::Ready {
                println!("Escort complete {tick} ticks; maximum gap {peak:.2} m");
                return Ok(());
            }
            let c = self
                .world
                .visible_contacts(self.actor)
                .into_iter()
                .find(|c| c.npc == npc)
                .ok_or("ranger missing")?;
            if tick % 12 == 0 {
                self.ready()?
            }
            let d = self.steer(c.guide.position, 1.35)?;
            peak = peak.max(d);
            if tick % 150 == 0 {
                println!(
                    "Escort {tick} ranger {:?} player {:?} gap {d:.2} {:?}",
                    c.guide.position.metres(),
                    self.pos(),
                    c.cue
                )
            }
            self.step().await?;
        }
        Err("escort timed out".into())
    }
    pub(super) async fn equip(&mut self) -> Result<()> {
        use theia_core::inventory::{EquipmentCommand, EquipmentOperation, ItemCommand};
        let op = ItemCommand::Equipment(EquipmentCommand {
            expected_revision: self.bag.revision(),
            operation: EquipmentOperation::Equip { from: 3 },
        });
        let a = self
            .db
            .mutate_items_with_quest_journal(self.b, self.w, &self.inventory, op, &self.journal)
            .await?;
        self.bag = a.bag;
        if let Some(j) = a.journal {
            self.j = j.journal;
            self.head = j.revision;
        }
        self.publish(None);
        println!("Equipped {:?}", self.bag.main_hand());
        Ok(())
    }
    pub(super) async fn play(&mut self) -> Result<()> {
        self.ready()?;
        self.equip().await?;
        self.step().await?;
        println!("Joined {} at {:?}", self.actor, self.pos());
        let quests = self.data["quests"].clone();

        let main = std::env::args().any(|a| a == "--main" || a.starts_with("--homeland="));
        // Do quiet errands before the battles. Accept the three overlapping
        // Millhaven hunts together, so they see the same kills and loot.
        const LOCAL: &[&str] = &[
            "theia.dev.quest-introduction",
            "theia.dev.quest-overlook",
            "theia.dev.quest-steward-delivery",
            "theia.dev.quest-meet-ranger",
            "theia.dev.quest-lost-compass",
            "theia.covenant.first-load",
            "theia.covenant.farm-lanes",
            "theia.covenant.at-the-crossing",
            "theia.covenant.three-books",
            "theia.covenant.work-yard",
            "theia.covenant.witness-copy",
            "theia.covenant.flour-mark",
            "theia.covenant.last-heat",
            "theia.covenant.hands-needed",
            "theia.covenant.empty-hooks",
            "theia.covenant.second-strike",
            "theia.covenant.jars-of-mint",
            "theia.covenant.press-day",
            "theia.covenant.before-dawn",
            "theia.covenant.high-haul",
            "theia.covenant.two-whistles",
            "theia.covenant.lamp-code",
            "theia.covenant.two-lights",
            "theia.covenant.one-warm-handle",
            "theia.dev.quest-follow-ranger",
            "theia.dev.quest-follow-up",
            "theia.covenant.the-quarry-bell",
            "theia.covenant.two-missing",
            "theia.dev.quest-wolf-pelts",
            "theia.dev.quest-roadside-orders",
            "theia.covenant.split-sacks",
            "theia.covenant.camp-bounty",
        ];
        let find = |key: &str| {
            arr(&quests)
                .iter()
                .find(|q| q["id"] == key)
                .ok_or_else(|| format!("missing job {key}"))
        };
        let mut route = Vec::new();
        if !main {
            for key in LOCAL {
                route.push(find(key)?);
            }
        }
        route.extend(
            arr(&quests)
                .iter()
                .filter(|q| !LOCAL.contains(&s(&q["id"]))),
        );
        for (i, q) in route.into_iter().enumerate() {
            let job = s(&q["id"]);
            let result: Result<()> = async {
                if job == "theia.dev.quest-follow-up" {
                    for k in [
                        job,
                        "theia.dev.quest-wolf-pelts",
                        "theia.dev.quest-roadside-orders",
                    ] {
                        self.quest_command(find(k)?, Action::Accept).await?
                    }
                }
                if matches!(
                    job,
                    "theia.dev.quest-wolf-pelts" | "theia.dev.quest-roadside-orders"
                ) {
                    for _ in 0..28 {
                        if (job == "theia.dev.quest-wolf-pelts"
                            && self.count("theia.dev.wolf-pelt") >= 3)
                            || (job == "theia.dev.quest-roadside-orders"
                                && self.count("theia.dev.roadside-orders") > 0)
                        {
                            break;
                        }
                        self.fight("wolf", self.hunting_ground(1200)?).await?;
                    }
                }
                self.complete(q).await
            }
            .await;
            if let Err(e) = result {
                println!("FAIL {i} {} {e:?}", q["title"]);
                self.report.push(json!({"id":q["id"],"title":q["title"],"status":"Failed","error":e.to_string()}));
            }
        }
        println!(
            "Finished {} kills, {} deaths, {} XP, {} ticks, {} completions",
            self.kills,
            self.deaths,
            self.progress.total(),
            self.world.completed_tick(),
            self.j
                .quests()
                .filter(|(_, p)| p.status() == Status::Completed)
                .count()
        );
        Ok(())
    }
    pub(super) async fn read_document(&mut self, o: &V) -> Result<()> {
        let document = id(s(&o["document"]));
        let item = self
            .documents
            .catalog()
            .document(&document)
            .ok_or("Unknown document")?
            .item();
        let slot = self
            .bag
            .slots()
            .iter()
            .position(|slot| slot.as_ref().is_some_and(|stack| stack.item() == item))
            .ok_or("Document missing from backpack")? as u8;
        let cmd = db::DocumentOpenCommand {
            request_id: NonZeroU128::new((1 << 90) + u128::from(self.head)).unwrap(),
            profile_hash: self.documents.hash(),
            document,
            expected_revision: self.bag.revision(),
            slot,
        };
        let a = self
            .db
            .open_quest_document(self.b, self.w, &self.journal, &cmd)
            .await?;
        if a.replayed {
            return Err("unexpected document replay".into());
        }
        self.j = a.journal;
        self.head = a.revision;
        self.publish(None);
        println!("Opened {} from backpack slot {}", o["document"], slot);
        Ok(())
    }
}
