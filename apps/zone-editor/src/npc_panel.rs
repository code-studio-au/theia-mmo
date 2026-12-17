//! Select an NPC look or edit its exact modular parts on the selected marker.
use crate::{
    Edit, Session, group_selection, npc_model, particle_workspace::ZoneAppExt, theme, workspace,
};
use bevy::{
    input_focus::tab_navigation::TabIndex,
    picking::hover::Hovered,
    prelude::*,
    ui_widgets::{Activate, Button},
};
use theia_core::{
    appearance::{LABELS, choice_count, option_label},
    npc::{self, Assist},
};
use theia_zone::markers::{Marker, MarkerKind};

#[derive(Clone, Copy, PartialEq, Eq)]
struct Selection(u64, u64);

#[derive(Resource, Default)]
struct PanelState {
    selection: Option<Selection>,
    expanded: bool,
    gait: Option<npc_model::Gait>,
}

#[derive(Component, Default)]
struct Panel(Option<(Selection, u64, bool, Option<npc_model::Gait>)>);

#[derive(Component, Clone, Copy, Debug)]
enum Control {
    Preset(Option<usize>),
    Stature,
    Expand,
    Part(usize, i8),
    Assist,
    Range(i8),
    Wolves,
    Spells,
    Gait(npc_model::Gait),
}

#[derive(Component)]
struct Target(Selection);

#[derive(Component)]
struct Preview(Selection);

pub(super) fn spawn(parent: &mut ChildSpawnerCommands) {
    parent.spawn((
        Panel::default(),
        Node {
            display: Display::None,
            ..panel_node()
        },
    ));
}

pub(super) fn plugin(app: &mut App) {
    app.init_resource::<PanelState>()
        .add_zone_systems(refresh.after(crate::present))
        .add_observer(activate);
}

fn panel_node() -> Node {
    Node {
        width: percent(100),
        flex_direction: FlexDirection::Column,
        flex_shrink: 0.,
        row_gap: px(5),
        margin: UiRect::top(px(8)),
        ..default()
    }
}

fn selected(session: &Session) -> Option<(Selection, &Marker)> {
    if session.play.is_some() || session.palette.is_some() || session.path_draft.is_some() {
        return None;
    }
    let id = session.marker_selected?;
    session
        .editor
        .zone()
        .markers
        .iter()
        .find(|m| m.id == id && m.kind == MarkerKind::Npc)
        .map(|marker| (Selection(session.document_id, id), marker))
}

fn control(parent: &mut ChildSpawnerCommands, key: Selection, action: Control, label: &str) {
    let mut node = theme::button_node();
    node.padding = UiRect::horizontal(px(7));
    parent
        .spawn((
            Target(key),
            action,
            Button,
            TabIndex(0),
            Hovered::default(),
            node,
            BackgroundColor(theme::Variant::Default.background(false)),
        ))
        .with_child((theme::label(label, 11., theme::BODY), Pickable::IGNORE));
}

