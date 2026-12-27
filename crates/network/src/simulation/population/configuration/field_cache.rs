//! Release-pinned excursions. Store outbound points as little-endian f64s.
//! Field paths begin at the live home. Authored group paths can start at a
//! slightly different, projected point so include that point too.
use super::{Binding, GlobalPosition, Result, authoring};
use crate::terrain::sha256;
use theia_zone::{Zone, spawn_groups::SpawnGroup};

const MAGIC_V2: &[u8] = b"theia-field-excursions-v2\0";
const MAGIC_V3: &[u8] = b"theia-field-excursions-v3\0";
pub(super) const MAX_BYTES: u64 = 64 * 1024 * 1024;

pub(super) fn roaming(group: &SpawnGroup) -> bool {
    group.patrol_path.is_none() && group.roam_radius_metres > 0.
}

pub(super) struct Group {
    pub(super) id: u64,
    pub(super) anchor: [f64; 3],
    pub(super) slots: std::ops::Range<usize>,
}

pub(super) fn encode(
    inputs: [u8; 32],
    routes: [u8; 32],
    field: &[Vec<Vec<GlobalPosition>>],
    groups: &[Group],
    all: &[Vec<Vec<GlobalPosition>>],
    feet: Option<&[GlobalPosition]>,
) -> Result<Vec<u8>> {
    let mut bytes = if feet.is_some() { MAGIC_V3 } else { MAGIC_V2 }.to_vec();
    bytes.extend(inputs);
    bytes.extend(routes);
    bytes.extend(u32::try_from(groups.len())?.to_le_bytes());
    for group in groups {
        bytes.extend(group.id.to_le_bytes());
        bytes.push(u8::try_from(group.slots.len())?);
        for value in group.anchor {
            bytes.extend(value.to_le_bytes());
        }
    }
    for group in groups {
        write_routes(&mut bytes, &all[group.slots.clone()], 0)?;
    }
    if let Some(feet) = feet {
        if feet.len() != field.len() {
            return Err("Field cache projection count mismatch".into());
        }
        bytes.extend(u32::try_from(feet.len())?.to_le_bytes());
        for point in feet {
            for value in point.metres() {
                bytes.extend(value.to_le_bytes());
            }
        }
    }
    bytes.extend(u32::try_from(field.len())?.to_le_bytes());
    write_routes(&mut bytes, field, 1)?;
    if bytes.len() as u64 > MAX_BYTES {
        return Err("Field cache exceeds the read budget".into());
    }
    Ok(bytes)
}

fn write_routes(
    bytes: &mut Vec<u8>,
    actors: &[Vec<Vec<GlobalPosition>>],
    first: usize,
) -> Result<()> {
    for excursions in actors {
        bytes.push(u8::try_from(excursions.len())?);
        for route in excursions {
            if route.len() < 3
                || route.len().is_multiple_of(2)
                || !route.iter().eq(route.iter().rev())
            {
                return Err("Field excursion does not retrace its outward path".into());
            }
            let outward = &route[first..=route.len() / 2];
            bytes.push(u8::try_from(outward.len())?);
            for point in outward {
                for value in point.metres() {
                    bytes.extend(value.to_le_bytes());
                }
            }
        }
        if bytes.len() as u64 > MAX_BYTES {
            return Err("Field cache exceeds the read budget".into());
        }
    }
    Ok(())
}

fn take<const N: usize>(bytes: &mut &[u8]) -> Result<[u8; N]> {
    let (chunk, tail) = bytes.split_first_chunk().ok_or("Truncated field cache")?;
    *bytes = tail;
    Ok(*chunk)
}

fn position(bytes: &mut &[u8]) -> Result<GlobalPosition> {
    let mut point = [0.; 3];
    for value in &mut point {
        *value = f64::from_le_bytes(take(bytes)?);
    }
    GlobalPosition::new(point).ok_or_else(|| "Invalid cached patrol coordinate".into())
}

