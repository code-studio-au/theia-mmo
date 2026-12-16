use super::*;
use bevy::{
    animation::{graph::AnimationNodeIndex, transition::AnimationTransitions},
    ecs::system::SystemParam,
};
use std::{collections::VecDeque, time::Duration};

pub const MODEL: &str = "fantasy-knight-combat.glb";
pub const PRESET: &str = "SIDEKICK_Fantasy_Knights/FantasyKnights_01";

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Clip {
    Idle,
    Walk,
    Run,
    Ready,
    Enter,
    A,
    B,
    C,
    Recover,
    Exit,
}
const CLIPS: [(Clip, &str); 10] = [
    (Clip::Idle, "Idle"),
    (Clip::Walk, "Walk"),
    (Clip::Run, "Run"),
    (Clip::Ready, "Ready"),
    (Clip::Enter, "Enter"),
    (Clip::A, "Combo A"),
    (Clip::B, "Combo B"),
    (Clip::C, "Combo C"),
    (Clip::Recover, "Recover"),
    (Clip::Exit, "Exit"),
];
impl Clip {
    fn label(self) -> &'static str {
        CLIPS[self as usize].1
    }
    fn movement(self) -> bool {
        matches!(self, Self::Idle | Self::Walk | Self::Run)
    }
    fn looping(self) -> bool {
        self.movement() || self == Self::Ready
    }
}

#[derive(Clone, Copy, Debug)]
pub enum Input {
    Move(Clip),
    Combo,
    Pause,
    Step,
}
pub(super) struct PreviewClip {
    pub name: String,
    pub node: AnimationNodeIndex,
    pub looping: bool,
    pub keep_position: bool,
}
struct Preview {
    active: PreviewClip,
    following: VecDeque<PreviewClip>,
    position: Option<Vec3>,
}
#[derive(Resource, Default)]
pub struct Combat {
    pub request: Option<Input>,
    model: Handle<Gltf>,
    graph: Option<(Handle<AnimationGraph>, Vec<AnimationNodeIndex>)>,
    pub(super) entity: Option<Entity>,
    pub(super) named_nodes: BTreeMap<String, AnimationNodeIndex>,
    preview: Option<Preview>,
    pub(super) motion_root: Option<Entity>,
    pub sword: Option<Entity>,
    pub wrist: Option<Entity>,
    pub socket: Option<Entity>,
    current: Option<Clip>,
    after_exit: Option<Clip>,
    pub paused: bool,
    pub time: f32,
    pub completed: u32,
    pub visited: VecDeque<&'static str>,
}
impl Combat {
    pub fn label(&self) -> &str {
        self.preview_name()
            .unwrap_or_else(|| self.current.map_or("Preparing animation...", Clip::label))
    }

    pub(super) fn preview_name(&self) -> Option<&str> {
        self.preview
            .as_ref()
            .map(|preview| preview.active.name.as_str())
    }

    pub(super) fn preview(
        &mut self,
        player: &mut AnimationPlayer,
        transitions: &mut AnimationTransitions,
        node: Option<AnimationNodeIndex>,
        name: String,
        following: VecDeque<PreviewClip>,
    ) {
        let node = node.unwrap_or(self.graph.as_ref().unwrap().1[Clip::Idle as usize]);
        self.preview = Some(Preview {
            active: PreviewClip {
                name,
                node,
                looping: false,
                keep_position: false,
            },
            following,
            position: None,
        });
        self.paused = false;
        self.time = 0.;
        player.stop_all();
        *transitions = AnimationTransitions::new();
        transitions.play(player, node, Duration::ZERO);
    }

    fn advance_preview(
        &mut self,
        player: &mut AnimationPlayer,
        transitions: &mut AnimationTransitions,
        step: Option<f32>,
    ) {
        let Some(preview) = self.preview.as_mut() else {
            return;
        };
        let Some(next) = preview.following.pop_front() else {
            return;
        };
        let fade = if step.is_some() {
            Duration::ZERO
        } else {
            Duration::from_millis(100)
        };
        let active = transitions.play(player, next.node, fade);
        if next.looping {
            active.repeat();
        }
        if let Some(time) = step {
            active.set_seek_time(time).pause();
        }
        preview.active = next;
    }

    fn play(
        &mut self,
        player: &mut AnimationPlayer,
        transitions: &mut AnimationTransitions,
        clip: Clip,
        blend: bool,
    ) {
        let node = self.graph.as_ref().unwrap().1[clip as usize];
        let fade = if blend {
            Duration::from_millis(120)
        } else {
            Duration::ZERO
        };
        let active = transitions.play(player, node, fade);
        self.preview = None;
        if clip.looping() {
            active.repeat();
        }
        if self.paused {
            active.pause();
        }
        self.current = Some(clip);
        if self.visited.len() == 32 {
            self.visited.pop_front();
        }
        self.visited.push_back(clip.label());
    }
}