fn refresh(
    mut commands: Commands,
    session: Res<Session>,
    mut state: ResMut<PanelState>,
    mut panels: Query<(Entity, &mut Panel, &mut Node)>,
) {
    let selection = selected(&session);
    if state.selection != selection.map(|(key, _)| key) {
        state.selection = selection.map(|(key, _)| key);
        state.expanded = false;
        state.gait = None;
    }
    for (entity, mut panel, mut node) in &mut panels {
        let next =
            selection.map(|(key, _)| (key, session.editor.revision(), state.expanded, state.gait));
        if panel.0 == next {
            continue;
        }
        panel.0 = next;
        node.display = if next.is_some() {
            Display::Flex
        } else {
            Display::None
        };
        commands.entity(entity).despawn_children();
        let Some((key, marker)) = selection else {
            continue;
        };
        let settings = npc::settings(marker.definition.as_deref(), marker.npc);
        let appearance = npc::appearance(marker.definition.as_deref(), marker.npc);
        commands.entity(entity).with_children(|panel| {
            panel.spawn(theme::label("NPC appearance", 12., theme::DISPLAY));
            panel
                .spawn(Node {
                    flex_wrap: FlexWrap::Wrap,
                    column_gap: px(4),
                    row_gap: px(4),
                    ..default()
                })
                .with_children(|choices| {
                    control(choices, key, Control::Preset(None), "Default look");
                    for (index, look) in npc::looks().iter().enumerate() {
                        control(choices, key, Control::Preset(Some(index)), &look.name);
                    }
                });
            let look_name = npc::looks()
                .iter()
                .find(|l| l.appearance == appearance)
                .map_or("Custom", |l| l.name.as_str());
            panel.spawn(theme::label(look_name, 11., theme::BODY));
            let stature = match settings.stature {
                None => "Standard stature",
                Some(npc::Stature::Dwarven) => "Dwarven stature",
                Some(npc::Stature::Aelari) => "Aelari stature",
                Some(npc::Stature::Korrath) => "Korrath stature",
            };
            control(panel, key, Control::Stature, stature);
            if let Some(player) = appearance.sidekick() {
                let race = &theia_core::appearance::sidekick::races()[player.race()].id;
                panel.spawn(theme::label(
                    &format!("Sidekick {race} · view in playtest"),
                    11.,
                    theme::BODY,
                ));
                // Keep the authored player wardrobe intact. Legacy part
                // controls would silently replace it with a default look.
                return;
            }
            control(
                panel,
                key,
                Control::Expand,
                if state.expanded {
                    "Hide parts"
                } else {
                    "Customize parts"
                },
            );
            if state.expanded {
                for (field, label) in LABELS.iter().enumerate() {
                    let values = appearance.values();
                    if choice_count(values[0], field) <= 1 {
                        continue;
                    }
                    panel.spawn(theme::field_label(label));
                    panel
                        .spawn(Node {
                            align_items: AlignItems::Center,
                            column_gap: px(5),
                            ..default()
                        })
                        .with_children(|row| {
                            control(row, key, Control::Part(field, -1), "‹");
                            row.spawn((
                                theme::label(
                                    &option_label(values[0], field, values[field]),
                                    11.,
                                    theme::BODY,
                                ),
                                Node {
                                    flex_grow: 1.,
                                    ..default()
                                },
                            ));
                            control(row, key, Control::Part(field, 1), "›");
                        });
                }
                panel
                    .spawn(Node {
                        column_gap: px(4),
                        flex_wrap: FlexWrap::Wrap,
                        ..default()
                    })
                    .with_children(|row| {
                        for (name, gait) in [
                            ("Idle", npc_model::Gait::Idle),
                            ("Walk", npc_model::Gait::Walk),
                            ("Run", npc_model::Gait::Run),
                        ] {
                            control(row, key, Control::Gait(gait), name);
                        }
                    });
            }
            panel.spawn(theme::label("Escort combat", 12., theme::DISPLAY));
            control(
                panel,
                key,
                Control::Assist,
                if settings.assist.is_some() {
                    "Wolf assist on"
                } else {
                    "Wolf assist off"
                },
            );
            if let Some(assist) = settings.assist {
                panel
                    .spawn(Node {
                        column_gap: px(5),
                        align_items: AlignItems::Center,
                        ..default()
                    })
                    .with_children(|row| {
                        control(row, key, Control::Range(-1), "−");
                        row.spawn(theme::label(
                            &format!("Assist range {} m", assist.range_metres),
                            11.,
                            theme::BODY,
                        ));
                        control(row, key, Control::Range(1), "+");
                    });
                control(
                    panel,
                    key,
                    Control::Wolves,
                    &format!("{} wolves", assist.wolves),
                );
                control(
                    panel,
                    key,
                    Control::Spells,
                    if assist.cast_spells {
                        "Sword and spells"
                    } else {
                        "Sword only"
                    },
                );
            }
        });
    }
}

fn activate(
    event: On<Activate>,
    controls: Query<(&Target, &Control)>,
    mut session: ResMut<Session>,
    mut state: ResMut<PanelState>,
) {
    let Ok((Target(expected), action)) = controls.get(event.entity) else {
        return;
    };
    if workspace::busy(&session) {
        return;
    }
    let Some((key, original)) = selected(&session) else {
        return;
    };
    if key != *expected {
        return;
    }
    let mut marker = original.clone();
    let initial_settings = npc::settings(marker.definition.as_deref(), marker.npc);
    let mut settings = initial_settings;
    match *action {
        Control::Expand => {
            state.expanded = !state.expanded;
            return;
        }
        Control::Gait(gait) => {
            state.gait = Some(gait);
            return;
        }
        Control::Preset(index) => settings.appearance = index.map(|i| npc::looks()[i].appearance),
        Control::Stature => {
            settings.stature = match settings.stature {
                None => Some(npc::Stature::Dwarven),
                Some(npc::Stature::Dwarven) => Some(npc::Stature::Aelari),
                Some(npc::Stature::Aelari) => Some(npc::Stature::Korrath),
                Some(npc::Stature::Korrath) => None,
            };
        }
        Control::Part(field, step) => {
            let current = npc::appearance(marker.definition.as_deref(), marker.npc);
            let values = current.values();
            let next = (i16::from(values[field]) + i16::from(step))
                .rem_euclid(i16::from(choice_count(values[0], field))) as u8;
            settings.appearance = Some(current.select(field, next));
        }
        Control::Assist => settings.assist = settings.assist.is_none().then(Assist::default),
        Control::Range(delta) => {
            if let Some(assist) = settings.assist.as_mut() {
                assist.range_metres = assist
                    .range_metres
                    .saturating_add_signed(i16::from(delta))
                    .clamp(6, 24);
            }
        }
        Control::Wolves => {
            if let Some(assist) = settings.assist.as_mut() {
                assist.wolves = 5 - assist.wolves;
            }
        }
        Control::Spells => {
            if let Some(assist) = settings.assist.as_mut() {
                assist.cast_spells = !assist.cast_spells;
            }
        }
    }
    if settings != initial_settings {
        marker.npc = Some(settings);
        session.edit(vec![Edit::PutMarker { marker }]);
    }
}