#[derive(Clone, Copy)]
pub(super) struct Cache<'a> {
    pub(super) inputs: [u8; 32],
    pub(super) routes: [u8; 32],
    body: &'a [u8],
    pub(super) has_feet: bool,
}

impl<'a> Cache<'a> {
    pub(super) fn parse(bytes: &'a [u8], expected: [u8; 32]) -> Result<Self> {
        if sha256(bytes) != expected {
            return Err("Field cache differs from the trusted release pin".into());
        }
        let (mut body, has_feet) = if let Some(body) = bytes.strip_prefix(MAGIC_V3) {
            (body, true)
        } else {
            (
                bytes
                    .strip_prefix(MAGIC_V2)
                    .ok_or("Unknown field cache format")?,
                false,
            )
        };
        Ok(Self {
            inputs: take(&mut body)?,
            routes: take(&mut body)?,
            body,
            has_feet,
        })
    }

    /// Decode the exact offline feet before the field routes. The count is
    /// bounded by the already parsed and input-digest-verified proposal list.
    pub(super) fn field_feet(&mut self, expected: usize) -> Result<Option<Vec<GlobalPosition>>> {
        if !self.has_feet {
            return Ok(None);
        }
        if u32::from_le_bytes(take(&mut self.body)?) as usize != expected {
            return Err("Cached field projection count mismatch".into());
        }
        (0..expected)
            .map(|_| position(&mut self.body))
            .collect::<Result<Vec<_>>>()
            .map(Some)
    }

