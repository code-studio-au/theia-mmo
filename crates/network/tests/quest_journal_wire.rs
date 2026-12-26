//! Codec-only synthetic journals. No actor entitlement, SQL or encrypted runtime.
use serde_json::json;
use theia_core::{
    content::ContentId,
    identity::{EntityId, EntityKey, WorldEpoch},
    quests::{
        catalog::{EventKey, MAX_QUESTS, MAX_TOTAL_OBJECTIVES},
        journal::{Journal, MAX_ACTIVE_QUESTS, MAX_JOURNAL_BYTES, Progress, Status},
    },
};
use theia_network::{
    quest_journal::Profile,
    quest_journal_wire::{HEADER_BYTES, MAX_STATE_BYTES, State},
};
const DATA: &[u8] = include_bytes!("../../../content/quests/development-journal.json");
const XP: &[u8] = include_bytes!("../../../content/gameplay/development-progression.json");
fn id(s: &str) -> ContentId {
    ContentId::new(s).unwrap()
}
fn actor() -> EntityKey {
    EntityKey {
        epoch: WorldEpoch::new(91).unwrap(),
        entity: EntityId::new(7).unwrap(),
    }
}
fn profile() -> Profile {
    Profile::from_json(
        DATA,
        &theia_network::progression_wire::Profile::from_json(XP).unwrap(),
    )
    .unwrap()
}
fn state(profile: &Profile, revision: u64, journal: Journal) -> State {
    State {
        actor: actor(),
        profile_hash: profile.hash(),
        revision,
        journal,
    }
}
fn event(name: &str) -> EventKey {
    EventKey::NpcInteraction {
        npc: id("theia.dev.guide"),
        interaction: id(&format!("theia.dev.interaction.{name}")),
    }
}
fn states(p: &Profile) -> Vec<State> {
    let c = p.catalog();
    let guide = id("theia.dev.guide");
    let first = id("theia.dev.quest-introduction");
    let mut out = vec![state(p, 0, Journal::default())];
    let mut j = Journal::default()
        .propose_accept(c, &first, &guide)
        .unwrap()
        .journal;
    out.push(state(p, 1, j.clone()));
    for (n, action) in [(2, "road"), (3, "supplies"), (4, "report")] {
        j = j.propose_trusted_event(c, &event(action)).unwrap().journal;
        out.push(state(p, n, j.clone()));
    }
    j = j.propose_turn_in(c, &first, &guide, 4).unwrap().journal;
    out.push(state(p, 5, j.clone()));
    j = j
        .propose_accept(c, &id("theia.dev.quest-follow-up"), &guide)
        .unwrap()
        .journal;
    out.push(state(p, 6, j));
    out
}
#[test]
fn compact_round_trip_preserves_every_stage_and_accepts_coalesced_and_noop_heads() {
    let p = profile();
    let all = states(&p);
    for (n, s) in all.iter().enumerate() {
        let bytes = s.encode(&p).unwrap();
        assert!(bytes.len() <= MAX_STATE_BYTES);
        let decoded = State::decode(&bytes, &p).unwrap();
        assert_eq!(&decoded, s);
        decoded
            .validate_successor(&p, actor(), n.checked_sub(1).map(|i| &all[i]))
            .unwrap();
    }
    all.last()
        .unwrap()
        .validate_successor(&p, actor(), Some(&all[1]))
        .unwrap();
    let mut noop = all.last().unwrap().clone();
    noop.revision += 1;
    noop.validate_successor(&p, actor(), all.last()).unwrap();
}
#[test]
fn malformed_noncanonical_truncated_and_foreign_frames_refuse() {
    let p = profile();
    let all = states(&p);
    let encoded = all[1].encode(&p).unwrap();
    for n in 0..encoded.len() {
        assert!(State::decode(&encoded[..n], &p).is_err(), "prefix {n}");
    }
    let mut extra = encoded.clone();
    extra.push(0);
    assert!(State::decode(&extra, &p).is_err());
    for (at, value) in [
        (0, b'X'),
        (60, (MAX_QUESTS + 1) as u8),
        (61, 255),
        (70, 0),
        (71, 255),
        (72, 255),
    ] {
        let mut bad = encoded.clone();
        bad[at] = value;
        assert!(State::decode(&bad, &p).is_err(), "offset {at}");
    }
    for range in [4..12, 12..20, 20..52, 52..60, 62..70] {
        let mut bad = encoded.clone();
        bad[range].fill(0);
        assert!(State::decode(&bad, &p).is_err());
    }
    let mut future = encoded.clone();
    future[74] = 1; // A later-stage objective must remain zero.
    future[62..70].copy_from_slice(&2u64.to_le_bytes());
    future[52..60].copy_from_slice(&2u64.to_le_bytes());
    assert!(State::decode(&future, &p).is_err());
    assert!(State::decode(&vec![0; MAX_STATE_BYTES + 1], &p).is_err());
    let mut changed = DATA.to_vec();
    changed.push(b' ');
    let other = Profile::from_json(
        &changed,
        &theia_network::progression_wire::Profile::from_json(XP).unwrap(),
    )
    .unwrap();
    assert!(State::decode(&encoded, &other).is_err());
    let mut two = all.last().unwrap().encode(&p).unwrap();
    let first_index = usize::from(two[HEADER_BYTES]);
    let first = p.catalog().quests().nth(first_index).unwrap();
    let next = HEADER_BYTES + 11 + first.stages().map(|s| s.objectives().len()).sum::<usize>();
    two[next] = two[HEADER_BYTES];
    assert!(State::decode(&two, &p).is_err());
}
#[test]
fn valid_but_regressed_missing_completed_or_conflicting_states_refuse() {
    let p = profile();
    let all = states(&p);
    assert!(
        all[2]
            .validate_successor(&p, actor(), Some(&all[3]))
            .is_err()
    );
    let mut conflicting = all[2].clone();
    conflicting.revision = all[1].revision;
    assert!(
        conflicting
            .validate_successor(&p, actor(), Some(&all[1]))
            .is_err()
    );
    let mut missing = all[0].clone();
    missing.revision = 100;
    assert!(
        missing
            .validate_successor(&p, actor(), Some(&all[5]))
            .is_err()
    );
    let mut rewind = all[4].clone();
    rewind.revision = 100;
    assert!(
        rewind
            .validate_successor(&p, actor(), Some(&all[5]))
            .is_err()
    );
    let mut wrong = actor();
    wrong.entity = EntityId::new(8).unwrap();
    assert!(all[1].validate_successor(&p, wrong, None).is_err());
}
#[test]
fn maximum_history_roundtrips_persistent_snapshots_and_reliable_renet_event() {
    use theia_network::renet_transport::{EVENT_CHANNEL, connection_config};
    // Force the longest legal stable IDs and fill every objective slot.
    let mut quests = Vec::new();
    for q in 0..MAX_QUESTS {
        // Distribute slots round-robin, including when the limits divide evenly.
        let count = (q..MAX_TOTAL_OBJECTIVES).step_by(MAX_QUESTS).count();
        let objectives: Vec<_> = (0..count)
            .map(|o| {
                json!({
                    "id": format!("o{:095}",q * 8 + o), "label":"Kill",
                    "kind":"kill","creature":format!("c{o}"),"required":1
                })
            })
            .collect();
        let stage = format!("s{q:095}");
        quests.push(json!({
            "id":format!("q{q:095}"),"version":1,"title":"Quest","description":"Test.",
            "prerequisites":[],"giver":"guide","turn_in":"guide","repeat_policy":"once",
            "credit_scope":"character","experience":0,"start_stage":stage,
            "stages":[{"id":stage,"completion":{"kind":"all"},"objectives":objectives}]
        }));
    }
    let bytes = serde_json::to_vec(
        &json!({"schema":1,"id":"maximum-fixture","revision":1,"quests":quests}),
    )
    .unwrap();
    let xp = theia_network::progression_wire::Profile::from_json(XP).unwrap();
    let p = Profile::from_json(&bytes, &xp).unwrap();
    let mut entries = Vec::new();
    for (n, definition) in p.catalog().quests().enumerate() {
        let complete = n < MAX_QUESTS - MAX_ACTIVE_QUESTS;
        let counts: Vec<_> = definition
            .stages()
            .flat_map(|s| s.objectives())
            .map(|o| (o.id().clone(), u32::from(complete)))
            .collect();
        let progress = Progress::from_parts(
            definition,
            if complete { 2 + counts.len() as u64 } else { 1 },
            if complete {
                Status::Completed
            } else {
                Status::Active
            },
            definition.start_stage().clone(),
            counts,
        )
        .unwrap();
        entries.push((definition.id().clone(), progress));
    }
    let s = state(
        &p,
        100,
        Journal::from_progress(p.catalog(), entries).unwrap(),
    );
    let snapshot = s.journal.snapshot(p.catalog()).unwrap();
    assert!(snapshot.len() > 64 * 1024 && snapshot.len() <= MAX_JOURNAL_BYTES);
    assert_eq!(Journal::restore(p.catalog(), &snapshot).unwrap(), s.journal);
    let rows = s.journal.quest_snapshots(p.catalog()).unwrap();
    assert_eq!(rows.len(), MAX_QUESTS);
    assert!(rows.iter().all(|row| row.bytes.len() <= 64 * 1024));
    assert_eq!(
        Journal::restore_quests(p.catalog(), &rows).unwrap(),
        s.journal
    );

    let frame = s.encode(&p).unwrap();
    assert_eq!(frame.len(), MAX_STATE_BYTES - 1);
    assert_eq!(MAX_STATE_BYTES, 3030);
    // A maximum journal exceeds the 2400-byte tick allowance. Reverse the
    // fragments within each tick and verify that no partial state is delivered.
    let mut server = renet::RenetServer::new(connection_config());
    let mut client = server.new_local_client(1);
    assert!(server.can_send_message(1, EVENT_CHANNEL, frame.len()));
    server.send_message(1, EVENT_CHANNEL, frame.clone());
    for tick in 0..2 {
        if tick > 0 {
            assert!(client.receive_message(EVENT_CHANNEL).is_none());
            server.update(std::time::Duration::from_millis(33));
        }
        let packets = server.get_packets_to_send(1).unwrap();
        assert!(!packets.is_empty());
        for packet in packets.into_iter().rev() {
            assert!(client.receive_message(EVENT_CHANNEL).is_none());
            client.process_packet(&packet);
        }
    }
    let received = client.receive_message(EVENT_CHANNEL).unwrap();
    assert_eq!(&received[..], frame);
    assert_eq!(State::decode(&received, &p).unwrap(), s);
}

