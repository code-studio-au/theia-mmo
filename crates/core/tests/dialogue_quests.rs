//! A dialogue option can depend on an objective without granting any credit.
use serde_json::{Value, json};
use theia_core::{
    content::ContentId,
    dialogue::{Error, MAX_AUTHORED_CHOICES, Profile},
    quests::{
        catalog::{Catalog, EventKey},
        journal::Journal,
    },
};

fn id(s: &str) -> ContentId {
    ContentId::new(s).unwrap()
}
fn gate(name: &str) -> Value {
    json!(format!("theia.dev.quest-introduction.objective.{name}"))
}
fn data() -> Value {
    let mut raw: Value = serde_json::from_slice(include_bytes!(
        "../../../content/quests/development-journal-dialogue.json"
    ))
    .unwrap();
    let choices = raw["nodes"][0]["choices"].as_array_mut().unwrap();
    for (choice, key) in choices.iter_mut().zip(["road", "supplies", "report"]) {
        choice["requires_objective"] = gate(key);
    }
    choices.push(json!({"id":"wrong","label":"Try my luck.","requires_objective":gate("road"),"next":"theia.dev.quest-guide.goodbye"}));
    raw
}
fn parse(raw: &Value) -> Result<Profile, &'static str> {
    Profile::from_json(&serde_json::to_vec(raw).unwrap())
}
fn catalog() -> Catalog {
    Catalog::from_json(include_bytes!(
        "../../../content/quests/development-journal.json"
    ))
    .unwrap()
}
fn accept(c: &Catalog) -> Journal {
    Journal::default()
        .propose_accept(
            c,
            &id("theia.dev.quest-introduction"),
            &id("theia.dev.guide"),
        )
        .unwrap()
        .journal
}

#[test]
fn options_follow_the_current_incomplete_objectives_and_no_other_stage() {
    let (p, c) = (parse(&data()).unwrap(), catalog());
    p.validate_choice_requirements(&c).unwrap();
    let (road, supplies, report, neutral, wrong) = (
        "theia.dev.interaction.road",
        "theia.dev.interaction.supplies",
        "theia.dev.interaction.report",
        "theia.dev.interaction.training",
        "wrong",
    );
    let node = p.start();
    assert_eq!(node.available_choices(None)[0].id(), &id(neutral));
    assert_eq!(p.choose(node.id(), &id(road)), Err(Error::ChoiceNotOffered));
    let check = |journal: &Journal, expected: &[&str]| {
        let state = Some((&c, journal));
        assert_eq!(
            node.available_choices(state)
                .iter()
                .map(|choice| choice.id().as_str())
                .collect::<Vec<_>>(),
            expected
        );
        for choice in node.choices() {
            assert_eq!(
                p.choose_for(node.id(), choice.id(), state).is_ok(),
                expected.contains(&choice.id().as_str())
            );
        }
    };
    let advance = |journal: &Journal, interaction: &str| {
        journal
            .propose_trusted_event(
                &c,
                &EventKey::NpcInteraction {
                    npc: p.npc().clone(),
                    interaction: id(interaction),
                },
            )
            .unwrap()
            .journal
    };
    check(&Journal::default(), &[neutral]);
    let j = accept(&c);
    check(&j, &[road, supplies, neutral, wrong]);
    assert_eq!(advance(&j, wrong), j);
    let j = advance(&j, road);
    check(&j, &[supplies, neutral]);
    let j = advance(&j, supplies);
    check(&j, &[report, neutral]);
    let j = advance(&j, report);
    check(&j, &[neutral]);
}

#[test]
fn raw_menu_is_bounded_and_four_visible_choices_share_branch_authority() {
    let mut raw = data();
    let choices = raw["nodes"][0]["choices"].as_array_mut().unwrap();
    while choices.len() < MAX_AUTHORED_CHOICES {
        let index = choices.len();
        choices.push(json!({"id":format!("option.{index}"), "label":"Another answer", "next":"theia.dev.quest-guide.goodbye","requires_objective":gate("road")}));
    }
    let p = parse(&raw).unwrap();
    let c = catalog();
    p.validate_choice_requirements(&c).unwrap();
    let j = accept(&c);
    let state = Some((&c, &j));
    let node = p.start();
    assert_eq!(
        node.available_choices(state)
            .iter()
            .map(|choice| choice.id().as_str())
            .collect::<Vec<_>>(),
        [
            "theia.dev.interaction.road",
            "theia.dev.interaction.supplies",
            "wrong",
            "option.5"
        ]
    );
    assert_eq!(
        p.choose_for(node.id(), &id("option.6"), state),
        Err(Error::ChoiceNotOffered)
    );
    let choices = raw["nodes"][0]["choices"].as_array_mut().unwrap();
    choices.push(json!({"id":"overflow", "label":"One more", "next":"theia.dev.quest-guide.goodbye","requires_objective":gate("road")}));
    assert!(parse(&raw).is_err());
    let mut ordinary = data();
    for choice in ordinary["nodes"][0]["choices"].as_array_mut().unwrap() {
        choice.as_object_mut().unwrap().remove("requires_objective");
    }
    assert!(parse(&ordinary).is_err());
}

#[test]
fn guards_reject_malformed_unknown_or_conflicting_objectives() {
    let c = catalog();
    let mut raw = data();
    for invalid in [Value::Null, json!(false), json!("../road")] {
        raw["nodes"][0]["choices"][0]["requires_objective"] = invalid;
        assert!(parse(&raw).is_err());
    }
    for invalid in ["unknown", "report"] {
        raw["nodes"][0]["choices"][0]["requires_objective"] = gate(invalid);
        assert!(
            parse(&raw)
                .unwrap()
                .validate_choice_requirements(&c)
                .is_err()
        );
    }
}
