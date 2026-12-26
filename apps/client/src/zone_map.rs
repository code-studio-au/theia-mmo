//! Whole-zone cartography. Immutable presentation data, no terrain requests or gameplay actions.
use bevy::{
    input::mouse::{MouseScrollUnit, MouseWheel},
    picking::hover::Hovered,
    prelude::*,
    text::FontSize,
    ui_widgets::{Activate, Button},
};
use serde::Deserialize;
use theia_core::quests::catalog::Alliance;
use theia_network::procedural::Source;
mod qualification;
mod regions;
pub(crate) use qualification::label_evidence;

const MAP_JSON: &[u8] = include_bytes!("../../../content/zones/millhaven/overview.json");
const MAP_PNG: &[u8] = include_bytes!("../../../content/zones/millhaven/overview.png");
const GOLD: Color = Color::srgb(0.88, 0.73, 0.42);
const PANEL: Color = crate::fantasy_ui::PANEL;

#[derive(Deserialize, Clone)]
#[serde(deny_unknown_fields)]
struct Landmark {
    name: String,
    description: String,
    xz: [f64; 2],
    major: bool,
    #[serde(default)]
    alliance: Option<Alliance>,
}

/// Use the committed journal so switching characters also changes the map.
/// Until admission, only public labels are available.
pub(crate) fn viewer(state: &theia_network::client::State) -> Option<Alliance> {
    Some(state.quest_journal.as_ref()?.journal.homeland()?.alliance())
}

fn visible_to(required: Option<Alliance>, viewer: Option<Alliance>) -> bool {
    required.is_none() || required == viewer
}

#[derive(Resource, Deserialize, Clone)]
#[serde(deny_unknown_fields)]
struct Data {
    schema: u32,
    title: String,
    terrain_identity: [u8; 32],
    #[serde(default)]
    local_chart_sha256: Option<[u8; 32]>,
    /// Starting elevation above the horizon. This only applies on map installation.
    #[serde(default)]
    entry_pitch_degrees: Option<f32>,
    bounds: [[f64; 2]; 2],
    north_positive_z: bool,
    landmarks: Vec<Landmark>,
    #[serde(default)]
    regions: Vec<regions::Region>,
}
const MAX_LANDMARKS: usize = 200;
impl Data {
    fn project(&self, xz: [f64; 2]) -> Option<Vec2> {
        if !(0..2)
            .all(|i| xz[i].is_finite() && (self.bounds[0][i]..=self.bounds[1][i]).contains(&xz[i]))
        {
            return None;
        }
        let x = (xz[0] - self.bounds[0][0]) / (self.bounds[1][0] - self.bounds[0][0]);
        let z = (xz[1] - self.bounds[0][1]) / (self.bounds[1][1] - self.bounds[0][1]);
        Some(Vec2::new(
            if self.north_positive_z { 1. - x } else { x } as f32,
            if self.north_positive_z { 1. - z } else { z } as f32,
        ))
    }
    fn valid(&self) -> bool {
        self.schema == 2
            && !self.title.is_empty()
            && self.title.len() <= 64
            // Keep the initial eye at or above the focus and out of steep
            // overhead views. Player controls retain the full orbit range.
            && self.entry_pitch_degrees.is_none_or(|pitch| (0.0..=60.0).contains(&pitch))
            && (1..=MAX_LANDMARKS).contains(&self.landmarks.len())
            // The default selection and distance reference are always public.
            && self.landmarks[0].alliance.is_none()
            && regions::valid(&self.regions)
            && (0..2).all(|i| {
                self.bounds[0][i].is_finite()
                    && self.bounds[1][i].is_finite()
                    && (1. ..=16000.).contains(&(self.bounds[1][i] - self.bounds[0][i]))
            })
            && self.landmarks.iter().all(|p| {
                !p.name.is_empty()
                    && p.name.len() <= 64
                    && p.description.len() <= 256
                    && self.project(p.xz).is_some()
            })
    }

    fn selection(&self, selected: usize, viewer: Option<Alliance>) -> usize {
        if self
            .landmarks
            .get(selected)
            .is_some_and(|l| visible_to(l.alliance, viewer))
        {
            selected
        } else {
            0
        }
    }

