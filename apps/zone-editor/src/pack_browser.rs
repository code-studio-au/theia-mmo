//! The source catalog in the Assets dock. Only explicit imports enter the model library.
use super::*;
use crate::{
    pack_sources::{Config, Event, Index, Item, Pack},
    particle_workspace::ZoneAppExt,
    scenery_library::{Library, Restriction},
    theme::checkbox::Excluded,
};
use bevy::{
    input_focus::{InputFocus, tab_navigation::TabIndex},
    text::EditableText,
    ui::{CalculatedClip, Checked, InteractionDisabled},
    ui_widgets::{Checkbox, SelectAllOnFocus, TextInput, ValueChange},
};
use std::{
    collections::{BTreeMap, BTreeSet},
    sync::{Mutex, mpsc::Receiver},
};

#[derive(Clone, Copy, Component, Debug)]
enum Action {
    Show(bool),
    Refresh,
    Pack(usize),
    Category(usize),
    Item(usize),
    CheckItem(usize),
    SelectAll,
    ClearAll,
    Preview,
    ImportSelected,
    ImportAll,
}

#[derive(Component)]
pub(super) struct ViewFor(pub bool);
#[derive(Component)]
struct PackList;
#[derive(Component)]
struct Categories;
#[derive(Component)]
struct Items;
#[derive(Component)]
struct Detail;
#[derive(Component)]
struct Status;
#[derive(Component)]
struct ResultCount;
#[derive(Component)]
pub(super) struct Search(bool);
#[derive(Component)]
struct ItemLabel(usize);
#[derive(Component)]
struct Thumbnail(PathBuf);

enum JobKind {
    Discover,
    Index,
    Preview,
    Import,
}

struct Job {
    kind: JobKind,
    events: Mutex<Receiver<Event>>,
    total: usize,
    done: usize,
    successes: usize,
}

#[derive(Resource)]
pub(super) struct Browser {
    pub open: bool,
    pub preview: Option<(String, [[f64; 3]; 2])>,
    other_dock_height: f32,
    config: Config,
    packs: Vec<Pack>,
    active: Option<usize>,
    indexed: Option<Index>,
    categories: Vec<String>,
    category: usize,
    selected: Option<usize>,
    marked: BTreeSet<String>,
    failures: BTreeMap<String, String>,
    job: Option<Job>,
    pack_query: String,
    item_query: String,
    matches: Vec<usize>,
    refresh: bool,
    repopulate: bool,
    status: String,
}

impl Browser {
    pub fn new(config: Config, restore_errors: &[String]) -> Self {
        let status = restore_errors.first().map_or_else(
            || "Choose a local Unity package".into(),
            |error| {
                format!(
                    "{} previous imports failed to load. {error}",
                    restore_errors.len()
                )
            },
        );
        Self {
            open: false,
            preview: None,
            other_dock_height: 480.,
            config,
            packs: Vec::new(),
            active: None,
            indexed: None,
            categories: Vec::new(),
            category: 0,
            selected: None,
            marked: BTreeSet::new(),
            failures: BTreeMap::new(),
            job: None,
            pack_query: String::new(),
            item_query: String::new(),
            matches: Vec::new(),
            refresh: true,
            repopulate: true,
            status,
        }
    }

    fn items(&self) -> &[Item] {
        self.indexed.as_ref().map_or(&[], |index| &index.items)
    }

    fn item(&self) -> Option<&Item> {
        self.selected.and_then(|index| self.items().get(index))
    }

    fn active_category(&self) -> Option<&str> {
        self.category
            .checked_sub(1)
            .map(|i| self.categories[i].as_str())
    }

    fn category_items(&self) -> impl Iterator<Item = &Item> {
        self.items().iter().filter(|item| {
            self.active_category()
                .is_none_or(|category| category == item.category)
        })
    }

    fn begin(&mut self, kind: JobKind, events: Receiver<Event>, total: usize, status: String) {
        self.job = Some(Job {
            kind,
            events: Mutex::new(events),
            total,
            done: 0,
            successes: 0,
        });
        self.status = status;
    }

