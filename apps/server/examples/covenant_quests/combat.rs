use super::*;

impl Game {
    // Legacy objectives have no area binding. Locate their hunting grounds
    // by stable encounter ID so a translated map uses the same quest route.
    pub(super) fn hunting_ground(&self, group: u32) -> Result<[f64; 2]> {
        let polygon = arr(&self.data["groups"])
            .iter()
            .find(|g| g["id"] == group && g["enabled"] == true)
            .and_then(|g| g["volume"]["polygon"].as_array())
            .filter(|p| p.len() >= 3)
            .ok_or_else(|| format!("missing active hunting ground {group}"))?;
        let mut center = [0.; 2];
        for vertex in polygon {
            for (i, value) in center.iter_mut().enumerate() {
                *value +=
                    vertex[i].as_f64().ok_or("invalid hunting ground")? / polygon.len() as f64;
            }
        }
        Ok(center)
    }

    pub(super) fn hp(&self) -> u32 {
        self.world.player_life_snapshot(self.actor).unwrap().health
    }
    pub(super) async fn loot(&mut self) -> Result<()> {
        let claims = self
            .db
            .list_quest_reward_claims_nearby(
                self.b,
                self.w,
                &self.rewards,
                self.world.global_position(self.actor).unwrap(),
            )
            .await?;
        for claim in claims {
            if let Some(source) = claim.corpse
                && claim.consumed_revision.is_none()
                && self
                    .world
                    .corpse_pickup_eligible(self.actor, self.rewards.hash(), source)
            {
                self.pickup(claim).await?;
            }
        }
        Ok(())
    }
    pub(super) async fn hunt(&mut self, q: &V, o: &V) -> Result<()> {
        let area = arr(&self.data["areas"])
            .iter()
            .find(|a| arr(&a["map_objectives"]).contains(&o["id"]));
        let (kind, center) = if let Some(a) = area {
            let [x, z] = point(&a["min"]);
            let [u, v] = point(&a["max"]);
            (
                match s(&o["creature"]) {
                    group if group.starts_with("theia.foe.group.") => group,
                    "theia.foe.enemy" => "enemy",
                    _ => "wolf",
                },
                [(x + u) / 2., (z + v) / 2.],
            )
        } else {
            match s(&q["id"]) {
                "theia.covenant.the-quarry-bell" => ("wolf", self.hunting_ground(1301)?),
                "theia.covenant.two-missing" => ("wolf", self.hunting_ground(1303)?),
                "theia.covenant.split-sacks" => ("guard", self.hunting_ground(61000)?),
                "theia.covenant.camp-bounty" => ("boss", self.hunting_ground(61000)?),
                _ => ("wolf", self.hunting_ground(1200)?),
            }
        };
        let qid = id(s(&q["id"]));
        let oid = id(s(&o["id"]));
        for _ in 0..=o["required"].as_u64().unwrap_or(1).max(8) {
            let p = self.j.progress(&qid).unwrap();
            if p.status() != Status::Active
                || p.count(&oid)
                    .is_none_or(|n| n >= o["required"].as_u64().unwrap() as u32)
            {
                return Ok(());
            }
            self.fight(kind, center).await?;
        }
        Err("kill objective stayed active".into())
    }
    pub(super) async fn fight(&mut self, kind: &str, center: [f64; 2]) -> Result<()> {
        for _ in 0..3 {
            if self.attempt_fight(kind, center).await? {
                return Ok(());
            }
        }
        Err(format!("three deaths fighting {kind}").into())
    }
    async fn attempt_fight(&mut self, kind: &str, center: [f64; 2]) -> Result<bool> {
        use net::targeting::Kind;
        let matches = |t: &net::targeting::Target| {
            let [x, _, z] = t.position.metres();
            if (x - center[0]).hypot(z - center[1]) > 65. {
                return false;
            }
            match kind {
                group if group.starts_with("theia.foe.group.") => {
                    let wanted = theia_core::quests::catalog::foe::group(&id(group))
                        .unwrap()
                        .get();
                    t.kind.enemy_group() == Some(wanted) && (wanted != 93030 || t.kind.boss())
                }
                "enemy" => matches!(t.kind, Kind::Enemy { .. }) && !t.kind.boss(),
                "boss" => t.kind.boss() && t.kind.enemy_group() == Some(61000),
                "guard" => matches!(
                    t.kind,
                    Kind::Enemy {
                        group: 61001..=61004,
                        ..
                    }
                ),
                _ => matches!(
                    t.kind,
                    Kind::DangerousWolf
                        | Kind::NeutralWolf
                        | Kind::VeteranDangerousWolf
                        | Kind::VeteranNeutralWolf
                ),
            }
        };
        self.go(center).await?;
        let mut target = None;
        for n in 0..1600 {
            if n % 10 == 0 {
                let [a, _, b] = self.pos();
                let candidates = self
                    .world
                    .targeting_snapshot(self.actor)
                    .ok_or("no targets")?
                    .targets;
                let health = self.world.combat_snapshot(self.actor).unwrap().targets;
                target = candidates
                    .into_iter()
                    .filter(|t| {
                        matches(t) && health.iter().any(|h| h.key == t.key && h.current > 0)
                    })
                    .min_by_key(|t| {
                        let [x, _, z] = t.position.metres();
                        ((x - a).hypot(z - b) * 100.) as i64
                    });
                if target.is_some() {
                    break;
                }
            }
            self.step().await?;
        }
        let t = target.ok_or_else(|| format!("no accessible {kind} at {center:?}"))?;
        let [x, _, z] = t.position.metres();
        println!(
            "Engaging {:?} at {x:.1} {z:.1} player hp {}",
            t.kind,
            self.hp()
        );
        let [a, _, b] = self.pos();
        if (a - x).hypot(b - z) > 12. {
            self.go([x, z + 4.]).await?
        }
        if !self.world.select_target(self.actor, Some(t.key)) {
            return Err("select target refused".into());
        }
        self.swings += 1;
        let attack = self.world.request_autoattack(
            self.actor,
            combat::autoattack::Request {
                epoch: self.world.epoch(),
                stream_epoch: self
                    .world
                    .correction(self.actor)
                    .unwrap()
                    .state
                    .input
                    .stream_epoch,
                sequence: self.swings,
                target: Some(t.key),
            },
        );
        println!("Autoattack {:?}", attack.outcome);
        let base = self.kills;
        let mut next_cast = 0;
        for i in 0..1800 {
            if !self.world.player_alive(self.actor) {
                self.deaths += 1;
                for _ in 0..600 {
                    self.step().await?;
                    if self.world.player_alive(self.actor) {
                        self.ready()?;
                        println!("Died fighting {kind}, respawned at {:?}", self.pos());
                        return Ok(false);
                    }
                }
                return Err("unable to respawn".into());
            }
            if self.kills > base {
                self.loot().await?;
                return Ok(true);
            }
            let snap = self.world.combat_snapshot(self.actor).ok_or("no combat")?;
            let h = snap
                .targets
                .iter()
                .find(|h| h.key == t.key)
                .ok_or("lost target")?;
            if i % 15 == 0 {
                self.ready()?
            }
            let d = self.steer(h.position, 1.65)?;
            if i % 180 == 0 {
                println!(
                    "Fight tick {i}, target hp {}, player hp {}, gap {d:.1}, phase {:?}",
                    h.current,
                    self.hp(),
                    self.world.autoattack_snapshot(self.actor).unwrap().phase
                )
            }
            if i >= next_cast && d < 2.8 {
                self.casts += 1;
                let cast = self.world.cast(
                    self.actor,
                    combat::Request {
                        epoch: self.world.epoch(),
                        sequence: self.casts,
                        ability: id("theia.dev.sword-slash"),
                        target: t.key,
                    },
                );
                if i < 60 || i % 150 == 0 {
                    println!("Strike {:?}", cast.reply.outcome)
                }
                next_cast = i + if matches!(
                    cast.reply.outcome,
                    combat::Outcome::Started { .. } | combat::Outcome::Queued { .. }
                ) {
                    94
                } else {
                    10
                };
            }
            self.step().await?;
        }
        Err("combat timeout".into())
    }
}
