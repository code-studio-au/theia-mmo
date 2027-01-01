//! P3-02. Offline rehearsal on a disposable loopback clone only.
use ring::digest::{SHA256, digest};
use serde_json::{Value as V, json};
use std::{collections::BTreeMap, path::Path};
use theia_core::{
    appearance::Appearance,
    content::ContentId,
    inventory::Bag,
    quests::{
        catalog::{Completion, EventKey, Homeland},
        journal::{Journal, QuestSnapshot, Status},
    },
};
use theia_persistence as db;
use tokio_postgres::{Client, Config, NoTls, Transaction, config::Host};
use uuid::Uuid;

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
// AccountService binds saves to terrain.source.identity(), shared by R17 and
// R17L. The network identity printed at startup includes gameplay settings.
const TERRAIN: &str = "82b1fdf6ec77eb117e91d190ecc35dc8a51b2acb720d5181c217e562102cc05d";
struct Profile {
    world: [u8; 32],
    bag: db::InventoryCatalog,
    xp: db::ProgressionCatalog,
    log: db::QuestJournalCatalog,
    rewards: db::RewardCatalog,
}
fn sha(bytes: &[u8]) -> [u8; 32] {
    digest(&SHA256, bytes).as_ref().try_into().unwrap()
}
fn hex(b: [u8; 32]) -> String {
    b.iter().map(|x| format!("{x:02x}")).collect()
}
impl Profile {
    fn read(root: &Path, target: bool) -> Result<Self> {
        let mut bytes = Vec::new();
        let mut read = |name: &str| -> Result<Vec<u8>> {
            let b = std::fs::read(root.join(format!("{name}.json")))?;
            bytes.extend((b.len() as u64).to_be_bytes());
            bytes.extend(&b);
            Ok(b)
        };
        let bag = db::InventoryCatalog::from_json(&read("items")?)?;
        let xp = db::ProgressionCatalog::from_json(&read("progression")?)?;
        let docs = db::DocumentCatalog::from_json(&read("documents")?, &bag)?;
        let log = db::QuestJournalCatalog::from_json_with_documents(
            &read("quest")?,
            Some(&read("quest_areas")?),
            &xp,
            &docs,
        )?
        .with_item_rewards(&read("quest_item_rewards")?, &bag)?;
        let rewards =
            db::RewardCatalog::from_json_with_quest_journal(&read("rewards")?, &bag, &log)?;
        let (id, pin) = if target {
            (
                TERRAIN,
                "1e1c7b30af50422f269a793f9d661183d95f3a0d423d411f459cfcc0cffae7ea",
            )
        } else {
            (
                TERRAIN,
                "d8544e892a6ea90bef7b09d91ba81a310ca4814fa03942ca39f29fd8be02e309",
            )
        };
        if hex(sha(&bytes)) != pin {
            return Err("unexpected R17 gameplay inputs".into());
        }
        let world = std::array::from_fn(|i| u8::from_str_radix(&id[i * 2..i * 2 + 2], 16).unwrap());
        Ok(Self {
            world,
            bag,
            xp,
            log,
            rewards,
        })
    }
    fn state(&self, j: &Journal) -> Result<[u8; 32]> {
        let mut b = b"theia-quest-journal-state-v1\0".to_vec();
        b.extend(self.log.hash());
        b.extend(
            j.snapshot(self.log.catalog())
                .map_err(|_| "invalid journal")?,
        );
        Ok(sha(&b))
    }
}

