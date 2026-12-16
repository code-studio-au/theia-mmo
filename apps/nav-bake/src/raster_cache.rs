//! Optional offline cache for unchanged terrain across editor exports. Only
//! capture a tile after validation. The input identity covers every clipped
//! triangle, voxel settings and tile coordinate. A new spawn or visual does
//! not change that geometry. Rebind the output to the new world before use.
use std::{io::Read, path::PathBuf};
use theia_core::coordinates::ChunkId;
use theia_network::{
    navigation::{Agent, MAX_TILE_BYTES, Tile},
    procedural::Geometry,
    terrain::sha256,
};

pub(super) struct Cache {
    input: [u8; 32],
    path: PathBuf,
}
impl Cache {
    pub(super) fn for_tile(
        root: &std::path::Path,
        id: ChunkId,
        agent: Agent,
        g: &Geometry,
    ) -> Self {
        let mut input = b"theia-rerecast-0.5-regional-1".to_vec();
        input.extend(id.x.to_le_bytes());
        input.extend(id.z.to_le_bytes());
        input.extend(serde_json::to_vec(&agent).expect("finite agent"));
        input.extend((g.positions.len() as u64).to_le_bytes());
        for coord in g.positions.iter().flatten() {
            input.extend(coord.to_le_bytes());
        }
        for index in g.triangles.iter().flatten() {
            input.extend(index.to_le_bytes());
        }
        let input = sha256(&input);
        let name: String = input.iter().map(|v| format!("{v:02x}")).collect();
        Self {
            input,
            path: root.join(format!("{name}.tile")),
        }
    }
    pub(super) fn restore(&self, source: [u8; 32]) -> Option<Tile> {
        let mut bytes = Vec::new();
        std::fs::File::open(&self.path)
            .ok()?
            .take(MAX_TILE_BYTES as u64 + 33)
            .read_to_end(&mut bytes)
            .ok()?;
        let data = bytes.get(32..)?;
        if sha256(data) != bytes[..32] {
            return None;
        }
        let mut tile = Tile::decode(data).ok()?;
        if tile.source != self.input {
            return None;
        }
        tile.source = source;
        Some(tile)
    }
    pub(super) fn save(&self, tile: &Tile) {
        let mut tile = tile.clone();
        tile.source = self.input;
        if let Ok(data) = tile.encode() {
            let mut payload = sha256(&data).to_vec();
            payload.extend(data);
            let temp = self
                .path
                .with_extension(format!("{}.partial", std::process::id()));
            if std::fs::write(&temp, payload).is_ok() {
                let _ = std::fs::rename(temp, &self.path);
            }
        }
    }
}

#[test]
fn validated_cache_rebinds_source_and_rejects_changed_geometry_or_damage() {
    let root = std::env::temp_dir().join(format!("theia-raster-{}", std::process::id()));
    std::fs::create_dir(&root).unwrap();
    let id = ChunkId { x: 9, z: 26 };
    let agent = Agent::development();
    let mut geometry = Geometry {
        positions: vec![
            [0., 0., 0.],
            [0., 0., 128.],
            [128., 0., 128.],
            [128., 0., 0.],
        ],
        triangles: vec![[0, 1, 2], [0, 2, 3]],
    };
    let cache = Cache::for_tile(&root, id, agent, &geometry);
    geometry.positions[0][1] = 0.5;
    let changed = Cache::for_tile(&root, id, agent, &geometry);
    assert_ne!(cache.path, changed.path);
    geometry.positions[0][1] = 0.;
    let tile = theia_nav_bake::bake(id, [7; 32], agent, geometry).unwrap();
    cache.save(&tile);
    let recovered = cache.restore([8; 32]).unwrap();
    assert_eq!(recovered.source, [8; 32]);
    assert_eq!(recovered.polygons, tile.polygons);
    std::fs::copy(&cache.path, &changed.path).unwrap();
    assert!(changed.restore([8; 32]).is_none());
    let mut bytes = std::fs::read(&cache.path).unwrap();
    bytes[35] ^= 1;
    std::fs::write(&cache.path, bytes).unwrap();
    assert!(cache.restore([8; 32]).is_none());
    std::fs::remove_file(&cache.path).unwrap();
    std::fs::remove_file(&changed.path).unwrap();
    std::fs::remove_dir(&root).unwrap();
}