    /// A failed first anchor can change the selected homes. Replay exactly
    /// the successful authored vertex and check access and placement afresh.
    pub(super) fn anchors(
        &mut self,
        zone: &Zone,
        requests: &mut [authoring::GroupRequest<'_>],
    ) -> Result<()> {
        let mut count = u32::from_le_bytes(take(&mut self.body)?);
        for request in requests.iter_mut().filter(|r| roaming(r.group)) {
            let group = request.group;
            if count == 0
                || u64::from_le_bytes(take(&mut self.body)?) != group.id
                || u16::from(take::<1>(&mut self.body)?[0]) != group.target_alive
            {
                return Err("Cached patrol group roster mismatch".into());
            }
            count -= 1;
            let anchor = position(&mut self.body)?.metres();
            let [x, y, z] = anchor;
            let terrain = zone
                .imported_terrain
                .as_ref()
                .ok_or("Missing group terrain")?;
            if !group.volume.polygon().iter().take(4).any(|p| *p == [x, z])
                || f64::from(terrain.height([x, z])?).to_bits() != y.to_bits()
            {
                return Err("Invalid cached group access anchor".into());
            }
            request.access = Some(authoring::Access::Pinned(anchor));
        }
        if count != 0 {
            return Err("Unexpected cached patrol groups".into());
        }
        Ok(())
    }

    pub(super) fn restore_group(
        &mut self,
        group: &SpawnGroup,
        homes: &[GlobalPosition],
        binding: &mut Binding,
    ) -> Result<()> {
        for home in homes {
            let [x, _, z] = home.metres();
            let count = take::<1>(&mut self.body)?[0];
            if !(1..=4).contains(&count) {
                return Err("Invalid cached group patrol count".into());
            }
            let mut routes = Vec::new();
            for _ in 0..count {
                let len = usize::from(take::<1>(&mut self.body)?[0]);
                if !(2..=128).contains(&len) {
                    return Err("Invalid cached group patrol length".into());
                }
                let mut path = Vec::with_capacity(2 * len - 1);
                for _ in 0..len {
                    let point = position(&mut self.body)?;
                    let [px, _, pz] = point.metres();
                    if (px - x).hypot(pz - z) > group.roam_radius_metres
                        || !group.volume.contains(point)
                    {
                        return Err("Cached patrol outside its group or home radius".into());
                    }
                    path.push(point);
                }
                for i in (0..len - 1).rev() {
                    path.push(path[i]);
                }
                routes.push(path);
            }
            binding.roaming.push(routes);
        }
        Ok(())
    }

    pub(super) fn restore(
        &self,
        binding: &mut Binding,
        points: &[GlobalPosition],
        enemy_patrols: bool,
    ) -> Result<()> {
        let start = binding.field_start.ok_or("Missing checked field homes")?;
        let mut body = self.body;
        if points.len() - start != u32::from_le_bytes(take(&mut body)?) as usize {
            return Err("Field cache home count mismatch".into());
        }
        for (slot, &home) in points.iter().enumerate().skip(start) {
            let wildlife = binding.wildlife.contains_key(&slot);
            binding.roaming[slot] = excursions(&mut body, home, wildlife, enemy_patrols)?;
        }
        if !body.is_empty() {
            return Err("Trailing field cache data".into());
        }
        Ok(())
    }
}

fn excursions(
    bytes: &mut &[u8],
    home: GlobalPosition,
    wildlife: bool,
    enemy_patrols: bool,
) -> Result<Vec<Vec<GlobalPosition>>> {
    let count = usize::from(take::<1>(bytes)?[0]);
    let limit = if wildlife {
        1
    } else {
        2 * usize::from(enemy_patrols)
    };
    if count > limit {
        return Err("Too many cached field excursions".into());
    }
    let [x, _, z] = home.metres();
    let mut result = Vec::with_capacity(count);
    for _ in 0..count {
        let steps = usize::from(take::<1>(bytes)?[0]);
        // The longest 41 m wildlife trail is sampled every two metres.
        if !(1..=21).contains(&steps) || (!wildlife && steps != 2) {
            return Err("Invalid cached field excursion length".into());
        }
        let mut path = Vec::with_capacity(2 * steps + 1);
        path.push(home);
        for _ in 0..steps {
            let point = position(bytes)?;
            let [px, _, pz] = point.metres();
            let radius = (x - px).hypot(z - pz);
            if radius > if wildlife { 41.001 } else { 4.501 } {
                return Err("Cached field excursion exceeds its patrol radius".into());
            }
            path.push(point);
        }
        for i in (0..steps).rev() {
            path.push(path[i]);
        }
        result.push(path);
    }
    Ok(result)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{simulation::creatures::Definition, targeting::Kind};

    fn encode_field(
        inputs: [u8; 32],
        routes: [u8; 32],
        field: &[Vec<Vec<GlobalPosition>>],
    ) -> Result<Vec<u8>> {
        encode(inputs, routes, field, &[], &[], None)
    }

    fn decode_field(bytes: &[u8], pin: [u8; 32]) -> Result<Cache<'_>> {
        let mut cache = Cache::parse(bytes, pin)?;
        cache.anchors(&Zone::default(), &mut [])?;
        Ok(cache)
    }

    fn point(x: f64, y: f64) -> GlobalPosition {
        GlobalPosition::new([x, y, 0.]).unwrap()
    }

    fn binding() -> Binding {
        let definition = Definition::wildlife(Kind::Rabbit).unwrap();
        let mut binding = Binding::new(definition.id(), definition.clone(), 5).unwrap();
        binding.field_start = Some(1);
        binding.roaming = vec![vec![vec![point(123., 0.)]], vec![], vec![]];
        binding.wildlife.insert(
            2,
            super::super::Wildlife {
                kind: Kind::Rabbit,
                definition,
                respawn_ms: 5000,
            },
        );
        binding
    }