#[derive(SystemParam)]
pub struct AnimationAssets<'w> {
    server: Res<'w, AssetServer>,
    models: Res<'w, Assets<Gltf>>,
    graphs: ResMut<'w, Assets<AnimationGraph>>,
    clips: Res<'w, Assets<AnimationClip>>,
}

#[derive(SystemParam)]
pub struct SceneTree<'w, 's> {
    names: Query<'w, 's, &'static Name>,
    children: Query<'w, 's, &'static Children>,
    sources: Query<'w, 's, (), With<ModularAnimationSource>>,
}

pub fn update(
    mut commands: Commands,
    lab: Res<Lab>,
    stage: Res<Stage>,
    mut combat: ResMut<Combat>,
    mut assets: AnimationAssets,
    mut players: Query<(
        Entity,
        &mut AnimationPlayer,
        Option<&mut AnimationTransitions>,
    )>,
    tree: SceneTree,
) {
    if lab.original.is_none() {
        if combat.entity.is_some() || combat.request.is_some() {
            let graph = combat.graph.take();
            let model = combat.model.clone();
            let named_nodes = std::mem::take(&mut combat.named_nodes);
            *combat = Combat {
                graph,
                model,
                named_nodes,
                ..default()
            };
        }
        return;
    }
    if !stage.ready || !stage.requested_combat {
        return;
    }
    let Some(root) = stage.active else {
        return;
    };
    if combat
        .entity
        .is_some_and(|entity| !players.contains(entity))
    {
        combat.entity = None;
    }
    if combat.graph.is_none() {
        if combat.model == Handle::default() {
            combat.model = assets.server.load(MODEL);
        }
        let Some(model) = assets.models.get(&combat.model) else {
            return;
        };
        let Some(handles): Option<Vec<_>> = CLIPS
            .iter()
            .map(|(_, name)| model.named_animations.get(*name).cloned())
            .collect()
        else {
            error!("Sidekick combat model is missing an animation");
            return;
        };
        if handles.iter().any(|h| assets.clips.get(h).is_none()) {
            return;
        }
        let (mut graph, nodes) = AnimationGraph::from_clips(handles);
        combat.named_nodes = model
            .named_animations
            .iter()
            .map(|(name, handle)| {
                (
                    name.to_string(),
                    graph.add_clip(handle.clone(), 1., graph.root),
                )
            })
            .collect();
        combat.graph = Some((assets.graphs.add(graph), nodes));
    }
    if combat.entity.is_none() {
        let root = tree
            .children
            .get(root)
            .ok()
            .and_then(|children| children.iter().find(|&child| tree.sources.contains(child)))
            .unwrap_or(root);
        let Some(entity) = tree
            .children
            .iter_descendants(root)
            .find(|e| players.contains(*e))
        else {
            return;
        };
        let find = |name: &str| {
            tree.children
                .iter_descendants(root)
                .find(|e| tree.names.get(*e).is_ok_and(|n| n.as_str() == name))
        };
        let (Some(sword), Some(wrist), Some(socket)) =
            (find("SidekickDemoSword"), find("hand_r"), find("prop_r"))
        else {
            return;
        };
        combat.sword = Some(sword);
        combat.wrist = Some(wrist);
        combat.socket = Some(socket);
        combat.motion_root = find("root");
        let (_, mut player, _) = players.get_mut(entity).unwrap();
        let mut transitions = AnimationTransitions::new();
        combat.play(&mut player, &mut transitions, Clip::Idle, false);
        combat.entity = Some(entity);
        commands.entity(entity).insert((
            AnimationGraphHandle(combat.graph.as_ref().unwrap().0.clone()),
            transitions,
        ));
        if let Some(sword) = combat.sword {
            commands.entity(sword).insert(Visibility::Hidden);
        }
        return;
    }
    let Ok((_, mut player, Some(mut transitions))) = players.get_mut(combat.entity.unwrap()) else {
        return;
    };
    let current = combat.current.unwrap();
    let previewing = combat.preview.is_some();
    let node = combat.preview.as_ref().map_or(
        combat.graph.as_ref().unwrap().1[current as usize],
        |preview| preview.active.node,
    );
    let Some(active) = player.animation_mut(node) else {
        return;
    };
    let finished = active.is_finished();
    let mut next = None;
    let mut blend = false;
    match combat.request.take() {
        Some(Input::Pause) => {
            combat.paused = !combat.paused;
            if combat.paused {
                player.pause_all();
            } else {
                player.resume_all();
            }
        }
        Some(Input::Step) => {
            combat.paused = true;
            let graph = combat.graph.as_ref().unwrap();
            let clip = assets
                .graphs
                .get(&graph.0)
                .and_then(|g| g.get(node))
                .and_then(|n| match &n.node_type {
                    bevy::animation::graph::AnimationNodeType::Clip(h) => assets.clips.get(h),
                    _ => None,
                });
            if let Some(clip) = clip {
                let target = active.seek_time() + 1. / 30.;
                let looping = combat
                    .preview
                    .as_ref()
                    .map_or(current.looping(), |p| p.active.looping);
                active.set_seek_time(if looping {
                    target % clip.duration()
                } else {
                    target.min(clip.duration())
                });
                if target >= clip.duration() {
                    combat.advance_preview(
                        &mut player,
                        &mut transitions,
                        Some(target - clip.duration()),
                    );
                }
            }
            player.pause_all();
        }
        Some(Input::Move(target)) => {
            combat.paused = false;
            player.resume_all();
            if previewing {
                next = Some(target);
            } else if current.movement() {
                if current != target {
                    next = Some(target);
                    blend = true;
                }
            } else {
                combat.after_exit = Some(target);
                if current == Clip::Ready {
                    next = Some(Clip::Exit);
                }
            }
        }
        Some(Input::Combo) if previewing || current.movement() || current == Clip::Ready => {
            combat.paused = false;
            player.resume_all();
            combat.after_exit = None;
            blend = current.movement();
            next = Some(if blend || previewing {
                Clip::Enter
            } else {
                Clip::A
            });
        }
        _ => {}
    }
    if previewing && next.is_none() && finished && !combat.paused {
        combat.advance_preview(&mut player, &mut transitions, None);
    }
    if !previewing && next.is_none() && finished && !combat.paused {
        next = match current {
            Clip::Enter => Some(Clip::A),
            Clip::A => Some(Clip::B),
            Clip::B => Some(Clip::C),
            Clip::C => Some(Clip::Recover),
            Clip::Recover => {
                combat.completed += 1;
                Some(if combat.after_exit.is_some() {
                    Clip::Exit
                } else {
                    Clip::Ready
                })
            }
            Clip::Exit => combat.after_exit.take(),
            _ => None,
        };
    }
    if let Some(next) = next {
        combat.play(&mut player, &mut transitions, next, blend);
    }
    let node = combat.preview.as_ref().map_or(
        combat.graph.as_ref().unwrap().1[combat.current.unwrap() as usize],
        |preview| preview.active.node,
    );
    combat.time = player.animation(node).map_or(0., |a| a.seek_time());
}