    fn region(&self, id: u8, viewer: Option<Alliance>) -> Option<&regions::Region> {
        self.regions
            .iter()
            .find(|r| r.id == id && visible_to(r.alliance, viewer))
    }
}
#[derive(Resource, Default)]
pub(crate) struct Ui {
    pub open: bool,
    pub closed_this_frame: bool,
    selected: usize,
}
pub(crate) fn blocks_pointer(ui: Option<&Ui>) -> bool {
    ui.is_some_and(|s| s.open || s.closed_this_frame)
}
pub(crate) fn north_positive_z(world: &World) -> bool {
    world
        .get_resource::<Data>()
        .is_some_and(|d| d.north_positive_z)
}

#[derive(Component)]
struct Root;
#[derive(Component)]
struct Surface;
#[derive(Component)]
struct Sidebar;
#[derive(Component)]
struct LandmarkList;
#[derive(Component)]
struct Player;
#[derive(Component)]
struct Pin(usize);
#[derive(Component)]
struct MapLabel(usize);
#[derive(Component)]
struct MapLabelText(usize);
#[derive(Component)]
struct Detail;
#[derive(Component)]
struct PositionText;
#[derive(Component, Clone, Copy)]
pub(crate) enum Control {
    Toggle,
    Close,
    Landmark(usize),
}

#[derive(Resource)]
struct MapImage(Image);
/// Optional road and roof detail at minimap scale, from the admitted chart only.
#[derive(Resource)]
pub(crate) struct LocalChart(Image);
pub(crate) fn cartography_pixel(
    world: &World,
    position: theia_core::coordinates::GlobalPosition,
) -> Option<[u8; 4]> {
    let data = world.get_resource::<Data>()?;
    let p = position.metres();
    let uv = data.project([p[0], p[2]])?;
    let image = if let Some(detail) = world.get_resource::<LocalChart>() {
        &detail.0
    } else {
        &world.get_resource::<MapImage>()?.0
    };
    let x = ((uv.x * image.width() as f32) as usize).min(image.width() as usize - 1);
    let y = ((uv.y * image.height() as f32) as usize).min(image.height() as usize - 1);
    let i = (y * image.width() as usize + x) * 4;
    image.data.as_ref()?.get(i..i + 4)?.try_into().ok()
}
fn decode_map(json: &[u8], png: &[u8]) -> Result<(Data, Image), String> {
    let data: Data = serde_json::from_slice(json).map_err(|e| e.to_string())?;
    if !data.valid() {
        return Err("Invalid cartography metadata".into());
    }
    Ok((data, decode_image(png)?))
}
fn decode_image(png: &[u8]) -> Result<Image, String> {
    if png.len() < 24 || &png[..8] != b"\x89PNG\r\n\x1a\n" {
        return Err("Invalid cartography metadata or PNG header".into());
    }
    let width = u32::from_be_bytes(png[16..20].try_into().unwrap());
    let height = u32::from_be_bytes(png[20..24].try_into().unwrap());
    if !(1..=2048).contains(&width) || !(1..=2048).contains(&height) {
        return Err("Cartography image exceeds 2048 pixels per axis".into());
    }
    let image = Image::from_buffer(
        png,
        bevy::image::ImageType::Extension("png"),
        bevy::image::CompressedImageFormats::NONE,
        true,
        bevy::image::ImageSampler::default(),
        bevy::asset::RenderAssetUsages::default(),
    )
    .map_err(|e| e.to_string())?;
    if image
        .data
        .as_ref()
        .is_none_or(|pixels| pixels.len() != width as usize * height as usize * 4)
    {
        return Err("Cartography must decode to RGBA8".into());
    }
    Ok(image)
}
fn local_map(path: &std::path::Path) -> Result<(Data, Image, Option<LocalChart>), String> {
    use std::io::Read;
    let read = |name: &str, limit: u64| -> Result<Vec<u8>, String> {
        let mut bytes = Vec::new();
        std::fs::File::open(path.join(name))
            .map_err(|e| e.to_string())?
            .take(limit + 1)
            .read_to_end(&mut bytes)
            .map_err(|e| e.to_string())?;
        if bytes.len() as u64 > limit {
            return Err("Cartography file exceeds byte budget".into());
        }
        Ok(bytes)
    };
    let (data, image) = decode_map(
        &read("overview.json", 65536)?,
        &read("overview.png", 8 * 1024 * 1024)?,
    )?;
    let detail = if let Some(digest) = data.local_chart_sha256 {
        let bytes = read("local.png", 8 * 1024 * 1024)?;
        if theia_network::terrain::sha256(&bytes) != digest {
            return Err("Local chart does not match the zone map".into());
        }
        Some(LocalChart(decode_image(&bytes)?))
    } else {
        None
    };
    Ok((data, image, detail))
}
pub(crate) struct Prepared {
    detail: Option<LocalChart>,
    data: Data,
    image: Image,
    mask: Option<regions::Mask>,
}

