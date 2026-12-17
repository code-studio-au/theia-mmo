//! Height-derived visual surface weights for imported terrain. Physics reads heights only.
use crate::{Result, height_tiles, imported::Imported, require};
use ring::digest::{SHA256, digest};
use serde::{Deserialize, Serialize};
use std::{fs, io::Read, path::Path};
use theia_core::coordinates::ChunkId;

pub mod dressing;
pub mod regions;

const MANIFEST: &str = "surface.manifest.json";
const MAX_MANIFEST: u64 = 2 * 1024 * 1024;
pub const GRASS_ASSET: &str = "synty.kingdom.grass-tuft-02";
const GRASS_FILE: &str = "grass.glb";
const MAX_GRASS_BYTES: u64 = 8 * 1024 * 1024;

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Biome {
    #[default]
    Meadow,
    Desert,
    Alpine,
}

impl Biome {
    pub const ALL: [Self; 3] = [Self::Meadow, Self::Desert, Self::Alpine];

    pub const fn index(self) -> usize {
        match self {
            Self::Meadow => 0,
            Self::Desert => 1,
            Self::Alpine => 2,
        }
    }
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Season {
    Spring,
    #[default]
    Summer,
    Autumn,
    Winter,
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Style {
    pub biome: Biome,
    #[serde(default)]
    pub season: Season,
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub grass_cover: bool,
}

fn smooth(start: f32, end: f32, value: f32) -> f32 {
    let t = ((value - start) / (end - start)).clamp(0., 1.);
    t * t * (3. - 2. * t)
}

impl Style {
    /// Grass, dirt, rock, sand, snow. Slope is metres of rise per metre.
    pub fn weights(self, height: f32, slope: f32, xz: [f32; 2]) -> [f32; 5] {
        let [x, z] = xz;
        let variation =
            (0.55 * (x * 0.047 + z * 0.031).sin() + 0.45 * (x * 0.018 - z * 0.069).cos()) * 0.5
                + 0.5;
        let rock = smooth(0.28, 0.97, slope);
        let loose = 1. - rock;
        let (grass, dirt, sand) = match self.biome {
            Biome::Meadow => {
                let dirt = 0.06 + 0.30 * smooth(0.53, 0.96, variation);
                (1. - dirt, dirt, 0.)
            }
            Biome::Desert => {
                let dirt = 0.12 + 0.24 * variation;
                (0., dirt, 1. - dirt)
            }
            Biome::Alpine => (0.55 - 0.32 * variation, 0.40 + 0.32 * variation, 0.05),
        };
        let snow_line = match (self.biome, self.season) {
            (Biome::Desert, _) => None,
            (Biome::Meadow, Season::Winter) => Some(36.),
            (Biome::Meadow, _) => None,
            (Biome::Alpine, season) => Some(match season {
                Season::Spring => 155.,
                Season::Summer => 195.,
                Season::Autumn => 174.,
                Season::Winter => 128.,
            }),
        };
        let snow = snow_line.map_or(0., |line| {
            smooth(line, line + 34., height + (variation - 0.5) * 10.)
                * (1. - 0.94 * smooth(0.24, 0.9, slope))
        });
        let bare = 1. - snow;
        [
            grass * loose * bare,
            dirt * loose * bare,
            rock * bare,
            sand * loose * bare,
            snow,
        ]
    }
}

/// The fifth channel is the remaining weight after the four authored layers.
pub(crate) fn pack(weights: [f32; 5], paint: [u8; 5]) -> [u8; 4] {
    let blended = std::array::from_fn::<_, 5, _>(|i| {
        weights[i] * f32::from(paint[4]) + if i < 4 { f32::from(paint[i]) } else { 0. }
    });
    let mut sum = 0_f32;
    std::array::from_fn(|i| {
        let before = sum.round() as u8;
        sum += blended[i];
        (sum.round() as u8).saturating_sub(before)
    })
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Manifest {
    schema: u32,
    height_identity: [u8; 32],
    style: Style,
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    regional: bool,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    grass_digest: Option<[u8; 32]>,
    hashes: Vec<[u8; 32]>,
}

pub struct Store {
    root: std::path::PathBuf,
    manifest: Manifest,
    origin: [i64; 2],
    counts: [usize; 2],
    axis: usize,
}

fn hash(bytes: &[u8]) -> [u8; 32] {
    digest(&SHA256, bytes).as_ref().try_into().unwrap()
}

fn name(id: ChunkId) -> String {
    format!("tile_{}_{}.surface", id.x, id.z)
}

fn read(root: &Path, name: &str, max: u64) -> Result<Vec<u8>> {
    let file = root.join(name).canonicalize().map_err(|e| e.to_string())?;
    require(
        file.starts_with(root) && file.is_file(),
        "Invalid surface path",
    )?;
    let mut bytes = Vec::new();
    fs::File::open(file)
        .map_err(|e| e.to_string())?
        .take(max + 1)
        .read_to_end(&mut bytes)
        .map_err(|e| e.to_string())?;
    require(
        bytes.len() as u64 <= max,
        "Surface file exceeds its byte budget",
    )?;
    Ok(bytes)
}

impl Store {
    pub fn open(heights: &height_tiles::Store) -> Result<Option<Self>> {
        let root = heights.root();
        if !root
            .join(MANIFEST)
            .try_exists()
            .map_err(|e| e.to_string())?
        {
            return Ok(None);
        }
        let manifest: Manifest = serde_json::from_slice(&read(root, MANIFEST, MAX_MANIFEST)?)
            .map_err(|e| e.to_string())?;
        let (origin, counts) = heights.chunk_layout();
        require(
            manifest.schema == schema(manifest.regional, manifest.style.grass_cover)
                && manifest.height_identity == heights.identity()
                && counts[0] * counts[1] <= 125 * 125
                && manifest.grass_digest.is_some() == manifest.style.grass_cover
                && manifest.hashes.len() == counts[0] * counts[1],
            "Surface manifest differs from its heightfield",
        )?;
        Ok(Some(Self {
            root: root.to_owned(),
            manifest,
            origin,
            counts,
            axis: heights.cells() + 1,
        }))
    }

    pub fn style(&self) -> Style {
        self.manifest.style
    }

    pub fn regional(&self) -> bool {
        self.manifest.regional
    }

    pub fn grass(&self) -> Result<Option<Vec<u8>>> {
        let Some(digest) = self.manifest.grass_digest else {
            return Ok(None);
        };
        let bytes = read(&self.root, GRASS_FILE, MAX_GRASS_BYTES)?;
        require(hash(&bytes) == digest, "Grass model digest differs")?;
        Ok(Some(bytes))
    }

    pub fn tile(&self, id: ChunkId) -> Result<Vec<u8>> {
        let ix = id.x - self.origin[0];
        let iz = id.z - self.origin[1];
        require(
            (0..self.counts[0] as i64).contains(&ix) && (0..self.counts[1] as i64).contains(&iz),
            "Surface tile outside heightfield",
        )?;
        let layer_bytes = self.axis.pow(2) * 4;
        let expected = layer_bytes * if self.regional() { 2 } else { 1 };
        let bytes = read(&self.root, &name(id), expected as u64)?;
        require(
            bytes.len() == expected
                && hash(&bytes) == self.manifest.hashes[iz as usize * self.counts[0] + ix as usize]
                && bytes[..layer_bytes]
                    .as_chunks::<4>()
                    .0
                    .iter()
                    .all(|p| p.iter().map(|&v| u16::from(v)).sum::<u16>() <= 255)
                && bytes[layer_bytes..]
                    .as_chunks::<4>()
                    .0
                    .iter()
                    .all(|p| p[3] == 0 && p.iter().map(|&v| u16::from(v)).sum::<u16>() == 255),
            "Surface tile digest or weights differ",
        )?;
        Ok(bytes)
    }
}

fn schema(regional: bool, grass: bool) -> u32 {
    if grass {
        3
    } else if regional {
        2
    } else {
        1
    }
}

/// Run on the editor's staged heightfield before publishing it.
pub fn bake(source: &Imported, root: &Path, grass: Option<&[u8]>) -> Result<()> {
    let Some(style) = source.style else {
        return Ok(());
    };
    let grass_digest = if style.grass_cover {
        let bytes =
            grass.ok_or("Grass cover requires the Kingdom grass tuft in the scenery library")?;
        require(
            bytes.starts_with(b"glTF") && bytes.len() as u64 <= MAX_GRASS_BYTES,
            "Invalid grass cover model",
        )?;
        fs::write(root.join(GRASS_FILE), bytes).map_err(|e| e.to_string())?;
        Some(hash(bytes))
    } else {
        None
    };
    let mut hashes = Vec::with_capacity(source.tile_count());
    for (id, _) in source.tiles() {
        let pixels = source
            .surface_tile(id)
            .ok_or("Surface tile is unavailable")?;
        hashes.push(hash(&pixels));
        fs::write(root.join(name(id)), pixels).map_err(|e| e.to_string())?;
    }
    let manifest = Manifest {
        schema: schema(source.has_regional_surfaces(), style.grass_cover),
        height_identity: source.identity,
        style,
        regional: source.has_regional_surfaces(),
        grass_digest,
        hashes,
    };
    let bytes = serde_json::to_vec(&manifest).map_err(|e| e.to_string())?;
    require(
        bytes.len() as u64 <= MAX_MANIFEST,
        "Surface manifest exceeds its byte budget",
    )?;
    fs::write(root.join(MANIFEST), bytes).map_err(|e| e.to_string())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn biome_and_season_respect_elevation_slope_and_paint() {
        let meadow = Style::default();
        let desert = Style {
            biome: Biome::Desert,
            ..meadow
        };
        let alpine = Style {
            biome: Biome::Alpine,
            ..meadow
        };
        let winter = Style {
            season: Season::Winter,
            ..alpine
        };
        assert!(meadow.weights(45., 0., [0.; 2])[0] > 0.65);
        assert!(desert.weights(45., 0., [0.; 2])[3] > 0.6);
        assert!(meadow.weights(45., 1.1, [0.; 2])[2] > 0.99);
        assert!(winter.weights(175., 0., [0.; 2])[4] > 0.9);
        assert_eq!(alpine.weights(175., 0., [0.; 2])[4], 0.);
        assert!(winter.weights(240., 1.2, [0.; 2])[2] > 0.9);
        assert_eq!(
            pack(winter.weights(240., 0., [0.; 2]), [0, 255, 0, 0, 0]),
            [0, 255, 0, 0]
        );
    }
}
