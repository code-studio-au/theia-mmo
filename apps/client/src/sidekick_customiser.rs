//! Offline Sidekick wardrobe, using the game client's native UI theme.
mod player;
mod thumbnails;
pub(crate) use player::{BackdropImage, decode, encode, install_game, spawn_game};

use crate::{
    sidekick_lab::{
        Config, Lab, Orbit, Stage,
        model::{
            Catalogue, Faction, HEAD_ATTACHMENT_SLOT, HEAD_SLOT, LEFT_EAR_SLOT, Look, Part, Preset,
            RIGHT_EAR_SLOT,
        },
    },
    ui_theme::{self as theme, CREAM, GOLD, Panel, Selected, Style},
};
use bevy::{
    camera::{ClearColorConfig, visibility::RenderLayers},
    input_focus::{
        FocusCause, FocusGained,
        tab_navigation::{TabGroup, TabIndex, TabNavigationPlugin},
    },
    picking::{Pickable, events::PointerScroll, hover::Hovered},
    prelude::*,
    ui_widgets::{
        Activate, Button, ControlOrientation, ScrollArea, ScrollIntoView, Scrollbar,
        ScrollbarThumb, Slider, SliderPrecision, SliderRange, SliderStep, SliderThumb, SliderValue,
        TrackClick, ValueChange,
    },
};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

#[derive(Clone, Copy, Component, Debug, PartialEq, Eq)]
enum Action {
    Faction(Faction),
    Race(usize),
    Category(usize),
    Sex(BodySex),
    Slot(u8),
    Part(usize),
    Remove,
    ResetPart,
    Property(i32),
    Swatch(usize),
    ResetColour,
    ResetLook,
    Save,
    Load,
    Focus,
    View(Preview),
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Preview {
    Armoured,
    Standard,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum BodySex {
    Male,
    Female,
}

impl BodySex {
    fn from_blend(blend: f32) -> Self {
        if blend >= 0.5 {
            Self::Female
        } else {
            Self::Male
        }
    }

    fn blend(self) -> f32 {
        match self {
            Self::Male => 0.,
            Self::Female => 1.,
        }
    }
}

#[derive(Clone, Copy, PartialEq, Eq, Resource)]
enum CustomiserMode {
    Player,
    Editor,
}

impl CustomiserMode {
    fn prepare_look(self, look: &mut Look, preset: &Preset, cat: &Catalogue) {
        if self == Self::Editor {
            return;
        }
        let build = match preset.id.as_str() {
            "THEIA/Customiser/human" => [0.36, 0.03],
            "THEIA/Customiser/dwarf" => [1., 0.1],
            "THEIA/Customiser/elf" => [0., 0.],
            "THEIA/Customiser/troll" | "THEIA/Customiser/vorrath" => [1., -0.29],
            "THEIA/Customiser/orc" => [0.5, 0.],
            "THEIA/Customiser/halfling" => [0.04, -1.],
            "THEIA/Customiser/vaelari" => [0.39, -1.],
            _ => [preset.body[1], preset.body[2]],
        };
        look.body[0] = BodySex::from_blend(look.body[0]).blend();
        look.body[1..].copy_from_slice(&build);
        for slot in HEADWEAR_SLOTS.iter().chain(ACCESSORY_SLOTS) {
            look.parts.remove(slot);
        }
        for slot in PLAYER_FIXED_SLOTS {
            look.parts.remove(&slot);
            if let Some(part) = preset.parts.get(&slot) {
                look.parts.insert(slot, part.clone());
            }
        }
        for slot in [
            LEFT_EAR_SLOT,
            RIGHT_EAR_SLOT,
            LEFT_LEG_SLOT,
            RIGHT_LEG_SLOT,
            LEFT_FOOT_SLOT,
            RIGHT_FOOT_SLOT,
            LEFT_SHOULDER_SLOT,
            RIGHT_SHOULDER_SLOT,
            LEFT_KNEE_SLOT,
            RIGHT_KNEE_SLOT,
            NOSE_SLOT,
        ] {
            let retired = look
                .parts
                .get(&slot)
                .and_then(|id| cat.parts.get(id))
                .is_some_and(|part| !self.allows_part(part));
            if !retired {
                continue;
            }
            look.parts.remove(&slot);
            // The three stock presets used the retired Apocalypse Outlaw 01 nose.
            let replacement = match (slot, preset.id.as_str()) {
                (NOSE_SLOT, "THEIA/Customiser/human") => Some("human/a5fa709bc45e2addfd60dee5"),
                (NOSE_SLOT, "THEIA/Customiser/dwarf") => Some("dwarf/9a3bfb5db8f6f50918cef404"),
                (NOSE_SLOT, "THEIA/Customiser/halfling") => {
                    Some("halfling/7087011ed4885dde622e4021")
                }
                _ => preset.parts.get(&slot).map(String::as_str),
            };
            if let Some(id) = replacement.filter(|id| {
                cat.parts
                    .get(*id)
                    .is_some_and(|part| part.packs.contains(&preset.pack) && self.allows_part(part))
            }) {
                look.parts.insert(slot, id.into());
            }
        }
        // Older Player looks could save a missing body part.
        for (&slot, part) in preset.parts.range(TORSO_SLOT..=RIGHT_FOOT_SLOT) {
            look.parts.entry(slot).or_insert_with(|| part.clone());
        }
        // Both saved Troll looks use these teeth with their default head.
        if matches!(
            preset.id.as_str(),
            "THEIA/Customiser/troll" | "THEIA/Customiser/vorrath"
        ) && let Some((id, _)) = cat.parts.iter().find(|(_, part)| {
            part.slot == TEETH_SLOT
                && part.packs.contains(&preset.pack)
                && part.name == "SK_GOBL_BASE_02_36TETH_GO01"
        }) {
            look.parts.insert(TEETH_SLOT, id.clone());
        }
    }

    fn default_look(self, cat: &Catalogue, index: usize) -> Look {
        let mut look = cat.look(index);
        self.prepare_look(&mut look, &cat.presets[index], cat);
        if let Some(tone) = self.default_skin_colour(&look.preset, 1) {
            set_colour(&mut look, 1, tone);
        }
        look
    }

    fn swatches(self, preset: &str, property: u32) -> &'static [u32; 8] {
        if self == Self::Editor {
            return &EDITOR_SWATCHES;
        }
        match property {
            1..=3 | 6..=14 | 38 | 39 | 1009 => skin_swatches(preset).unwrap_or(&ARMOUR_SWATCHES),
            4 | 5 | 15 | 18 | 19 => &LIP_SWATCHES,
            16 | 17 | 20 | 21 | 28 | 29 | 40 | 41 | 180 | 181 => &IVORY_SWATCHES,
            22..=27 => &EYE_SWATCHES,
            30..=37 | 1008 => &HAIR_SWATCHES,
            160..=165 | 1005..=1007 => &METAL_SWATCHES,
            _ => &ARMOUR_SWATCHES,
        }
    }

    fn default_skin_colour(self, preset: &str, property: u32) -> Option<[u8; 3]> {
        // Skin 02 and 03 keep the preset's authored supplementary colours.
        if self == Self::Player && matches!(property, 1 | 6 | 7 | 14) {
            skin_swatches(preset).map(|palette| swatch_rgb(palette[3]))
        } else {
            None
        }
    }

    fn edits_slot(self, slot: u8) -> bool {
        self == Self::Editor
            || !(PLAYER_FIXED_SLOTS.contains(&slot) || Self::omits_player_slot(slot))
    }

    fn omits_player_slot(slot: u8) -> bool {
        HEADWEAR_SLOTS.contains(&slot) || ACCESSORY_SLOTS.contains(&slot)
    }

    fn allows_part(self, part: &Part) -> bool {
        self == Self::Editor
            || match part.slot {
                LEFT_LEG_SLOT | RIGHT_LEG_SLOT => !RETIRED_PLAYER_LEG_PREFIXES
                    .iter()
                    .any(|prefix| part.name.starts_with(prefix)),
                LEFT_FOOT_SLOT | RIGHT_FOOT_SLOT => !RETIRED_PLAYER_FOOT_PREFIXES
                    .iter()
                    .any(|prefix| part.name.starts_with(prefix)),
                LEFT_SHOULDER_SLOT | RIGHT_SHOULDER_SLOT => !RETIRED_PLAYER_SHOULDER_PREFIXES
                    .iter()
                    .any(|prefix| part.name.starts_with(prefix)),
                LEFT_KNEE_SLOT | RIGHT_KNEE_SLOT => {
                    !(part.name.starts_with("SK_SCFI_CIVL_")
                        || part.name.starts_with("SK_SCFI_SOLD_"))
                }
                LEFT_EAR_SLOT | RIGHT_EAR_SLOT => !part.name.starts_with("SK_APOC_OUTL_03_"),
                NOSE_SLOT => !RETIRED_PLAYER_NOSE_PREFIXES
                    .iter()
                    .any(|prefix| part.name.starts_with(prefix)),
                _ => !Self::omits_player_slot(part.slot),
            }
    }

    fn category_slots(self, category: usize) -> &'static [u8] {
        match (self, category) {
            (Self::Editor, 0) => &[BODY_WRAP_SLOT],
            (Self::Player, 2) => &[5, 6, 3, 4, LEFT_EAR_SLOT, RIGHT_EAR_SLOT, NOSE_SLOT],
            (Self::Player, HEADWEAR_CATEGORY | ACCESSORIES_CATEGORY) => &[],
            _ => CATEGORIES[category].1,
        }
    }
}

