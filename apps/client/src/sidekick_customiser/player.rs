use super::*;
use bevy::input::mouse::{AccumulatedMouseMotion, AccumulatedMouseScroll};
use theia_core::appearance::{Appearance, sidekick};

#[derive(Resource)]
pub(super) struct Game;

#[derive(Component)]
pub(crate) struct BackdropImage {
    original: Handle<Image>,
    covenant: Handle<Image>,
    dominion: Handle<Image>,
}

impl BackdropImage {
    pub(crate) fn new(images: &mut Assets<Image>, original: Handle<Image>) -> Self {
        Self {
            original,
            covenant: images.add(theme::sprites::decode(include_bytes!(
                "../../../../content/ui/frontend/covenant-high-capital-v1.png"
            ))),
            dominion: images.add(theme::sprites::decode(include_bytes!(
                "../../../../content/ui/frontend/dominion-high-capital-v1.png"
            ))),
        }
    }
}

pub(crate) fn spawn_game(root: &mut ChildSpawnerCommands, images: &mut Assets<Image>) {
    let covenant = images.add(theme::sprites::decode(include_bytes!(
        "../../../../content/ui/frontend/covenant-crest.png"
    )));
    let dominion = images.add(theme::sprites::decode(include_bytes!(
        "../../../../content/ui/frontend/dominion-crest.png"
    )));
    build_ui(root, CustomiserMode::Player, covenant, dominion, true);
}

#[derive(Deserialize)]
struct PlayerDefault {
    female: bool,
    parts: BTreeMap<u8, Option<String>>,
    colours: BTreeMap<u32, [u8; 3]>,
}

fn approved_defaults() -> &'static BTreeMap<String, PlayerDefault> {
    static DEFAULTS: std::sync::OnceLock<BTreeMap<String, PlayerDefault>> =
        std::sync::OnceLock::new();
    DEFAULTS.get_or_init(|| {
        serde_json::from_str(include_str!("player-defaults.json"))
            .expect("Approved Sidekick player defaults")
    })
}

pub(super) fn default_look(cat: &Catalogue, index: usize) -> Look {
    let mut look = CustomiserMode::Player.default_look(cat, index);
    let preset = &cat.presets[index];
    if let Some(approved) = approved_defaults().get(&preset.id) {
        look.body[0] = if approved.female { 1. } else { 0. };
        for (&slot, part) in &approved.parts {
            match part {
                Some(id)
                    if cat
                        .parts
                        .get(id)
                        .is_some_and(|part| part.packs.contains(&preset.pack)) =>
                {
                    look.parts.insert(slot, id.clone());
                }
                None => {
                    look.parts.remove(&slot);
                }
                _ => {}
            }
        }
        look.colours
            .extend(approved.colours.iter().map(|(&id, &rgb)| (id, rgb)));
    }
    let mut body = base_body(cat, preset);
    for (&slot, part) in preset.parts.range(TORSO_SLOT..=RIGHT_FOOT_SLOT) {
        body.entry(slot).or_insert_with(|| part.clone());
    }
    look.parts = standard_parts(&look, &body);
    look
}

pub(super) fn base_body(cat: &Catalogue, preset: &Preset) -> BTreeMap<u8, String> {
    let prefix = match preset.id.rsplit('/').next().unwrap() {
        "elf" | "vaelari" => "SK_ELVN_BASE_01_",
        "troll" | "vorrath" | "orc" => "SK_GOBL_BASE_01_",
        _ => "SK_HUMN_BASE_01_",
    };
    let mut body = BTreeMap::new();
    for (id, part) in &cat.parts {
        if matches!(part.slot, 10..=21 | BODY_WRAP_SLOT)
            && part.packs.contains(&preset.pack)
            && part.name.starts_with(prefix)
        {
            body.entry(part.slot).or_insert_with(|| id.clone());
        }
    }
    body
}

pub(super) fn apply_wrap(cat: &Catalogue, look: &mut Look) {
    let preset = cat
        .presets
        .iter()
        .position(|preset| preset.id == look.preset)
        .unwrap();
    let part = base_body(cat, &cat.presets[preset]).remove(&BODY_WRAP_SLOT);
    look.parts.remove(&BODY_WRAP_SLOT);
    if BodySex::from_blend(look.body[0]) == BodySex::Female
        && let Some(part) = part
    {
        look.parts.insert(BODY_WRAP_SLOT, part);
    }
}

pub(crate) fn encode(cat: &Catalogue, look: &Look) -> Result<Appearance, &'static str> {
    let race = sidekick::races()
        .iter()
        .position(|race| race.preset == look.preset)
        .ok_or("Unknown Sidekick player race")?;
    let index = cat
        .presets
        .iter()
        .position(|preset| preset.id == look.preset)
        .ok_or("Missing Sidekick player preset")?;
    let baseline = default_look(cat, index);
    let mut choices = [0; sidekick::SLOTS.len()];
    for (index, slot) in sidekick::SLOTS.into_iter().enumerate() {
        let part = look.parts.get(&slot);
        if part != baseline.parts.get(&slot) {
            let part = part.ok_or("The selected part is required")?;
            choices[index] = 1 + sidekick::parts(race, slot)
                .binary_search(part)
                .map_err(|_| "That part is unavailable for players")?
                as u8;
        }
    }
    let mut swatches = Vec::new();
    for &id in sidekick::palette() {
        let Some(colour) = look.colours.get(&id) else {
            continue;
        };
        if baseline.colours.get(&id) == Some(colour) {
            continue;
        }
        let index = CustomiserMode::Player
            .swatches(&look.preset, id)
            .iter()
            .position(|&swatch| swatch_rgb(swatch) == *colour)
            .ok_or("That colour is outside the player palette")?;
        swatches.push((id, index as u8));
    }
    Ok(Appearance::from_sidekick(sidekick::Look::new(
        race as u8,
        BodySex::from_blend(look.body[0]) == BodySex::Female,
        choices,
        swatches,
    )?))
}

