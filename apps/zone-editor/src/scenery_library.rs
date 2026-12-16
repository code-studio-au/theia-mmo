//! Hash-checked local GLBs served through Bevy's asset loader.
use super::*;
use bevy::asset::{
    AssetApp,
    io::{
        AssetReader, AssetReaderError, AssetSourceBuilder, PathStream, Reader, VecReader,
        memory::{MemoryAssetReader, Value},
    },
};
use serde::Deserialize;
use std::{
    borrow::Cow,
    collections::BTreeMap,
    io::{self, Read},
    path::Path,
    sync::{Arc, RwLock},
};

pub(super) const MAX_LIBRARY_BYTES: usize = 256 * 1024 * 1024;
const MAX_CATALOG_BYTES: usize = 768 * 1024;
pub(super) const MAX_CATALOG_ASSETS: usize = 512;
#[derive(Clone, Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Entry {
    pub id: String,
    pub name: String,
    pub category: String,
    pub file: String,
    pub bytes: usize,
    pub sha256: String,
    pub bounds: [[f64; 3]; 2],
    pub triangles: usize,
    pub source: serde_json::Value,
    #[serde(default)]
    pub collision: Option<scenery_collision::Binding>,
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn catalog_checks_bytes_paths_and_keeps_validated_snapshot_immutable() {
        let root = std::env::temp_dir().join(format!(
            "theia-scenery-library-{}-{}",
            std::process::id(),
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        std::fs::create_dir(&root).unwrap();
        let bytes = b"CPU integrity fixture; the GLB loader is checked separately";
        let hash: String = theia_network::terrain::sha256(bytes)
            .iter()
            .map(|b| format!("{b:02x}"))
            .collect();
        let asset = root.join(format!("{hash}.glb"));
        std::fs::write(&asset, bytes).unwrap();
        let path = root.join("catalog.json");
        let mut catalog = serde_json::json!({"schema":1,"id":"theia.scenery.test","assets":[{
            "id":"theia.asset.arch","name":"Arch","category":"Structures","file":format!("{hash}.glb"),
            "bytes":bytes.len(),"sha256":hash,"bounds":[[-1.,0.,-1.],[1.,2.,1.]],"triangles":1,"source":{}
        }]});
        let collision_bytes = br#"{"vertices":[[0,0,0],[1,0,0],[0,0,1]],"indices":[[0,1,2]]}"#;
        let collision_hash: String = theia_network::terrain::sha256(collision_bytes)
            .iter()
            .map(|b| format!("{b:02x}"))
            .collect();
        let collision_file = format!("{collision_hash}.collision.json");
        std::fs::write(root.join(&collision_file), collision_bytes).unwrap();
        catalog["assets"][0]["collision"] = serde_json::json!({"kind":"triangle_mesh", "file":collision_file,"bytes":collision_bytes.len(),"sha256":collision_hash});
        std::fs::write(&path, serde_json::to_vec(&catalog).unwrap()).unwrap();
        let library = Library::load(&path).unwrap();
        let cached = Library::load_cached(&path).unwrap();
        let cached_asset = &cached.assets["theia.asset.arch"];
        assert!(matches!(cached_asset.payload, Payload::Cached(_)));
        assert_eq!(cached_asset.data().unwrap().as_ref(), bytes);
        std::fs::write(root.join(&collision_file), b"changed").unwrap();
        assert!(
            Library::load(&path)
                .err()
                .unwrap()
                .contains("collision bytes")
        );
        assert_eq!(
            library.assets["theia.asset.arch"]
                .collision
                .as_ref()
                .unwrap()
                .indices,
            [[0, 1, 2]]
        );
        std::fs::write(root.join(&collision_file), collision_bytes).unwrap();
        std::fs::write(&asset, vec![0; bytes.len()]).unwrap();
        assert!(Library::load(&path).is_err());
        assert!(
            cached_asset
                .data()
                .unwrap_err()
                .contains("bytes do not match catalog")
        );
        assert_eq!(
            library.assets["theia.asset.arch"].data().unwrap().as_ref(),
            bytes
        );
        catalog["assets"][0]["file"] = serde_json::json!("../outside.glb");
        std::fs::write(&path, serde_json::to_vec(&catalog).unwrap()).unwrap();
        assert!(Library::load(&path).err().unwrap().contains("metadata"));
        std::fs::remove_dir_all(root).unwrap();
    }
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Catalog {
    schema: u32,
    id: String,
    assets: Vec<Entry>,
    regional_layer: Option<regional_layer::Binding>,
}
#[derive(Clone)]
pub(super) struct Asset {
    pub entry: Entry,
    pub payload: Payload,
    pub collision: Option<Arc<scenery_collision::Mesh>>,
}

#[derive(Clone)]
pub(super) enum Payload {
    Snapshot(Arc<Vec<u8>>),
    Cached(PathBuf),
}

impl Asset {
    pub fn data(&self) -> Result<Cow<'_, [u8]>, String> {
        match &self.payload {
            Payload::Snapshot(bytes) => Ok(Cow::Borrowed(bytes)),
            Payload::Cached(path) => self.entry.read_payload(path).map(Cow::Owned),
        }
    }
}

impl Entry {
    fn read_payload(&self, path: &Path) -> Result<Vec<u8>, String> {
        let bytes = bounded(path, self.bytes)?;
        let hash: String = theia_network::terrain::sha256(&bytes)
            .iter()
            .map(|b| format!("{b:02x}"))
            .collect();
        if bytes.len() != self.bytes || hash != self.sha256 {
            return Err(format!("Scenery {} bytes do not match catalog", self.id));
        }
        Ok(bytes)
    }
}
#[derive(Resource, Clone, Default)]
pub(super) struct Library {
    pub assets: BTreeMap<String, Asset>,
    pub restrictions: BTreeMap<String, Restriction>,
    pub regional_layer: Option<Arc<regional_layer::Layer>>,
    root: Option<std::path::PathBuf>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Deserialize, serde::Serialize)]