pub(crate) fn prepare(source: &Source, args: &mut Vec<String>) -> Result<Option<Prepared>, String> {
    let explicit = args.iter().position(|arg| arg == "--zone-map");
    let directory = if let Some(index) = explicit {
        args.remove(index);
        if index >= args.len()
            || args[index].starts_with("--")
            || args.iter().any(|arg| arg == "--zone-map")
        {
            return Err("Choose one directory with --zone-map".into());
        }
        Some(std::path::PathBuf::from(args.remove(index)))
    } else {
        std::env::var_os("THEIA_ZONE_MAP_DIRECTORY").map(std::path::PathBuf::from)
    };
    let Some(store) = source.saved() else {
        return if explicit.is_some() {
            Err("An explicit zone map requires saved terrain".into())
        } else {
            Ok(None)
        };
    };
    let loaded = if let Some(path) = &directory {
        local_map(path)
    } else {
        decode_map(MAP_JSON, MAP_PNG).map(|(data, image)| (data, image, None))
    };
    let (data, image, detail) = match loaded {
        Ok(value) => value,
        Err(error) if explicit.is_some() => return Err(error),
        Err(error) => {
            eprintln!("Zone map unavailable: {error}");
            return Ok(None);
        }
    };
    if store.identity() != data.terrain_identity || store.bounds() != data.bounds {
        return if explicit.is_some() {
            Err("Zone map does not match the saved terrain".into())
        } else {
            Ok(None)
        };
    }
    let mask = match directory {
        Some(path) => match regions::load(&path, &data) {
            Ok(mask) => mask,
            Err(error) if explicit.is_some() => return Err(error),
            Err(error) => {
                eprintln!("Zone boundaries unavailable: {error}");
                None
            }
        },
        None => None,
    };
    Ok(Some(Prepared {
        data,
        image,
        mask,
        detail,
    }))
}

pub(crate) fn install(
    app: &mut App,
    Prepared {
        data,
        image,
        mask,
        detail,
    }: Prepared,
) {
    if let Some(degrees) = data.entry_pitch_degrees {
        // Maps install before the default Orbit is initialized. Only adjust
        // pitch, preserving any configured yaw, movement direction and zoom.
        app.world_mut()
            .get_resource_or_init::<crate::camera::Orbit>()
            .pitch = degrees.to_radians();
    }
    if let Some(detail) = detail {
        app.insert_resource(detail);
    }
    if let Some(mask) = mask {
        app.insert_resource(mask);
    }
    crate::world_input::install_gestures(app);
    app.insert_resource(data)
        .insert_resource(MapImage(image))
        .init_resource::<Ui>()
        .add_systems(Startup, setup)
        .add_systems(
            PreUpdate,
            keyboard
                .after(bevy::input::InputSystems)
                .before(crate::fantasy_ui::settings::keyboard)
                .before(crate::camera::controls)
                .before(crate::input),
        )
        .add_observer(activate)
        .add_systems(Update, scroll_sidebar)
        .add_systems(PostUpdate, present.before(bevy::ui::UiSystems::Layout));
    qualification::install(app);
}
pub(crate) fn area_title(
    world: &World,
    position: theia_core::coordinates::GlobalPosition,
    viewer: Option<Alliance>,
) -> Option<&str> {
    let data = world.get_resource::<Data>()?;
    let p = position.metres();
    let uv = data.project([p[0], p[2]])?;
    world
        .get_resource::<regions::Mask>()
        .and_then(|mask| mask.at(uv))
        .and_then(|id| data.region(id, viewer))
        .map(|region| region.name.as_str())
        .or(Some(&data.title))
}

