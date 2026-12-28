//! Cache only an ordering of source rows. Never accept positions, transforms,
//! mesh handles or world state from a writable user directory.
use super::Cell;
use std::fs::{self, File};
use std::io::{Read, Write};
use std::path::PathBuf;
use theia_core::preparation::hash;

pub(super) struct Index {
    path: PathBuf,
    key: String,
}

impl Index {
    pub(super) fn from_source(source: &[u8]) -> Option<Self> {
        let root = PathBuf::from(std::env::var_os("THEIA_CLIENT_CACHE")?);
        let build = std::env::var("THEIA_CLIENT_SHA256").ok()?;
        if !root.is_absolute() || build.len() != 64 || !build.bytes().all(|b| b.is_ascii_hexdigit())
        {
            return None;
        }
        let version = env!("CARGO_PKG_VERSION");
        let key = hash(format!("cells-1/{version}/{build}/{}", hash(source)).as_bytes());
        Some(Self {
            path: root.join("dressing-v1.bin"),
            key,
        })
    }

    fn load(&self, cells: &[Cell]) -> Option<Vec<usize>> {
        let size = 128 + cells.len() * 4;
        let mut bytes = Vec::with_capacity(size);
        File::open(&self.path)
            .ok()?
            .take(size as u64 + 1)
            .read_to_end(&mut bytes)
            .ok()?;
        if bytes.len() != size
            || &bytes[..64] != self.key.as_bytes()
            || &bytes[64..128] != hash(&bytes[128..]).as_bytes()
        {
            return None;
        }
        let mut order = Vec::with_capacity(cells.len());
        let mut last = None;
        for row in bytes[128..].as_chunks::<4>().0 {
            let i = u32::from_le_bytes(*row) as usize;
            let pair = (*cells.get(i)?, i);
            // Strict ordering plus length proves completeness, no duplicates
            // and the original order within each cell, even on a forged hit.
            if last.is_some_and(|prev| prev >= pair) {
                return None;
            }
            last = Some(pair);
            order.push(i);
        }
        Some(order)
    }

    fn store(&self, order: &[usize]) -> std::io::Result<()> {
        let data: Vec<_> = order
            .iter()
            .flat_map(|&i| (i as u32).to_le_bytes())
            .collect();
        fs::create_dir_all(self.path.parent().unwrap())?;
        let tmp = self
            .path
            .with_extension(format!("{}.tmp", std::process::id()));
        let mut file = File::create_new(&tmp)?;
        let result = (|| {
            file.write_all(self.key.as_bytes())?;
            file.write_all(hash(&data).as_bytes())?;
            file.write_all(&data)?;
            file.sync_all()?;
            drop(file);
            fs::rename(&tmp, &self.path)
        })();
        if result.is_err() {
            let _ = fs::remove_file(tmp);
        }
        result
    }

    pub(super) fn order(&self, cells: &[Cell]) -> Vec<usize> {
        let start = std::time::Instant::now();
        let (order, status) = if let Some(order) = self.load(cells) {
            (order, "hit")
        } else {
            let mut order: Vec<_> = (0..cells.len()).collect();
            order.sort_by_key(|&i| cells[i]);
            let status = if self.store(&order).is_ok() {
                "miss"
            } else {
                "unwritable"
            };
            (order, status)
        };
        let ms = start.elapsed().as_millis();
        eprintln!("theia_cache dressing={status} ms={ms}");
        order
    }
}

#[test]
fn stable_order_rejects_corrupt_stale_and_duplicate_indices() {
    let path = std::env::temp_dir().join(format!("theia-index-{}", std::process::id()));
    let mut index = Index {
        path,
        key: hash(b"test"),
    };
    let cells = [Cell(1, 0, 0), Cell(0, 0, 0), Cell(1, 0, 0)];
    assert_eq!(index.order(&cells), [1, 0, 2]);
    assert_eq!(index.order(&cells), [1, 0, 2]);
    assert_eq!(index.load(&cells).unwrap(), [1, 0, 2]);
    index.key = hash(b"changed");
    assert!(index.load(&cells).is_none());
    index.store(&[1, 0, 0]).unwrap();
    assert!(index.load(&cells).is_none());
    index.store(&[1, 2, 0]).unwrap();
    assert!(index.load(&cells).is_none()); // unstable tie
    index.store(&[1, 0, 3]).unwrap();
    assert!(index.load(&cells).is_none()); // out of range
    fs::write(&index.path, b"corrupt").unwrap();
    assert!(index.load(&cells).is_none());
    assert_eq!(index.order(&cells), [1, 0, 2]);
    assert_eq!(index.load(&cells).unwrap(), [1, 0, 2]);
    fs::remove_file(index.path).unwrap();
}