#[serde(rename_all = "snake_case")]
pub(super) enum Restriction {
    Withdrawn,
    Excluded,
}

#[derive(Clone, Default, Resource)]
pub(super) struct Mount {
    memory: MemoryAssetReader,
    cached: Arc<RwLock<BTreeMap<PathBuf, Asset>>>,
}

impl Mount {
    fn register(&self, app: &mut App) {
        let backing = self.clone();
        app.register_asset_source(
            "scenery",
            AssetSourceBuilder::new(move || Box::new(backing.clone())),
        );
    }

    pub fn insert(&self, path: &str, asset: &Asset) {
        let path = Path::new(path);
        let mut cached = self
            .cached
            .write()
            .unwrap_or_else(std::sync::PoisonError::into_inner);
        match &asset.payload {
            Payload::Snapshot(bytes) => {
                cached.remove(path);
                self.memory
                    .root
                    .insert_asset(path, Value::Vec(bytes.clone()));
            }
            Payload::Cached(_) => {
                cached.insert(path.to_path_buf(), asset.clone());
                self.memory.root.insert_asset(path, Vec::new());
            }
        }
    }

    pub fn remove(&self, path: &str) {
        let path = Path::new(path);
        let mut cached = self
            .cached
            .write()
            .unwrap_or_else(std::sync::PoisonError::into_inner);
        self.memory.root.remove_asset(path);
        cached.remove(path);
    }
}

impl AssetReader for Mount {
    async fn read<'a>(&'a self, path: &'a Path) -> Result<Box<dyn Reader + 'a>, AssetReaderError> {
        let asset = self
            .cached
            .read()
            .unwrap_or_else(std::sync::PoisonError::into_inner)
            .get(path)
            .cloned();
        if let Some(asset) = asset {
            let bytes = asset
                .data()
                .map_err(|error| io::Error::new(io::ErrorKind::InvalidData, error))?;
            Ok(Box::new(VecReader::new(bytes.into_owned())))
        } else {
            Ok(Box::new(self.memory.read(path).await?))
        }
    }

    async fn read_meta<'a>(&'a self, path: &'a Path) -> Result<impl Reader + 'a, AssetReaderError> {
        self.memory.read_meta(path).await
    }

    async fn read_directory<'a>(
        &'a self,
        path: &'a Path,
    ) -> Result<Box<PathStream>, AssetReaderError> {
        self.memory.read_directory(path).await
    }

    async fn is_directory<'a>(&'a self, path: &'a Path) -> Result<bool, AssetReaderError> {
        self.memory.is_directory(path).await
    }
}
pub(super) fn bounded(path: &Path, limit: usize) -> Result<Vec<u8>, String> {
    let file = std::fs::File::open(path).map_err(|e| e.to_string())?;
    if !file.metadata().map_err(|e| e.to_string())?.is_file() {
        return Err("Scenery input must be a regular file".into());
    }
    let mut bytes = Vec::new();
    file.take(limit as u64 + 1)
        .read_to_end(&mut bytes)
        .map_err(|e| e.to_string())?;
    if bytes.len() > limit {
        return Err("Scenery input exceeds byte budget".into());
    }
    Ok(bytes)
}
fn read_catalog(path: &Path) -> Result<Catalog, String> {
    let catalog: Catalog = serde_json::from_slice(&bounded(path, MAX_CATALOG_BYTES)?)
        .map_err(|error| error.to_string())?;
    if catalog.schema != 1
        || theia_core::content::ContentId::new(&catalog.id).is_none()
        || !(1..=MAX_CATALOG_ASSETS).contains(&catalog.assets.len())
    {
        return Err("Invalid scenery catalog identity or entry count".into());
    }
    Ok(catalog)
}

