//! Sidekick player models for the account preview and admitted world actors.
use crate::{
    reference_scene::locomotion,
    sidekick_lab::model::{Catalogue, Look, morph_weight},
};
use bevy::{
    asset::{
        AssetApp,
        io::{AssetSourceBuilder, file::FileAssetReader},
    },
    camera::visibility::{NoFrustumCulling, RenderLayers},
    image::ImageSampler,
    mesh::morph::MorphWeights,
    prelude::*,
    render::render_resource::{Extent3d, TextureDimension, TextureFormat},
    world_serialization::{WorldAsset, WorldAssetRoot, WorldInstance, WorldInstanceSpawner},
};
use std::{
    collections::BTreeMap,
    path::PathBuf,
    time::{Duration, Instant},
};

pub(crate) const SOURCE: &str = "sidekick";
const BASE_CLIPS: [&str; locomotion::FIRST] = [
    "Idle", "Walk", "Run", "Death", "Ready", "Combo A", "Combo B", "Combo C", "Recover", "Jump",
];
const DEATH: usize = 3;
const READY: usize = 4;
const STRIKE: usize = 5;
const JUMP: usize = 9;
// The baked idle jump crouches before takeoff. The capsule has already launched.
const JUMP_TAKEOFF_SECONDS: f32 = 0.63;

fn clip_name(index: usize) -> &'static str {
    match index {
        0..locomotion::FIRST => BASE_CLIPS[index],
        _ => locomotion::base_name(index).unwrap(),
    }
}

#[derive(Default, Clone, Copy)]
pub(crate) struct Motion {
    pub(crate) base: usize,
    pub(crate) airborne: bool,
    pub(crate) sword: bool,
    pub(crate) attack: Option<(u64, f32, bool)>,
}

pub(crate) fn register(app: &mut App, args: &mut Vec<String>) -> Result<bool, String> {
    let directory = if let Some(index) = args.iter().position(|arg| arg == "--sidekick-assets") {
        args.remove(index);
        if index >= args.len() {
            return Err("--sidekick-assets requires a prepared wardrobe directory".into());
        }
        Some(PathBuf::from(args.remove(index)))
    } else {
        std::env::current_exe()
            .ok()
            .and_then(|path| Some(path.parent()?.join("art/sidekick")))
            .into_iter()
            .chain([PathBuf::from("build/sidekick-customiser/art")])
            .find(|path| path.join("catalogue.json").is_file())
    };
    let Some(directory) = directory else {
        return Ok(false);
    };
    let directory = directory
        .canonicalize()
        .map_err(|error| error.to_string())?;
    let cat: Catalogue = serde_json::from_slice(
        &std::fs::read(directory.join("catalogue.json")).map_err(|error| error.to_string())?,
    )
    .map_err(|error| error.to_string())?;
    if cat.base_palette.len() != 4096
        || cat.properties.iter().any(|p| p.u >= 16 || p.v >= 16)
        || theia_core::appearance::sidekick::races()
            .iter()
            .any(|race| {
                !cat.races
                    .iter()
                    .any(|entry| entry.id == race.id && entry.preset == race.preset)
                    || !cat.presets.iter().any(|preset| preset.id == race.preset)
            })
    {
        return Err("Prepare the eight-race Sidekick player catalogue".into());
    }
    app.register_asset_source(
        SOURCE,
        AssetSourceBuilder::new(move || Box::new(FileAssetReader::new(directory.clone()))),
    );
    app.insert_resource(cat).add_systems(
        PostUpdate,
        copy_pose
            .after(bevy::app::AnimationSystems)
            .before(bevy::transform::TransformSystems::Propagate),
    );
    Ok(true)
}

pub(crate) fn material(
    world: &mut World,
    pixels: Vec<u8>,
) -> (Handle<Image>, Handle<StandardMaterial>) {
    let mut image = Image::new(
        Extent3d {
            width: 32,
            height: 32,
            depth_or_array_layers: 1,
        },
        TextureDimension::D2,
        pixels,
        TextureFormat::Rgba8UnormSrgb,
        default(),
    );
    image.sampler = ImageSampler::nearest();
    let image = world.resource_mut::<Assets<Image>>().add(image);
    let material = world
        .resource_mut::<Assets<StandardMaterial>>()
        .add(StandardMaterial {
            base_color_texture: Some(image.clone()),
            perceptual_roughness: 0.75,
            cull_mode: None,
            ..default()
        });
    (image, material)
}

