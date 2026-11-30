//! Available scenery is separate from placed objects; placement keeps shared history.
use super::*;
use crate::particle_workspace::ZoneAppExt;
use bevy::input_focus::{InputFocus, tab_navigation::TabIndex};
use bevy::text::EditableText;
use bevy::ui_widgets::{SelectAllOnFocus, TextInput};
use theia_zone::terrain_surface::dressing::{Scope, Set};

const PAGE_SIZE: usize = 48;

#[derive(Default)]
pub(super) struct State {
    pub category: usize,
    pub selected: Option<usize>,
    pub region_set: bool,
    pub set_only: bool,
    query: String,
    pub page: usize,
    result_count: usize,
}
impl State {
    pub fn page_count(&self) -> usize {
        self.result_count.div_ceil(PAGE_SIZE).max(1)
    }
}

#[derive(Resource)]
struct Index {
    entries: Vec<(usize, String, asset_classification::SearchEntry)>,
    categories: Vec<&'static str>,
}
impl Index {
    fn new(library: &scenery_library::Library) -> Self {
        let mut entries: Vec<_> = library
            .assets
            .values()
            .enumerate()
            .filter(|(_, asset)| library.available(&asset.entry.id))
            .map(|(ordinal, asset)| {
                (
                    ordinal,
                    asset.entry.id.clone(),
                    asset_classification::SearchEntry::new(&asset.entry),
                )
            })
            .collect();
        entries.sort_by_cached_key(|(_, id, search)| {
            (
                search.category,
                library.assets[id].entry.name.to_lowercase(),
            )
        });
        let categories = entries
            .iter()
            .map(|(_, _, search)| search.category)
            .collect::<std::collections::BTreeSet<_>>()
            .into_iter()
            .collect();
        Self {
            entries,
            categories,
        }
    }
}

#[derive(Component)]
pub(super) struct Search;
#[derive(Component)]
struct Grid;
#[derive(Component)]
struct Tile;
#[derive(Component)]
struct Summary;
#[derive(Component)]
struct CategoryLabel;
#[derive(Component)]
struct CategoryMenu;
#[derive(Component)]
struct PageLabel;
#[derive(Component)]
struct SelectionLabel;
#[derive(Component)]
struct SetLabel;

fn scope(session: &Session) -> Option<(Scope, String)> {
    let terrain = session.editor.zone().imported_terrain.as_ref()?;
    if session.assets.region_set
        && let Some(regions) = terrain.regions()
    {
        let region = terrain_regions::selected(regions, session.region_index);
        Some((Scope::Region(region.id), region.name.clone()))
    } else {
        let biome = terrain.style.unwrap_or_default().biome;
        Some((Scope::Biome(biome), format!("{biome:?}")))
    }
}

fn models(session: &Session, scope: Scope) -> &[String] {
    session
        .editor
        .zone()
        .imported_terrain
        .iter()
        .flat_map(|terrain| terrain.dressing())
        .find(|set| set.scope == scope)
        .map_or(&[], |set| &set.models)
}

fn toggle_set_model(session: &mut Session, library: &scenery_library::Library, index: usize) {
    let Some((scope, name)) = scope(session) else {
        return;
    };
    let Some(asset) = library.assets.values().nth(index) else {
        return;
    };
    let mut models = models(session, scope).to_vec();
    let add = if let Some(i) = models.iter().position(|id| *id == asset.entry.id) {
        models.remove(i);
        false
    } else {
        models.push(asset.entry.id.clone());
        true
    };
    let revision = session.editor.revision();
    session.edit(vec![Edit::SetTerrainDressing {
        set: Set { scope, models },
    }]);
    if session.editor.revision() != revision {
        session.status = if add {
            format!("Added {} to the {name} set", asset.entry.name)
        } else {
            format!("Removed {} from the {name} set", asset.entry.name)
        };
    }
}

fn control(control: workspace::Control, title: &str) -> impl Bundle {
    (
        control,
        Button,
        Hovered::default(),
        theme::button_node(),
        BackgroundColor(theme::Variant::Default.background(false)),
        children![(Pickable::IGNORE, theme::label(title, 12., theme::BODY))],
    )
}
fn category_menu(header: &mut ChildSpawnerCommands, index: &Index) {
    let mut items = vec![(workspace::Control::AssetCategory(0), "All models", "")];
    items.extend(
        index
            .categories
            .iter()
            .enumerate()
            .map(|(i, name)| (workspace::Control::AssetCategory(i + 1), *name, "")),
    );
    menus::spawn(header, "Category", &items);
}