pub(super) fn search(path: &Path, query: &str) -> Result<serde_json::Value, String> {
    let query = asset_classification::normalise(query);
    let mut catalog = read_catalog(path)?;
    catalog.assets.sort_by(|a, b| a.id.cmp(&b.id));
    let assets: Vec<_> = catalog.assets.iter().filter_map(|entry| {
        let search = asset_classification::SearchEntry::new(entry);
        search.matches(None, &query).then(|| serde_json::json!({
            "id": entry.id, "name": entry.name, "category": search.category,
            "file": entry.file, "solid": matches!(entry.collision, Some(scenery_collision::Binding::TriangleMesh { .. })),
            "source": entry.source,
        }))
    }).collect();
    Ok(serde_json::json!({"catalog": catalog.id, "matches": assets.len(), "assets": assets}))
}

impl Library {
    pub fn available(&self, id: &str) -> bool {
        !self.restrictions.contains_key(id) && self.assets.contains_key(id)
    }

    pub fn excluded(&self, id: &str) -> bool {
        self.restrictions.get(id) == Some(&Restriction::Excluded)
    }

    pub fn load(path: &Path) -> Result<Self, String> {
        Self::load_payloads(path, false)
    }

    pub fn load_cached(path: &Path) -> Result<Self, String> {
        Self::load_payloads(path, true)
    }

    fn load_payloads(path: &Path, cached: bool) -> Result<Self, String> {
        let path = path.canonicalize().map_err(|e| e.to_string())?;
        let root = path.parent().ok_or("Scenery catalog needs a directory")?;
        let catalog = read_catalog(&path)?;
        let mut assets = BTreeMap::new();
        let mut total = 0usize;
        for entry in catalog.assets {
            let bounds_limit = if (entry.source["profile"].as_str()
                == Some("synty-pack-static-pbr-v1")
                || matches!(entry.category.as_str(), "Backdrops" | "Water" | "Bridges"))
                && matches!(
                    entry.collision,
                    Some(scenery_collision::Binding::Decorative)
                ) {
                2048.
            } else {
                128.
            };
            if theia_core::content::ContentId::new(&entry.id).is_none()
                || entry.name.trim().is_empty()
                || entry.name.len() > 80
                || entry.name.chars().any(char::is_control)
                || entry.category.trim().is_empty()
                || entry.category.len() > 32
                || entry.category.chars().any(char::is_control)
                || entry.sha256.len() != 64
                || !entry
                    .sha256
                    .bytes()
                    .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
                || entry.file != format!("{}.glb", entry.sha256)
                || !(1..=32 * 1024 * 1024).contains(&entry.bytes)
                || !(1..=65_536).contains(&entry.triangles)
                || !entry
                    .bounds
                    .iter()
                    .flatten()
                    .all(|v| v.is_finite() && v.abs() <= bounds_limit)
                || (0..3).any(|i| entry.bounds[0][i] > entry.bounds[1][i])
                || !entry.source.is_object()
            {
                return Err("Invalid scenery entry metadata".into());
            }
            total = total
                .checked_add(entry.bytes)
                .ok_or("Scenery byte budget exceeded")?;
            if total > MAX_LIBRARY_BYTES {
                return Err("Scenery byte budget exceeded".into());
            }
            let asset_path = root
                .join(&entry.file)
                .canonicalize()
                .map_err(|e| e.to_string())?;
            if !asset_path.starts_with(root) {
                return Err("Scenery asset escapes its library".into());
            }
            let payload = if cached {
                let metadata = asset_path.metadata().map_err(|error| error.to_string())?;
                if !metadata.is_file() || metadata.len() != entry.bytes as u64 {
                    return Err(format!(
                        "Scenery {} file size does not match catalog",
                        entry.id
                    ));
                }
                Payload::Cached(asset_path)
            } else {
                Payload::Snapshot(Arc::new(entry.read_payload(&asset_path)?))
            };
            let collision = scenery_collision::load(root, &entry, &mut total)?;
            if assets
                .insert(
                    entry.id.clone(),
                    Asset {
                        entry,
                        payload,
                        collision,
                    },
                )
                .is_some()
            {
                return Err("Duplicate scenery asset ID".into());
            }
        }
        let regional_layer = catalog
            .regional_layer
            .map(|binding| binding.load(root, total).map(Arc::new))
            .transpose()?;
        Ok(Self {
            assets,
            restrictions: BTreeMap::new(),
            regional_layer,
            root: Some(root.to_path_buf()),
        })
    }