#[derive(Component)]
struct Avatar {
    driver: Handle<Gltf>,
    source: Entity,
    scenes: Vec<(Entity, Handle<WorldAsset>)>,
    started: Instant,
    layer: Option<usize>,
    material: Handle<StandardMaterial>,
    image: Handle<Image>,
    playback: Option<Playback>,
    posed: bool,
}
struct Playback {
    player: Entity,
    clips: [Option<AnimationNodeIndex>; locomotion::POSES],
    durations: [f32; locomotion::POSES],
    combat: Option<CombatGraph>,
    active: (AnimationNodeIndex, Option<AnimationNodeIndex>, Option<u64>),
    current: usize,
    upper: Option<usize>,
    joints: Vec<(Entity, Entity)>,
    bind_arms: [(Entity, Quat); 2],
}

struct CombatGraph {
    legs: [Option<AnimationNodeIndex>; locomotion::POSES],
    carry: [Option<AnimationNodeIndex>; locomotion::POSES],
    carry_grip: AnimationNodeIndex,
    strike: AnimationNodeIndex,
}

impl Playback {
    fn route(&self, motion: Motion) -> (usize, Option<usize>, Option<u64>, f32) {
        let base = if motion.base == DEATH {
            DEATH
        } else if motion.airborne && self.clips[JUMP].is_some() {
            JUMP
        } else if self.clips[motion.base].is_some() {
            motion.base
        } else {
            locomotion::gait_index(motion.base).unwrap_or(0)
        };
        if base == DEATH || !motion.sword || self.combat.is_none() {
            return (base, None, None, 0.);
        }
        if let Some((sequence, elapsed, combo)) = motion.attack {
            if combo {
                let mut elapsed = elapsed;
                for (index, &duration) in self.durations[STRIKE..JUMP].iter().enumerate() {
                    // Consecutive source segments include both boundary poses.
                    if elapsed < duration + 1. / 30. || index == 3 {
                        return (STRIKE + index, None, Some(sequence), elapsed.min(duration));
                    }
                    elapsed -= duration + 1. / 30.;
                }
            }
            return (base, Some(STRIKE), Some(sequence), elapsed);
        }
        if base == 0 {
            (READY, None, None, 0.)
        } else {
            (base, Some(READY), None, 0.)
        }
    }
}

pub(crate) fn spawn(
    world: &mut World,
    look: &Look,
    transform: Transform,
    layer: Option<usize>,
) -> Result<Entity, String> {
    let cat = world
        .get_resource::<Catalogue>()
        .ok_or("Sidekick player assets are unavailable")?;
    cat.validate(look)?;
    let race = cat
        .races
        .iter()
        .find(|race| race.preset == look.preset)
        .ok_or("Unknown Sidekick player race")?;
    let paths: Vec<_> = look
        .parts
        .iter()
        .filter(|(slot, _)| cat.slot_is_visible(look, **slot))
        .map(|(_, id)| cat.part_mesh(look, id).to_owned())
        .collect();
    let driver = if layer.is_some() {
        race.idle.clone()
    } else {
        let folder = race
            .idle
            .rsplit_once('/')
            .ok_or("Invalid Sidekick animation path")?
            .0;
        format!("{folder}/player-motion.glb")
    };
    let pixels = cat.palette(look);
    let (image, material) = material(world, pixels);
    let root = world
        .spawn((transform, Visibility::Hidden, Pickable::IGNORE))
        .id();
    let server = world.resource::<AssetServer>().clone();
    let mut scenes = Vec::with_capacity(paths.len() + 1);
    let mut scene = |path| {
        let handle: Handle<WorldAsset> = server.load(format!("{SOURCE}://{path}#Scene0"));
        let entity = world
            .spawn((WorldAssetRoot(handle.clone()), ChildOf(root)))
            .id();
        scenes.push((entity, handle));
        entity
    };
    let source = scene(driver.as_str());
    for path in &paths {
        scene(path);
    }
    world.entity_mut(root).insert(Avatar {
        driver: server.load(format!("{SOURCE}://{driver}")),
        source,
        scenes,
        started: Instant::now(),
        layer,
        material,
        image,
        playback: None,
        posed: false,
    });
    Ok(root)
}

