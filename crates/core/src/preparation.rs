//! Immutable startup products. The server installs one verified session before
//! loading the world. Editors and clients always take the ordinary checked path.
use ring::digest::{SHA256, digest};
use serde::{Deserialize, Serialize, de::DeserializeOwned};
use std::sync::atomic::{AtomicBool, Ordering};
use std::{
    collections::BTreeMap,
    sync::{Mutex, OnceLock},
    time::Instant,
};

pub const DOMAINS: [&str; 5] = [
    "placement",
    "travel",
    "navigation",
    "collision",
    "catalogue",
];
pub const MAX_BYTES: usize = 64 * 1024 * 1024;
const MAX_ROWS: usize = 131_072;
type Result<T> = std::result::Result<T, &'static str>;

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Artifact {
    schema: u32,
    domain: String,
    binary: String,
    rows: BTreeMap<String, String>,
}

#[derive(Default)]
struct Session {
    recording: bool,
    products: BTreeMap<String, Artifact>,
    stats: BTreeMap<String, [u64; 3]>,
    bytes: BTreeMap<String, usize>,
}
static ACTIVE: AtomicBool = AtomicBool::new(false);
static SESSION: OnceLock<Mutex<Session>> = OnceLock::new();

pub fn hash(data: &[u8]) -> String {
    use std::fmt::Write;
    let mut out = String::with_capacity(64);
    for byte in digest(&SHA256, data).as_ref() {
        write!(out, "{byte:02x}").unwrap();
    }
    out
}

fn decode(name: &str, binary: &str, pin: &str, bytes: &[u8]) -> Result<Artifact> {
    if bytes.len() > MAX_BYTES || hash(bytes) != pin {
        return Err("Startup artifact exceeds bounds or differs from its independent pin");
    }
    let file: Artifact = serde_json::from_slice(bytes).map_err(|_| "Invalid startup artifact")?;
    if file.schema != 1
        || file.domain != name
        || file.binary != binary
        || file.rows.is_empty()
        || file.rows.len() > MAX_ROWS
        || file.rows.keys().any(|k| k.len() != 64)
    {
        return Err("Incompatible startup artifact");
    }
    Ok(file)
}

pub type PinnedFiles = BTreeMap<String, (String, Vec<u8>)>;

pub fn begin(binary: &str, files: Option<PinnedFiles>) -> Result<()> {
    let mut session = Session::default();
    if let Some(files) = files {
        for (name, (pin, bytes)) in files {
            if !DOMAINS.contains(&name.as_str()) {
                return Err("Unknown startup domain");
            }
            let product = decode(&name, binary, &pin, &bytes)?;
            session.products.insert(name, product);
        }
    } else {
        session.recording = true;
        for name in DOMAINS {
            session.products.insert(
                name.into(),
                Artifact {
                    schema: 1,
                    domain: name.into(),
                    binary: binary.into(),
                    rows: BTreeMap::new(),
                },
            );
        }
    }
    SESSION
        .set(Mutex::new(session))
        .map_err(|_| "Startup preparation already configured")?;
    ACTIVE.store(true, Ordering::Release);
    Ok(())
}

pub fn active() -> bool {
    ACTIVE.load(Ordering::Acquire)
}

/// The key includes the local algorithm revision and every material input.
/// A new key recomputes through the ordinary validator. No miss trusts a row.
pub fn cached<T, E>(
    domain: &str,
    inputs: impl Serialize,
    compute: impl FnOnce() -> std::result::Result<T, E>,
) -> std::result::Result<T, E>
where
    T: Serialize + DeserializeOwned,
    E: From<&'static str>,
{
    if !active() {
        return compute();
    }
    let Some(session) = SESSION.get() else {
        return compute();
    };
    let key = hash(&serde_json::to_vec(&inputs).map_err(|_| "Invalid preparation key")?);
    let lock = || {
        session
            .lock()
            .map_err(|_| "Startup preparation lock failed")
    };
    {
        let mut state = lock()?;
        if let Some(value) = state.products.get(domain).and_then(|a| a.rows.get(&key)) {
            let result = serde_json::from_str(value).map_err(|_| "Invalid startup record")?;
            state.stats.entry(domain.into()).or_default()[0] += 1;
            return Ok(result);
        }
    }
    let started = Instant::now();
    let value = compute()?;
    let mut state = lock()?;
    let stats = state.stats.entry(domain.into()).or_default();
    stats[1] += 1;
    stats[2] += started.elapsed().as_micros() as u64;
    if state.recording {
        let row = serde_json::to_string(&value).map_err(|_| "Cannot encode startup record")?;
        let product = state.products.get_mut(domain).ok_or("Unknown domain")?;
        if let Some(previous) = product.rows.get(&key) {
            if previous != &row {
                return Err("Nondeterministic preparation result".into());
            }
        } else {
            if product.rows.len() >= MAX_ROWS {
                return Err("Startup record budget exceeded".into());
            }
            let size = row.len() + 70;
            product.rows.insert(key, row);
            let used = state.bytes.entry(domain.into()).or_default();
            *used += size;
            if *used > MAX_BYTES {
                return Err("Startup artifact budget exceeded".into());
            }
        }
    }
    Ok(value)
}

