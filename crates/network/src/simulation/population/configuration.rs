//! Bounded startup configuration shared by authority and client identity setup.
use super::{Binding, EscortPack, Wildlife, authoring};
use crate::{Result, navigation, procedural, simulation::creatures, targeting::Kind};
use navigation::spawn_preparation::FieldReport;
use serde::Deserialize;
use std::path::{Component, Path, PathBuf};
use theia_core::coordinates::GlobalPosition;

const MAX_BYTES: u64 = 4096;

mod field;
mod field_cache;
mod presentation;
pub use field::read_field;
pub use presentation::Presentation;
pub(super) use presentation::published_identity;

/// Keep pools separate from singleton configuration and unqualified grant modes.
pub fn validate_launch(args: &[String]) -> Result<()> {
    let count = args
        .iter()
        .filter(|a| a.as_str() == "--population-config")
        .count();
    if count == 0 {
        return Ok(());
    }
    if count != 1 {
        return Err("Choose one population configuration".into());
    }
    for required in [
        "--authored-world",
        "--prediction",
        "--classic",
        "--combat-catalog",
    ] {
        if !args.iter().any(|a| a == required) {
            return Err(format!("Population configuration requires {required}").into());
        }
    }
    for unsupported in ["--creature-profile", "--navigation"] {
        if args.iter().any(|a| a == unsupported) {
            return Err(format!("Population configuration does not support {unsupported}").into());
        }
    }
    if args
        .iter()
        .any(|a| matches!(a.as_str(), "--progression-catalog" | "--reward-catalog"))
        && !args.iter().any(|a| a == "--creature-credit")
    {
        return Err("Population grants require explicit solo creature credit".into());
    }
    Ok(())
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Document {
    schema: u32,
    zone: String,
    group: u64,
    creature: String,
    navigation: String,
    minimum_spacing_metres: f64,
    access_from: [f64; 3],
    #[serde(default)]
    access_path: Option<u64>,
    /// The raw schema-4 configuration participates in the input digest.
    /// Omitting this flag preserves previously published route identities.
    #[serde(default)]
    field_enemy_patrols: bool,
}

struct Inputs {
    root: PathBuf,
    document: Document,
    zone: theia_zone::Zone,
    creature_bytes: Vec<u8>,
    definition: creatures::Definition,
    nav: navigation::Store,
    digest: Option<[u8; 32]>,
    field: Option<field::Homes>,
}
impl Inputs {
    fn open(path: &Path, store: &crate::authored_world::Store) -> Result<Self> {
        let path = path.canonicalize()?;
        let root = path
            .parent()
            .ok_or("Population configuration has no directory")?;
        let config = crate::content::read_bounded(&path, MAX_BYTES)?;
        let document: Document = serde_json::from_slice(&config)?;
        if !matches!(
            (document.schema, document.access_path),
            (1, None) | (2, Some(_)) | (3 | 4, _)
        ) {
            return Err("Unsupported population configuration schema".into());
        }
        // Digest exactly the bytes we parse, even if staging paths change.
        let bytes = crate::content::read_bounded(
            &contained(root, &document.zone)?,
            theia_zone::MAX_DOCUMENT_BYTES,
        )?;
        let ground = store.imported().map(|ground| &***ground);
        let zone = theia_zone::Zone::from_json_with_ground(&bytes, ground)?;
        let zone_hash = crate::terrain::sha256(&bytes);
        drop(bytes);
        let mut profile = theia_core::preparation::Profile::start();
        let creature_bytes = crate::content::read_bounded(
            &contained(root, &document.creature)?,
            creatures::MAX_PROFILE_BYTES as u64,
        )?;
        let definition = creatures::Definition::from_json(&creature_bytes)?;
        // Refuse unresolved behavior/model/count before opening navigation.
        let primary = zone
            .spawn_groups
            .iter()
            .find(|g| g.id == document.group && g.enabled)
            .ok_or("Missing or disabled primary spawn group")?;
        authoring::group_binding(primary, definition.clone())?;
        let nav =
            navigation::Store::open(&contained(root, &document.navigation)?, store.identity())?;
        let mut digest = if document.schema == 4 {
            Some(presentation::digest(
                root,
                &config,
                zone_hash,
                &zone,
                &creature_bytes,
                &nav,
            )?)
        } else {
            None
        };
        profile.mark("population_assets");
        let field = field::Homes::open(root, &zone, &mut digest, document.field_enemy_patrols)?;
        profile.mark("field_proposals");
        Ok(Self {
            root: root.to_path_buf(),
            document,
            zone,
            creature_bytes,
            definition,
            nav,
            digest,
            field,
        })
    }
}

/// Fully prepared before simulation or network admission.
pub struct Loaded {
    prepared: navigation::spawn_preparation::Prepared,
    binding: Binding,
    creature_bytes: Vec<u8>,
    navigation: navigation::Store,
    query: std::sync::Arc<navigation::query::Query>,
    destinations: Vec<theia_zone::markers::Marker>,
    directory: PathBuf,
    cache_format: &'static str,
    checked_groups: Option<Vec<field_cache::Group>>,
}
impl Loaded {
    pub fn open(path: &Path, source: &procedural::Source) -> Result<Self> {
        Ok(Self::load(path, source, false, None)?.0)
    }
    /// Legacy patrol cache. All homes and authored groups receive live checks.
    pub fn open_with_field_cache(
        path: &Path,
        source: &procedural::Source,
        cache_path: &Path,
        expected: [u8; 32],
    ) -> Result<Self> {
        Self::load_cached(path, source, cache_path, expected, None)
    }
    /// Only for a trusted release pin supplied independently of the playtest
    /// package. Restore prechecked field homes for the exact server executable.
    pub fn open_with_release_field_cache(
        path: &Path,
        source: &procedural::Source,
        cache_path: &Path,
        expected: [u8; 32],
        build: [u8; 32],
    ) -> Result<Self> {
        Self::load_cached(path, source, cache_path, expected, Some(build))
    }
    fn load_cached(
        path: &Path,
        source: &procedural::Source,
        cache_path: &Path,
        expected: [u8; 32],
        build: Option<[u8; 32]>,
    ) -> Result<Self> {
        let bytes = crate::content::read_bounded(cache_path, field_cache::MAX_BYTES)?;
        let cache = field_cache::Cache::parse(&bytes, expected, build)?;
        let loaded = Self::load(path, source, false, Some(cache))?.0;
        if loaded.route_identity() != cache.routes {
            return Err("Cached excursions disagree with the checked population identity".into());
        }
        Ok(loaded)
    }
    /// Produce a release artifact only after full, strict offline validation.
    pub fn field_cache_bytes(&self) -> Result<Vec<u8>> {
        self.encode_field_cache(None)
    }
    /// Include the strictly checked spawn feet and pin them to the executable
    /// that performed the validation.
    pub fn release_field_cache_bytes(&self, build: [u8; 32]) -> Result<Vec<u8>> {
        let start = self
            .binding
            .field_start
            .ok_or("Missing checked field homes")?;
        self.encode_field_cache(Some(field_cache::ReleaseHomes {
            build,
            feet: &self.prepared.points()[start..],
        }))
    }
    /// Report the verified artifact format used for this load.
    pub fn field_cache_format(&self) -> &'static str {
        self.cache_format
    }
    fn encode_field_cache(
        &self,
        release: Option<field_cache::ReleaseHomes<'_>>,
    ) -> Result<Vec<u8>> {
        let groups = self
            .checked_groups
            .as_deref()
            .ok_or("Field cache requires a fully checked population with field homes")?;
        field_cache::encode(
            self.binding.inputs.ok_or("Missing field input identity")?,
            self.route_identity(),
            self.field_routes(),
            groups,
            &self.binding.roaming,
            release,
        )
    }
    /// Editor-only admission of proposed homes in a staging directory.
    /// Full authority preparation rechecks every published home; the trusted
    /// release cache is built only from that strict preparation.
    pub fn open_for_export(
        path: &Path,
        source: &procedural::Source,
    ) -> Result<(Self, FieldReport)> {
        Self::load(path, source, true, None)
    }
    fn load(
        path: &Path,
        source: &procedural::Source,
        for_export: bool,
        mut cache: Option<field_cache::Cache<'_>>,
    ) -> Result<(Self, FieldReport)> {
        let procedural::Source::Authored(store) = source else {
            return Err("Population configuration requires an authored world".into());
        };
        let started = std::time::Instant::now();
        let profile = std::env::var_os("THEIA_STARTUP_PROFILE").is_some();
        let milestone = |name: &str| {
            if profile {
                println!(
                    "population_load_ms {name} {}",
                    started.elapsed().as_millis()
                );
            }
        };
        let Inputs {
            root,
            document,
            zone,
            creature_bytes,
            definition,
            nav,
            mut digest,
            field,
        } = Inputs::open(path, store)?;
        if let Some(cache) = cache
            && (for_export
                || digest != Some(cache.inputs)
                || field.as_ref().is_none_or(|f| f.rows.is_empty()))
        {
            return Err("Field cache does not match population inputs".into());
        }
        milestone("inputs");
        let checks = navigation::spawn_preparation::Checks::new(store, &nav)?;
        milestone("navigation");
        let (access, access_identity) = if let Some(path_id) = document.access_path {
            let waypoints =
                authoring::access_waypoints(&zone, document.group, path_id, document.access_from)?;
            let route = checks.route(&waypoints)?;
            let end = route
                .last()
                .ok_or("Empty population access route")?
                .metres();
            let mut identity = b"theia-population-access-v1\0".to_vec();
            identity.extend(path_id.to_le_bytes());
            identity.extend(serde_json::to_vec(&waypoints)?);
            for point in &route {
                for value in point.metres() {
                    identity.extend(value.to_le_bytes());
                }
            }
            (end, Some(crate::terrain::sha256(&identity)))
        } else {
            (document.access_from, None)
        };
        let (mut prepared, mut binding) = authoring::prepare_group(
            &zone,
            zone.spawn_groups
                .iter()
                .find(|g| g.enabled && g.id == document.group)
                .ok_or("Missing primary spawn group")?,
            definition,
            &checks,
            document.minimum_spacing_metres,
            authoring::Access::From(access),
        )?;
        let extra_paths: Vec<_> = zone
            .paths
            .iter()
            .filter(|p| Some(p.id) != document.access_path)
            .collect();
        let destinations: Vec<_> = zone
            .markers
            .iter()
            .filter(|m| m.kind == theia_zone::markers::MarkerKind::Quest)
            .cloned()
            .collect();
        for contact in store.contacts() {
            let Some(assist) = contact.settings.and_then(|settings| settings.assist) else {
                continue;
            };
            if binding.definition().aggro().is_none() {
                return Err("Escort assistance requires an aggressive wolf definition".into());
            }
            let marker = destinations
                .iter()
                .find(|m| Some(m.id) == contact.escort_destination)
                .ok_or("Escort wolves need the authored meeting point")?;
            let [x, y, z] = marker.position;
            let span = (f64::from(assist.range_metres) * 0.6).min(7.);
            let request = navigation::spawn_candidates::Request {
                schema: 1,
                id: format!("escort.{}", marker.id),
                volume: theia_core::spawn_volume::PolygonVolume::new(
                    vec![
                        [x - span, z - span],
                        [x + span, z - span],
                        [x + span, z + span],
                        [x - span, z + span],
                    ],
                    y - 3.,
                    y + 3.,
                )?,
                count: usize::from(assist.wolves),
                seed: marker.id,
                minimum_spacing_metres: 2.5,
                access_from: marker.position,
            };
            let pack = checks.group(&request)?.0.into_prepared()?;
            let approaches = pack
                .points()
                .iter()
                .map(|point| {
                    checks
                        .route(&[marker.position, point.metres()])?
                        .into_iter()
                        .map(|feet| {
                            let [x, y, z] = feet.metres();
                            theia_core::coordinates::GlobalPosition::new([
                                x,
                                y + f64::from(crate::world::PAWN_Y),
                                z,
                            ])
                            .ok_or_else(|| "Invalid escort approach position".into())
                        })
                        .collect::<Result<Vec<_>>>()
                })
                .collect::<Result<Vec<_>>>()?;
            let slots = prepared.append(pack)?;
            let npc = theia_core::content::ContentId::new(&contact.npc)
                .ok_or("Invalid escort NPC identity")?;
            binding.escorts.insert(
                npc,
                EscortPack {
                    assist,
                    slots,
                    approaches,
                },
            );
        }
        milestone("primary_escorts");
        let mut requests = Vec::new();
        for group in zone
            .spawn_groups
            .iter()
            .filter(|g| g.enabled && g.id != document.group)
        {
            if document.schema < 3 {
                return Err("Additional spawn groups require population schema 3 or 4".into());
            }
            let kind = Kind::wildlife(&group.creature);
            if binding.definition().aggro().is_none()
                || (kind.is_some() && group.roam_radius_metres <= 0.)
            {
                return Err(
                    "Additional groups need a pursuing primary population; wildlife needs roaming"
                        .into(),
                );
            }
            let definition = if let Some(kind) = kind {
                creatures::Definition::wildlife(kind).expect("Recognised wildlife")
            } else if document.schema == 4
                && group.creature == binding.definition().id().as_str()
                && group.respawn_seconds * 1000 == binding.respawn_ms()
            {
                binding.definition().clone()
            } else {
                return Err("Additional hostile groups need the same pursuing definition and respawn delay in schema 4".into());
            };
            requests.push(authoring::GroupRequest {
                group,
                definition,
                access: (document.schema != 4).then_some(authoring::Access::From(access)),
            });
        }
        let mut checked_groups =
            (!for_export && cache.is_none() && field.as_ref().is_some_and(|f| !f.rows.is_empty()))
                .then(Vec::new);
        if let Some(cache) = &mut cache {
            cache.anchors(&zone, &mut requests)?;
        }
        let results =
            authoring::prepare_groups(&zone, &checks, document.minimum_spacing_metres, &requests)?;
        for (request, result) in requests.into_iter().zip(results) {
            let group = request.group;
            let kind = Kind::wildlife(&group.creature);
            let definition = request.definition;
            let (extra, mut behaviour) = result
                .map_err(|e| format!("Population group {} '{}': {e}", group.id, group.name))?;
            let respawn_ms = behaviour.respawn_ms();
            let anchor = extra.request().access_from;
            let slots = prepared.append(extra)?;
            if field_cache::roaming(group) {
                if let Some(cache) = &mut cache {
                    cache.restore_group(
                        group,
                        &prepared.points()[slots.clone()],
                        &mut behaviour,
                    )?;
                } else if let Some(groups) = &mut checked_groups {
                    groups.push(field_cache::Group {
                        id: group.id,
                        anchor,
                        slots: slots.clone(),
                    });
                }
            }
            binding.enemy_names.extend(behaviour.enemy_names);
            binding.ranks.extend(
                behaviour
                    .ranks
                    .into_iter()
                    .map(|(slot, rank)| (slots.start + slot, rank)),
            );
            binding.roaming.resize_with(slots.start, Vec::new);
            binding.roaming.extend(behaviour.roaming);
            if let Some(kind) = kind {
                for slot in slots {
                    binding.wildlife.insert(
                        slot,
                        Wildlife {
                            kind,
                            definition: definition.clone(),
                            respawn_ms,
                        },
                    );
                }
            }
        }
        milestone("groups");
        let report = if let Some(homes) = field {
            let start = prepared.points().len();
            let feet = cache
                .as_ref()
                .map(|cache| cache.checked_feet(homes.rows.len()))
                .transpose()?
                .flatten();
            let report = if let Some(feet) = feet {
                let report = checks.restore_field(&mut prepared, &homes.rows, feet)?;
                println!("reused_validated_field_homes={}", report.accepted.len());
                report
            } else {
                checks.field(&mut prepared, &homes.rows, !for_export)?
            };
            milestone("feet");
            let wanderers = homes.bind(&mut binding, start, &report, prepared.points())?;
            if let Some(cache) = cache {
                cache.restore(
                    &mut binding,
                    prepared.points(),
                    document.field_enemy_patrols,
                )?;
            } else {
                field::roam(&mut binding, &wanderers, &checks, &zone, prepared.points())?;
            }
            if for_export && report.accepted.len() != homes.rows.len() {
                digest = Some(homes.publish(&report)?);
            }
            report
        } else {
            FieldReport::default()
        };
        milestone("routes");
        if prepared.points().len() - binding.wildlife.len() > crate::targeting::MAX_HOSTILES {
            return Err("Prepared wolves exceed the authoritative hostile budget".into());
        }
        let access_identity = if extra_paths.is_empty() && destinations.is_empty() {
            access_identity
        } else {
            let mut bytes = b"theia-population-additional-paths-v1\0".to_vec();
            bytes.extend(access_identity.unwrap_or([0; 32]));
            bytes.extend(serde_json::to_vec(&extra_paths)?);
            bytes.extend(serde_json::to_vec(&destinations)?);
            Some(crate::terrain::sha256(&bytes))
        };
        prepared.bind_access_identity(access_identity);
        binding.inputs = digest;
        Ok((
            Self {
                prepared,
                binding,
                creature_bytes,
                navigation: checks.prepared_store(nav)?,
                query: checks.query(),
                destinations,
                directory: root.to_path_buf(),
                cache_format: match cache {
                    Some(c) if c.has_checked_feet() => "v3",
                    Some(_) => "v2",
                    None => "none",
                },
                checked_groups,
            },
            report,
        ))
    }
    /// Checked excursions in the order of admitted supplemental homes.
    pub fn field_routes(&self) -> &[Vec<Vec<GlobalPosition>>] {
        self.binding
            .field_start
            .map_or(&[], |start| &self.binding.roaming[start..])
    }
    /// Optional client proof for a published regional package. Authority
    /// never reads this report and always recomputes the route identity.
    pub fn input_digest(&self) -> Option<serde_json::Value> {
        let inputs = self.binding.inputs?;
        let routes = self.route_identity();
        Some(serde_json::json!({"inputs":inputs,"routes":routes}))
    }
    fn route_identity(&self) -> [u8; 32] {
        let base = crate::targeting::profile_identity(self.prepared.source_identity());
        self.binding
            .route_identity(self.prepared.profile_identity(base))
    }
    pub fn profile_identity(&self, base: [u8; 32]) -> [u8; 32] {
        self.binding
            .profile_identity(self.prepared.profile_identity(base))
    }
    pub fn definition(&self) -> &creatures::Definition {
        self.binding.definition()
    }
    /// Exact checked bytes for shared player-life profile identity on both peers.
    pub fn creature_bytes(&self) -> &[u8] {
        &self.creature_bytes
    }
    pub fn respawn_ms(&self) -> u32 {
        self.binding.respawn_ms()
    }
    pub fn wildlife_models(&self) -> Result<Vec<(Kind, PathBuf)>> {
        let kinds: std::collections::BTreeSet<_> =
            self.binding.wildlife.values().map(|a| a.kind).collect();
        kinds
            .into_iter()
            .map(|kind| {
                let path = format!("wildlife/{}", kind.wildlife_file().expect("wildlife kind"));
                Ok((kind, contained(&self.directory, &path)?))
            })
            .collect()
    }

    pub fn enemy_names(&self) -> std::collections::BTreeMap<Kind, String> {
        self.binding.enemy_names.clone()
    }
    pub fn enemy_models(&self) -> Result<Vec<(Kind, PathBuf)>> {
        self.binding
            .enemy_names
            .keys()
            .copied()
            .map(|kind| {
                let file = kind.enemy_file().ok_or("Missing enemy appearance")?;
                Ok((
                    kind,
                    contained(&self.directory, &format!("enemies/{file}"))?,
                ))
            })
            .collect()
    }
    pub fn enemy_spawns(
        &self,
    ) -> impl Iterator<Item = (u64, theia_core::coordinates::GlobalPosition)> {
        self.binding
            .ranks
            .iter()
            .filter_map(|(&slot, kind)| Some((kind.enemy_group()?, self.prepared.points()[slot])))
    }
    pub fn wildlife_spawns(
        &self,
    ) -> impl Iterator<Item = (Kind, theia_core::coordinates::GlobalPosition)> {
        self.binding
            .wildlife
            .iter()
            .map(|(&slot, actor)| (actor.kind, self.prepared.points()[slot]))
    }
    pub fn count(&self) -> usize {
        self.prepared.points().len()
    }
    /// Exact checked spawn feet for each authored escort, in population order.
    pub fn escort_spawns(
        &self,
    ) -> impl Iterator<
        Item = (
            &theia_core::content::ContentId,
            theia_core::npc::Assist,
            &[theia_core::coordinates::GlobalPosition],
        ),
    > {
        self.binding.escorts.iter().map(|(npc, pack)| {
            (
                npc,
                pack.assist,
                &self.prepared.points()[pack.slots.clone()],
            )
        })
    }
    /// Diagnostic counts only; callers cannot inject unprepared idle routes.
    pub fn idle_route_points(&self) -> Vec<Vec<usize>> {
        self.binding
            .roaming
            .iter()
            .map(|routes| routes.iter().map(Vec::len).collect())
            .collect()
    }
    /// Server startup only; clients retain the same checked content identity
    /// without starting an unused navigation thread.
    pub fn pursuit_worker(&self) -> Result<Option<navigation::worker::Worker>> {
        self.definition()
            .aggro()
            .map(|_| {
                navigation::worker::Worker::from_shared(
                    self.query.clone(),
                    self.navigation.identity(),
                )
            })
            .transpose()
    }
    pub fn destinations(&self) -> &[theia_zone::markers::Marker] {
        &self.destinations
    }
    pub fn navigation(&self) -> &navigation::Store {
        &self.navigation
    }
    pub fn into_parts(self) -> (navigation::spawn_preparation::Prepared, Binding) {
        (self.prepared, self.binding)
    }
}

