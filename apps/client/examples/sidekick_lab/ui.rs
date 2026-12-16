use super::*;
use bevy::render::view::screenshot::{Screenshot, ScreenshotCaptured};
use bevy::{
    picking::{Pickable, hover::Hovered},
    ui::Pressed,
    ui_widgets::{Activate, Button},
};

#[derive(Clone, Copy, Component, Debug)]
pub enum Action {
    Pack(i32),
    Preset(i32),
    Slot(i32),
    Part(i32),
    Remove,
    Scope,
    Property(i32),
    Rgb(usize, i16),
    Swatch([u8; 3]),
    Body(usize, f32),
    Face(usize, f32),
    Save,
    Load,
    Reset,
    Capture,
    View,
    CombatMode,
    Animation(combat::Input),
    Browse(library::Input),
}
#[derive(Component)]
pub enum Label {
    Pack,
    Preset,
    Slot,
    Part,
    Property,
    Body(usize),
    Face(usize),
    Status,
    Scope,
    Combat,
    Library,
}
type Buttons<'w, 's> = Query<
    'w,
    's,
    (
        Option<&'static Hovered>,
        Has<Pressed>,
        &'static Action,
        &'static mut BackgroundColor,
    ),
    With<Button>,
>;
pub fn button_colours(mut buttons: Buttons) {
    for (hovered, pressed, action, mut color) in &mut buttons {
        color.0 = if let Action::Swatch(rgb) = action {
            Color::srgb_u8(rgb[0], rgb[1], rgb[2])
        } else if pressed {
            Color::srgb(0.3, 0.52, 0.62)
        } else if hovered.is_some_and(Hovered::get) {
            Color::srgb(0.22, 0.34, 0.43)
        } else {
            Color::srgb(0.16, 0.24, 0.31)
        };
    }
}

