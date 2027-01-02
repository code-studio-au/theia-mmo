//! R17L roster restart probe. Run with the stress feature and an owned PostgreSQL fixture.
#[path = "../tests/support/mod.rs"]
mod support;
use theia_core::coordinates::GlobalPosition;
use theia_persistence::{Binding, CharacterId, Error, RealmId, Store, Worker};
use uuid::Uuid;
#[tokio::main]
async fn main() -> theia_persistence::Result<()> {
    let (url, mut admin, driver) = support::owned().await;
    let mode = std::env::args()
        .nth(1)
        .ok_or(Error::Invalid("Expected write or read"))?;
    let n: usize = std::env::args()
        .nth(2)
        .and_then(|n| n.parse().ok())
        .filter(|n| [32, 48, 64].contains(n) && *n <= theia_core::party::MAX_ACTORS)
        .ok_or(Error::Invalid(
            "Expected a stress build and 32, 48 or 64 characters",
        ))?;
    let realm = RealmId::new(Uuid::from_u128(70000 + n as u128)).unwrap();
    let world = [63; 32];
    let mut store = Store::connect_loopback(&url, realm).await?;
    let mut rows = Vec::new();
    for i in 0..n {
        let owner = store
            .resolve_owner(
                "http://127.0.0.1:40123/restart-fixture",
                &format!("synthetic-{n}-{i}"),
            )
            .await?;
        let binding = Binding {
            owner,
            character: CharacterId::new(Uuid::from_u128(80000 + 100 * n as u128 + i as u128))
                .unwrap(),
        };
        match mode.as_str() {
            "write" => rows.push(
                store
                    .seed(
                        binding,
                        world,
                        GlobalPosition::new([8060., -17., 8000.]).unwrap(),
                    )
                    .await?,
            ),
            "read" => {
                let r = store.load(binding, world).await?.unwrap();
                assert_eq!(r.sequence, 30);
                assert_eq!(
                    r.position,
                    GlobalPosition::new([8060. + i as f64, -17., 8030.]).unwrap()
                );
            }
            _ => return Err(Error::Invalid("Expected write or read")),
        }
    }
    if mode == "write" {
        let mut us = vec![];
        let (publisher, worker) = Worker::start(store);
        let mut status = worker.subscribe_status();
        for seq in 1..=30 {
            for (i, r) in rows.iter_mut().enumerate() {
                r.position =
                    GlobalPosition::new([8060. + i as f64, -17., 8000. + seq as f64]).unwrap();
                r.sequence = seq;
            }
            if seq == 1 {
                let transaction = admin.transaction().await?;
                transaction.query_one("SELECT character_id FROM theia.characters WHERE realm_id=$1 AND character_id=$2 FOR UPDATE",&[&realm.value(),&rows[0].binding.character.value()]).await?;
                publisher.publish(&rows[..1])?;
                let mut blocked = false;
                for _ in 0..80 {
                    transaction
                        .query_one("SELECT pg_stat_clear_snapshot()", &[])
                        .await?;
                    blocked=transaction.query_one("SELECT EXISTS(SELECT 1 FROM pg_stat_activity WHERE application_name='theia-development-persistence' AND wait_event_type='Lock')",&[]).await?.get(0);
                    if blocked {
                        break;
                    }
                    tokio::time::sleep(std::time::Duration::from_millis(2)).await;
                }
                assert!(blocked);
                for chunk in rows[1..].chunks(8) {
                    publisher.publish(chunk)?;
                }
                assert_eq!(worker.status().completed_generation, 0);
                transaction.commit().await?;
                let g = publisher.submissions();
                status
                    .wait_for(|s| s.completed_generation == g || s.failed)
                    .await
                    .unwrap();
                assert_eq!(worker.status().committed_records, n as u64);
                println!("row_lock_verified={n}");
            } else {
                let t = std::time::Instant::now();
                let g = publisher.publish(&rows)?;
                status
                    .wait_for(|s| s.completed_generation == g || s.failed)
                    .await
                    .unwrap();
                us.push(t.elapsed().as_micros());
                assert_eq!(worker.status().committed_records, n as u64 * seq);
            }
            tokio::time::sleep(std::time::Duration::from_millis(950)).await;
        }
        let done = worker.shutdown().await?;
        assert!(!done.failed && done.stale_records == 0 && done.committed_records == 30 * n as u64);
        us.sort();
        println!(
            "n={n} committed={} wave_p50_us={} wave_p95_us={} max_us={}",
            n * 30,
            us[14],
            us[27],
            us[28]
        );
    } else {
        store.close().await?;
        println!("verified_after_restart={n}");
    }
    drop(admin);
    driver.await.unwrap()?;
    Ok(())
}
