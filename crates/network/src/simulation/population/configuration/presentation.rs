//! Read-only presentation metadata. This type cannot spawn creatures or create
//! a pursuit worker. The authoritative loader always computes the complete
//! checked route digest independently of any published client report.
use super::{
    Document, Inputs, Kind, Loaded, Result, authoring, contained, creatures, navigation, procedural,
};
use crate::{content::read_bounded, terrain::sha256};
use serde::Deserialize;
use std::{
    collections::{BTreeMap, BTreeSet},
    path::{Path, PathBuf},
};

pub(in crate::simulation::population) fn published_identity(
    routes: [u8; 32],
    inputs: [u8; 32],
) -> [u8; 32] {
    let mut bytes = b"theia-regional-population-v1\0".to_vec();
    bytes.extend(routes);
    bytes.extend(inputs);
    sha256(&bytes)
}

pub(super) fn digest(
    root: &Path,
    path: &Path,
    document: &Document,
    zone: &theia_zone::Zone,
    creature: &[u8],
    nav: &navigation::Store,
) -> Result<[u8; 32]> {
    let mut bytes = b"theia-regional-population-input-v1\0".to_vec();
    bytes.extend(nav.manifest().source);
    bytes.extend(nav.identity());
    bytes.extend(sha256(creature));
    bytes.extend(sha256(&read_bounded(path, super::MAX_BYTES)?));
    bytes.extend(sha256(&read_bounded(
        &contained(root, &document.zone)?,
        theia_zone::MAX_DOCUMENT_BYTES,
    )?));
    let mut files = BTreeSet::new();
    if root.join("creature.glb").try_exists()? {
        files.insert("creature.glb".to_owned());
    }
    for group in zone.spawn_groups.iter().filter(|g| g.enabled) {
        if let Some(kind) = Kind::wildlife(&group.creature) {
            files.insert(format!("wildlife/{}", kind.wildlife_file().unwrap()));
        }
        if let Some(model) = &group.model {
            let enemy = crate::targeting::Enemy::from_model(model).ok_or("Invalid enemy model")?;
            files.insert(format!("enemies/{}", enemy.file()));
        }
    }
    for model in files {
        let portrait = model.trim_end_matches(".glb").to_owned() + ".png";
        for (file, bound) in [(model, 8 * 1024 * 1024), (portrait, 256 * 1024)] {
            if file.ends_with(".png") && !root.join(&file).try_exists()? {
                continue;
            }
            let path = contained(root, &file)?;
            bytes.extend(file.as_bytes());
            bytes.push(0);
            bytes.extend(sha256(&read_bounded(&path, bound)?));
        }
    }
    Ok(sha256(&bytes))
}