    fn discover(&mut self) {
        self.active = None;
        self.indexed = None;
        self.categories.clear();
        self.category = 0;
        self.selected = None;
        self.marked.clear();
        self.failures.clear();
        self.refresh = true;
        self.repopulate = true;
        self.begin(
            JobKind::Discover,
            self.config.discover(),
            0,
            "Finding Unity packages…".into(),
        );
    }

    fn select_pack(&mut self, index: usize) {
        let Some(pack) = self.packs.get(index) else {
            return;
        };
        let receiver = self.config.index(pack);
        let status = format!("Reading {}…", pack.label);
        self.active = Some(index);
        self.indexed = None;
        self.categories.clear();
        self.category = 0;
        self.selected = None;
        self.marked.clear();
        self.failures.clear();
        self.refresh = true;
        self.repopulate = true;
        self.begin(JobKind::Index, receiver, 0, status);
    }

    fn choice(&self, guid: &str, library: &Library) -> Choice {
        let id = library_id(guid);
        if library.excluded(&id) {
            Choice::Excluded
        } else if self.marked.contains(guid) || library.available(&id) {
            Choice::Checked
        } else {
            Choice::Empty
        }
    }

    fn set_choice(&mut self, ids: &[String], choice: Choice, library: &mut ResMut<Library>) {
        let Some(active) = self.active else { return };
        let saved = (|| {
            self.marked =
                self.config
                    .select(&self.packs[active].key, ids, choice == Choice::Checked)?;
            let mut changes = Vec::new();
            let mut removed = 0;
            for guid in ids {
                let id = library_id(guid);
                let restriction = match choice {
                    Choice::Checked => continue,
                    Choice::Excluded => Some(Restriction::Excluded),
                    Choice::Empty if library.assets.contains_key(&id) => {
                        Some(Restriction::Withdrawn)
                    }
                    Choice::Empty => None,
                };
                if library.restrictions.get(&id).copied() != restriction {
                    removed += usize::from(library.available(&id));
                    changes.push((id, restriction));
                }
            }
            if !changes.is_empty() {
                library.restrictions = self.config.restrict(changes)?;
            }
            Ok::<_, String>(removed)
        })();
        self.status = match saved {
            Ok(removed) if removed > 0 => format!(
                "{removed} removed from Models · {} checked",
                self.checked_count(library)
            ),
            Ok(_) if choice == Choice::Excluded => {
                "Always excluded from imports in every pack".into()
            }
            Ok(_) => format!("{} checked", self.checked_count(library)),
            Err(error) => format!("Could not update selection. {error}"),
        };
    }

    fn checked_count(&self, library: &Library) -> usize {
        self.items()
            .iter()
            .filter(|item| self.choice(&item.guid, library) == Choice::Checked)
            .count()
    }

    fn importing(&self) -> bool {
        self.job
            .as_ref()
            .is_some_and(|job| matches!(job.kind, JobKind::Import))
    }

    fn hide_preview(&mut self, mount: &scenery_library::Mount) {
        if let Some((file, _)) = self.preview.take() {
            mount.remove(&file);
        }
    }
}

fn button(action: Action, title: &str) -> impl Bundle {
    (
        action,
        Button,
        Hovered::default(),
        theme::Variant::Default,
        theme::button_node(),
        BackgroundColor(theme::Variant::Default.background(false)),
        children![(Pickable::IGNORE, theme::label(title, 12., theme::BODY))],
    )
}

pub(super) fn tabs(parent: &mut ChildSpawnerCommands) {
    parent.spawn(row(6.)).with_children(|row| {
        row.spawn(button(Action::Show(false), "Models"));
        row.spawn(button(Action::Show(true), "Packs"));
    });
}

fn row(padding: f32) -> Node {
    Node {
        min_height: px(34),
        flex_shrink: 0.,
        align_items: AlignItems::Center,
        flex_wrap: FlexWrap::Wrap,
        column_gap: px(6),
        row_gap: px(4),
        padding: UiRect::axes(px(padding), px(4)),
        ..default()
    }
}

fn column() -> Node {
    Node {
        min_width: px(0),
        min_height: px(0),
        flex_grow: 1.,
        flex_direction: FlexDirection::Column,
        ..default()
    }
}