pub(crate) fn appearance(world: &mut World, root: Entity, look: &Look) {
    let cat = world.resource::<Catalogue>();
    let pixels = cat.palette(look);
    let muscle = cat.muscle_weight(look);
    let image = world.get::<Avatar>(root).unwrap().image.clone();
    if let Some(mut image) = world.resource_mut::<Assets<Image>>().get_mut(&image) {
        image.data = Some(pixels);
    }
    for entity in crate::reference_scene::descendants(world, root) {
        let Some(mesh) = world
            .get::<MorphWeights>(entity)
            .and_then(MorphWeights::first_mesh)
        else {
            continue;
        };
        let Some(names) = world
            .resource::<Assets<Mesh>>()
            .get(mesh)
            .and_then(Mesh::morph_target_names)
        else {
            continue;
        };
        let values: Vec<_> = names
            .iter()
            .map(|name| morph_weight(name, look, muscle))
            .collect();
        world
            .get_mut::<MorphWeights>(entity)
            .unwrap()
            .weights_mut()
            .copy_from_slice(&values);
    }
}

pub(crate) fn poll(
    world: &mut World,
    root: Entity,
    look: &Look,
    motion: Motion,
) -> Result<bool, String> {
    let avatar = world
        .get::<Avatar>(root)
        .ok_or("Sidekick avatar was removed")?;
    if let Some(playback) = &avatar.playback {
        let (base, upper, sequence, seek) = playback.route(motion);
        let (base_node, upper_node) = match upper {
            Some(index) => {
                let graph = playback.combat.as_ref().unwrap();
                if index == READY {
                    (graph.carry[base].unwrap(), Some(graph.carry_grip))
                } else {
                    (graph.legs[base].unwrap(), Some(graph.strike))
                }
            }
            None => (playback.clips[base].or(playback.clips[0]).unwrap(), None),
        };
        let active = (base_node, upper_node, sequence);
        let previous = playback.active;
        if previous != active {
            let player_entity = playback.player;
            let phase = world
                .get::<AnimationPlayer>(player_entity)
                .and_then(|player| player.animation(previous.0))
                .and_then(|playing| {
                    if base == JUMP && playback.current == JUMP {
                        Some(playing.seek_time())
                    } else if locomotion::moving(base) && locomotion::moving(playback.current) {
                        locomotion::phase(
                            playing.seek_time(),
                            playback.durations[playback.current],
                            playback.durations[base],
                        )
                    } else {
                        None
                    }
                });
            let mut player = world.get_mut::<AnimationPlayer>(player_entity).unwrap();
            if previous.0 != base_node || upper_node.is_none() && sequence != previous.2 {
                player.stop(previous.0);
                let animation = player.start(base_node);
                if upper_node.is_none() && sequence.is_some() {
                    animation.set_seek_time(seek);
                } else if base == JUMP {
                    animation.set_seek_time(phase.unwrap_or(JUMP_TAKEOFF_SECONDS));
                } else if base != DEATH {
                    animation.repeat();
                    if let Some(phase) = phase {
                        animation.set_seek_time(phase);
                    }
                }
            }
            if previous.1 != upper_node || sequence != previous.2 {
                if let Some(node) = previous.1 {
                    player.stop(node);
                }
                if let Some(node) = upper_node {
                    let animation = player.start(node);
                    if sequence.is_some() {
                        animation.set_seek_time(seek);
                    } else {
                        animation.repeat();
                    }
                }
            }
            let mut avatar = world.get_mut::<Avatar>(root).unwrap();
            let playback = avatar.playback.as_mut().unwrap();
            playback.active = active;
            playback.current = base;
            playback.upper = upper;
        }
        return Ok(world.get::<Avatar>(root).unwrap().posed);
    }
    let server = world.resource::<AssetServer>();
    if avatar.started.elapsed() > Duration::from_secs(60)
        || avatar
            .scenes
            .iter()
            .any(|(_, handle)| server.load_state(handle.id()).is_failed())
    {
        return Err("Sidekick avatar assets failed to load".into());
    }
    let Some(gltf) = world.resource::<Assets<Gltf>>().get(&avatar.driver) else {
        return Ok(false);
    };
    if !avatar.scenes.iter().all(|(entity, _)| {
        world.get::<WorldInstance>(*entity).is_some_and(|instance| {
            world
                .resource::<WorldInstanceSpawner>()
                .instance_is_ready(**instance)
        })
    }) {
        return Ok(false);
    }
    let handles: [_; locomotion::POSES] =
        std::array::from_fn(|index| gltf.named_animations.get(clip_name(index)).cloned());
    if handles[0].is_none() || avatar.layer.is_none() && handles[..3].iter().any(Option::is_none) {
        return Err("Sidekick rig lacks the required player animations".into());
    }
    let source = crate::reference_scene::descendants(world, avatar.source);
    let player = source
        .iter()
        .copied()
        .find(|&entity| world.get::<AnimationPlayer>(entity).is_some())
        .ok_or("Sidekick rig has no animation player")?;
    let by_name: BTreeMap<String, Entity> = source
        .iter()
        .filter_map(|&entity| Some((world.get::<Name>(entity)?.as_str().into(), entity)))
        .collect();
    let bind_arms = ["upperarm_l", "upperarm_r"].map(|name| {
        by_name
            .get(name)
            .and_then(|&entity| Some((entity, world.get::<Transform>(entity)?.rotation)))
    });
    let [Some(left), Some(right)] = bind_arms else {
        return Err("Sidekick rig has no arm joints".into());
    };
    let layer = avatar.layer;
    let equipment = if layer.is_none() {
        use crate::reference_scene::sidekick::{Binding, HAND, PROP};
        let hand = *by_name.get(HAND).ok_or("Sidekick rig has no right hand")?;
        let prop = *by_name
            .get(PROP)
            .ok_or("Sidekick rig has no weapon socket")?;
        let sword = *by_name
            .get("SidekickDemoSword")
            .ok_or("Prepare the Sidekick combat driver with its sword")?;
        if world.get::<ChildOf>(prop).map(ChildOf::parent) != Some(hand)
            || world.get::<ChildOf>(sword).map(ChildOf::parent) != Some(prop)
        {
            return Err("Sidekick sword is not mounted on the right-hand socket".into());
        }
        Some(Binding { hand, prop, sword })
    } else {
        None
    };
    let material = avatar.material.clone();
    let mut joints = Vec::new();
    for (part, _) in &avatar.scenes {
        if *part == avatar.source {
            continue;
        }
        for entity in crate::reference_scene::descendants(world, *part) {
            if let Some(driver) = world
                .get::<Name>(entity)
                .and_then(|name| by_name.get(name.as_str()))
            {
                joints.push((*driver, entity));
            }
        }
    }
    let entities = crate::reference_scene::descendants(world, root);
    for entity in entities {
        if equipment
            .as_ref()
            .is_some_and(|binding| binding.sword == entity)
        {
            continue;
        }
        if world.get::<Mesh3d>(entity).is_some() {
            let mut entity = world.entity_mut(entity);
            entity.insert((
                MeshMaterial3d(material.clone()),
                NoFrustumCulling,
                Pickable::IGNORE,
            ));
            if let Some(layer) = layer {
                entity.insert(RenderLayers::layer(layer));
            }
        }
    }
    let mut graph = AnimationGraph::new();
    let assets = world.resource::<Assets<AnimationClip>>();
    let durations = handles.each_ref().map(|handle| {
        handle
            .as_ref()
            .and_then(|handle| assets.get(handle))
            .map_or(0., AnimationClip::duration)
    });
    let combat = if let Some(binding) = equipment {
        use bevy::animation::AnimationTargetId;
        if handles[READY..JUMP].iter().any(Option::is_none) {
            return Err("Prepare the Sidekick player sword animation clips".into());
        }
        let spine = *by_name
            .get("spine_01")
            .ok_or("Sidekick rig has no sword animation spine")?;
        let upper: std::collections::HashSet<_> = crate::reference_scene::descendants(world, spine)
            .into_iter()
            .collect();
        let sword_arm: std::collections::HashSet<_> =
            crate::reference_scene::descendants(world, right.0)
                .into_iter()
                .collect();
        let grip: std::collections::HashSet<_> =
            crate::reference_scene::descendants(world, binding.hand)
                .into_iter()
                .collect();
        const OUTSIDE_SWORD_ARM: u32 = 2;
        const GRIP: u32 = 3;
        for entity in source
            .iter()
            .copied()
            .filter(|&entity| entity != binding.sword)
        {
            if let Some(target) = world.get::<AnimationTargetId>(entity) {
                graph.add_target_to_mask_group(*target, u32::from(upper.contains(&entity)));
                if !sword_arm.contains(&entity) {
                    graph.add_target_to_mask_group(*target, OUTSIDE_SWORD_ARM);
                }
                if grip.contains(&entity) {
                    graph.add_target_to_mask_group(*target, GRIP);
                }
            }
        }
        let legs = std::array::from_fn(|i| {
            if i == 0 || i == JUMP || locomotion::moving(i) {
                handles[i]
                    .clone()
                    .map(|clip| graph.add_clip_with_mask(clip, 1 << 1, 1., graph.root))
            } else {
                None
            }
        });
        // Keep the locomotion through the torso and free arm. Blend the sword arm
        // toward Ready and take the hand and socket entirely from its grip.
        let carry = std::array::from_fn(|i| {
            if i == JUMP || locomotion::moving(i) {
                handles[i]
                    .clone()
                    .map(|clip| graph.add_clip_with_mask(clip, 1 << GRIP, 1., graph.root))
            } else {
                None
            }
        });
        let carry_grip = graph.add_clip_with_mask(
            handles[READY].clone().unwrap(),
            1 << OUTSIDE_SWORD_ARM,
            2.,
            graph.root,
        );
        let strike = graph.add_clip_with_mask(handles[STRIKE].clone().unwrap(), 1, 1., graph.root);
        world.entity_mut(binding.sword).insert(Visibility::Hidden);
        world.entity_mut(root).insert(binding);
        Some(CombatGraph {
            legs,
            carry,
            carry_grip,
            strike,
        })
    } else {
        None
    };
    let clips = handles.map(|handle| handle.map(|handle| graph.add_clip(handle, 1., graph.root)));
    let initial = clips[0].unwrap();
    let graph = world.resource_mut::<Assets<AnimationGraph>>().add(graph);
    world.entity_mut(player).insert(AnimationGraphHandle(graph));
    world
        .get_mut::<AnimationPlayer>(player)
        .unwrap()
        .start(initial)
        .repeat();
    world.get_mut::<Avatar>(root).unwrap().playback = Some(Playback {
        player,
        clips,
        durations,
        combat,
        active: (initial, None, None),
        current: 0,
        upper: None,
        joints,
        bind_arms: [left, right],
    });
    appearance(world, root, look);
    Ok(false)
}