fn label(value: impl Into<String>, size: f32, color: Color) -> impl Bundle {
    (
        Text::new(value),
        TextFont {
            font_size: FontSize::Px(size),
            ..default()
        },
        TextColor(color),
        Pickable::IGNORE,
    )
}
fn button(control: Control, name: &str) -> impl Bundle {
    (
        control,
        Button,
        Hovered::default(),
        AccessibleLabel::new(name),
        Node {
            padding: UiRect::axes(px(10), px(7)),
            ..default()
        },
        BackgroundColor(Color::srgb(0.22, 0.18, 0.12)),
    )
}
fn arrow() -> Image {
    let mut rgba = vec![0; 24 * 24 * 4];
    for y in 2..22 {
        for x in 0..24 {
            let dx = (x as i32 - 12).abs();
            if dx <= y / 2 && (y < 16 || dx > y - 16) {
                let color = if dx >= y / 2 - 1 {
                    [30, 25, 18, 255]
                } else {
                    [255, 244, 185, 255]
                };
                let i = (y as usize * 24 + x) * 4;
                rgba[i..i + 4].copy_from_slice(&color);
            }
        }
    }
    Image::new(
        bevy::render::render_resource::Extent3d {
            width: 24,
            height: 24,
            depth_or_array_layers: 1,
        },
        bevy::render::render_resource::TextureDimension::D2,
        rgba,
        bevy::render::render_resource::TextureFormat::Rgba8UnormSrgb,
        bevy::asset::RenderAssetUsages::default(),
    )
}
fn setup(
    mut commands: Commands,
    data: Res<Data>,
    map_image: Res<MapImage>,
    mask: Option<Res<regions::Mask>>,
    mut images: ResMut<Assets<Image>>,
    skin: Option<Res<crate::fantasy_ui::Skin>>,
) {
    let terrain = images.add(map_image.0.clone());
    let overlay = mask
        .as_ref()
        .map(|mask| regions::setup(&mut commands, &mut images, mask));
    let player = images.add(arrow());
    if skin.is_none() {
        commands
            .spawn(button(Control::Toggle, "Open zone map [M]"))
            .insert((
                GlobalZIndex(31),
                Node {
                    position_type: PositionType::Absolute,
                    left: percent(50),
                    top: px(12),
                    margin: UiRect::left(px(-70)),
                    width: px(140),
                    height: px(32),
                    justify_content: JustifyContent::Center,
                    align_items: AlignItems::Center,
                    ..default()
                },
            ))
            .with_child(label("Zone map [M]", 15., GOLD));
    }
    commands
        .spawn((
            Root,
            crate::ui_theme::Panel,
            GlobalZIndex(200),
            Node {
                position_type: PositionType::Absolute,
                display: Display::None,
                padding: UiRect::all(px(16)),
                flex_direction: FlexDirection::Column,
                row_gap: px(10),
                ..default()
            },
            BackgroundColor(PANEL),
            Outline::new(px(2), px(-2), GOLD),
        ))
        .with_children(|root| {
            root.spawn((
                Node {
                    height: px(32),
                    justify_content: JustifyContent::SpaceBetween,
                    align_items: AlignItems::Center,
                    ..default()
                },
                Pickable::IGNORE,
            ))
            .with_children(|header| {
                header
                    .spawn((
                        crate::ui_theme::Plate,
                        Node {
                            min_width: px(280),
                            height: px(34),
                            padding: UiRect::axes(px(28), px(0)),
                            align_items: AlignItems::Center,
                            justify_content: JustifyContent::Center,
                            ..default()
                        },
                        Pickable::IGNORE,
                    ))
                    .with_child(label(
                        format!("World Map  ·  {}", data.title),
                        20.,
                        Color::WHITE,
                    ));
                header
                    .spawn((
                        button(Control::Close, "Close zone map [M / Esc]"),
                        crate::fantasy_ui::HeaderClose,
                    ))
                    .insert(Node {
                        width: px(34),
                        height: px(34),
                        ..default()
                    })
                    .with_child(label("×", 18., GOLD));
            });
            root.spawn((
                Node {
                    column_gap: px(16),
                    ..default()
                },
                Pickable::IGNORE,
            ))
            .with_children(|body| {
                body.spawn((
                    Surface,
                    Node {
                        position_type: PositionType::Relative,
                        overflow: Overflow::clip(),
                        flex_shrink: 0.,
                        ..default()
                    },
                    ImageNode::new(terrain),
                    Outline::new(px(1), px(0), GOLD),
                ))
                .with_children(|map| {
                    if let Some(overlay) = overlay {
                        map.spawn((
                            ImageNode::new(overlay),
                            Node {
                                position_type: PositionType::Absolute,
                                width: percent(100),
                                height: percent(100),
                                ..default()
                            },
                            Pickable::IGNORE,
                        ));
                        map.spawn((
                            regions::HoverLabel,
                            label("", 15., GOLD),
                            Node {
                                position_type: PositionType::Absolute,
                                left: px(12),
                                bottom: px(12),
                                padding: UiRect::all(px(6)),
                                ..default()
                            },
                            BackgroundColor(PANEL),
                        ));
                    }
                    map.spawn((
                        Node {
                            position_type: PositionType::Absolute,
                            left: px(10),
                            top: px(8),
                            padding: UiRect::all(px(5)),
                            ..default()
                        },
                        BackgroundColor(PANEL),
                    ))
                    .with_child(label("N", 16., GOLD));
                    for (i, landmark) in data.landmarks.iter().enumerate() {
                        map.spawn((
                            Pin(i),
                            Node {
                                position_type: PositionType::Absolute,
                                width: px(pin_width(i)),
                                height: px(22),
                                border_radius: BorderRadius::MAX,
                                justify_content: JustifyContent::Center,
                                align_items: AlignItems::Center,
                                ..default()
                            },
                            BackgroundColor(PANEL),
                            Outline::new(px(1), px(-1), GOLD),
                            Pickable::IGNORE,
                        ))
                        .with_child(label(
                            format!("{}", i + 1),
                            13.,
                            GOLD,
                        ));
                        if landmark.major {
                            map.spawn((
                                MapLabel(i),
                                Node {
                                    position_type: PositionType::Absolute,
                                    padding: UiRect::axes(px(4), px(2)),
                                    ..default()
                                },
                                BackgroundColor(Color::srgba(0.08, 0.06, 0.03, 0.8)),
                                Pickable::IGNORE,
                            ))
                            .with_child((
                                MapLabelText(i),
                                label(&landmark.name, 13., Color::srgb(1., 0.92, 0.72)),
                                TextLayout::no_wrap(),
                            ));
                        }
                    }
                    map.spawn((
                        Player,
                        Node {
                            position_type: PositionType::Absolute,
                            width: px(24),
                            height: px(24),
                            ..default()
                        },
                        ImageNode::new(player),
                        ZIndex(10),
                        Pickable::IGNORE,
                    ));
                });
                body.spawn((
                    Sidebar,
                    Node {
                        width: px(220),
                        flex_direction: FlexDirection::Column,
                        row_gap: px(3),
                        ..default()
                    },
                    Pickable::IGNORE,
                ))
                .with_children(|side| {
                    crate::ui_theme::heading(side, "Landmarks");
                    // Scroll only the rows. The selected location stays readable
                    // alongside its pin while browsing a long list of camps.
                    side.spawn((
                        LandmarkList,
                        ScrollPosition::default(),
                        Node {
                            flex_direction: FlexDirection::Column,
                            row_gap: px(3),
                            height: px(0),
                            min_height: px(56),
                            flex_grow: 1.,
                            overflow: Overflow::scroll_y(),
                            ..default()
                        },
                        Pickable::IGNORE,
                    ))
                    .with_children(|rows| {
                        for (i, p) in data.landmarks.iter().enumerate() {
                            rows.spawn(button(Control::Landmark(i), &p.name))
                                .insert(Node {
                                    min_height: px(30),
                                    flex_shrink: 0.,
                                    padding: UiRect::axes(px(10), px(4)),
                                    align_items: AlignItems::Center,
                                    ..default()
                                })
                                .with_child(label(
                                    format!("{}. {}", i + 1, p.name),
                                    13.,
                                    Color::WHITE,
                                ));
                        }
                    });
                    side.spawn((
                        crate::ui_theme::Panel,
                        Node {
                            padding: UiRect::all(px(10)),
                            width: percent(100),
                            flex_shrink: 0.,
                            ..default()
                        },
                        Pickable::IGNORE,
                    ))
                    .with_child((Detail, label("", 13., Color::WHITE)));
                });
            });
            root.spawn((
                PositionText,
                label("Waiting for your position...", 14., GOLD),
            ));
            root.spawn(label(
                format!(
                    "{:.3} x {:.3} km | {} | Arrow: you",
                    (data.bounds[1][0] - data.bounds[0][0]) / 1000.,
                    (data.bounds[1][1] - data.bounds[0][1]) / 1000.,
                    if data.regions.is_empty() {
                        "Gold: roads | Blue: watercourses"
                    } else {
                        "Hover: zone boundary"
                    }
                ),
                12.,
                Color::srgb(0.75, 0.71, 0.61),
            ));
        });
}