const TORSO_SLOT: u8 = 10;
const LEFT_LEG_SLOT: u8 = 18;
const RIGHT_LEG_SLOT: u8 = 19;
const LEFT_FOOT_SLOT: u8 = 20;
const RIGHT_FOOT_SLOT: u8 = 21;
const FACE_ATTACHMENT_SLOT: u8 = 23;
const BACK_ATTACHMENT_SLOT: u8 = 24;
const FRONT_BELT_SLOT: u8 = 25;
const BACK_BELT_SLOT: u8 = 26;
const NOSE_SLOT: u8 = 35;
const RETIRED_PLAYER_NOSE_PREFIXES: &[&str] = &[
    "SK_APOC_OUTL_01_",
    "SK_APOC_OUTL_02_",
    "SK_APOC_OUTL_04_",
    "SK_APOC_OUTL_06_",
    "SK_APOC_OUTL_07_",
    "SK_APOC_OUTL_08_",
    "SK_APOC_OUTL_09_",
    "SK_APOC_OUTL_10_",
    "SK_PIRT_CAPT_01_",
    "SK_PIRT_CAPT_02_",
    "SK_PIRT_CAPT_05_",
    "SK_PIRT_CAPT_06_",
    "SK_PIRT_CAPT_07_",
    "SK_PIRT_CAPT_08_",
    "SK_PIRT_CAPT_09_",
    "SK_SCFI_SOLD_01_",
    "SK_SCFI_SOLD_02_",
    "SK_SCFI_SOLD_03_",
    "SK_SCFI_SOLD_04_",
    "SK_SCFI_SOLD_05_",
    "SK_SCFI_SOLD_07_",
    "SK_SCFI_SOLD_08_",
    "SK_SCFI_SOLD_09_",
];
const LEFT_SHOULDER_SLOT: u8 = 29;
const RIGHT_SHOULDER_SLOT: u8 = 30;
const LEFT_KNEE_SLOT: u8 = 33;
const RIGHT_KNEE_SLOT: u8 = 34;
const RETIRED_PLAYER_LEG_PREFIXES: &[&str] = &[
    "SK_MDRN_THUG_09_",
    "SK_SCFI_CIVL_02_",
    "SK_SCFI_CIVL_09_",
    "SK_SCFI_SOLD_01_",
    "SK_SCFI_SOLD_02_",
    "SK_SCFI_SOLD_03_",
    "SK_SCFI_SOLD_04_",
    "SK_SCFI_SOLD_06_",
    "SK_SCFI_SOLD_09_",
    "SK_SCFI_SOLD_10_",
];
const RETIRED_PLAYER_FOOT_PREFIXES: &[&str] = &[
    "SK_SCFI_SOLD_",
    "SK_MDRN_POLC_",
    "SK_MDRN_THUG_",
    "SK_MDRN_CIVL_01_",
    "SK_MDRN_CIVL_02_",
    "SK_MDRN_CIVL_03_",
    "SK_MDRN_CIVL_06_",
    "SK_MDRN_CIVL_08_",
    "SK_MDRN_CIVL_09_",
    "SK_MDRN_CIVL_11_",
    "SK_MDRN_CIVL_12_",
    "SK_MDRN_CIVL_13_",
    "SK_MDRN_CIVL_14_",
];
const RETIRED_PLAYER_SHOULDER_PREFIXES: &[&str] = &[
    "SK_APOC_OUTL_04_",
    "SK_APOC_OUTL_05_",
    "SK_ELVN_WARR_03_",
    "SK_FANT_SORC_01_",
    "SK_FANT_SORC_04_",
    "SK_MDRN_CIVL_01_",
    "SK_MDRN_CIVL_02_",
    "SK_MDRN_POLC_02_",
    "SK_PIRT_CAPT_",
    "SK_SCFI_CIVL_01_",
    "SK_SCFI_CIVL_03_",
    "SK_SCFI_CIVL_10_",
    "SK_SCFI_SOLD_03_",
    "SK_SCFI_SOLD_04_",
    "SK_SCFI_SOLD_05_",
    "SK_SCFI_SOLD_06_",
    "SK_SCFI_SOLD_07_",
    "SK_VIKG_WARR_03_",
];
const TEETH_SLOT: u8 = 36;
const TONGUE_SLOT: u8 = 37;
const BODY_WRAP_SLOT: u8 = 38;
const PLAYER_FIXED_SLOTS: [u8; 4] = [HEAD_SLOT, TEETH_SLOT, TONGUE_SLOT, BODY_WRAP_SLOT];
const OUTFIT_CATEGORY: usize = 3;
const HEADWEAR_CATEGORY: usize = 6;
const ACCESSORIES_CATEGORY: usize = 7;
const HEADWEAR_SLOTS: &[u8] = &[HEAD_ATTACHMENT_SLOT, FACE_ATTACHMENT_SLOT];
const ACCESSORY_SLOTS: &[u8] = &[
    BACK_ATTACHMENT_SLOT,
    FRONT_BELT_SLOT,
    BACK_BELT_SLOT,
    27,
    28,
];
const CATEGORIES: [(&str, &[u8]); 8] = [
    ("Body", &[]),
    ("Hair", &[2, 9]),
    (
        "Face",
        &[
            HEAD_SLOT,
            5,
            6,
            NOSE_SLOT,
            3,
            4,
            LEFT_EAR_SLOT,
            RIGHT_EAR_SLOT,
            TEETH_SLOT,
            TONGUE_SLOT,
        ],
    ),
    ("Outfit", &[TORSO_SLOT, 17]),
    (
        "Arms",
        &[
            11,
            12,
            13,
            14,
            15,
            16,
            LEFT_SHOULDER_SLOT,
            RIGHT_SHOULDER_SLOT,
            31,
            32,
        ],
    ),
    (
        "Legs",
        &[
            LEFT_LEG_SLOT,
            RIGHT_LEG_SLOT,
            LEFT_FOOT_SLOT,
            RIGHT_FOOT_SLOT,
            LEFT_KNEE_SLOT,
            RIGHT_KNEE_SLOT,
        ],
    ),
    ("Headwear", HEADWEAR_SLOTS),
    ("Accessories", ACCESSORY_SLOTS),
];
fn skin_swatches(preset: &str) -> Option<&'static [u32; 8]> {
    match preset {
        "THEIA/Customiser/human" => Some(&[
            0xF2D3BA, 0xDCAC8A, 0xBB8763, 0x8F644A, 0x79513B, 0x61402F, 0x493124, 0x34231D,
        ]),
        "THEIA/Customiser/dwarf" => Some(&[
            0xF0C5A3, 0xE6AA7D, 0xD89A67, 0xC68957, 0xA76A44, 0x885436, 0x69412E, 0x503228,
        ]),
        "THEIA/Customiser/elf" => Some(&[
            0xF8E1CF, 0xF2CDB3, 0xE9BD9D, 0xE0B18B, 0xC4956E, 0xA67B57, 0x8C654B, 0x704F3D,
        ]),
        "THEIA/Customiser/troll" => Some(&[
            0xB4B1A6, 0xA09E92, 0x8F8D80, 0x7D7B71, 0x6E6C62, 0x5F5E55, 0x504F49, 0x41413D,
        ]),
        "THEIA/Customiser/orc" => Some(&[
            0xA6B478, 0x8D9B62, 0x738754, 0x587445, 0x50663E, 0x455738, 0x3A4831, 0x2F3A29,
        ]),
        "THEIA/Customiser/halfling" => Some(&[
            0xF7DACC, 0xF0C6B3, 0xE6B6A1, 0xDAA693, 0xC58E74, 0xAB765A, 0x8D5E48, 0x704939,
        ]),
        "THEIA/Customiser/vaelari" => Some(&[
            0xC5A287, 0xAD876C, 0x987357, 0x856144, 0x74523C, 0x634533, 0x52392B, 0x402D25,
        ]),
        "THEIA/Customiser/vorrath" => Some(&[
            0x7D828D, 0x686D7A, 0x535864, 0x41444C, 0x3A3D46, 0x32363F, 0x2B2E38, 0x242631,
        ]),
        _ => None,
    }
}

