//! Bounded informational dialogue. Pure navigation establishes no authorized
//! interaction session, proximity, persistence or gameplay effects.
use crate::{
    content::ContentId,
    quests::{
        catalog::{Catalog as Quests, EventKey},
        journal::{Journal, Status},
    },
};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};

pub mod catalog;

pub const MAX_PROFILE_BYTES: usize = 16 * 1024;
pub const MAX_NODES: usize = 32;
/// Simultaneously visible dialogue buttons and function keys.
pub const MAX_CHOICES: usize = 4;
/// An NPC can serve several different stages from one node.
pub const MAX_AUTHORED_CHOICES: usize = 24;
pub const MAX_NAME_BYTES: usize = 64;
pub const MAX_TEXT_BYTES: usize = 512;
pub const MAX_CHOICE_BYTES: usize = 96;
pub const PROFILE_DOMAIN: &[u8] = b"theia-informational-dialogue-v1\0";

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Raw {
    schema: u32,
    id: String,
    npc: String,
    name: String,
    start: String,
    nodes: Vec<RawNode>,
}
#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct RawNode {
    id: String,
    text: String,
    choices: Vec<RawChoice>,
}
#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct RawChoice {
    id: String,
    label: String,
    next: String,
    #[serde(
        default,
        skip_serializing_if = "Option::is_none",
        deserialize_with = "objective_ref"
    )]
    requires_objective: Option<String>,
}

// Omitting a gate is intentional. An explicit null must never unlock a choice.
fn objective_ref<'de, D: serde::Deserializer<'de>>(input: D) -> Result<Option<String>, D::Error> {
    String::deserialize(input).map(Some)
}

/// Both sides project the same choice list from a committed journal and its
/// matching catalogue. No journal means only ordinary choices are available.
pub type QuestState<'a> = (&'a Quests, &'a Journal);

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Profile {
    id: ContentId,
    npc: ContentId,
    name: String,
    start: ContentId,
    nodes: BTreeMap<ContentId, Node>,
}
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Node {
    id: ContentId,
    text: String,
    choices: Vec<Choice>,
}
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Choice {
    id: ContentId,
    label: String,
    next: ContentId,
    requires_objective: Option<ContentId>,
}