fn keyboard(
    mut keys: ResMut<ButtonInput<KeyCode>>,
    windows: Query<&Window>,
    mut ui: ResMut<Ui>,
    loading: Option<Res<crate::loading::State>>,
) {
    ui.closed_this_frame = false;
    if loading.is_some_and(|s| s.blocks_input()) || !windows.single().is_ok_and(|w| w.focused) {
        return;
    }
    if keys.just_pressed(KeyCode::Escape) && ui.open {
        ui.open = false;
        ui.closed_this_frame = true;
        // The top map owns this Escape; underlying panels/targets retain state.
        keys.clear_just_pressed(KeyCode::Escape);
    } else if keys.just_pressed(KeyCode::KeyM) {
        ui.closed_this_frame = ui.open;
        ui.open = !ui.open;
    }
}
fn activate(
    event: On<Activate>,
    controls: Query<&Control>,
    windows: Query<&Window>,
    loading: Option<Res<crate::loading::State>>,
    mut ui: ResMut<Ui>,
    data: Res<Data>,
) {
    if loading.is_some_and(|s| s.blocks_input()) || !windows.single().is_ok_and(|w| w.focused) {
        return;
    }
    match controls.get(event.entity) {
        Ok(Control::Toggle) => {
            ui.closed_this_frame = ui.open;
            ui.open = !ui.open;
        }
        Ok(Control::Close) if ui.open => {
            ui.open = false;
            ui.closed_this_frame = true;
        }
        Ok(Control::Landmark(i)) if ui.open && *i < data.landmarks.len() => ui.selected = *i,
        _ => (),
    }
}
// The map owns the wheel while open. On very short displays or large UI
// scales the last landmark and its description must still be reachable.
fn scroll_sidebar(
    ui: Res<Ui>,
    mut wheel: MessageReader<MouseWheel>,
    mut side: Query<(&ComputedNode, &mut ScrollPosition), With<LandmarkList>>,
) {
    let mut delta = 0.;
    for event in wheel.read() {
        delta -= event.y
            * if event.unit == MouseScrollUnit::Line {
                28.
            } else {
                1.
            };
    }
    if ui.open {
        for (node, mut offset) in &mut side {
            let max = (node.content_size().y - node.size().y) * node.inverse_scale_factor();
            offset.y = (offset.y + delta).clamp(0., max.max(0.));
        }
    }
}