const EDITOR_SWATCHES: [u32; 8] = [
    0xE0B18B, 0x8E6144, 0x523325, 0x4C7346, 0x87313D, 0x2A5289, 0xB89344, 0x2E2B31,
];

const HAIR_SWATCHES: [u32; 8] = [
    0x252226, 0x3C2C27, 0x584034, 0x7E5037, 0x985B3E, 0xC2A171, 0x8C8580, 0xD1C8BA,
];
const EYE_SWATCHES: [u32; 8] = [
    0x39281F, 0x654733, 0x81653D, 0x887144, 0x5B6E4B, 0x536F7D, 0x727C82, 0x88837B,
];
const IVORY_SWATCHES: [u32; 8] = [
    0xE5DBC7, 0xD7CFBB, 0xD1C1A5, 0xBFB49D, 0xB6AF9E, 0xA29987, 0x8F8677, 0x776E62,
];
const LIP_SWATCHES: [u32; 8] = [
    0xD4A198, 0xBE897F, 0xAA756C, 0x955F59, 0x7E514F, 0x684642, 0x59413C, 0x493635,
];
const ARMOUR_SWATCHES: [u32; 8] = [
    0xC3B599, 0x927650, 0x664B36, 0x733F42, 0x556648, 0x435A71, 0x63546D, 0x373639,
];
const METAL_SWATCHES: [u32; 8] = [
    0xB5B3AC, 0x92989C, 0x6E777C, 0x4F585E, 0x393D41, 0xAC935F, 0x8D6C48, 0x936849,
];

fn swatch_rgb(colour: u32) -> [u8; 3] {
    let [_, r, g, b] = colour.to_be_bytes();
    [r, g, b]
}

#[derive(Default, Resource)]
struct Wardrobe {
    category: usize,
    property: usize,
    changed: u64,
    full_frame: Option<(Vec3, f32)>,
    options: Vec<String>,
    drafts: BTreeMap<String, Look>,
    standard_bodies: BTreeMap<String, BTreeMap<u8, String>>,
    last_race: BTreeMap<Faction, usize>,
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct SavedWardrobe {
    schema: u32,
    active: String,
    looks: BTreeMap<String, Look>,
}

impl SavedWardrobe {
    fn read(
        path: &std::path::Path,
        cat: &Catalogue,
        mode: CustomiserMode,
    ) -> Result<Self, Box<dyn std::error::Error>> {
        let mut form: SavedWardrobe = serde_json::from_slice(&std::fs::read(path)?)?;
        if form.schema != 1 || !form.looks.contains_key(&form.active) {
            return Err("Invalid wardrobe save".into());
        }
        for (id, look) in &mut form.looks {
            if id != &look.preset {
                return Err("Saved race does not match its look".into());
            }
            let preset = cat
                .presets
                .iter()
                .find(|preset| preset.id == *id)
                .ok_or("Unknown source preset")?;
            mode.prepare_look(look, preset, cat);
            cat.migrate(look)?;
        }
        for preset in &cat.presets {
            if form.looks.contains_key(&preset.id) {
                continue;
            }
            // A save from before the split can seed the other branch of the same rig.
            if let Some(mut seed) = cat
                .presets
                .iter()
                .filter(|source| source.pack == preset.pack)
                .find_map(|source| form.looks.get(&source.id).cloned())
            {
                seed.preset.clone_from(&preset.id);
                mode.prepare_look(&mut seed, preset, cat);
                form.looks.insert(preset.id.clone(), seed);
            }
        }
        Ok(form)
    }
}

fn initialize_wardrobe(
    config: Res<Config>,
    mode: Res<CustomiserMode>,
    cat: Res<Catalogue>,
    mut lab: ResMut<Lab>,
    mut wardrobe: ResMut<Wardrobe>,
) {
    for race in &cat.races {
        let preset = cat.presets.iter().find(|p| p.id == race.preset).unwrap();
        wardrobe
            .standard_bodies
            .insert(race.preset.clone(), player::base_body(&cat, preset));
    }
    let preset = cat
        .presets
        .iter()
        .position(|p| p.id == lab.look.preset)
        .unwrap();
    lab.look = mode.default_look(&cat, preset);
    if !config.save.as_os_str().is_empty() && config.save.exists() {
        match SavedWardrobe::read(&config.save, &cat, *mode) {
            Ok(form) => {
                lab.look = form.looks[&form.active].clone();
                lab.revision += 1;
                wardrobe.drafts = form.looks;
            }
            Err(error) => lab.status = format!("Load failed · {error}"),
        }
    }
    lab.preview_parts = Some(standard_parts(
        &lab.look,
        &wardrobe.standard_bodies[&lab.look.preset],
    ));
}

fn standard_parts(look: &Look, body: &BTreeMap<u8, String>) -> BTreeMap<u8, String> {
    look.parts
        .iter()
        .filter(|(slot, _)| matches!(slot, 1..=9 | 35..=37))
        .chain(body.iter().filter(|(slot, _)| {
            **slot != BODY_WRAP_SLOT || BodySex::from_blend(look.body[0]) == BodySex::Female
        }))
        .map(|(&slot, id)| (slot, id.clone()))
        .collect()
}

#[derive(Component)]
struct OptionPane;
#[derive(Component)]
struct OptionControls;
#[derive(Component)]
struct OptionScrollbar;
#[derive(Component)]
struct PartPanel;
#[derive(Component)]
struct RaceChoices;
#[derive(Component)]
struct Summary;
#[derive(Component)]
struct ColourLabel;
#[derive(Component)]
struct ColourSample;
#[derive(Component)]
struct SwatchFill(usize);
#[derive(Component)]
struct Status;
#[derive(Component)]
struct Backdrop {
    covenant: Handle<Image>,
    dominion: Handle<Image>,
}
#[derive(Component, Clone, Copy, Debug)]
enum Control {
    Body(usize),
    Face(usize),
    Rgb(usize),
}
#[derive(Component)]
struct ControlLabel(Control, &'static str);
#[derive(Component)]
struct Thumb(Control);

pub(crate) fn install(app: &mut App) {
    install_mode(app, CustomiserMode::Player);
}

pub(crate) fn install_editor(app: &mut App) {
    install_mode(app, CustomiserMode::Editor);
}

fn install_mode(app: &mut App, mode: CustomiserMode) {
    app.insert_resource(mode);
    app.add_plugins(TabNavigationPlugin);
    theme::install(app);
    thumbnails::install(app);
    crate::fantasy_ui::load_typefaces(app);
    app.init_resource::<Wardrobe>()
        .add_observer(activate)
        .add_observer(slider_change)
        .add_observer(scroll_focused_part)
        .add_systems(Startup, (initialize_wardrobe, setup).chain())
        .add_systems(
            Update,
            (
                (race_choices, options, sync).chain(),
                (sync_backdrop, sync_panel_visibility, sync_option_scrollbar),
            ),
        )
        .add_systems(PostUpdate, evidence.after(bevy::ui::UiSystems::Layout));
}

fn panel() -> impl Bundle {
    (
        Panel,
        Node {
            flex_direction: FlexDirection::Column,
            padding: UiRect::all(px(16)),
            row_gap: px(8),
            ..default()
        },
        BackgroundColor(theme::PANEL),
    )
}

fn label(text: &str, size: f32, color: Color) -> impl Bundle {
    (
        Text::new(text),
        TextFont::from_font_size(size),
        TextColor(color),
        Pickable::IGNORE,
    )
}

fn button(parent: &mut ChildSpawnerCommands, title: &str, action: Action, style: Style) {
    parent
        .spawn((
            Button,
            action,
            style,
            Hovered::default(),
            TabIndex(0),
            Node {
                min_height: px(32),
                max_height: px(43),
                min_width: px(44),
                flex_shrink: 0.,
                flex_grow: 1.,
                padding: UiRect::axes(px(8), px(5)),
                align_items: AlignItems::Center,
                justify_content: JustifyContent::Center,
                ..default()
            },
        ))
        .with_child(label(title, 14., CREAM));
}

fn faction_tab(
    parent: &mut ChildSpawnerCommands,
    faction: Faction,
    crest: Handle<Image>,
    width: f32,
    height: f32,
) {
    parent
        .spawn((
            Button,
            Action::Faction(faction),
            Style::Tab,
            Hovered::default(),
            TabIndex(0),
            Node {
                min_height: px(112),
                flex_direction: FlexDirection::Column,
                align_items: AlignItems::Center,
                justify_content: JustifyContent::Center,
                row_gap: px(8),
                ..default()
            },
        ))
        .with_children(|tab| {
            tab.spawn((
                ImageNode::new(crest),
                Node {
                    width: px(width),
                    height: px(height),
                    flex_shrink: 0.,
                    ..default()
                },
                Pickable::IGNORE,
            ));
            tab.spawn(label(faction.label(), 16., CREAM));
        });
}

fn grid() -> Node {
    Node {
        display: Display::Grid,
        grid_template_columns: RepeatedGridTrack::flex(2, 1.),
        column_gap: px(6),
        row_gap: px(6),
        flex_shrink: 0.,
        ..default()
    }
}

fn row() -> Node {
    Node {
        column_gap: px(6),
        flex_shrink: 0.,
        ..default()
    }
}

fn slider(
    parent: &mut ChildSpawnerCommands,
    caption: &'static str,
    control: Control,
    range: (f32, f32),
) {
    let rgb = matches!(control, Control::Rgb(_));
    let (step, precision) = if rgb { (1., 0) } else { (0.05, 2) };
    parent
        .spawn(Node {
            flex_direction: if rgb {
                FlexDirection::Row
            } else {
                FlexDirection::Column
            },
            align_items: if rgb {
                AlignItems::Center
            } else {
                AlignItems::Stretch
            },
            column_gap: px(8),
            row_gap: px(6),
            flex_shrink: 0.,
            ..default()
        })
        .with_children(|group| {
            group.spawn((
                ControlLabel(control, caption),
                label(caption, 13., CREAM),
                Node {
                    width: if rgb { px(74) } else { Val::Auto },
                    flex_shrink: 0.,
                    ..default()
                },
            ));
            group
                .spawn((
                    control,
                    Slider {
                        track_click: TrackClick::Snap,
                        ..default()
                    },
                    SliderRange::new(range.0, range.1),
                    SliderValue(range.0),
                    SliderStep(step),
                    SliderPrecision(precision),
                    Hovered::default(),
                    TabIndex(0),
                    Node {
                        height: px(22),
                        width: if rgb { Val::Auto } else { percent(100) },
                        flex_grow: if rgb { 1. } else { 0. },
                        align_items: AlignItems::Center,
                        flex_shrink: 0.,
                        ..default()
                    },
                ))
                .with_children(|track| {
                    track.spawn((
                        theme::Sprite("slider.track"),
                        Pickable::IGNORE,
                        Node {
                            width: percent(100),
                            height: px(12),
                            ..default()
                        },
                    ));
                    track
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
                            Thumb(control),
                            SliderThumb,
                            theme::Sprite("slider.thumb"),
                            Pickable::IGNORE,
                            Node {
                                position_type: PositionType::Absolute,
                                width: px(16),
                                height: px(22),
                                ..default()
                            },
                        ));
                });
        });
}