fn search(is_pack: bool) -> impl Bundle {
    (
        Search(is_pack),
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
            width: percent(100),
            ..theme::input_node()
        },
        BorderColor::all(theme::BORDER),
        BackgroundColor(Color::NONE),
        theme::input_font(),
        TextColor(theme::BODY),
        TextLayout::no_wrap(),
        theme::text_cursor(),
    )
}

pub(super) fn content(parent: &mut ChildSpawnerCommands) {
    parent
        .spawn((
            ViewFor(true),
            Node {
                display: Display::None,
                min_height: px(0),
                min_width: px(0),
                flex_grow: 1.,
                flex_direction: FlexDirection::Row,
                ..default()
            },
        ))
        .with_children(|body| {
            body.spawn((
                Node {
                    width: percent(29),
                    min_width: px(146),
                    max_width: px(245),
                    flex_shrink: 0.,
                    border: UiRect::right(px(1)),
                    padding: UiRect::all(px(6)),
                    row_gap: px(4),
                    ..column()
                },
                BorderColor::all(theme::BORDER),
            ))
            .with_children(|rail| {
                rail.spawn(theme::label("Local packs", 13., theme::DISPLAY));
                rail.spawn(search(true));
                scrolling::pane(rail, 2., scrolling::Pane::Browser, |pane| {
                    pane.spawn((
                        PackList,
                        Node {
                            row_gap: px(4),
                            ..column()
                        },
                    ));
                });
                rail.spawn(button(Action::Refresh, "Refresh packs"));
            });
            body.spawn(column()).with_children(|list| {
                list.spawn(row(6.)).with_children(|header| {
                    header.spawn(theme::label("Find assets", 12., theme::MUTED));
                    header
                        .spawn(Node {
                            min_width: px(110),
                            flex_grow: 1.,
                            ..default()
                        })
                        .with_children(|field| {
                            field.spawn(search(false));
                        });
                });
                list.spawn((Categories, row(6.)));
                scrolling::pane(list, 6., scrolling::Pane::PackAssets, |pane| {
                    pane.spawn((
                        Items,
                        Node {
                            width: percent(100),
                            flex_wrap: FlexWrap::Wrap,
                            row_gap: px(6),
                            column_gap: px(6),
                            ..default()
                        },
                    ));
                });
                list.spawn(row(6.)).with_children(|footer| {
                    footer.spawn((ResultCount, theme::label("", 12., theme::MUTED)));
                    footer.spawn(button(Action::Preview, "Preview in 3D"));
                });
                list.spawn((
                    Detail,
                    theme::label("", 11., theme::MUTED),
                    Node {
                        padding: UiRect::axes(px(6), px(2)),
                        ..default()
                    },
                ));
            });
        });
}