    /// Optional companions to an imported regional scenery catalogue.
    pub fn field_file(&self) -> Result<Option<PathBuf>, String> {
        let Some(root) = &self.root else {
            return Ok(None);
        };
        let file = root.join("field-enemies.json");
        if !file.try_exists().map_err(|e| e.to_string())? {
            return Ok(None);
        }
        let path = file.canonicalize().map_err(|e| e.to_string())?;
        if path.parent() != Some(root.as_path()) || !path.is_file() {
            return Err("Field homes must be a file alongside the scenery catalogue".into());
        }
        Ok(Some(path))
    }

    pub fn wildlife(
        &self,
        kind: theia_network::targeting::Kind,
    ) -> Result<Vec<(String, Vec<u8>)>, String> {
        let file = kind.wildlife_file().ok_or("Unknown wildlife model")?;
        self.creature_files(
            "wildlife",
            file,
            crate::creature_asset::wildlife_clips(kind),
        )
    }

    pub fn enemy_assets(
        &self,
        enemy: theia_network::targeting::Enemy,
    ) -> Result<Vec<(String, Vec<u8>)>, String> {
        self.creature_files("enemies", enemy.file(), &crate::creature_asset::NAMES)
    }

    /// Accept only files from the species catalogue. Validate animation
    /// envelopes before publishing any directory.
    fn creature_files(
        &self,
        folder: &str,
        file: &str,
        clips: &[&str],
    ) -> Result<Vec<(String, Vec<u8>)>, String> {
        let root = self
            .root
            .as_ref()
            .ok_or("Creature models require a scenery library")?;
        let directory = root.join(folder);
        let checked = |path: std::path::PathBuf| {
            let file = path
                .canonicalize()
                .map_err(|e| format!("Loading {}: {e}", path.display()))?;
            if !file.starts_with(root) {
                return Err("Creature art escapes the local asset library".to_string());
            }
            Ok(file)
        };
        let model = checked(directory.join(file))?;
        let mut assets = vec![(
            file.to_owned(),
            crate::creature_asset::read_with_clips(&model, clips)?,
        )];
        let portrait = format!(
            "{}.png",
            file.strip_suffix(".glb").ok_or("Expected creature GLB")?
        );
        let file = directory.join(&portrait);
        if file.try_exists().map_err(|e| e.to_string())? {
            let mut data = Vec::new();
            std::fs::File::open(checked(file)?)
                .map_err(|e| e.to_string())?
                .take(256 * 1024 + 1)
                .read_to_end(&mut data)
                .map_err(|e| e.to_string())?;
            if data.len() > 256 * 1024
                || !data.starts_with(b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR")
                || data.get(16..24) != Some(&[0, 0, 0, 192, 0, 0, 0, 192][..])
            {
                return Err(format!("Invalid 192 px creature portrait {portrait}"));
            }
            assets.push((portrait, data));
        }
        Ok(assets)
    }

    /// Register before DefaultPlugins. The reader only serves catalogued GLBs.
    pub fn register(&self, app: &mut App) -> Mount {
        let mount = Mount::default();
        for asset in self.assets.values() {
            mount.insert(&asset.entry.file, asset);
        }
        mount.register(app);
        mount
    }

    /// Exercise the actual glTF/PNG loader without Winit, a renderer or OS input.
    pub fn check_headless(&self) -> Result<serde_json::Value, String> {
        let assets: Vec<_> = self.assets.values().collect();
        let mut entries = Vec::new();
        let mut meshes = 0;
        let mut images = 0;
        let mut defaults = 0;
        // Each app owns its decoded textures and is dropped before the next batch.
        for batch in assets.chunks(16) {
            let (models, batch_meshes, batch_images, initial_images) = check_batch(batch)?;
            entries.extend(models);
            meshes += batch_meshes;
            images += batch_images;
            defaults = initial_images;
        }
        Ok(serde_json::json!({
            "instantiated_meshes": meshes, "meshes_after_deletion": 0, "loaded": true,
            "assets": entries, "images": images + defaults,
            "scope":"CPU glTF and image loading; no rendering or collision qualification"
        }))
    }
}

type BatchReport = (Vec<serde_json::Value>, usize, usize, usize);

fn check_batch(batch: &[&Asset]) -> Result<BatchReport, String> {
    use bevy::{
        asset::LoadState,
        gltf::{Gltf, GltfPlugin},
    };
    let mut app = App::new();
    let mount = Mount::default();
    for asset in batch {
        mount.insert(&asset.entry.file, asset);
    }
    mount.register(&mut app);
    app.add_plugins((
        bevy::app::TaskPoolPlugin::default(),
        AssetPlugin::default(),
        bevy::world_serialization::WorldSerializationPlugin,
        bevy::mesh::MeshPlugin,
        bevy::image::ImagePlugin::default(),
        GltfPlugin::default(),
    ));
    app.finish();
    app.cleanup();
    let initial_images = app.world().resource::<Assets<Image>>().len();
    let handles: Vec<(&Asset, Handle<Gltf>)> = batch
        .iter()
        .copied()
        .map(|asset| {
            (
                asset,
                app.world()
                    .resource::<AssetServer>()
                    .load(format!("scenery://{}", asset.entry.file)),
            )
        })
        .collect();
    let deadline = std::time::Instant::now() + std::time::Duration::from_secs(30);
    loop {
        app.update();
        let server = app.world().resource::<AssetServer>();
        for (asset, handle) in &handles {
            if let Some(LoadState::Failed(error)) = server.get_load_state(handle.id()) {
                return Err(format!(
                    "Scenery {} failed to load: {error}",
                    asset.entry.id
                ));
            }
        }
        if handles
            .iter()
            .all(|(_, handle)| server.is_loaded_with_dependencies(handle.id()))
        {
            break;
        }
        if std::time::Instant::now() >= deadline {
            return Err("Scenery load timed out".into());
        }
        std::thread::sleep(std::time::Duration::from_millis(5));
    }
    let gltfs = app.world().resource::<Assets<Gltf>>();
    let mut entries = Vec::new();
    let mut worlds = Vec::new();
    let mut expected_meshes = 0;
    let gltf_meshes = app.world().resource::<Assets<bevy::gltf::GltfMesh>>();
    for (asset, handle) in &handles {
        let gltf = gltfs.get(handle).ok_or("Missing loaded scenery")?;
        if gltf.scenes.len() != 1 || gltf.meshes.len() != 1 || !gltf.skins.is_empty() {
            return Err("Unexpected static scenery graph".into());
        }
        let primitives = gltf
            .meshes
            .iter()
            .map(|handle| {
                gltf_meshes
                    .get(handle)
                    .map(|mesh| mesh.primitives.len())
                    .ok_or("Missing loaded scenery mesh")
            })
            .collect::<Result<Vec<_>, _>>()?
            .into_iter()
            .sum::<usize>();
        if primitives == 0 {
            return Err("Scenery mesh has no primitives".into());
        }
        expected_meshes += primitives;
        worlds.push(gltf.scenes[0].clone());
        entries.push(serde_json::json!({"id":asset.entry.id,"meshes":gltf.meshes.len(),"primitives":primitives,"materials":gltf.materials.len(),"collision_triangles":asset.collision.as_ref().map_or(0, |m| m.indices.len())}));
    }
    let roots: Vec<_> = worlds
        .into_iter()
        .map(|handle| {
            app.world_mut()
                .spawn((WorldAssetRoot(handle), Transform::default()))
                .id()
        })
        .collect();
    for _ in 0..4 {
        app.update();
    }
    let meshes = app.world_mut().query::<&Mesh3d>().iter(app.world()).count();
    if meshes != expected_meshes {
        return Err(format!(
            "Expected {expected_meshes} scene primitives, got {meshes}"
        ));
    }
    for root in roots {
        app.world_mut().entity_mut(root).despawn();
    }
    for _ in 0..4 {
        app.update();
    }
    let remaining = app.world_mut().query::<&Mesh3d>().iter(app.world()).count();
    if remaining != 0 {
        return Err("Scenery descendants survived root deletion".into());
    }
    let images = app
        .world()
        .resource::<Assets<Image>>()
        .len()
        .saturating_sub(initial_images);
    Ok((entries, meshes, images, initial_images))
}
