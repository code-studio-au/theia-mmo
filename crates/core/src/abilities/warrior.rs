//! Warrior training profiles. One equipment/path preset per private test realm.
//! These IDs opt in explicitly. Legacy spell and sword catalogues keep mana.
pub const SLASH: &str = "theia.warrior.slash";
pub const CUT: &str = "theia.warrior.driving-cut";
pub const BASTION: &str = "theia.warrior.shield-drive";
pub const BREAKER: &str = "theia.warrior.splintering-blow";
pub const SKIRMISHER: &str = "theia.warrior.twin-cut";

pub struct Skill {
    pub path: &'static str,
    pub levels: &'static [u8],
    pub bonuses: &'static [u32],
    pub gain: u32,
    pub cost: u32,
}

impl Skill {
    pub fn rank(&self, level: u8) -> usize {
        self.levels.partition_point(|required| *required <= level)
    }
    pub fn bonus_above_base(&self, level: u8) -> u32 {
        self.bonuses[self.rank(level).saturating_sub(1)] - self.bonuses[0]
    }
}

/// The company catalogue binds shared skills to the same kit as the signature.
pub fn kit(id: &str) -> Option<&'static str> {
    match id {
        BASTION | SLASH | CUT => Some("theia.warrior.bastion"),
        BREAKER | "theia.warrior.breaker.slash" | "theia.warrior.breaker.driving-cut" => {
            Some("theia.warrior.breaker")
        }
        SKIRMISHER | "theia.warrior.skirmisher.slash" | "theia.warrior.skirmisher.driving-cut" => {
            Some("theia.warrior.skirmisher")
        }
        _ => None,
    }
}

pub fn skill(id: &str) -> Option<Skill> {
    let (path, levels, bonuses, gain, cost): (&str, &[u8], &[u32], u32, u32) = match id {
        SLASH | "theia.warrior.breaker.slash" | "theia.warrior.skirmisher.slash" => {
            ("Warrior", &[1, 12, 28, 48, 68], &[5, 11, 20, 31, 42], 12, 0)
        }
        CUT | "theia.warrior.breaker.driving-cut" | "theia.warrior.skirmisher.driving-cut" => (
            "Warrior",
            &[4, 18, 34, 54, 74],
            &[11, 25, 41, 60, 79],
            0,
            25,
        ),
        BASTION => ("Bastion", &[10, 26, 46, 66], &[9, 17, 27, 37], 0, 0),
        BREAKER => ("Breaker", &[10, 26, 46, 66], &[14, 27, 44, 60], 0, 15),
        SKIRMISHER => ("Skirmisher", &[10, 26, 46, 66], &[10, 19, 30, 41], 14, 0),
        _ => return None,
    };
    Some(Skill {
        path,
        levels,
        bonuses,
        gain,
        cost,
    })
}
#[test]
fn rank_boundaries_and_momentum() {
    for id in [SLASH, CUT, BASTION, BREAKER, SKIRMISHER] {
        let s = skill(id).unwrap();
        for (i, &level) in s.levels.iter().enumerate() {
            assert_eq!(s.rank(level - 1), i);
            assert_eq!(s.rank(level), i + 1);
            assert_eq!(s.bonus_above_base(level) + s.bonuses[0], s.bonuses[i]);
        }
        assert!(s.cost == 0 || s.gain == 0);
    }
}
