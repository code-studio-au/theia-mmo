//! Bounded authored-world placement preparation, shared by offline checks and
//! future authority admission. All I/O/search happens before fixed simulation.
use super::{
    self as nav,
    authored_checks::{GroundedRoutes, Grounding, SharedPatches, clearance},
    query, spawn_candidates,
};
use crate::{Result, authored_world};
use std::collections::BTreeMap;
use theia_core::coordinates::GlobalPosition;

mod field;
pub use field::FieldReport;

const INTER_GROUP_SPACING: f64 = 2.5;

/// A diagnostic may contain fewer points than requested. It cannot be admitted
/// as a complete population until `into_prepared` succeeds.
pub struct Check {
    prepared: Prepared,
    report: serde_json::Value,
}
/// Complete checked feet, not live actors. Private fields and no deserializer
/// prevent a stored JSON report from bypassing navigation/collision preparation.
pub struct Prepared {
    source: [u8; 32],
    navigation: [u8; 32],
    request: spawn_candidates::Request,
    points: Vec<GlobalPosition>,
    patches: Vec<std::sync::Arc<crate::procedural::Patch>>,
    access_identity: Option<[u8; 32]>,
    // Derived only. Never included in population or route identities.
    group_spacing: Option<field::Spacing>,
}
impl Check {
    pub fn report(&self) -> &serde_json::Value {
        &self.report
    }
    pub fn into_prepared(self) -> Result<Prepared> {
        if self.prepared.points.len() != self.prepared.request.count {
            let details = &self.report["authored_spawn_candidates"];
            return Err(format!("Insufficient validated spawn candidates within the bounded search ({}/{}), rejected {}: {}",
                self.prepared.points.len(), self.prepared.request.count, details["rejected"], details["rejection_examples"]).into());
        }
        Ok(self.prepared)
    }
}
impl Prepared {
    pub(crate) fn append(&mut self, extra: Prepared) -> Result<std::ops::Range<usize>> {
        if self.source != extra.source
            || self.navigation != extra.navigation
            || self.points.len() + extra.points.len() > crate::targeting::MAX_POPULATION
        {
            return Err("Additional creatures exceed the checked world population budget".into());
        }
        // The checked group already owns its internal spacing. Use the same
        // horizontal grid as field admission for inter-group separation rather
        // than comparing every new point with every existing point.
        let spacing = self.group_spacing.get_or_insert_with(|| {
            let mut index = field::Spacing::new(INTER_GROUP_SPACING);
            for &point in &self.points {
                index.insert(point);
            }
            index
        });
        spacing.append_group(&extra.points)?;
        let start = self.points.len();
        self.points.extend(extra.points);
        for patch in extra.patches {
            if !self.patches.iter().any(|old| old.owner == patch.owner) {
                self.patches.push(patch);
            }
        }
        Ok(start..self.points.len())
    }
    /// Carry the loader's checked access road through authority admission.
    pub(crate) fn bind_access_identity(&mut self, identity: Option<[u8; 32]>) {
        self.access_identity = identity;
    }
    pub(crate) fn patches(&self) -> &[std::sync::Arc<crate::procedural::Patch>] {
        &self.patches
    }
    /// Placement-specific identity layered over the ordinary target profile.
    pub fn profile_identity(&self, base: [u8; 32]) -> [u8; 32] {
        let base = self.access_identity.map_or(base, |access| {
            let mut bytes = b"theia-population-access-binding-v1\0".to_vec();
            bytes.extend(base);
            bytes.extend(access);
            crate::terrain::sha256(&bytes)
        });
        let mut bytes = b"theia-prepared-population-v1\0".to_vec();
        bytes.extend(base);
        bytes.extend(self.source);
        bytes.extend(self.navigation);
        bytes.extend(serde_json::to_vec(&self.request).expect("Validated finite request"));
        for point in &self.points {
            for value in point.metres() {
                bytes.extend(value.to_le_bytes());
            }
        }
        crate::terrain::sha256(&bytes)
    }

