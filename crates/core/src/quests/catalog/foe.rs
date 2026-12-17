//! A group selector narrows a journal kill objective. It is never a creature
//! definition, loot recipe, XP type, or client-authored combat fact.
use crate::content::ContentId;
use std::num::NonZeroU64;

pub const ORDINARY_ID: &str = "theia.foe.enemy";
pub const BOSS_ID: &str = "theia.foe.boss";
const PREFIX: &str = "theia.foe.group.";

pub fn selector(group: NonZeroU64) -> ContentId {
    ContentId::new(&format!("{PREFIX}{group}")).expect("bounded numeric group selector")
}

pub fn group(id: &ContentId) -> Option<NonZeroU64> {
    let suffix = id.as_str().strip_prefix(PREFIX)?;
    if suffix.starts_with('0') || !suffix.bytes().all(|byte| byte.is_ascii_digit()) {
        return None;
    }
    suffix.parse().ok()
}

pub(super) fn checked(id: ContentId) -> super::Result<ContentId> {
    if id.as_str().starts_with(PREFIX) && group(&id).is_none() {
        return Err("Enemy group requires a canonical nonzero numeric ID");
    }
    Ok(id)
}
