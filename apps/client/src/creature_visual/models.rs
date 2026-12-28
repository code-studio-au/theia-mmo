//! Snapshot only the species referenced by this validated population. Groups
//! can share a rig, texture, portrait and animation graph while retaining names.
use super::*;
use bevy::asset::{
    AssetApp, LoadState,
    io::{
        AssetSourceBuilder,
        memory::{Dir, MemoryAssetReader, Value},
    },
};
use std::{collections::BTreeMap, io::Read, path::Path, sync::Arc};
use theia_network::simulation::population::configuration::Presentation;

const DEFAULT_MODEL: &str = "creature.glb";
const MAX_PORTRAIT: u64 = 256 * 1024;

#[derive(Default)]
pub(crate) struct Library {
    files: BTreeMap<&'static str, (Kind, Vec<u8>)>,
    portraits: BTreeMap<&'static str, Vec<u8>>,
    names: BTreeMap<Kind, String>,
}

fn portrait(path: &Path) -> Option<Vec<u8>> {
    let png = path.with_extension("png").canonicalize().ok()?;
    if png.parent() != path.parent() || !png.is_file() {
        return None;
    }
    let mut bytes = Vec::new();
    std::fs::File::open(png)
        .ok()?
        .take(MAX_PORTRAIT + 1)
        .read_to_end(&mut bytes)
        .ok()?;
    // Check dimensions before dispatching to the standard Bevy PNG loader.
    (bytes.len() <= MAX_PORTRAIT as usize
        && bytes.starts_with(b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR\0\0\0\xc0\0\0\0\xc0"))
    .then_some(bytes)
}

impl Library {
    pub(crate) fn parse(
        args: &mut Vec<String>,
        enabled: bool,
        population: Option<&Presentation>,
    ) -> Result<Self, Box<dyn std::error::Error>> {
        let mut library = Self::default();
        if let Some(i) = args.iter().position(|s| s == "--creature-asset") {
            args.remove(i);
            if i >= args.len() || !enabled {
                return Err("--creature-asset needs a GLB and predicted creature combat".into());
            }
            let path = Path::new(&args.remove(i)).canonicalize()?;
            library.files.insert(
                DEFAULT_MODEL,
                (Kind::Creature, crate::creature_asset::read(&path)?),
            );
        }
        if let Some(population) = population {
            library.names = population.enemy_names();
            let enemies = population.enemy_models();
            let animals = population.wildlife_models();
            for (kind, path) in enemies.iter().chain(animals) {
                library.include(*kind, path)?;
            }
        }
        Ok(library)
    }

    fn include(&mut self, kind: Kind, path: &Path) -> Result<(), String> {
        let name = kind
            .enemy_file()
            .or_else(|| kind.wildlife_file())
            .ok_or("Unbound creature model")?;
        if let std::collections::btree_map::Entry::Vacant(slot) = self.files.entry(name) {
            let clips = crate::creature_asset::wildlife_clips(kind);
            let bytes = crate::creature_asset::read_with_clips(path, clips)
                .map_err(|e| format!("{name}: {e}"))?;
            slot.insert((kind, bytes));
            if let Some(png) = portrait(path) {
                self.portraits.insert(name, png);
            }
        }
        Ok(())
    }
    pub(crate) fn len(&self) -> usize {
        self.files.len()
    }

    pub(crate) fn install(self, app: &mut App) {
        if self.files.is_empty() {
            return;
        }
        if !self.names.is_empty()
            || self
                .files
                .values()
                .any(|(kind, _)| kind.wildlife_id().is_some())
        {
            super::nameplates::install(app);
        }
        self.mount(app);
        app.add_systems(
            Update,
            prepare
                .after(crate::combat::Presentation)
                .before(crate::targeting::Presentation),
        )
        .add_systems(
            Update,
            (update, loot::animate)
                .chain()
                .after(crate::targeting::Presentation),
        );
    }

    fn mount(self, app: &mut App) {
        let root = Dir::default();
        let mut names = Vec::with_capacity(self.files.len());
        for (name, (kind, bytes)) in self.files {
            names.push((name, kind));
            root.insert_asset(Path::new(name), Value::Vec(Arc::new(bytes)));
        }
        let portraits: Vec<_> = self.portraits.keys().copied().collect();
        for (name, bytes) in self.portraits {
            root.insert_asset(
                &Path::new(name).with_extension("png"),
                Value::Vec(Arc::new(bytes)),
            );
        }
        app.register_asset_source(
            "creature",
            AssetSourceBuilder::new(move || Box::new(MemoryAssetReader { root: root.clone() })),
        );
        app.insert_resource(Pending {
            names: self.names,
            ..default()
        })
        .insert_resource(Queued { names, portraits });
    }
}

#[derive(Resource)]
pub(crate) struct Portraits(pub(crate) BTreeMap<&'static str, Handle<Image>>);

// Register immutable sources before AssetPlugin starts, but leave decoding,
// animation graphs and the load deadline until the player enters the world.
#[derive(Resource)]
struct Queued {
    names: Vec<(&'static str, Kind)>,
    portraits: Vec<&'static str>,
}

impl Queued {
    fn start(self, world: &mut World) {
        let server = world.resource::<AssetServer>();
        let models = self
            .names
            .into_iter()
            .map(|(file, kind)| (file, (kind, server.load(format!("creature://{file}")))))
            .collect();
        let portraits = self
            .portraits
            .into_iter()
            .map(|file| {
                (
                    file,
                    server.load(format!("creature://{}.png", file.trim_end_matches(".glb"))),
                )
            })
            .collect();
        world.insert_resource(Loading {
            models,
            started: Instant::now(),
        });
        world.insert_resource(Portraits(portraits));
    }
}

#[derive(Resource)]
struct Loading {
    models: BTreeMap<&'static str, (Kind, Handle<Gltf>)>,
    started: Instant,
}

#[derive(Default)]
pub(super) struct Model {
    pub scene: Handle<WorldAsset>,
    pub graph: Handle<AnimationGraph>,
    pub nodes: Vec<AnimationNodeIndex>,
    pub durations: Vec<f32>,
}

#[derive(Resource, Default)]
pub(super) struct Catalog {
    pub models: BTreeMap<&'static str, Model>,
    pub ring: Handle<Mesh>,
}
impl Catalog {
    pub fn get(&self, kind: Kind) -> Option<&Model> {
        self.models.get(
            kind.enemy_file()
                .or_else(|| kind.wildlife_file())
                .unwrap_or(DEFAULT_MODEL),
        )
    }
}

pub(super) fn ready(world: &World) -> bool {
    !world.contains_resource::<Queued>()
        && (!world.contains_resource::<Loading>() || world.contains_resource::<Catalog>())
}

fn bind(world: &mut World, handle: &Handle<Gltf>, kind: Kind) -> Result<Model, String> {
    let names = crate::creature_asset::wildlife_clips(kind);
    let gltf = world
        .resource::<Assets<Gltf>>()
        .get(handle)
        .ok_or("Missing creature model")?;
    if gltf.skins.len() != 1
        || gltf.meshes.len() != 1
        || gltf.materials.len() != 1
        || gltf.named_animations.len() != names.len()
    {
        return Err("Unexpected creature skin/mesh/material/animation contract".into());
    }
    let scene = gltf.default_scene.clone().ok_or("Missing creature scene")?;
    let mut clips = Vec::new();
    let mut durations = Vec::new();
    for &name in names {
        let handle = gltf
            .named_animations
            .get(name)
            .ok_or_else(|| format!("Missing creature clip {name}"))?
            .clone();
        let duration = world
            .resource::<Assets<AnimationClip>>()
            .get(&handle)
            .ok_or("Missing creature clip data")?
            .duration();
        // The existing fox idle cycle lasts slightly over seven seconds.
        if !duration.is_finite()
            || duration <= 0.
            || (kind.wildlife_id().is_none() && duration > 6.)
        {
            return Err(format!("Invalid {name} duration {duration}"));
        }
        clips.push(handle);
        durations.push(duration);
    }
    let (graph, nodes) = AnimationGraph::from_clips(clips);
    let graph = world.resource_mut::<Assets<AnimationGraph>>().add(graph);
    Ok(Model {
        scene,
        graph,
        nodes,
        durations,
    })
}

pub(super) fn load(world: &mut World) -> Result<bool, String> {
    if world.contains_resource::<Catalog>() {
        return Ok(true);
    }
    if crate::frontend::active(world) {
        return Ok(false);
    }
    if let Some(queue) = world.remove_resource::<Queued>() {
        queue.start(world);
    }
    let loading = world.resource::<Loading>();
    let server = world.resource::<AssetServer>();
    for (file, (_, handle)) in &loading.models {
        if let LoadState::Failed(e) = server.load_state(handle.id()) {
            return Err(format!("Loading {file}: {e}"));
        }
        if !server.is_loaded_with_dependencies(handle.id()) {
            if loading.started.elapsed().as_secs() > 60 {
                return Err(format!("{file} failed to load within 60 seconds"));
            }
            return Ok(false);
        }
    }
    let mut models = BTreeMap::new();
    for (file, (kind, handle)) in loading.models.clone() {
        models.insert(
            file,
            bind(world, &handle, kind).map_err(|e| format!("{file}: {e}"))?,
        );
    }
    let ring = world
        .resource_mut::<Assets<Mesh>>()
        .add(Annulus::new(0.72, 0.78));
    world.insert_resource(Catalog { models, ring });
    Ok(true)
}

#[cfg(test)]
mod tests {
    use super::*;
    use theia_network::targeting::Enemy;
    fn kind(species: &str, group: u64) -> Kind {
        Kind::Enemy {
            enemy: Enemy::from_model(&format!("theia.foe.{species}.9")).unwrap(),
            group,
            neutral: false,
        }
    }

    #[test]
    fn frontend_keeps_creatures_queued_without_starting_a_deadline() {
        let mut app = App::new();
        crate::frontend::install(&mut app, Default::default(), false);
        Library::default().mount(&mut app);
        let world = app.world_mut();
        // No AssetServer exists. Even repeated menu frames must not request it.
        for _ in 0..2 {
            assert!(!load(world).unwrap());
            assert!(!ready(world));
            assert!(world.contains_resource::<Queued>());
            assert!(!world.contains_resource::<Loading>());
        }
    }

    #[test]
    fn legacy_ranks_keep_the_wolf_and_reused_rigs_keep_distinct_names() {
        let a = kind("pirate", 5);
        let b = kind("pirate", 6);
        let pending = Pending {
            names: BTreeMap::from([(a, "Rockpool Runner".into()), (b, "River Watch".into())]),
            ..default()
        };
        let catalog = Catalog {
            models: BTreeMap::from([(DEFAULT_MODEL, default()), ("pirate.glb", default())]),
            ..default()
        };
        assert_eq!(pending.name(a), "Rockpool Runner");
        assert_eq!(pending.name(b), "River Watch");
        assert!(std::ptr::eq(
            catalog.get(a).unwrap(),
            catalog.get(b).unwrap()
        ));
        assert!(!std::ptr::eq(
            catalog.get(a).unwrap(),
            catalog.get(Kind::DangerousWolf).unwrap()
        ));
        assert_eq!(pending.name(Kind::VeteranDangerousWolf), "Wolf");
        assert_eq!(pending.name(Kind::Rabbit), "Rabbit");
        assert_eq!(pending.name(kind("goblin", 7)), "Goblin");
        assert!(catalog.get(kind("goblin", 7)).is_none());
    }

    #[test]
    #[ignore = "Set THEIA_ENEMY_RIGS to a directory of locally licensed enemy models"]
    fn all_imported_rigs_load_and_move_in_each_six_clip_state() {
        check_rigs("THEIA_ENEMY_RIGS", &crate::creature_asset::NAMES);
    }
    #[test]
    #[ignore = "Set THEIA_FAUNA_RIGS to a directory of locally licensed wildlife models"]
    fn all_imported_wildlife_rigs_move() {
        check_rigs("THEIA_FAUNA_RIGS", &["Idle", "Walk", "Run"]);
    }
    fn check_rigs(variable: &str, clips: &[&str]) {
        use std::time::Duration;
        let directory = std::path::PathBuf::from(std::env::var_os(variable).unwrap())
            .canonicalize()
            .unwrap();
        let mut library = Library::default();
        let mut kinds = Vec::new();
        for file in std::fs::read_dir(&directory).unwrap() {
            let path = file.unwrap().path();
            if path.extension().is_none_or(|e| e != "glb") {
                continue;
            }
            let species = path.file_stem().unwrap().to_str().unwrap();
            let actor = if let Some(animal) = Kind::wildlife(&format!("theia.wildlife.{species}")) {
                animal
            } else if Enemy::from_model(&format!("theia.foe.{species}.9")).is_some() {
                kind(species, kinds.len() as u64 + 1)
            } else {
                continue;
            };
            assert_eq!(crate::creature_asset::wildlife_clips(actor), clips);
            library.include(actor, &path).unwrap();
            library.include(actor, &path).unwrap();
            kinds.push(actor);
        }
        assert!(!kinds.is_empty());
        assert_eq!(library.len(), kinds.len());
        let mut app = App::new();
        library.mount(&mut app);
        app.add_plugins((
            MinimalPlugins,
            AssetPlugin::default(),
            TransformPlugin,
            bevy::world_serialization::WorldSerializationPlugin,
            bevy::mesh::MeshPlugin,
            bevy::image::ImagePlugin::default(),
            bevy::animation::AnimationPlugin,
            bevy::gltf::GltfPlugin::default(),
        ))
        .insert_resource(bevy::time::TimeUpdateStrategy::ManualDuration(
            Duration::from_secs_f32(1. / 60.),
        ));
        // A rendered game registers this through TexturePlugin. The headless
        // fixture deliberately has no renderer or compressed GPU texture support.
        app.register_asset_loader(bevy::image::ImageLoader::new(
            bevy::image::CompressedImageFormats::NONE,
        ));
        app.finish();
        app.cleanup();
        let start = Instant::now();
        loop {
            app.update();
            if load(app.world_mut()).unwrap() {
                break;
            }
            assert!(start.elapsed() < Duration::from_secs(30));
            std::thread::sleep(Duration::from_millis(3));
        }
        let roots: Vec<_> = kinds
            .iter()
            .map(|kind| {
                let model = app.world().resource::<Catalog>().get(*kind).unwrap();
                let scene = model.scene.clone();
                app.world_mut()
                    .spawn((WorldAssetRoot(scene), pose(*kind)))
                    .id()
            })
            .collect();
        for _ in 0..4 {
            app.update();
        }
        let mut rigs = Vec::new();
        for (&root, &kind) in roots.iter().zip(&kinds) {
            let descendants = crate::reference_scene::descendants(app.world(), root);
            let players: Vec<_> = descendants
                .iter()
                .filter(|e| app.world().get::<AnimationPlayer>(**e).is_some())
                .copied()
                .collect();
            assert_eq!(players.len(), 1, "{kind:?}");
            assert!(
                descendants
                    .iter()
                    .any(|e| app.world().get::<Mesh3d>(*e).is_some()),
                "{kind:?}"
            );
            let model = app.world().resource::<Catalog>().get(kind).unwrap();
            let graph = model.graph.clone();
            app.world_mut()
                .entity_mut(players[0])
                .insert(AnimationGraphHandle(graph));
            rigs.push((kind, players[0], descendants));
        }
        let bones = |app: &App| {
            rigs.iter()
                .map(|(_, _, descendants)| {
                    descendants
                        .iter()
                        .filter_map(|e| app.world().get::<Transform>(*e).copied())
                        .collect::<Vec<_>>()
                })
                .collect::<Vec<_>>()
        };
        for (index, clip) in clips.iter().enumerate() {
            for (kind, player, _) in &rigs {
                let model = app.world().resource::<Catalog>().get(*kind).unwrap();
                let node = model.nodes[index];
                let speed = model.durations[index] * 4.;
                app.world_mut()
                    .get_mut::<AnimationPlayer>(*player)
                    .unwrap()
                    .stop_all()
                    .play(node)
                    .set_speed(speed);
            }
            app.update();
            let first = bones(&app);
            for _ in 0..6 {
                app.update();
            }
            for (k, (a, b)) in kinds.iter().zip(first.iter().zip(bones(&app))) {
                assert_ne!(
                    a,
                    &b,
                    "{} {clip} did not animate",
                    k.enemy_file().or_else(|| k.wildlife_file()).unwrap()
                );
                assert!(b.iter().all(|t| t.translation.is_finite()
                    && t.rotation.is_finite()
                    && t.scale.is_finite()));
            }
        }
        let portraits = &app.world().resource::<Portraits>().0;
        assert!(
            portraits
                .values()
                .all(|h| app.world().resource::<Assets<Image>>().get(h).is_some())
        );
        println!(
            "Loaded {} rigs, {} clips, {} portraits",
            rigs.len(),
            rigs.len() * clips.len(),
            portraits.len()
        );
    }
}