// Walk the new stage chain. Keep earned milestones, cap partial kills and
// grandfather new patrols only for characters already past the insertion.
fn convert(old: &Profile, new: &Profile, j: &Journal, home: Option<Homeland>) -> Result<Journal> {
    let mut data: V =
        serde_json::from_slice(&j.snapshot(old.log.catalog()).map_err(|_| "bad source")?)?;
    for q in data["quests"].as_array_mut().unwrap() {
        let id = ContentId::new(q["quest"].as_str().unwrap()).unwrap();
        let a = old
            .log
            .catalog()
            .quest(&id)
            .ok_or("missing source definition")?;
        let b = new
            .log
            .catalog()
            .quest(&id)
            .ok_or("missing target definition")?;
        let prior: BTreeMap<_, _> = a
            .stages()
            .flat_map(|s| s.objectives())
            .map(|o| (o.id(), o.required()))
            .collect();
        let counts: BTreeMap<_, _> = q["objectives"]
            .as_array()
            .unwrap()
            .iter()
            .map(|o| {
                (
                    o["objective"].as_str().unwrap(),
                    o["count"].as_u64().unwrap(),
                )
            })
            .collect();
        let mut out = Vec::new();
        let mut stage = Some(b.start_stage());
        let mut current = None;
        let mut last = None;
        let mut revision = 1 + u64::from(q["status"] == "completed");
        while let Some(k) = stage {
            let s = b.stage(k).ok_or("missing stage")?;
            last = Some(k);
            let mut done = 0;
            for o in s.objectives() {
                let required = u64::from(o.required());
                let count = if let Some(&n) = counts.get(o.id().as_str()) {
                    if n == u64::from(prior[o.id()]) {
                        required
                    } else {
                        n.min(required)
                    }
                } else if k.as_str().ends_with(".patrol") && matches!(o.event(), EventKey::Kill(_))
                {
                    if q["stage"] == s.next().ok_or("bad patrol")?.as_str() {
                        required
                    } else {
                        0
                    }
                } else {
                    return Err("unmapped objective".into());
                };
                done += usize::from(count == required);
                revision += if matches!(o.event(), EventKey::PossessItem(_)) {
                    u64::from(count > 0)
                } else {
                    count
                };
                out.push(json!({"objective":o.id().as_str(),"count":count}));
            }
            let need = match s.completion() {
                Completion::All => s.objectives().len(),
                Completion::Any => 1,
                Completion::AtLeast { count } => count as usize,
            };
            if done < need && current.is_none() {
                current = Some(k)
            }
            stage = s.next();
        }
        if b.has_possession_objectives() {
            revision = revision.max(q["revision"].as_u64().unwrap());
        }
        if current.is_some() && q["status"] != "active" {
            return Err("lost completion".into());
        }
        if current.is_none() && q["status"] == "active" {
            q["status"] = json!("ready");
        }
        q["revision"] = json!(revision);
        q["stage"] = json!(current.or(last).unwrap().as_str());
        q["objectives"] = V::Array(out);
    }
    Journal::restore_for(new.log.catalog(), &serde_json::to_vec(&data)?, home)
        .map_err(|_| "target journal rejected".into())
}