#[test]
fn ready_and_completed_quests_cannot_gain_partial_counts_after_they_freeze() {
    let mut data: serde_json::Value = serde_json::from_slice(DATA).unwrap();
    data["quests"][1]["stages"][0]["completion"] = json!({"kind":"any"});
    let xp = theia_network::progression_wire::Profile::from_json(XP).unwrap();
    let p = Profile::from_json(&serde_json::to_vec(&data).unwrap(), &xp).unwrap();
    let base = states(&p).pop().unwrap();
    let ready = state(
        &p,
        7,
        base.journal
            .propose_trusted_event(p.catalog(), &event("training"))
            .unwrap()
            .journal,
    );
    let quest = id("theia.dev.quest-follow-up");
    let completed = state(
        &p,
        8,
        ready
            .journal
            .propose_turn_in(p.catalog(), &quest, &id("theia.dev.guide"), 2)
            .unwrap()
            .journal,
    );
    for before in [ready, completed] {
        let definition = p.catalog().quest(&quest).unwrap();
        let prior = before.journal.progress(&quest).unwrap();
        let counts = definition
            .stages()
            .flat_map(|s| s.objectives())
            .map(|o| {
                (
                    o.id().clone(),
                    prior.count(o.id()).unwrap()
                        + u32::from(matches!(o.event(), EventKey::Kill(_))),
                )
            })
            .collect();
        let forged = Progress::from_parts(
            definition,
            prior.revision() + 1,
            prior.status(),
            prior.stage().clone(),
            counts,
        )
        .unwrap();
        let entries = before
            .journal
            .quests()
            .map(|(id, q)| {
                (
                    id.clone(),
                    if id == &quest {
                        forged.clone()
                    } else {
                        q.clone()
                    },
                )
            })
            .collect();
        let after = state(
            &p,
            before.revision + 1,
            Journal::from_progress(p.catalog(), entries).unwrap(),
        );
        State::decode(&after.encode(&p).unwrap(), &p).unwrap();
        assert!(
            after
                .validate_successor(&p, actor(), Some(&before))
                .is_err()
        );
    }
}