    #[test]
    fn group_patrols_preserve_projected_origins_and_check_the_live_home_and_volume() {
        let group = SpawnGroup {
            id: 42,
            name: "Farm".into(),
            enabled: true,
            creature: "theia.wildlife.rabbit".into(),
            model: None,
            volume: theia_core::spawn_volume::PolygonVolume::new(
                vec![[-4., -4.], [4., -4.], [4., 4.], [-4., 4.]],
                -2.,
                2.,
            )
            .unwrap(),
            target_alive: 1,
            respawn_seconds: 30,
            rank: Default::default(),
            roam_radius_metres: 3.,
            patrol_path: None,
            seed: 42,
        };
        let first = point(0.003, -0.);
        let route = vec![first, point(2.5, 0.), first];
        let mut bytes = Vec::new();
        write_routes(&mut bytes, &[vec![route.clone()]], 0).unwrap();
        let restore = |body: &[u8], home| -> Result<Binding> {
            let mut cache = Cache {
                inputs: [0; 32],
                routes: [0; 32],
                body,
                has_feet: false,
            };
            let mut binding = binding();
            binding.roaming.clear();
            cache.restore_group(&group, &[home], &mut binding)?;
            Ok(binding)
        };
        let home = point(0., 0.);
        let result = restore(&bytes, home).unwrap();
        assert_eq!(result.roaming, [vec![route]]);
        assert!(result.roaming[0][0][0].metres()[1].is_sign_negative());
        assert!(restore(&bytes, point(-1., 0.)).is_err());
        for malformed in [
            &[0][..],
            &[5],
            &[1, 1],
            &[1, 129],
            &bytes[..bytes.len() - 1],
        ] {
            assert!(restore(malformed, home).is_err());
        }
        bytes[10..18].copy_from_slice(&3_f64.to_le_bytes());
        assert!(restore(&bytes, home).is_err());
        let groups = [Group {
            id: 7,
            anchor: [0.; 3],
            slots: 0..1,
        }];
        let bytes = encode([0; 32], [0; 32], &[], &groups, &result.roaming, None).unwrap();
        let mut cache = Cache::parse(&bytes, sha256(&bytes)).unwrap();
        let request = authoring::GroupRequest {
            group: &group,
            definition: result.definition,
            access: None,
        };
        let err = cache.anchors(&Zone::default(), &mut [request]).unwrap_err();
        assert!(err.to_string().contains("roster"));
    }

    #[test]
    fn field_cache_round_trips_signed_zero_retracing_and_leaves_authored_slots_alone() {
        let home = point(-0., 0.);
        let mid = point(2., -0.);
        let tip = point(4., 0.1234567890123456);
        let field = vec![
            vec![vec![home, mid, tip, mid, home]],
            vec![vec![home, mid, home]],
        ];
        let bytes = encode_field([1; 32], [2; 32], &field).unwrap();
        let cache = decode_field(&bytes, sha256(&bytes)).unwrap();
        assert_eq!(cache.inputs, [1; 32]);
        assert_eq!(cache.routes, [2; 32]);
        let mut binding = binding();
        let authored = binding.roaming[0].clone();
        cache.restore(&mut binding, &[home; 3], true).unwrap();
        assert_eq!(binding.roaming[0], authored);
        assert_eq!(&binding.roaming[1..], field);
        assert_eq!(
            encode_field(cache.inputs, cache.routes, &binding.roaming[1..]).unwrap(),
            bytes
        );
        assert!(binding.roaming[1][0][3].metres()[1].is_sign_negative());
        assert!(binding.roaming[1][0][4].metres()[0].is_sign_negative());
        assert!(cache.restore(&mut binding, &[home; 3], false).is_err());
    }

    #[test]
    fn v3_field_projections_round_trip_and_v2_remains_readable() {
        let feet = [point(-0., 1.25), point(5., -0.)];
        let routes = [vec![], vec![]];
        let bytes = encode([1; 32], [2; 32], &routes, &[], &[], Some(&feet)).unwrap();
        let mut cache = decode_field(&bytes, sha256(&bytes)).unwrap();
        let restored = cache.field_feet(2).unwrap().unwrap();
        assert_eq!(restored, feet);
        assert!(restored[0].metres()[0].is_sign_negative());
        assert!(restored[1].metres()[1].is_sign_negative());
        cache
            .restore(&mut binding(), &[point(0., 0.), feet[0], feet[1]], true)
            .unwrap();
        let mut cache = decode_field(&bytes, sha256(&bytes)).unwrap();
        assert!(cache.field_feet(1).is_err());
        let legacy = encode_field([1; 32], [2; 32], &routes).unwrap();
        let mut cache = decode_field(&legacy, sha256(&legacy)).unwrap();
        assert!(cache.field_feet(2).unwrap().is_none());
    }

