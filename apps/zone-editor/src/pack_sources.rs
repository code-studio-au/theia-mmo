//! Local source discovery, bounded conversion jobs and durable approval records.
use super::*;
use serde::{Deserialize, Serialize};
use std::{
    collections::{BTreeMap, BTreeSet},
    fs,
    io::{BufRead, BufReader, Write},
    path::Path,
    process::{Command as Process, Stdio},
    sync::mpsc::{Receiver, SyncSender, sync_channel},
};

const RECORD_LIMIT: usize = 8 * 1024 * 1024;
const MAX_LOCAL_PACKS: usize = 4096;
const APPROVED_COUNT: usize = 65_536;
const SHARED_ITEMS: &str = "shared-items";

#[derive(Clone)]
pub(super) struct Config {
    pub root: PathBuf,
    pub cache: PathBuf,
    helper: PathBuf,
    python: PathBuf,
}

#[derive(Debug)]
pub(super) struct Pack {
    pub archive: PathBuf,
    pub label: String,
    pub key: String,
}

#[derive(Deserialize)]
pub(super) struct Item {
    pub guid: String,
    pub name: String,
    pub path: String,
    pub category: String,
    pub thumbnail: bool,
    #[serde(default)]
    pub archive_hash: Option<String>,
}

#[derive(Deserialize)]
pub(super) struct Index {
    #[serde(default)]
    pub archive_hash: String,
    pub items: Vec<Item>,
}

pub(super) enum Event {
    Discovered(Vec<Pack>),
    Indexed(Index, BTreeSet<String>),
    Converted(String, Result<Box<scenery_library::Asset>, String>),
    Finished(Result<(), String>),
}

#[derive(Serialize)]
struct Conversion<'a> {
    archive_hash: &'a str,
    pack: &'a str,
    ids: &'a [String],
}

fn hex(value: &str, len: usize) -> bool {
    value.len() == len
        && value
            .bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
}

fn digest(bytes: &[u8]) -> String {
    theia_network::terrain::sha256(bytes)
        .iter()
        .map(|byte| format!("{byte:02x}"))
        .collect()
}

fn discover(root: &Path) -> Result<Vec<Pack>, String> {
    let mut pending = vec![(root.to_owned(), 0)];
    let mut packs = Vec::new();
    let mut folders = BTreeMap::new();
    while let Some((directory, depth)) = pending.pop() {
        for entry in
            fs::read_dir(&directory).map_err(|e| format!("{}: {e}", directory.display()))?
        {
            let entry = entry.map_err(|e| e.to_string())?;
            let typ = entry.file_type().map_err(|e| e.to_string())?;
            let archive = entry.path();
            if typ.is_dir() && depth < 12 {
                pending.push((archive, depth + 1));
            } else if typ.is_file()
                && archive
                    .extension()
                    .is_some_and(|ext| ext.eq_ignore_ascii_case("unitypackage"))
            {
                let folder = directory
                    .strip_prefix(root)
                    .expect("discovery stays within root");
                let filename = archive.file_stem().unwrap_or_default().to_string_lossy();
                let label = folder.file_name().map_or_else(
                    || filename.to_string(),
                    |name| name.to_string_lossy().into_owned(),
                );
                let relative = archive
                    .strip_prefix(root)
                    .expect("discovery stays within root");
                packs.push(Pack {
                    key: digest(relative.to_string_lossy().as_bytes()),
                    archive,
                    label,
                });
                *folders.entry(directory.clone()).or_insert(0) += 1;
            }
            if packs.len() > MAX_LOCAL_PACKS || pending.len() > MAX_LOCAL_PACKS {
                return Err("Local pack tree exceeds browse limits".into());
            }
        }
    }
    for pack in &mut packs {
        let folder = pack.archive.parent().expect("pack has a directory");
        if folder != root && folders[folder] == 1 {
            let relative = folder
                .strip_prefix(root)
                .expect("pack is under source root");
            pack.key = digest(relative.to_string_lossy().as_bytes());
        } else if folder != root {
            pack.label = pack
                .archive
                .file_stem()
                .unwrap_or_default()
                .to_string_lossy()
                .into_owned();
        }
    }
    packs.sort_by_cached_key(|p| (p.label.to_lowercase(), p.archive.clone()));
    Ok(packs)
}