fn contained(root: &Path, value: &str) -> Result<PathBuf> {
    if value.is_empty()
        || value.len() > 256
        || value.contains('\\')
        || !Path::new(value)
            .components()
            .all(|c| matches!(c, Component::Normal(_)))
    {
        return Err(
            "Population input must be a bounded relative path inside its configuration directory"
                .into(),
        );
    }
    let path = root.join(value).canonicalize()?;
    if !path.starts_with(root) {
        return Err("Population input escapes configuration directory".into());
    }
    Ok(path)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn field_enemy_patrols_are_opt_in_for_previously_published_maps() {
        let mut raw = serde_json::json!({
            "schema": 4, "zone": "zone.json", "group": 1, "creature": "creature.json",
            "navigation": "navigation", "minimum_spacing_metres": 3., "access_from": [0., 0., 0.]
        });
        let existing: Document = serde_json::from_value(raw.clone()).unwrap();
        assert!(!existing.field_enemy_patrols);
        raw["field_enemy_patrols"] = true.into();
        let updated: Document = serde_json::from_value(raw).unwrap();
        assert!(updated.field_enemy_patrols);
    }

    #[test]
    fn passive_launch_requires_classic_authored_combat_and_refuses_singleton_modes() {
        let valid: Vec<String> = [
            "--population-config",
            "population.json",
            "--authored-world",
            "world",
            "--prediction",
            "--classic",
            "--combat-catalog",
            "abilities.json",
        ]
        .into_iter()
        .map(str::to_owned)
        .collect();
        assert!(validate_launch(&valid).is_ok());
        let mut presentation = valid.clone();
        presentation.extend(["--creature-asset".into(), "wolf.glb".into()]);
        assert!(validate_launch(&presentation).is_ok());
        let mut lives = valid.clone();
        lives.extend(
            [
                "--creature-retaliation",
                "policy.json",
                "--player-respawn",
                "respawn.json",
                "--character-stats",
                "stats.json",
                "--public-avatar-life",
            ]
            .map(str::to_owned),
        );
        assert!(validate_launch(&lives).is_ok());
        lives.extend(
            [
                "--combat-membership",
                "membership.json",
                "--creature-credit",
                "credit.json",
            ]
            .map(str::to_owned),
        );
        assert!(validate_launch(&lives).is_ok());
        lives.extend([
            "--creature-reset".into(),
            "reset.json".into(),
            "--creature-threat".into(),
            "threat.json".into(),
        ]);
        assert!(validate_launch(&lives).is_ok());
        lives.push("--creature-loot".into());
        assert!(validate_launch(&lives).is_ok());
        lives.push("--public-creature-attacks".into());
        assert!(validate_launch(&lives).is_ok());
        lives.push("--quest-loot".into());
        assert!(validate_launch(&lives).is_ok());
        for grant in ["--progression-catalog", "--reward-catalog"] {
            let mut refused = valid.clone();
            refused.extend([grant.into(), "grant.json".into()]);
            assert!(validate_launch(&refused).is_err());
            let mut accepted = lives.clone();
            accepted.extend([grant.into(), "grant.json".into()]);
            assert!(validate_launch(&accepted).is_ok());
        }
        assert!(validate_launch(&[]).is_ok());
        for removed in [
            "--authored-world",
            "--prediction",
            "--classic",
            "--combat-catalog",
        ] {
            let args = valid
                .iter()
                .filter(|a| a.as_str() != removed)
                .cloned()
                .collect::<Vec<_>>();
            assert!(validate_launch(&args).is_err(), "{removed}");
        }
        for extra in [
            "--population-config",
            "--creature-profile",
            "--navigation",
            "--progression-catalog",
        ] {
            let mut args = valid.clone();
            args.push(extra.into());
            assert!(validate_launch(&args).is_err(), "{extra}");
        }
    }
    #[test]
    fn configuration_paths_reject_escape_and_invalid_forms_before_reading() {
        for path in [
            "",
            "../zone.json",
            "/tmp/zone.json",
            "a/../../zone.json",
            "C:\\zone.json",
        ] {
            assert!(
                contained(Path::new("/nonexistent"), path)
                    .err()
                    .unwrap()
                    .to_string()
                    .contains("bounded relative path")
            );
        }
        assert!(contained(Path::new("/nonexistent"), &"a".repeat(257)).is_err());
    }
    #[test]
    fn procedural_worlds_refuse_before_loading_configuration() {
        assert!(
            Loaded::open(Path::new("/nonexistent"), &procedural::Source::Procedural)
                .err()
                .unwrap()
                .to_string()
                .contains("authored")
        );
    }
}