fn setup(mut commands: Commands, mut images: ResMut<Assets<Image>>, mode: Res<CustomiserMode>) {
    let covenant_capital = images.add(theme::sprites::decode(include_bytes!(
        "../../../content/ui/frontend/covenant-high-capital-v1.png"
    )));
    let dominion_capital = images.add(theme::sprites::decode(include_bytes!(
        "../../../content/ui/frontend/dominion-high-capital-v1.png"
    )));
    let covenant = images.add(theme::sprites::decode(include_bytes!(
        "../../../content/ui/frontend/covenant-crest.png"
    )));
    let dominion = images.add(theme::sprites::decode(include_bytes!(
        "../../../content/ui/frontend/dominion-crest.png"
    )));
    commands.spawn((
        Camera2d,
        Camera {
            order: -1,
            clear_color: ClearColorConfig::Default,
            ..default()
        },
        RenderLayers::layer(1),
    ));
    commands.spawn((
        Backdrop {
            covenant: covenant_capital.clone(),
            dominion: dominion_capital,
        },
        RenderLayers::layer(1),
        Sprite {
            image: covenant_capital,
            ..default()
        },
    ));
    commands
        .spawn((TabGroup::new(0), wardrobe_node(), Pickable::IGNORE))
        .with_children(|root| build_ui(root, *mode, covenant, dominion, false));
}

fn wardrobe_node() -> Node {
    Node {
        width: percent(100),
        height: percent(100),
        ..default()
    }
}

