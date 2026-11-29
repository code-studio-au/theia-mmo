//! Shared standard-material modular hero presentation for game and creation preview.
use bevy::prelude::*;
use std::collections::{BTreeMap, BTreeSet};
use theia_core::appearance::Appearance;

#[derive(Component)]
struct Applied(Appearance);
#[derive(Resource, Default)]
struct Palettes(BTreeMap<String, Handle<StandardMaterial>>);
#[derive(Resource, Default)]
struct DyeMasks(BTreeMap<String, Handle<Image>>);
/// One reusable texture/material per dyed actor, released with its root.
/// Slider edits never accumulate a cache of arbitrary RGB combinations.
#[derive(Component)]
struct Dyed {
    key: (String, theia_core::appearance::Dyes),
    image: Handle<Image>,
    material: Handle<StandardMaterial>,
}

pub fn applied(world: &World, root: Entity) -> Option<Appearance> {
    world.get::<Applied>(root).map(|a| a.0)
}

/// Returns false while the world asset is still instantiating. Caller keeps it hidden.
pub fn apply(
    world: &mut World,
    root: Entity,
    appearance: Appearance,
    source: &str,
) -> Result<bool, String> {
    if applied(world, root) == Some(appearance) {
        return Ok(true);
    }
    let mut entities = vec![root];
    let mut index = 0;
    while index < entities.len() {
        if let Some(children) = world.get::<Children>(entities[index]) {
            entities.extend(children.iter());
        }
        index += 1;
    }
    let parts: Vec<_> = entities
        .iter()
        .filter_map(|&e| {
            let name = world.get::<Name>(e)?.as_str();
            name.starts_with("Chr_").then(|| (e, name.to_owned()))
        })
        .collect();
    if parts.is_empty() {
        return Ok(false);
    }
    let selected: BTreeSet<_> = appearance.parts().into_iter().collect();
    if !selected
        .iter()
        .all(|name| parts.iter().any(|(_, actual)| actual == name))
    {
        return Err("Modular hero is missing a selected body part".into());
    }
    // Equipment is attached elsewhere on this skeleton. Palette changes must
    // only affect the modular body parts, never a weapon or another attachment.
    let material_entities = part_materials(world, parts.iter().map(|(e, _)| *e));
    if material_entities.is_empty() {
        return Ok(false);
    }
    let palette_path = format!("{source}://{}", appearance.palette());
    world.init_resource::<Palettes>();
    let handle = if let Some(handle) = world.resource::<Palettes>().0.get(&palette_path) {
        handle.clone()
    } else {
        let texture = world
            .resource::<AssetServer>()
            .load_builder()
            .with_settings(|settings: &mut bevy::image::ImageLoaderSettings| {
                settings.asset_usage = bevy::asset::RenderAssetUsages::default();
            })
            .load(palette_path.clone());
        let material = world
            .resource_mut::<Assets<StandardMaterial>>()
            .add(StandardMaterial {
                base_color_texture: Some(texture),
                perceptual_roughness: 0.8,
                ..default()
            });
        world
            .resource_mut::<Palettes>()
            .0
            .insert(palette_path.clone(), material.clone());
        material
    };
    let texture = world
        .resource::<Assets<StandardMaterial>>()
        .get(&handle)
        .and_then(|m| m.base_color_texture.as_ref())
        .unwrap();
    let server = world.resource::<AssetServer>();
    if matches!(
        server.load_state(texture.id()),
        bevy::asset::LoadState::Failed(_)
    ) {
        return Err("Hero palette failed to load".into());
    }
    if !server.is_loaded_with_dependencies(texture.id()) {
        return Ok(false);
    }
    let handle = if appearance.dyes().iter().any(Option::is_some) {
        let Some(dyed) = dye_material(world, root, appearance, source, &palette_path, &handle)?
        else {
            return Ok(false);
        };
        dyed
    } else {
        world.entity_mut(root).remove::<Dyed>();
        handle
    };
    for (entity, name) in parts {
        world
            .entity_mut(entity)
            .insert(if selected.contains(&name) {
                Visibility::Inherited
            } else {
                Visibility::Hidden
            });
    }
    for entity in material_entities {
        world
            .entity_mut(entity)
            .insert(MeshMaterial3d(handle.clone()));
    }
    world.entity_mut(root).insert(Applied(appearance));
    Ok(true)
}