fn setup(
    mut commands: Commands,
    library: Res<scenery_library::Library>,
    preview: Res<asset_preview::Preview>,
) {
    let index = Index::new(&library);
    commands
        .spawn((
            panels::Region::Assets,
            GlobalZIndex(5),
            Node {
                display: Display::None,
                position_type: PositionType::Absolute,
                right: px(0),
                bottom: px(status_bar::HEIGHT),
                flex_direction: FlexDirection::Column,
                border: UiRect::top(px(1)),
                ..default()
            },
            BackgroundColor(theme::PANEL),
            BorderColor::all(theme::BORDER),
        ))
        .with_children(|root| {
            root.spawn(Node {
                min_height: px(40),
                flex_shrink: 0.,
                padding: UiRect::axes(px(10), px(6)),
                align_items: AlignItems::Center,
                column_gap: px(8),
                ..default()
            })
            .with_children(|header| {
                header.spawn(theme::label("Assets", 14., theme::DISPLAY));
                pack_browser::tabs(header);
                header
                    .spawn((pack_browser::ViewFor(false), CategoryMenu, Node::default()))
                    .with_children(|menu| category_menu(menu, &index));
                header.spawn((
                    pack_browser::ViewFor(false),
                    CategoryLabel,
                    theme::label("All models", 12., theme::MUTED),
                ));
                header.spawn((
                    pack_browser::ViewFor(false),
                    theme::label("Search", 12., theme::MUTED),
                ));
                header.spawn((
                    pack_browser::ViewFor(false),
                    Search,
                    TextInput,
                    SelectAllOnFocus,
                    TabIndex(0),
                    Hovered::default(),
                    EditableText {
                        max_characters: Some(80),
                        allow_newlines: false,
                        ..default()
                    },
                    Node {
                        min_width: px(80),
                        max_width: px(280),
                        flex_grow: 1.,
                        ..theme::input_node()
                    },
                    BorderColor::all(theme::BORDER),
                    BackgroundColor(Color::NONE),
                    theme::input_font(),
                    TextColor(theme::BODY),
                    TextLayout::no_wrap(),
                    theme::text_cursor(),
                ));
                header.spawn((
                    pack_browser::ViewFor(false),
                    Summary,
                    theme::label("", 12., theme::MUTED),
                ));
                header.spawn(control(workspace::Control::AssetBrowser, "Close"));
            });
            root.spawn(Node {
                min_height: px(0),
                flex_grow: 1.,
                position_type: PositionType::Relative,
                flex_direction: FlexDirection::Row,
                ..default()
            })
            .with_children(|body| {
                body.spawn((
                    pack_browser::ViewFor(false),
                    Node {
                        min_width: px(0),
                        min_height: px(0),
                        flex_grow: 1.,
                        position_type: PositionType::Relative,
                        flex_direction: FlexDirection::Column,
                        ..default()
                    },
                ))
                .with_children(|body| {
                    scrolling::pane(body, 10., scrolling::Pane::Browser, |body| {
                        body.spawn((
                            Grid,
                            Node {
                                flex_wrap: FlexWrap::Wrap,
                                column_gap: px(8),
                                row_gap: px(8),
                                width: percent(100),
                                ..default()
                            },
                        ));
                    });
                });
                pack_browser::content(body);
                asset_preview::panel(body, preview.camera);
            });
            root.spawn((
                pack_browser::ViewFor(false),
                Node {
                    min_height: px(40),
                    flex_shrink: 0.,
                    padding: UiRect::axes(px(10), px(6)),
                    column_gap: px(8),
                    align_items: AlignItems::Center,
                    ..default()
                },
            ))
            .with_children(|footer| {
                footer.spawn(control(workspace::Control::AssetPreviousPage, "Previous"));
                footer.spawn((PageLabel, theme::label("", 12., theme::MUTED)));
                footer.spawn(control(workspace::Control::AssetNextPage, "Next"));
                footer.spawn((
                    SelectionLabel,
                    theme::label("Select a model", 12., theme::MUTED),
                    Node {
                        flex_grow: 1.,
                        ..default()
                    },
                ));
                footer.spawn(control(workspace::Control::AssetPlace, "Place at spawn"));
            });
            root.spawn((
                pack_browser::ViewFor(false),
                SetLabel,
                theme::label("", 12., theme::MUTED),
                Node {
                    padding: UiRect::axes(px(10), px(6)),
                    ..default()
                },
            ));
            root.spawn((
                pack_browser::ViewFor(false),
                Node {
                    min_height: px(36),
                    padding: UiRect::axes(px(10), px(4)),
                    column_gap: px(8),
                    align_items: AlignItems::Center,
                    ..default()
                },
            ))
            .with_children(|row| {
                row.spawn(control(
                    workspace::Control::AssetSetRegion,
                    "Biome / region",
                ));
                row.spawn(control(workspace::Control::AssetSetOnly, "Show set only"));
                row.spawn(control(
                    workspace::Control::AssetSetToggle,
                    "Add / remove selected",
                ));
            });
            pack_browser::footer(root);
        });
    commands.insert_resource(index);
}