    pub fn source_identity(&self) -> [u8; 32] {
        self.source
    }
    pub fn navigation_identity(&self) -> [u8; 32] {
        self.navigation
    }
    pub fn request(&self) -> &spawn_candidates::Request {
        &self.request
    }
    pub fn points(&self) -> &[GlobalPosition] {
        &self.points
    }
}
/// Recheck identities and tile hashes even for previously opened stores.
pub fn check_authored(
    store: &authored_world::Store,
    navigation: &nav::Store,
    request: &spawn_candidates::Request,
) -> Result<Check> {
    check_group(store, navigation, request).map(|(check, _)| check)
}

pub(crate) fn check_group<'a>(
    store: &'a authored_world::Store,
    navigation: &nav::Store,
    request: &spawn_candidates::Request,
) -> Result<(Check, GroundedRoutes<'a>)> {
    request.validate()?;
    Checks::new(store, navigation)?.group(request)
}

/// One immutable, fully validated Landmass graph per population admission.
/// Never cache across loads, since a changed tile must fail the next admission.
/// Each group keeps only the collision patches touched by its own candidates.
pub(crate) struct Checks<'a> {
    pub(super) store: &'a authored_world::Store,
    navigation: [u8; 32],
    tiles: Vec<nav::Tile>,
    query: std::sync::Arc<query::Query>,
    patches: std::sync::Arc<SharedPatches>,
}
impl<'a> Checks<'a> {
    pub(crate) fn new(store: &'a authored_world::Store, navigation: &nav::Store) -> Result<Self> {
        if navigation.manifest().source != store.identity() {
            return Err("Spawn navigation belongs to another authored world".into());
        }
        // Store::tile verifies each digest, agent and coordinate below.
        if navigation.manifest().agent != nav::Agent::development() {
            return Err(
                "Spawn collision checks currently require the development capsule profile".into(),
            );
        }
        let tiles = navigation
            .manifest()
            .tiles
            .iter()
            .map(|t| navigation.tile(t.id))
            .collect::<Result<Vec<_>>>()?;
        let query = std::sync::Arc::new(query::Query::new(&tiles)?);
        Ok(Self {
            store,
            navigation: navigation.identity(),
            tiles,
            query,
            patches: Default::default(),
        })
    }
    pub(crate) fn query(&self) -> std::sync::Arc<query::Query> {
        self.query.clone()
    }
    /// Keep the exact tile set used for this admission. Never attach a
    /// query to another manifest, even one for the same source terrain.
    pub(crate) fn prepared_store(&self, mut navigation: nav::Store) -> Result<nav::Store> {
        if self.navigation != navigation.identity() {
            return Err("Population query belongs to another navigation manifest".into());
        }
        navigation.prepared = Some(self.query());
        Ok(navigation)
    }
    pub(super) fn grounding_shared(&self) -> Grounding<'a> {
        Grounding::shared(self.store, &self.patches)
    }
    pub(crate) fn route(&self, points: &[[f64; 3]]) -> Result<Vec<GlobalPosition>> {
        super::authored_checks::checked_travel(self.store, self.navigation, points, || {
            GroundedRoutes::new(self.query.clone(), self.grounding_shared()).route(points)
        })
    }
    pub(crate) fn group(
        &self,
        request: &spawn_candidates::Request,
    ) -> Result<(Check, GroundedRoutes<'a>)> {
        use theia_core::{coordinates::ChunkId, preparation};
        if !preparation::active() {
            return self.search_group(request);
        }
        request.validate()?;
        let key = ("group-1", self.store.identity(), self.navigation, request);
        let (feet, owners, report) = preparation::cached("placement", key, || {
            let (checked, _) = self.search_group(request)?;
            let feet: Vec<_> = checked.prepared.points.iter().map(|p| p.metres()).collect();
            let owners: Vec<_> = checked
                .prepared
                .patches
                .iter()
                .map(|p| [p.owner.x, p.owner.z])
                .collect();
            Result::Ok((feet, owners, checked.report))
        })?;
        if feet.len() > request.count || owners.len() > 15_625 {
            return Err("Invalid prepared group bounds".into());
        }
        let mut ground = self.grounding_shared();
        for [x, z] in owners {
            ground.patch(ChunkId { x, z })?;
        }
        let mut points: Vec<GlobalPosition> = Vec::with_capacity(feet.len());
        for [x, y, z] in feet {
            let point = GlobalPosition::new([x, y, z]).ok_or("Invalid prepared group foot")?;
            if !request.volume.contains(point)
                || points.iter().any(|p| {
                    let [a, _, b] = p.metres();
                    (x - a).hypot(z - b) < request.minimum_spacing_metres
                })
            {
                return Err("Prepared group violates placement rules".into());
            }
            ground.patch(crate::procedural::owner(point).ok_or("Invalid group owner")?)?;
            points.push(point);
        }
        let prepared = Prepared {
            source: self.store.identity(),
            navigation: self.navigation,
            request: request.clone(),
            points,
            patches: ground.patches(),
            access_identity: None,
            group_spacing: None,
        };
        let routes = GroundedRoutes::new(self.query.clone(), ground);
        Ok((Check { prepared, report }, routes))
    }

    fn search_group(
        &self,
        request: &spawn_candidates::Request,
    ) -> Result<(Check, GroundedRoutes<'a>)> {
        request.validate()?;
        let store = self.store;
        let query = self.query.clone();
        let mut grounding = self.grounding_shared();
        let access =
            GlobalPosition::new(request.access_from).ok_or("Invalid spawn access point")?;
        query
            .sample(access)
            .map_err(|e| format!("Spawn access point is not on navigation: {e}"))?;
        let access = grounding
            .at(access)
            .map_err(|e| format!("Spawn access point has no valid standing pose: {e}"))?;
        let proposals =
            spawn_candidates::verified_proposals(&self.tiles, &request.volume, request.seed)?;
        let mut accepted: Vec<[f64; 3]> = Vec::new();
        let mut rejected: BTreeMap<&str, usize> = BTreeMap::new();
        let mut examples: BTreeMap<&str, String> = BTreeMap::new();
        let mut examined = 0;
        let mut access_queries = 0;
        let mut clearance_samples = 0;
        let mut exhausted = false;
        for proposal in &proposals {
            if accepted.len() == request.count {
                break;
            }
            if access_queries >= 256 || clearance_samples >= 8192 {
                exhausted = true;
                break;
            }
            examined += 1;
            let point = match query.sample(*proposal).and_then(|p| grounding.at(p)) {
                Ok(p) => p,
                Err(error) => {
                    reject(
                        &mut rejected,
                        &mut examples,
                        "support_or_clearance",
                        &error.to_string(),
                    );
                    continue;
                }
            };
            if !request.volume.contains(point) {
                reject(
                    &mut rejected,
                    &mut examples,
                    "outside_final_bounds",
                    "Grounded feet left the spawn bounds",
                );
                continue;
            }
            let metres = point.metres();
            if accepted.iter().any(|other| {
                (other[0] - metres[0]).hypot(other[2] - metres[2]) < request.minimum_spacing_metres
            }) {
                reject(
                    &mut rejected,
                    &mut examples,
                    "spacing",
                    "Candidate is too close to an accepted point",
                );
                continue;
            }
            access_queries += 1;
            let route = match query.route(access, point) {
                Ok(points) => points.iter().map(|p| p.metres()).collect::<Vec<_>>(),
                Err(error) => {
                    reject(
                        &mut rejected,
                        &mut examples,
                        "inaccessible",
                        &error.to_string(),
                    );
                    continue;
                }
            };
            if let Err(error) = clearance(&query, &mut grounding, &route, &mut clearance_samples) {
                reject(
                    &mut rejected,
                    &mut examples,
                    "access_clearance",
                    &error.to_string(),
                );
                continue;
            }
            accepted.push(metres);
        }
        let passed = accepted.len() == request.count;
        let report = serde_json::json!({"authored_spawn_candidates": {
            "passed":passed,"id":request.id,"source":store.identity(),"navigation":self.navigation,
            "seed":request.seed,"requested":request.count,"accepted":accepted,
            "proposal_budget":spawn_candidates::MAX_ATTEMPTS,"inside_proposals":proposals.len(),
            "examined":examined,"rejected":rejected,"rejection_examples":examples,
            "access_queries":access_queries,"clearance_samples":clearance_samples,"work_budget_exhausted":exhausted,
            "scope":"Read-only, bounded development-capsule candidate check with sampled access clearance; no actor spawns, population, respawn timing or roaming boundary"
        }});
        let check = Check {
            prepared: Prepared {
                source: store.identity(),
                navigation: self.navigation,
                access_identity: None,
                group_spacing: None,
                request: request.clone(),
                patches: grounding.patches(),
                points: accepted
                    .into_iter()
                    .map(|p| GlobalPosition::new(p).expect("Checked grounded point"))
                    .collect(),
            },
            report,
        };
        Ok((check, GroundedRoutes::new(query, grounding)))
    }
}