fn dye_material(
    world: &mut World,
    root: Entity,
    appearance: Appearance,
    source: &str,
    palette_path: &str,
    base: &Handle<StandardMaterial>,
) -> Result<Option<Handle<StandardMaterial>>, String> {
    let key = (palette_path.to_owned(), appearance.dyes());
    if let Some(dyed) = world.get::<Dyed>(root)
        && dyed.key == key
    {
        return Ok(Some(dyed.material.clone()));
    }
    world.init_resource::<DyeMasks>();
    let mask = if let Some(handle) = world.resource::<DyeMasks>().0.get(source) {
        handle.clone()
    } else {
        let handle = world
            .resource::<AssetServer>()
            .load_builder()
            .with_settings(|settings: &mut bevy::image::ImageLoaderSettings| {
                settings.is_srgb = false;
                settings.asset_usage = bevy::asset::RenderAssetUsages::MAIN_WORLD;
            })
            .load(format!("{source}://dye-mask.png"));
        world
            .resource_mut::<DyeMasks>()
            .0
            .insert(source.to_owned(), handle.clone());
        handle
    };
    if matches!(
        world.resource::<AssetServer>().load_state(mask.id()),
        bevy::asset::LoadState::Failed(_)
    ) {
        return Err("Clothing dye mask failed to load; rebuild the player assets".into());
    }
    let material = world
        .resource::<Assets<StandardMaterial>>()
        .get(base)
        .unwrap()
        .clone();
    let images = world.resource::<Assets<Image>>();
    let (Some(original), Some(mask)) = (
        images.get(material.base_color_texture.as_ref().unwrap()),
        images.get(&mask),
    ) else {
        return Ok(None);
    };
    let mut image = original.clone();
    if image.texture_descriptor.size != mask.texture_descriptor.size {
        return Err("Clothing dye mask dimensions do not match the palette".into());
    }
    let pixels = image
        .data
        .as_mut()
        .ok_or("Clothing palette has no CPU pixels")?;
    let mask = mask
        .data
        .as_ref()
        .ok_or("Clothing mask has no CPU pixels")?;
    if pixels.len()
        != image.texture_descriptor.size.width as usize
            * image.texture_descriptor.size.height as usize
            * 4
        || pixels.len() != mask.len()
    {
        return Err("Clothing dye assets require RGBA8 pixels".into());
    }
    recolour(pixels, mask, appearance.dyes())?;
    image.asset_usage = bevy::asset::RenderAssetUsages::default();
    if let Some(dyed) = world.get::<Dyed>(root) {
        let image_handle = dyed.image.clone();
        let material_handle = dyed.material.clone();
        world
            .resource_mut::<Assets<Image>>()
            .insert(image_handle.id(), image)
            .map_err(|e| e.to_string())?;
        world.get_mut::<Dyed>(root).unwrap().key = key;
        return Ok(Some(material_handle));
    }
    let image = world.resource_mut::<Assets<Image>>().add(image);
    let material = world
        .resource_mut::<Assets<StandardMaterial>>()
        .add(StandardMaterial {
            base_color_texture: Some(image.clone()),
            ..material
        });
    world.entity_mut(root).insert(Dyed {
        key,
        image,
        material: material.clone(),
    });
    Ok(Some(material))
}

