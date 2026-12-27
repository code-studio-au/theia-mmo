//! Bounded multi-contact authoring prerequisite. This catalogue grants no live
//! interaction permission; legacy single-contact runtime loaders reject schema 2.
use super::{Profile, define};
use crate::{
    content::ContentId,
    quests::catalog::{Catalog as Quests, EventKey},
};
use serde::Deserialize;
use std::collections::{BTreeMap, BTreeSet};

/// Authored world budget. A client receives a smaller local selection with
/// zero-based indices. Large catalogues use the wide contact frame.
pub const MAX_CONTACTS: usize = 640;
pub const MAX_CATALOG_BYTES: usize = 768 * 1024;
pub const CATALOG_DOMAIN: &[u8] = b"theia-dialogue-contacts-v2\0";

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Raw {
    schema: u32,
    id: String,
    revision: u32,
    contacts: Vec<super::Raw>,
    #[serde(default)]
    lift_pairs: Vec<[String; 2]>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Catalog {
    id: ContentId,
    revision: u32,
    contacts: BTreeMap<ContentId, Profile>,
    definitions: BTreeSet<ContentId>,
    // Globally unique interaction ID to the opposite operator's NPC ID.
    lifts: BTreeMap<ContentId, ContentId>,
}

impl Catalog {
    pub fn from_json(bytes: &[u8]) -> Result<Self, &'static str> {
        if bytes.len() > MAX_CATALOG_BYTES {
            return Err("Dialogue contact catalogue exceeds byte budget");
        }
        let raw: Raw = serde_json::from_slice(bytes).map_err(|_| "Invalid contact catalogue")?;
        if !matches!((raw.schema, raw.lift_pairs.len()), (2, 0) | (3, 1..=32))
            || raw.revision == 0
            || raw.contacts.is_empty()
            || raw.contacts.len() > MAX_CONTACTS
        {
            return Err("Invalid contact catalogue bounds");
        }
        let mut definitions = BTreeSet::new();
        let id = define(&raw.id, &mut definitions)?;
        let mut contacts = BTreeMap::new();
        for raw in raw.contacts {
            let bytes = serde_json::to_vec(&raw).map_err(|_| "Invalid contact profile")?;
            let profile = Profile::from_json(&bytes)?;
            // All definitions remain unambiguous across the complete collection,
            // including semantic choices used by quest observations.
            for id in std::iter::once(profile.id())
                .chain(std::iter::once(profile.npc()))
                .chain(profile.nodes().map(|node| node.id()))
                .chain(
                    profile
                        .nodes()
                        .flat_map(|node| node.choices().iter().map(|choice| choice.id())),
                )
            {
                define(id.as_str(), &mut definitions)?;
            }
            contacts.insert(profile.npc().clone(), profile);
        }
        let mut lifts = BTreeMap::new();
        let mut stations = BTreeSet::new();
        let source = crate::preparation::active().then(|| crate::preparation::hash(bytes));
        for pair in raw.lift_pairs {
            let station = |key: &str| -> Result<_, &'static str> {
                let npc =
                    crate::preparation::cached("catalogue", ("lift-1", &source, key), || {
                        contacts
                            .values()
                            .find(|p| {
                                p.start().choices().iter().any(|c| {
                                    c.id().as_str() == key && c.requires_objective().is_none()
                                })
                            })
                            .map(|p| p.npc().as_str().to_owned())
                            .ok_or("Lift requires a public boarding choice at each station")
                    })?;
                let npc = ContentId::new(&npc).ok_or("Invalid lift NPC")?;
                let contact = contacts.get(&npc).ok_or("Unknown lift NPC")?;
                let choice = contact
                    .start()
                    .choices()
                    .iter()
                    .find(|c| c.id().as_str() == key && c.requires_objective().is_none())
                    .ok_or("Invalid prepared lift")?;
                Ok((choice.id().clone(), npc))
            };
            let (up, lower) = station(&pair[0])?;
            let (down, upper) = station(&pair[1])?;
            if !stations.insert(lower.clone()) || !stations.insert(upper.clone()) {
                return Err("Lift stations must be distinct");
            }
            lifts.insert(up, upper);
            lifts.insert(down, lower);
        }
        Ok(Self {
            lifts,
            id,
            revision: raw.revision,
            contacts,
            definitions,
        })
    }

    pub fn id(&self) -> &ContentId {
        &self.id
    }
    pub fn revision(&self) -> u32 {
        self.revision
    }
    pub fn contacts(&self) -> impl Iterator<Item = &Profile> {
        self.contacts.values()
    }
    pub fn contact(&self, npc: &ContentId) -> Option<&Profile> {
        self.contacts.get(npc)
    }
    pub fn lift_destination(&self, choice: &ContentId) -> Option<&ContentId> {
        self.lifts.get(choice)
    }
    pub fn is_lift_station(&self, npc: &ContentId) -> bool {
        self.lifts.values().any(|id| id == npc)
    }
    pub fn defines(&self, id: &ContentId) -> bool {
        self.definitions.contains(id)
    }

    /// Resolve only dialogue references. Collision, installed actors, range,
    /// creature/item/area references and durable journal authority are separate.
    pub fn validate_quest_contacts(&self, quests: &Quests) -> Result<(), &'static str> {
        if self.defines(quests.id()) {
            return Err("Quest catalogue aliases dialogue content");
        }
        for contact in self.contacts() {
            contact.validate_choice_requirements(quests)?;
        }
        for quest in quests.quests() {
            if self.contact(quest.giver()).is_none() || self.contact(quest.turn_in()).is_none() {
                return Err("Quest giver or turn-in contact is absent");
            }
            if self.defines(quest.id()) {
                return Err("Quest definition aliases dialogue content");
            }
            for stage in quest.stages() {
                if self.defines(stage.id()) {
                    return Err("Quest stage aliases dialogue content");
                }
                for objective in stage.objectives() {
                    if self.defines(objective.id()) {
                        return Err("Quest objective aliases dialogue content");
                    }
                    if let EventKey::NpcInteraction { interaction, .. } = objective.event()
                        && self.lift_destination(interaction).is_some()
                    {
                        return Err("Boarding a lift cannot grant quest credit");
                    }
                    if let EventKey::NpcInteraction { npc, interaction } = objective.event()
                        && !self.contact(npc).is_some_and(|profile| {
                            profile.nodes().any(|node| {
                                node.choices()
                                    .iter()
                                    .any(|choice| choice.id() == interaction)
                            })
                        })
                    {
                        return Err("Quest interaction does not belong to its contact");
                    }
                }
            }
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests;