pub(super) fn footer(parent: &mut ChildSpawnerCommands) {
    parent
        .spawn((
            ViewFor(true),
            Node {
                display: Display::None,
                flex_direction: FlexDirection::Column,
                flex_shrink: 0.,
                ..default()
            },
        ))
        .with_children(|footer| {
            footer.spawn(row(8.)).with_children(|row| {
                row.spawn(button(Action::SelectAll, "Select all in category"));
                row.spawn(button(Action::ClearAll, "Clear all in category"));
                row.spawn(button(Action::ImportSelected, "Import selected"));
                row.spawn(button(Action::ImportAll, "Import all"));
            });
            footer.spawn((
                Status,
                theme::label("", 12., theme::MUTED),
                Node {
                    padding: UiRect::axes(px(8), px(3)),
                    ..default()
                },
            ));
        });
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum Choice {
    Empty,
    Checked,
    Excluded,
}

fn importable(item: &Item, library: &Library) -> bool {
    let id = library_id(&item.guid);
    !library.available(&id) && !library.excluded(&id)
}

fn library_id(guid: &str) -> String {
    format!("synty.pack.{guid}")
}

fn unavailable(action: Action, browser: &Browser, library: &scenery_library::Library) -> bool {
    match action {
        Action::Show(_) => false,
        Action::Refresh | Action::Pack(_) => browser.job.is_some(),
        Action::Item(_) | Action::Category(_) => false,
        Action::CheckItem(_) => browser.importing(),
        Action::SelectAll | Action::ClearAll => {
            let from = if matches!(action, Action::SelectAll) {
                Choice::Empty
            } else {
                Choice::Checked
            };
            browser.importing()
                || browser.category == 0
                || !browser
                    .category_items()
                    .any(|item| browser.choice(&item.guid, library) == from)
        }
        Action::Preview => browser.item().is_none() || browser.job.is_some(),
        Action::ImportSelected | Action::ImportAll => {
            browser.job.is_some()
                || !browser.items().iter().any(|item| {
                    (matches!(action, Action::ImportAll) || browser.marked.contains(&item.guid))
                        && importable(item, library)
                })
        }
    }
}

fn activate(
    event: On<Activate>,
    actions: Query<&Action>,
    mut browser: ResMut<Browser>,
    mut session: ResMut<Session>,
    mut library: ResMut<Library>,
    mount: Res<scenery_library::Mount>,
) {
    let Ok(&action) = actions.get(event.entity) else {
        return;
    };
    if !session.ui.assets_open
        || workspace::busy(&session)
        || (!browser.open && !matches!(action, Action::Show(_)))
        || unavailable(action, &browser, &library)
    {
        return;
    }
    match action {
        Action::Show(open) => {
            if browser.open != open {
                browser.open = open;
                std::mem::swap(
                    &mut session.ui.assets_height,
                    &mut browser.other_dock_height,
                );
                session.assets.selected = None;
            }
            if open && browser.packs.is_empty() && browser.job.is_none() {
                browser.discover();
            }
        }
        Action::Refresh => {
            browser.hide_preview(&mount);
            browser.discover();
        }
        Action::Pack(index) => {
            browser.hide_preview(&mount);
            browser.select_pack(index);
        }
        Action::Category(index) => {
            browser.category = index;
            browser.repopulate = true;
        }
        Action::Item(index) => {
            browser.selected = Some(index);
            browser.hide_preview(&mount);
        }
        Action::CheckItem(_) => {}
        Action::SelectAll | Action::ClearAll => {
            let (from, to) = if matches!(action, Action::SelectAll) {
                (Choice::Empty, Choice::Checked)
            } else {
                (Choice::Checked, Choice::Empty)
            };
            let ids: Vec<_> = browser
                .category_items()
                .filter(|item| browser.choice(&item.guid, &library) == from)
                .map(|item| item.guid.clone())
                .collect();
            browser.set_choice(&ids, to, &mut library);
        }
        Action::Preview | Action::ImportSelected | Action::ImportAll => {
            let (Some(active), Some(index)) = (browser.active, &browser.indexed) else {
                return;
            };
            let preview = matches!(action, Action::Preview);
            let mut ids: Vec<_> = if preview {
                browser
                    .item()
                    .map(|item| item.guid.clone())
                    .into_iter()
                    .collect()
            } else {
                browser
                    .items()
                    .iter()
                    .filter(|item| {
                        (matches!(action, Action::ImportAll) || browser.marked.contains(&item.guid))
                            && importable(item, &library)
                    })
                    .map(|item| item.guid.clone())
                    .collect()
            };
            if ids.is_empty() {
                return;
            }
            let total = ids.len();
            let mut retained = Vec::new();
            ids.retain(|guid| {
                if let Some(asset) = library.assets.get(&library_id(guid)) {
                    retained.push((guid.clone(), asset.clone()));
                    false
                } else {
                    true
                }
            });
            let job =
                browser
                    .config
                    .convert(&browser.packs[active], &index.archive_hash, ids, retained);
            let kind = if preview {
                JobKind::Preview
            } else {
                JobKind::Import
            };
            let status = if preview {
                "Preparing 3D preview…".into()
            } else {
                format!("Importing 0 / {total}…")
            };
            browser.begin(kind, job, total, status);
        }
    }
}

fn toggle_item(
    event: On<ValueChange<bool>>,
    actions: Query<&Action, With<Checkbox>>,
    windows: Query<&Window>,
    session: Res<Session>,
    mut browser: ResMut<Browser>,
    mut library: ResMut<Library>,
) {
    let Ok(&Action::CheckItem(index)) = actions.get(event.source) else {
        return;
    };
    if !browser.open
        || browser.importing()
        || !session.ui.assets_open
        || workspace::busy(&session)
        || !windows.single().is_ok_and(|window| window.focused)
    {
        return;
    }
    if let Some(item) = browser.items().get(index) {
        let guid = item.guid.clone();
        let choice = match browser.choice(&guid, &library) {
            Choice::Empty => Choice::Checked,
            Choice::Checked => Choice::Excluded,
            Choice::Excluded => Choice::Empty,
        };
        browser.set_choice(&[guid], choice, &mut library);
    }
}

fn poll(
    mut browser: ResMut<Browser>,
    mut library: ResMut<scenery_library::Library>,
    mount: Res<scenery_library::Mount>,
    mut session: ResMut<Session>,
    mut requests: ResMut<workspace::Requests>,
) {
    let Some(job) = &browser.job else { return };
    let next = job
        .events
        .lock()
        .unwrap_or_else(std::sync::PoisonError::into_inner)
        .try_recv();
    let event = match next {
        Ok(event) => event,
        Err(std::sync::mpsc::TryRecvError::Empty) => return,
        Err(std::sync::mpsc::TryRecvError::Disconnected) => {
            Event::Finished(Err("Pack worker stopped".into()))
        }
    };
    match event {
        Event::Discovered(packs) => {
            browser.packs = packs;
            browser.refresh = true;
            browser.status = if browser.packs.is_empty() {
                format!("No Unity packages in {}", browser.config.root.display())
            } else {
                format!(
                    "{} local packs · choose a pack",
                    browser.packs.len().saturating_sub(1)
                )
            };
        }
        Event::Indexed(index, marked) => {
            browser.categories = index
                .items
                .iter()
                .map(|item| item.category.clone())
                .collect::<BTreeSet<_>>()
                .into_iter()
                .collect();
            browser.indexed = Some(index);
            browser.marked = marked;
            browser.status = format!(
                "{} static prefab candidates · {} checked",
                browser.items().len(),
                browser.checked_count(&library)
            );
            browser.refresh = true;
            browser.repopulate = true;
        }
        Event::Converted(guid, result) => {
            let show = matches!(job.kind, JobKind::Preview);
            let result = result.and_then(|asset| {
                if show {
                    if browser.item().is_some_and(|item| item.guid == guid) {
                        browser.hide_preview(&mount);
                        let file = format!("preview/{}", asset.entry.file);
                        mount.insert(&file, &asset);
                        browser.preview = Some((file, asset.entry.bounds));
                    }
                } else {
                    let id = &asset.entry.id;
                    if library.excluded(id) {
                        return Err("This prefab is always excluded".into());
                    }
                    if library.assets.contains_key(id) {
                        library.restrictions = browser.config.restore(id)?;
                    } else {
                        let hash = asset.entry.source["archive_sha256"]
                            .as_str()
                            .ok_or("Missing source archive hash")?;
                        browser.config.approve(hash, &guid, &asset, &library)?;
                        // Ordinals belong to the old snapshot.
                        session.assets.selected = None;
                        requests.add_scenery = None;
                        requests.toggle_scenery_set = None;
                        mount.insert(&asset.entry.file, &asset);
                        library.assets.insert(id.clone(), *asset);
                    }
                }
                Ok(())
            });
            if let Err(error) = &result {
                browser.failures.insert(guid, error.clone());
            } else {
                browser.failures.remove(&guid);
            }
            let job = browser.job.as_mut().expect("received event while busy");
            job.done += 1;
            job.successes += usize::from(result.is_ok());
            browser.status = if show {
                match result {
                    Ok(()) => "Preview prepared · choose Use in Theia to queue this asset".into(),
                    Err(error) => format!("Preview failed. {error}"),
                }
            } else {
                format!(
                    "Importing {} / {} · {} added · {} failed",
                    job.done,
                    job.total,
                    job.successes,
                    job.done - job.successes
                )
            };
        }
        Event::Finished(result) => {
            let job = browser.job.take().expect("finished active job");
            if let Err(error) = result {
                browser.status = format!(
                    "Pack operation stopped after {} / {}. {error}",
                    job.done, job.total
                );
            } else if matches!(job.kind, JobKind::Import) {
                browser.status = format!(
                    "{} imported into Models · {} failed",
                    job.successes,
                    job.total - job.successes
                );
            }
        }
    }
}

fn matches(query: &str, text: &str) -> bool {
    let text = asset_classification::normalise(text);
    query.split_whitespace().all(|word| text.contains(word))
}

#[allow(clippy::too_many_arguments, clippy::type_complexity)]
fn sync(
    mut commands: Commands,
    session: Res<Session>,
    mut browser: ResMut<Browser>,
    library: Res<scenery_library::Library>,
    mut focus: ResMut<InputFocus>,
    fields: Query<(Entity, &Search, &EditableText)>,
    mut views: Query<(&ViewFor, &mut Node)>,
    layout: (
        Query<
            (Entity, Has<PackList>, Has<Categories>),
            Or<(With<PackList>, With<Categories>, With<Items>)>,
        >,
        Query<&ChildOf>,
        Query<&mut ScrollPosition>,
    ),
    mut labels: Query<
        (&mut Text, Has<Status>, Has<ResultCount>, Option<&ItemLabel>),
        Or<(
            With<Detail>,
            With<Status>,
            With<ResultCount>,
            With<ItemLabel>,
        )>,
    >,
    mut actions: Query<(
        Entity,
        &Action,
        Has<InteractionDisabled>,
        Has<Checked>,
        Has<Excluded>,
        Option<&mut theme::Variant>,
    )>,
) {
    let (containers, parents, mut scroll) = layout;
    for (view, mut node) in &mut views {
        let display = if view.0 == browser.open {
            Display::Flex
        } else {
            Display::None
        };
        if node.display != display {
            node.display = display;
        }
    }
    let visible = browser.open && session.ui.assets_open && session.play.is_none();
    for (entity, search, text) in &fields {
        if !visible {
            if focus.get() == Some(entity) {
                focus.clear();
            }
            continue;
        }
        let query = asset_classification::normalise(&text.value().to_string());
        if search.0 && query != browser.pack_query {
            browser.pack_query = query;
            browser.refresh = true;
        } else if !search.0 && query != browser.item_query {
            browser.item_query = query;
            browser.repopulate = true;
        }
    }
    // Tabs remain usable in either mode. Their selected state is meaningful
    // even before the user has opened their first local archive.
    for (entity, action, disabled, checked, excluded, variant) in &mut actions {
        if !visible && !matches!(action, Action::Show(_)) {
            continue;
        }
        let block = unavailable(*action, &browser, &library);
        if block != disabled {
            if block {
                commands.entity(entity).insert(InteractionDisabled);
            } else {
                commands.entity(entity).remove::<InteractionDisabled>();
            }
        }
        if let Action::CheckItem(index) = *action {
            let choice = browser
                .items()
                .get(index)
                .map_or(Choice::Empty, |item| browser.choice(&item.guid, &library));
            if (choice == Choice::Checked) != checked {
                if checked {
                    commands.entity(entity).remove::<Checked>();
                } else {
                    commands.entity(entity).insert(Checked);
                }
            }
            if (choice == Choice::Excluded) != excluded {
                if excluded {
                    commands.entity(entity).remove::<Excluded>();
                } else {
                    commands.entity(entity).insert(Excluded);
                }
            }
            continue;
        }
        let Some(mut variant) = variant else { continue };
        let selected = match action {
            Action::Show(open) => *open == browser.open,
            Action::Pack(index) => Some(*index) == browser.active,
            Action::Item(index) => Some(*index) == browser.selected,
            Action::Category(index) => *index == browser.category,
            _ => false,
        };
        *variant = if block {
            theme::Variant::Disabled
        } else if selected {
            theme::Variant::Active
        } else {
            theme::Variant::Default
        };
    }
    if !visible {
        return;
    }
    if browser.repopulate {
        browser.matches = browser
            .items()
            .iter()
            .enumerate()
            .filter(|(_, item)| {
                browser
                    .active_category()
                    .is_none_or(|cat| cat == item.category)
                    && matches(&browser.item_query, &item.path)
            })
            .map(|(i, _)| i)
            .collect();
    }
    for (entity, pack_list, categories) in &containers {
        if (pack_list || categories) && !browser.refresh
            || !pack_list && !categories && !browser.repopulate
        {
            continue;
        }
        if let Some(parent) = parents
            .iter_ancestors(entity)
            .find(|parent| scroll.contains(*parent))
            && let Ok(mut position) = scroll.get_mut(parent)
        {
            *position = ScrollPosition::default();
        }
        commands
            .entity(entity)
            .despawn_children()
            .with_children(|parent| {
                if pack_list {
                    for (index, pack) in browser
                        .packs
                        .iter()
                        .enumerate()
                        .filter(|(_, pack)| matches(&browser.pack_query, &pack.label))
                    {
                        parent.spawn(button(Action::Pack(index), &pack.label));
                    }
                } else if categories {
                    if !browser.categories.is_empty() {
                        parent.spawn(button(Action::Category(0), "All categories"));
                        for (index, name) in browser.categories.iter().enumerate() {
                            parent.spawn(button(Action::Category(index + 1), name));
                        }
                    }
                } else {
                    for index in &browser.matches {
                        let item = &browser.items()[*index];
                        parent
                            .spawn((
                                Action::Item(*index),
                                Button,
                                Hovered::default(),
                                theme::Variant::Default,
                                BackgroundColor(theme::Variant::Default.background(false)),
                                Node {
                                    width: px(125),
                                    min_height: px(124),
                                    padding: UiRect::all(px(6)),
                                    flex_direction: FlexDirection::Column,
                                    align_items: AlignItems::Center,
                                    row_gap: px(3),
                                    ..default()
                                },
                            ))
                            .with_children(|card| {
                                if item.thumbnail
                                    && let Some(index) = &browser.indexed
                                {
                                    card.spawn((
                                        Thumbnail(
                                            browser.config.thumbnail(
                                                item.archive_hash
                                                    .as_deref()
                                                    .unwrap_or(&index.archive_hash),
                                                &item.guid,
                                            ),
                                        ),
                                        Pickable::IGNORE,
                                        Node {
                                            width: px(74),
                                            height: px(74),
                                            flex_shrink: 0.,
                                            ..default()
                                        },
                                    ));
                                }
                                card.spawn((
                                    Pickable::IGNORE,
                                    theme::label(&item.name, 12., theme::BODY),
                                ));
                                card.spawn((
                                    Pickable::IGNORE,
                                    ItemLabel(*index),
                                    theme::Secondary,
                                    theme::label("", 11., theme::MUTED),
                                ));
                                theme::checkbox::spawn(
                                    card,
                                    (Action::CheckItem(*index), TabIndex(0)),
                                    "Use in Theia",
                                );
                            });
                    }
                }
            });
    }
    browser.refresh = false;
    browser.repopulate = false;
    for (mut text, status, count, item_label) in &mut labels {
        let value = if status {
            browser.status.clone()
        } else if count {
            format!("{} assets", browser.matches.len())
        } else if let Some(&ItemLabel(index)) = item_label {
            let Some(item) = browser.items().get(index) else {
                continue;
            };
            let id = library_id(&item.guid);
            let badge = if library.excluded(&id) {
                "Always excluded"
            } else if browser.failures.contains_key(&item.guid) {
                "Conversion failed"
            } else if library.available(&id) {
                "Imported"
            } else {
                &item.category
            };
            badge.into()
        } else {
            browser.item().map_or_else(
                || {
                    format!(
                        "{} checked for import · Select an asset to preview",
                        browser.checked_count(&library)
                    )
                },
                |item| {
                    let source = item
                        .path
                        .strip_prefix("Assets/Synty/")
                        .unwrap_or(&item.path);
                    browser
                        .failures
                        .get(&item.guid)
                        .map_or_else(|| source.to_owned(), |error| format!("{source} · {error}"))
                },
            )
        };
        if text.0 != value {
            text.0 = value;
        }
    }
}

type ReportControl = (
    &'static Action,
    &'static ComputedNode,
    &'static bevy::ui::UiGlobalTransform,
    Has<InteractionDisabled>,
    Has<Checked>,
    Has<Excluded>,
    Option<&'static CalculatedClip>,
);
type ReportScrollbar = (
    &'static bevy::ui_widgets::Scrollbar,
    &'static ComputedNode,
    &'static UiGlobalTransform,
    &'static InheritedVisibility,
);

#[derive(bevy::ecs::system::SystemParam)]
pub(super) struct Report<'w, 's> {
    browser: Option<Res<'w, Browser>>,
    library: Res<'w, Library>,
    scale: Res<'w, bevy::ui::UiScale>,
    actions: Query<'w, 's, ReportControl>,
    fields: Query<
        'w,
        's,
        (
            &'static Search,
            &'static ComputedNode,
            &'static bevy::ui::UiGlobalTransform,
            &'static EditableText,
        ),
    >,
    thumbnails: Query<'w, 's, &'static ImageNode, With<Thumbnail>>,
    images: Res<'w, Assets<Image>>,
    scroll_panes: Query<'w, 's, (&'static scrolling::Pane, &'static ScrollPosition)>,
    scrollbars: Query<'w, 's, ReportScrollbar>,
}

impl Report<'_, '_> {
    pub fn snapshot(&self) -> serde_json::Value {
        let Some(browser) = &self.browser else {
            return serde_json::Value::Null;
        };
        let centre = |node: &ComputedNode, transform: &bevy::ui::UiGlobalTransform| {
            (transform.affine().translation * node.inverse_scale_factor() * self.scale.0).to_array()
        };
        let controls: Vec<_> = self.actions.iter().filter(|(_, node, transform, _, _, _, clip)| {
            node.size().min_element() > 0.
                && clip.is_none_or(|clip| clip.contains_point(transform.affine().translation))
            }).map(|(action, node, transform, disabled, checked, excluded, _)| {
                let label = match *action {
                    Action::Pack(i) => browser.packs.get(i).map(|pack| &pack.label),
                    Action::Category(i) => i.checked_sub(1).and_then(|i| browser.categories.get(i)),
                    Action::Item(i) | Action::CheckItem(i) => browser.items().get(i).map(|item| &item.name),
                    _ => None,
                };
                serde_json::json!({"action":format!("{action:?}"), "label":label, "centre":centre(node, transform), "disabled":disabled, "checked":checked, "excluded":excluded})
            }).collect();
        let fields: Vec<_> = self.fields.iter().filter(|(_, node, _, _)| node.size().min_element() > 0.)
            .map(|(search, node, transform, text)| serde_json::json!({
                "pack":search.0, "centre":centre(node, transform), "value":text.value().to_string()
            })).collect();
        let scrollbar = self
            .scrollbars
            .iter()
            .find_map(|(bar, node, pose, visibility)| {
                let (scope, position) = self.scroll_panes.get(bar.target).ok()?;
                (matches!(scope, scrolling::Pane::PackAssets) && visibility.get()).then(|| {
                    serde_json::json!({ "centre":centre(node, pose),
                    "height":node.size().y * node.inverse_scale_factor() * self.scale.0,
                    "position": position.y })
                })
            });
        serde_json::json!({
            "open":browser.open,
            "active":browser.active.and_then(|i| browser.packs.get(i)).map(|pack| &pack.label),
            "indexed":browser.items().len(), "marked":browser.checked_count(&self.library),
            "selected":browser.item().map(|item| &item.guid),
            "busy":browser.job.is_some(), "status":browser.status, "failures":browser.failures,
            "source_thumbnails":self.thumbnails.iter().filter(|image| self.images.contains(&image.image)).count(),
            "controls":controls, "search":fields, "scrollbar":scrollbar
        })
    }
}

fn load_thumbnails(
    mut commands: Commands,
    server: Res<AssetServer>,
    placeholders: Query<
        (
            Entity,
            &Thumbnail,
            &ComputedNode,
            &UiGlobalTransform,
            &CalculatedClip,
        ),
        Without<ImageNode>,
    >,
) {
    for (entity, source, node, transform, clip) in &placeholders {
        if node.size().min_element() > 0. && clip.contains_point(transform.affine().translation) {
            commands
                .entity(entity)
                .insert(ImageNode::new(server.load(source.0.clone())));
        }
    }
}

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

pub(super) fn plugin(app: &mut App) {
    app.add_observer(activate)
        .add_observer(toggle_item)
        .add_systems(PreUpdate, poll)
        .add_zone_systems(sync.before(panels::resize).before(keyboard))
        .add_systems(
            PostUpdate,
            (
                finish_search.after(bevy::text::EditableTextSystems),
                load_thumbnails.after(bevy::ui::UiSystems::PostLayout),
            ),
        );
}
