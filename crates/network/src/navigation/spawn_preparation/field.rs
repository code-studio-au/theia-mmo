//! Single homes use their local navmesh as their access point. They do not
//! inherit the camp polygon or the road to their template group's camp.
use super::{Checks, INTER_GROUP_SPACING, Prepared};
use crate::{Result, procedural, targeting};
use std::{
    collections::{BTreeMap, BTreeSet, HashMap},
    sync::Arc,
};
use theia_core::coordinates::{ChunkId, GlobalPosition};

type Proposal = (u64, f64, f64, f64);
type Admission = std::result::Result<GlobalPosition, &'static str>;

#[derive(Default)]
pub struct FieldReport {
    /// Preserve the original metres for exactly one projection on cold preparation.
    /// Only the checked feet in Prepared enter the simulation.
    pub accepted: Vec<Proposal>,
    pub rejected: BTreeMap<&'static str, usize>,
}

impl Checks<'_> {
    /// Restore the exact ordered feet from a release artifact verified by the
    /// population loader. Build the collision patches required by live actors.
    pub(crate) fn restore_field(
        &self,
        prepared: &mut Prepared,
        proposals: &[Proposal],
        feet: Vec<GlobalPosition>,
    ) -> Result<FieldReport> {
        self.check_field_capacity(prepared, proposals.len())?;
        if feet.len() != proposals.len() {
            return Err("Checked field home count mismatch".into());
        }
        let existing: BTreeSet<_> = prepared.patches.iter().map(|patch| patch.owner).collect();
        let owners = feet
            .iter()
            .map(|&point| procedural::owner(point).ok_or("Invalid cached field owner"))
            .collect::<std::result::Result<BTreeSet<_>, _>>()?;
        let owners = owners.difference(&existing).copied().collect::<Vec<_>>();
        let patches = self.load_field_patches(&owners)?;
        prepared.group_spacing = None;
        prepared.points.extend(feet);
        prepared.patches.extend(patches);
        Ok(FieldReport {
            accepted: proposals.to_vec(),
            ..FieldReport::default()
        })
    }

    fn load_field_patches(&self, owners: &[ChunkId]) -> Result<Vec<Arc<procedural::Patch>>> {
        let load = |owners: &[ChunkId]| -> Result<Vec<_>> {
            let mut ground = self.grounding_shared();
            for &owner in owners {
                ground.patch(owner)?;
            }
            Ok(ground.patches())
        };
        if owners.len() < 2 {
            return load(owners);
        }
        std::thread::scope(|scope| {
            let workers = owners
                .chunks(owners.len().div_ceil(field_workers()))
                .map(|slice| {
                    std::thread::Builder::new()
                        .name("field-patch".into())
                        .spawn_scoped(scope, move || load(slice))
                })
                .collect::<std::io::Result<Vec<_>>>()?;
            let mut patches = Vec::with_capacity(owners.len());
            for worker in workers {
                patches.extend(worker.join().map_err(|_| "Field patch worker failed")??);
            }
            Ok(patches)
        })
    }

    fn check_field_capacity(&self, prepared: &Prepared, count: usize) -> Result<()> {
        if prepared.source != self.store.identity()
            || prepared.navigation != self.navigation
            || count > targeting::MAX_FIELD_HOMES
            || prepared.points.len() + count > targeting::MAX_POPULATION
        {
            return Err("Field population exceeds its checked world or capacity".into());
        }
        Ok(())
    }

    pub(crate) fn field(
        &self,
        prepared: &mut Prepared,
        proposals: &[Proposal],
        strict: bool,
    ) -> Result<FieldReport> {
        self.check_field_capacity(prepared, proposals.len())?;
        let mut report = FieldReport::default();
        if proposals.is_empty() {
            return Ok(report);
        }
        let mut profile = theia_core::preparation::Profile::start();
        let mut spacing = Spacing::new(
            prepared
                .request
                .minimum_spacing_metres
                .max(INTER_GROUP_SPACING),
        );
        for &point in &prepared.points {
            spacing.insert(point);
        }
        let mut owners = prepared
            .patches
            .iter()
            .map(|p| p.owner)
            .collect::<BTreeSet<_>>();
        let mut missing = BTreeSet::new();
        let mut feet = Vec::with_capacity(proposals.len());
        // Check geometry in parallel, then arbitrate spacing in input order.
        // Neither thread scheduling nor an editor rejection can shift the
        // authority's effective priority among the rows which were published.
        let checked = self.check_homes(proposals)?;
        profile.mark("field_projection");
        for (i, (&row, result)) in proposals.iter().zip(checked).enumerate() {
            let result = result.and_then(|point| {
                if spacing.overlaps(point) {
                    Err("spacing")
                } else {
                    Ok(point)
                }
            });
            match result {
                Ok(point) => {
                    spacing.insert(point);
                    let owner = procedural::owner(point).ok_or("Invalid checked field owner")?;
                    if owners.insert(owner) {
                        missing.insert(owner);
                    }
                    feet.push(point);
                    report.accepted.push(row);
                }
                Err(reason) if strict => {
                    return Err(
                        format!("Field home {i} from group {} failed {reason}", row.0).into(),
                    );
                }
                Err(reason) => *report.rejected.entry(reason).or_default() += 1,
            }
        }
        profile.mark("field_spacing");
        // Schedule only accepted owners. Keep the previous BTreeMap order
        // and commit nothing if any required collision patch fails.
        let missing: Vec<_> = missing.into_iter().collect();
        let patches = theia_core::preparation::ordered(&missing, |&owner| {
            self.grounding_shared().patch(owner).cloned()
        })?;
        profile.mark("field_patches");
        // The field may use a larger minimum distance. Drop the group-only
        // index so a later append cannot miss newly admitted field points.
        prepared.group_spacing = None;
        prepared.points.extend(feet);
        prepared.patches.extend(patches);
        Ok(report)
    }

    fn check_homes(&self, proposals: &[Proposal]) -> Result<Vec<Admission>> {
        let check = |rows: &[Proposal]| -> Result<Vec<Admission>> {
            let mut ground = self.grounding_shared();
            let mut results = Vec::with_capacity(rows.len());
            for &(_, x, y, z) in rows {
                let Some(point) =
                    GlobalPosition::new([x, y, z]).filter(|p| procedural::owner(*p).is_some())
                else {
                    results.push(Err("outside_world"));
                    continue;
                };
                let Ok(sampled) = self.query.sample(point) else {
                    results.push(Err("navigation"));
                    continue;
                };
                let Some(id) = procedural::owner(sampled) else {
                    results.push(Err("outside_world"));
                    continue;
                };
                // A broken collision package must fail export, even when the
                // editor is authorized to discard individual unsuitable homes.
                ground.patch(id)?;
                results.push(ground.at(sampled).map_err(|_| "support_or_clearance"));
            }
            Ok(results)
        };
        if proposals.len() < 256 {
            return check(proposals);
        }
        std::thread::scope(|scope| {
            let handles = proposals
                .chunks(proposals.len().div_ceil(field_workers()))
                .map(|rows| {
                    std::thread::Builder::new()
                        .name("field-check".into())
                        .spawn_scoped(scope, move || check(rows))
                })
                .collect::<std::io::Result<Vec<_>>>()?;
            let mut results = Vec::with_capacity(proposals.len());
            for handle in handles {
                results.extend(
                    handle
                        .join()
                        .map_err(|_| "Field validation worker failed")??,
                );
            }
            Ok(results)
        })
    }
}

