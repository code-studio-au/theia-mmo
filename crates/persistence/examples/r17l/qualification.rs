use super::*;
use std::env;
use theia_core::coordinates::GlobalPosition;

#[tokio::test]
#[ignore = "requires a disposable isolated PostgreSQL cluster and generated R17 fixtures"]
async fn qualification() -> Result<()> {
    let mode = env::var("R17L_MODE")?;
    let url = env::var("THEIA_TEST_DATABASE_URL")?;
    let realm = db::RealmId::parse(&env::var("R17L_REALM")?).unwrap();
    let old = Profile::read(Path::new(&env::var("R17L_OLD")?), false)?;
    let new = Profile::read(Path::new(&env::var("R17L_NEW")?), true)?;
    let mut c = connect(&url).await?;
    let mut store = db::Store::connect_loopback(&url, realm).await?;
    let rid = realm.value();
    let mut count = 0;
    let fixtures = std::fs::read_to_string(env::var("R17L_CASES")?)?;
    for (i, line) in fixtures.lines().enumerate() {
        let v: V = serde_json::from_str(line)?;
        let appearance: Appearance = serde_json::from_value(v["appearance"].clone())?;
        let home = Homeland::from_appearance(appearance);
        let j = Journal::restore_for(old.log.catalog(), &serde_json::to_vec(&v["journal"])?, home)
            .unwrap_or_else(|err| panic!("case {i} {err:?}"));
        let target = convert(&old, &new, &j, home).unwrap_or_else(|err| panic!("case {i} {err:?}"));
        let cases = target.quest_snapshots(new.log.catalog()).unwrap();
        for e in &cases {
            let status = j.progress(&e.quest).unwrap().status();
            assert_eq!(status == Status::Completed, e.status == Status::Completed);
            if status == Status::Ready {
                assert_eq!(e.status, Status::Ready)
            }
        }
        let name = format!(
            "Probe{}{}{}",
            (b'a' + (i / 676) as u8) as char,
            (b'a' + ((i / 26) % 26) as u8) as char,
            (b'a' + (i % 26) as u8) as char
        );
        let owner = store.resolve_owner("https://migration.test", &name).await?;
        let pos = GlobalPosition::new([5770.0, 44.54, 8518.0]).unwrap();
        let bag = serde_json::to_vec(&v["bag"])?;
        let total = v["xp"].as_i64().unwrap() as i32;
        let head = v["revision"].as_i64().unwrap();
        if mode == "seed" {
            let b = store
                .create_character_with_appearance(
                    owner,
                    old.world,
                    db::CharacterName::parse(&name).unwrap(),
                    pos,
                    appearance,
                )
                .await?
                .saved
                .binding;
            let id = b.character.value();
            let tx = c.transaction().await?;
            tx.execute("INSERT INTO theia.backpacks(realm_id,character_id,catalog_hash,revision,state,last_command) VALUES($1,$2,$3,$4,$5,$6)",&[&rid,&id,&&old.bag.hash()[..],&v["bag"]["revision"].as_i64().unwrap(),&bag,&vec![1u8;32]]).await?;
            tx.execute("INSERT INTO theia.progression(realm_id,character_id,world_id,profile_hash,revision,experience) VALUES($1,$2,$3,$4,1,$5)",&[&rid,&id,&&old.world[..],&&old.xp.hash()[..],&total]).await?;
            tx.execute("INSERT INTO theia.reward_claims(realm_id,character_id,world_id,profile_hash,claim_id,reward_id) VALUES($1,$2,$3,$4,$5,'theia.dev.first-training-kill')",&[&rid,&id,&&old.world[..],&&old.rewards.hash()[..],&Uuid::new_v4()]).await?;
            tx.execute("INSERT INTO theia.loot_rolls(realm_id,character_id,world_id,profile_hash,roll_key,victim_life,ticket,corpse_x,corpse_y,corpse_z) VALUES($1,$2,$3,$4,'fixture',$5,123,1,2,3)",&[&rid,&id,&&old.world[..],&&old.rewards.hash()[..],&vec![1u8;16]]).await?;
            tx.execute("INSERT INTO theia.experience_receipts(realm_id,character_id,world_id,profile_hash,event_id,creature_id,granted,revision,experience) VALUES($1,$2,$3,$4,$5,'theia.foe.enemy',25,1,$6)",&[&rid,&id,&&old.world[..],&&old.xp.hash()[..],&&Uuid::new_v4().as_bytes()[..],&total]).await?;
            tx.execute("INSERT INTO theia.quest_journal_heads(realm_id,character_id,world_id,catalog_hash,revision,state_hash) VALUES($1,$2,$3,$4,$5,$6)",&[&rid,&id,&&old.world[..],&&old.log.hash()[..],&head,&&old.state(&j)?[..]]).await?;
            for e in j.quest_snapshots(old.log.catalog()).unwrap() {
                let code: i16 = match e.status {
                    Status::Active => 0,
                    Status::Ready => 1,
                    Status::Completed => 2,
                };
                tx.execute("INSERT INTO theia.quest_journal_entries(realm_id,character_id,quest_id,definition_version,revision,status,state) VALUES($1,$2,$3,$4,$5,$6,$7)",&[&rid,&id,&e.quest.as_str(),&i64::from(e.definition_version),&(e.revision as i64),&code,&e.bytes]).await?;
            }
            tx.execute("INSERT INTO theia.quest_journal_events(realm_id,character_id,event_id,event_hash,journal_revision) VALUES($1,$2,$3,$4,1)",&[&rid,&id,&vec![1u8;16],&vec![1u8;32]]).await?;
            tx.execute("INSERT INTO theia.quest_journal_actions(realm_id,character_id,request_id,request_hash,quest_id,action,journal_revision,xp_granted) VALUES($1,$2,$3,$4,$5,1,1,0)",&[&rid,&id,&vec![2u8;16],&vec![2u8;32],&v["journal"]["quests"][0]["quest"].as_str().unwrap()]).await?;
            tx.commit().await?;
        } else {
            let p = if mode == "new" { &new } else { &old };
            let chars = store.list_characters(owner, p.world).await?;
            assert_eq!(chars.len(), 1);
            assert_eq!(chars[0].appearance, appearance);
            let b = db::Binding {
                owner,
                character: chars[0].id,
            };
            let profiles =
                db::GameplayProfiles::new(Some(p.bag.hash()), Some(p.xp.hash()), None, None)?
                    .with_quest_journal(p.log.hash())?;
            assert_eq!(
                store.check_gameplay_profiles(b, p.world, profiles).await?,
                db::ProfileCompatibility::Compatible
            );
            assert_eq!(
                store.select_character(b, p.world).await?.saved.position,
                pos
            );
            let xp = store.load_progression(b, p.world, &p.xp).await?;
            assert_eq!(xp.total(), total as u32);
            let loaded = store.load_inventory(b, p.world, &p.bag).await?;
            assert_eq!(serde_json::from_slice::<V>(&loaded.to_json())?, v["bag"]);
            let claims = store
                .list_quest_reward_claims_nearby(b, p.world, &p.rewards, pos)
                .await?;
            assert_eq!(claims.len(), 1);
            let loaded = store.load_quest_journal(b, p.world, &p.log).await?;
            let expected = if mode == "new" { &target } else { &j };
            assert_eq!(
                loaded.journal.snapshot(p.log.catalog()).unwrap(),
                expected.snapshot(p.log.catalog()).unwrap()
            );
            let rev = if mode == "new" {
                target.next_head_revision(head as u64).unwrap()
            } else {
                head as u64
            };
            assert_eq!(loaded.revision, rev);
        }
        count += 1;
    }
    let tx = c.transaction().await?;
    assert!(
        migrate(&tx, rid, &old, &new).await.is_err(),
        "active owner must exclude migration"
    );
    tx.rollback().await?;
    store.close().await?;
    if mode == "seed" {
        let tx = c.transaction().await?;
        tx.execute(
            "UPDATE theia.loot_rolls SET profile_hash=$2 WHERE realm_id=$1",
            &[&rid, &vec![0u8; 32]],
        )
        .await?;
        assert!(
            migrate(&tx, rid, &old, &new)
                .await
                .unwrap_err()
                .to_string()
                .contains("loot_rolls")
        );
        tx.rollback().await?;
    }
    if mode == "seed" {
        let tx = c.transaction().await?;
        tx.execute(
            "UPDATE theia.quest_journal_heads SET catalog_hash=$2 WHERE realm_id=$1 AND character_id=(SELECT character_id FROM theia.quest_journal_heads WHERE realm_id=$1 LIMIT 1)",
            &[&rid, &&new.log.hash()[..]],
        ).await?;
        assert_eq!(
            migrate(&tx, rid, &old, &new).await.unwrap_err().to_string(),
            "mixed profile versions"
        );
        tx.rollback().await?;
    }
    let path = std::path::PathBuf::from(env::var("R17L_CASES")?).with_extension("fingerprint");
    let observed = fingerprint(&c, rid).await?;
    if mode == "seed" {
        std::fs::write(path, observed)?;
    } else {
        assert_eq!(std::fs::read(path)?, observed);
    }
    println!("{mode} verified {count} characters");
    Ok(())
}
// Compare every unaffected persisted column across all five passes, including
// generated IDs, ownership, names, receipts, command versions and loot tickets.
async fn fingerprint(c: &Client, rid: Uuid) -> Result<[u8; 32]> {
    let mut digest = ring::digest::Context::new(&SHA256);
    for (table, skip) in [
        ("characters", ""),
        ("character_names", ""),
        ("backpacks", "catalog_hash"),
        ("progression", "profile_hash"),
        ("experience_receipts", "profile_hash"),
        ("loot_rolls", "profile_hash"),
        ("reward_claims", "profile_hash"),
        ("quest_journal_heads", "catalog_hash,revision,state_hash"),
        ("quest_journal_entries", "revision,state,status"),
        ("quest_journal_actions", ""),
        ("quest_journal_events", ""),
    ] {
        let sql = format!(
            "SELECT (to_jsonb(t) - string_to_array('{skip}',','))::text AS payload FROM theia.{table} t WHERE realm_id=$1 ORDER BY payload"
        );
        digest.update(table.as_bytes());
        for row in c.query(&sql, &[&rid]).await? {
            digest.update(row.get::<_, String>(0).as_bytes());
            digest.update(&[0]);
        }
    }
    Ok(digest.finish().as_ref().try_into()?)
}