fn job(
    work: impl FnOnce(&SyncSender<Event>) -> Result<(), String> + Send + 'static,
) -> Receiver<Event> {
    let (sender, receiver) = sync_channel(2);
    std::thread::spawn(move || {
        let result = work(&sender);
        let _ = sender.send(Event::Finished(result));
    });
    receiver
}

fn dispatch(sender: &SyncSender<Event>, event: Event) -> Result<(), String> {
    sender.send(event).map_err(|_| "Pack browser closed".into())
}

fn read_json<T: serde::de::DeserializeOwned>(path: &Path) -> Result<T, String> {
    serde_json::from_slice(&scenery_library::bounded(path, RECORD_LIMIT)?)
        .map_err(|error| format!("{}: {error}", path.display()))
}

fn create_record<T: Serialize>(path: &Path, data: &T, replace: bool) -> Result<(), String> {
    let directory = path.parent().ok_or("Invalid pack record directory")?;
    fs::create_dir_all(directory).map_err(|e| e.to_string())?;
    let temporary = directory.join(format!(".{}.tmp", uuid::Uuid::new_v4()));
    let bytes = serde_json::to_vec(data).map_err(|error| error.to_string())?;
    let written = (|| -> std::io::Result<()> {
        let mut file = fs::File::create_new(&temporary)?;
        file.write_all(&bytes)?;
        file.sync_all()?;
        drop(file);
        if replace {
            fs::rename(&temporary, path)
        } else {
            fs::hard_link(&temporary, path)
        }
    })();
    let _ = fs::remove_file(temporary);
    written.map_err(|e| format!("{}: {e}", path.display()))
}

fn record_lock(path: &Path) -> Result<fs::File, String> {
    fs::create_dir_all(path.parent().ok_or("Missing record directory")?)
        .map_err(|e| e.to_string())?;
    let file = fs::File::options()
        .read(true)
        .write(true)
        .create(true)
        .truncate(false)
        .open(path.with_extension("lock"))
        .map_err(|e| e.to_string())?;
    file.lock().map_err(|e| e.to_string())?;
    Ok(file)
}

fn validate_for_import(
    asset: scenery_library::Asset,
) -> Result<Box<scenery_library::Asset>, String> {
    scenery_glb::Glb::check_static(&asset.data()?)?;
    Ok(Box::new(asset))
}

impl Config {
    pub fn new(options: &cli::Options) -> Self {
        let checkout = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
        let downloads = std::env::var_os(if cfg!(windows) { "USERPROFILE" } else { "HOME" })
            .map(PathBuf::from)
            .unwrap_or_default()
            .join("Downloads");
        let mut root = downloads.join("Synty Models");
        if !root.is_dir() && downloads.join("Synty").is_dir() {
            root = downloads.join("Synty");
        }
        let python = checkout.join(if cfg!(windows) {
            "build/blender-tools/Scripts/python.exe"
        } else {
            "build/blender-tools/bin/python"
        });
        let root = options.asset_packs.clone().unwrap_or(root);
        let cache = options
            .pack_cache
            .clone()
            .unwrap_or_else(|| checkout.join("build/synty-pack-browser-v1"));
        Self {
            root: std::path::absolute(&root).unwrap_or(root),
            cache: std::path::absolute(&cache).unwrap_or(cache),
            helper: checkout.join("tools/browse_synty_packs.py"),
            python: if python.is_file() {
                python
            } else {
                PathBuf::from("python3")
            },
        }
    }

    pub fn thumbnail(&self, hash: &str, guid: &str) -> PathBuf {
        self.cache
            .join("thumbnails")
            .join(hash)
            .join(format!("{guid}.png"))
    }