fn layout(size: Vec2, aspect: f32) -> (Vec2, Vec2) {
    let map_width = (size.x - 284.)
        .min((size.y - 152.) * aspect)
        .clamp(160., 1024.);
    let map = Vec2::new(map_width, map_width / aspect);
    (map, Vec2::new(map.x + 268., map.y.max(320.) + 136.))
}

fn pin_width(index: usize) -> f32 {
    if index >= 99 { 30. } else { 22. }
}

// Prefer a name beside its pin, then try above and below. Reserve the pins
// first so text never obscures a different destination. The sidebar remains
// available for names that cannot fit at very small window sizes.
fn place_name(map: Vec2, pin: Rect, size: Vec2, occupied: &mut Vec<Rect>) -> Option<Vec2> {
    let margin = Vec2::splat(2.);
    let limit = map - size - margin;
    if size.min_element() <= 0. || limit.cmplt(margin).any() {
        return None;
    }
    let centre = pin.center() - size * 0.5;
    let left = pin.min - size - 4.;
    let right = pin.max + 4.;
    for candidate in [
        Vec2::new(right.x, centre.y),
        Vec2::new(left.x, centre.y),
        Vec2::new(centre.x, left.y),
        Vec2::new(centre.x, right.y),
        Vec2::new(pin.center().x, left.y),
        Vec2::new(pin.center().x, right.y),
        Vec2::new(pin.center().x - size.x, left.y),
        Vec2::new(pin.center().x - size.x, right.y),
    ] {
        let start = candidate.clamp(margin, limit);
        let rect = Rect::from_corners(start - margin, start + size + margin);
        if occupied
            .iter()
            .all(|other| rect.intersect(*other).is_empty())
        {
            occupied.push(rect);
            return Some(start);
        }
    }
    None
}

