//! Reference composition over the real, versioned cosmetic catalogue.
use super::{ui::*, *};
use bevy::{input_focus::tab_navigation::TabIndex, text::EditableText, ui_widgets::TextInput};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(super) enum Category {
    Body,
    Hair,
    Face,
    Features,
    Outfit,
    Arms,
    Legs,
    Headwear,
    Accessories,
}
#[derive(Component, Clone, Copy)]
pub(super) enum Region {
    Heading,
    Navigation,
    Body,
    Options,
    Footer,
}
#[derive(Component)]
pub(super) struct PageContent(Category);
#[derive(Component)]
pub(super) struct ScrollTrack(Entity);
#[derive(Component)]
pub(super) struct ScrollArea;
#[derive(Clone, Copy, PartialEq, Eq)]
pub(super) enum Colours {
    Skin,
    Hair,
    Dyes,
}
#[derive(Component)]
pub(super) struct ColourContent(Colours);
pub(super) fn dye_category(category: Category) -> bool {
    matches!(
        category,
        Category::Outfit
            | Category::Arms
            | Category::Legs
            | Category::Headwear
            | Category::Accessories
    )
}
fn colour_category(category: Category) -> Colours {
    if dye_category(category) {
        Colours::Dyes
    } else if category == Category::Hair {
        Colours::Hair
    } else {
        Colours::Skin
    }
}
#[derive(Component)]
pub(super) struct Tile(usize, u8);
#[derive(Component)]
pub(super) struct FieldHeading(usize, &'static str);
#[derive(Component)]
pub(super) struct Thumbnail;

pub(super) fn select(current: Appearance, field: usize, value: u8) -> Appearance {
    current.select(field, value)
}
pub(super) fn randomized(mut seed: u64) -> Appearance {
    // Cosmetic-only deterministic mixer. No gameplay or security randomness.
    let mut values = Appearance::default().values();
    for (value, count) in values.iter_mut().zip(theia_core::appearance::CHOICE_COUNTS) {
        seed = seed.wrapping_add(0x9e3779b97f4a7c15);
        let mut mixed = seed;
        mixed = (mixed ^ (mixed >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        mixed = (mixed ^ (mixed >> 27)).wrapping_mul(0x94d049bb133111eb);
        *value = ((mixed ^ (mixed >> 31)) % u64::from(count)) as u8;
    }
    let body = values[0];
    for (i, value) in values.iter_mut().enumerate().skip(1) {
        *value %= theia_core::appearance::choice_count(body, i);
    }
    Appearance::new(values).expect("Bounded cosmetic choices")
}
fn label(parent: &mut ChildSpawnerCommands, caption: &str) {
    crate::ui_theme::heading(parent, caption);
}
fn panel(parent: &mut ChildSpawnerCommands, region: Region) -> Entity {
    parent
        .spawn((
            region,
            crate::ui_theme::Panel,
            Node {
                position_type: PositionType::Absolute,
                padding: UiRect::all(px(20)),
                row_gap: px(14),
                flex_direction: FlexDirection::Column,
                overflow: Overflow::clip(),
                ..default()
            },
            BackgroundColor(crate::ui_theme::PANEL),
        ))
        .id()
}
fn tiles(parent: &mut ChildSpawnerCommands, field: usize, first: u8, captions: &[&str]) {
    let wide = matches!(field, 0 | 1 | 2 | 3 | 7 | 18 | 20);
    parent
        .spawn(Node {
            flex_shrink: 0.,
            flex_wrap: FlexWrap::Wrap,
            column_gap: px(10),
            row_gap: px(10),
            ..default()
        })
        .with_children(|row| {
            for (value, caption) in captions.iter().enumerate() {
                let value = first + value as u8;
                let id = button(row, Choice::Appearance(field, value), "");
                row.commands().entity(id).insert((
                    crate::ui_theme::Style::Slot,
                    Tile(field, value),
                    AccessibleLabel::new(format!(
                        "{}: {caption}",
                        theia_core::appearance::LABELS[field]
                    )),
                    crate::ui_theme::slot::frame(Node {
                        width: percent(if wide { 46. } else { 30. }),
                        flex_shrink: 0.,
                        height: px(if field == 0 { 62. } else { 100. }),
                        padding: UiRect::all(px(3)),
                        flex_direction: FlexDirection::ColumnReverse,
                        justify_content: JustifyContent::Center,
                        align_items: AlignItems::Center,
                        ..default()
                    }),
                ));
                let fallback = value == 0 && matches!(field, 2 | 3 | 7..=28);
                if fallback {
                    if (8..18).contains(&field) {
                        row.commands().entity(id).with_child((
                            crate::ui_theme::Icon(31),
                            Pickable::IGNORE,
                            Node {
                                width: px(48),
                                height: px(48),
                                ..default()
                            },
                        ));
                    } else {
                        row.commands().entity(id).with_child(text("×", 42.));
                    }
                } else {
                    row.commands().entity(id).with_child((
                        Thumbnail,
                        Visibility::Hidden,
                        ImageNode {
                            rect: Some(thumbnail_rect(field, value)),
                            ..default()
                        },
                        Pickable::IGNORE,
                        Node {
                            position_type: PositionType::Absolute,
                            left: px(3),
                            top: px(3),
                            right: px(3),
                            bottom: px(3),
                            width: Val::Auto,
                            height: Val::Auto,
                            min_height: px(0),
                            ..default()
                        },
                    ));
                }
            }
        });
}
fn part_group(
    parent: &mut ChildSpawnerCommands,
    field: usize,
    options: std::ops::Range<u8>,
    heading: &'static str,
) {
    parent.spawn((
        FieldHeading(field, heading),
        text(heading, 22.),
        Node {
            flex_shrink: 0.,
            ..default()
        },
    ));
    let captions: Vec<_> = options
        .clone()
        .map(|v| theia_core::appearance::option_label(0, field, v))
        .collect();
    let captions: Vec<_> = captions.iter().map(String::as_str).collect();
    tiles(parent, field, options.start, &captions);
}
fn swatches(parent: &mut ChildSpawnerCommands, field: usize, colours: &[[u8; 3]]) {
    parent
        .spawn(Node {
            column_gap: px(8),
            flex_wrap: FlexWrap::Wrap,
            row_gap: px(8),
            ..default()
        })
        .with_children(|row| {
            let mut order: Vec<_> = colours.iter().enumerate().collect();
            if field == 4 {
                order.sort_by_key(|(_, c)| {
                    std::cmp::Reverse(
                        2126 * u32::from(c[0]) + 7152 * u32::from(c[1]) + 722 * u32::from(c[2]),
                    )
                });
            }
            for (value, colour) in order {
                let id = button(row, Choice::Appearance(field, value as u8), "");
                row.commands()
                    .entity(id)
                    .insert((
                        crate::ui_theme::Style::Slot,
                        AccessibleLabel::new(format!(
                            "{} {}",
                            theia_core::appearance::LABELS[field],
                            value + 1
                        )),
                        crate::ui_theme::slot::frame(Node {
                            width: px(if field == 4 { 38. } else { 46. }),
                            height: px(if field == 4 { 38. } else { 46. }),
                            padding: UiRect::all(px(6)),
                            ..default()
                        }),
                    ))
                    .with_child((
                        Node {
                            width: percent(100),
                            height: percent(100),
                            ..default()
                        },
                        BackgroundColor(Color::srgb_u8(colour[0], colour[1], colour[2])),
                        Pickable::IGNORE,
                    ));
            }
        });
}
fn scroll_node() -> Node {
    Node {
        width: percent(100),
        flex_grow: 1.,
        min_height: px(0),
        padding: UiRect::right(px(18)),
        overflow: Overflow::scroll_y(),
        ..column()
    }
}
fn scrollbar(parent: &mut ChildSpawnerCommands, area: Entity) {
    parent
        .spawn((
            ScrollTrack(area),
            bevy::ui_widgets::Scrollbar::new(
                area,
                bevy::ui_widgets::ControlOrientation::Vertical,
                28.,
            ),
            Node {
                position_type: PositionType::Absolute,
                width: px(10),
                right: px(8),
                top: px(14),
                bottom: px(14),
                border_radius: BorderRadius::all(px(5)),
                ..default()
            },
            BackgroundColor(Color::srgb(0.025, 0.05, 0.07)),
        ))
        .observe(wheel)
        .with_child((
            bevy::ui_widgets::ScrollbarThumb {
                border_radius: BorderRadius::all(px(5)),
                ..default()
            },
            BackgroundColor(GOLD),
        ));
}
pub(super) fn colours(menu: Res<Menu>, mut panes: Query<(&ColourContent, &mut Node)>) {
    if menu.page != Page::Create {
        return;
    }
    let selected = colour_category(menu.category);
    for (content, mut node) in &mut panes {
        let display = if selected == content.0 {
            Display::Flex
        } else {
            Display::None
        };
        if node.display != display {
            node.display = display;
        }
    }
}
pub(super) fn setup(root: &mut ChildSpawnerCommands) {
    root.spawn((Screen(Page::Create), Placement::Creation, Node::default()))
        .with_children(|root| {
            root.spawn((
                Region::Heading,
                crate::ui_theme::Plate,
                Node {
                    position_type: PositionType::Absolute,
                    align_items: AlignItems::Center,
                    justify_content: JustifyContent::Center,
                    padding: UiRect::axes(px(40), px(8)),
                    ..default()
                },
            ))
            .with_child(text("Character Customisation", 30.));
            let navigation = panel(root, Region::Navigation);
            root.commands().entity(navigation).with_children(|nav| {
                for (category, caption) in [
                    (Category::Body, "Body"),
                    (Category::Hair, "Hair"),
                    (Category::Face, "Face"),
                    (Category::Features, "Features"),
                    (Category::Outfit, "Outfit"),
                    (Category::Arms, "Arms"),
                    (Category::Legs, "Legs"),
                    (Category::Headwear, "Headwear"),
                    (Category::Accessories, "Accessories"),
                ] {
                    let id = button(nav, Choice::Category(category), "");
                    nav.commands().entity(id).with_child(text(caption, 15.));
                    nav.commands().entity(id).insert((
                        crate::ui_theme::Style::Tab,
                        Node {
                            width: percent(100),
                            min_height: px(38),
                            flex_shrink: 0.,
                            padding: UiRect {
                                left: px(40),
                                right: px(8),
                                top: px(6),
                                bottom: px(6),
                            },
                            align_items: AlignItems::Center,
                            ..default()
                        },
                    ));
                    nav.commands().entity(id).with_children(|item| {
                        let icon = item
                            .spawn(Node {
                                position_type: PositionType::Absolute,
                                left: px(10),
                                width: px(26),
                                height: px(26),
                                ..default()
                            })
                            .id();
                        match category {
                            Category::Hair => {
                                item.commands()
                                    .entity(icon)
                                    .insert(crate::ui_theme::Icon(34));
                            }
                            Category::Face | Category::Body => {
                                item.commands()
                                    .entity(icon)
                                    .insert(crate::ui_theme::Icon(35));
                            }
                            Category::Features => {
                                item.commands()
                                    .entity(icon)
                                    .insert(crate::ui_theme::Sprite("icon.starburst"));
                            }
                            Category::Outfit
                            | Category::Arms
                            | Category::Legs
                            | Category::Headwear
                            | Category::Accessories => {
                                item.commands()
                                    .entity(icon)
                                    .insert(crate::ui_theme::Sprite("icon.armour"));
                            }
                        }
                    });
                }
            });
            let body = panel(root, Region::Body);
            root.commands().entity(body).with_children(|body| {
                for kind in [Colours::Skin, Colours::Hair, Colours::Dyes] {
                    let area = body
                        .spawn((
                            ColourContent(kind),
                            ScrollArea,
                            ScrollPosition::default(),
                            bevy::picking::hover::Hovered::default(),
                            scroll_node(),
                        ))
                        .observe(wheel)
                        .with_children(|colours| match kind {
                            Colours::Skin => {
                                label(colours, "Skin colour");
                                swatches(colours, 4, theia_core::appearance::skin_colours());
                            }
                            Colours::Hair => {
                                label(colours, "Hair colour");
                                swatches(
                                    colours,
                                    5,
                                    &[[67, 54, 34], [40, 38, 36], [218, 179, 107], [165, 80, 42]],
                                );
                            }
                            Colours::Dyes => dyes::setup(colours),
                        })
                        .id();
                    scrollbar(body, area);
                }
            });
            let options = panel(root, Region::Options);
            root.commands().entity(options).with_children(|options| {
                for (category, name) in [
                    (Category::Body, "Body"),
                    (Category::Hair, "Hair"),
                    (Category::Face, "Face"),
                    (Category::Features, "Features"),
                    (Category::Outfit, "Outfit"),
                    (Category::Arms, "Arms"),
                    (Category::Legs, "Legs"),
                    (Category::Headwear, "Headwear"),
                    (Category::Accessories, "Accessories"),
                ] {
                    let area = options
                        .spawn((
                            PageContent(category),
                            ScrollArea,
                            ScrollPosition::default(),
                            bevy::picking::hover::Hovered::default(),
                            scroll_node(),
                        ))
                        .observe(wheel)
                        .with_children(|body| {
                            if category == Category::Body {
                                label(body, "Body type");
                                tiles(body, 0, 0, &["Male", "Female"]);
                            }
                            for (field, _) in theia_core::appearance::catalogue()
                                .iter()
                                .enumerate()
                                .filter(|(i, f)| !matches!(*i, 0 | 4 | 5) && f.category == name)
                            {
                                use theia_core::appearance::{CHOICE_COUNTS, LABELS};
                                let (end, heading) = if field == 1 {
                                    (23, "Face")
                                } else {
                                    (CHOICE_COUNTS[field], LABELS[field])
                                };
                                part_group(body, field, 0..end, heading);
                            }
                            if category == Category::Headwear {
                                part_group(
                                    body,
                                    1,
                                    23..theia_core::appearance::CHOICE_COUNTS[1],
                                    "Face coverings",
                                );
                            }
                        })
                        .id();
                    scrollbar(options, area);
                }
            });
            let footer = panel(root, Region::Footer);
            root.commands().entity(footer).with_children(|row| {
                button(row, Choice::Randomize, "Randomize");
                row.spawn(Node {
                    flex_grow: 1.,
                    ..default()
                });
                row.spawn(Node {
                    width: px(320),
                    row_gap: px(4),
                    ..column()
                })
                .with_children(|name| {
                    name.spawn(Node {
                        column_gap: px(6),
                        ..default()
                    })
                    .with_children(|title| {
                        title.spawn(text("Character name", 16.));
                        title
                            .spawn((NameError, text("", 14.)))
                            .insert(TextColor(Color::srgb(1., 0.42, 0.32)));
                    });
                    name.spawn((
                        NameInput,
                        TabIndex(0),
                        TextInput,
                        EditableText {
                            max_characters: Some(20),
                            allow_newlines: false,
                            ..default()
                        },
                        crate::ui_theme::input_box(false, false),
                        TextFont {
                            font_size: bevy::text::FontSize::Px(19.),
                            ..default()
                        },
                        TextColor(CREAM),
                        TextLayout::no_wrap(),
                        bevy::text::TextCursorStyle {
                            color: CREAM,
                            ..default()
                        },
                    ));
                });
                row.spawn(Node {
                    flex_grow: 1.,
                    ..default()
                });
                button(row, Choice::Back, "Back");
                button(row, Choice::Create, "Create Character");
            });
        });
}
fn widths(size: Vec2) -> (f32, f32, f32) {
    (
        (size.x * 0.12).clamp(180., 190.),
        (size.x * 0.20).clamp(260., 330.),
        (size.x * 0.29).clamp(300., 470.),
    )
}
/// Centre, ground line and drag width, shared by the model and its controls.
pub(super) fn stage(size: Vec2, page: Page) -> Vec3 {
    if page != Page::Create {
        return Vec3::new(size.x * 0.4, size.y * 0.81, size.x * 0.28);
    }
    let (rail, body, options) = widths(size);
    let left = 16. + rail + 12. + body + 12.;
    let right = size.x - 28. - options;
    Vec3::new(
        (left + right) * 0.5,
        size.y - 190.,
        (right - left).max(100.),
    )
}
#[allow(clippy::type_complexity, clippy::too_many_arguments)]
pub(super) fn sync(
    server: Option<Res<AssetServer>>,
    mut skin_atlas: Local<Option<([u8; 2], Handle<Image>)>>,
    mut previous: Local<Option<(Vec2, u8, Category, Option<bevy::asset::AssetId<Image>>)>>,
    menu: Res<Menu>,
    windows: Query<&Window>,
    scale: Res<UiScale>,
    mut thumbnails: Query<(&mut ImageNode, &mut Visibility), With<Thumbnail>>,
    mut regions: Query<
        (&Region, &mut Node),
        (Without<PageContent>, Without<Tile>, Without<Thumbnail>),
    >,
    mut pages: Query<
        (&PageContent, &mut Node),
        (Without<Region>, Without<Tile>, Without<Thumbnail>),
    >,
    mut tiles: Query<
        (&Tile, &mut Node),
        (Without<Region>, Without<PageContent>, Without<Thumbnail>),
    >,
) {
    if menu.page != Page::Create {
        if skin_atlas.take().is_some() {
            for (mut image, mut visibility) in &mut thumbnails {
                image.image = Handle::default();
                *visibility = Visibility::Hidden;
            }
            *previous = None;
        }
        return;
    }
    let size = windows
        .single()
        .map(|w| Vec2::new(w.width(), w.height()) / scale.0)
        .unwrap_or(Vec2::new(1600., 900.));
    let [body, _, _, _, skin, ..] = menu.appearance.values();
    if let Some(server) = server.as_ref()
        && skin_atlas
            .as_ref()
            .is_none_or(|(current, _)| *current != [body, skin])
    {
        *skin_atlas = Some((
            [body, skin],
            server
                .load_builder()
                .with_settings(|settings: &mut bevy::image::ImageLoaderSettings| {
                    settings.asset_usage = bevy::asset::RenderAssetUsages::RENDER_WORLD;
                })
                .load(format!(
                    "players://appearance-options-body-{body}-skin-{skin}.png"
                )),
        ));
    }
    let ready_atlas = skin_atlas
        .as_ref()
        .filter(|(_, handle)| {
            server
                .as_ref()
                .is_some_and(|s| s.is_loaded_with_dependencies(handle.id()))
        })
        .map(|(_, h)| h);
    let layout = (size, body, menu.category, ready_atlas.map(|h| h.id()));
    if previous.as_ref() == Some(&layout) {
        return;
    }
    *previous = Some(layout);
    let (rail, body, options) = widths(size);
    let top = (size.y * 0.15).clamp(100., 170.);
    for (region, mut node) in &mut regions {
        let (x, y, w, h) = match region {
            Region::Heading => ((size.x - 520.) * 0.5, 12., 520., 56.),
            Region::Navigation => (16., top, rail, size.y - top - 120.),
            Region::Body => (28. + rail, top, body, size.y - top - 120.),
            Region::Options => (size.x - options - 16., top, options, size.y - top - 120.),
            Region::Footer => (16., size.y - 112., size.x - 32., 96.),
        };
        node.left = px(x);
        node.top = px(y);
        node.width = px(w);
        node.height = px(h);
        if matches!(region, Region::Footer) {
            node.flex_direction = FlexDirection::Row;
            node.align_items = AlignItems::Center;
            node.column_gap = px(20);
            node.padding = UiRect::axes(px(24), px(8));
        } else if matches!(region, Region::Navigation | Region::Body | Region::Options) {
            node.padding = UiRect::all(px(if size.y < 800. { 12. } else { 20. }));
            node.row_gap = px(if size.y < 800. { 10. } else { 14. });
        }
    }
    if let Some(atlas) = ready_atlas {
        for (mut image, mut visibility) in &mut thumbnails {
            if image.image != *atlas {
                image.image = atlas.clone();
                *visibility = Visibility::Inherited;
            }
        }
    }
    for (tile, mut node) in &mut tiles {
        node.display =
            if tile.1 < theia_core::appearance::choice_count(menu.appearance.values()[0], tile.0) {
                Display::Flex
            } else {
                Display::None
            };
        node.height = Val::Auto;
        node.aspect_ratio = Some(1.);
    }
    for (content, mut node) in &mut pages {
        node.display = if menu.category == content.0 {
            Display::Flex
        } else {
            Display::None
        };
        node.row_gap = px(if size.y < 800. { 10. } else { 18. });
    }
}

fn thumbnail_rect(field: usize, value: u8) -> Rect {
    let counts = theia_core::appearance::CHOICE_COUNTS;
    let index = counts[..field]
        .iter()
        .map(|&n| usize::from(n))
        .sum::<usize>()
        + usize::from(value);
    let min = Vec2::new(
        (index % OPTION_ATLAS_COLUMNS) as f32,
        (index / OPTION_ATLAS_COLUMNS) as f32,
    ) * OPTION_TILE_SIZE as f32;
    Rect::from_corners(min, min + Vec2::splat(OPTION_TILE_SIZE as f32))
}

pub(super) fn wheel(
    mut event: On<bevy::picking::events::PointerScroll>,
    menu: Res<Menu>,
    windows: Query<&Window>,
    bars: Query<&bevy::ui_widgets::Scrollbar>,
    mut panes: Query<(&ComputedNode, &mut ScrollPosition), With<ScrollArea>>,
) {
    let target = bars
        .get(event.entity)
        .map_or(event.entity, |bar| bar.target);
    let Ok((node, mut position)) = panes.get_mut(target) else {
        return;
    };
    event.propagate(false);
    if menu.page != Page::Create
        || node.size().min_element() <= 0.
        || !windows.single().is_ok_and(|w| w.focused)
        || !event.y.is_finite()
    {
        return;
    }
    let delta = -event.y
        * if event.unit == bevy::input::mouse::MouseScrollUnit::Line {
            48.
        } else {
            1.
        };
    let maximum = ((node.content_size().y - node.size().y) * node.inverse_scale_factor()).max(0.);
    position.y = (position.y + delta).clamp(0., maximum);
}
pub(super) fn scroll(
    menu: Res<Menu>,
    panes: Query<(&ComputedNode, &ScrollPosition), With<ScrollArea>>,
    mut tracks: Query<(&ScrollTrack, &mut Node)>,
    mut headings: Query<(&FieldHeading, &mut Text)>,
) {
    if menu.page != Page::Create {
        return;
    }
    for (track, mut node) in &mut tracks {
        let overflow = panes.get(track.0).is_ok_and(|(n, _)| {
            n.size().min_element() > 0. && n.content_size().y > n.size().y + 1.
        });
        let display = if overflow {
            Display::Flex
        } else {
            Display::None
        };
        if node.display != display {
            node.display = display;
        }
    }
    for (FieldHeading(field, heading), mut label) in &mut headings {
        let suffix = if menu.appearance.concealed(*field) {
            " (covered)"
        } else {
            ""
        };
        let next = format!("{heading}{suffix}");
        if label.0 != next {
            **label = next;
        }
    }
}

/// Bounds for the owned native input harness; no account data.
pub(super) fn evidence(world: &mut World) -> serde_json::Value {
    let scale = world.resource::<UiScale>().0;
    let bounds = |node: &ComputedNode, transform: &bevy::ui::UiGlobalTransform| {
        let factor = crate::fantasy_ui::window_factor(node, scale);
        let centre = transform.affine().translation * factor;
        let size = node.size() * factor * transform.affine().matrix2.x_axis.length();
        [
            centre.x - size.x / 2.,
            centre.y - size.y / 2.,
            size.x,
            size.y,
        ]
    };
    let panes:Vec<_>=world.query_filtered::<(Entity,Option<&PageContent>,Option<&ColourContent>,&ComputedNode,&bevy::ui::UiGlobalTransform,&ScrollPosition),With<ScrollArea>>().iter(world)
        .filter(|(_,_,_,node,_,_)|node.size().min_element()>0.)
        .map(|(entity,page,colours,node,transform,position)| (entity,colours.is_some(),serde_json::json!({"category":page.map(|p|format!("{:?}",p.0)),"rect":bounds(node,transform),"scroll":position.y}))).collect();
    let mut result = serde_json::Value::Null;
    let mut colours = serde_json::Value::Null;
    for (target, is_colour, mut pane) in panes {
        let bar = world
            .query::<(
                &ScrollTrack,
                &ComputedNode,
                &bevy::ui::UiGlobalTransform,
                &Children,
            )>()
            .iter(world)
            .find_map(|(track, node, transform, children)| {
                (track.0 == target && node.size().min_element() > 0.)
                    .then(|| (bounds(node, transform), children.iter().collect::<Vec<_>>()))
            });
        if let Some((rect, children)) = bar {
            pane["scrollbar"] = serde_json::json!(rect);
            for child in children {
                if let (Some(node), Some(transform)) = (
                    world.get::<ComputedNode>(child),
                    world.get::<bevy::ui::UiGlobalTransform>(child),
                ) {
                    pane["thumb"] = serde_json::json!(bounds(node, transform));
                }
            }
        }
        if is_colour {
            colours = pane;
        } else {
            result = pane;
        }
    }
    let atlas_id = world
        .query::<(&Thumbnail, &ImageNode)>()
        .iter(world)
        .find_map(|(_, image)| {
            world
                .get_resource::<AssetServer>()?
                .get_path(image.image.id())
                .filter(|path| {
                    path.path()
                        .to_string_lossy()
                        .starts_with("appearance-options-body-")
                })
        })
        .map(|path| path.path().to_string_lossy().into_owned());
    if !result.is_null() {
        result["skin_atlas"] = serde_json::json!(atlas_id);
        result["colours"] = colours;
    }
    result
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn catalogue_selection_and_randomization_preserve_supported_combinations() {
        let beard = select(Appearance::default(), 3, 3);
        assert_eq!(beard.values()[3], 3);
        let feminine = select(beard, 0, 1);
        assert_eq!(feminine.values()[3], 0);
        assert_eq!(select(feminine, 3, 2), feminine);
        assert_eq!(select(beard, 99, 1), beard);
        assert_eq!(select(beard, 2, 255), beard);
        for seed in 0..1024 {
            let appearance = randomized(seed);
            assert_eq!(Appearance::new(appearance.values()), Ok(appearance));
        }
    }
    #[test]
    fn central_drag_area_stays_between_panels_at_supported_allocations() {
        for size in [
            Vec2::new(3440., 1400.),
            Vec2::new(1720., 1400.),
            Vec2::new(1720., 700.),
            Vec2::new(1280., 720.),
        ] {
            let (rail, body, options) = widths(size);
            let stage = stage(size, Page::Create);
            assert!(stage.x - stage.z / 2. >= 28. + rail + body);
            assert!(stage.x + stage.z / 2. <= size.x - 16. - options);
            assert!(stage.y + 56. < size.y - 100.);
        }
    }
}
