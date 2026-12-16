//! Release-pinned field excursions. Only store the outbound points, as raw
//! little-endian f64s. The origin and retraced return come from live checked
//! homes and the same samples. Neither a package nor its client proof is a pin.
use super::{Binding, GlobalPosition, Result};
use crate::terrain::sha256;

const MAGIC: &[u8] = b"theia-field-excursions-v1\0";
pub(super) const MAX_BYTES: u64 = 64 * 1024 * 1024;

pub(super) fn encode(
    inputs: [u8; 32],
    routes: [u8; 32],
    field: &[Vec<Vec<GlobalPosition>>],
) -> Result<Vec<u8>> {
    let mut bytes = MAGIC.to_vec();
    bytes.extend(inputs);
    bytes.extend(routes);
    bytes.extend(u32::try_from(field.len())?.to_le_bytes());
    for excursions in field {
        bytes.push(u8::try_from(excursions.len())?);
        for route in excursions {
            if route.len() < 3
                || route.len().is_multiple_of(2)
                || !route.iter().eq(route.iter().rev())
            {
                return Err("Field excursion does not retrace its outward path".into());
            }
            let steps = route.len() / 2;
            bytes.push(u8::try_from(steps)?);
            for point in &route[1..=steps] {
                for value in point.metres() {
                    bytes.extend(value.to_le_bytes());
                }
            }
        }
        if bytes.len() as u64 > MAX_BYTES {
            return Err("Field cache exceeds the read budget".into());
        }
    }
    Ok(bytes)
}

fn take<const N: usize>(bytes: &mut &[u8]) -> Result<[u8; N]> {
    let (chunk, tail) = bytes.split_first_chunk().ok_or("Truncated field cache")?;
    *bytes = tail;
    Ok(*chunk)
}

pub(super) struct Cache<'a> {
    pub(super) inputs: [u8; 32],
    pub(super) routes: [u8; 32],
    body: &'a [u8],
}

impl<'a> Cache<'a> {
    pub(super) fn parse(bytes: &'a [u8], expected: [u8; 32]) -> Result<Self> {
        if sha256(bytes) != expected {
            return Err("Field cache differs from the trusted release pin".into());
        }
        let mut body = bytes
            .strip_prefix(MAGIC)
            .ok_or("Unknown field cache format")?;
        Ok(Self {
            inputs: take(&mut body)?,
            routes: take(&mut body)?,
            body,
        })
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
            let mut point = [0.; 3];
            for value in &mut point {
                *value = f64::from_le_bytes(take(bytes)?);
            }
            let radius = (x - point[0]).hypot(z - point[2]);
            if radius > if wildlife { 41.001 } else { 4.501 } {
                return Err("Cached field excursion exceeds its patrol radius".into());
            }
            path.push(GlobalPosition::new(point).ok_or("Invalid cached field coordinate")?);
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
    fn field_cache_round_trips_signed_zero_retracing_and_leaves_authored_slots_alone() {
        let home = point(-0., 0.);
        let mid = point(2., -0.);
        let tip = point(4., 0.1234567890123456);
        let field = vec![
            vec![vec![home, mid, tip, mid, home]],
            vec![vec![home, mid, home]],
        ];
        let bytes = encode([1; 32], [2; 32], &field).unwrap();
        let cache = Cache::parse(&bytes, sha256(&bytes)).unwrap();
        assert_eq!(cache.inputs, [1; 32]);
        assert_eq!(cache.routes, [2; 32]);
        let mut binding = binding();
        let authored = binding.roaming[0].clone();
        cache.restore(&mut binding, &[home; 3], true).unwrap();
        assert_eq!(binding.roaming[0], authored);
        assert_eq!(&binding.roaming[1..], field);
        assert_eq!(
            encode(cache.inputs, cache.routes, &binding.roaming[1..]).unwrap(),
            bytes
        );
        assert!(binding.roaming[1][0][3].metres()[1].is_sign_negative());
        assert!(binding.roaming[1][0][4].metres()[0].is_sign_negative());
        assert!(cache.restore(&mut binding, &[home; 3], false).is_err());
    }

    #[test]
    fn field_cache_rejects_corruption_wrong_counts_truncation_and_trailing_data() {
        let mut bytes = encode([1; 32], [2; 32], &[vec![], vec![]]).unwrap();
        let pin = sha256(&bytes);
        let decode = |bytes: &[u8]| -> Result<()> {
            let cache = Cache::parse(bytes, sha256(bytes))?;
            cache.restore(&mut binding(), &[point(0., 0.); 3], true)
        };
        assert!(decode(&bytes).is_ok());
        for end in 0..bytes.len() {
            assert!(decode(&bytes[..end]).is_err());
        }
        bytes.push(0);
        assert!(Cache::parse(&bytes, pin).is_err());
        assert!(decode(&bytes).is_err());
        let wrong_count = encode([1; 32], [2; 32], &[vec![]]).unwrap();
        assert!(decode(&wrong_count).is_err());
        bytes[0] ^= 1;
        assert!(Cache::parse(&bytes, sha256(&bytes)).is_err());
    }

    #[test]
    fn field_cache_bounds_excursions_by_kind_and_rejects_invalid_points() {
        let home = point(0., 0.);
        let decode = |mut bytes: &[u8], wildlife| excursions(&mut bytes, home, wildlife, true);
        for invalid in [&[3][..], &[1, 0], &[1, 22]] {
            assert!(decode(invalid, true).is_err());
            assert!(decode(invalid, false).is_err());
        }
        assert!(encode([0; 32], [0; 32], &[vec![vec![home, home, point(1., 0.)]]]).is_err());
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