fn text(commands: &mut Commands, x: f32, y: f32, width: f32, value: &str, size: f32) -> Entity {
    commands
        .spawn((
            Node {
                position_type: PositionType::Absolute,
                left: px(x),
                top: px(y),
                width: px(width),
                ..default()
            },
            GlobalZIndex(2),
            Text::new(value),
            TextFont {
                font_size: size.into(),
                ..default()
            },
            TextColor(Color::srgb(0.88, 0.91, 0.95)),
        ))
        .id()
}
fn button(commands: &mut Commands, x: f32, y: f32, width: f32, label: &str, action: Action) {
    commands
        .spawn((
            Button,
            GlobalZIndex(3),
            Hovered::default(),
            action,
            Node {
                position_type: PositionType::Absolute,
                left: px(x),
                top: px(y),
                width: px(width),
                height: px(32),
                justify_content: JustifyContent::Center,
                align_items: AlignItems::Center,
                ..default()
            },
            BackgroundColor(Color::srgb(0.16, 0.24, 0.31)),
        ))
        .with_children(|p| {
            p.spawn((
                Text::new(label),
                TextFont {
                    font_size: 14.0.into(),
                    ..default()
                },
                TextColor(Color::WHITE),
                Pickable::IGNORE,
            ));
        });
}
fn pair(commands: &mut Commands, x: f32, y: f32, left: Action, right: Action) {
    button(commands, x, y, 125., "< Previous", left);
    button(commands, x + 135., y, 125., "Next >", right);
}
pub fn setup(mut commands: Commands) {
    text(
        &mut commands,
        24.,
        20.,
        1100.,
        "SIDEKICK  /  CHARACTER LAB",
        27.,
    );
    text(
        &mut commands,
        24.,
        58.,
        1100.,
        "Theia MMO | offline modular character test",
        16.,
    );
    for x in [12., 1290.] {
        commands.spawn((
            Node {
                position_type: PositionType::Absolute,
                left: px(x),
                top: px(94),
                width: px(298),
                height: px(808),
                ..default()
            },
            BackgroundColor(Color::srgba(0.035, 0.055, 0.08, 0.94)),
        ));
    }
    for (y, title, label) in [
        (110., "PACK", Label::Pack),
        (220., "SOURCE PRESET", Label::Preset),
        (330., "PART SLOT", Label::Slot),
        (440., "SELECTED PART", Label::Part),
        (630., "COLOUR PROPERTY", Label::Property),
    ] {
        text(&mut commands, 28., y, 265., title, 12.);
        let entity = text(&mut commands, 28., y + 22., 265., "", 16.);
        commands.entity(entity).insert(label);
    }
    pair(&mut commands, 28., 178., Action::Pack(-1), Action::Pack(1));
    pair(
        &mut commands,
        28.,
        288.,
        Action::Preset(-1),
        Action::Preset(1),
    );
    pair(&mut commands, 28., 398., Action::Slot(-1), Action::Slot(1));
    pair(&mut commands, 28., 516., Action::Part(-1), Action::Part(1));
    button(
        &mut commands,
        28.,
        558.,
        125.,
        "Remove part",
        Action::Remove,
    );
    button(
        &mut commands,
        163.,
        558.,
        125.,
        "Change scope",
        Action::Scope,
    );
    let entity = text(&mut commands, 28., 597., 265., "", 12.);
    commands.entity(entity).insert(Label::Scope);
    pair(
        &mut commands,
        28.,
        700.,
        Action::Property(-1),
        Action::Property(1),
    );
    for (i, rgb) in [
        [221, 175, 132],
        [80, 40, 23],
        [190, 30, 40],
        [30, 120, 210],
        [55, 155, 85],
        [220, 185, 45],
    ]
    .into_iter()
    .enumerate()
    {
        button(
            &mut commands,
            28. + i as f32 * 44.,
            742.,
            38.,
            " ",
            Action::Swatch(rgb),
        );
    }
    for (channel, name) in ["R", "G", "B"].into_iter().enumerate() {
        let x = 28. + channel as f32 * 89.;
        button(
            &mut commands,
            x,
            786.,
            38.,
            &format!("{name}-"),
            Action::Rgb(channel, -16),
        );
        button(
            &mut commands,
            x + 42.,
            786.,
            38.,
            &format!("{name}+"),
            Action::Rgb(channel, 16),
        );
    }
    text(
        &mut commands,
        28.,
        838.,
        265.,
        "Colours follow the selected part's UV palette cells.",
        12.,
    );
    text(&mut commands, 1306., 110., 265., "BODY BLEND SHAPES", 12.);
    for (i, name) in ["Masculine / feminine", "Muscle", "Size: skinny / heavy"]
        .into_iter()
        .enumerate()
    {
        let y = 142. + i as f32 * 82.;
        let e = text(&mut commands, 1306., y, 265., name, 16.);
        commands.entity(e).insert(Label::Body(i));
        button(
            &mut commands,
            1306.,
            y + 28.,
            125.,
            "-",
            Action::Body(i, -0.1),
        );
        button(
            &mut commands,
            1441.,
            y + 28.,
            125.,
            "+",
            Action::Body(i, 0.1),
        );
    }
    text(&mut commands, 1306., 402., 265., "FACIAL BLEND SHAPES", 12.);
    for (i, name) in ["Smile", "Blink", "Jaw open"].into_iter().enumerate() {
        let y = 434. + i as f32 * 74.;
        let e = text(&mut commands, 1306., y, 265., name, 16.);
        commands.entity(e).insert(Label::Face(i));
        button(
            &mut commands,
            1306.,
            y + 28.,
            125.,
            "-",
            Action::Face(i, -0.1),
        );
        button(
            &mut commands,
            1441.,
            y + 28.,
            125.,
            "+",
            Action::Face(i, 0.1),
        );
    }
    button(&mut commands, 1306., 682., 125., "Save look", Action::Save);
    button(&mut commands, 1441., 682., 125., "Load look", Action::Load);
    button(
        &mut commands,
        1306.,
        726.,
        260.,
        "Reset to source preset",
        Action::Reset,
    );
    button(
        &mut commands,
        1306.,
        770.,
        125.,
        "Screenshot",
        Action::Capture,
    );
    button(
        &mut commands,
        1441.,
        770.,
        125.,
        "Face / full",
        Action::View,
    );
    text(
        &mut commands,
        1306.,
        838.,
        265.,
        "Open the Knight demo to preview combat clips and weapons.",
        12.,
    );
    button(
        &mut commands,
        324.,
        97.,
        190.,
        "Knight demo / editor",
        Action::CombatMode,
    );
    let mut x = 324.;
    for (label, input, width) in [
        ("Idle", combat::Input::Move(combat::Clip::Idle), 65.),
        ("Walk", combat::Input::Move(combat::Clip::Walk), 65.),
        ("Run", combat::Input::Move(combat::Clip::Run), 65.),
        ("Sword combo", combat::Input::Combo, 130.),
        ("Pause / play", combat::Input::Pause, 125.),
        ("Step frame", combat::Input::Step, 110.),
    ] {
        button(
            &mut commands,
            x,
            143.,
            width,
            label,
            Action::Animation(input),
        );
        x += width + 8.;
    }
    button(
        &mut commands,
        x,
        143.,
        95.,
        "All clips",
        Action::Browse(library::Input::Group(library::Group::Clips)),
    );
    let e = text(&mut commands, 530., 103., 690., "", 16.);
    commands.entity(e).insert(Label::Combat);
    let mut x = 324.;
    for (label, action, width) in [
        ("Sword", library::Input::Group(library::Group::Sword), 75.),
        ("Bow", library::Input::Group(library::Group::Bow), 65.),
        (
            "Longbow",
            library::Input::Group(library::Group::Longbow),
            95.,
        ),
        (
            "Recurve",
            library::Input::Group(library::Group::Recurve),
            88.,
        ),
        (
            "Compound",
            library::Input::Group(library::Group::Compound),
            108.,
        ),
        (
            "Bows & Crossbows",
            library::Input::Group(library::Group::AssetPack),
            165.,
        ),
        ("-10", library::Input::Advance(-10), 47.),
        ("Prev", library::Input::Advance(-1), 60.),
        ("Replay", library::Input::Advance(0), 70.),
        ("Next", library::Input::Advance(1), 60.),
        ("+10", library::Input::Advance(10), 47.),
    ] {
        button(&mut commands, x, 190., width, label, Action::Browse(action));
        x += width + 5.;
    }
    let e = text(&mut commands, 324., 232., 955., "", 16.);
    commands.entity(e).insert(Label::Library);
    let e = text(&mut commands, 24., 932., 1500., "", 17.);
    commands.entity(e).insert(Label::Status);
}
fn cycle(index: usize, delta: i32, len: usize) -> usize {
    (index as i32 + delta).rem_euclid(len as i32) as usize
}
fn preset_index(cat: &Catalogue, look: &Look) -> usize {
    cat.presets
        .iter()
        .position(|p| p.id == look.preset)
        .unwrap()
}
fn properties(cat: &Catalogue, lab: &Lab) -> Vec<usize> {
    let used = lab
        .look
        .parts
        .get(&lab.slot)
        .and_then(|id| cat.parts.get(id));
    let indices: Vec<_> = cat
        .properties
        .iter()
        .enumerate()
        .filter(|(_, p)| used.is_some_and(|part| part.colour_ids.contains(&p.id)))
        .map(|(i, _)| i)
        .collect();
    if indices.is_empty() {
        (0..cat.properties.len()).collect()
    } else {
        indices
    }
}
#[allow(clippy::too_many_arguments)]
pub fn interact(
    event: On<Activate>,
    mut commands: Commands,
    actions: Query<&Action>,
    cat: Res<Catalogue>,
    mut lab: ResMut<Lab>,
    config: Res<Config>,
    stage: Res<Stage>,
    mut orbit: ResMut<Orbit>,
    mut animation: ResMut<combat::Combat>,
    mut browser: ResMut<library::Browser>,
) {
    if let Ok(action) = actions.get(event.entity) {
        if lab.original.is_some()
            && matches!(
                action,
                Action::Pack(_)
                    | Action::Preset(_)
                    | Action::Part(_)
                    | Action::Remove
                    | Action::Save
                    | Action::Load
            )
        {
            lab.status = "Return to the editor to browse parts or save a look.".into();
            lab.revision += 1;
            return;
        }
        let preset = preset_index(&cat, &lab.look);
        match *action {
            Action::CombatMode => {
                if let Some(original) = lab.original.take() {
                    lab.look = original;
                } else if !config.assets.join(combat::MODEL).is_file() {
                    lab.status = "Prepare the Knight demo asset first. See the lab guide.".into();
                } else if lab.look.uses_polygon_parts() {
                    lab.original = Some(lab.look.clone());
                } else if let Some(index) = cat.combat_preset_index() {
                    let look = cat.look(index);
                    lab.original = Some(std::mem::replace(&mut lab.look, look));
                    orbit.yaw = 0.26;
                    orbit.pitch = 0.08;
                    orbit.distance = 3.8;
                    orbit.target = Vec3::Y;
                }
            }
            Action::Animation(input) if lab.original.is_some() => animation.request = Some(input),
            Action::Animation(_) => {}
            Action::Browse(input) if lab.original.is_some() => {
                browser.request = Some(input);
                return;
            }
            Action::Browse(_) => {}

            Action::Pack(delta) => {
                let pack = cycle(cat.presets[preset].pack, delta, cat.packs.len());
                lab.look = cat.look(cat.default_preset(pack));
            }
            Action::Preset(delta) => {
                let ids = &cat.packs[cat.presets[preset].pack].presets;
                let index = ids.iter().position(|id| *id == lab.look.preset).unwrap();
                let id = &ids[cycle(index, delta, ids.len())];
                lab.look = cat.look(cat.presets.iter().position(|p| &p.id == id).unwrap());
            }
            Action::Slot(delta) => {
                let slots: Vec<_> = cat.slots.keys().copied().collect();
                lab.slot = slots[cycle(
                    slots.iter().position(|s| *s == lab.slot).unwrap_or(0),
                    delta,
                    slots.len(),
                )];
            }
            Action::Part(delta) => {
                let pack = cat.presets[preset].pack;
                let mut parts: Vec<_> = cat
                    .parts
                    .iter()
                    .filter(|(_, p)| {
                        p.slot == lab.slot
                            && !p.hidden_in_wardrobe
                            && (lab.all_packs || p.packs.contains(&pack))
                    })
                    .collect();
                parts.sort_by_key(|(id, p)| (&p.name, *id));
                if !parts.is_empty() {
                    let current = lab.look.parts.get(&lab.slot);
                    let i = current.and_then(|id| parts.iter().position(|(key, _)| *key == id));
                    let next = i.map_or(if delta > 0 { 0 } else { parts.len() - 1 }, |i| {
                        cycle(i, delta, parts.len())
                    });
                    let slot = lab.slot;
                    lab.look.parts.insert(slot, parts[next].0.clone());
                }
            }
            Action::Remove => {
                if lab.look.parts.len() > 1 {
                    let slot = lab.slot;
                    lab.look.parts.remove(&slot);
                }
            }
            Action::Scope => lab.all_packs = !lab.all_packs,
            Action::Property(delta) => {
                let ids = properties(&cat, &lab);
                lab.property = ids[cycle(
                    ids.iter().position(|i| *i == lab.property).unwrap_or(0),
                    delta,
                    ids.len(),
                )];
            }
            Action::Rgb(channel, delta) => {
                let mut rgb = cat.colour(&lab.look, lab.property);
                rgb[channel] = (i16::from(rgb[channel]) + delta).clamp(0, 255) as u8;
                let id = cat.properties[lab.property].id;
                lab.look.colours.insert(id, rgb);
            }
            Action::Swatch(rgb) => {
                let id = cat.properties[lab.property].id;
                lab.look.colours.insert(id, rgb);
            }
            Action::Body(i, delta) => {
                lab.look.body[i] =
                    (lab.look.body[i] + delta).clamp(if i == 2 { -1. } else { 0. }, 1.)
            }
            Action::Face(i, delta) => lab.look.face[i] = (lab.look.face[i] + delta).clamp(0., 1.),
            Action::Reset => lab.look = cat.look(preset),
            Action::Save => {
                let result = (|| -> Result<(), String> {
                    if !stage.ready {
                        return Err("Wait for the character to finish loading".into());
                    }
                    cat.validate(&lab.look)?;
                    if let Some(parent) = config.save.parent() {
                        std::fs::create_dir_all(parent).map_err(|e| e.to_string())?;
                    }
                    let pending = config.save.with_extension("json.tmp");
                    std::fs::write(&pending, serde_json::to_vec_pretty(&lab.look).unwrap())
                        .map_err(|e| e.to_string())?;
                    std::fs::rename(pending, &config.save).map_err(|e| e.to_string())
                })();
                lab.status = result.map_or_else(
                    |e| format!("Save failed: {e}"),
                    |()| format!("Saved {}", config.save.display()),
                );
            }
            Action::Load => {
                let result = (|| -> Result<Look, String> {
                    let data = std::fs::read(&config.save).map_err(|e| e.to_string())?;
                    let mut look = serde_json::from_slice(&data).map_err(|e| e.to_string())?;
                    cat.migrate(&mut look)?;
                    Ok(look)
                })();
                match result {
                    Ok(look) => {
                        lab.look = look;
                        lab.status = "Loaded saved look".into();
                    }
                    Err(e) => lab.status = format!("Load failed: {e}"),
                }
            }
            Action::Capture => {
                lab.captures += 1;
                let path = config
                    .evidence
                    .join(format!("capture-{:03}.png", lab.captures));
                commands.spawn(Screenshot::primary_window()).observe(
                    move |event: On<ScreenshotCaptured>| {
                        if let Err(e) = event.image.clone().try_into_dynamic().unwrap().save(&path)
                        {
                            error!("Screenshot: {e}");
                        }
                    },
                );
                lab.status = "Screenshot requested".into();
            }
            Action::View => {
                if orbit.distance > 2. {
                    orbit.distance = 1.35;
                    orbit.target = Vec3::new(0., 1.65, 0.);
                } else {
                    orbit.distance = 4.4;
                    orbit.target = Vec3::Y;
                }
            }
        }
        let ids = properties(&cat, &lab);
        if !ids.contains(&lab.property) {
            lab.property = ids[0];
        }
        lab.revision += 1;
    }
}
pub fn labels(
    cat: Res<Catalogue>,
    lab: Res<Lab>,
    stage: Res<Stage>,
    mut labels: Query<(&Label, &mut Text)>,
    mut buttons: Query<(&Action, &mut Node), With<Button>>,
) {
    if !lab.is_changed() && !stage.is_changed() {
        return;
    }
    if lab.is_changed() {
        for (action, mut node) in &mut buttons {
            if matches!(action, Action::Animation(_)) {
                node.display = if lab.original.is_some() {
                    Display::Flex
                } else {
                    Display::None
                };
            }
        }
    }
    let preset = &cat.presets[preset_index(&cat, &lab.look)];

    for (label, mut text) in &mut labels {
        text.0 = match label {
            Label::Combat | Label::Library => continue,
            Label::Pack => format!(
                "{}  ({}/{})",
                cat.packs[preset.pack].name,
                preset.pack + 1,
                cat.packs.len()
            ),
            Label::Preset => format!("{} | {}", preset.name, preset.species),
            Label::Slot => {
                let covered = if !cat.slot_is_visible(&lab.look, lab.slot) {
                    " (covered)"
                } else {
                    ""
                };
                format!("{} | {}{covered}", lab.slot, cat.slots[&lab.slot])
            }
            Label::Part => lab
                .look
                .parts
                .get(&lab.slot)
                .map_or("Hidden".into(), |id| cat.parts[id].name.clone()),
            Label::Property => {
                let p = &cat.properties[lab.property];
                let rgb = cat.colour(&lab.look, lab.property);
                format!("{}\n#{:02X}{:02X}{:02X}", p.name, rgb[0], rgb[1], rgb[2])
            }
            Label::Body(i) => format!(
                "{}: {:.1}",
                ["Masculine / feminine", "Muscle", "Skinny / heavy"][*i],
                lab.look.body[*i]
            ),
            Label::Face(i) => format!(
                "{}: {:.1}",
                ["Smile", "Blink", "Jaw open"][*i],
                lab.look.face[*i]
            ),
            Label::Status => format!(
                "{}  |  {} parts | {} presets | {} meshes available",
                if stage.candidate.is_some() {
                    "Loading character..."
                } else {
                    &lab.status
                },
                lab.look.parts.len(),
                cat.presets.len(),
                cat.parts.len()
            ),
            Label::Scope => {
                if lab.all_packs {
                    "Browse all packs (mixing may need fitting)".into()
                } else {
                    "Browse parts from the current pack".into()
                }
            }
        };
    }
}
pub fn animation_label(
    lab: Res<Lab>,
    animation: Res<combat::Combat>,
    browser: Res<library::Browser>,
    mut labels: Query<(&Label, &mut Text)>,
) {
    if !lab.is_changed() && !animation.is_changed() && !browser.is_changed() {
        return;
    }
    for (label, mut text) in &mut labels {
        if matches!(label, Label::Library) {
            let value = if lab.original.is_some() {
                browser.label.as_str()
            } else {
                ""
            };
            if text.0 != value {
                value.clone_into(&mut text.0);
            }
            continue;
        }
        if !matches!(label, Label::Combat) {
            continue;
        }
        let value = if lab.original.is_some() {
            format!(
                "{}  |  {:.2}s{}",
                animation.label(),
                animation.time,
                if animation.paused { "  |  Paused" } else { "" }
            )
        } else {
            String::new()
        };
        if text.0 != value {
            text.0 = value;
        }
    }
}
#[allow(clippy::too_many_arguments)]
pub fn evidence(
    time: Res<Time>,
    mut last: Local<f64>,
    config: Res<Config>,
    lab: Res<Lab>,
    catalogue: Res<Catalogue>,
    mut stage: ResMut<Stage>,
    adapter: Res<RenderAdapterInfo>,
    buttons: Query<(&Action, &ComputedNode, &UiGlobalTransform)>,
    meshes: Query<(), With<CharacterMesh>>,
    weights: Query<(&MorphWeights, Option<&Name>)>,
    animation: Res<combat::Combat>,
    browser: Res<library::Browser>,
    props: Query<(&GlobalTransform, &InheritedVisibility, Option<&ChildOf>)>,
) {
    if time.elapsed_secs_f64() - *last < 0.25 {
        return;
    }
    *last = time.elapsed_secs_f64();
    stage.meshes = meshes.iter().count();
    let buttons:Vec<_>=buttons.iter().map(|(action,node,transform)|serde_json::json!({"action":format!("{action:?}"),"center":transform.translation.to_array(),"size":node.size().to_array()})).collect();
    let position = |entity: Option<Entity>| {
        let (transform, _, _) = props.get(entity?).ok()?;
        Some(transform.translation().to_array())
    };
    let sword = animation.sword.and_then(|e| props.get(e).ok());
    let weights_for = |target| {
        weights.iter().find_map(|(weights, name)| {
            name.filter(|name| name.as_str() == target)
                .map(|_| weights.weights())
        })
    };
    let muscle = catalogue.muscle_weight(&lab.look);
    let body_weights = serde_json::json!({
        "muscle": morph_weight("defaultBuff", &lab.look, muscle),
        "leg_muscle": morph_weight("orcLegMuscle", &lab.look, muscle),
        "elbow_volume": morph_weight("orcElbowVolume", &lab.look, muscle),
        "skinny": morph_weight("defaultSkinny", &lab.look, muscle),
        "heavy": morph_weight("defaultHeavy", &lab.look, muscle),
    });
    let value = serde_json::json!({"ready":stage.ready,"pending":stage.candidate.is_some(),"look":lab.look,"body_weights":body_weights,"revision":lab.revision,"meshes":stage.meshes,"morph_nodes":weights.iter().count(),"nonzero_morph_weights":weights.iter().flat_map(|(w,_)|w.weights()).filter(|w|**w>0.).count(),"polygon_torso_weights":weights_for("PolygonTorsoFit"),"shoulder_weights":[weights_for("SK_FANT_KNGT_01_29ASHL_HU01"),weights_for("SK_FANT_KNGT_01_30ASHR_HU01")],"status":lab.status,"animation":{"active":lab.original.is_some(),"clip":animation.label(),"seconds":animation.time,"paused":animation.paused,"completed":animation.completed,"visited":animation.visited,
    "sword":position(animation.sword),"wrist":position(animation.wrist),"socket":position(animation.socket),
    "root":position(animation.motion_root),"weapon_clip":browser.active_weapon_clip(),
    "sword_visible":sword.is_some_and(|(_, v, _)| v.get()),
    "sword_on_socket":sword.is_some_and(|(_, _, parent)| parent.map(ChildOf::parent) == animation.socket)},"slot":lab.slot,"property":lab.property,"buttons":buttons,"gpu":{"name":adapter.name,"backend":format!("{:?}",adapter.backend),"driver":adapter.driver,"driver_info":adapter.driver_info}});
    let pending = config.evidence.join("state.json.tmp");
    if let Err(error) = std::fs::write(&pending, serde_json::to_vec_pretty(&value).unwrap())
        .and_then(|()| std::fs::rename(pending, config.evidence.join("state.json")))
    {
        warn!("Evidence write: {error}");
    }
}
