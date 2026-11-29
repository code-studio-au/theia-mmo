//! Covenant damage growth applied to starting damage before Classic mitigation.
use theia_core::{damage::Amount, progression::MAX_LEVELS, resources::MAX_VALUE};

pub(super) fn scaled(amount: Amount, level: u8, per_level_bp: u32) -> crate::Result<Amount> {
    if usize::from(level) > MAX_LEVELS {
        return Err("Attack level outside progression bounds".into());
    }
    Ok(amount.scale_bp(10_000 + u32::from(level.saturating_sub(1)) * per_level_bp)?)
}

pub(super) fn valid_health(health: u32, baseline: u32, level: u8) -> bool {
    (1..=if level == 0 { baseline } else { MAX_VALUE }).contains(&health)
}

// Valid rolls occupy 20 bits (one million maximum). Keeping the level in the
// high byte preserves fixed event lengths and byte-identical legacy facts.
pub(crate) fn pack(roll: u32, level: u8) -> crate::Result<u32> {
    if roll > theia_core::damage::MAX_VALUE || usize::from(level) > MAX_LEVELS {
        return Err("Damage roll or attack level outside bounds".into());
    }
    Ok(roll | (u32::from(level) << 24))
}

pub(crate) fn unpack(value: u32) -> crate::Result<(u32, u8)> {
    let roll = value & 0x00ff_ffff;
    let level = (value >> 24) as u8;
    pack(roll, level)?;
    Ok((roll, level))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn levels_preserve_legacy_rolls_and_scale_damage_before_rounding() {
        let starting = Amount::fixed(20).unwrap();
        assert_eq!(pack(20, 0).unwrap(), 20);
        assert_eq!(unpack(pack(20, 9).unwrap()).unwrap(), (20, 9));
        assert!(pack(20, 255).is_err());
        assert!(unpack(0x00ff_ffff).is_err());
        assert_eq!(scaled(starting, 1, 1500).unwrap().floor(), 20);
        assert_eq!(scaled(starting, 4, 1500).unwrap().floor(), 29);
        assert_eq!(scaled(starting, 9, 1100).unwrap().floor(), 37);
        assert!(valid_health(265, 100, 1));
        assert!(!valid_health(265, 100, 0));
    }
}
