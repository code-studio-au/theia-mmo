//! Browse the owned character and weapon clips without changing the game.
use super::*;
use bevy::animation::{graph::AnimationNodeIndex, transition::AnimationTransitions};

const BOW_DOWN: &str = "A_MOD_BOW_Stand_Idle_BowDown_Neut";
const ASSET_WEAPONS: [(&str, &str); 3] = [
    ("Bow", "polygon-bow.glb"),
    ("Native American bow", "polygon-native-bow.glb"),
    ("Crossbow", "polygon-crossbow.glb"),
];

#[derive(Clone, Copy, Debug)]
pub enum Group {
    Clips,
    Sword,
    Bow,
    Longbow,
    Recurve,
    Compound,
    AssetPack,
}
impl Group {
    fn prop(self) -> Option<(&'static str, &'static str)> {
        match self {
            Self::Longbow => Some(("longbow.glb", "Lng")),
            Self::Recurve => Some(("recurve-bow.glb", "Rcv")),
            Self::Compound => Some(("compound-bow.glb", "Cmp")),
            _ => None,
        }
    }
}
#[derive(Clone, Copy, Debug)]
pub enum Input {
    Group(Group),
    Advance(i32),
}

#[derive(Resource, Default)]
pub struct Browser {
    pub request: Option<Input>,
    group: Option<Group>,
    selection: usize,
    props: BTreeMap<&'static str, Handle<Gltf>>,
    weapon: Option<Weapon>,
    pub label: String,
}
struct Weapon {
    root: Entity,
    model: &'static str,
    clip: Option<String>,
    player: Option<WeaponPlayer>,
}
struct WeaponPlayer {
    entity: Entity,
    nodes: BTreeMap<String, AnimationNodeIndex>,
    active: Option<AnimationNodeIndex>,
}
impl Browser {
    pub(super) fn active_weapon_clip(&self) -> Option<&str> {
        let player = self.weapon.as_ref()?.player.as_ref()?;
        let active = player.active?;
        player
            .nodes
            .iter()
            .find_map(|(name, &node)| (node == active).then_some(name.as_str()))
    }
}

#[derive(bevy::ecs::system::SystemParam)]
pub struct Assets<'w> {
    server: Res<'w, AssetServer>,
    models: Res<'w, bevy::prelude::Assets<Gltf>>,
    graphs: ResMut<'w, bevy::prelude::Assets<AnimationGraph>>,
}
#[derive(bevy::ecs::system::SystemParam)]
pub struct Scene<'w, 's> {
    children: Query<'w, 's, &'static Children>,
    names: Query<'w, 's, &'static Name>,
    players: Query<
        'w,
        's,
        (
            &'static mut AnimationPlayer,
            Option<&'static mut AnimationTransitions>,
        ),
    >,
}