    pub fn discover(&self) -> Receiver<Event> {
        let root = self.root.clone();
        job(move |sender| {
            let mut packs = discover(&root)?;
            if !packs.is_empty() {
                packs.insert(
                    0,
                    Pack {
                        archive: root,
                        label: "Shared Items".into(),
                        key: SHARED_ITEMS.into(),
                    },
                );
            }
            dispatch(sender, Event::Discovered(packs))
        })
    }

    pub fn index(&self, pack: &Pack) -> Receiver<Event> {
        let config = self.clone();
        let archive = pack.archive.clone();
        let key = pack.key.clone();
        job(move |sender| {
            let shared = key == SHARED_ITEMS;
            config.run(
                if shared { "shared-index" } else { "index" },
                &archive,
                None,
                |value| {
                    let index: Index = serde_json::from_value(value).map_err(|e| e.to_string())?;
                    if (!shared && !hex(&index.archive_hash, 64))
                        || index.items.len() > 65_536
                        || index.items.iter().any(|item| {
                            !hex(&item.guid, 32)
                                || shared
                                    && item
                                        .archive_hash
                                        .as_deref()
                                        .is_none_or(|hash| !hex(hash, 64))
                        })
                    {
                        return Err("Invalid static pack index".into());
                    }
                    dispatch(sender, Event::Indexed(index, config.selections(&key)?))
                },
            )
        })
    }

    pub fn convert(
        &self,
        pack: &Pack,
        hash: &str,
        ids: Vec<String>,
        retained: Vec<(String, scenery_library::Asset)>,
    ) -> Receiver<Event> {
        let config = self.clone();
        let operation = if pack.key == SHARED_ITEMS {
            "shared-convert"
        } else {
            "convert"
        };
        let hash = hash.to_owned();
        let archive = pack.archive.clone();
        let label = archive
            .strip_prefix(&self.root)
            .unwrap_or(&archive)
            .to_string_lossy()
            .into_owned();
        job(move |sender| {
            for (guid, asset) in retained {
                dispatch(sender, Event::Converted(guid, validate_for_import(asset)))?;
            }
            if ids.is_empty() {
                return Ok(());
            }
            let request = serde_json::to_vec(&Conversion {
                archive_hash: &hash,
                pack: &label,
                ids: &ids,
            })
            .map_err(|e| e.to_string())?;
            config.run(operation, &archive, Some(&request), |value| {
                let guid = value["guid"].as_str().ok_or("Missing converted item ID")?;
                if !hex(guid, 32) {
                    return Err("Invalid converted item ID".into());
                }
                let result = match value["error"].as_str() {
                    Some(error) => Err(error.into()),
                    None => value["archive_hash"]
                        .as_str()
                        .ok_or_else(|| "Missing converted archive hash".to_owned())
                        .and_then(|hash| config.asset(hash, guid))
                        .and_then(validate_for_import),
                };
                dispatch(sender, Event::Converted(guid.into(), result))
            })
        })
    }

    fn run(
        &self,
        operation: &str,
        archive: &Path,
        input: Option<&[u8]>,
        mut receive: impl FnMut(serde_json::Value) -> Result<(), String>,
    ) -> Result<(), String> {
        let mut child = Process::new(&self.python)
            .arg(&self.helper)
            .arg(operation)
            .arg(archive)
            .arg(&self.cache)
            .stdin(if input.is_some() {
                Stdio::piped()
            } else {
                Stdio::null()
            })
            .stdout(Stdio::piped())
            .stderr(Stdio::inherit())
            .spawn()
            .map_err(|e| format!("Could not start Python asset tools: {e}"))?;
        let result = (|| {
            if let Some(input) = input {
                child
                    .stdin
                    .take()
                    .expect("worker input piped")
                    .write_all(input)
                    .map_err(|e| e.to_string())?;
            }
            let stdout = child.stdout.take().expect("worker output piped");
            for line in BufReader::new(stdout).lines() {
                let line = line.map_err(|e| e.to_string())?;
                let Some(message) = line.strip_prefix("THEIA_PACK ") else {
                    continue;
                };
                let value: serde_json::Value =
                    serde_json::from_str(message).map_err(|e| e.to_string())?;
                if value["guid"].is_null()
                    && let Some(error) = value["error"].as_str()
                {
                    return Err(error.to_owned());
                }
                receive(value)?;
            }
            let status = child.wait().map_err(|e| e.to_string())?;
            if status.success() {
                Ok(())
            } else {
                Err(format!("Asset tools exited with {status}"))
            }
        })();
        if result.is_err() {
            let _ = child.kill();
            let _ = child.wait();
        }
        result
    }

