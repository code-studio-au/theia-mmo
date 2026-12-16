//! Authored hostile appearance, rank and level. A model key cannot name an
//! arbitrary filesystem path. The ordered species codes are part of TG04.
use super::Kind;
const MAX_LEVEL: u8 = theia_core::progression::MAX_LEVELS as u8;

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct Enemy {
    species: u8,
    level: u8,
    boss: bool,
}

macro_rules! species {
    ($(($stem:literal, $name:literal)),+ $(,)?) => {
        const SPECIES: &[(&str, &str, &str)] = &[
            $(($stem, $name, concat!($stem, ".glb"))),+
        ];
    }
}

species!(
    ("goblin", "Goblin"),
    ("goblin_chief", "Goblin Chief"),
    ("pirate", "Pirate"),
    ("pirate_captain", "Pirate Captain"),
    ("skeleton", "Skeleton"),
    ("werewolf", "Werewolf"),
    ("witch", "Witch"),
    ("dark_elf", "Dark Elf"),
    ("giant", "Giant"),
    ("troll", "Troll"),
    ("demon", "Demon"),
    ("zombie", "Zombie"),
    ("golem", "Golem"),
    ("treant", "Treant"),
    ("spider", "Spider"),
    ("dragon", "Dragon"),
    ("cobra", "Cobra"),
    ("magma", "Magma"),
    ("bat", "Bat"),
    ("bee", "Bee"),
);
const _: () = assert!(SPECIES.len() <= 64);

impl Enemy {
    /// Canonical forms: theia.foe.goblin.3 and theia.foe.dragon.20.boss.
    pub fn from_model(model: &str) -> Option<Self> {
        let model = model.strip_prefix("theia.foe.")?;
        let boss = model.ends_with(".boss");
        let (species, level) = model
            .strip_suffix(".boss")
            .unwrap_or(model)
            .split_once('.')?;
        if level.starts_with('0') || !level.bytes().all(|c| c.is_ascii_digit()) {
            return None;
        }
        let species = SPECIES.iter().position(|s| s.0 == species)? as u8;
        let level: u8 = level.parse().ok()?;
        (1..=MAX_LEVEL).contains(&level).then_some(Self {
            species,
            level,
            boss,
        })
    }
    pub fn species(self) -> &'static str {
        SPECIES[usize::from(self.species)].0
    }
    pub fn file(self) -> &'static str {
        SPECIES[usize::from(self.species)].2
    }
    pub fn level(self) -> u8 {
        self.level
    }
    pub fn boss(self) -> bool {
        self.boss
    }
    /// Covenant playtest tuning. Incoming white attacks use the same level
    /// in the existing combat profile. These are Theia health values.
    pub(super) fn maximum_health(self) -> u32 {
        let level = u32::from(self.level);
        let ordinary = 26 + level * 15 + level * level;
        if self.boss { ordinary * 3 } else { ordinary }
    }
}

pub(crate) const ORDINARY_ID: &str = "theia.foe.enemy";
pub(crate) const BOSS_ID: &str = "theia.foe.boss";

