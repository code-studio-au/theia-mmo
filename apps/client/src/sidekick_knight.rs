//! Development fixture for the owned Fantasy Knights preset.
use super::{Visual, descendants, locomotion};
use bevy::{camera::visibility::NoFrustumCulling, mesh::skinning::SkinnedMesh, prelude::*};
use std::path::Path;

pub(crate) const HAND: &str = "hand_r";
pub(crate) const PROP: &str = "prop_r";
pub(super) const DIGITS: [&str; 15] = [
    "thumb_01_r",
    "thumb_02_r",
    "thumb_03_r",
    "index_01_r",
    "index_02_r",
    "index_03_r",
    "middle_01_r",
    "middle_02_r",
    "middle_03_r",
    "ring_01_r",
    "ring_02_r",
    "ring_03_r",
    "pinky_01_r",
    "pinky_02_r",
    "pinky_03_r",
];
const PARTS: usize = 34;
pub(crate) const JOINTS: usize = 91;

pub(super) fn validate_package(directory: &Path) -> Result<(), Box<dyn std::error::Error>> {
    let value: serde_json::Value =
        serde_json::from_slice(&std::fs::read(directory.join("sidekick-knight.json"))?)?;
    if value["schema"] != 1
        || value["parts"] != PARTS
        || value["joints"] != JOINTS
        || value["preset"] != "SIDEKICK_Fantasy_Knights/FantasyKnights_01"
        || directory.join("modular-hero.json").exists()
    {
        return Err(
            "Use the dedicated --game-output directory from prepare_sidekick_combat.py".into(),
        );
    }
    Ok(())
}

#[derive(Component)]
pub(crate) struct Binding {
    pub(crate) hand: Entity,
    pub(crate) prop: Entity,
    pub(crate) sword: Entity,
}
pub(super) fn prepare(world: &mut World, root: Entity) -> Result<(), String> {
    let nodes = descendants(world, root);
    let find = |name| {
        let mut matches = nodes
            .iter()
            .copied()
            .filter(|e| world.get::<Name>(*e).is_some_and(|n| n.as_str() == name));
        let result = matches.next().filter(|_| matches.next().is_none());
        result.ok_or_else(|| format!("Sidekick Knight requires one {name}"))
    };
    let hand = find(HAND)?;
    let prop = find(PROP)?;
    let sword = find("SidekickDemoSword")?;
    if world.get::<ChildOf>(prop).map(ChildOf::parent) != Some(hand)
        || world.get::<ChildOf>(sword).map(ChildOf::parent) != Some(prop)
        || world
            .get::<Transform>(sword)
            .is_none_or(|t| t.translation.length() > 0.01)
    {
        return Err(
            "Sidekick Knight sword mount differs from the prepared right-hand socket".into(),
        );
    }
    let meshes: Vec<_> = nodes
        .iter()
        .copied()
        .filter(|e| world.get::<SkinnedMesh>(*e).is_some())
        .collect();
    if meshes.len() != PARTS
        || meshes.iter().any(|e| {
            let skin = world.get::<SkinnedMesh>(*e).unwrap();
            skin.joints.len() != JOINTS
                || !skin.joints.contains(&prop)
                || !skin.joints.contains(&hand)
        })
    {
        return Err("Sidekick Knight parts must share the prepared 91-joint rig".into());
    }
    for mesh in meshes {
        world.entity_mut(mesh).insert(NoFrustumCulling);
    }
    world.entity_mut(sword).insert(Visibility::Hidden);
    world.entity_mut(root).insert(Binding { hand, prop, sword });
    Ok(())
}

pub(crate) fn qualification(world: &mut World) -> Option<serde_json::Value> {
    let (root, visual, bind) = world
        .query::<(Entity, &Visual, &Binding)>()
        .iter(world)
        .find(|(_, visual, _)| {
            world
                .get::<crate::movement::LocalPawn>(visual.owner)
                .is_some()
        })?;
    let pose = visual.clip?;
    let name = locomotion::base_name(pose).unwrap_or(match pose {
        4 => "Death",
        5 => "SwordIdle",
        _ => "Unknown",
    });
    let position = |entity| {
        world
            .get::<GlobalTransform>(entity)
            .map(GlobalTransform::translation)
    };
    let mount_error = position(bind.sword)
        .zip(position(bind.prop))
        .map(|(a, b)| a.distance(b));
    let wrist_distance = position(bind.prop)
        .zip(position(bind.hand))
        .map(|(a, b)| a.distance(b));
    let parts = descendants(world, root)
        .iter()
        .filter(|e| world.get::<SkinnedMesh>(**e).is_some())
        .count();
    Some(serde_json::json!({
        "preset":"FantasyKnights_01","base_clip":name,"attack_sequence":visual.attack_sequence,
        "parts":parts,"sword_equipped":world.get::<Visibility>(bind.sword)==Some(&Visibility::Inherited),
        "mount_error_metres":mount_error,"wrist_to_socket_metres":wrist_distance,
    }))
}
