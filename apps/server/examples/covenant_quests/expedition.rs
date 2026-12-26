//! Enter the southern pier once, then use the exported roads, normal movement
//! commands, interaction checks and both lift operators for the two visits.
use super::*;
use theia_core::coordinates::GlobalPosition;

impl Game {
    async fn march(&mut self, target: [f64; 3]) -> Result<()> {
        let goal = GlobalPosition::new(target).ok_or("Invalid waypoint")?;
        let [x, _, z] = self.pos();
        let limit = ((x - target[0]).hypot(z - target[2]) * 18.) as usize + 300;
        for tick in 0..limit {
            self.world.poll_terrain();
            let current = self.world.global_position(self.actor).unwrap();
            if self.world.procedural().unwrap().patch(current).is_none() {
                tokio::time::sleep(std::time::Duration::from_millis(2)).await;
                continue;
            }
            if tick % 6 == 0 {
                self.ready()?;
            }
            let remaining = self.steer(goal, 0.35)?;
            self.step().await?;
            if remaining <= 0.35 {
                return Ok(());
            }
        }
        Err(format!("Blocked en route to {target:?} at {:?}", self.pos()).into())
    }

    async fn road(&mut self, name: &str, back: bool) -> Result<()> {
        let path = arr(&self.data["roads"])
            .iter()
            .find(|path| path["name"] == name)
            .ok_or("Missing Ashen road")?;
        let mut points: Vec<[f64; 3]> = serde_json::from_value(path["points"].clone())?;
        if name == "Ashen Landing" {
            // The first segment leads from the water to the purser.
            points.remove(0);
        }
        if back {
            points.reverse()
        }
        for point in points {
            self.march(point).await?;
        }
        println!("Walked {name} return={back} at {:?}", self.pos());
        Ok(())
    }

    async fn speak(&mut self, npc: &str, interaction: &str) -> Result<()> {
        self.open(npc).await?;
        self.interact(talk::Action::Choose(id(interaction))).await?;
        self.close().await?;
        println!("Used {interaction} at {:?}", self.pos());
        Ok(())
    }

    pub(super) async fn expeditions(&mut self) -> Result<()> {
        self.ready()?;
        let quests = self.data["quests"].clone();
        let [first, second] = arr(&quests) else {
            return Err("Expected two visits".into());
        };
        let catalog = self.journal.catalog();
        let locked = catalog.quest(&id(s(&second["id"]))).unwrap();
        assert!(self.j.offer(catalog, locked).is_none());
        assert!(
            self.j
                .propose_accept(catalog, locked.id(), locked.giver())
                .is_err()
        );
        // The only development reposition is arrival in the absence of the ship.
        let pier = arr(&self.data["roads"])
            .iter()
            .find(|p| p["name"] == "Ashen Landing")
            .unwrap();
        self.go_to_feet(serde_json::from_value(pier["points"][1].clone())?)
            .await?;
        self.data["walking"] = json!(true);
        for (i, q) in [first, second].into_iter().enumerate() {
            self.quest_command(q, Action::Accept).await?;
            self.road("Ashen Landing", false).await?;
            self.speak("theia.people.ashen-lower", "theia.ashen.lift.up")
                .await?;
            self.road("Ore lift approach", false).await?;
            if i == 0 {
                self.speak("theia.people.ashen-captain", "theia.ashen.watch.brief.say")
                    .await?;
            }
            self.road("Expedition trail", false).await?;
            let branch = if i == 0 {
                "Lookout trail"
            } else {
                "Quarry supply trail"
            };
            self.road(branch, false).await?;
            if i == 0 {
                self.speak("theia.people.ashen-scout", "theia.ashen.watch.observe.say")
                    .await?;
            } else {
                self.speak(
                    "theia.people.ashen-surveyor",
                    "theia.ashen.quarry.tally.say",
                )
                .await?;
                let ground = arr(&self.data["loot"]["rewards"])
                    .iter()
                    .find(|r| r["ground"]["quest"] == q["id"])
                    .unwrap();
                self.march(serde_json::from_value(
                    ground["ground"]["position"].clone(),
                )?)
                .await?;
                self.ground(q).await?;
                assert_eq!(
                    self.j.progress(&id(s(&q["id"]))).unwrap().status(),
                    Status::Active
                );
                self.read_document(&q["stages"][2]["objectives"][1]).await?;
            }
            self.road(branch, true).await?;
            self.road("Expedition trail", true).await?;
            if i == 0 {
                self.speak("theia.people.ashen-captain", "theia.ashen.watch.report.say")
                    .await?;
            }
            self.quest_command(q, Action::TurnIn).await?;
            self.road("Ore lift approach", true).await?;
            self.speak("theia.people.ashen-upper", "theia.ashen.lift.down")
                .await?;
            self.road("Ashen Landing", true).await?;
        }
        println!("Both visits complete with four lift crossings");
        Ok(())
    }
}
