//! Server-owned static targets and explicit opt-in profile identity; no physics bodies.
use theia_core::{coordinates::GlobalPosition, identity::EntityKey};

pub const MAX_TARGETS: usize = 16;
/// Authoritative lives across an authored world. The per-client wire budget is
/// smaller and retains the selected target and nearest candidates.
pub const MAX_POPULATION: usize = 48;
pub const MAX_HOSTILES: usize = 32;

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
}

impl Kind {
    pub fn wildlife(id: &str) -> Option<Self> {
        match id {
            "theia.wildlife.rabbit" => Some(Self::Rabbit),
            "theia.wildlife.fox" => Some(Self::Fox),
            _ => None,
        }
    }

    pub fn wildlife_id(self) -> Option<&'static str> {
        match self {
            Self::Rabbit => Some("theia.wildlife.rabbit"),
            Self::Fox => Some("theia.wildlife.fox"),
            _ => None,
        }
    }

    pub fn wildlife_name(self) -> Option<&'static str> {
        match self {
            Self::Rabbit => Some("Rabbit"),
            Self::Fox => Some("Fox"),
            _ => None,
        }
    }

    pub fn wildlife_file(self) -> Option<&'static str> {
        match self {
            Self::Rabbit => Some("rabbit.glb"),
            Self::Fox => Some("fox.glb"),
            _ => None,
        }
    }

    pub(crate) fn maximum_health(self) -> Option<u32> {
        match self {
            Self::Creature => None,
            Self::Rabbit => Some(1),
            Self::Fox => Some(2),
            Self::NeutralWolf => Some(55),
            Self::DangerousWolf => Some(150),
            Self::VeteranNeutralWolf => Some(180),
            Self::VeteranDangerousWolf => Some(265),
        }
    }

    pub fn neutral(self) -> bool {
        matches!(
            self,
            Self::NeutralWolf | Self::VeteranNeutralWolf | Self::Rabbit | Self::Fox
        )
    }

    pub fn authored_level(self) -> Option<u8> {
        match self {
            Self::Rabbit | Self::Fox => Some(1),
            Self::NeutralWolf => Some(2),
            Self::DangerousWolf => Some(4),
            Self::VeteranNeutralWolf => Some(6),
            Self::VeteranDangerousWolf => Some(9),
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
    let mut bytes = b"theia-targeting-profile-v3\0".to_vec();
    bytes.extend(terrain);
    crate::terrain::sha256(&bytes)
}