impl Kind {
    /// Gameplay identities for grants. The shared attack template is
    /// deliberately independent of the qualifying kill for a quest or drop.
    pub(crate) fn enemy_id(self) -> Option<&'static str> {
        self.enemy_group()
            .map(|_| if self.boss() { BOSS_ID } else { ORDINARY_ID })
    }

    pub fn enemy_group(self) -> Option<u64> {
        match self {
            Self::Enemy { group, .. } => Some(group),
            _ => None,
        }
    }
    pub fn enemy_file(self) -> Option<&'static str> {
        match self {
            Self::Enemy { enemy, .. } => Some(enemy.file()),
            _ => None,
        }
    }
    pub fn enemy_name(self) -> Option<&'static str> {
        match self {
            Self::Enemy { enemy, .. } => Some(SPECIES[usize::from(enemy.species)].1),
            _ => None,
        }
    }
    pub fn boss(self) -> bool {
        matches!(self, Self::Enemy { enemy, .. } if enemy.boss())
    }
    /// The group ID identifies a checked, digest-bound display name on
    /// both peers. The live entity key still changes on every respawn.
    pub(crate) fn encode(self) -> [u8; 11] {
        let mut bytes = [0; 11];
        bytes[0] = match self {
            Self::Creature => 0,
            Self::Rabbit => 1,
            Self::Fox => 2,
            Self::Deer => 8,
            Self::Boar => 9,
            Self::Goat => 10,
            Self::Sheep => 11,
            Self::Squirrel => 12,
            Self::Hen => 13,
            Self::Reindeer => 14,

            Self::NeutralWolf => 3,
            Self::DangerousWolf => 4,
            Self::VeteranNeutralWolf => 5,
            Self::VeteranDangerousWolf => 6,
            Self::Enemy {
                enemy,
                group,
                neutral,
            } => {
                bytes[1] = enemy.species | (u8::from(enemy.boss) << 6) | (u8::from(neutral) << 7);
                bytes[2] = enemy.level;
                bytes[3..].copy_from_slice(&group.to_le_bytes());
                7
            }
        };
        bytes
    }
    pub(crate) fn decode(bytes: &[u8]) -> Option<Self> {
        if bytes.len() != 11 || (bytes[0] != 7 && bytes[1..].iter().any(|&b| b != 0)) {
            return None;
        }
        Some(match bytes[0] {
            0 => Self::Creature,
            1 => Self::Rabbit,
            2 => Self::Fox,
            8 => Self::Deer,
            9 => Self::Boar,
            10 => Self::Goat,
            11 => Self::Sheep,
            12 => Self::Squirrel,
            13 => Self::Hen,
            14 => Self::Reindeer,

            3 => Self::NeutralWolf,
            4 => Self::DangerousWolf,
            5 => Self::VeteranNeutralWolf,
            6 => Self::VeteranDangerousWolf,
            7 => {
                let group = u64::from_le_bytes(bytes[3..].try_into().ok()?);
                let species = bytes[1] & 63;
                let level = bytes[2];
                if group == 0
                    || usize::from(species) >= SPECIES.len()
                    || !(1..=MAX_LEVEL).contains(&level)
                {
                    return None;
                }
                Self::Enemy {
                    enemy: Enemy {
                        species,
                        level,
                        boss: bytes[1] & 64 != 0,
                    },
                    group,
                    neutral: bytes[1] & 128 != 0,
                }
            }
            _ => return None,
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn catalogue_names_and_levels_use_canonical_checked_wire_fields() {
        for &(stem, name, file) in SPECIES {
            for (suffix, boss) in [("", false), (".boss", true)] {
                let enemy = Enemy::from_model(&format!("theia.foe.{stem}.20{suffix}")).unwrap();
                assert_eq!(enemy.species(), stem);
                let kind = Kind::Enemy {
                    enemy,
                    group: u64::MAX,
                    neutral: !boss,
                };
                assert_eq!(kind.enemy_file(), Some(file));
                assert_eq!(kind.enemy_name(), Some(name));
                assert_eq!(kind.authored_level(), Some(20));
                assert_eq!(kind.maximum_health(), Some(if boss { 2178 } else { 726 }));
                assert_eq!(kind.boss(), boss);
                assert_eq!(kind.neutral(), !boss);
                assert_eq!(Kind::decode(&kind.encode()), Some(kind));
                for (index, value) in [(0, 255), (1, 63), (2, 0), (2, MAX_LEVEL + 1)] {
                    let mut invalid = kind.encode();
                    invalid[index] = value;
                    assert!(Kind::decode(&invalid).is_none());
                }
            }
        }
        for key in [
            "goblin.0",
            "goblin.33",
            "goblin.01",
            "goblin.+1",
            "goblin.50.boss.boss",
            "dragon.glb",
            "../goblin.1",
            "horse.2",
        ] {
            assert!(Enemy::from_model(&format!("theia.foe.{key}")).is_none());
        }
    }
}
