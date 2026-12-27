//! Own process because a preparation session may be installed only once.
use theia_core::preparation::{self, cached, hash};

#[test]
fn only_selected_rows_and_domains_are_reused() {
    let key = hash(&serde_json::to_vec(&("tile", 17)).unwrap());
    let bytes = serde_json::to_vec(&serde_json::json!({
        "binary": "server", "domain": "collision", "schema": 1,
        "rows": { (key): "[7,3,1]" }
    }))
    .unwrap();
    let pin = hash(&bytes);
    let files = [("collision".into(), (pin, bytes))].into();
    preparation::begin("server", Some(files)).unwrap();
    let query = |domain, n| {
        cached(domain, ("tile", n), || Ok::<_, &'static str>(vec![9])).unwrap()
    };
    assert_eq!(query("collision", 17), [7, 3, 1]);
    assert_eq!(query("collision", 18), [9]);
    assert_eq!(query("placement", 17), [9]);
    assert!(preparation::finish().unwrap().is_empty());
    assert_eq!(query("collision", 17), [9]);
}