fn build_ui(
    root: &mut ChildSpawnerCommands,
    mode: CustomiserMode,
    covenant: Handle<Image>,
    dominion: Handle<Image>,
    in_game: bool,
) {
    root.spawn((
        theme::Plate,
        Node {
            position_type: PositionType::Absolute,
            top: px(18),
            left: percent(29),
            right: percent(29),
            height: px(58),
            align_items: AlignItems::Center,
            justify_content: JustifyContent::Center,
            ..default()
        },
        Pickable::IGNORE,
    ))
    .with_child(label(
        if mode == CustomiserMode::Editor {
            "Character Editor"
        } else {
            "Character Customisation"
        },
        27.,
        GOLD,
    ));
    root.spawn(panel())
        .insert(Node {
            position_type: PositionType::Absolute,
            left: percent(2),
            top: px(24),
            width: percent(23),
            bottom: px(84),
            flex_direction: FlexDirection::Column,
            padding: UiRect::all(px(16)),
            row_gap: px(7),
            overflow: Overflow::scroll_y(),
            ..default()
        })
        .insert(ScrollPosition::default())
        .observe(wheel)
        .with_children(|left| {
            theme::heading(left, "Faction");
            left.spawn(grid()).with_children(|factions| {
                faction_tab(factions, Faction::Covenant, covenant, 52.15, 64.);
                faction_tab(factions, Faction::Dominion, dominion, 61., 61.);
            });
            theme::heading(left, "Race");
            left.spawn((grid(), RaceChoices));
            theme::heading(left, "Body");
            left.spawn(row()).with_children(|choices| {
                button(choices, "Male", Action::Sex(BodySex::Male), Style::Tab);
                button(choices, "Female", Action::Sex(BodySex::Female), Style::Tab);
                let label = if mode == CustomiserMode::Editor {
                    "Skin / wrap"
                } else {
                    "Skin colour"
                };
                button(choices, label, Action::Category(0), Style::Tab);
            });
            if mode == CustomiserMode::Editor {
                slider(left, "Masculine / Feminine", Control::Body(0), (0., 1.));
                slider(left, "Muscle", Control::Body(1), (0., 1.));
                slider(left, "Skinny / Heavy", Control::Body(2), (-1., 1.));
            }
            theme::heading(left, "Appearance");
            left.spawn(grid()).with_children(|nav| {
                for (i, (name, _)) in CATEGORIES.iter().enumerate().skip(1) {
                    if !mode.category_slots(i).is_empty() {
                        button(nav, name, Action::Category(i), Style::Tab);
                    }
                }
            });
            theme::heading(left, "Colours");
            left.spawn(row()).with_children(|r| {
                button(r, "−", Action::Property(-1), Style::Secondary);
                r.spawn((
                    ColourSample,
                    Node {
                        width: px(34),
                        height: px(28),
                        align_self: AlignSelf::Center,
                        ..default()
                    },
                    BackgroundColor(Color::WHITE),
                    Pickable::IGNORE,
                ));
                r.spawn((
                    ColourLabel,
                    label("", 13., CREAM),
                    Node {
                        flex_grow: 2.,
                        align_self: AlignSelf::Center,
                        ..default()
                    },
                ));
                button(r, "+", Action::Property(1), Style::Secondary);
            });
            left.spawn(Node {
                display: Display::Grid,
                grid_template_columns: RepeatedGridTrack::flex(8, 1.),
                column_gap: px(4),
                flex_shrink: 0.,
                ..default()
            })
            .with_children(|swatches| {
                for (index, colour) in EDITOR_SWATCHES.into_iter().enumerate() {
                    let [r, g, b] = swatch_rgb(colour);
                    swatches
                        .spawn((
                            Button,
                            Action::Swatch(index),
                            Style::Slot,
                            Hovered::default(),
                            TabIndex(0),
                            BorderColor::all(GOLD),
                            Node {
                                height: px(26),
                                border: UiRect::all(px(1)),
                                ..default()
                            },
                        ))
                        .with_child((
                            SwatchFill(index),
                            Node {
                                width: percent(100),
                                height: percent(100),
                                ..default()
                            },
                            BackgroundColor(Color::srgb_u8(r, g, b)),
                            Pickable::IGNORE,
                        ));
                }
            });
            if mode == CustomiserMode::Editor {
                for (channel, caption) in ["Red", "Green", "Blue"].into_iter().enumerate() {
                    slider(left, caption, Control::Rgb(channel), (0., 255.));
                }
            }
            button(left, "Reset colour", Action::ResetColour, Style::Secondary);
        });
    root.spawn(panel())
        .insert(PartPanel)
        .insert(Node {
            display: if mode == CustomiserMode::Player {
                Display::None
            } else {
                Display::Flex
            },
            position_type: PositionType::Absolute,
            right: percent(2),
            top: px(24),
            width: percent(25),
            bottom: px(84),
            flex_direction: FlexDirection::Column,
            padding: UiRect::all(px(16)),
            row_gap: px(8),
            ..default()
        })
        .with_children(|right| {
            right.spawn((Summary, label("", 25., GOLD)));
            right.spawn((
                OptionControls,
                Node {
                    flex_direction: FlexDirection::Column,
                    row_gap: px(6),
                    flex_shrink: 0.,
                    ..default()
                },
            ));
            right
                .spawn(Node {
                    flex_grow: 1.,
                    min_height: px(0),
                    column_gap: px(6),
                    ..default()
                })
                .with_children(|list| {
                    let area = list
                        .spawn((
                            OptionPane,
                            ScrollArea,
                            Node {
                                flex_grow: 1.,
                                min_width: px(0),
                                flex_direction: FlexDirection::Column,
                                row_gap: px(6),
                                overflow: Overflow::scroll_y(),
                                ..default()
                            },
                        ))
                        .id();
                    list.spawn((
                        OptionScrollbar,
                        Scrollbar::new(area, ControlOrientation::Vertical, 28.),
                        Visibility::Hidden,
                        Node {
                            width: px(10),
                            flex_shrink: 0.,
                            border_radius: BorderRadius::all(px(5)),
                            ..default()
                        },
                        BackgroundColor(Color::srgb(0.025, 0.05, 0.07)),
                    ))
                    .with_child((
                        ScrollbarThumb {
                            border_radius: BorderRadius::all(px(5)),
                            ..default()
                        },
                        BackgroundColor(GOLD),
                    ));
                });
            let (label, action) = match mode {
                CustomiserMode::Player => ("Reset Part", Action::ResetPart),
                CustomiserMode::Editor => ("Remove selected part", Action::Remove),
            };
            button(right, label, action, Style::Secondary);
        });
    root.spawn((
        Panel,
        Node {
            position_type: PositionType::Absolute,
            bottom: px(16),
            left: percent(2),
            right: percent(2),
            height: px(if in_game { 70. } else { 52. }),
            padding: UiRect::axes(px(10), px(6)),
            column_gap: px(8),
            align_items: AlignItems::Center,
            ..default()
        },
    ))
    .with_children(|footer| {
        button(footer, "Face / Full", Action::Focus, Style::Secondary);
        if in_game {
            crate::frontend::sidekick_creation_footer(footer);
            return;
        }
        button(
            footer,
            "View with armour",
            Action::View(Preview::Armoured),
            Style::Secondary,
        );
        button(
            footer,
            "Standard",
            Action::View(Preview::Standard),
            Style::Secondary,
        );
        footer.spawn((
            Status,
            label("", 14., CREAM),
            Node {
                flex_grow: 4.,
                align_self: AlignSelf::Center,
                ..default()
            },
        ));
        if mode == CustomiserMode::Editor {
            button(footer, "Reset look", Action::ResetLook, Style::Secondary);
            button(footer, "Load look", Action::Load, Style::Secondary);
            button(footer, "Save look", Action::Save, Style::Primary);
        }
    });
}

fn race_choices(
    mut commands: Commands,
    cat: Res<Catalogue>,
    lab: Res<Lab>,
    grid: Single<Entity, With<RaceChoices>>,
    mut previous: Local<Option<Faction>>,
) {
    let faction = cat
        .races
        .iter()
        .find(|race| race.preset == lab.look.preset)
        .unwrap()
        .faction;
    if *previous == Some(faction) {
        return;
    }
    *previous = Some(faction);
    commands
        .entity(*grid)
        .despawn_related::<Children>()
        .with_children(|choices| {
            for (index, race) in cat
                .races
                .iter()
                .enumerate()
                .filter(|(_, race)| race.faction == faction)
            {
                button(choices, &race.name, Action::Race(index), Style::Tab);
            }
        });
}

fn sync_backdrop(
    window: Single<&Window>,
    cat: Res<Catalogue>,
    lab: Res<Lab>,
    images: Res<Assets<Image>>,
    backdrop: Single<(&Backdrop, &mut Sprite)>,
) {
    let faction = cat
        .races
        .iter()
        .find(|race| race.preset == lab.look.preset)
        .unwrap()
        .faction;
    let (backdrop, mut sprite) = backdrop.into_inner();
    let image = match faction {
        Faction::Covenant => &backdrop.covenant,
        Faction::Dominion => &backdrop.dominion,
    };
    if sprite.image != *image {
        sprite.image = image.clone();
    }
    let Some(image) = images.get(image) else {
        return;
    };
    let window_size = Vec2::new(window.width(), window.height());
    let image_size = image.size_f32();
    let size = image_size * (window_size / image_size).max_element();
    if sprite.custom_size != Some(size) {
        sprite.custom_size = Some(size);
    }
}

fn wheel(mut event: On<PointerScroll>, mut panes: Query<(&ComputedNode, &mut ScrollPosition)>) {
    let Ok((node, mut scroll)) = panes.get_mut(event.entity) else {
        return;
    };
    event.propagate(false);
    let unit = if event.unit == bevy::input::mouse::MouseScrollUnit::Line {
        44.
    } else {
        1.
    };
    let max = ((node.content_size().y - node.size().y) * node.inverse_scale_factor()).max(0.);
    scroll.y = (scroll.y - event.y * unit).clamp(0., max);
}

fn scroll_focused_part(event: On<FocusGained>, actions: Query<&Action>, mut commands: Commands) {
    if event.cause == FocusCause::Navigated
        && matches!(actions.get(event.entity), Ok(Action::Part(_)))
    {
        commands.trigger(ScrollIntoView {
            entity: event.entity,
        });
    }
}

fn sync_option_scrollbar(
    pane: Single<&ComputedNode, With<OptionPane>>,
    mut track: Single<&mut Visibility, With<OptionScrollbar>>,
) {
    let visibility = if pane.size().min_element() > 0. && pane.content_size().y > pane.size().y + 1.
    {
        Visibility::Inherited
    } else {
        Visibility::Hidden
    };
    if **track != visibility {
        **track = visibility;
    }
}

fn part_sort_label(name: &str) -> String {
    if let Some(polygon) = name.strip_prefix("Chr_") {
        return polygon.replace('_', " ");
    }
    // Keep the original variant number while omitting the skin and slot codes.
    let fields: Vec<_> = name.trim_start_matches("SK_").split('_').collect();
    if fields.len() < 5 {
        return name.into();
    }
    let words = fields[..fields.len() - 3]
        .iter()
        .map(|word| match *word {
            "HUMN" => "Human",
            "ELVN" => "Elven",
            "GOBL" => "Troll",
            "VIKG" => "Viking",
            "FANT" => "Fantasy",
            "KNGT" => "Knight",
            "WARR" => "Warrior",
            "BASE" => "Base",
            "FTR" => "Fighter",
            other => other,
        })
        .collect::<Vec<_>>()
        .join(" ");
    format!("{words} {}", fields[fields.len() - 3])
}

