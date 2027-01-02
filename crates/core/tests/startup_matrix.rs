//! Exercise real recorder output in a fresh process, like a server restart.
use std::{
    process::Command,
    sync::atomic::{AtomicUsize, Ordering},
};
use theia_core::preparation::{self, DOMAINS, cached, hash};

fn query(domain: &str, revision: u32, calls: &AtomicUsize) -> Vec<u32> {
    cached(domain, ("fixture-v1", domain, revision), || {
        calls.fetch_add(1, Ordering::Relaxed);
        Ok::<_, &'static str>(vec![domain.len() as u32, revision])
    })
    .unwrap()
}

#[test]
fn five_products_record_replay_and_invalidate_independently() {
    let calls = AtomicUsize::new(0);
    let build = hash(b"fixture binary");
    if let Some(path) = std::env::var_os("THEIA_TEST_REPLAY_MATRIX") {
        let bytes = std::fs::read(path).unwrap();
        let files: preparation::PinnedFiles = serde_json::from_slice(&bytes).unwrap();
        assert_eq!(files.len(), DOMAINS.len());
        for domain in DOMAINS {
            let mut bad = files.clone();
            bad.get_mut(domain).unwrap().1[0] ^= 1;
            assert!(preparation::begin(&build, Some(bad)).is_err());
            assert!(!preparation::active());
        }
        assert!(preparation::begin(&hash(b"other binary"), Some(files.clone())).is_err());
        preparation::begin(&build, Some(files)).unwrap();
        for changed in DOMAINS {
            calls.store(0, Ordering::Relaxed);
            for domain in DOMAINS {
                let revision = if domain == changed { 18 } else { 17 };
                assert_eq!(
                    query(domain, revision, &calls),
                    [domain.len() as u32, revision]
                );
                assert_eq!(
                    calls.load(Ordering::Relaxed),
                    usize::from(domain == changed)
                );
                calls.store(0, Ordering::Relaxed);
            }
        }
        assert!(preparation::finish().unwrap().is_empty());
        return;
    }

    preparation::begin(&build, None).unwrap();
    for domain in DOMAINS {
        assert_eq!(query(domain, 17, &calls), [domain.len() as u32, 17]);
    }
    assert_eq!(calls.load(Ordering::Relaxed), 5);
    let files: preparation::PinnedFiles = preparation::finish()
        .unwrap()
        .into_iter()
        .map(|(name, bytes)| (name, (hash(&bytes), bytes)))
        .collect();
    let path = std::env::temp_dir().join(format!("theia-matrix-{}.json", std::process::id()));
    serde_json::to_writer(std::fs::File::create_new(&path).unwrap(), &files).unwrap();
    let result = Command::new(std::env::current_exe().unwrap())
        .env("THEIA_TEST_REPLAY_MATRIX", &path)
        .arg("--nocapture")
        .status();
    std::fs::remove_file(path).unwrap();
    assert!(result.unwrap().success());
}