fn action_request(
    p: &Profile,
    action: theia_core::quests::journal::Action,
) -> theia_network::quest_journal_wire::Request {
    use theia_core::quests::journal::{Action, Command};
    theia_network::quest_journal_wire::Request {
        actor: actor(),
        profile_hash: p.hash(),
        sequence: 1,
        npc: EntityKey {
            epoch: actor().epoch,
            entity: EntityId::new(8).unwrap(),
        },
        dialogue_revision: 1,
        command: Command {
            request_id: std::num::NonZeroU128::new(55).unwrap(),
            quest: id("theia.dev.quest-introduction"),
            npc: id("theia.dev.guide"),
            expected_revision: if action == Action::Accept { 0 } else { 4 },
            action,
        },
    }
}
#[test]
fn accept_turn_in_and_bound_refusals_round_trip_without_credit_uploads() {
    use theia_core::quests::journal::Action;
    use theia_network::quest_journal_wire::{
        REPLY_BYTES, REQUEST_BYTES, Rejection, Reply, Request,
    };
    let p = profile();
    for action in [Action::Accept, Action::TurnIn] {
        let request = action_request(&p, action);
        let encoded = request.encode(&p).unwrap();
        assert_eq!(encoded.len(), REQUEST_BYTES);
        assert_eq!(Request::decode(&encoded, &p).unwrap(), request);
        let reply = Reply {
            actor: actor(),
            profile_hash: p.hash(),
            sequence: request.sequence,
            request_id: request.command.request_id,
            revision: request.command.expected_revision + 1,
            quest: request.command.quest.clone(),
            quest_revision: request.command.expected_revision + 1,
            rejection: None,
        };
        assert_eq!(reply.encode(&p).unwrap().len(), REPLY_BYTES);
        assert_eq!(
            Reply::decode(&reply.encode(&p).unwrap(), &p).unwrap(),
            reply
        );
        reply.validate_request(&p, &request).unwrap();
        let mut wrong = reply.clone();
        wrong.request_id = std::num::NonZeroU128::new(56).unwrap();
        assert!(wrong.validate_request(&p, &request).is_err());
        for rejection in [
            Rejection::Busy,
            Rejection::NotEntitled,
            Rejection::StaleSequence,
            Rejection::NotAvailable,
            Rejection::StaleRevision,
            Rejection::NotReady,
            Rejection::Capacity,
            Rejection::Conflict,
            Rejection::Exhausted,
            Rejection::InventoryFull,
        ] {
            let refused = Reply {
                revision: 0,
                quest_revision: 0,
                rejection: Some(rejection),
                ..reply.clone()
            };
            assert_eq!(
                Reply::decode(&refused.encode(&p).unwrap(), &p).unwrap(),
                refused
            );
            refused.validate_request(&p, &request).unwrap();
        }
    }
}
#[test]
fn malformed_actions_cannot_inject_counts_other_profiles_or_unknown_operations() {
    use theia_network::quest_journal_wire::Request;
    let p = profile();
    let encoded = action_request(&p, theia_core::quests::journal::Action::Accept)
        .encode(&p)
        .unwrap();
    for n in 0..encoded.len() {
        assert!(Request::decode(&encoded[..n], &p).is_err());
    }
    let mut appended = encoded.clone();
    appended.extend(100u32.to_le_bytes());
    assert!(Request::decode(&appended, &p).is_err());
    for (at, value) in [(0, b'X'), (100, 255), (109, 3)] {
        let mut bad = encoded.clone();
        bad[at] = value;
        assert!(Request::decode(&bad, &p).is_err());
    }
    for range in [4..12, 12..20, 20..52, 52..60, 60..68, 68..76, 84..100] {
        let mut bad = encoded.clone();
        bad[range].fill(0);
        assert!(Request::decode(&bad, &p).is_err());
    }
    let mut bad = encoded.clone();
    bad[60..68].copy_from_slice(&92u64.to_le_bytes());
    assert!(Request::decode(&bad, &p).is_err());
    let mut bad = encoded;
    bad[101..109].fill(255);
    assert!(Request::decode(&bad, &p).is_err());
}
#[test]
fn malformed_replies_cannot_acknowledge_uncommitted_or_different_intents() {
    use theia_network::quest_journal_wire::{REPLY_BYTES, Reply};
    let p = profile();
    let request = action_request(&p, theia_core::quests::journal::Action::Accept);
    let reply = Reply {
        actor: actor(),
        profile_hash: p.hash(),
        sequence: 1,
        request_id: request.command.request_id,
        revision: 1,
        quest: request.command.quest.clone(),
        quest_revision: 1,
        rejection: None,
    };
    let encoded = reply.encode(&p).unwrap();
    assert_eq!(encoded.len(), REPLY_BYTES);
    for n in 0..encoded.len() {
        assert!(Reply::decode(&encoded[..n], &p).is_err());
    }
    for (at, value) in [(0, b'X'), (84, 255), (93, 255)] {
        let mut bad = encoded.clone();
        bad[at] = value;
        assert!(Reply::decode(&bad, &p).is_err());
    }
    for range in [4..12, 12..20, 20..52, 52..60, 60..76, 76..84, 85..93] {
        let mut bad = encoded.clone();
        bad[range].fill(0);
        assert!(Reply::decode(&bad, &p).is_err());
    }
    let mut bad = reply;
    bad.sequence = 2;
    assert!(bad.validate_request(&p, &request).is_err());
}
#[test]
fn possession_readiness_can_reverse_with_new_versions_but_permanent_facts_and_completion_cannot() {
    use theia_core::inventory::{Bag, Catalog as Items, Stack};
    let raw = json!({"schema":3,"id":"test.quest-items","revision":1,"quests":[{
        "id":"delivery","version":1,"title":"Bring","description":"Test","prerequisites":[],
        "giver":"guide","turn_in":"guide","repeat_policy":"once","credit_scope":"character","experience":25,
        "start_stage":"stage","stages":[{"id":"stage","next":null,"completion":{"kind":"all"},"objectives":[
            {"kind":"kill","id":"k","label":"Kill","creature":"wolf","required":2},
            {"kind":"possess_item","id":"i","label":"Bring","item":"theia.dev.training-stone","required":3,"consume_on_turn_in":true}]}]}]});
    let p = Profile::from_json(
        &serde_json::to_vec(&raw).unwrap(),
        &theia_network::progression_wire::Profile::from_json(XP).unwrap(),
    )
    .unwrap();
    let items = Items::from_json(include_bytes!(
        "../../../content/gameplay/development-equipment-items.json"
    ))
    .unwrap();
    let bag = |n| {
        let mut slots = std::array::from_fn(|_| None);
        slots[0] = Stack::new(&items, id("theia.dev.training-stone"), n);
        Bag::from_slots(&items, 0, slots).unwrap()
    };
    let mut j = Journal::default()
        .propose_accept(p.catalog(), &id("delivery"), &id("guide"))
        .unwrap()
        .journal;
    for _ in 0..2 {
        j = j
            .propose_trusted_event(p.catalog(), &EventKey::Kill(id("wolf")))
            .unwrap()
            .journal;
    }
    let j = j
        .propose_inventory(p.catalog(), &items, &bag(3))
        .unwrap()
        .journal;
    let ready = state(&p, 4, j.clone());
    let reduced = j
        .propose_inventory(p.catalog(), &items, &bag(2))
        .unwrap()
        .journal;
    let active = state(&p, 5, reduced.clone());
    active
        .validate_successor(&p, actor(), Some(&ready))
        .unwrap();
    let bytes = active.encode(&p).unwrap();
    assert_eq!(State::decode(&bytes, &p).unwrap(), active);
    let restored = reduced
        .propose_inventory(p.catalog(), &items, &bag(3))
        .unwrap()
        .journal;
    let back = state(&p, 6, restored.clone());
    back.validate_successor(&p, actor(), Some(&active)).unwrap();
    // A coalesced remove/reacquire is valid without replaying intermediate views.
    back.validate_successor(&p, actor(), Some(&ready)).unwrap();
    let def = p.catalog().quest(&id("delivery")).unwrap();
    let forged = Progress::from_parts(
        def,
        6,
        Status::Active,
        id("stage"),
        vec![(id("k"), 1), (id("i"), 2)],
    )
    .unwrap();
    let forged = state(
        &p,
        7,
        Journal::from_progress(p.catalog(), vec![(id("delivery"), forged)]).unwrap(),
    );
    assert!(
        forged
            .validate_successor(&p, actor(), Some(&ready))
            .is_err()
    );
    let mut same_head = active.clone();
    same_head.revision = ready.revision;
    assert!(
        same_head
            .validate_successor(&p, actor(), Some(&ready))
            .is_err()
    );
    let done = restored
        .propose_possession_turn_in(
            p.catalog(),
            &items,
            &bag(3),
            &id("delivery"),
            &id("guide"),
            6,
        )
        .unwrap();
    let done = state(&p, 7, done.quest.journal);
    done.validate_successor(&p, actor(), Some(&back)).unwrap();
    let mut reversal = active;
    reversal.revision = 8;
    assert!(
        reversal
            .validate_successor(&p, actor(), Some(&done))
            .is_err()
    );
}