    fn selection_path(&self, key: &str) -> PathBuf {
        self.cache.join("selections").join(format!("{key}.json"))
    }

    fn selections(&self, key: &str) -> Result<BTreeSet<String>, String> {
        let path = self.selection_path(key);
        if path.is_file() {
            read_json(&path)
        } else {
            Ok(BTreeSet::new())
        }
    }

    pub fn select(
        &self,
        key: &str,
        ids: &[String],
        enabled: bool,
    ) -> Result<BTreeSet<String>, String> {
        let path = self.selection_path(key);
        let _lock = record_lock(&path)?;
        let mut selections = self.selections(key)?;
        for guid in ids {
            if enabled {
                selections.insert(guid.clone());
            } else {
                selections.remove(guid);
            }
        }
        create_record(&path, &selections, true)?;
        Ok(selections)
    }

    fn restrictions(&self) -> Result<BTreeMap<String, scenery_library::Restriction>, String> {
        let path = self.cache.join("restrictions.json");
        if path.is_file() {
            read_json(&path)
        } else {
            Ok(BTreeMap::new())
        }
    }

    pub fn restrict(
        &self,
        changes: impl IntoIterator<Item = (String, Option<scenery_library::Restriction>)>,
    ) -> Result<BTreeMap<String, scenery_library::Restriction>, String> {
        self.update_restrictions(|restrictions| {
            for (id, state) in changes {
                if let Some(state) = state {
                    restrictions.insert(id, state);
                } else {
                    restrictions.remove(&id);
                }
            }
            Ok(())
        })
    }

    pub fn restore(
        &self,
        id: &str,
    ) -> Result<BTreeMap<String, scenery_library::Restriction>, String> {
        self.update_restrictions(|restrictions| {
            if restrictions.get(id) == Some(&scenery_library::Restriction::Excluded) {
                return Err("This prefab is always excluded".into());
            }
            restrictions.remove(id);
            Ok(())
        })
    }

    fn update_restrictions(
        &self,
        update: impl FnOnce(&mut BTreeMap<String, scenery_library::Restriction>) -> Result<(), String>,
    ) -> Result<BTreeMap<String, scenery_library::Restriction>, String> {
        let path = self.cache.join("restrictions.json");
        let _lock = record_lock(&path)?;
        let mut restrictions = self.restrictions()?;
        update(&mut restrictions)?;
        create_record(&path, &restrictions, true)?;
        Ok(restrictions)
    }

    fn asset(&self, hash: &str, guid: &str) -> Result<scenery_library::Asset, String> {
        if !hex(hash, 64) || !hex(guid, 32) {
            return Err("Invalid approved pack source".into());
        }
        let catalog = self
            .cache
            .join("converted")
            .join(hash)
            .join(guid)
            .join("catalog.json");
        let mut library = scenery_library::Library::load_cached(&catalog)?;
        let asset = if library.assets.len() == 1 {
            library.assets.remove(&format!("synty.pack.{guid}"))
        } else {
            None
        }
        .ok_or("Cached pack catalog has unexpected scenery IDs")?;
        if asset.entry.source["archive_sha256"].as_str() != Some(hash)
            || asset.entry.source["prefab_guid"].as_str() != Some(guid)
            || asset.entry.source["profile"].as_str() != Some("synty-pack-static-pbr-v1")
        {
            return Err("Cached scenery provenance does not match the requested prefab".into());
        }
        Ok(asset)
    }

