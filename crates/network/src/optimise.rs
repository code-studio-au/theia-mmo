//! Independent controls for offline qualification. Normal builds have no runtime switch.
pub const METRICS: u8 = 1;
pub const VIEW: u8 = 2;
pub const CONTACT: u8 = 4;
pub const SCRATCH: u8 = 8;
pub const PUBLISH: u8 = 16;
pub const WINDOW: u8 = 32;
pub const TARGET: u8 = 64;
pub const AI: u8 = 128;
#[cfg(feature = "r17l-qualify")]
pub fn enabled(bit: u8) -> bool {
    static MASK: std::sync::OnceLock<u8> = std::sync::OnceLock::new();
    *MASK.get_or_init(|| {
        std::env::var("R17L_OPT_MASK").map_or(255, |s| s.parse().expect("invalid mask"))
    }) & bit
        != 0
}
#[cfg(not(feature = "r17l-qualify"))]
pub const fn enabled(_: u8) -> bool {
    true
}