#[derive(Deserialize)]
struct Report {
    population_export: Export,
}
#[derive(Deserialize)]
struct Export {
    input_digest: Option<Proof>,
    #[serde(default)]
    count: usize,
    #[serde(default)]
    population_identity: [u8; 32],
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Proof {
    inputs: [u8; 32],
    routes: [u8; 32],
}
impl Proof {
    fn verify(&self, inputs: Option<[u8; 32]>, identity: [u8; 32]) -> Result<()> {
        if inputs != Some(self.inputs) || identity != published_identity(self.routes, self.inputs) {
            return Err("Population presentation differs from the exported inputs".into());
        }
        Ok(())
    }
}

pub struct Presentation {
    identity: [u8; 32],
    count: usize,
    definition: creatures::Definition,
    respawn_ms: u32,
    bytes: Vec<u8>,
    names: BTreeMap<Kind, String>,
    enemies: Vec<(Kind, PathBuf)>,
    wildlife: Vec<(Kind, PathBuf)>,
}

impl Presentation {
    pub fn open(path: &Path, source: &procedural::Source) -> Result<Self> {
        let procedural::Source::Authored(store) = source else {
            return Err("Population presentation requires authored terrain".into());
        };
        let path = path.canonicalize()?;
        let directory = path.parent().ok_or("Missing population directory")?;
        let report = "population-export.json";
        if directory.join(report).try_exists()? {
            let report: Report = serde_json::from_slice(&read_bounded(
                &contained(directory, report)?,
                64 * 1024 * 1024,
            )?)?;
            if let Some(proof) = report.population_export.input_digest {
                let inputs = Inputs::open(&path, store)?;
                let identity = report.population_export.population_identity;
                proof.verify(inputs.digest, identity)?;
                // Verify every current tile against the bound navigation
                // manifest without constructing a second Landmass world.
                inputs.nav.verify()?;
                let mut names = BTreeMap::new();
                let mut wildlife = BTreeMap::new();
                let mut enemies = Vec::new();
                let mut count: usize = store
                    .contacts()
                    .filter_map(|contact| Some(usize::from(contact.settings?.assist?.wolves)))
                    .sum();
                let mut respawn_ms = None;
                for group in inputs.zone.spawn_groups.iter().filter(|g| g.enabled) {
                    count += usize::from(group.target_alive);
                    if let Some(kind) = Kind::wildlife(&group.creature) {
                        let file = kind.wildlife_file().ok_or("Missing wildlife model")?;
                        wildlife.insert(kind, contained(directory, &format!("wildlife/{file}"))?);
                        continue;
                    }
                    let binding = authoring::group_binding(group, inputs.definition.clone())?;
                    if group.id == inputs.document.group {
                        respawn_ms = Some(binding.respawn_ms());
                    }
                    for (kind, name) in binding.enemy_names {
                        let file = kind.enemy_file().ok_or("Missing enemy model")?;
                        enemies.push((kind, contained(directory, &format!("enemies/{file}"))?));
                        names.insert(kind, name);
                    }
                }
                count += inputs.field.as_ref().map_or(0, |field| field.rows.len());
                if count != report.population_export.count
                    || count > crate::targeting::MAX_POPULATION
                {
                    return Err(
                        "Population presentation count differs from the authored groups".into(),
                    );
                }
                return Ok(Self {
                    identity,
                    count,
                    definition: inputs.definition,
                    bytes: inputs.creature_bytes,
                    respawn_ms: respawn_ms.ok_or("Missing primary enemy group")?,
                    names,
                    enemies,
                    wildlife: wildlife.into_iter().collect(),
                });
            }
        }
        // Original packages still use the complete checked loader.
        let loaded = Loaded::open(&path, source)?;
        Ok(Self {
            identity: loaded.profile_identity(crate::targeting::profile_identity(store.identity())),
            count: loaded.count(),
            definition: loaded.definition().clone(),
            respawn_ms: loaded.respawn_ms(),
            names: loaded.enemy_names(),
            enemies: loaded.enemy_models()?,
            wildlife: loaded.wildlife_models()?,
            bytes: loaded.creature_bytes,
        })
    }
    pub fn identity(&self) -> [u8; 32] {
        self.identity
    }
    pub fn count(&self) -> usize {
        self.count
    }
    pub fn definition(&self) -> &creatures::Definition {
        &self.definition
    }
    pub fn respawn_ms(&self) -> u32 {
        self.respawn_ms
    }
    pub fn creature_bytes(&self) -> &[u8] {
        &self.bytes
    }
    pub fn enemy_names(&self) -> BTreeMap<Kind, String> {
        self.names.clone()
    }
    pub fn enemy_models(&self) -> &[(Kind, PathBuf)] {
        &self.enemies
    }
    pub fn wildlife_models(&self) -> &[(Kind, PathBuf)] {
        &self.wildlife
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn exported_routes_are_bound_to_every_current_input_and_the_authority_identity() {
        let mut proof = Proof {
            inputs: [1; 32],
            routes: [2; 32],
        };
        let identity = published_identity(proof.routes, proof.inputs);
        proof.verify(Some(proof.inputs), identity).unwrap();
        assert!(proof.verify(None, identity).is_err());
        assert!(proof.verify(Some([3; 32]), identity).is_err());
        assert!(proof.verify(Some(proof.inputs), [4; 32]).is_err());
        proof.routes[7] ^= 1;
        assert!(proof.verify(Some(proof.inputs), identity).is_err());
    }

    #[test]
    fn legacy_reports_provide_no_route_proof() {
        let report: Report =
            serde_json::from_str(r#"{"population_export":{"passed":true}}"#).unwrap();
        assert!(report.population_export.input_digest.is_none());
    }
}