fn copy_pose(mut avatars: Query<&mut Avatar>, mut transforms: Query<&mut Transform>) {
    for mut avatar in &mut avatars {
        let Some(playback) = &avatar.playback else {
            continue;
        };
        if !avatar.posed
            && !playback.bind_arms.iter().all(|&(entity, bind)| {
                transforms
                    .get(entity)
                    .is_ok_and(|t| t.rotation.angle_between(bind) > 0.01)
            })
        {
            continue;
        }
        for &(source, dest) in &playback.joints {
            let Ok([source, mut dest]) = transforms.get_many_mut([source, dest]) else {
                continue;
            };
            dest.set_if_neq(*source);
        }
        avatar.posed = true;
    }
}

#[derive(Component)]
struct WorldAvatar {
    root: Entity,
    look: Look,
    appearance: theia_core::appearance::sidekick::Look,
    ready: bool,
}

pub(crate) fn present(
    world: &mut World,
    old: Entity,
    owner: Entity,
    appearance: theia_core::appearance::sidekick::Look,
    motion: Motion,
) -> Result<(), String> {
    let (root, was_ready) = if let Some(avatar) = world.get::<WorldAvatar>(old) {
        (avatar.root, avatar.ready)
    } else {
        let look = crate::sidekick_customiser::decode(
            world
                .get_resource::<Catalogue>()
                .ok_or("Sidekick player assets are unavailable")?,
            appearance,
        )?;
        let transform = Transform::from_xyz(0., -theia_network::world::PAWN_Y, 0.)
            .with_rotation(Quat::from_rotation_y(std::f32::consts::PI));
        let root = spawn(world, &look, transform, None)?;
        world.entity_mut(root).insert(ChildOf(owner));
        world.entity_mut(old).insert((
            Visibility::Hidden,
            WorldAvatar {
                root,
                look,
                appearance,
                ready: false,
            },
        ));
        (root, false)
    };
    let look = world.get::<WorldAvatar>(old).unwrap().look.clone();
    if poll(world, root, &look, motion)? && !was_ready {
        world.entity_mut(root).insert(Visibility::Inherited);
        world.get_mut::<WorldAvatar>(old).unwrap().ready = true;
    }
    Ok(())
}