pub(super) fn preview(world: &mut World) {
    if !npc_model::available(world) {
        return;
    }
    let session = world.resource::<Session>();
    let selected = selected(session)
        .filter(|(_, marker)| {
            npc::appearance(marker.definition.as_deref(), marker.npc)
                .sidekick()
                .is_none()
        })
        .map(|(key, marker)| {
            let pose = group_selection::preview(
                session,
                marker.id,
                &group_selection::pose(marker.position, marker.yaw_degrees, marker.radius_metres),
            );
            let position = Vec3::from_array(session.editor.zone().local(pose.position).unwrap());
            let settings = npc::settings(marker.definition.as_deref(), marker.npc);
            let transform = Transform::from_translation(position)
                .with_scale(Vec3::from_array(settings.visual_scale()))
                .with_rotation(Quat::from_rotation_y(
                    pose.yaw_degrees.to_radians() as f32 + std::f32::consts::PI,
                ));
            let armed = marker.definition.as_deref() == Some("theia.dev.ranger")
                || settings.assist.is_some();
            (
                key,
                transform,
                npc::appearance(marker.definition.as_deref(), marker.npc),
                armed,
            )
        });
    let existing = world
        .query::<(Entity, &Preview)>()
        .iter(world)
        .next()
        .map(|(e, p)| (e, p.0));
    let existing = existing.filter(|(entity, key)| {
        let keep = selected.is_some_and(|(choice, ..)| *key == choice);
        if !keep {
            world.despawn(*entity);
        }
        keep
    });
    let Some((key, transform, appearance, armed)) = selected else {
        return;
    };
    let gait = world
        .get_resource::<PanelState>()
        .and_then(|s| s.gait)
        .unwrap_or(npc_model::Gait::Idle);
    let actor = if let Some((entity, _)) = existing {
        let mut actor = world.entity_mut(entity);
        if actor.get::<Transform>() != Some(&transform) {
            actor.insert(transform);
        }
        let mut model = actor.get_mut::<npc_model::Model>().unwrap();
        if model.appearance != appearance {
            model.appearance = appearance;
        }
        if model.gait != gait {
            model.gait = gait;
        }
        if model.armed != armed {
            model.armed = armed;
        }
        entity
    } else {
        let mut model = npc_model::Model::new(appearance, Transform::default());
        model.armed = armed;
        world
            .spawn((Preview(key), transform, Visibility::Inherited, model))
            .id()
    };
    if world
        .get::<npc_model::Model>(actor)
        .is_some_and(|m| m.ready)
        && let Some(badge) = crate::markers::badge(world, key.1)
        && world.get::<Visibility>(badge) != Some(&Visibility::Hidden)
    {
        world.entity_mut(badge).insert(Visibility::Hidden);
    }
}

#[derive(bevy::ecs::system::SystemParam)]
pub(super) struct Report<'w, 's> {
    controls: Query<
        'w,
        's,
        (
            &'static Control,
            &'static ComputedNode,
            &'static bevy::ui::UiGlobalTransform,
        ),
    >,
    models: Query<'w, 's, (&'static Preview, &'static npc_model::Model)>,
}

impl Report<'_, '_> {
    pub(super) fn snapshot(&self, session: &Session, scale: f32) -> serde_json::Value {
        let Some((key, marker)) = selected(session) else {
            return serde_json::Value::Null;
        };
        let preview = self.models.iter().find(|(preview,_)| preview.0==key).map(|(_,model)| {
            serde_json::json!({"ready":model.ready,"appearance":model.appearance,"armed":model.armed,"gait":format!("{:?}",model.gait)})
        });
        let controls: Vec<_> = self.controls.iter().filter(|(_, node, _)| node.size().min_element()>0.)
            .map(|(control,node,position)| {
                let factor=node.inverse_scale_factor()*scale;
                serde_json::json!({"action":format!("{control:?}"),"centre":(position.affine().translation*factor).to_array()})
            }).collect();
        serde_json::json!({"marker":marker.id,"settings":npc::settings(marker.definition.as_deref(), marker.npc),"controls":controls,"preview":preview})
    }
}
