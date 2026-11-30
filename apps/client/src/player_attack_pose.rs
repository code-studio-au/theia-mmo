//! Pose handoffs between server-cued strikes and movement.
use super::super::{Config, Visual, descendants, sidekick};
use bevy::prelude::*;

const ENTER_SECONDS: f32 = 0.10;
const RECOVER_SECONDS: f32 = 0.18;
const LATERAL_STABILIZATION: f32 = 0.65;
const MAX_SPINE_CORRECTION: f32 = 0.26;

#[derive(Component)]
pub(crate) struct Presentation {
    upper: Vec<Entity>,
    body: Vec<Entity>,
    full_body: bool,
    head: Entity,
    head_parents: Vec<Entity>,
    spine_index: usize,
    anchor_x: f32,
    fade: Option<Fade>,
}
struct Fade {
    from: Vec<(Entity, Transform)>,
    elapsed: f32,
    duration: f32,
}
impl Fade {
    fn weight(&self) -> f32 {
        let t = (self.elapsed / self.duration).clamp(0., 1.);
        t * t * (3. - 2. * t)
    }
}

pub(in crate::reference_scene) fn upper_entities(
    world: &World,
    root: Entity,
) -> Result<Vec<Entity>, String> {
    let spine_name = if world.resource::<Config>().sidekick {
        "spine_01"
    } else {
        "Spine_01"
    };
    let spine = joint(world, &descendants(world, root), spine_name)?;
    // Bevy assigns an animation target ID to this rigid child. Its parent
    // socket carries the curves and already moves the sword.
    let sword = world.get::<sidekick::Binding>(root).map(|b| b.sword);
    Ok(descendants(world, spine)
        .into_iter()
        .filter(|e| Some(*e) != sword)
        .collect())
}

fn joint(world: &World, nodes: &[Entity], name: &str) -> Result<Entity, String> {
    let mut matches = nodes.iter().copied().filter(|&entity| {
        world
            .get::<Name>(entity)
            .is_some_and(|n| n.as_str() == name)
    });
    matches
        .next()
        .filter(|_| matches.next().is_none())
        .ok_or_else(|| format!("Sword presentation requires exactly one {name}"))
}

pub(in crate::reference_scene) fn bind(world: &mut World, root: Entity) -> Result<(), String> {
    let owner = world.get::<Visual>(root).unwrap().owner;
    let upper = upper_entities(world, root)?;
    let head = joint(
        world,
        &upper,
        if world.resource::<Config>().sidekick {
            "head"
        } else {
            "Head"
        },
    )?;
    let mut parents = Vec::new();
    let mut child = head;
    loop {
        let parent = world
            .get::<ChildOf>(child)
            .ok_or("Head must be below its actor")?
            .parent();
        if parent == owner {
            break;
        }
        parents.push(parent);
        child = parent;
    }
    parents.reverse();
    let spine_index = parents
        .iter()
        .position(|entity| *entity == upper[0])
        .ok_or("Sword spine must be above the head")?;
    let body = if world.resource::<Config>().sidekick {
        descendants(world, root)
            .into_iter()
            .find_map(|e| world.get::<bevy::mesh::skinning::SkinnedMesh>(e))
            .ok_or("Sidekick sword presentation requires the shared skinned rig")?
            .joints
            .clone()
    } else {
        Vec::new()
    };
    world.entity_mut(root).insert(Presentation {
        upper,
        body,
        full_body: false,
        head,
        head_parents: parents,
        spine_index,
        anchor_x: 0.,
        fade: None,
    });
    Ok(())
}

fn compose(
    entities: &[Entity],
    mut transform: impl FnMut(Entity) -> Option<Transform>,
) -> Option<Transform> {
    entities
        .iter()
        .try_fold(Transform::IDENTITY, |acc, &entity| {
            Some(acc.mul_transform(transform(entity)?))
        })
}