pub(crate) fn decode(cat: &Catalogue, selected: sidekick::Look) -> Result<Look, String> {
    let race = &sidekick::races()[selected.race()];
    let index = cat
        .presets
        .iter()
        .position(|preset| preset.id == race.preset)
        .ok_or("Sidekick player preset is unavailable")?;
    let mut look = default_look(cat, index);
    look.body[0] = if selected.female() { 1. } else { 0. };
    apply_wrap(cat, &mut look);
    for (slot, choice) in sidekick::SLOTS.into_iter().zip(selected.part_choices()) {
        if let Some(index) = choice.checked_sub(1) {
            let id = &sidekick::parts(selected.race(), slot)[usize::from(index)];
            let part = cat
                .parts
                .get(id)
                .ok_or("Sidekick player part is unavailable")?;
            if part.slot != slot || !CustomiserMode::Player.allows_part(part) {
                return Err("Sidekick part is outside the player wardrobe".into());
            }
            look.parts.insert(slot, id.clone());
        }
    }
    // Linked skin cells are encoded individually so an explicit ear or nose colour survives.
    for (id, swatch) in selected.swatches() {
        let palette = CustomiserMode::Player.swatches(&look.preset, id);
        look.colours
            .insert(id, swatch_rgb(palette[usize::from(swatch)]));
    }
    cat.validate(&look)?;
    Ok(look)
}

pub(crate) fn install_game(app: &mut App) {
    let cat = app.world().resource::<Catalogue>();
    let index = cat
        .presets
        .iter()
        .position(|preset| preset.id == sidekick::races()[0].preset)
        .unwrap();
    let look = default_look(cat, index);
    let pixels = cat.palette(&look);
    let (image, material) = crate::sidekick_avatar::material(app.world_mut(), pixels);
    app.insert_resource(Game)
        .insert_resource(CustomiserMode::Player)
        .insert_resource(Config {
            assets: Default::default(),
            save: Default::default(),
            evidence: Default::default(),
            customiser: true,
        })
        .insert_resource(Lab::player(look))
        .insert_resource(crate::sidekick_lab::Palette::player(image, material))
        .insert_resource(full_frame())
        .init_resource::<Stage>()
        .init_resource::<Wardrobe>()
        .add_observer(activate)
        .add_observer(scroll_focused_part)
        .add_systems(
            Update,
            (
                (on_create, orbit_game, race_choices, options, sync).chain(),
                (sync_panel_visibility, sync_option_scrollbar),
                crate::sidekick_lab::apply_palette,
            )
                .run_if(crate::frontend::creating)
                .after(crate::frontend::MenuUpdate)
                .before(crate::frontend::PreviewUpdate),
        )
        .add_systems(Update, backdrop.after(crate::frontend::MenuUpdate));
    thumbnails::install(app);
}

fn full_frame() -> Orbit {
    Orbit {
        yaw: 0.12,
        pitch: 0.,
        distance: 3.05,
        target: Vec3::new(0., 1.04, 0.),
    }
}

fn on_create(
    mut entered: Local<u64>,
    menu: Res<crate::frontend::Menu>,
    cat: Res<Catalogue>,
    mut lab: ResMut<Lab>,
    mut orbit: ResMut<Orbit>,
    mut wardrobe: ResMut<Wardrobe>,
) {
    let serial = menu.creation_serial();
    if *entered == serial {
        return;
    }
    *entered = serial;
    let index = cat
        .presets
        .iter()
        .position(|preset| preset.id == sidekick::races()[0].preset)
        .unwrap();
    lab.look = default_look(&cat, index);
    lab.preview_parts = None;
    lab.slot = BODY_WRAP_SLOT;
    lab.revision += 1;
    *orbit = full_frame();
    *wardrobe = Wardrobe {
        changed: wardrobe.changed + 1,
        ..default()
    };
}

fn backdrop(
    menu: Res<crate::frontend::Menu>,
    cat: Res<Catalogue>,
    lab: Res<Lab>,
    mut images: Query<(&BackdropImage, &mut ImageNode)>,
) {
    for (backdrop, mut image) in &mut images {
        let target = if crate::frontend::is_creating(&menu) {
            match cat
                .races
                .iter()
                .find(|race| race.preset == lab.look.preset)
                .unwrap()
                .faction
            {
                Faction::Covenant => &backdrop.covenant,
                Faction::Dominion => &backdrop.dominion,
            }
        } else {
            &backdrop.original
        };
        if image.image != *target {
            image.image = target.clone();
        }
    }
}

fn orbit_game(
    window: Single<&Window>,
    buttons: Res<ButtonInput<MouseButton>>,
    motion: Res<AccumulatedMouseMotion>,
    scroll: Res<AccumulatedMouseScroll>,
    mut orbit: ResMut<Orbit>,
) {
    if window.cursor_position().is_some_and(|position| {
        position.x > window.width() * 0.26
            && position.x < window.width() * 0.73
            && position.y < window.height() - 80.
    }) {
        if buttons.pressed(MouseButton::Right) {
            orbit.yaw -= motion.delta.x * 0.01;
        }
        if scroll.delta.y != 0. {
            orbit.distance = (orbit.distance * (1. - scroll.delta.y * 0.08)).clamp(1.05, 7.);
        }
    }
}
