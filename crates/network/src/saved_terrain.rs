//! Geometry adapter and offline baker for the shared immutable height-tile reader.
use crate::{
    Result,
    procedural::{self, Geometry},
};
use ring::digest::{SHA256, digest};
use std::{
    fs::{self, OpenOptions},
    io::Write,
    ops::Deref,
    path::Path,
};
use theia_core::{content::ContentId, coordinates::ChunkId};
pub use theia_zone::height_tiles::{MANIFEST, Stats};
const AXIS: usize = 125;
const SAMPLES: usize = 33;
const MAGIC: &[u8; 8] = b"THTILE01";
fn hash(bytes: &[u8]) -> [u8; 32] {
    digest(&SHA256, bytes).as_ref().try_into().unwrap()
}
fn name(id: ChunkId) -> String {
    format!("tile_{}_{}.height", id.x, id.z)
}
type Tiles = std::sync::Mutex<std::collections::BTreeMap<(i64, i64), std::sync::Arc<Vec<f32>>>>;

pub struct Store(theia_zone::height_tiles::Store, Option<Tiles>);
impl Deref for Store {
    type Target = theia_zone::height_tiles::Store;
    fn deref(&self) -> &Self::Target {
        &self.0
    }
}
impl Store {
    pub fn open(root: &Path) -> Result<Self> {
        Ok(Self(theia_zone::height_tiles::Store::open(root)?, None))
    }

    /// One immutable manifest per client process. Reuse only tiles whose
    /// coordinates, digest and finite height range passed the normal reader.
    /// Keep editors, verification and the default server path uncached.
    pub fn open_client(root: &Path) -> Result<Self> {
        Ok(Self(
            theia_zone::height_tiles::Store::open(root)?,
            Some(Tiles::default()),
        ))
    }

    fn samples(&self, id: ChunkId) -> Result<std::sync::Arc<Vec<f32>>> {
        let Some(tiles) = &self.1 else {
            return Ok(std::sync::Arc::new(self.heights(id)?));
        };
        let key = (id.x, id.z);
        let lock = || tiles.lock().map_err(|_| "Terrain cache unavailable");
        if let Some(tile) = lock()?.get(&key) {
            return Ok(tile.clone());
        }
        let tile = std::sync::Arc::new(self.heights(id)?);
        let mut cache = lock()?;
        // At most 256 tiles of 129 by 129 samples. Evict in small groups
        // to preserve locality without moving nodes on each hit.
        if cache.len() >= 256 {
            for _ in 0..32 {
                cache.pop_first();
            }
        }
        cache.insert(key, tile.clone());
        Ok(tile)
    }
    pub fn geometry(&self, id: ChunkId, cells: usize) -> Result<Geometry> {
        if !matches!(cells, 8 | 32 | 64 | 128) || cells > self.cells() {
            return Err("Unsupported terrain detail".into());
        }
        let heights = self.samples(id)?;
        // Topology and triangulation are shared with the retained baseline.
        let mut g = procedural::grid(cells);
        for (i, p) in g.positions.iter_mut().enumerate() {
            p[1] = heights[(i / (cells + 1)) * (self.cells() / cells) * (self.cells() + 1)
                + (i % (cells + 1)) * (self.cells() / cells)];
        }
        Ok(g)
    }
}

/// Offline tool. Refuses existing destinations; manifest publication is last.
pub fn bake(root: &Path, content_id: &str, revision: u32) -> Result<()> {
    if ContentId::new(content_id).is_none() || revision == 0 {
        return Err("Invalid terrain ID/revision".into());
    }
    fs::create_dir(root)?;
    let mut tiles = Vec::with_capacity(AXIS * AXIS);
    for z in 0..AXIS {
        for x in 0..AXIS {
            let id = ChunkId {
                x: x as i64,
                z: z as i64,
            };
            let mut bytes = MAGIC.to_vec();
            bytes.extend(id.x.to_le_bytes());
            bytes.extend(id.z.to_le_bytes());
            for p in procedural::geometry(id, 32).positions {
                bytes.extend(p[1].to_le_bytes());
            }
            OpenOptions::new()
                .write(true)
                .create_new(true)
                .open(root.join(name(id)))?
                .write_all(&bytes)?;
            tiles.push(hash(&bytes));
        }
    }
    let manifest = serde_json::json!({
        "schema": 1, "content_id": content_id, "revision": revision,
        "chunk_metres": 128, "chunks_per_axis": AXIS,
        "samples_per_axis": SAMPLES, "tiles": tiles,
    });
    OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(root.join(MANIFEST))?
        .write_all(&serde_json::to_vec(&manifest)?)?;
    Ok(())
}