pub(crate) fn off_hand(world: &World, root: Entity) -> Option<Entity> {
    let source = world.get::<Avatar>(root)?.source;
    crate::reference_scene::descendants(world, source)
        .into_iter()
        .find(|&id| {
            world
                .get::<Name>(id)
                .is_some_and(|name| name.as_str() == "hand_l")
        })
}

pub(crate) fn world_ready(world: &World, legacy: Entity) -> bool {
    world
        .get::<WorldAvatar>(legacy)
        .is_none_or(|avatar| avatar.ready)
}

pub(crate) fn visible_root(world: &World, legacy: Entity) -> Option<Entity> {
    world
        .get::<WorldAvatar>(legacy)
        .filter(|avatar| avatar.ready)
        .map(|avatar| avatar.root)
}

pub(crate) fn current_clip(world: &World, legacy: Entity) -> Option<usize> {
    let avatar = world.get::<WorldAvatar>(legacy)?;
    Some(world.get::<Avatar>(avatar.root)?.playback.as_ref()?.current)
}

pub(crate) fn equipment_root(world: &World, legacy: Entity) -> Option<Entity> {
    match world.get::<WorldAvatar>(legacy) {
        Some(avatar) => avatar.ready.then_some(avatar.root),
        None => Some(legacy),
    }
}

