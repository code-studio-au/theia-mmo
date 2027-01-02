//! Versioned multi-quest definitions. Pure/offline only; not live journal state.
use crate::content::ContentId;
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};
pub const MAX_CATALOG_BYTES: usize = 512 * 1024;
/// Includes retained completions. Active progress has a separate journal limit.
pub const MAX_QUESTS: usize = 200;
pub const MAX_STAGES: usize = 8;
pub const MAX_OBJECTIVES: usize = 8;
pub const MAX_TOTAL_OBJECTIVES: usize = 768;
pub mod foe;
/// Stable order for the private journal observation, independent of appearance indices.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Homeland {
    Human,
    Dwarf,
    Aelari,
    Korrath,
    Orc,
    Halfling,
    Vaelari,
    Vorrath,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Alliance {
    Covenant,
    Dominion,
}

fn present_alliance<'de, D: serde::Deserializer<'de>>(
    d: D,
) -> std::result::Result<Option<Alliance>, D::Error> {
    Alliance::deserialize(d).map(Some)
}
impl Homeland {
    pub const COVENANT: [Self; 4] = [Self::Human, Self::Dwarf, Self::Aelari, Self::Korrath];

    pub const DOMINION: [Self; 4] = [Self::Orc, Self::Halfling, Self::Vaelari, Self::Vorrath];

    pub fn alliance(self) -> Alliance {
        if Self::COVENANT.contains(&self) {
            Alliance::Covenant
        } else {
            Alliance::Dominion
        }
    }