fn recolour(
    pixels: &mut [u8],
    mask: &[u8],
    dyes: theia_core::appearance::Dyes,
) -> Result<(), String> {
    for (pixel, region) in pixels
        .as_chunks_mut::<4>()
        .0
        .iter_mut()
        .zip(mask.as_chunks::<4>().0.iter())
    {
        if region[0] == 0 {
            continue;
        }
        let colour = dyes
            .get(usize::from(region[0] - 1))
            .ok_or("Unknown clothing dye channel")?;
        if let Some(colour) = colour {
            pixel[..3].copy_from_slice(colour);
        }
    }
    Ok(())
}

/// Read-only evidence for the opt-in native qualification report.
pub fn qualification(world: &mut World) -> serde_json::Value {
    let roots: Vec<_> = world
        .query::<(Entity, &Applied)>()
        .iter(world)
        .map(|(e, a)| (e, a.0))
        .collect();
    serde_json::json!(roots.into_iter().map(|(root, appearance)| {
        let mut entities = vec![root];
        let mut index = 0;
        while index < entities.len() {
            if let Some(children) = world.get::<Children>(entities[index]) { entities.extend(children.iter()); }
            index += 1;
        }
        let parts: Vec<_> = entities.iter().filter_map(|&e| {
            let name = world.get::<Name>(e)?;
            (name.as_str().starts_with("Chr_") && world.get::<Visibility>(e) != Some(&Visibility::Hidden)).then(|| name.as_str().to_owned())
        }).collect();
        serde_json::json!({"dye_texture":world.get::<Dyed>(root).map(|d|format!("{:?}",d.image.id())),"appearance":appearance,"visible_parts":parts,"position":world.get::<GlobalTransform>(root).map(|t|t.translation().to_array())})
    }).collect::<Vec<_>>())
}

fn part_materials(world: &World, roots: impl Iterator<Item = Entity>) -> Vec<Entity> {
    let mut result = Vec::new();
    for root in roots {
        let mut entities = vec![root];
        let mut index = 0;
        while index < entities.len() {
            let entity = entities[index];
            if let Some(children) = world.get::<Children>(entity) {
                entities.extend(children.iter());
            }
            if world
                .get::<MeshMaterial3d<StandardMaterial>>(entity)
                .is_some()
            {
                result.push(entity);
            }
            index += 1;
        }
    }
    result
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn dyes_change_only_enabled_mask_regions_and_preserve_alpha() {
        let original = [10, 20, 30, 127].repeat(8);
        let mask: Vec<u8> = (0..8).flat_map(|id| [id, 0, 0, 255]).collect();
        let mut pixels = original.clone();
        assert!(recolour(&mut pixels, &mask, [None; 7]).is_ok());
        assert_eq!(pixels, original);
        let dyes = std::array::from_fn(|i| Some([i as u8, 255, 0]));
        recolour(&mut pixels, &mask, dyes).unwrap();
        assert_eq!(&pixels[..4], &original[..4]);
        for channel in 0..7 {
            assert_eq!(
                &pixels[(channel + 1) * 4..(channel + 2) * 4],
                &[channel as u8, 255, 0, 127]
            );
        }
        assert!(recolour(&mut pixels, &[8, 0, 0, 255], dyes).is_err());
    }
    #[test]
    fn body_palette_selection_excludes_equipment_on_the_same_rig() {
        let mut world = World::new();
        let rig = world.spawn_empty().id();
        let body = world.spawn(ChildOf(rig)).id();
        let skin = world
            .spawn((
                ChildOf(body),
                MeshMaterial3d::<StandardMaterial>(Handle::default()),
            ))
            .id();
        let hand = world.spawn(ChildOf(rig)).id();
        let weapon = world
            .spawn((
                ChildOf(hand),
                MeshMaterial3d::<StandardMaterial>(Handle::default()),
            ))
            .id();
        let materials = part_materials(&world, [body].into_iter());
        assert_eq!(materials, vec![skin]);
        assert!(!materials.contains(&weapon));
    }
}
