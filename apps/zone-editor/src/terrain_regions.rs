//! Import the region IDs from the cartography used by the game.
use super::*;
use serde::Deserialize;
use std::sync::Arc;
use theia_zone::terrain_surface::{
    Biome,
    regions::{Map, Name, Regions},
};

#[derive(Deserialize)]
struct Overview {
    schema: u32,
    terrain_identity: [u8; 32],
    bounds: [[f64; 2]; 2],
    north_positive_z: bool,
    regions: Vec<Name>,
}

pub(super) fn load(path: &std::path::Path) -> Result<Regions, String> {
    let overview: Overview = serde_json::from_slice(&scenery_library::bounded(path, 64 * 1024)?)
        .map_err(|e| e.to_string())?;
    if !matches!(overview.schema, 2 | 3) || overview.regions.is_empty() {
        return Err("Choose cartography with named regions".into());
    }
    let path = path.canonicalize().map_err(|e| e.to_string())?;
    let folder = path.parent().ok_or("Region map needs a directory")?;
    let mask = folder
        .join("regions.png")
        .canonicalize()
        .map_err(|e| e.to_string())?;
    if !mask.starts_with(folder) {
        return Err("Region mask escapes its map folder".into());
    }
    let png = scenery_library::bounded(&mask, 8 * 1024 * 1024)?;
    if png.len() < 24 || &png[..8] != b"\x89PNG\r\n\x1a\n" || &png[12..16] != b"IHDR" {
        return Err("Region mask needs a PNG header".into());
    }
    let size = [
        u32::from_be_bytes(png[16..20].try_into().unwrap()),
        u32::from_be_bytes(png[20..24].try_into().unwrap()),
    ];
    if size.iter().any(|n| !(1..=1024).contains(n)) {
        return Err("Region mask exceeds 1024 pixels per axis".into());
    }
    let image = Image::from_buffer(
        &png,
        bevy::image::ImageType::Extension("png"),
        bevy::image::CompressedImageFormats::NONE,
        true,
        bevy::image::ImageSampler::default(),
        bevy::asset::RenderAssetUsages::default(),
    )
    .map_err(|e| e.to_string())?;
    let pixels = image.data.ok_or("Missing region mask pixels")?;
    if pixels.len() != (size[0] * size[1] * 4) as usize {
        return Err("Region mask needs RGBA8 pixels".into());
    }
    let mut runs: Vec<(u8, u32)> = Vec::new();
    for [region, ..] in pixels.as_chunks::<4>().0 {
        if let Some((last, count)) = runs.last_mut()
            && last == region
        {
            *count += 1;
        } else {
            runs.push((*region, 1));
        }
    }
    Ok(Regions {
        map: Arc::new(Map {
            terrain_identity: overview.terrain_identity,
            bounds: overview.bounds,
            north_positive_z: overview.north_positive_z,
            size,
            names: overview.regions,
            runs,
        }),
        blend_metres: 48,
        biomes: Default::default(),
    })
}

pub(super) fn selected(regions: &Regions, index: usize) -> &Name {
    &regions.map.names[index % regions.map.names.len()]
}

pub(super) fn action(session: &mut Session, action: Action) {
    if matches!(action, Action::TerrainRegionsOpen) {
        session.regions_open_requested = true;
        return;
    }
    let Some(mut regions) = session
        .editor
        .zone()
        .imported_terrain
        .as_ref()
        .and_then(|terrain| terrain.regions().cloned())
    else {
        return;
    };
    match action {
        Action::TerrainRegion => {
            session.region_index = (session.region_index + 1) % regions.map.names.len();
            return;
        }
        Action::TerrainRegionBiome => {
            let id = selected(&regions, session.region_index).id;
            let next = match regions.biomes.get(&id) {
                None => Some(Biome::Meadow),
                Some(Biome::Meadow) => Some(Biome::Desert),
                Some(Biome::Desert) => Some(Biome::Alpine),
                Some(Biome::Alpine) => None,
            };
            if let Some(biome) = next {
                regions.biomes.insert(id, biome);
            } else {
                regions.biomes.remove(&id);
            }
        }
        Action::TerrainRegionBlend => {
            regions.blend_metres = [0, 16, 32, 48, 64, 96, 128, 256]
                .into_iter()
                .find(|m| *m > regions.blend_metres)
                .unwrap_or(0);
        }
        Action::TerrainRegionsClear => {
            session.edit(vec![Edit::SetTerrainRegions { regions: None }]);
            return;
        }
        _ => return,
    }
    session.edit(vec![Edit::SetTerrainRegions {
        regions: Some(regions),
    }]);
}
