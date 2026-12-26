//! A small catalogue with one event per quest isolates admission from travel and loot.
use theia_core::{
    content::ContentId,
    quests::{
        catalog::{Catalog, EventKey, Homeland},
        journal::{Error, Journal},
    },
};

const DATA: &[u8] = include_bytes!("fixtures/summons.json");

fn id(value: &str) -> ContentId {
    ContentId::new(value).unwrap()
}
fn finish(c: &Catalog, j: &Journal, key: &ContentId) -> Journal {
    let quest = c.quest(key).unwrap();
    let giver = j.offer(c, quest).unwrap();
    let active = j.propose_accept(c, key, giver).unwrap().journal;
    let ready = active
        .propose_trusted_event(c, &EventKey::Kill(id("wolf")))
        .unwrap()
        .journal;
    ready
        .propose_turn_in(c, key, quest.turn_in(), 2)
        .unwrap()
        .journal
}

#[test]
fn each_homeland_requires_its_own_finale_and_contact_then_unlocks_the_common_briefing() {
    let c = Catalog::from_json(DATA).unwrap();
    let summons = c.quest(&id("q035")).unwrap();
    let briefing = c.quest(&id("q036")).unwrap();
    for (n, race) in Homeland::COVENANT.into_iter().enumerate() {
        let own = summons.race_finale(race).unwrap();
        let other = Homeland::COVENANT[(n + 1) % 4];
        let wrong = summons.race_finale(other).unwrap();
        let contact = c.quest(own).unwrap().turn_in();
        let empty = Journal::from_progress_for(&c, vec![], Some(race)).unwrap();
        for locked in [&empty, &finish(&c, &empty, wrong)] {
            assert_eq!(locked.offer(&c, summons), None);
            assert_eq!(
                locked.propose_accept(&c, summons.id(), contact),
                Err(Error::Prerequisite)
            );
        }
        let eligible = finish(&c, &empty, own);
        assert_eq!(eligible.offer(&c, summons), Some(contact));
        assert!(eligible.progress(&id("q032")).is_none());
        assert_eq!(eligible.offer(&c, briefing), None);
        assert_eq!(
            eligible.propose_accept(&c, summons.id(), c.quest(wrong).unwrap().turn_in()),
            Err(Error::WrongNpc)
        );
        let active = eligible
            .propose_accept(&c, summons.id(), contact)
            .unwrap()
            .journal;
        assert_eq!(active.offer(&c, briefing), None);
        let completed = finish(&c, &eligible, summons.id());
        for journal in [&active, &completed] {
            let snapshot = journal.snapshot(&c).unwrap();
            assert_eq!(
                Journal::restore_for(&c, &snapshot, Some(race)).unwrap(),
                *journal
            );
            assert_eq!(
                Journal::restore_for(&c, &snapshot, Some(other)),
                Err(Error::Prerequisite)
            );
            assert_eq!(Journal::restore(&c, &snapshot), Err(Error::Prerequisite));
            assert_eq!(journal.offer(&c, summons), None);
        }
        assert_eq!(completed.offer(&c, briefing), Some(briefing.giver()));
        assert_eq!(
            completed.propose_accept(&c, summons.id(), contact),
            Err(Error::AlreadyAccepted)
        );
    }
}

#[test]
fn missing_race_fails_closed_and_ordinary_all_of_requirements_still_apply() {
    let mut raw: serde_json::Value = serde_json::from_slice(DATA).unwrap();
    raw["quests"][5]["prerequisites"] = serde_json::json!(["q032"]);
    let c = Catalog::from_json(&serde_json::to_vec(&raw).unwrap()).unwrap();
    let summons = c.quest(&id("q035")).unwrap();
    for race in [None, Some(Homeland::Human)] {
        let j = Journal::from_progress_for(&c, vec![], race).unwrap();
        let j = finish(&c, &j, &id("q031"));
        assert!(j.offer(&c, summons).is_none());
        let j = finish(&c, &j, &id("q032"));
        assert_eq!(j.offer(&c, summons).is_some(), race.is_some());
        assert_eq!(
            j.propose_accept(&c, summons.id(), summons.giver()).is_ok(),
            race.is_some()
        );
    }
}

#[test]
fn expedition_requires_a_saved_dominion_race_even_on_restore_and_recompile() {
    use theia_core::quests::catalog::{Alliance, registry::Registry};
    let mut raw: serde_json::Value = serde_json::from_slice(DATA).unwrap();
    raw["quests"][0]["alliance"] = "dominion".into();
    let parse = |v: &serde_json::Value| Catalog::from_json(&serde_json::to_vec(v).unwrap());
    assert!(parse(&raw).is_err());
    raw["schema"] = 7.into();
    for invalid in [serde_json::Value::Null, "unknown".into()] {
        let mut bad = raw.clone();
        bad["quests"][0]["alliance"] = invalid;
        assert!(parse(&bad).is_err());
    }
    let mut bad = raw.clone();
    bad["quests"][5]["alliance"] = "dominion".into();
    assert!(parse(&bad).is_err());

    let c = parse(&raw).unwrap();
    let key = id("q031");
    let q = c.quest(&key).unwrap();
    let summons = c.quest(&id("q035")).unwrap();
    let compiled = Registry::from_catalogues(&[&serde_json::to_vec(&raw).unwrap()])
        .unwrap()
        .compile_catalogue(&id("compiled"), 1, std::slice::from_ref(&key))
        .unwrap();
    assert_eq!(compiled.catalogue().schema(), 7);
    assert_eq!(
        compiled.catalogue().quest(&key).unwrap().alliance(),
        Some(Alliance::Dominion)
    );
    for race in Homeland::DOMINION {
        let j = Journal::from_progress_for(&c, vec![], Some(race)).unwrap();
        assert_eq!(j.offer(&c, q), Some(q.giver()));
        let finished = finish(&c, &j, &key);
        assert!(finished.offer(&c, summons).is_none());
        assert!(summons.acknowledgement(race).is_none());
        assert!(c.giver_for(summons, Some(race)).is_none());
        let saved = finished.snapshot(&c).unwrap();
        assert_eq!(
            Journal::restore_for(&c, &saved, Some(race)).unwrap(),
            finished
        );
        for other in Homeland::COVENANT.map(Some).into_iter().chain([None]) {
            let j = Journal::from_progress_for(&c, vec![], other).unwrap();
            assert!(j.offer(&c, q).is_none());
            assert_eq!(
                j.propose_accept(&c, &key, q.giver()),
                Err(Error::Prerequisite)
            );
            assert_eq!(
                Journal::restore_for(&c, &saved, other),
                Err(Error::Prerequisite)
            );
        }
    }
}