fn spawn_tile(
    grid: &mut ChildSpawnerCommands,
    index: usize,
    asset: &scenery_library::Asset,
    category: &str,
) {
    grid.spawn((
        Tile,
        workspace::Control::AssetSelect(index),
        Button,
        Hovered::default(),
        Node {
            width: px(156),
            min_height: px(100),
            padding: UiRect::all(px(8)),
            row_gap: px(6),
            flex_direction: FlexDirection::Column,
            ..default()
        },
        BackgroundColor(theme::Variant::Default.background(false)),
    ))
    .with_children(|card| {
        card.spawn((
            Pickable::IGNORE,
            theme::label(&asset.entry.name, 13., theme::BODY),
        ));
        card.spawn((
            Pickable::IGNORE,
            theme::Secondary,
            theme::label(category, 11., theme::MUTED),
        ));
        let collision = if asset.collision.is_some() {
            "Solid scenery"
        } else {
            "Decoration"
        };
        card.spawn((
            Pickable::IGNORE,
            theme::Secondary,
            theme::label(collision, 11., theme::MUTED),
        ));
    });
}

#[allow(clippy::too_many_arguments, clippy::type_complexity)]
fn sync(
    mut commands: Commands,
    mut session: ResMut<Session>,
    library: Res<scenery_library::Library>,
    mut index: ResMut<Index>,
    packs: Option<Res<pack_browser::Browser>>,
    mut requests: ResMut<workspace::Requests>,
    containers: (Query<Entity, With<Grid>>, Query<Entity, With<CategoryMenu>>),
    mut current_page: Local<Option<Vec<usize>>>,
    mut scrollers: Query<(&scrolling::Pane, &mut ScrollPosition)>,
    mut labels: Query<
        (
            &mut Text,
            Has<Summary>,
            Has<CategoryLabel>,
            Has<PageLabel>,
            Has<SetLabel>,
        ),
        Or<(
            With<Summary>,
            With<CategoryLabel>,
            With<PageLabel>,
            With<SelectionLabel>,
            With<SetLabel>,
        )>,
    >,
    fields: Query<(Entity, &EditableText), With<Search>>,
    mut focus: ResMut<InputFocus>,
) {
    if let Some((document, revision, index)) = requests.toggle_scenery_set.take()
        && session.document_id == document
        && session.editor.revision() == revision
        && !workspace::busy(&session)
    {
        toggle_set_model(&mut session, &library, index);
    }
    let (grid, menu) = containers;
    if library.is_changed() {
        let updated = Index::new(&library);
        if index.categories != updated.categories {
            session.assets.category = 0;
            if let Ok(menu) = menu.single() {
                commands
                    .entity(menu)
                    .despawn_children()
                    .with_children(|menu| category_menu(menu, &updated));
            }
        }
        *index = updated;
        *current_page = None;
    }
    let visible =
        session.ui.assets_open && session.play.is_none() && packs.is_none_or(|packs| !packs.open);
    for (entity, text) in &fields {
        if visible {
            let query = asset_classification::normalise(&text.value().to_string());
            if session.assets.query != query {
                session.assets.query = query;
                session.assets.page = 0;
            }
        }
        if focus.get() == Some(entity) && !visible {
            focus.clear();
        }
    }
    if !visible {
        return;
    }
    let category = session
        .assets
        .category
        .checked_sub(1)
        .and_then(|i| index.categories.get(i).copied());
    let scope = scope(&session);
    let set_models = scope
        .as_ref()
        .map_or(&[][..], |(scope, _)| models(&session, *scope));
    let set_size = set_models.len();
    let results: Vec<_> = index
        .entries
        .iter()
        .filter(|(_, id, search)| {
            search.matches(category, &session.assets.query)
                && (!session.assets.set_only || scope.is_none() || set_models.contains(id))
        })
        .collect();
    session.assets.result_count = results.len();
    session.assets.page = session.assets.page.min(session.assets.page_count() - 1);
    let start = session.assets.page * PAGE_SIZE;
    let page = &results[start..(start + PAGE_SIZE).min(results.len())];
    let shown: Vec<_> = page.iter().map(|(i, _, _)| *i).collect();
    // A page change or filter never leaves an invisible model armed for placement.
    if session.assets.selected.is_some_and(|i| !shown.contains(&i)) {
        session.assets.selected = None;
    }
    if current_page.as_ref() != Some(&shown)
        && let Ok(grid) = grid.single()
    {
        commands
            .entity(grid)
            .despawn_children()
            .with_children(|parent| {
                for &(ordinal, id, search) in page {
                    spawn_tile(parent, *ordinal, &library.assets[id], search.category);
                }
            });
        for (scope, mut position) in &mut scrollers {
            if matches!(scope, scrolling::Pane::Browser) {
                *position = ScrollPosition::default();
            }
        }
        *current_page = Some(shown);
    }
    for (mut text, summary, category_label, page_label, set_label) in &mut labels {
        text.0 = if set_label {
            scope.as_ref().map_or_else(
                || "Import terrain to save biome scenery sets".into(),
                |(_, name)| format!("{name} scenery set · {set_size} models"),
            )
        } else if summary {
            if index.entries.is_empty() {
                "No model library loaded".into()
            } else {
                format!("{} / {} models", results.len(), index.entries.len())
            }
        } else if category_label {
            category.unwrap_or("All models").into()
        } else if page_label {
            format!(
                "{} / {}",
                session.assets.page + 1,
                session.assets.page_count()
            )
        } else {
            session
                .assets
                .selected
                .and_then(|i| library.assets.values().nth(i))
                .map_or_else(
                    || "Select a model to place".into(),
                    |a| format!("{} · {}", a.entry.name, a.entry.id),
                )
        };
    }
}
pub(super) fn plugin(app: &mut App) {
    app.add_plugins(asset_preview::plugin)
        .add_systems(Startup, setup.after(asset_preview::setup))
        .add_zone_systems(
            sync.before(panels::resize)
                .before(workspace::sync)
                .before(keyboard),
        )
        .add_zone_systems(ownership.after(panels::resize).before(panels::apply))
        .add_systems(
            PostUpdate,
            finish_search.after(bevy::text::EditableTextSystems),
        );
}

