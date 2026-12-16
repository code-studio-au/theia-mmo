//! Server-owned static targets and explicit opt-in profile identity; no physics bodies.
use theia_core::{coordinates::GlobalPosition, identity::EntityKey};

mod enemy;
pub use enemy::Enemy;
pub(crate) use enemy::{BOSS_ID, ORDINARY_ID};

pub const MAX_TARGETS: usize = 16;
/// A single checked home instantiates one non-boss enemy or animal.
pub const MAX_FIELD_HOMES: usize = 196_608;
/// Authoritative lives across an authored world. The per-client wire budget is
/// smaller and retains the selected target and nearest candidates.
pub const MAX_POPULATION: usize = theia_zone::spawn_groups::MAX_REQUESTED_ALIVE + MAX_FIELD_HOMES;
pub const MAX_HOSTILES: usize = MAX_POPULATION;

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, PartialOrd, Ord)]
#[repr(u8)]
pub enum Kind {
    #[default]
    Creature = 0,
    Rabbit = 1,
    Fox = 2,
    NeutralWolf = 3,
    DangerousWolf = 4,
    VeteranNeutralWolf = 5,
    VeteranDangerousWolf = 6,
    Enemy {
        enemy: Enemy,
        group: u64,
        neutral: bool,
    } = 7,
    Deer = 8,
    Boar = 9,
    Goat = 10,
    Sheep = 11,
    Squirrel = 12,
    Hen = 13,
    Reindeer = 14,
}

/// Neutral models other than the rabbit share the three-clip fox contract.
const WILDLIFE: &[(Kind, &str, &str, &str)] = &[
    (
        Kind::Rabbit,
        "theia.wildlife.rabbit",
        "Rabbit",
        "rabbit.glb",
    ),
    (Kind::Fox, "theia.wildlife.fox", "Fox", "fox.glb"),
    (Kind::Deer, "theia.wildlife.deer", "Deer", "deer.glb"),
    (Kind::Boar, "theia.wildlife.boar", "Boar", "boar.glb"),
    (Kind::Goat, "theia.wildlife.goat", "Goat", "goat.glb"),
    (Kind::Sheep, "theia.wildlife.sheep", "Sheep", "sheep.glb"),
    (
        Kind::Squirrel,
        "theia.wildlife.squirrel",
        "Squirrel",
        "squirrel.glb",
    ),
    (Kind::Hen, "theia.wildlife.hen", "Hen", "hen.glb"),
    (
        Kind::Reindeer,
        "theia.wildlife.reindeer",
        "Reindeer",
        "reindeer.glb",
    ),
];

impl Kind {
    pub fn wildlife(id: &str) -> Option<Self> {
        WILDLIFE.iter().find(|v| v.1 == id).map(|v| v.0)
    }