fn present(world: &mut World) {
    let data = world.resource::<Data>().clone();
    let ui = world.resource::<Ui>();
    let (open, previous) = (ui.open, ui.selected);
    let loading = world
        .get_resource::<crate::loading::State>()
        .is_some_and(|s| s.blocks_input());
    let state = world.resource::<crate::network::Network>().state();
    let viewer = viewer(&state);
    let selected = data.selection(previous, viewer);
    if selected != previous {
        world.resource_mut::<Ui>().selected = selected;
    }
    let position = crate::minimap::owner_position(world, &state);
    let heading = crate::minimap::player_heading(world, &state);
    let visible = open && position.is_some() && !loading;
    regions::present(world, visible, viewer);
    let scale = world
        .get_resource::<bevy::ui::UiScale>()
        .map_or(1., |s| s.0);
    let size = world
        .query::<&Window>()
        .iter(world)
        .next()
        .map_or(Vec2::new(1280., 720.), |w| {
            Vec2::new(w.width(), w.height()) / scale
        });
    let (map, panel) = layout(
        size,
        ((data.bounds[1][0] - data.bounds[0][0]) / (data.bounds[1][1] - data.bounds[0][1])) as f32,
    );
    for mut node in world
        .query_filtered::<&mut Node, With<Root>>()
        .iter_mut(world)
    {
        node.display = if visible {
            Display::Flex
        } else {
            Display::None
        };
        node.width = px(panel.x);
        node.height = px(panel.y);
        node.left = px((size.x - panel.x) * 0.5);
        node.top = px((size.y - panel.y) * 0.5);
    }
    if !visible {
        return;
    }
    for mut node in world
        .query_filtered::<&mut Node, With<Sidebar>>()
        .iter_mut(world)
    {
        node.height = px(map.y.max(320.));
    }
    for mut node in world
        .query_filtered::<&mut Node, With<Surface>>()
        .iter_mut(world)
    {
        node.width = px(map.x);
        node.height = px(map.y);
    }
    let p = position.unwrap().metres();
    let point = data.project([p[0], p[2]]);
    for (mut node, mut transform) in world
        .query_filtered::<(&mut Node, &mut UiTransform), With<Player>>()
        .iter_mut(world)
    {
        node.display = if point.is_some() {
            Display::Flex
        } else {
            Display::None
        };
        if let Some(q) = point {
            let q = q * map;
            node.left = px(q.x - 12.);
            node.top = px(q.y - 12.);
        }
        transform.rotation = crate::minimap::heading_rotation(heading, data.north_positive_z);
    }
    let mut occupied = vec![Rect::from_corners(Vec2::ZERO, Vec2::new(36., 38.))];
    for (pin, mut node, mut color) in world
        .query::<(&Pin, &mut Node, &mut BackgroundColor)>()
        .iter_mut(world)
    {
        let landmark = &data.landmarks[pin.0];
        let q = data.project(landmark.xz).unwrap() * map;
        node.display =
            if visible_to(landmark.alliance, viewer) && (landmark.major || pin.0 == selected) {
                occupied.push(Rect::from_center_size(q, Vec2::new(pin_width(pin.0), 22.)));
                Display::Flex
            } else {
                Display::None
            };
        node.left = px(q.x - pin_width(pin.0) * 0.5);
        node.top = px(q.y - 11.);
        color.0 = if pin.0 == selected {
            Color::srgb(0.48, 0.25, 0.08)
        } else {
            PANEL
        };
    }
    for (label, mut node, computed, mut visibility) in world
        .query::<(&MapLabel, &mut Node, &ComputedNode, &mut Visibility)>()
        .iter_mut(world)
    {
        let landmark = &data.landmarks[label.0];
        if !visible_to(landmark.alliance, viewer) {
            *visibility = Visibility::Hidden;
            continue;
        }
        let q = data.project(landmark.xz).unwrap() * map;
        let pin = Rect::from_center_size(q, Vec2::new(pin_width(label.0), 22.));
        let size = computed.size() * computed.inverse_scale_factor();
        // Keep hidden names measurable so a resize can bring them back.
        if let Some(start) = place_name(map, pin, size, &mut occupied) {
            node.left = px(start.x);
            node.top = px(start.y);
            *visibility = Visibility::Inherited;
        } else {
            *visibility = Visibility::Hidden;
        }
    }
    for (label, mut text) in world.query::<(&MapLabelText, &mut Text)>().iter_mut(world) {
        let name = match (map.x < 600., data.landmarks[label.0].name.as_str()) {
            (true, "Southeast farm") => "SE farm",
            (true, "Southwest farm") => "SW farm",
            _ => &data.landmarks[label.0].name,
        };
        if text.0 != name {
            text.0 = name.to_owned();
        }
    }
    let rows: Vec<_> = world
        .query::<(Entity, &Control, &mut Node, Has<crate::ui_theme::Selected>)>()
        .iter_mut(world)
        .filter_map(|(e, control, mut node, highlighted)| {
            let Control::Landmark(i) = control else {
                return None;
            };
            let display = if visible_to(data.landmarks[*i].alliance, viewer) {
                Display::Flex
            } else {
                Display::None
            };
            if node.display != display {
                node.display = display;
            }
            (highlighted != (*i == selected)).then_some((e, *i == selected))
        })
        .collect();
    for (entity, selected) in rows {
        if selected {
            world.entity_mut(entity).insert(crate::ui_theme::Selected);
        } else {
            world
                .entity_mut(entity)
                .remove::<crate::ui_theme::Selected>();
        }
    }
    for mut text in world
        .query_filtered::<&mut Text, With<Detail>>()
        .iter_mut(world)
    {
        let l = &data.landmarks[selected];
        **text = format!(
            "{}. {}\n{:.0} m from you\nX {:.0} | Z {:.0}\n{}",
            selected + 1,
            l.name,
            (p[0] - l.xz[0]).hypot(p[2] - l.xz[1]),
            l.xz[0],
            l.xz[1],
            l.description
        );
    }
    for mut text in world
        .query_filtered::<&mut Text, With<PositionText>>()
        .iter_mut(world)
    {
        let centre = &data.landmarks[0];
        **text = format!(
            "You: X {:.0}, Z {:.0}  |  {}: {:.0} m away",
            p[0],
            p[2],
            centre.name,
            (p[0] - centre.xz[0]).hypot(p[2] - centre.xz[1])
        );
    }
}

#[cfg(test)]
mod tests;