pub fn update(
    mut commands: Commands,
    stage: Res<Stage>,
    lab: Res<Lab>,
    mut combat: ResMut<combat::Combat>,
    mut browser: ResMut<Browser>,
    mut assets: Assets,
    mut scene: Scene,
) {
    if lab.original.is_none() || !stage.requested_combat {
        if let Some(weapon) = browser.weapon.take() {
            commands.entity(weapon.root).try_despawn();
        }
        return;
    }
    let (Some(actor), Some(player)) = (stage.active, combat.entity) else {
        return;
    };
    if let Some(input) = browser.request {
        let group = match input {
            Input::Group(group) => group,
            Input::Advance(_) => browser.group.unwrap_or(Group::Sword),
        };
        let names = match group {
            Group::Clips => combat.named_nodes.keys().cloned().collect(),
            Group::Sword | Group::Bow => {
                let prefix = if matches!(group, Group::Sword) {
                    "A_MOD_SWD_"
                } else {
                    "A_MOD_BOW_"
                };
                combat
                    .named_nodes
                    .keys()
                    .filter(|n| n.starts_with(prefix) && !n.contains("_ReturnToIdle_"))
                    .cloned()
                    .collect()
            }
            Group::AssetPack => ASSET_WEAPONS
                .iter()
                .map(|(name, _)| (*name).to_owned())
                .collect(),
            _ => {
                let (path, _) = group.prop().unwrap();
                let handle = browser
                    .props
                    .entry(path)
                    .or_insert_with(|| assets.server.load(path));
                if let Some(model) = assets.models.get(handle.id()) {
                    let mut names: Vec<_> = model
                        .named_animations
                        .keys()
                        .map(ToString::to_string)
                        .collect();
                    names.sort();
                    names
                } else {
                    if matches!(
                        assets.server.load_state(handle.id()),
                        bevy::asset::LoadState::Failed(_)
                    ) {
                        browser.label = format!("Could not load {path}");
                        browser.request = None;
                    }
                    return;
                }
            }
        };
        browser.request = None;
        if names.is_empty() {
            browser.label = "Prepare the expanded combat library to browse these clips".into();
            return;
        }
        let index = match input {
            Input::Group(_) => 0,
            Input::Advance(delta) => {
                (browser.selection as i32 + delta).rem_euclid(names.len() as i32) as usize
            }
        };
        let name = &names[index];
        let (body, weapon) = match group {
            Group::Clips | Group::Sword | Group::Bow => (
                name.clone(),
                name.starts_with("A_MOD_BOW_")
                    .then_some(("polygon-bow.glb", None)),
            ),
            Group::AssetPack => (
                BOW_DOWN.into(),
                Some((ASSET_WEAPONS[index].1, Some("Draw and release".into()))),
            ),
            _ => {
                let (path, prefix) = group.prop().unwrap();
                (
                    name.replacen(&format!("A_MOD_BOW_{prefix}_"), "A_MOD_BOW_", 1),
                    Some((path, Some(name.clone()))),
                )
            }
        };
        let node = combat
            .named_nodes
            .get(&body)
            .or_else(|| combat.named_nodes.get(BOW_DOWN))
            .copied();
        let Ok((mut animation, Some(mut transitions))) = scene.players.get_mut(player) else {
            return;
        };
        let following = if matches!(group, Group::AssetPack) {
            Default::default()
        } else {
            recovery::following(&body, |name| combat.named_nodes.contains_key(name))
                .into_iter()
                .map(|clip| combat::PreviewClip {
                    node: combat.named_nodes[&clip.name],
                    name: group.prop().map_or_else(
                        || clip.name.clone(),
                        |(_, prefix)| {
                            clip.name
                                .replacen("A_MOD_BOW_", &format!("A_MOD_BOW_{prefix}_"), 1)
                        },
                    ),
                    looping: clip.looping,
                    keep_position: clip.keep_position,
                })
                .collect()
        };
        combat.preview(
            &mut animation,
            &mut transitions,
            node,
            name.clone(),
            following,
        );
        browser.group = Some(group);
        browser.selection = index;
        browser.label = format!("{}/{}  {}", index + 1, names.len(), name);
        if let Some(old) = browser.weapon.take() {
            commands.entity(old.root).try_despawn();
        }
        if let Some((model, clip)) = weapon {
            browser
                .props
                .entry(model)
                .or_insert_with(|| assets.server.load(model));
            let socket = (!matches!(group, Group::AssetPack))
                .then(|| {
                    scene.children.iter_descendants(actor).find(|&e| {
                        scene
                            .names
                            .get(e)
                            .is_ok_and(|name| name.as_str() == "prop_l")
                    })
                })
                .flatten();
            let (parent, transform) = socket
                .map_or((actor, Transform::from_xyz(-1.25, 1.05, 0.)), |socket| {
                    (socket, Transform::from_scale(Vec3::splat(100.)))
                });
            let root = commands
                .spawn((
                    WorldAssetRoot(assets.server.load(format!("{model}#Scene0"))),
                    transform,
                    ChildOf(parent),
                    Name::new("SidekickPreviewWeapon"),
                ))
                .id();
            browser.weapon = Some(Weapon {
                root,
                model,
                clip,
                player: None,
            });
        }
        return;
    }
    let Some(stage_name) = combat.preview_name() else {
        if let Some(old) = browser.weapon.take() {
            commands.entity(old.root).try_despawn();
        }
        return;
    };
    let browser = &mut *browser;
    let Some(weapon) = browser.weapon.as_mut() else {
        return;
    };
    let Some(initial) = weapon.clip.as_deref() else {
        return;
    };
    let root = weapon.root;
    let standalone = matches!(browser.group, Some(Group::AssetPack));
    if weapon.player.is_none() {
        let model = weapon.model;
        let Some(model) = assets.models.get(&browser.props[model]) else {
            return;
        };
        let Some(entity) = scene
            .children
            .iter_descendants(root)
            .find(|&e| scene.players.contains(e))
        else {
            return;
        };
        let mut graph = AnimationGraph::new();
        let nodes = model
            .named_animations
            .iter()
            .map(|(name, handle)| {
                (
                    name.to_string(),
                    graph.add_clip(handle.clone(), 1., graph.root),
                )
            })
            .collect();
        commands
            .entity(entity)
            .insert(AnimationGraphHandle(assets.graphs.add(graph)));
        weapon.player = Some(WeaponPlayer {
            entity,
            nodes,
            active: None,
        });
    }
    let player = weapon.player.as_mut().unwrap();
    let name = if standalone { initial } else { stage_name };
    let Some(&node) = player.nodes.get(name) else {
        return;
    };
    let Ok((mut animation, _)) = scene.players.get_mut(player.entity) else {
        return;
    };
    let active = if player.active == Some(node) {
        animation.animation_mut(node).unwrap()
    } else {
        player.active = Some(node);
        animation.stop_all().start(node)
    };
    if !standalone {
        active.pause().set_seek_time(combat.time);
    }
}
