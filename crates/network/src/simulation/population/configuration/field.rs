//! Compact individual placements. A template supplies model, name, AI and
//! respawn policy. Position and all live combat state belong to each new slot.
use super::{
    Binding, FieldReport, GlobalPosition, Kind, Result, Wildlife, contained, creatures, navigation,
};
use crate::{
    content::read_bounded,
    targeting::{Enemy, MAX_FIELD_HOMES},
    terrain::sha256,
};
use std::{
    collections::BTreeMap,
    path::{Path, PathBuf},
};
use theia_zone::{Zone, spawn_groups::Rank};

type Home = (u64, f64, f64, f64);
const MAX_BYTES: u64 = 32 * 1024 * 1024;
const FILE: &str = "field-enemies.json";

fn parse(bytes: &[u8]) -> Result<Vec<Home>> {
    let rows: Vec<Home> = serde_json::from_slice(bytes)?;
    if rows.len() > MAX_FIELD_HOMES {
        return Err(format!("Field exceeds the {MAX_FIELD_HOMES} supplemental home limit").into());
    }
    Ok(rows)
}

pub fn read_field(path: &Path) -> Result<Vec<(u64, f64, f64, f64)>> {
    parse(&read_bounded(path, MAX_BYTES)?)
}

fn digest(base: [u8; 32], bytes: &[u8]) -> [u8; 32] {
    let mut input = b"theia-field-homes-v1\0".to_vec();
    input.extend(base);
    input.extend(sha256(bytes));
    sha256(&input)
}

pub(super) struct Homes {
    pub(super) rows: Vec<Home>,
    templates: BTreeMap<u64, (Kind, u32)>,
    enemy_patrols: bool,
    path: PathBuf,
    base: [u8; 32],
}

impl Homes {
    pub(super) fn open(
        root: &Path,
        zone: &Zone,
        identity: &mut Option<[u8; 32]>,
        enemy_patrols: bool,
    ) -> Result<Option<Self>> {
        if !root.join(FILE).try_exists()? {
            if enemy_patrols {
                return Err("Field enemy patrols require supplemental homes".into());
            }
            return Ok(None);
        }
        let base = identity.ok_or("Supplemental field homes require population schema 4")?;
        let path = contained(root, FILE)?;
        let bytes = read_bounded(&path, MAX_BYTES)?;
        let rows = parse(&bytes)?;
        let mut templates = BTreeMap::new();
        for group in zone.spawn_groups.iter().filter(|g| g.enabled) {
            let kind = if let Some(kind) = Kind::wildlife(&group.creature) {
                kind
            } else if let Some(enemy) = group
                .model
                .as_deref()
                .and_then(Enemy::from_model)
                .filter(|enemy| !enemy.boss())
            {
                Kind::Enemy {
                    enemy,
                    group: group.id,
                    neutral: matches!(group.rank, Rank::Neutral | Rank::VeteranNeutral),
                }
            } else {
                continue;
            };
            templates.insert(group.id, (kind, group.respawn_seconds * 1000));
        }
        for (i, &(id, ..)) in rows.iter().enumerate() {
            if !templates.contains_key(&id) {
                return Err(format!(
                    "Field home {i} needs an enabled animal or non-boss enemy template (group {id})"
                )
                .into());
            }
        }
        *identity = Some(digest(base, &bytes));
        Ok(Some(Self {
            rows,
            templates,
            enemy_patrols,
            path,
            base,
        }))
    }

    pub(super) fn publish(&self, report: &FieldReport) -> Result<[u8; 32]> {
        let bytes = serde_json::to_vec(&report.accepted)?;
        if bytes.len() as u64 > MAX_BYTES {
            return Err("Admitted field data exceeds the read budget".into());
        }
        std::fs::write(&self.path, &bytes)?;
        Ok(digest(self.base, &bytes))
    }

    pub(super) fn bind(
        &self,
        binding: &mut Binding,
        start: usize,
        report: &FieldReport,
        points: &[GlobalPosition],
    ) -> Result<Vec<(usize, Kind)>> {
        if report.accepted.is_empty() {
            return Ok(Vec::new());
        }
        if points.len() != start + report.accepted.len() {
            return Err("Field home admission count mismatch".into());
        }
        binding.field_start = Some(start);
        binding.roaming.resize_with(points.len(), Vec::new);
        let mut wanderers = Vec::new();
        for (index, &(id, ..)) in report.accepted.iter().enumerate() {
            let slot = start + index;
            let (kind, respawn_ms) = self.templates[&id];
            if let Some(definition) = creatures::Definition::wildlife(kind) {
                binding.wildlife.insert(
                    slot,
                    Wildlife {
                        kind,
                        definition,
                        respawn_ms,
                    },
                );
                wanderers.push((slot, kind));
            } else {
                binding.ranks.insert(slot, kind);
                if self.enemy_patrols {
                    wanderers.push((slot, kind));
                }
            }
        }
        Ok(wanderers)
    }
}

pub(super) fn roam(
    binding: &mut Binding,
    wanderers: &[(usize, Kind)],
    checks: &navigation::spawn_preparation::Checks<'_>,
    zone: &Zone,
    points: &[GlobalPosition],
) -> Result<()> {
    if wanderers.is_empty() {
        return Ok(());
    }
    let concurrency = std::thread::available_parallelism()
        .map_or(1, usize::from)
        .min(8);
    std::thread::scope(|scope| {
        let workers = wanderers
            .chunks(wanderers.len().div_ceil(concurrency))
            .map(|chunk| {
                std::thread::Builder::new()
                    .name("field-roam".into())
                    .spawn_scoped(scope, move || {
                        chunk
                            .iter()
                            .map(|&(slot, kind)| {
                                (
                                    slot,
                                    navigation::field_routes::roam(
                                        checks,
                                        zone,
                                        points[slot],
                                        kind,
                                        slot,
                                    ),
                                )
                            })
                            .collect::<Vec<_>>()
                    })
            })
            .collect::<std::io::Result<Vec<_>>>()?;
        for worker in workers {
            for (slot, routes) in worker.join().map_err(|_| "Field route worker failed")? {
                binding.roaming[slot] = routes;
            }
        }
        Ok(())
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn individual_homes_bind_template_coordinates_and_order() {
        let bytes = b"[[4,1,2,3],[4,-10.5,0,2]]";
        assert_eq!(
            parse(bytes).unwrap(),
            vec![(4, 1., 2., 3.), (4, -10.5, 0., 2.)]
        );
        assert!(parse(b"[[1,0,1]]").is_err());
        assert!(parse(b"[[1,0,1,1e9000]]").is_err());
        assert_ne!(
            digest([0; 32], bytes),
            digest([0; 32], b"[[4,-10.5,0,2],[4,1,2,3]]")
        );
        assert_ne!(digest([0; 32], bytes), digest([1; 32], bytes));
    }
}