// Release focus after editor shortcuts have been suppressed for this key press.
fn finish_search(
    mut focus: ResMut<InputFocus>,
    fields: Query<(), With<Search>>,
    keys: Res<ButtonInput<KeyCode>>,
) {
    if focus.get().is_some_and(|e| fields.contains(e))
        && (keys.just_pressed(KeyCode::Escape)
            || keys.just_pressed(KeyCode::Enter)
            || keys.just_pressed(KeyCode::NumpadEnter))
    {
        focus.clear();
    }
}

// A press in the browser owns the entire gesture, including release over the scene.
fn ownership(
    mut session: ResMut<Session>,
    windows: Query<&Window>,
    mouse: Res<ButtonInput<MouseButton>>,
    keys: Res<ButtonInput<KeyCode>>,
    mut active: Local<bool>,
) {
    let Ok(window) = windows.single() else { return };
    if !*active
        && session.ui.assets_open
        && session.play.is_none()
        && !workspace::busy(&session)
        && window.focused
        && mouse.get_just_pressed().next().is_some()
        && window.cursor_position().is_some_and(|p| {
            p.x > session.ui.canvas_left()
                && p.y >= window.height() - session.ui.canvas_bottom(window.height(), true)
                && p.y < window.height() - status_bar::HEIGHT
        })
    {
        *active = true;
    }
    if *active {
        session.ui.overlay_owned = true;
        if !window.focused
            || mouse.get_pressed().next().is_none()
            || keys.just_pressed(KeyCode::Escape)
        {
            *active = false;
        }
    }
}

#[cfg(test)]
#[path = "asset_browser_tests.rs"]
mod tests;