fn field_workers() -> usize {
    std::thread::available_parallelism()
        .map_or(1, usize::from)
        .min(8)
}

/// Same horizontal distance test as Prepared::append. A cell covers one
/// separation distance, so all possible neighbours lie within a 3×3 stencil.
pub(super) struct Spacing {
    distance: f64,
    cells: HashMap<(i64, i64), Vec<[f64; 2]>>,
}

impl Spacing {
    pub(super) fn new(distance: f64) -> Self {
        Self {
            distance,
            cells: HashMap::new(),
        }
    }
    fn cell(&self, x: f64, z: f64) -> (i64, i64) {
        (
            (x / self.distance).floor() as i64,
            (z / self.distance).floor() as i64,
        )
    }
    pub(super) fn insert(&mut self, point: GlobalPosition) {
        let [x, _, z] = point.metres();
        self.cells.entry(self.cell(x, z)).or_default().push([x, z]);
    }
    pub(super) fn append_group(&mut self, points: &[GlobalPosition]) -> Result<()> {
        // Check the whole batch before inserting. Points within one group
        // have already passed their own placement rules.
        if points.iter().any(|&point| self.overlaps(point)) {
            return Err("Additional creatures overlap another checked spawn".into());
        }
        for &point in points {
            self.insert(point);
        }
        Ok(())
    }
    fn overlaps(&self, point: GlobalPosition) -> bool {
        let [x, _, z] = point.metres();
        let (cx, cz) = self.cell(x, z);
        (cx.saturating_sub(1)..=cx.saturating_add(1)).any(|a| {
            (cz.saturating_sub(1)..=cz.saturating_add(1)).any(|b| {
                self.cells.get(&(a, b)).is_some_and(|others| {
                    others
                        .iter()
                        .any(|[ox, oz]| (x - ox).hypot(z - oz) < self.distance)
                })
            })
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn indexed_group_append_matches_ordered_scan_and_rejects_atomically() {
        let point = |x, z| GlobalPosition::new([x, 0., z]).unwrap();
        let mut index = Spacing::new(INTER_GROUP_SPACING);
        let mut accepted = Vec::<GlobalPosition>::new();
        for batch in [
            [point(-2.5, 0.), point(-2., 0.)],
            [point(10., 10.), point(-1., 1.)],
            [point(10., 10.), point(0.5, 0.)],
            [point(12.49, 10.), point(20., 0.)],
            [point(12.5, 10.), point(20., 0.)],
        ] {
            let overlap = batch.iter().any(|p| {
                let [x, _, z] = p.metres();
                accepted.iter().any(|q| {
                    let [ox, _, oz] = q.metres();
                    (x - ox).hypot(z - oz) < INTER_GROUP_SPACING
                })
            });
            assert_eq!(index.append_group(&batch).is_err(), overlap);
            if !overlap {
                accepted.extend(batch);
            }
        }
        assert_eq!(accepted.len(), 6);
    }

    #[test]
    fn checked_home_separation_includes_camps_and_diagonal_neighbours() {
        let point = |x, z| GlobalPosition::new([x, 0., z]).unwrap();
        let mut spacing = Spacing::new(2.5);
        spacing.insert(point(12., 12.));
        assert!(spacing.overlaps(point(12., 12.)));
        assert!(spacing.overlaps(point(13., 13.)));
        assert!(spacing.overlaps(point(9.51, 12.)));
        assert!(!spacing.overlaps(point(9.5, 12.)));
        assert!(!spacing.overlaps(point(10., 10.)));
    }

    #[test]
    #[ignore = "requires THEIA_COVENANT_PACKAGE with imported terrain and regional navigation"]
    fn publishing_filtered_homes_and_strict_admission_agree_on_feet_and_identity() {
        use crate::{authored_world, navigation, simulation::population::authoring};
        let root = std::path::PathBuf::from(std::env::var_os("THEIA_COVENANT_PACKAGE").unwrap());
        let store = authored_world::Store::open(&root.join("world")).unwrap();
        let nav = navigation::Store::open(&root.join("navigation"), store.identity()).unwrap();
        let zone = theia_zone::Zone::load_with_ground(
            &root.join("zone.json"),
            store.imported().map(|s| &***s),
        )
        .unwrap();
        let first = zone.spawn_groups.iter().find(|g| g.enabled).unwrap();
        let access = authoring::local_access(&zone, first).unwrap();
        let request = authoring::request(&zone, first.id, 3., access).unwrap();
        let checks = Checks::new(&store, &nav).unwrap();
        let prepare = || checks.group(&request).unwrap().0.into_prepared().unwrap();
        let mut export = prepare();
        let mut authority = prepare();
        assert!(std::sync::Arc::ptr_eq(
            &export.patches[0],
            &authority.patches[0]
        ));
        let [x, y, z] = export.points[0].metres();
        let mut rows = vec![
            (first.id, x, y, z),
            (first.id, x, y + 40., z),
            (first.id, -1., y, z),
        ];
        for dx in -9..=9 {
            for dz in -9..=9 {
                let [x, y, z] = zone
                    .surface_position([x + f64::from(dx) * 3.5, z + f64::from(dz) * 3.5])
                    .unwrap();
                rows.push((first.id, x, y, z));
            }
        }
        let report = checks.field(&mut export, &rows, false).unwrap();
        assert!(!report.accepted.is_empty());
        assert!(report.rejected["spacing"] >= 1);
        assert!(report.rejected["navigation"] >= 1);
        assert_eq!(report.rejected["outside_world"], 1);
        assert_eq!(
            report.accepted.len() + report.rejected.values().sum::<usize>(),
            rows.len()
        );
        let mut invalid = report.accepted.clone();
        invalid.push(rows[0]);
        assert!(checks.field(&mut authority, &invalid, true).is_err());
        assert_eq!(authority.points.len(), request.count);
        let accepted = checks
            .field(&mut authority, &report.accepted, true)
            .unwrap();
        assert_eq!(accepted.accepted, report.accepted);
        let mut cached = prepare();
        let field_feet = authority.points[request.count..].to_vec();
        let cached_report = checks
            .field_cached(&mut cached, &report.accepted, field_feet)
            .unwrap();
        assert_eq!(cached_report.accepted, report.accepted);
        assert_eq!(cached.points, authority.points);
        assert_eq!(
            cached.profile_identity([0; 32]),
            authority.profile_identity([0; 32])
        );
        assert_eq!(export.points, authority.points);
        assert_eq!(
            export.profile_identity([0; 32]),
            authority.profile_identity([0; 32])
        );
        let distinct: BTreeSet<_> = authority.patches.iter().map(|p| p.owner).collect();
        assert_eq!(distinct.len(), authority.patches.len());
    }
}