    pub fn from_appearance(appearance: crate::appearance::Appearance) -> Option<Self> {
        let race = crate::appearance::sidekick::races().get(appearance.sidekick()?.race())?;
        match race.id.as_str() {
            "human" => Some(Self::Human),
            "dwarf" => Some(Self::Dwarf),
            "aelari" => Some(Self::Aelari),
            "korrath" => Some(Self::Korrath),
            "orc" => Some(Self::Orc),
            "halfling" => Some(Self::Halfling),
            "vaelari" => Some(Self::Vaelari),
            "vorrath" => Some(Self::Vorrath),
            _ => None,
        }
    }
}

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct RawHomelands {
    human: String,
    dwarf: String,
    aelari: String,
    korrath: String,
}
fn present_homelands<'de, D: serde::Deserializer<'de>>(
    d: D,
) -> std::result::Result<Option<RawHomelands>, D::Error> {
    RawHomelands::deserialize(d).map(Some)
}
pub mod registry;
type Result<T> = std::result::Result<T, &'static str>;
#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct RawCatalog {
    schema: u32,
    id: String,
    revision: u32,
    quests: Vec<RawQuest>,
}
#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct RawQuest {
    id: String,
    version: u32,
    title: String,
    description: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    ready_label: Option<String>,
    prerequisites: Vec<String>,
    #[serde(
        default,
        deserialize_with = "present_alliance",
        skip_serializing_if = "Option::is_none"
    )]
    alliance: Option<Alliance>,
    #[serde(
        default,
        deserialize_with = "present_homelands",
        skip_serializing_if = "Option::is_none"
    )]
    race_finales: Option<RawHomelands>,
    #[serde(
        default,
        deserialize_with = "present_homelands",
        skip_serializing_if = "Option::is_none"
    )]
    race_acknowledgements: Option<RawHomelands>,
    giver: String,
    turn_in: String,
    repeat_policy: String,
    credit_scope: String,
    experience: u32,
    start_stage: String,
    stages: Vec<RawStage>,
}
#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct RawStage {
    id: String,
    completion: RawCompletion,
    next: Option<String>,
    objectives: Vec<RawObjective>,
}
#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct RawCompletion {
    kind: String,
    #[serde(
        default,
        deserialize_with = "present_count",
        skip_serializing_if = "Option::is_none"
    )]
    count: Option<u32>,
}
fn present_count<'de, D: serde::Deserializer<'de>>(
    d: D,
) -> std::result::Result<Option<u32>, D::Error> {
    u32::deserialize(d).map(Some)
}
impl RawCompletion {
    fn checked(self) -> Result<Completion> {
        match (self.kind.as_str(), self.count) {
            ("all", None) => Ok(Completion::All),
            ("any", None) => Ok(Completion::Any),
            ("at_least", Some(count)) => Ok(Completion::AtLeast { count }),
            _ => Err("Unsupported stage completion rule"),
        }
    }
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Completion {
    All,
    Any,
    AtLeast { count: u32 },
}
impl Completion {
    pub fn satisfied(self, completed: usize, total: usize) -> bool {
        match self {
            Self::All => completed == total,
            Self::Any => completed > 0,
            Self::AtLeast { count } => completed >= count as usize,
        }
    }
}
#[derive(Deserialize, Serialize)]
#[serde(tag = "kind", rename_all = "snake_case", deny_unknown_fields)]
enum RawObjective {
    FollowNpc {
        id: String,
        label: String,
        npc: String,
        travel: Follow,
    },
    Kill {
        id: String,
        label: String,
        creature: String,
        required: u32,
    },
    NpcInteraction {
        id: String,
        label: String,
        npc: String,
        interaction: String,
    },
    ReachArea {
        id: String,
        label: String,
        area: String,
    },
    ReadDocument {
        id: String,
        label: String,
        document: String,
    },
    PossessItem {
        id: String,
        label: String,
        item: String,
        required: u32,
        consume_on_turn_in: bool,
    },
}
#[derive(Clone, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub enum EventKey {
    FollowNpc(ContentId),
    Kill(ContentId),
    NpcInteraction {
        npc: ContentId,
        interaction: ContentId,
    },
    ReachArea(ContentId),
    PossessItem(ContentId),
    ReadDocument(ContentId),
}
/// Saved editor destination marker identity and metric travel policy. Route geometry is bound
/// to the exported world and checked against navigation before player admission.
#[derive(Clone, Debug, PartialEq, Eq, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Follow {
    pub destination: u64,
    pub max_distance_metres: u32,
    pub speed_millimetres_per_second: u32,
}
impl Follow {
    fn validate(&self) -> Result<()> {
        if self.destination == 0
            || !(3..=20).contains(&self.max_distance_metres)
            || !(500..=8000).contains(&self.speed_millimetres_per_second)
        {
            return Err("Invalid follow destination, speed or distance bounds");
        }
        Ok(())
    }
}
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Objective {
    id: ContentId,
    label: String,
    event: EventKey,
    required: u32,
    consume_on_turn_in: bool,
    follow: Option<Follow>,
}
impl Objective {
    pub fn follow(&self) -> Option<&Follow> {
        self.follow.as_ref()
    }
    pub fn id(&self) -> &ContentId {
        &self.id
    }
    pub fn label(&self) -> &str {
        &self.label
    }
    pub fn event(&self) -> &EventKey {
        &self.event
    }
    pub fn consume_on_turn_in(&self) -> bool {
        self.consume_on_turn_in
    }
    pub fn required(&self) -> u32 {
        self.required
    }
}
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Stage {
    id: ContentId,
    completion: Completion,
    next: Option<ContentId>,
    objectives: Vec<Objective>,
}
impl Stage {
    pub fn id(&self) -> &ContentId {
        &self.id
    }
    pub fn completion(&self) -> Completion {
        self.completion
    }
    pub fn next(&self) -> Option<&ContentId> {
        self.next.as_ref()
    }
    pub fn objectives(&self) -> &[Objective] {
        &self.objectives
    }
}
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Definition {
    id: ContentId,
    version: u32,
    title: String,
    description: String,
    ready_label: Option<String>,
    prerequisites: Vec<ContentId>,
    alliance: Option<Alliance>,
    race_finales: Option<[ContentId; 4]>,
    race_acknowledgements: Option<[String; 4]>,
    giver: ContentId,
    turn_in: ContentId,
    experience: u32,
    start_stage: ContentId,
    stages: BTreeMap<ContentId, Stage>,
}
impl Definition {
    pub fn id(&self) -> &ContentId {
        &self.id
    }
    pub fn version(&self) -> u32 {
        self.version
    }
    pub fn title(&self) -> &str {
        &self.title
    }
    pub fn ready_label(&self) -> Option<&str> {
        self.ready_label.as_deref()
    }
    pub fn description(&self) -> &str {
        &self.description
    }
    pub fn prerequisites(&self) -> &[ContentId] {
        &self.prerequisites
    }
    pub fn alliance(&self) -> Option<Alliance> {
        self.alliance
    }
    pub fn has_race_finales(&self) -> bool {
        self.race_finales.is_some()
    }
    pub fn race_finale(&self, homeland: Homeland) -> Option<&ContentId> {
        self.race_finales
            .as_ref()
            .and_then(|ids| ids.get(homeland as usize))
    }
    pub fn acknowledgement(&self, homeland: Homeland) -> Option<&str> {
        self.race_acknowledgements
            .as_ref()
            .and_then(|lines| lines.get(homeland as usize))
            .map(String::as_str)
    }
    // Link and compile every possible edge. Admission selects just one finale.
    fn dependencies(&self) -> impl DoubleEndedIterator<Item = &ContentId> {
        self.prerequisites
            .iter()
            .chain(self.race_finales.iter().flatten())
    }
    pub fn giver(&self) -> &ContentId {
        &self.giver
    }
    pub fn turn_in(&self) -> &ContentId {
        &self.turn_in
    }
    pub fn experience(&self) -> u32 {
        self.experience
    }
    pub fn start_stage(&self) -> &ContentId {
        &self.start_stage
    }
    pub fn stage(&self, id: &ContentId) -> Option<&Stage> {
        self.stages.get(id)
    }
    pub fn has_document_objectives(&self) -> bool {
        self.stages().any(|s| {
            s.objectives()
                .iter()
                .any(|o| matches!(o.event(), EventKey::ReadDocument(_)))
        })
    }
    pub fn has_possession_objectives(&self) -> bool {
        self.stages().any(|s| {
            s.objectives()
                .iter()
                .any(|o| matches!(o.event(), EventKey::PossessItem(_)))
        })
    }
    pub fn possession_requirements(
        &self,
        items: &crate::inventory::Catalog,
    ) -> Result<Option<crate::inventory::requirements::Requirements>> {
        use crate::inventory::requirements::{Requirement, Requirements};
        let mut requirements = Vec::new();
        for objective in self.stages().flat_map(|s| s.objectives()) {
            if let EventKey::PossessItem(item) = objective.event() {
                requirements.push(
                    Requirement::new(
                        item.clone(),
                        objective.required(),
                        objective.consume_on_turn_in(),
                    )
                    .ok_or("Invalid possession quantity")?,
                );
            }
        }
        if requirements.is_empty() {
            return Ok(None);
        }
        Requirements::new(items, requirements)
            .map(Some)
            .map_err(|_| "Invalid possession item requirements")
    }
    pub fn stages(&self) -> impl Iterator<Item = &Stage> {
        self.stages.values()
    }
}
#[derive(Clone, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct ObjectiveRef {
    pub quest: ContentId,
    pub stage: ContentId,
    pub objective: ContentId,
}
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Catalog {
    schema: u32,
    id: ContentId,
    revision: u32,
    quests: BTreeMap<ContentId, Definition>,
    index: BTreeMap<EventKey, Vec<ObjectiveRef>>,
}
fn id(raw: &str) -> Result<ContentId> {
    ContentId::new(raw).ok_or("Invalid quest content ID")
}
fn text(raw: &str, max: usize) -> bool {
    !raw.is_empty() && raw.len() <= max && raw.trim() == raw && !raw.chars().any(char::is_control)
}
fn unique(raw: &str, seen: &mut BTreeSet<ContentId>) -> Result<ContentId> {
    let id = id(raw)?;
    if !seen.insert(id.clone()) {
        return Err("Quest definition IDs must be unique");
    }
    Ok(id)
}
impl Catalog {
    pub fn from_json(bytes: &[u8]) -> Result<Self> {
        Self::parse(bytes, true)
    }
    // Only the child registry can defer prerequisite linking. It never exposes
    // its internal Catalog values to a runtime journal or World.
    fn parse(bytes: &[u8], local_dependencies: bool) -> Result<Self> {
        if bytes.len() > MAX_CATALOG_BYTES {
            return Err("Quest catalogue exceeds byte budget");
        }
        let raw: RawCatalog =
            serde_json::from_slice(bytes).map_err(|_| "Invalid quest catalogue")?;
        if !matches!(raw.schema, 1..=7)
            || raw.revision == 0
            || raw.quests.is_empty()
            || raw.quests.len() > MAX_QUESTS
        {
            return Err("Unsupported quest catalogue schema or bounds");
        }
        let mut ids = BTreeSet::new();
        let catalog_id = unique(&raw.id, &mut ids)?;
        let mut quests = BTreeMap::new();
        let mut index: BTreeMap<EventKey, Vec<ObjectiveRef>> = BTreeMap::new();
        let mut total = 0;
        let mut followers = BTreeSet::new();
        for quest in raw.quests {
            if quest.alliance.is_some() && (raw.schema < 7 || quest.race_finales.is_some()) {
                return Err("Alliance admission requires schema 7 without race finales");
            }
            if quest.version == 0
                || !text(&quest.title, 128)
                || !text(&quest.description, 2048)
                || quest
                    .ready_label
                    .as_ref()
                    .is_some_and(|label| raw.schema < 5 || !text(label, 256))
                || quest.repeat_policy != "once"
                || quest.credit_scope != "character"
                || quest.experience > crate::progression::MAX_GRANT_EXPERIENCE
                || quest.prerequisites.len() > MAX_QUESTS
                || quest.stages.is_empty()
                || quest.stages.len() > MAX_STAGES
            {
                return Err("Unsupported quest definition or bounds");
            }
            let quest_id = unique(&quest.id, &mut ids)?;
            let mut prerequisites = Vec::new();
            for prerequisite in quest.prerequisites {
                let prerequisite = id(&prerequisite)?;
                if prerequisites.contains(&prerequisite) {
                    return Err("Duplicate quest prerequisite");
                }
                prerequisites.push(prerequisite);
            }
            let race_finales = if let Some(f) = quest.race_finales {
                let ids = [
                    id(&f.human)?,
                    id(&f.dwarf)?,
                    id(&f.aelari)?,
                    id(&f.korrath)?,
                ];
                if raw.schema < 6
                    || ids.iter().collect::<BTreeSet<_>>().len() != ids.len()
                    || ids.iter().any(|id| prerequisites.contains(id))
                {
                    return Err("Race finales require schema 6 and four distinct alternatives");
                }
                Some(ids)
            } else {
                None
            };
            let race_acknowledgements = if let Some(lines) = quest.race_acknowledgements {
                let lines = [lines.human, lines.dwarf, lines.aelari, lines.korrath];
                if race_finales.is_none() || lines.iter().any(|line| !text(line, 512)) {
                    return Err("Invalid homeland acknowledgement");
                }
                Some(lines)
            } else {
                None
            };
            let mut stages = BTreeMap::new();
            for stage in quest.stages {
                let completion = stage.completion.checked()?;
                if stage.objectives.is_empty()
                    || stage.objectives.len() > MAX_OBJECTIVES
                    || matches!(completion,Completion::AtLeast {count} if count==0 || count as usize>stage.objectives.len())
                {
                    return Err("Impossible stage completion rule or bounds");
                }
                let stage_id = unique(&stage.id, &mut ids)?;
                let mut objectives = Vec::new();
                let mut events = BTreeSet::new();
                let objective_count = stage.objectives.len();
                for objective in stage.objectives {
                    let mut follow = None;
                    let (raw_id, label, event, required, consume_on_turn_in) = match objective {
                        RawObjective::FollowNpc {
                            id: raw_id,
                            label,
                            npc,
                            travel,
                        } => {
                            if raw.schema < 5
                                || stage.next.is_some()
                                || objective_count != 1
                                || completion != Completion::All
                                || !stages.is_empty()
                                || race_finales.is_some()
                                || quest.giver != npc
                                || quest.turn_in != npc
                                || !followers.insert(npc.clone())
                            {
                                return Err(
                                    "Follow quests require schema 5, one unique NPC and one final objective",
                                );
                            }
                            travel.validate()?;
                            follow = Some(travel);
                            (raw_id, label, EventKey::FollowNpc(id(&npc)?), 1, false)
                        }
                        RawObjective::Kill {
                            id: raw_id,
                            label,
                            creature,
                            required,
                        } => (
                            raw_id,
                            label,
                            EventKey::Kill(foe::checked(id(&creature)?)?),
                            required,
                            false,
                        ),
                        RawObjective::NpcInteraction {
                            id: raw_id,
                            label,
                            npc,
                            interaction,
                        } => (
                            raw_id,
                            label,
                            EventKey::NpcInteraction {
                                npc: id(&npc)?,
                                interaction: id(&interaction)?,
                            },
                            1,
                            false,
                        ),
                        RawObjective::ReachArea {
                            id: raw_id,
                            label,
                            area,
                        } => {
                            if raw.schema < 2 {
                                return Err(
                                    "Reach-area objectives require quest catalogue schema 2",
                                );
                            }
                            (raw_id, label, EventKey::ReachArea(id(&area)?), 1, false)
                        }
                        RawObjective::ReadDocument {
                            id: raw_id,
                            label,
                            document,
                        } => {
                            if raw.schema < 4 {
                                return Err(
                                    "Document-read objectives require quest catalogue schema 4",
                                );
                            }
                            (
                                raw_id,
                                label,
                                EventKey::ReadDocument(id(&document)?),
                                1,
                                false,
                            )
                        }
                        RawObjective::PossessItem {
                            id: raw_id,
                            label,
                            item,
                            required,
                            consume_on_turn_in,
                        } => {
                            if raw.schema < 3
                                || stage.next.is_some()
                                || completion != Completion::All
                            {
                                return Err(
                                    "Possession objectives require schema 3 and an all-required final stage",
                                );
                            }
                            (
                                raw_id,
                                label,
                                EventKey::PossessItem(id(&item)?),
                                required,
                                consume_on_turn_in,
                            )
                        }
                    };
                    if !text(&label, 128)
                        || !(1..=100).contains(&required)
                        || !events.insert(event.clone())
                    {
                        return Err("Invalid or duplicate stage objective");
                    }
                    let objective_id = unique(&raw_id, &mut ids)?;
                    total += 1;
                    if total > MAX_TOTAL_OBJECTIVES {
                        return Err("Quest objective budget exceeded");
                    }
                    index.entry(event.clone()).or_default().push(ObjectiveRef {
                        quest: quest_id.clone(),
                        stage: stage_id.clone(),
                        objective: objective_id.clone(),
                    });
                    objectives.push(Objective {
                        id: objective_id,
                        label,
                        event,
                        required,
                        consume_on_turn_in,
                        follow,
                    });
                }
                stages.insert(
                    stage_id.clone(),
                    Stage {
                        id: stage_id,
                        completion,
                        next: stage.next.as_deref().map(id).transpose()?,
                        objectives,
                    },
                );
            }
            if stages.len() != 1
                && stages
                    .values()
                    .any(|s| s.objectives.iter().any(|o| o.follow.is_some()))
            {
                return Err("Follow quests require exactly one stage");
            }
            let start_stage = id(&quest.start_stage)?;
            let mut visited = BTreeSet::new();
            let mut next = Some(start_stage.clone());
            while let Some(current) = next {
                if !visited.insert(current.clone()) {
                    return Err("Quest stage cycle");
                }
                next = stages
                    .get(&current)
                    .ok_or("Unknown quest stage reference")?
                    .next
                    .clone();
            }
            if visited.len() != stages.len() {
                return Err("Unreachable quest stage");
            }
            let definition = Definition {
                id: quest_id.clone(),
                version: quest.version,
                title: quest.title,
                description: quest.description,
                ready_label: quest.ready_label,
                prerequisites,
                alliance: quest.alliance,
                race_finales,
                race_acknowledgements,
                giver: id(&quest.giver)?,
                turn_in: id(&quest.turn_in)?,
                experience: quest.experience,
                start_stage,
                stages,
            };
            quests.insert(quest_id, definition);
        }
        if local_dependencies {
            let build = || {
                let mut visiting = BTreeSet::new();
                let mut done = BTreeSet::new();
                let mut order = Vec::new();
                for quest in quests.values() {
                    dependencies(&quest.id, &quests, &mut visiting, &mut done, &mut order)?;
                }
                Ok::<_, &'static str>(order)
            };
            if crate::preparation::active() {
                let key = ("quest-order-1", crate::preparation::hash(bytes));
                let order = crate::preparation::cached("catalogue", key, build)?;
                let mut seen = BTreeSet::new();
                for name in &order {
                    let quest = quests.get(&id(name)?).ok_or("Unknown prepared quest")?;
                    if !quest.dependencies().all(|p| seen.contains(p)) || !seen.insert(quest.id()) {
                        return Err("Invalid prepared prerequisite order");
                    }
                }
                if seen.len() != quests.len() {
                    return Err("Incomplete prepared prerequisite order");
                }
            } else {
                build()?;
            }
        }
        // External gameplay targets cannot masquerade as quest definition IDs.
        for quest in quests.values() {
            if ids.contains(quest.giver()) || ids.contains(quest.turn_in()) {
                return Err("Quest NPC aliases a definition ID");
            }
        }
        for event in index.keys() {
            let alias = match event {
                EventKey::Kill(creature) | EventKey::FollowNpc(creature) => ids.contains(creature),
                EventKey::ReachArea(area)
                | EventKey::PossessItem(area)
                | EventKey::ReadDocument(area) => ids.contains(area),
                EventKey::NpcInteraction { npc, interaction } => {
                    ids.contains(npc) || ids.contains(interaction)
                }
            };
            if alias {
                return Err("Objective target aliases a definition ID");
            }
        }
        for objectives in index.values_mut() {
            objectives.sort();
        }
        Ok(Self {
            schema: raw.schema,
            id: catalog_id,
            revision: raw.revision,
            quests,
            index,
        })
    }
    pub fn id(&self) -> &ContentId {
        &self.id
    }
    pub fn validate_possession_items(&self, items: &crate::inventory::Catalog) -> Result<()> {
        let mut reserved = BTreeSet::from([self.id().clone()]);
        let mut references = BTreeSet::new();
        for quest in self.quests() {
            reserved.extend([
                quest.id().clone(),
                quest.giver().clone(),
                quest.turn_in().clone(),
            ]);
            for stage in quest.stages() {
                reserved.insert(stage.id().clone());
                for objective in stage.objectives() {
                    reserved.insert(objective.id().clone());
                    match objective.event() {
                        EventKey::PossessItem(item) => {
                            references.insert(item.clone());
                        }
                        EventKey::FollowNpc(id)
                        | EventKey::Kill(id)
                        | EventKey::ReachArea(id)
                        | EventKey::ReadDocument(id) => {
                            reserved.insert(id.clone());
                        }
                        EventKey::NpcInteraction { npc, interaction } => {
                            reserved.extend([npc.clone(), interaction.clone()]);
                        }
                    }
                }
            }
            quest.possession_requirements(items)?;
        }
        if references.iter().any(|id| reserved.contains(id)) {
            return Err("Possession item aliases another quest target or definition");
        }
        Ok(())
    }
    /// Each homeland delivers the shared offer at its own finale contact.
    pub fn giver_for<'a>(
        &'a self,
        quest: &'a Definition,
        homeland: Option<Homeland>,
    ) -> Option<&'a ContentId> {
        if quest.has_race_finales() {
            Some(self.quest(quest.race_finale(homeland?)?)?.turn_in())
        } else {
            Some(quest.giver())
        }
    }
    pub fn is_giver(&self, quest: &Definition, npc: &str) -> bool {
        if !quest.has_race_finales() {
            return quest.giver().as_str() == npc;
        }
        Homeland::COVENANT.into_iter().any(|race| {
            self.giver_for(quest, Some(race))
                .is_some_and(|id| id.as_str() == npc)
        })
    }
    pub fn schema(&self) -> u32 {
        self.schema
    }
    pub fn revision(&self) -> u32 {
        self.revision
    }
    pub fn quest(&self, id: &ContentId) -> Option<&Definition> {
        self.quests.get(id)
    }
    pub fn quests(&self) -> impl Iterator<Item = &Definition> {
        self.quests.values()
    }
    pub fn matching(&self, event: &EventKey) -> &[ObjectiveRef] {
        self.index.get(event).map_or(&[], Vec::as_slice)
    }
}
fn dependencies(
    current: &ContentId,
    quests: &BTreeMap<ContentId, Definition>,
    visiting: &mut BTreeSet<ContentId>,
    done: &mut BTreeSet<ContentId>,
    order: &mut Vec<String>,
) -> Result<()> {
    if done.contains(current) {
        return Ok(());
    }
    if !visiting.insert(current.clone()) {
        return Err("Quest prerequisite cycle");
    }
    for prerequisite in quests
        .get(current)
        .ok_or("Unknown prerequisite quest")?
        .dependencies()
    {
        dependencies(prerequisite, quests, visiting, done, order)?;
    }
    visiting.remove(current);
    done.insert(current.clone());
    order.push(current.as_str().to_owned());
    Ok(())
}