pub(in crate::reference_scene) fn transition(
    world: &mut World,
    root: Entity,
    strike: Option<bool>,
    reset: bool,
) {
    let Some(presentation) = world.get::<Presentation>(root) else {
        return;
    };
    let previous_single_strike = !presentation.full_body
        && world
            .get::<Visual>(root)
            .is_some_and(|visual| visual.attack_sequence.is_some());
    let full_body = strike == Some(true);
    let source = (!reset)
        .then(|| {
            let anchor_x = if previous_single_strike {
                presentation.anchor_x
            } else {
                let parent = compose(&presentation.head_parents, |e| {
                    world.get::<Transform>(e).copied()
                })?;
                parent
                    .transform_point(world.get::<Transform>(presentation.head)?.translation)
                    .x
            };
            let joints = if full_body || presentation.full_body {
                &presentation.body
            } else {
                &presentation.upper
            };
            let fade = Fade {
                from: joints
                    .iter()
                    .filter_map(|&e| Some((e, *world.get::<Transform>(e)?)))
                    .collect(),
                elapsed: 0.,
                duration: if strike.is_some() {
                    ENTER_SECONDS
                } else {
                    RECOVER_SECONDS
                },
            };
            Some((fade, anchor_x))
        })
        .flatten();
    let mut p = world.get_mut::<Presentation>(root).unwrap();
    p.full_body = full_body;
    if let Some((fade, anchor_x)) = source {
        p.anchor_x = anchor_x;
        p.fade = Some(fade);
    } else {
        p.fade = None;
    }
}

pub(in crate::reference_scene) fn fading(world: &World, root: Entity) -> bool {
    world
        .get::<Presentation>(root)
        .is_some_and(|p| p.fade.is_some())
}

fn mix(a: Transform, b: Transform, weight: f32) -> Transform {
    Transform {
        translation: a.translation.lerp(b.translation, weight),
        rotation: a.rotation.slerp(b.rotation, weight),
        scale: a.scale.lerp(b.scale, weight),
    }
}

fn counter_lean(head_from_spine: Vec3, anchor_from_spine_x: f32) -> Quat {
    let Vec3 { x, y, .. } = head_from_spine;
    if !head_from_spine.is_finite() || !anchor_from_spine_x.is_finite() || y <= 0.1 {
        return Quat::IDENTITY;
    }
    let softened_x = x.lerp(anchor_from_spine_x, LATERAL_STABILIZATION);
    let wanted = (softened_x / x.hypot(y)).clamp(-1., 1.).asin();
    let correction = (x.atan2(y) - wanted).clamp(-MAX_SPINE_CORRECTION, MAX_SPINE_CORRECTION);
    Quat::from_rotation_z(correction)
}

fn stabilize_spine(p: &Presentation, weight: f32, transforms: &mut Query<&mut Transform>) {
    let spine_id = p.head_parents[p.spine_index];
    let Some(parent) = compose(&p.head_parents[..p.spine_index], |e| {
        transforms.get(e).ok().copied()
    }) else {
        return;
    };
    let Some(head_parent) = compose(&p.head_parents, |e| transforms.get(e).ok().copied()) else {
        return;
    };
    let Ok(head) = transforms.get(p.head) else {
        return;
    };
    let head_point = head_parent.transform_point(head.translation);
    let Ok(mut spine) = transforms.get_mut(spine_id) else {
        return;
    };
    let pivot = parent.transform_point(spine.translation);
    // Counter some of the authored lateral lean at the bottom of the torso.
    // Rotating at the existing joint keeps the neck and head bone lengths.
    let correction = counter_lean(head_point - pivot, p.anchor_x - pivot.x);
    let local = parent.rotation.inverse() * correction * parent.rotation;
    spine.rotation = (Quat::IDENTITY.slerp(local, weight) * spine.rotation).normalize();
}