#[test]
fn homeland_is_owner_state_only_and_the_accept_packet_cannot_select_it() {
    use theia_core::quests::{
        catalog::Homeland,
        journal::{Action, Command},
    };
    use theia_network::quest_journal_wire::{REQUEST_BYTES, Request};
    let p = Profile::from_json(
        include_bytes!("../../core/tests/fixtures/summons.json"),
        &theia_network::progression_wire::Profile::from_json(XP).unwrap(),
    )
    .unwrap();
    let c = p.catalog();
    let mut old = None;
    let mut frame = None;
    for race in Homeland::COVENANT {
        let view = state(
            &p,
            0,
            Journal::from_progress_for(c, vec![], Some(race)).unwrap(),
        );
        let mut bytes = view.encode(&p).unwrap();
        assert_eq!(&bytes[..4], b"QJ02");
        assert_eq!(State::decode(&bytes, &p).unwrap(), view);
        if old.is_some() {
            let mut successor = view.clone();
            successor.revision += 1;
            assert!(
                successor
                    .validate_successor(&p, actor(), old.as_ref())
                    .is_err()
            );
        }
        old = Some(view);
        bytes[HEADER_BYTES - 1] = 5;
        assert!(State::decode(&bytes, &p).is_err());
        bytes[..4].copy_from_slice(b"QJ01");
        assert!(State::decode(&bytes, &p).is_err());
        let q = c.quest(&id("q035")).unwrap();
        let request = Request {
            actor: actor(),
            profile_hash: p.hash(),
            sequence: 1,
            npc: EntityKey {
                entity: EntityId::new(42).unwrap(),
                ..actor()
            },
            dialogue_revision: 1,
            command: Command {
                request_id: std::num::NonZeroU128::new(1).unwrap(),
                quest: q.id().clone(),
                npc: c.giver_for(q, Some(race)).unwrap().clone(),
                action: Action::Accept,
                expected_revision: 0,
            },
        };
        let mut bytes = request.encode(&p).unwrap();
        assert_eq!(bytes.len(), REQUEST_BYTES);
        assert_eq!(frame.get_or_insert_with(|| bytes.clone()), &bytes);
        assert_eq!(
            Request::decode_for(&bytes, &p, Some(race)).unwrap(),
            request
        );
        assert!(Request::decode(&bytes, &p).is_err());
        bytes.push(race as u8);
        assert!(Request::decode_for(&bytes, &p, Some(race)).is_err());
    }
}

#[test]
fn alliance_journal_round_trips_eight_races_and_rejects_unknown_codes() {
    use theia_core::quests::catalog::Homeland;
    let mut raw: serde_json::Value = serde_json::from_slice(DATA).unwrap();
    raw["schema"] = json!(7);
    raw["quests"][0]["alliance"] = json!("dominion");
    let p = Profile::from_json(
        &serde_json::to_vec(&raw).unwrap(),
        &theia_network::progression_wire::Profile::from_json(XP).unwrap(),
    )
    .unwrap();
    for race in Homeland::COVENANT.into_iter().chain(Homeland::DOMINION) {
        let j = Journal::from_progress_for(p.catalog(), vec![], Some(race)).unwrap();
        let view = state(&p, 0, j);
        let mut bytes = view.encode(&p).unwrap();
        assert_eq!(&bytes[..4], b"QJ03");
        assert_eq!(State::decode(&bytes, &p).unwrap(), view);
        bytes[HEADER_BYTES - 1] = 9;
        assert!(State::decode(&bytes, &p).is_err());
        bytes[HEADER_BYTES - 1] = 1;
        bytes[..4].copy_from_slice(b"QJ02");
        assert!(State::decode(&bytes, &p).is_err());
    }
}