async fn migrate(tx: &Transaction<'_>, realm: Uuid, old: &Profile, new: &Profile) -> Result<usize> {
    tx.batch_execute("SET LOCAL lock_timeout='1s'; SET LOCAL statement_timeout='15s';SET LOCAL synchronous_commit=on").await?;
    let key = i64::from_be_bytes(sha(realm.as_bytes())[..8].try_into()?);
    if !tx
        .query_one("SELECT pg_try_advisory_xact_lock($1)", &[&key])
        .await?
        .get::<_, bool>(0)
    {
        return Err("realm busy".into());
    }
    let rows=tx.query("SELECT character_id,world_id,appearance FROM theia.characters WHERE realm_id=$1 ORDER BY character_id FOR UPDATE",&[&realm]).await?;
    let world = rows.first().ok_or("no characters")?.get::<_, Vec<u8>>(1);
    if world != old.world || world != new.world {
        return Err("unexpected authored terrain".into());
    }
    // Detect the saved version from catalogue bindings, including characters
    // without a journal. Never guess when two versions coexist.
    let mut version = None;
    for (table, column, from, to) in [
        (
            "quest_journal_heads",
            "catalog_hash",
            old.log.hash(),
            new.log.hash(),
        ),
        ("backpacks", "catalog_hash", old.bag.hash(), new.bag.hash()),
        (
            "reward_claims",
            "profile_hash",
            old.rewards.hash(),
            new.rewards.hash(),
        ),
        (
            "loot_rolls",
            "profile_hash",
            old.rewards.hash(),
            new.rewards.hash(),
        ),
    ] {
        if from == to {
            continue;
        }
        let query = format!("SELECT DISTINCT {column} FROM theia.{table} WHERE realm_id=$1");
        for row in tx.query(&query, &[&realm]).await? {
            let hash: Vec<u8> = row.try_get(0)?;
            if hash != from && hash != to {
                return Err(format!("unrecognized binding in {table}").into());
            }
            let needs_update = hash == from;
            if version
                .replace(needs_update)
                .is_some_and(|v| v != needs_update)
            {
                return Err("mixed profile versions".into());
            }
        }
    }
    let change = version.unwrap_or(false);
    let source = if change { old } else { new };
    if old.xp.hash() != new.xp.hash() {
        return Err("XP policy changed".into());
    }
    for table in [
        "quest_objectives",
        "quest_lifecycles",
        "quest_kill_receipts",
        "quest_lifecycle_kills",
    ] {
        if !tx
            .query(
                &format!("SELECT 1 FROM theia.{table} WHERE realm_id=$1 LIMIT 1"),
                &[&realm],
            )
            .await?
            .is_empty()
        {
            return Err("legacy quest data needs separate review".into());
        }
    }

    for row in &rows {
        if row.get::<_, Vec<u8>>(1) != world {
            return Err("mixed worlds".into());
        }
        let id = row.get::<_, Uuid>(0);
        let home = Homeland::from_appearance(Appearance::from_bytes(row.get::<_, Vec<u8>>(2))?);
        if let Some(b)=tx.query_opt("SELECT catalog_hash,revision,state FROM theia.backpacks WHERE realm_id=$1 AND character_id=$2 FOR UPDATE",&[&realm,&id]).await?{
 let data=b.get::<_,Vec<u8>>(2);
 if b.get::<_,Vec<u8>>(0)!=source.bag.hash(){return Err("unknown inventory".into())}
 for p in [source,new]{
 let bag=Bag::from_json(p.bag.catalog(),&data).map_err(|_|"invalid inventory")?;
 if bag.revision()!=b.get::<_,i64>(1) as u64{return Err("invalid inventory revision".into())}
 }
 if change{tx.execute("UPDATE theia.backpacks SET catalog_hash=$3 WHERE realm_id=$1 AND character_id=$2",&[&realm,&id,&&new.bag.hash()[..]]).await?;}
 }
        if let Some(h)=tx.query_opt("SELECT world_id,catalog_hash,revision,state_hash FROM theia.quest_journal_heads WHERE realm_id=$1 AND character_id=$2 FOR UPDATE",&[&realm,&id]).await?{
 if h.get::<_,Vec<u8>>(0)!=world || h.get::<_,Vec<u8>>(1)!=source.log.hash(){return Err("journal binding mismatch".into())}
 let head=h.get::<_,i64>(2);
 let mut snaps=vec![];
 for e in tx.query("SELECT quest_id,definition_version,revision,status,state FROM theia.quest_journal_entries WHERE realm_id=$1 AND character_id=$2 ORDER BY quest_id FOR UPDATE",&[&realm,&id]).await?{
 let revision=e.get::<_,i64>(2);
 if revision<=0 || revision>head{return Err("invalid entry revision".into())}
 snaps.push(QuestSnapshot{quest:ContentId::new(&e.get::<_,String>(0)).ok_or("unknown quest")?,definition_version:e.get::<_,i64>(1).try_into()?,revision:revision as u64,status:match e.get::<_,i16>(3){0=>Status::Active,1=>Status::Ready,2=>Status::Completed,_=>return Err("bad status".into())},bytes:e.get(4)});
 }
 let j=Journal::restore_quests_for(source.log.catalog(),&snaps,home).map_err(|_|"invalid source journal")?;
 if h.get::<_,Vec<u8>>(3)!=source.state(&j)?{return Err("invalid source state hash".into())}
 if change{
 let next=convert(old,new,&j,home)?;
 let rev=i64::try_from(next.next_head_revision(head.try_into()?).map_err(|_|"revision overflow")?)?;
 for e in next.quest_snapshots(new.log.catalog()).map_err(|_|"invalid output")?{
 let code:i16=match e.status{Status::Active=>0,Status::Ready=>1,Status::Completed=>2};
 if tx.execute("UPDATE theia.quest_journal_entries SET revision=$4,status=$5,state=$6 WHERE realm_id=$1 AND character_id=$2 AND quest_id=$3",&[&realm,&id,&e.quest.as_str(),&(e.revision as i64),&code,&e.bytes]).await?!=1{return Err("entry missing".into())}
 }
 tx.execute("UPDATE theia.quest_journal_heads SET world_id=$3,catalog_hash=$4,revision=$5,state_hash=$6 WHERE realm_id=$1 AND character_id=$2",&[&realm,&id,&&new.world[..],&&new.log.hash()[..],&rev,&&new.state(&next)?[..]]).await?;
 }
 }
    }
    // Preserve claim identities, loot tickets, consumed flags, XP and event receipts.
    for (table, from, to) in [
        ("progression", source.xp.hash(), new.xp.hash()),
        ("experience_receipts", source.xp.hash(), new.xp.hash()),
        ("reward_claims", source.rewards.hash(), new.rewards.hash()),
        ("loot_rolls", source.rewards.hash(), new.rewards.hash()),
    ] {
        let sql = format!(
            "SELECT 1 FROM theia.{table} WHERE realm_id=$1 AND (world_id<>$2 OR profile_hash<>$3) LIMIT 1"
        );
        if !tx
            .query(&sql, &[&realm, &world, &&from[..]])
            .await?
            .is_empty()
        {
            return Err(format!("unexpected binding in {table}").into());
        }
        if change {
            tx.execute(
                &format!("UPDATE theia.{table} SET world_id=$2,profile_hash=$3 WHERE realm_id=$1"),
                &[&realm, &&new.world[..], &&to[..]],
            )
            .await?;
        }
    }
    if !tx
        .query(
            "SELECT 1 FROM theia.progression WHERE realm_id=$1 AND experience>9650 LIMIT 1",
            &[&realm],
        )
        .await?
        .is_empty()
    {
        return Err("XP exceeds R17 cap".into());
    }
    Ok(if change { rows.len() } else { 0 })
}
async fn connect(url: &str) -> Result<Client> {
    let config = url.parse::<Config>()?;
    if !matches!(config.get_hosts(),[Host::Tcp(h)] if h=="127.0.0.1")
        || !config.get_hostaddrs().is_empty()
    {
        return Err("use a numeric loopback clone".into());
    }
    let (c, driver) = config.connect(NoTls).await?;
    tokio::spawn(driver);
    Ok(c)
}
#[tokio::main(flavor = "current_thread")]
async fn main() -> Result<()> {
    let args: Vec<_> = std::env::args().collect();
    if args.len() != 5 || !matches!(args[1].as_str(), "check" | "apply-clone") {
        return Err("expected check|apply-clone REALM_UUID R17_GAMEPLAY R17L_GAMEPLAY".into());
    }
    let realm = Uuid::parse_str(&args[2])?;
    let old = Profile::read(Path::new(&args[3]), false)?;
    let new = Profile::read(Path::new(&args[4]), true)?;
    let mut c = connect(&std::env::var("THEIA_TEST_DATABASE_URL")?).await?;
    let tx = c
        .build_transaction()
        .isolation_level(tokio_postgres::IsolationLevel::Serializable)
        .start()
        .await?;
    let count = migrate(&tx, realm, &old, &new).await?;
    if args[1] == "apply-clone" {
        tx.commit().await?;
    } else {
        tx.rollback().await?;
    }
    println!("{} characters changed={} ", args[1], count);
    Ok(())
}

#[cfg(test)]
#[path = "r17l/qualification.rs"]
mod qualification;
