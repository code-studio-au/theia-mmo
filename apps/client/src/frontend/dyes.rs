//! Standard Bevy controls for the pack's independent clothing colour regions.
use super::{ui::*, *};
use bevy::{input_focus::tab_navigation::TabIndex, picking::hover::Hovered, ui_widgets::*};
use theia_core::appearance::{DYE_DEFAULTS, DYE_LABELS};

#[derive(Resource, Default)]
pub(super) struct Editor(pub usize);
#[derive(Component)]
pub(super) struct Rgb(usize);
#[derive(Component)]
pub(super) struct Thumb(usize);
#[derive(Component)]
pub(super) struct Caption;
#[derive(Component)]
pub(super) struct Swatch(usize);
#[derive(Component)]
pub(super) struct CurrentSwatch;
#[derive(Component)]
pub(super) struct ValueLabel(usize);

pub(super) fn setup(body: &mut ChildSpawnerCommands) {
    crate::ui_theme::heading(body, "Clothing dyes");
    body.spawn(Node {
        flex_wrap: FlexWrap::Wrap,
        column_gap: px(8),
        row_gap: px(8),
        flex_shrink: 0.,
        ..default()
    })
    .with_children(|row| {
        for (channel, label) in DYE_LABELS.iter().enumerate() {
            let id = button(row, Choice::DyeChannel(channel), "");
            row.commands()
                .entity(id)
                .insert(Node {
                    width: percent(47.),
                    min_height: px(34),
                    padding: UiRect::all(px(5)),
                    column_gap: px(4),
                    align_items: AlignItems::Center,
                    ..default()
                })
                .with_children(|button| {
                    button.spawn((
                        Swatch(channel),
                        Pickable::IGNORE,
                        Node {
                            width: px(12),
                            height: px(12),
                            flex_shrink: 0.,
                            ..default()
                        },
                        BackgroundColor(Color::WHITE),
                    ));
                    button.spawn(text(label, 12.));
                });
        }
    });
    body.spawn(Node {
        column_gap: px(10),
        align_items: AlignItems::Center,
        flex_shrink: 0.,
        ..default()
    })
    .with_children(|row| {
        row.spawn((
            CurrentSwatch,
            Node {
                width: px(44),
                height: px(36),
                border: UiRect::all(px(2)),
                flex_shrink: 0.,
                ..default()
            },
            BorderColor::all(GOLD),
            BackgroundColor(Color::WHITE),
        ));
        row.spawn((Caption, text("", 14.)));
    });
    body.spawn(Node {
        flex_wrap: FlexWrap::Wrap,
        column_gap: px(6),
        row_gap: px(6),
        flex_shrink: 0.,
        ..default()
    })
    .with_children(|row| {
        for (index, colour) in PRESETS.iter().enumerate() {
            let id = button(row, Choice::DyePreset(index), "");
            row.commands()
                .entity(id)
                .insert((
                    AccessibleLabel::new(format!(
                        "Dye #{:02X}{:02X}{:02X}",
                        colour[0], colour[1], colour[2]
                    )),
                    crate::ui_theme::Style::Slot,
                    Node {
                        width: px(34),
                        height: px(34),
                        min_height: px(34),
                        padding: UiRect::all(px(4)),
                        ..default()
                    },
                ))
                .with_child((
                    Pickable::IGNORE,
                    Node {
                        width: percent(100),
                        height: percent(100),
                        ..default()
                    },
                    BackgroundColor(rgb(*colour)),
                ));
        }
    });
    for (channel, label) in ["Red", "Green", "Blue"].iter().enumerate() {
        body.spawn(Node {
            width: percent(100),
            justify_content: JustifyContent::SpaceBetween,
            flex_shrink: 0.,
            ..default()
        })
        .with_children(|row| {
            row.spawn(text(label, 14.));
            row.spawn((ValueLabel(channel), text("", 14.)))
                .insert(TextColor(GOLD));
        });
        body.spawn((
            Rgb(channel),
            Slider {
                track_click: TrackClick::Snap,
                ..default()
            },
            SliderRange::new(0., 255.),
            SliderStep(1.),
            SliderPrecision(0),
            SliderValue(0.),
            TabIndex(0),
            Hovered::default(),
            AccessibleLabel::new(format!("Dye {label}")),
            Node {
                width: percent(100),
                height: px(28),
                min_height: px(28),
                flex_shrink: 0.,
                align_items: AlignItems::Center,
                ..default()
            },
        ))
        .observe(change)
        .with_children(|slider| {
            slider.spawn((
                Pickable::IGNORE,
                Node {
                    width: percent(100),
                    height: px(12),
                    ..default()
                },
                crate::ui_theme::Sprite("slider.track"),
            ));
            slider
                .spawn((
                    Pickable::IGNORE,
                    Node {
                        position_type: PositionType::Absolute,
                        left: px(0),
                        right: px(16),
                        top: px(0),
                        bottom: px(0),
                        ..default()
                    },
                ))
                .with_child((
                    Thumb(channel),
                    SliderThumb,
                    Pickable::IGNORE,
                    Node {
                        position_type: PositionType::Absolute,
                        width: px(16),
                        height: px(28),
                        ..default()
                    },
                    crate::ui_theme::Sprite("slider.thumb"),
                ));
        });
    }
    body.spawn(Node {
        flex_direction: FlexDirection::Column,
        row_gap: px(6),
        flex_shrink: 0.,
        ..default()
    })
    .with_children(|row| {
        button(row, Choice::DyeReset(false), "Original colour");
        button(row, Choice::DyeReset(true), "Reset all");
    });
}
pub(super) const PRESETS: [[u8; 3]; 12] = [
    [155, 37, 42],
    [214, 112, 35],
    [225, 186, 74],
    [58, 112, 68],
    [41, 133, 132],
    [48, 88, 155],
    [113, 65, 147],
    [168, 79, 122],
    [78, 51, 35],
    [145, 126, 94],
    [225, 219, 198],
    [29, 31, 35],
];
fn rgb(c: [u8; 3]) -> Color {
    Color::srgb_u8(c[0], c[1], c[2])
}
fn change(
    event: On<ValueChange<f32>>,
    controls: Query<&Rgb>,
    editor: Res<Editor>,
    mut menu: ResMut<Menu>,
) {
    if menu.page != Page::Create
        || menu.pending
        || !creation::dye_category(menu.category)
        || !event.value.is_finite()
    {
        return;
    }
    if let Ok(channel) = controls.get(event.source) {
        let mut colour = menu.appearance.dyes()[editor.0].unwrap_or(DYE_DEFAULTS[editor.0]);
        colour[channel.0] = event.value.round().clamp(0., 255.) as u8;
        menu.appearance = menu.appearance.with_dye(editor.0, Some(colour));
    }
}
#[allow(clippy::type_complexity, clippy::too_many_arguments)]
pub(super) fn sync(
    menu: Res<Menu>,
    editor: Res<Editor>,
    mut commands: Commands,
    sliders: Query<(Entity, &Rgb, &SliderValue)>,
    mut thumbs: Query<(&Thumb, &mut Node)>,
    mut captions: Query<&mut Text, (With<Caption>, Without<ValueLabel>)>,
    mut values: Query<(&ValueLabel, &mut Text), Without<Caption>>,
    mut current: Query<&mut BackgroundColor, (With<CurrentSwatch>, Without<Swatch>)>,
    mut swatches: Query<(&Swatch, &mut BackgroundColor), Without<CurrentSwatch>>,
) {
    if menu.page != Page::Create || !creation::dye_category(menu.category) {
        return;
    }
    let chosen = menu.appearance.dyes();
    let colour = chosen[editor.0].unwrap_or(DYE_DEFAULTS[editor.0]);
    for (entity, channel, value) in &sliders {
        let next = f32::from(colour[channel.0]);
        if value.0 != next {
            commands.entity(entity).insert(SliderValue(next));
        }
    }
    for (channel, mut node) in &mut thumbs {
        let next = percent(f32::from(colour[channel.0]) / 255. * 100.);
        if node.left != next {
            node.left = next;
        }
    }
    let caption = format!(
        "{} · {}",
        DYE_LABELS[editor.0],
        chosen[editor.0].map_or("Original".into(), |c| format!(
            "#{:02X}{:02X}{:02X}",
            c[0], c[1], c[2]
        ))
    );
    for mut text in &mut captions {
        if text.0 != caption {
            text.0 = caption.clone();
        }
    }
    for (label, mut text) in &mut values {
        let next = colour[label.0].to_string();
        if text.0 != next {
            text.0 = next;
        }
    }
    for mut preview in &mut current {
        let next = rgb(colour);
        if preview.0 != next {
            preview.0 = next;
        }
    }
    for (channel, mut background) in &mut swatches {
        let next = rgb(chosen[channel.0].unwrap_or(DYE_DEFAULTS[channel.0]));
        if background.0 != next {
            background.0 = next;
        }
    }
}
/// Native harness uses real pointer input for slider and dye selection checks.
pub(super) fn evidence(world: &mut World) -> serde_json::Value {
    let scale = world.resource::<UiScale>().0;
    let sliders:Vec<_>=world.query::<(&Rgb,&ComputedNode,&bevy::ui::UiGlobalTransform)>().iter(world).filter_map(|(channel,node,transform)| {
        if node.size().min_element()<=0. {return None;}
        let factor=crate::fantasy_ui::window_factor(node,scale);let centre=transform.affine().translation*factor;let size=node.size()*factor;
        Some(serde_json::json!({"channel":channel.0,"rect":[centre.x-size.x/2.,centre.y-size.y/2.,size.x,size.y]}))
    }).collect();
    serde_json::json!(sliders)
}