    #[test]
    fn v3_rejects_truncated_nonfinite_or_extra_data_even_with_matching_hash() {
        let feet = [point(0., 0.), point(1., 0.)];
        let field = [vec![], vec![]];
        let mut bytes = encode([0; 32], [0; 32], &field, &[], &[], Some(&feet)).unwrap();
        let v2 = encode_field([0; 32], [0; 32], &field).unwrap();
        assert_eq!(bytes.len() - v2.len(), 4 + feet.len() * 24);
        let decode = |data: &[u8]| -> Result<()> {
            let mut cache = decode_field(data, sha256(data))?;
            let homes = cache.field_feet(2)?.ok_or("Missing feet")?;
            cache.restore(&mut binding(), &[feet[0], homes[0], homes[1]], true)
        };
        assert!(decode(&bytes).is_ok());
        for end in 0..bytes.len() {
            assert!(decode(&bytes[..end]).is_err());
        }
        bytes.push(0);
        assert!(decode(&bytes).is_err());
        bytes.truncate(bytes.len() - 1);
        let first = MAGIC_V3.len() + 64 + 4 + 4;
        bytes[first..first + 8].copy_from_slice(&f64::NAN.to_le_bytes());
        assert!(decode(&bytes).is_err());
    }

    #[test]
    fn field_cache_rejects_corruption_wrong_counts_truncation_and_trailing_data() {
        let mut bytes = encode_field([1; 32], [2; 32], &[vec![], vec![]]).unwrap();
        let pin = sha256(&bytes);
        let decode = |bytes: &[u8]| -> Result<()> {
            let cache = decode_field(bytes, sha256(bytes))?;
            cache.restore(&mut binding(), &[point(0., 0.); 3], true)
        };
        assert!(decode(&bytes).is_ok());
        for end in 0..bytes.len() {
            assert!(decode(&bytes[..end]).is_err());
        }
        bytes.push(0);
        assert!(decode_field(&bytes, pin).is_err());
        assert!(decode(&bytes).is_err());
        let wrong_count = encode_field([1; 32], [2; 32], &[vec![]]).unwrap();
        assert!(decode(&wrong_count).is_err());
        bytes[0] ^= 1;
        assert!(decode_field(&bytes, sha256(&bytes)).is_err());
    }

    #[test]
    fn field_cache_bounds_excursions_by_kind_and_rejects_invalid_points() {
        let home = point(0., 0.);
        let decode = |mut bytes: &[u8], wildlife| excursions(&mut bytes, home, wildlife, true);
        for invalid in [&[3][..], &[1, 0], &[1, 22]] {
            assert!(decode(invalid, true).is_err());
            assert!(decode(invalid, false).is_err());
        }
        assert!(encode_field([0; 32], [0; 32], &[vec![vec![home, home, point(1., 0.)]]]).is_err());
        for (x, y) in [(42., 0.), (0., f64::NAN), (0., 1e20)] {
            let mut bytes = vec![1, 2];
            for value in [x, y, 0., 3., 0., 0.] {
                bytes.extend(value.to_le_bytes());
            }
            assert!(decode(&bytes, true).is_err());
            assert!(decode(&bytes, false).is_err());
        }
        let mut bytes = vec![1, 2];
        for value in [2_f64, 0., 0., 4.51, 0., 0.] {
            bytes.extend(value.to_le_bytes());
        }
        assert!(decode(&bytes, true).is_ok());
        assert!(decode(&bytes, false).is_err());
    }
}