pub(crate) fn qualification(world: &mut World) -> serde_json::Value {
    use theia_core::appearance::Appearance;
    let views: Vec<_> = world
        .query::<(&crate::reference_scene::Visual, &WorldAvatar)>()
        .iter(world)
        .map(|(legacy, avatar)| {
            let playback = world
                .get::<Avatar>(avatar.root)
                .and_then(|avatar| avatar.playback.as_ref());
            let binding = world.get::<crate::reference_scene::sidekick::Binding>(avatar.root);
            let sword = binding.and_then(|binding| world.get::<Visibility>(binding.sword))
                == Some(&Visibility::Inherited);
            let motion = playback.map(|state| clip_name(state.current));
            let upper = playback.and_then(|state| state.upper).map(clip_name);
            let sword_run_carry = playback.is_some_and(|state| {
                state.combat.as_ref().is_some_and(|graph| {
                    locomotion::gait_index(state.current) == Some(2)
                        && graph.carry[state.current] == Some(state.active.0)
                })
            });
            serde_json::json!({
                "local": world.get::<crate::movement::LocalPawn>(legacy.owner).is_some(),
                "appearance": Appearance::from_sidekick(avatar.appearance),
                "ready": avatar.ready,
                "motion": motion,
                "upper_motion": upper,
                "sword_run_carry": sword_run_carry,
                "attack_sequence": playback.and_then(|state| state.active.2),
                "sword_equipped": sword,
            })
        })
        .collect();
    serde_json::json!(views)
}