    pub fn approve(
        &self,
        hash: &str,
        guid: &str,
        asset: &scenery_library::Asset,
        library: &scenery_library::Library,
    ) -> Result<(), String> {
        check_budget(library, asset)?;
        if self.restrictions()?.get(&asset.entry.id)
            == Some(&scenery_library::Restriction::Excluded)
        {
            return Err("This prefab is always excluded".into());
        }
        let path = self.cache.join("approved").join(format!("{guid}.json"));
        match create_record(&path, &hash, false) {
            Ok(()) => Ok(()),
            Err(error) => {
                if read_json::<String>(&path).is_ok_and(|approved| approved == hash) {
                    Ok(())
                } else {
                    Err(error)
                }
            }
        }
    }

    pub fn load_approved(&self, library: &mut scenery_library::Library) -> Vec<String> {
        let mut failures = Vec::new();
        match self.restrictions() {
            Ok(restrictions) => library.restrictions = restrictions,
            Err(error) => failures.push(error),
        }
        let mut files = match fs::read_dir(self.cache.join("approved")) {
            Ok(files) => files
                .filter_map(|file| file.ok().map(|entry| entry.path()))
                .collect::<Vec<_>>(),
            Err(error) if error.kind() == std::io::ErrorKind::NotFound => return failures,
            Err(error) => {
                failures.push(error.to_string());
                return failures;
            }
        };
        files.sort_unstable();
        for path in files {
            let Some(guid) = path
                .file_stem()
                .and_then(|name| name.to_str())
                .filter(|name| hex(name, 32))
            else {
                continue;
            };
            if path.extension().is_none_or(|extension| extension != "json") {
                continue;
            }
            let result = read_json::<String>(&path)
                .and_then(|hash| self.asset(&hash, guid))
                .and_then(|asset| {
                    check_budget(library, &asset)?;
                    library.assets.insert(asset.entry.id.clone(), asset);
                    Ok(())
                });
            if let Err(error) = result {
                failures.push(format!("{guid}: {error}"));
            }
        }
        failures
    }
}