#[allow(clippy::too_many_arguments)]
fn options(
    mut commands: Commands,
    mode: Res<CustomiserMode>,
    cat: Res<Catalogue>,
    lab: Res<Lab>,
    mut wardrobe: ResMut<Wardrobe>,
    game: Option<Res<player::Game>>,
    mut last: Local<Option<u64>>,
    pane: Single<(Entity, &mut ScrollPosition), With<OptionPane>>,
    controls: Single<Entity, With<OptionControls>>,
) {
    if *last == Some(wardrobe.changed) {
        return;
    }
    *last = Some(wardrobe.changed);
    let category = wardrobe.category;
    let slots = mode.category_slots(category);
    let pack = cat
        .presets
        .iter()
        .find(|p| p.id == lab.look.preset)
        .unwrap()
        .pack;
    let game_choices = game.as_ref().and_then(|_| {
        theia_core::appearance::sidekick::races()
            .iter()
            .position(|race| race.preset == lab.look.preset)
            .map(|index| theia_core::appearance::sidekick::parts(index, lab.slot))
    });
    let mut choices: Vec<_> = cat
        .parts
        .iter()
        .filter(|(id, p)| {
            game_choices.is_none_or(|choices| choices.binary_search(id).is_ok())
                && p.slot == lab.slot
                && slots.contains(&p.slot)
                && p.packs.contains(&pack)
                && !p.hidden_in_wardrobe
                && mode.allows_part(p)
        })
        .map(|(id, part)| (part_sort_label(&part.name), id))
        .collect();
    choices.sort();
    wardrobe.options = choices.iter().map(|(_, id)| (*id).clone()).collect();
    let (pane, mut position) = pane.into_inner();
    position.y = 0.;
    commands
        .entity(*controls)
        .despawn_related::<Children>()
        .with_children(|controls| {
            if category == 0 && *mode == CustomiserMode::Player {
                return;
            }
            if category == 2 && *mode == CustomiserMode::Editor {
                for (i, name) in ["Smile", "Blink", "Jaw open"].into_iter().enumerate() {
                    slider(controls, name, Control::Face(i), (0., 1.));
                }
            }
            controls.spawn(grid()).with_children(|slots_row| {
                for &slot in slots {
                    button(
                        slots_row,
                        friendly_slot(slot),
                        Action::Slot(slot),
                        Style::Secondary,
                    );
                }
            });
        });
    commands
        .entity(pane)
        .despawn_related::<Children>()
        .with_children(|pane| {
            if choices.is_empty() {
                pane.spawn(label("No parts available", 14., CREAM));
            }
            pane.spawn(grid()).with_children(|tiles| {
                for (i, (_, id)) in choices.iter().enumerate() {
                    tiles
                        .spawn((
                            Button,
                            Action::Part(i),
                            Style::Slot,
                            Hovered::default(),
                            TabIndex(0),
                            Node {
                                min_width: px(0),
                                padding: UiRect::all(px(5)),
                                flex_direction: FlexDirection::Column,
                                align_items: AlignItems::Center,
                                row_gap: px(4),
                                ..default()
                            },
                        ))
                        .with_children(|tile| {
                            tile.spawn((
                                thumbnails::PartImage::new(i, id),
                                ImageNode::default(),
                                Node {
                                    width: percent(100),
                                    aspect_ratio: Some(1.),
                                    ..default()
                                },
                                Pickable::IGNORE,
                            ));
                            tile.spawn(label(&format!("Outfit {}", i + 1), 13., CREAM));
                        });
                }
            });
        });
}

fn friendly_slot(slot: u8) -> &'static str {
    match slot {
        1 => "Head",
        2 => "Hair",
        3 => "Left brow",
        4 => "Right brow",
        5 => "Left eye",
        6 => "Right eye",
        LEFT_EAR_SLOT => "Left ear",
        RIGHT_EAR_SLOT => "Right ear",
        9 => "Facial hair",
        10 => "Torso",
        11 => "Left upper arm",
        12 => "Right upper arm",
        13 => "Left forearm",
        14 => "Right forearm",
        15 => "Left hand",
        16 => "Right hand",
        17 => "Hips",
        LEFT_LEG_SLOT => "Left leg",
        RIGHT_LEG_SLOT => "Right leg",
        LEFT_FOOT_SLOT => "Left foot",
        RIGHT_FOOT_SLOT => "Right foot",
        HEAD_ATTACHMENT_SLOT => "Head covering",
        FACE_ATTACHMENT_SLOT => "Face attachment",
        BACK_ATTACHMENT_SLOT => "Back",
        FRONT_BELT_SLOT => "Front belt",
        BACK_BELT_SLOT => "Back belt",
        27 => "Left hip",
        28 => "Right hip",
        LEFT_SHOULDER_SLOT => "Left shoulder",
        RIGHT_SHOULDER_SLOT => "Right shoulder",
        31 => "Left elbow",
        32 => "Right elbow",
        LEFT_KNEE_SLOT => "Left knee",
        RIGHT_KNEE_SLOT => "Right knee",
        NOSE_SLOT => "Nose",
        TEETH_SLOT => "Teeth",
        TONGUE_SLOT => "Tongue",
        BODY_WRAP_SLOT => "Body wrap",
        _ => "Part",
    }
}

fn centre_face(cat: &Catalogue, lab: &Lab, orbit: &mut Orbit) {
    let race = cat
        .races
        .iter()
        .find(|r| r.preset == lab.look.preset)
        .unwrap();
    orbit.target = Vec3::Y * (race.height * 0.91 - 0.10);
}

fn colour_choices(cat: &Catalogue, lab: &Lab, category: usize) -> Vec<usize> {
    let part = lab.look.parts.get(&lab.slot).map(|id| &cat.parts[id]);
    let used: Vec<_> = cat
        .properties
        .iter()
        .enumerate()
        .filter(|(_, p)| {
            if category == 0 {
                return matches!(p.id, 1..=3);
            }
            part.is_some_and(|part| part.colour_ids.contains(&p.id))
        })
        .map(|(i, _)| i)
        .collect();
    if used.is_empty() { vec![0] } else { used }
}

fn linked_colour_ids(id: &u32) -> &[u32] {
    // Skin 01, left ear, right ear, and nose use separate Sidekick palette cells.
    if *id == 1 {
        &[1, 6, 7, 14]
    } else {
        std::slice::from_ref(id)
    }
}

fn is_clothing_colour(id: u32) -> bool {
    matches!(id, 42..=999)
}

fn matches_part_option(cat: &Catalogue, equipped: Option<&String>, option: &str) -> bool {
    equipped.is_some_and(|id| {
        id == option
            || (cat.parts[id].hidden_in_wardrobe && cat.parts[id].name == cat.parts[option].name)
    })
}

fn set_colour(look: &mut Look, id: u32, rgb: [u8; 3]) {
    for &id in linked_colour_ids(&id) {
        look.colours.insert(id, rgb);
    }
}

