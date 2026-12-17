//! Authored residents use the player's catalogue, rig, palette and animation
//! player. Only contacts in the current server selection own a live rig.
use crate::{
    npc_model::{Gait, Model},
    sidekick_avatar::{self, Motion},
    sidekick_customiser,
    sidekick_lab::model::{Catalogue, Look},
};
use bevy::prelude::*;
use std::sync::Arc;
use theia_core::appearance::sidekick;
use theia_network::dialogue::{ContactAction, ContactCue};

#[derive(Component, Clone)]
struct Resident {
    root: Entity,
    look: Arc<Look>,
}

fn decode(cat: &Catalogue, selected: sidekick::Look) -> Result<Look, String> {
    let mut look = sidekick_customiser::decode(cat, selected)?;
    // A zero part index inherits the preset. These two base rigs have
    // beards. An explicitly selected facial hair part still takes priority.
    if selected.female()
        && matches!(
            sidekick::races()[selected.race()].id.as_str(),
            "dwarf" | "korrath"
        )
        && sidekick::SLOTS
            .into_iter()
            .zip(selected.part_choices())
            .any(|pair| pair == (9, 0))
    {
        look.parts.remove(&9);
    }
    Ok(look)
}

fn update(
    world: &mut World,
    actor: Entity,
    selected: sidekick::Look,
    gait: Gait,
    offset: Transform,
) -> Result<bool, String> {
    let resident = match world.get::<Resident>(actor) {
        Some(current) => current.clone(),
        None => {
            let cat = world
                .get_resource::<Catalogue>()
                .ok_or("Missing Sidekick wardrobe")?;
            let look = Arc::new(decode(cat, selected)?);
            // The contact owner already turns the +Z front of the model
            // towards its authored heading. The offset puts feet at ground.
            let root = sidekick_avatar::spawn(world, &look, offset, None)?;
            world.entity_mut(root).insert(ChildOf(actor));
            let resident = Resident { root, look };
            world.entity_mut(actor).insert(resident.clone());
            resident
        }
    };
    let model = world.get::<Model>(actor).unwrap();
    let (armed, cue, was_ready) = (model.armed, model.action, model.ready);
    let motion = motion(gait, armed, cue);
    let ready = sidekick_avatar::poll(world, resident.root, &resident.look, motion)?;
    if ready {
        let root = resident.root;
        if !was_ready {
            world.entity_mut(root).insert(Visibility::Inherited);
            if armed {
                let sword = world
                    .get::<crate::reference_scene::sidekick::Binding>(root)
                    .ok_or("Missing resident weapon binding")?
                    .sword;
                world.entity_mut(sword).insert(Visibility::Inherited);
                let hand = sidekick_avatar::off_hand(world, root).ok_or("Missing casting hand")?;
                let scale = world
                    .get::<GlobalTransform>(hand)
                    .map(|t| t.to_scale_rotation_translation().0.abs().recip())
                    .unwrap_or(Vec3::ONE);
                let spark =
                    crate::npc_model::spell_spark(world, hand, Transform::from_scale(scale));
                world.entity_mut(root).insert(SpellSpark(spark));
            }
        }
        if let Some(&SpellSpark(spark)) = world.get::<SpellSpark>(root) {
            let cast = cue.is_some_and(|c| c.action == ContactAction::Cast);
            let visibility = if cast {
                Visibility::Inherited
            } else {
                Visibility::Hidden
            };
            world
                .get_mut::<Visibility>(spark)
                .unwrap()
                .set_if_neq(visibility);
        }
    }
    Ok(ready)
}

#[derive(Component, Clone, Copy)]
struct SpellSpark(Entity);

fn motion(gait: Gait, armed: bool, cue: Option<ContactCue>) -> Motion {
    Motion {
        base: match gait {
            Gait::Idle => 0,
            Gait::Walk => 1,
            Gait::Run => 2,
        },
        sword: armed,
        // Key the single assist swing to the server start tick, so repeated
        // snapshots never restart a strike. Casts keep the grip and spark.
        attack: cue
            .filter(|c| armed && c.action == ContactAction::Sword)
            .map(|c| (c.starts, 0., false)),
        ..default()
    }
}

fn release(world: &mut World, actor: Entity) {
    if let Some(resident) = world.entity_mut(actor).take::<Resident>() {
        world.despawn(resident.root);
    }
    world.get_mut::<Model>(actor).unwrap().ready = false;
}

pub(crate) fn sync(world: &mut World) {
    let actors = world
        .query::<(Entity, &Model, &Visibility, Has<Resident>)>()
        .iter(world)
        .filter_map(|(id, model, visibility, loaded)| {
            let visible = *visibility != Visibility::Hidden;
            if model.failed || (!visible && !loaded) {
                return None;
            }
            Some((
                id,
                model.appearance.sidekick()?,
                visible,
                model.gait,
                model.offset,
            ))
        })
        .collect::<Vec<_>>();
    for (id, selected, visible, gait, offset) in actors {
        if !visible {
            release(world, id);
            continue;
        }
        match update(world, id, selected, gait, offset) {
            Ok(ready) => {
                let mut model = world.get_mut::<Model>(id).unwrap();
                if model.ready != ready {
                    model.ready = ready;
                }
            }
            Err(error) => {
                release(world, id);
                world.get_mut::<Model>(id).unwrap().failed = true;
                warn!("Cannot display Sidekick resident {id:?}: {error}");
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use theia_core::appearance::Appearance;

    #[test]
    fn a_running_escort_keeps_its_server_cue_and_stride() {
        let mut cue = ContactCue {
            action: ContactAction::Sword,
            starts: 129,
            facing: 0,
        };
        let swing = motion(Gait::Run, true, Some(cue));
        assert_eq!(swing.base, 2);
        assert_eq!(swing.attack, Some((129, 0., false)));
        assert!(swing.sword);
        cue.action = ContactAction::Cast;
        assert!(motion(Gait::Walk, true, Some(cue)).attack.is_none());
        assert!(!motion(Gait::Idle, false, None).sword);
    }

    #[test]
    fn leaving_interest_releases_only_the_resident_rig() {
        let mut world = World::new();
        let mut model = Model::new(Appearance::default(), Transform::IDENTITY);
        model.ready = true;
        let owner = world.spawn(model).id();
        let root = world.spawn(ChildOf(owner)).id();
        let part = world.spawn(ChildOf(root)).id();
        let label = world.spawn(ChildOf(owner)).id();
        world.entity_mut(owner).insert(Resident {
            root,
            look: Arc::new(Look {
                schema: 1,
                catalogue: String::new(),
                preset: String::new(),
                parts: default(),
                colours: default(),
                body: default(),
                face: default(),
            }),
        });
        release(&mut world, owner);
        assert!(world.get_entity(root).is_err() && world.get_entity(part).is_err());
        assert!(world.get_entity(label).is_ok());
        assert!(world.get::<Resident>(owner).is_none());
        assert!(!world.get::<Model>(owner).unwrap().ready);
    }
}