fn reject(
    counts: &mut BTreeMap<&'static str, usize>,
    examples: &mut BTreeMap<&'static str, String>,
    reason: &'static str,
    detail: &str,
) {
    *counts.entry(reason).or_default() += 1;
    examples
        .entry(reason)
        .or_insert_with(|| detail.chars().take(240).collect());
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{navigation::authored_checks::grounded_route, simulation::population::authoring};
    use std::path::PathBuf;

    #[test]
    #[ignore = "requires THEIA_PATROL_PACKAGE with an exported group of two or more residents"]
    fn cached_group_routes_match_fresh_queries_and_keep_rejecting_bad_layers() {
        let root = PathBuf::from(std::env::var_os("THEIA_PATROL_PACKAGE").unwrap());
        let store = authored_world::Store::open(&root.join("world")).unwrap();
        let nav = nav::Store::open(&root.join("navigation"), store.identity()).unwrap();
        let zone = theia_zone::Zone::load(&root.join("zone.json")).unwrap();
        let group = zone
            .spawn_groups
            .iter()
            .find(|g| g.enabled && g.target_alive >= 2)
            .unwrap();
        let access = authoring::local_access(&zone, group).unwrap();
        let request = authoring::request(&zone, group.id, 3., access).unwrap();
        let checks = Checks::new(&store, &nav).unwrap();
        let (check, mut routes) = checks.group(&request).unwrap();
        let prepared = check.into_prepared().unwrap();
        let points = [prepared.points()[0].metres(), prepared.points()[1].metres()];
        let expected = grounded_route(&store, &nav, &points).unwrap();
        let admitted = checks.prepared_store(nav.clone()).unwrap();
        assert_eq!(
            grounded_route(&store, &admitted, &points).unwrap(),
            expected
        );
        let mut other = nav.clone();
        other.identity[0] ^= 1;
        assert!(checks.prepared_store(other).is_err());
        // End admission as the server does. Only the group and its route
        // should retain these patches once the shared patch cache drops.
        drop(checks);
        assert_eq!(
            grounded_route(&store, &admitted, &points).unwrap(),
            expected
        );
        assert_eq!(routes.route(&points).unwrap(), expected);
        assert!(routes.route(&points[..1]).is_err());
        let mut raised = points;
        raised[1][1] += 40.;
        assert!(grounded_route(&store, &admitted, &raised).is_err());
        assert!(routes.route(&raised).is_err());
        assert_eq!(routes.route(&points).unwrap(), expected);
        assert!(!prepared.patches().is_empty());
        for patch in prepared.patches() {
            assert_eq!(std::sync::Arc::strong_count(patch), 2);
        }
        drop(routes);
        for patch in prepared.patches() {
            assert_eq!(std::sync::Arc::strong_count(patch), 1);
        }
    }
}