#[allow(clippy::too_many_arguments)]
fn activate(
    event: On<Activate>,
    actions: Query<&Action>,
    mode: Res<CustomiserMode>,
    cat: Res<Catalogue>,
    config: Res<Config>,
    stage: Res<Stage>,
    game: Option<Res<player::Game>>,
    mut wardrobe: ResMut<Wardrobe>,
    mut lab: ResMut<Lab>,
    mut orbit: ResMut<Orbit>,
) {
    let Ok(action) = actions.get(event.entity) else {
        return;
    };
    let preset = cat
        .presets
        .iter()
        .position(|p| p.id == lab.look.preset)
        .unwrap();
    match *action {
        Action::Faction(_) | Action::Race(_) => {
            let current = lab.look.preset.clone();
            let current_index = cat
                .races
                .iter()
                .position(|race| race.preset == current)
                .unwrap();
            let faction = cat.races[current_index].faction;
            let index = match *action {
                Action::Faction(selected) if selected != faction => wardrobe
                    .last_race
                    .get(&selected)
                    .copied()
                    .unwrap_or_else(|| {
                        cat.races
                            .iter()
                            .position(|race| race.faction == selected)
                            .unwrap()
                    }),
                Action::Race(index) if cat.races[index].faction == faction => index,
                _ => return,
            };
            let target = &cat.races[index];
            if current == target.preset {
                return;
            }
            wardrobe.last_race.insert(faction, current_index);
            wardrobe.drafts.insert(current, lab.look.clone());
            lab.look = wardrobe
                .drafts
                .get(&target.preset)
                .cloned()
                .unwrap_or_else(|| {
                    let index = cat
                        .presets
                        .iter()
                        .position(|p| p.id == target.preset)
                        .unwrap();
                    if game.is_some() {
                        player::default_look(&cat, index)
                    } else {
                        mode.default_look(&cat, index)
                    }
                });
            wardrobe.changed += 1;
            if wardrobe.full_frame.is_some() {
                centre_face(&cat, &lab, &mut orbit);
            }
        }
        Action::Category(index) => {
            wardrobe.category = index;
            lab.slot = mode
                .category_slots(index)
                .first()
                .copied()
                .unwrap_or(BODY_WRAP_SLOT);
            wardrobe.changed += 1;
            if index >= OUTFIT_CATEGORY {
                lab.preview_parts = None;
            }
        }
        Action::Sex(sex) => {
            lab.look.body[0] = sex.blend();
            if game.is_some() {
                player::apply_wrap(&cat, &mut lab.look);
            }
        }
        Action::Slot(slot) => {
            lab.slot = slot;
            wardrobe.changed += 1;
        }
        Action::Part(index) => {
            let slot = lab.slot;
            if mode.edits_slot(slot)
                && let Some(id) = wardrobe.options.get(index)
                && cat.parts[id].slot == slot
                && mode.allows_part(&cat.parts[id])
            {
                if !matches_part_option(&cat, lab.look.parts.get(&slot), id) {
                    lab.look.parts.insert(slot, id.clone());
                }
                if slot == BODY_WRAP_SLOT {
                    lab.preview_parts = None;
                }
            }
        }
        Action::Remove => {
            let slot = lab.slot;
            if *mode == CustomiserMode::Editor && lab.look.parts.len() > 1 {
                lab.look.parts.remove(&slot);
                if slot == BODY_WRAP_SLOT {
                    lab.preview_parts = None;
                }
            }
        }
        Action::ResetPart => {
            let slot = lab.slot;
            if *mode == CustomiserMode::Player && mode.edits_slot(slot) {
                let default = if game.is_some() {
                    player::default_look(&cat, preset)
                } else {
                    mode.default_look(&cat, preset)
                };
                if let Some(part) = default.parts.get(&slot) {
                    lab.look.parts.insert(slot, part.clone());
                } else if !(TORSO_SLOT..=RIGHT_FOOT_SLOT).contains(&slot) {
                    lab.look.parts.remove(&slot);
                }
            }
        }
        Action::Property(delta) => {
            let ids = colour_choices(&cat, &lab, wardrobe.category);
            let index = ids
                .iter()
                .position(|i| *i == wardrobe.property)
                .unwrap_or(0);
            wardrobe.property = ids[(index as i32 + delta).rem_euclid(ids.len() as i32) as usize];
        }
        Action::Swatch(index) => {
            let id = cat.properties[wardrobe.property].id;
            let palette = mode.swatches(&lab.look.preset, id);
            set_colour(&mut lab.look, id, swatch_rgb(palette[index]));
        }
        Action::ResetColour => {
            let property = cat.properties[wardrobe.property].id;
            if game.is_some() {
                let default = player::default_look(&cat, preset);
                for id in linked_colour_ids(&property) {
                    if let Some(rgb) = default.colours.get(id) {
                        lab.look.colours.insert(*id, *rgb);
                    } else {
                        lab.look.colours.remove(id);
                    }
                }
            } else if let Some(tone) = mode.default_skin_colour(&lab.look.preset, property) {
                set_colour(&mut lab.look, property, tone);
            } else {
                for id in linked_colour_ids(&property) {
                    if let Some(rgb) = cat.presets[preset].colours.get(id) {
                        lab.look.colours.insert(*id, *rgb);
                    } else {
                        lab.look.colours.remove(id);
                    }
                }
            }
        }
        Action::ResetLook => {
            lab.look = mode.default_look(&cat, preset);
        }
        Action::View(Preview::Armoured) => lab.preview_parts = None,
        Action::View(Preview::Standard) => {
            if wardrobe.category >= OUTFIT_CATEGORY {
                wardrobe.category = 0;
                lab.slot = BODY_WRAP_SLOT;
                wardrobe.changed += 1;
            }
            lab.preview_parts = Some(BTreeMap::new());
        }
        Action::Focus => {
            if let Some((target, distance)) = wardrobe.full_frame.take() {
                orbit.target = target;
                orbit.distance = distance;
            } else {
                wardrobe.full_frame = Some((orbit.target, orbit.distance));
                centre_face(&cat, &lab, &mut orbit);
                orbit.distance = 1.30;
            }
        }
        Action::Save => {
            let result = (|| -> Result<(), Box<dyn std::error::Error>> {
                if !stage.ready {
                    return Err("Wait for the preview to finish loading".into());
                }
                let mut looks = wardrobe.drafts.clone();
                looks.insert(lab.look.preset.clone(), lab.look.clone());
                for (index, preset) in cat.presets.iter().enumerate() {
                    looks
                        .entry(preset.id.clone())
                        .or_insert_with(|| mode.default_look(&cat, index));
                }
                for look in looks.values() {
                    cat.validate(look)?;
                }
                if let Some(parent) = config.save.parent() {
                    std::fs::create_dir_all(parent)?;
                }
                let form = SavedWardrobe {
                    schema: 1,
                    active: lab.look.preset.clone(),
                    looks,
                };
                let temp = config.save.with_extension("json.tmp");
                std::fs::write(&temp, serde_json::to_vec_pretty(&form)?)?;
                std::fs::rename(temp, &config.save)?;
                Ok(())
            })();
            lab.status = result.map_or_else(
                |e| format!("Save failed · {e}"),
                |()| "Looks saved locally".into(),
            );
        }
        Action::Load => {
            let result = SavedWardrobe::read(&config.save, &cat, *mode);
            match result {
                Ok(form) => {
                    lab.look = form
                        .looks
                        .get(&lab.look.preset)
                        .unwrap_or(&form.looks[&form.active])
                        .clone();
                    wardrobe.drafts = form.looks;
                    wardrobe.changed += 1;
                    if wardrobe.full_frame.is_some() {
                        centre_face(&cat, &lab, &mut orbit);
                    }
                    lab.status = "Saved looks loaded".into();
                }
                Err(e) => lab.status = format!("Load failed · {e}"),
            }
        }
    }
    if lab.preview_parts.is_some() {
        lab.preview_parts = Some(standard_parts(
            &lab.look,
            &wardrobe.standard_bodies[&lab.look.preset],
        ));
    }
    let choices = colour_choices(&cat, &lab, wardrobe.category);
    let torso = lab.slot == TORSO_SLOT;
    let selected_torso = torso
        && matches!(
            *action,
            Action::Category(_)
                | Action::Slot(_)
                | Action::Part(_)
                | Action::ResetPart
                | Action::Race(_)
                | Action::Faction(_)
                | Action::ResetLook
                | Action::Load
        );
    if !choices.contains(&wardrobe.property)
        || (selected_torso && !is_clothing_colour(cat.properties[wardrobe.property].id))
    {
        wardrobe.property = choices
            .iter()
            .copied()
            .find(|&index| torso && is_clothing_colour(cat.properties[index].id))
            .unwrap_or(choices[0]);
    }
    lab.revision += 1;
}

fn slider_change(
    event: On<ValueChange<f32>>,
    sliders: Query<&Control>,
    mode: Res<CustomiserMode>,
    wardrobe: Res<Wardrobe>,
    cat: Res<Catalogue>,
    mut lab: ResMut<Lab>,
) {
    let Ok(control) = sliders.get(event.source) else {
        return;
    };
    let value = event.value;
    if !value.is_finite() {
        return;
    }
    match *control {
        Control::Body(i) if *mode == CustomiserMode::Editor => {
            lab.look.body[i] = value.clamp(if i == 2 { -1. } else { 0. }, 1.);
            if i == 0 && lab.preview_parts.is_some() {
                lab.preview_parts = Some(standard_parts(
                    &lab.look,
                    &wardrobe.standard_bodies[&lab.look.preset],
                ));
            }
        }
        Control::Face(i) if *mode == CustomiserMode::Editor => {
            lab.look.face[i] = value.clamp(0., 1.);
        }
        Control::Rgb(i) if *mode == CustomiserMode::Editor => {
            let id = cat.properties[wardrobe.property].id;
            let mut rgb = cat.colour(&lab.look, wardrobe.property);
            rgb[i] = value.round().clamp(0., 255.) as u8;
            set_colour(&mut lab.look, id, rgb);
        }
        _ => return,
    }
    lab.revision += 1;
}