fn check_budget(
    library: &scenery_library::Library,
    asset: &scenery_library::Asset,
) -> Result<(), String> {
    if library.assets.contains_key(&asset.entry.id) {
        return Err("This prefab ID is already in the scenery library".into());
    }
    if library.assets.len() >= APPROVED_COUNT {
        return Err(format!(
            "Local scenery library reached its {APPROVED_COUNT} model limit"
        ));
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    #[ignore = "requires a local Unity archive, a request JSON, and an isolated cache"]
    fn actual_pack_import_approvals_reload_headlessly() {
        #[derive(Deserialize)]
        struct Request {
            pack: PathBuf,
            archive_hash: String,
            ids: Vec<String>,
        }

        let request: Request = read_json(&PathBuf::from(
            std::env::var_os("THEIA_PACK_IMPORT_CASE").expect("Pack import request JSON"),
        ))
        .unwrap();
        let cache = PathBuf::from(
            std::env::var_os("THEIA_PACK_IMPORT_CACHE").expect("Isolated pack cache"),
        );
        assert!(!cache.join("approved").exists());
        let config = Config::new(&cli::Options {
            asset_packs: std::env::var_os("THEIA_PACK_IMPORT_SOURCES").map(PathBuf::from),
            pack_cache: Some(cache),
            ..default()
        });
        let pack = discover(&config.root)
            .unwrap()
            .into_iter()
            .find(|pack| pack.archive == config.root.join(&request.pack))
            .expect("Requested local Unity archive");
        let indexed = config.index(&pack);
        let Event::Indexed(index, _) = indexed.recv().unwrap() else {
            panic!("Pack failed to index");
        };
        assert_eq!(index.archive_hash, request.archive_hash);
        assert!(matches!(indexed.recv().unwrap(), Event::Finished(Ok(()))));

        let mut library = scenery_library::Library::default();
        let expected: BTreeSet<_> = request.ids.iter().cloned().collect();
        let mut imported = BTreeSet::new();
        let mut finished = false;
        for event in config.convert(&pack, &index.archive_hash, request.ids, Vec::new()) {
            match event {
                Event::Converted(guid, result) => {
                    let asset = result.unwrap_or_else(|error| panic!("{guid}: {error}"));
                    config
                        .approve(&index.archive_hash, &guid, &asset, &library)
                        .unwrap();
                    library.assets.insert(asset.entry.id.clone(), *asset);
                    assert!(imported.insert(guid));
                }
                Event::Finished(result) => {
                    result.unwrap();
                    finished = true;
                }
                _ => panic!("Unexpected pack conversion event"),
            }
        }
        assert!(finished);
        assert_eq!(imported, expected);

        let mut reloaded = scenery_library::Library::default();
        let errors = config.load_approved(&mut reloaded);
        assert!(errors.is_empty(), "{errors:?}");
        assert_eq!(reloaded.assets.len(), expected.len());
        let report = reloaded.check_headless().unwrap();
        assert_eq!(report["assets"].as_array().unwrap().len(), expected.len());
        println!(
            "Imported and reloaded {} pack assets with {} primitives",
            expected.len(),
            report["instantiated_meshes"]
        );
    }

    #[test]
    fn discovery_and_saved_selections_survive_a_pack_version_change() {
        let root = std::env::temp_dir().join(format!("theia-packs-{}", uuid::Uuid::new_v4()));
        let sources = root.join("sources");
        let folder = sources.join("Biomes/Ancient Empire Pack");
        fs::create_dir_all(&folder).unwrap();
        let original = folder.join("POLYGON_AncientEmpire_v1.unitypackage");
        fs::write(&original, []).unwrap();
        fs::write(folder.join("Screenshot.png"), []).unwrap();
        let config = Config::new(&cli::Options {
            asset_packs: Some(sources.clone()),
            pack_cache: Some(root.join("cache")),
            ..default()
        });
        let packs = discover(&sources).unwrap();
        assert_eq!(packs.len(), 1);
        let key = &packs[0].key;
        let first = "a".repeat(32);
        let second = "b".repeat(32);
        config
            .select(key, std::slice::from_ref(&first), true)
            .unwrap();
        config
            .select(key, std::slice::from_ref(&second), true)
            .unwrap();
        config
            .select(key, std::slice::from_ref(&first), false)
            .unwrap();
        fs::rename(
            original,
            folder.join("POLYGON_AncientEmpire_v2.unitypackage"),
        )
        .unwrap();
        let rediscovered = discover(&sources).unwrap();
        assert_eq!(rediscovered[0].key, *key);
        assert_eq!(config.selections(key).unwrap(), BTreeSet::from([second]));
        assert!(config.asset(&"a".repeat(64), "../outside").is_err());
        fs::remove_dir_all(root).unwrap();
    }

    #[test]
    fn exclusions_persist_without_approvals_and_refuse_restoration() {
        use scenery_library::Restriction::{Excluded, Withdrawn};
        let cache =
            std::env::temp_dir().join(format!("theia-pack-exclusion-{}", uuid::Uuid::new_v4()));
        let config = Config::new(&cli::Options {
            pack_cache: Some(cache.clone()),
            ..default()
        });
        let id = format!("synty.pack.{}", "a".repeat(32));
        config.restrict([(id.clone(), Some(Excluded))]).unwrap();
        let mut library = scenery_library::Library::default();
        assert!(config.load_approved(&mut library).is_empty());
        assert!(library.excluded(&id));
        assert!(config.restore(&id).is_err());
        config.restrict([(id.clone(), Some(Withdrawn))]).unwrap();
        assert!(config.restore(&id).unwrap().is_empty());
        fs::remove_dir_all(cache).unwrap();
    }
}
