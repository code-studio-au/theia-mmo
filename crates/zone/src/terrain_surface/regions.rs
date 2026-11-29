//! Named geographic regions and a distance-bounded biome blend in world metres.
use super::Biome;
use crate::{Result, require};
use serde::{Deserialize, Deserializer, Serialize, de::Error as _};
use std::{collections::BTreeMap, sync::Arc};

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Name {
    pub id: u8,
    pub name: String,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Map {
    pub terrain_identity: [u8; 32],
    pub bounds: [[f64; 2]; 2],
    pub north_positive_z: bool,
    pub size: [u32; 2],
    pub names: Vec<Name>,
    pub runs: Vec<(u8, u32)>,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Regions {
    pub map: Arc<Map>,
    pub blend_metres: u16,
    #[serde(deserialize_with = "deserialize_biomes")]
    pub biomes: BTreeMap<u8, Biome>,
}

fn deserialize_biomes<'de, D: Deserializer<'de>>(
    input: D,
) -> std::result::Result<BTreeMap<u8, Biome>, D::Error> {
    BTreeMap::<String, Biome>::deserialize(input)?
        .into_iter()
        .map(|(id, biome)| {
            let region = id.parse::<u8>().map_err(D::Error::custom)?;
            if id != region.to_string() {
                return Err(D::Error::custom(
                    "Region IDs must be decimal without padding",
                ));
            }
            Ok((region, biome))
        })
        .collect()
}

impl Regions {
    pub(crate) fn blend(
        &self,
        terrain_identity: [u8; 32],
        bounds: [[f64; 2]; 2],
        default: Biome,
    ) -> Result<Blend> {
        let map = &self.map;
        let [width, height] = map.size.map(|n| n as usize);
        require(
            terrain_identity == map.terrain_identity
                && bounds == map.bounds
                && (1..=1024).contains(&width)
                && (1..=1024).contains(&height)
                && (1..=20).contains(&map.names.len())
                && self.blend_metres <= 256,
            "Region mask differs from its heightfield or exceeds its bounds",
        )?;
        let mut known = [false; 256];
        known[0] = true;
        for region in &map.names {
            require(
                region.id != 0
                    && !known[region.id as usize]
                    && !region.name.trim().is_empty()
                    && region.name.len() <= 64
                    && !region.name.chars().any(char::is_control),
                "Invalid region ID or name",
            )?;
            known[region.id as usize] = true;
        }
        require(
            self.biomes.keys().all(|&id| id != 0 && known[id as usize]),
            "Biome assignment has an unknown region ID",
        )?;
        let count = width * height;
        let mut pixels = Vec::with_capacity(count);
        for &(region, run) in &map.runs {
            require(
                run != 0 && known[region as usize] && run as usize <= count - pixels.len(),
                "Invalid region mask run",
            )?;
            let biome = self.biomes.get(&region).copied().unwrap_or(default);
            let mut weights = [0.; 3];
            weights[biome.index()] = 1.;
            pixels.resize(pixels.len() + run as usize, weights);
        }
        require(pixels.len() == count, "Region mask sample count differs")?;
        let radius = |axis: usize, n: usize| {
            let metres_per_pixel = (bounds[1][axis] - bounds[0][axis]) / n as f64;
            (f64::from(self.blend_metres) / (2. * metres_per_pixel)).round() as usize
        };
        let mut horizontal = vec![[0.; 3]; count];
        for row in 0..height {
            blur(
                &pixels,
                &mut horizontal,
                row * width,
                1,
                width,
                radius(0, width),
            );
        }
        for column in 0..width {
            blur(
                &horizontal,
                &mut pixels,
                column,
                width,
                height,
                radius(1, height),
            );
        }
        Ok(Blend {
            map: self.map.clone(),
            pixels,
        })
    }
}

fn blur(
    input: &[[f32; 3]],
    output: &mut [[f32; 3]],
    start: usize,
    stride: usize,
    n: usize,
    radius: usize,
) {
    let at = |i: usize| input[start + i * stride];
    let radius = radius.min(n - 1);
    let mut sum = std::array::from_fn::<_, 3, _>(|i| at(0)[i] * radius as f32);
    for j in 0..=radius {
        let weights = at(j);
        for i in 0..3 {
            sum[i] += weights[i];
        }
    }
    let width = (2 * radius + 1) as f32;
    for j in 0..n {
        output[start + j * stride] = sum.map(|weight| weight / width);
        let remove = at(j.saturating_sub(radius));
        let insert = at((j + radius + 1).min(n - 1));
        for i in 0..3 {
            sum[i] += insert[i] - remove[i];
        }
    }
}

#[derive(Debug)]
pub struct Blend {
    map: Arc<Map>,
    pixels: Vec<[f32; 3]>,
}

impl Blend {
    pub(crate) fn at(&self, position: [f32; 2]) -> [f32; 3] {
        let map = &self.map;
        let [width, height] = map.size.map(|n| n as usize);
        let [[x0, z0], [x1, z1]] = map.bounds;
        let uv = [
            (f64::from(position[0]) - x0) / (x1 - x0),
            (f64::from(position[1]) - z0) / (z1 - z0),
        ];
        let [x, z] = std::array::from_fn(|axis| {
            let u = if map.north_positive_z {
                1. - uv[axis]
            } else {
                uv[axis]
            };
            (u * f64::from(map.size[axis]) - 0.5).clamp(0., f64::from(map.size[axis] - 1))
        });
        let [i, j] = [x as usize, z as usize];
        let [right, bottom] = [(i + 1).min(width - 1), (j + 1).min(height - 1)];
        let [x, z] = [(x - i as f64) as f32, (z - j as f64) as f32];
        let at = |i, j| self.pixels[j * width + i];
        std::array::from_fn(|axis| {
            let top = at(i, j)[axis] * (1. - x) + at(right, j)[axis] * x;
            let bottom = at(i, bottom)[axis] * (1. - x) + at(right, bottom)[axis] * x;
            top * (1. - z) + bottom * z
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn transition_is_local_and_obeys_legacy_map_orientation() {
        let mut settings = Regions {
            map: Arc::new(Map {
                terrain_identity: [42; 32],
                bounds: [[0., 0.], [256., 128.]],
                north_positive_z: false,
                size: [16, 1],
                names: vec![Name {
                    id: 2,
                    name: "Stoneford".into(),
                }],
                runs: vec![(0, 8), (2, 8)],
            }),
            blend_metres: 48,
            biomes: BTreeMap::from([(2, Biome::Alpine)]),
        };
        let bounds = settings.map.bounds;
        let blend = settings.blend([42; 32], bounds, Biome::Meadow).unwrap();
        assert_eq!(blend.at([64., 64.]), [1., 0., 0.]);
        assert_eq!(blend.at([128., 64.]), [0.5, 0., 0.5]);
        assert_eq!(blend.at([192., 64.]), [0., 0., 1.]);
        assert!(blend.at([112., 64.])[2] > 0.);
        assert!(settings.blend([0; 32], bounds, Biome::Meadow).is_err());
        Arc::make_mut(&mut settings.map).north_positive_z = true;
        let mirrored = settings.blend([42; 32], bounds, Biome::Meadow).unwrap();
        assert_eq!(mirrored.at([64., 64.]), [0., 0., 1.]);
        assert_eq!(mirrored.at([192., 64.]), [1., 0., 0.]);
    }

    #[test]
    fn regional_edit_roundtrips_numeric_ids_through_tagged_command() {
        use crate::{Command, Edit};
        let identity = [3_u8; 32];
        let command = serde_json::from_value::<Command>(serde_json::json!({
            "command": "apply", "expected_revision": 0,
            "edits": [{"op": "set_terrain_regions", "regions": {
                "map": {"terrain_identity": identity, "bounds": [[0., 0.], [128., 128.]],
                    "north_positive_z": false, "size": [2, 1],
                    "names": [{"id": 2, "name": "Stoneford"}], "runs": [[0,1],[2,1]]},
                "blend_metres": 64, "biomes": {"2": "alpine"}
            }}]
        }))
        .unwrap();
        let Command::Apply { edits, .. } = command else {
            panic!("expected apply")
        };
        let Edit::SetTerrainRegions {
            regions: Some(regions),
        } = &edits[0]
        else {
            panic!("expected regional assignment")
        };
        assert_eq!(regions.biomes, BTreeMap::from([(2, Biome::Alpine)]));
    }
}