fn sync_panel_visibility(
    mode: Res<CustomiserMode>,
    wardrobe: Res<Wardrobe>,
    mut panel: Single<&mut Node, With<PartPanel>>,
) {
    let display = if wardrobe.category != 0 || *mode == CustomiserMode::Editor {
        Display::Flex
    } else {
        Display::None
    };
    if panel.display != display {
        panel.display = display;
    }
}

#[allow(clippy::too_many_arguments, clippy::type_complexity)]
fn sync(
    mut commands: Commands,
    mode: Res<CustomiserMode>,
    cat: Res<Catalogue>,
    lab: Res<Lab>,
    wardrobe: Res<Wardrobe>,
    buttons: Query<(Entity, &Action, Has<Selected>)>,
    sliders: Query<(Entity, &Control, &SliderValue)>,
    mut thumbs: Query<(&Thumb, &mut Node)>,
    mut texts: Query<
        (
            &mut Text,
            Has<Summary>,
            Has<ColourLabel>,
            Has<Status>,
            Option<&ControlLabel>,
        ),
        Or<(
            With<Summary>,
            With<ColourLabel>,
            With<Status>,
            With<ControlLabel>,
        )>,
    >,
    mut sample: Single<&mut BackgroundColor, With<ColourSample>>,
    mut swatches: Query<(&SwatchFill, &mut BackgroundColor), Without<ColourSample>>,
) {
    let rgb = cat.colour(&lab.look, wardrobe.property);
    let palette = mode.swatches(&lab.look.preset, cat.properties[wardrobe.property].id);
    for (fill, mut background) in &mut swatches {
        let [r, g, b] = swatch_rgb(palette[fill.0]);
        let colour = Color::srgb_u8(r, g, b);
        if background.0 != colour {
            background.0 = colour;
        }
    }
    let read = |control: Control| match control {
        Control::Body(i) => lab.look.body[i],
        Control::Face(i) => lab.look.face[i],
        Control::Rgb(i) => rgb[i] as f32,
    };
    let next = Color::srgb_u8(rgb[0], rgb[1], rgb[2]);
    if sample.0 != next {
        sample.0 = next;
    }
    for (entity, control, value) in &sliders {
        let next = read(*control);
        if value.0 != next {
            commands.entity(entity).insert(SliderValue(next));
        }
    }
    for (thumb, mut node) in &mut thumbs {
        let value = read(thumb.0);
        let position = percent(match thumb.0 {
            Control::Body(2) => (value + 1.) * 50.,
            Control::Rgb(_) => value * 100. / 255.,
            _ => value * 100.,
        });
        if node.left != position {
            node.left = position;
        }
    }
    for (mut text, summary, colour, status, control) in &mut texts {
        let next = if summary {
            let covered = if lab.slot == BODY_WRAP_SLOT || cat.slot_is_visible(&lab.look, lab.slot)
            {
                ""
            } else {
                " · Covered"
            };
            format!("{}{}", CATEGORIES[wardrobe.category].0, covered)
        } else if colour {
            format!(
                "{}\n#{:02X}{:02X}{:02X}",
                cat.properties[wardrobe.property].name, rgb[0], rgb[1], rgb[2]
            )
        } else if status {
            if lab.status.starts_with("Ready") {
                "Right-drag to rotate · Scroll to zoom".into()
            } else {
                lab.status.clone()
            }
        } else if let Some(&ControlLabel(kind, name)) = control {
            if matches!(kind, Control::Rgb(_)) {
                format!("{name}  {:.0}", read(kind))
            } else {
                format!("{name}  {:.2}", read(kind))
            }
        } else {
            continue;
        };
        if text.0 != next {
            text.0 = next;
        }
    }
    let faction = cat
        .races
        .iter()
        .find(|race| race.preset == lab.look.preset)
        .unwrap()
        .faction;
    for (entity, action, has) in &buttons {
        let selected = match *action {
            Action::Faction(value) => value == faction,
            Action::Race(i) => cat.races[i].preset == lab.look.preset,
            Action::Sex(sex) => sex == BodySex::from_blend(lab.look.body[0]),
            Action::Category(i) => i == wardrobe.category,
            Action::Slot(slot) => slot == lab.slot,
            Action::Part(i) => wardrobe
                .options
                .get(i)
                .is_some_and(|id| matches_part_option(&cat, lab.look.parts.get(&lab.slot), id)),
            Action::View(view) => (view == Preview::Standard) == lab.preview_parts.is_some(),
            _ => false,
        };
        if selected && !has {
            commands.entity(entity).insert(Selected);
        }
        if !selected && has {
            commands.entity(entity).remove::<Selected>();
        }
    }
}

pub(crate) fn loaded_thumbnails(world: &mut World) -> usize {
    world
        .query_filtered::<&ImageNode, With<thumbnails::PartImage>>()
        .iter(world)
        .filter(|image| image.image != bevy::image::TRANSPARENT_IMAGE_HANDLE)
        .count()
}

pub(crate) fn game_widgets(world: &mut World) -> Vec<(String, serde_json::Value)> {
    let scale = world.resource::<UiScale>().0;
    world
        .query::<(&Action, &ComputedNode, &bevy::ui::UiGlobalTransform)>()
        .iter(world)
        .filter(|(_, node, _)| node.size().min_element() > 0.)
        .map(|(action, node, transform)| {
            let factor = crate::fantasy_ui::window_factor(node, scale);
            let centre = transform.affine().translation * factor;
            let size = node.size() * factor * transform.affine().matrix2.x_axis.length();
            let origin = centre - size * 0.5;
            (
                format!("{action:?}"),
                serde_json::json!([origin.x, origin.y, size.x, size.y]),
            )
        })
        .collect()
}

#[allow(clippy::too_many_arguments)]
fn evidence(
    time: Res<Time>,
    mut last: Local<f64>,
    config: Res<Config>,
    lab: Res<Lab>,
    stage: Res<Stage>,
    wardrobe: Res<Wardrobe>,
    orbit: Res<Orbit>,
    buttons: Query<(&Action, &ComputedNode, &UiGlobalTransform)>,
    sliders: Query<(&Control, &ComputedNode, &UiGlobalTransform, &SliderValue)>,
    idle: Query<&AnimationPlayer, With<AnimationGraphHandle>>,
    scroll: Single<&ScrollPosition, With<OptionPane>>,
    thumbnails: Query<&ImageNode, With<thumbnails::PartImage>>,
) {
    if time.elapsed_secs_f64() - *last < 0.25 {
        return;
    }
    *last = time.elapsed_secs_f64();
    let point = |node: &ComputedNode, transform: &UiGlobalTransform| {
        [
            transform.translation.x,
            transform.translation.y,
            node.size().x,
            node.size().y,
        ]
    };
    let buttons: BTreeMap<_, _> = buttons
        .iter()
        .map(|(action, node, t)| (format!("{action:?}"), point(node, t)))
        .collect();
    let sliders: BTreeMap<_, _> = sliders
        .iter()
        .map(|(control, node, t, value)| (format!("{control:?}"), (point(node, t), value.0)))
        .collect();
    let state = serde_json::json!({
        "look":lab.look, "ready":stage.ready, "slot":lab.slot, "category":wardrobe.category,
        "standard":lab.preview_parts.is_some(),
        "preview_parts":lab.preview_parts.as_ref().unwrap_or(&lab.look.parts),
        "status":lab.status,"property":wardrobe.property,
        "buttons":buttons, "sliders":sliders, "option_count":wardrobe.options.len(),
        "option_scroll":scroll.y,
        "thumbnail_count":thumbnails.iter()
            .filter(|image| image.image != bevy::image::TRANSPARENT_IMAGE_HANDLE)
            .count(),
        "camera":{"target":orbit.target.to_array(),"distance":orbit.distance,
                  "yaw":orbit.yaw,"pitch":orbit.pitch,"face":wardrobe.full_frame.is_some()},
        "idle_time":idle.iter().find_map(|player| player.playing_animations().next()
                         .map(|(_, active)| active.seek_time())),
    });
    let path = config.evidence.join("customiser.json");
    let pending = path.with_extension("tmp");
    if std::fs::write(&pending, state.to_string()).is_ok() {
        let _ = std::fs::rename(pending, path);
    }
}
