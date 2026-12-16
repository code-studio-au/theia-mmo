//! Client presentation for authority-owned wildlife lives.
use super::{Catalog, Kind, Locomotion, Pending};
use bevy::prelude::*;
use theia_core::coordinates::GlobalPosition;

#[derive(Component)]
struct Attached;

#[derive(Component)]
struct Animal {
    owner: Entity,
    kind: Kind,
    player: Option<Entity>,
    previous: GlobalPosition,
    locomotion: Locomotion,
    gait: Option<u8>,
}

#[derive(Component)]
struct Ring;

pub(super) fn update(world: &mut World, state: &theia_network::client::State) {
    let Some(view) = state.targeting.as_ref() else {
        return;
    };
    let owners: Vec<_> = world
        .query_filtered::<(Entity, &crate::targeting::TargetVisual), Without<Attached>>()
        .iter(world)
        .filter(|(_, target)| target.kind.wildlife_id().is_some())
        .map(|(owner, target)| (owner, target.key, target.kind))
        .collect();
    for (owner, key, kind) in owners {
        let Some(target) = view.targets.iter().find(|t| t.key == key) else {
            continue;
        };
        let models = world.resource::<Catalog>();
        let Some(model) = models.get(kind) else {
            continue;
        };
        let scene = model.scene.clone();
        let ring = models.ring.clone();
        let material = world
            .get::<MeshMaterial3d<StandardMaterial>>(owner)
            .unwrap()
            .clone();
        world.entity_mut(owner).remove::<Mesh3d>().insert(Attached);
        world.spawn((
            WorldAssetRoot(scene),
            ChildOf(owner),
            pose(kind, false),
            Animal {
                owner,
                kind,
                player: None,
                previous: target.position,
                locomotion: Locomotion::default(),
                gait: None,
            },
        ));
        world.spawn((
            Ring,
            ChildOf(owner),
            Mesh3d(ring),
            material,
            Visibility::Hidden,
            Transform::from_xyz(0., -theia_network::world::PAWN_Y + 0.015, 0.)
                .with_rotation(Quat::from_rotation_x(-std::f32::consts::FRAC_PI_2))
                .with_scale(Vec3::splat(ring_scale(kind))),
        ));
    }
    let animals: Vec<_> = world
        .query_filtered::<Entity, With<Animal>>()
        .iter(world)
        .collect();
    let now = world.resource::<Pending>().now();
    for entity in animals {
        let animal = world.get::<Animal>(entity).unwrap();
        let owner = animal.owner;
        let kind = animal.kind;
        let previous = animal.previous.metres();
        let key = world
            .get::<crate::targeting::TargetVisual>(owner)
            .unwrap()
            .key;
        let Some(player) = animal.player.or_else(|| {
            crate::reference_scene::descendants(world, entity)
                .into_iter()
                .find(|e| world.get::<AnimationPlayer>(*e).is_some())
        }) else {
            continue;
        };
        if animal.player.is_none() {
            let graph = world.resource::<Catalog>().get(kind).unwrap().graph.clone();
            world.entity_mut(player).insert(AnimationGraphHandle(graph));
            world.get_mut::<Animal>(entity).unwrap().player = Some(player);
        }
        let target = view.targets.iter().find(|t| t.key == key);
        let dead = target.is_none() && world.resource::<Pending>().corpse(key).is_some();
        let gait = if let Some(target) = target {
            let position = world
                .get::<crate::targeting::motion::TargetMotion>(owner)
                .map_or(target.position, |m| m.global());
            let p = position.metres();
            let speed = world.get_mut::<Animal>(entity).unwrap().locomotion.sample(
                target.position,
                view.tick,
                state.snapshot.as_ref().map_or(30, |s| s.tick_hz),
                now,
            );
            let heading = Vec2::new((p[0] - previous[0]) as f32, (p[2] - previous[2]) as f32);
            if heading.length_squared() > 1e-8 {
                world.get_mut::<Transform>(owner).unwrap().rotation =
                    Quat::from_rotation_y((-heading.x).atan2(-heading.y));
            }
            world.get_mut::<Animal>(entity).unwrap().previous = position;
            if speed > 2.6 {
                2
            } else if speed > 0.08 {
                1
            } else {
                0
            }
        } else if dead {
            3
        } else {
            continue;
        };
        if world.get::<Animal>(entity).unwrap().gait == Some(gait) {
            continue;
        }
        let index = if kind == Kind::Rabbit || dead {
            0
        } else {
            usize::from(gait)
        };
        let model = world.resource::<Catalog>().get(kind).unwrap();
        let node = model.nodes[index];
        let start = super::loop_offset(key, model.durations[index]);
        let mut player = world.get_mut::<AnimationPlayer>(player).unwrap();
        let active = player.stop_all().play(node);
        if dead || (kind == Kind::Rabbit && gait == 0) {
            active.set_speed(0.);
        } else {
            active
                .repeat()
                .seek_to(start)
                .set_speed(if kind == Kind::Rabbit && gait == 2 {
                    1.6
                } else {
                    1.
                });
        }
        world.entity_mut(entity).insert(pose(kind, dead));
        world.get_mut::<Animal>(entity).unwrap().gait = Some(gait);
    }
    let rings: Vec<_> = world
        .query_filtered::<(Entity, &ChildOf), With<Ring>>()
        .iter(world)
        .map(|(e, parent)| (e, parent.parent()))
        .collect();
    for (ring, owner) in rings {
        let target = world.get::<crate::targeting::TargetVisual>(owner).unwrap();
        let selected = view.selected == Some(target.key.entity)
            && view.targets.iter().any(|t| t.key == target.key);
        let material = world
            .get::<MeshMaterial3d<StandardMaterial>>(owner)
            .unwrap()
            .clone();
        world.entity_mut(ring).insert((
            material,
            if selected {
                Visibility::Inherited
            } else {
                Visibility::Hidden
            },
        ));
    }
}

fn ring_scale(kind: Kind) -> f32 {
    match kind {
        Kind::Reindeer | Kind::Deer => 1.15,
        Kind::Sheep | Kind::Boar | Kind::Goat => 0.93,
        Kind::Squirrel | Kind::Hen => 0.34,
        _ => 0.5,
    }
}
pub(super) fn pose(kind: Kind, dead: bool) -> Transform {
    let standing = Quat::from_rotation_y(std::f32::consts::PI);
    let lift = if dead {
        match kind {
            Kind::Reindeer | Kind::Deer => 0.29,
            Kind::Sheep | Kind::Boar | Kind::Goat => 0.24,
            Kind::Squirrel | Kind::Hen => 0.08,
            _ => 0.,
        }
    } else {
        0.
    };
    Transform::from_xyz(0., -theia_network::world::PAWN_Y + lift, 0.).with_rotation(if dead {
        Quat::from_rotation_z(std::f32::consts::FRAC_PI_2) * standing
    } else {
        standing
    })
}

pub(crate) fn qualification(world: &mut World) -> Vec<serde_json::Value> {
    let animals: Vec<_> = world
        .query::<&Animal>()
        .iter(world)
        .map(|animal| (animal.owner, animal.kind, animal.player, animal.gait))
        .collect();
    animals
        .into_iter()
        .filter_map(|(owner, kind, player, gait)| {
            let key = world.get::<crate::targeting::TargetVisual>(owner)?.key;
            Some(
                serde_json::json!({"entity":key.entity.value(),"species":kind.wildlife_name(),
            "animated":player.is_some(),"gait":gait}),
            )
        })
        .collect()
}
