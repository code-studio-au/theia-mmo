//! Saved lists of scenery assets for biome and named-region authoring.
use super::{Biome, regions::Regions};
use crate::{Result, require};
use serde::{Deserialize, Serialize};
use std::collections::BTreeSet;
use theia_core::content::ContentId;

const MAX_MODELS: usize = 64;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Scope {
    Biome(Biome),
    Region(u8),
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Set {
    pub scope: Scope,
    pub models: Vec<String>,
}

impl Set {
    pub(crate) fn validate(&self, regions: Option<&Regions>) -> Result<()> {
        match self.scope {
            Scope::Biome(_) => (),
            Scope::Region(id) => require(
                regions
                    .is_some_and(|regions| regions.map.names.iter().any(|region| region.id == id)),
                "Scenery set uses an unknown region",
            )?,
        }
        let mut seen = BTreeSet::new();
        require(
            self.models.len() <= MAX_MODELS
                && self
                    .models
                    .iter()
                    .all(|model| ContentId::new(model).is_some() && seen.insert(model)),
            "Scenery sets need up to 64 unique catalogue IDs",
        )
    }
}