fn text(value: &str, maximum: usize) -> bool {
    !value.is_empty()
        && value.len() <= maximum
        && value.trim() == value
        && !value.chars().any(char::is_control)
}
fn define(value: &str, definitions: &mut BTreeSet<ContentId>) -> Result<ContentId, &'static str> {
    let id = ContentId::new(value).ok_or("Invalid dialogue definition ID")?;
    if !definitions.insert(id.clone()) {
        return Err("Dialogue definition IDs alias");
    }
    Ok(id)
}
fn visit(
    id: &ContentId,
    nodes: &BTreeMap<ContentId, Node>,
    visiting: &mut BTreeSet<ContentId>,
    visited: &mut BTreeSet<ContentId>,
) -> Result<(), &'static str> {
    if visited.contains(id) {
        return Ok(());
    }
    if !visiting.insert(id.clone()) {
        return Err("Initial dialogue must be acyclic");
    }
    let node = nodes.get(id).ok_or("Unknown dialogue node destination")?;
    for choice in &node.choices {
        visit(&choice.next, nodes, visiting, visited)?;
    }
    visiting.remove(id);
    visited.insert(id.clone());
    Ok(())
}
impl Profile {
    pub fn from_json(bytes: &[u8]) -> Result<Self, &'static str> {
        if bytes.len() > MAX_PROFILE_BYTES {
            return Err("Dialogue profile exceeds byte budget");
        }
        let raw: Raw = serde_json::from_slice(bytes).map_err(|_| "Invalid dialogue profile")?;
        if raw.schema != 1
            || !text(&raw.name, MAX_NAME_BYTES)
            || raw.nodes.is_empty()
            || raw.nodes.len() > MAX_NODES
        {
            return Err("Invalid dialogue profile bounds");
        }
        let mut definitions = BTreeSet::new();
        let id = define(&raw.id, &mut definitions)?;
        let npc = define(&raw.npc, &mut definitions)?;
        let start = ContentId::new(&raw.start).ok_or("Invalid dialogue start ID")?;
        let mut nodes = BTreeMap::new();
        for raw in raw.nodes {
            if !text(&raw.text, MAX_TEXT_BYTES)
                || raw.choices.len() > MAX_AUTHORED_CHOICES
                || raw
                    .choices
                    .iter()
                    .filter(|c| c.requires_objective.is_none())
                    .count()
                    > MAX_CHOICES
            {
                return Err("Invalid dialogue node bounds");
            }
            let id = define(&raw.id, &mut definitions)?;
            let mut choices = Vec::new();
            for raw in raw.choices {
                if !text(&raw.label, MAX_CHOICE_BYTES) {
                    return Err("Invalid dialogue choice label");
                }
                choices.push(Choice {
                    id: define(&raw.id, &mut definitions)?,
                    label: raw.label,
                    next: ContentId::new(&raw.next).ok_or("Invalid dialogue destination ID")?,
                    requires_objective: raw
                        .requires_objective
                        .map(|s| ContentId::new(&s).ok_or("Invalid dialogue objective ID"))
                        .transpose()?,
                });
            }
            nodes.insert(
                id.clone(),
                Node {
                    id,
                    text: raw.text,
                    choices,
                },
            );
        }
        let mut visited = BTreeSet::new();
        visit(&start, &nodes, &mut BTreeSet::new(), &mut visited)?;
        if visited.len() != nodes.len() {
            return Err("Dialogue has unreachable nodes");
        }
        Ok(Self {
            id,
            npc,
            name: raw.name,
            start,
            nodes,
        })
    }
    pub fn id(&self) -> &ContentId {
        &self.id
    }
    pub fn npc(&self) -> &ContentId {
        &self.npc
    }
    pub fn name(&self) -> &str {
        &self.name
    }
    pub fn start(&self) -> &Node {
        self.nodes.get(&self.start).unwrap()
    }
    pub fn nodes(&self) -> impl Iterator<Item = &Node> {
        self.nodes.values()
    }
    pub fn node(&self, id: &ContentId) -> Option<&Node> {
        self.nodes.get(id)
    }
    /// A gated reply can be a non-credit answer or lead to another topic.
    /// When it also grants progress, the referenced objective must be that
    /// exact interaction, never another stage's credit.
    pub fn validate_choice_requirements(&self, quests: &Quests) -> Result<(), &'static str> {
        for choice in self.nodes().flat_map(Node::choices) {
            let Some(required) = choice.requires_objective() else {
                continue;
            };
            if !quests
                .quests()
                .flat_map(|q| q.stages())
                .flat_map(|s| s.objectives())
                .any(|o| o.id() == required)
            {
                return Err("Dialogue choice requires an unknown quest objective");
            }
            let event = EventKey::NpcInteraction {
                npc: self.npc.clone(),
                interaction: choice.id.clone(),
            };
            if quests
                .matching(&event)
                .iter()
                .any(|r| &r.objective != required)
            {
                return Err("Dialogue choice would advance another objective");
            }
        }
        Ok(())
    }
    /// A pure branch lookup, never permission to interact or advance a session.
    pub fn choose(&self, node: &ContentId, choice: &ContentId) -> Result<&Node, Error> {
        self.choose_for(node, choice, None)
    }
    pub fn choose_for(
        &self,
        node: &ContentId,
        choice: &ContentId,
        state: Option<QuestState<'_>>,
    ) -> Result<&Node, Error> {
        let node = self.nodes.get(node).ok_or(Error::UnknownNode)?;
        let choice = node
            .available_choices(state)
            .into_iter()
            .find(|offered| &offered.id == choice)
            .ok_or(Error::ChoiceNotOffered)?;
        Ok(self.nodes.get(&choice.next).unwrap())
    }
}
impl Node {
    pub fn id(&self) -> &ContentId {
        &self.id
    }
    pub fn text(&self) -> &str {
        &self.text
    }
    pub fn choices(&self) -> &[Choice] {
        &self.choices
    }
    /// Keep authored order. If several quests coincide, give their available
    /// answers priority over ambient topics within the four-button panel.
    pub fn available_choices(&self, state: Option<QuestState<'_>>) -> Vec<&Choice> {
        let mut choices: Vec<_> = self.choices.iter().filter(|c| c.available(state)).collect();
        if choices.len() > MAX_CHOICES {
            choices.sort_by_key(|c| c.requires_objective.is_none());
            choices.truncate(MAX_CHOICES);
        }
        choices
    }
}
impl Choice {
    pub fn requires_objective(&self) -> Option<&ContentId> {
        self.requires_objective.as_ref()
    }
    fn available(&self, state: Option<QuestState<'_>>) -> bool {
        let Some(required) = self.requires_objective() else {
            return true;
        };
        let Some((quests, journal)) = state else {
            return false;
        };
        journal.quests().any(|(quest, progress)| {
            progress.status() == Status::Active
                && quests
                    .quest(quest)
                    .and_then(|definition| definition.stage(progress.stage()))
                    .and_then(|stage| stage.objectives().iter().find(|o| o.id() == required))
                    .is_some_and(|o| progress.count(required).is_some_and(|n| n < o.required()))
        })
    }
    pub fn id(&self) -> &ContentId {
        &self.id
    }
    pub fn label(&self) -> &str {
        &self.label
    }
    pub fn next(&self) -> &ContentId {
        &self.next
    }
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Error {
    UnknownNode,
    ChoiceNotOffered,
}