pub(crate) fn apply(
    time: Res<Time>,
    mut presentations: Query<(&Visual, &mut Presentation)>,
    mut transforms: Query<&mut Transform>,
) {
    for (visual, mut p) in &mut presentations {
        let striking = visual.attack_sequence.is_some();
        if !striking && p.fade.is_none() {
            continue;
        }
        let weight = p.fade.as_ref().map_or(1., Fade::weight);
        if let Some(fade) = &p.fade {
            for &(entity, from) in &fade.from {
                if let Ok(mut live) = transforms.get_mut(entity) {
                    *live = mix(from, *live, weight);
                }
            }
        }
        if striking && !p.full_body {
            // The fade snapshot already contains the previous rendered correction.
            // The neck and head inherit this lean through the skeleton hierarchy.
            stabilize_spine(&p, weight, &mut transforms);
        }
        if weight >= 1. {
            p.fade = None;
        } else if let Some(fade) = &mut p.fade {
            fade.elapsed += time.delta_secs();
        }
    }
}

pub(crate) fn evidence(world: &mut World) -> Option<serde_json::Value> {
    let (visual, pose) = world
        .query::<(&Visual, &Presentation)>()
        .iter(world)
        .find(|(v, _)| world.get::<crate::movement::LocalPawn>(v.owner).is_some())?;
    let head = world.get::<Transform>(pose.head)?;
    let parent = compose(&pose.head_parents, |e| world.get::<Transform>(e).copied())?;
    let playback = visual.attack_sequence.and_then(|_| {
        let graph = world
            .resource::<super::super::Catalog>()
            .grip
            .as_ref()?
            .attack
            .as_ref()?;
        visual.players.iter().find_map(|e| {
            let (name, active) = graph.active_strike(world.get::<AnimationPlayer>(*e)?)?;
            Some((name, active.seek_time()))
        })
    });
    let joints: std::collections::BTreeMap<_, _> = pose
        .head_parents
        .last()
        .into_iter()
        .copied()
        .chain(std::iter::once(pose.head))
        .filter_map(|id| {
            let t = world.get::<Transform>(id)?;
            Some((
                world.get::<Name>(id)?.as_str(),
                serde_json::json!({
                    "translation":t.translation.to_array(),
                    "rotation":t.rotation.to_array(),
                    "scale":t.scale.to_array(),
                }),
            ))
        })
        .collect();
    Some(serde_json::json!({
        "strike":visual.attack_sequence,
        "strike_clip":playback.map(|(name, _)| name),
        "strike_time":playback.map(|(_, time)| time),
        "fading":pose.fade.is_some(),
        "blend":pose.fade.as_ref().map_or(1.,Fade::weight),
        "head_x_metres":parent.transform_point(head.translation).x,
        "head_and_neck_local":joints,
    }))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn counter_lean_reduces_sideways_motion_without_changing_bone_length() {
        for x in [-0.20, -0.10, 0.10, 0.20] {
            let v = Vec3::new(x, 0.52, -0.17);
            let correction = counter_lean(v, 0.);
            let steady = correction * v;
            assert!(steady.x.abs() < x.abs() * 0.5);
            assert!((steady.length() - v.length()).abs() < 1e-6);
            assert!((steady.z - v.z).abs() < 1e-6);
        }
        let limit = counter_lean(Vec3::new(0.5, 0.2, 0.), 0.);
        assert!(limit.angle_between(Quat::IDENTITY) <= MAX_SPINE_CORRECTION + 1e-5);
    }

    #[test]
    fn replacing_or_recovering_a_strike_starts_at_the_rendered_pose() {
        let current = Transform::from_rotation(Quat::from_rotation_y(0.9));
        let new = Transform::from_rotation(Quat::from_rotation_y(-0.7));
        for duration in [ENTER_SECONDS, RECOVER_SECONDS] {
            let mut fade = Fade {
                from: Vec::new(),
                elapsed: 0.,
                duration,
            };
            assert!(
                mix(current, new, fade.weight())
                    .rotation
                    .abs_diff_eq(current.rotation, 1e-6)
            );
            fade.elapsed = duration / 2.;
            assert!(
                mix(current, new, fade.weight())
                    .rotation
                    .abs_diff_eq(Quat::from_rotation_y(0.1), 1e-6)
            );
            fade.elapsed = duration;
            assert!(
                mix(current, new, fade.weight())
                    .rotation
                    .abs_diff_eq(new.rotation, 1e-6)
            );
        }
    }
}