    pub fn wildlife_id(self) -> Option<&'static str> {
        WILDLIFE.iter().find(|v| v.0 == self).map(|v| v.1)
    }

    pub fn wildlife_name(self) -> Option<&'static str> {
        WILDLIFE.iter().find(|v| v.0 == self).map(|v| v.2)
    }

    pub fn wildlife_file(self) -> Option<&'static str> {
        WILDLIFE.iter().find(|v| v.0 == self).map(|v| v.3)
    }

    pub fn maximum_health(self) -> Option<u32> {
        match self {
            Self::Creature => None,
            Self::Rabbit => Some(1),
            Self::Fox
            | Self::Deer
            | Self::Boar
            | Self::Goat
            | Self::Sheep
            | Self::Squirrel
            | Self::Hen
            | Self::Reindeer => Some(2),
            Self::NeutralWolf => Some(55),
            Self::DangerousWolf => Some(150),
            Self::VeteranNeutralWolf => Some(180),
            Self::VeteranDangerousWolf => Some(265),
            Self::Enemy { enemy, .. } => Some(enemy.maximum_health()),
        }
    }

    pub fn neutral(self) -> bool {
        self.wildlife_id().is_some()
            || matches!(
                self,
                Self::NeutralWolf | Self::VeteranNeutralWolf | Self::Enemy { neutral: true, .. }
            )
    }

    /// Only the original pursuing creature and aggressive wolves hunt prey.
    /// A hostile to a player can still share an animal's grazing ground.
    pub(crate) fn hunts_wildlife(self) -> bool {
        matches!(
            self,
            Self::Creature | Self::DangerousWolf | Self::VeteranDangerousWolf
        )
    }

    pub fn authored_level(self) -> Option<u8> {
        match self {
            Self::Rabbit
            | Self::Fox
            | Self::Deer
            | Self::Boar
            | Self::Goat
            | Self::Sheep
            | Self::Squirrel
            | Self::Hen
            | Self::Reindeer => Some(1),
            Self::NeutralWolf => Some(2),
            Self::DangerousWolf => Some(4),
            Self::VeteranNeutralWolf => Some(6),
            Self::VeteranDangerousWolf => Some(9),
            Self::Enemy { enemy, .. } => Some(enemy.level()),
            Self::Creature => None,
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Target {
    pub key: EntityKey,
    pub kind: Kind,
    /// Authoritative body centre in checked global metres.
    pub position: GlobalPosition,
}
#[derive(Clone, Debug)]
pub struct Snapshot {
    /// Selected hostile; members never enter the hostile candidate list.
    pub selected: Option<EntityKey>,
    pub selected_member: Option<EntityKey>,
    pub targets: Vec<Target>,
}
/// Superseding local choice. None in the watch mailbox means no request yet;
/// a Choice containing None explicitly clears selection.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Choice {
    pub target: Option<theia_core::identity::EntityId>,
}
/// Match the existing player snapshot's bounded XZ relevance policy.
/// This is neither line of sight nor an ability hit/range test.
pub(crate) fn relevant(from: GlobalPosition, to: GlobalPosition) -> bool {
    let a = from.metres();
    let b = to.metres();
    (a[0] - b[0]).abs() <= 1024. && (a[2] - b[2]).abs() <= 1024.
}

/// Bind this opt-in protocol profile independently of immutable terrain identity.
pub fn profile_identity(terrain: [u8; 32]) -> [u8; 32] {
    let mut bytes = b"theia-targeting-profile-v4\0".to_vec();
    bytes.extend(terrain);
    crate::terrain::sha256(&bytes)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn neutral_wildlife_have_distinct_models_and_never_use_hostile_rewards() {
        for &(kind, id, name, file) in WILDLIFE {
            assert_eq!(Kind::wildlife(id), Some(kind));
            assert_eq!(kind.wildlife_id(), Some(id));
            assert_eq!(kind.wildlife_name(), Some(name));
            assert_eq!(kind.wildlife_file(), Some(file));
            assert_eq!(kind.enemy_id(), None);
            assert_eq!(kind.authored_level(), Some(1));
            assert_eq!(
                kind.maximum_health(),
                Some(if kind == Kind::Rabbit { 1 } else { 2 })
            );
            assert!(kind.neutral());
            assert!(!kind.hunts_wildlife());
            assert_eq!(Kind::decode(&kind.encode()), Some(kind));
        }
    }

    #[test]
    fn only_predators_interrupt_wildlife_excursions() {
        for hunter in [
            Kind::Creature,
            Kind::DangerousWolf,
            Kind::VeteranDangerousWolf,
        ] {
            assert!(hunter.hunts_wildlife());
        }
        for other in [
            Kind::NeutralWolf,
            Kind::VeteranNeutralWolf,
            Kind::Enemy {
                enemy: Enemy::from_model("theia.foe.goblin.3").unwrap(),
                group: 101001,
                neutral: false,
            },
        ] {
            assert!(!other.hunts_wildlife());
        }
    }
}