pub fn copy_modular_pose(
    stage: Res<Stage>,
    config: Res<Config>,
    tree: SceneTree,
    mut transforms: Query<&mut Transform>,
) {
    if !stage.ready {
        return;
    }
    let Some(children) = stage.active.and_then(|root| tree.children.get(root).ok()) else {
        return;
    };
    let Some(source) = children.iter().find(|&child| tree.sources.contains(child)) else {
        return;
    };
    let pose: BTreeMap<_, _> = tree
        .children
        .iter_descendants(source)
        .filter_map(|entity| {
            let name = tree.names.get(entity).ok()?.as_str();
            // Waist pieces keep their authored joint orientations under the hip mounts.
            if config.customiser
                && ["ahpf_dyn_", "ahpl_dyn_", "ahpr_dyn_"]
                    .iter()
                    .any(|prefix| name.starts_with(prefix))
            {
                return None;
            }
            Some((name, *transforms.get(entity).ok()?))
        })
        .collect();
    for destination in children.iter().filter(|&child| child != source) {
        for entity in tree.children.iter_descendants(destination) {
            if let Ok(name) = tree.names.get(entity)
                && let Some(transform) = pose.get(name.as_str())
                && let Ok(mut destination) = transforms.get_mut(entity)
            {
                destination.set_if_neq(*transform);
            }
        }
    }
}

pub fn preserve_preview_position(
    mut combat: ResMut<Combat>,
    mut transforms: Query<&mut Transform>,
) {
    let Some(root) = combat.motion_root else {
        return;
    };
    let Some(preview) = combat.preview.as_mut() else {
        return;
    };
    let Ok(mut transform) = transforms.get_mut(root) else {
        return;
    };
    if preview.active.keep_position {
        if let Some(position) = preview.position {
            transform.translation = position;
        }
    } else {
        preview.position = Some(transform.translation);
    }
}

// Source enter/exit clips move the prop away from the grabbing hand. This
// inspection scene shows the held sword only while the hand is on its grip.
pub fn sword_visibility(
    combat: Res<Combat>,
    transforms: Query<&GlobalTransform>,
    mut visibility: Query<&mut Visibility>,
) {
    let (Some(clip), Some(sword)) = (combat.current, combat.sword) else {
        return;
    };
    let Ok(mut visibility) = visibility.get_mut(sword) else {
        return;
    };
    let held = if let Some(name) = combat.preview_name() {
        name.starts_with("A_MOD_SWD_")
    } else {
        match clip {
            Clip::Idle | Clip::Walk | Clip::Run => false,
            Clip::Enter | Clip::Exit => {
                let (Some(wrist), Some(socket)) = (combat.wrist, combat.socket) else {
                    return;
                };
                transforms
                    .get(wrist)
                    .ok()
                    .zip(transforms.get(socket).ok())
                    .is_some_and(|(hand, grip)| {
                        hand.translation().distance(grip.translation()) < 0.13
                    })
            }
            _ => true,
        }
    };
    let next = if held {
        Visibility::Inherited
    } else {
        Visibility::Hidden
    };
    if *visibility != next {
        *visibility = next;
    }
}
