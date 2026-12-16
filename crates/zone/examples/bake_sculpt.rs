//! Freeze an editor sculpt journal into a new, independently verified saved heightfield.
//! Paint stays in the editor document and should be applied after grading.
use ring::digest::{SHA256, digest};
use std::{error::Error, fs, path::PathBuf};
use theia_core::coordinates::ChunkId;
use theia_zone::{
    Zone,
    height_tiles::{MANIFEST, Store},
};

fn main() -> Result<(), Box<dyn Error + Send + Sync>> {
    let args: Vec<_> = std::env::args_os().skip(1).map(PathBuf::from).collect();
    let [draft, output] = args.as_slice() else {
        return Err("usage: bake_sculpt EDITED.zone.json NEW_HEIGHTFIELD".into());
    };
    let zone = Zone::load(draft)?;
    let terrain = zone
        .imported_terrain
        .ok_or("Expected imported heightfield")?;
    if !terrain.has_sculpt_edits() {
        return Err("No sculpt edits in draft".into());
    }
    let original = Store::open(terrain.package.as_ref())?;
    let (origin, count) = original.chunk_layout();
    let mut manifest: serde_json::Value =
        serde_json::from_slice(&fs::read(original.root().join(MANIFEST))?)?;
    let revision = manifest["revision"].as_u64().ok_or("Missing revision")?;
    manifest["revision"] = (revision + 1).into();
    fs::create_dir(output)?;
    let mut altered = 0;
    for row in 0..count[1] {
        for col in 0..count[0] {
            let x = origin[0] + col as i64;
            let z = origin[1] + row as i64;
            let id = ChunkId { x, z };
            let samples = terrain.tile_samples(id).ok_or("Missing edited tile")?;
            let mut data = b"THTILE01".to_vec();
            data.extend(x.to_le_bytes());
            data.extend(z.to_le_bytes());
            data.extend(samples.iter().flat_map(|h| h.to_le_bytes()));
            let hash = serde_json::json!(digest(&SHA256, &data).as_ref());
            let expected = &mut manifest["tiles"][row * count[0] + col];
            if *expected != hash {
                altered += 1;
                *expected = hash;
            }
            fs::write(output.join(format!("tile_{x}_{z}.height")), data)?;
        }
    }
    fs::write(output.join(MANIFEST), serde_json::to_vec(&manifest)?)?;
    let result = Store::open(output)?;
    result.verify()?;
    println!(
        "{}",
        serde_json::json!({"identity":result.identity(),"changed_tiles":altered,"tiles":count[0]*count[1]})
    );
    Ok(())
}