pub fn finish() -> Result<BTreeMap<String, Vec<u8>>> {
    ACTIVE.store(false, Ordering::Release);
    let mut files = BTreeMap::new();
    if let Some(session) = SESSION.get() {
        let mut state = session
            .lock()
            .map_err(|_| "Startup preparation lock failed")?;
        for (name, [hits, misses, us]) in &state.stats {
            println!("startup_cache {name} hits={hits} misses={misses} compute_us={us}");
        }
        if state.recording {
            for (name, product) in &state.products {
                let data = serde_json::to_vec(product).map_err(|_| "Cannot encode artifact")?;
                if data.len() > MAX_BYTES || product.rows.is_empty() {
                    return Err("Missing or oversized preparation product");
                }
                files.insert(name.clone(), data);
            }
        }
        *state = Session::default();
    }
    Ok(files)
}

/// Wall time for successive, non-overlapping parts of a startup phase.
/// Keep the existing cumulative milestones for comparison with older builds.
#[derive(Default)]
pub struct Profile(Option<Instant>);

impl Profile {
    pub fn start() -> Self {
        Self(std::env::var_os("THEIA_STARTUP_PROFILE").map(|_| Instant::now()))
    }

    pub fn mark(&mut self, name: &str) {
        if let Some(start) = &mut self.0 {
            println!("startup_detail_us {name} {}", start.elapsed().as_micros());
            *start = Instant::now();
        }
    }
}

/// Immutable, independent startup jobs only. The caller consumes results in
/// source order, including errors. Never run this from a simulation tick.
pub fn ordered<T, U, E>(
    rows: &[T],
    apply: impl Fn(&T) -> std::result::Result<U, E> + Sync,
) -> std::result::Result<Vec<U>, E>
where
    T: Sync,
    U: Send,
    E: Send + From<&'static str>,
{
    let workers = std::thread::available_parallelism()
        .map_or(1, usize::from)
        .min(4);
    if workers == 1 || rows.len() < 64 {
        return rows.iter().map(apply).collect();
    }
    std::thread::scope(|scope| {
        let mut handles = Vec::new();
        for chunk in rows.chunks(rows.len().div_ceil(workers)) {
            let apply = &apply;
            let worker = std::thread::Builder::new()
                .name("startup-loader".into())
                .spawn_scoped(scope, move || {
                    chunk
                        .iter()
                        .map(apply)
                        .collect::<std::result::Result<Vec<_>, E>>()
                })
                .map_err(|_| "Cannot start preparation worker")?;
            handles.push(worker);
        }
        let mut output = Vec::with_capacity(rows.len());
        for handle in handles {
            output.extend(handle.join().map_err(|_| "Preparation worker failed")??);
        }
        Ok(output)
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn startup_record_requires_exact_build_domain_schema_and_external_pin() {
        let mut product = Artifact {
            schema: 1,
            binary: "server".into(),
            domain: "travel".into(),
            rows: BTreeMap::from([(hash(b"input"), "[]".into())]),
        };
        let data = serde_json::to_vec(&product).unwrap();
        let pin = hash(&data);
        assert!(decode("travel", "server", &pin, &data).is_ok());
        assert!(decode("placement", "server", &pin, &data).is_err());
        assert!(decode("travel", "next", &pin, &data).is_err());
        assert!(decode("travel", "server", &pin, &data[1..]).is_err());
        product.schema = 2;
        let data = serde_json::to_vec(&product).unwrap();
        assert!(decode("travel", "server", &hash(&data), &data).is_err());
    }

    #[test]
    fn worker_order_and_first_error_match_a_serial_scan() {
        let rows: Vec<_> = (0..513).collect();
        let loaded = ordered(&rows, |&i| Ok::<_, &'static str>(i)).unwrap();
        assert_eq!(loaded, rows);
        let error = ordered(&rows, |&i| match i {
            7 => Err("first"),
            400 => Err("later"),
            _ => Ok(i),
        });
        assert_eq!(error, Err("first"));
    }
}
