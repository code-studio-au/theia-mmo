//! Authored NPC presentation and bounded escort assistance settings.
use crate::appearance::Appearance;
use serde::{Deserialize, Serialize};
use std::sync::LazyLock;

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Settings {
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub appearance: Option<Appearance>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub assist: Option<Assist>,
}

/// Legacy Ranger markers acquire the encounter on export. A saved settings
/// object can explicitly disable it.
pub fn settings(npc: Option<&str>, saved: Option<Settings>) -> Settings {
    saved.unwrap_or_else(|| Settings {
        assist: (npc == Some("theia.dev.ranger")).then(Assist::default),
        ..Settings::default()
    })
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Assist {
    pub range_metres: u16,
    pub wolves: u8,
    pub cast_spells: bool,
}

impl Default for Assist {
    fn default() -> Self {
        Self {
            range_metres: 14,
            wolves: 3,
            cast_spells: true,
        }
    }
}

impl Assist {
    pub fn valid(self) -> bool {
        (6..=24).contains(&self.range_metres) && (2..=3).contains(&self.wolves)
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Look {
    pub npc: Option<String>,
    pub name: String,
    pub appearance: Appearance,
}

pub fn looks() -> &'static [Look] {
    static LOOKS: LazyLock<Vec<Look>> = LazyLock::new(|| {
        serde_json::from_str(include_str!("../../../content/characters/npc-looks.json"))
            .expect("Checked-in NPC looks must use supported modular parts")
    });
    &LOOKS
}

pub fn appearance(npc: Option<&str>, settings: Option<Settings>) -> Appearance {
    settings.and_then(|s| s.appearance).unwrap_or_else(|| {
        looks()
            .iter()
            .find(|look| look.npc.as_deref().is_some_and(|id| Some(id) == npc))
            .unwrap_or_else(|| looks().iter().find(|look| look.name == "Villager").unwrap())
            .appearance
    })
}
