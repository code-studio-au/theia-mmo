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
    pub stature: Option<Stature>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub assist: Option<Assist>,
}

/// Art proportions for an authored NPC rig. Authored feet, gameplay reach
/// and movement always use the original server coordinates.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Stature {
    Dwarven,
    Aelari,
    Korrath,
}

impl Settings {
    pub fn visual_scale(self) -> [f32; 3] {
        match self.stature {
            None => [1.; 3],
            Some(Stature::Dwarven) => [0.98, 0.79, 0.98],
            Some(Stature::Aelari) => [0.98, 1.04, 0.98],
            Some(Stature::Korrath) => [1.16, 1.12, 1.16],
        }
    }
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

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn stature_is_optional_bounded_and_independent_of_assistance() {
        let standard: Settings = serde_json::from_str("{}").unwrap();
        assert_eq!(standard.visual_scale(), [1.; 3]);
        assert_eq!(serde_json::to_string(&standard).unwrap(), "{}");
        for (name, height) in [("dwarven", 0.79), ("aelari", 1.04), ("korrath", 1.12)] {
            let look: Settings =
                serde_json::from_value(serde_json::json!({"stature": name})).unwrap();
            assert_eq!(look.visual_scale()[1], height);
            assert_eq!(look.assist, None);
        }
        assert!(serde_json::from_str::<Settings>(r#"{"stature":[9,9,9]}"#).is_err());
    }
}
