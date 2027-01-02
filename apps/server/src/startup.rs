//! Operator-selected immutable preparation. No path or pin comes from client data.
use ring::digest::{Context, SHA256};
use std::{collections::BTreeMap, fs::File, io::Read, path::PathBuf, time::Instant};
use theia_core::preparation;
use theia_network::Result;

pub(super) fn executable_digest() -> Result<[u8; 32]> {
    static DIGEST: std::sync::OnceLock<[u8; 32]> = std::sync::OnceLock::new();
    if let Some(hash) = DIGEST.get() {
        return Ok(*hash);
    }
    let mut file = File::open(std::env::current_exe()?)?;
    let mut digest = Context::new(&SHA256);
    let mut buffer = vec![0; 1024 * 1024];
    loop {
        let n = file.read(&mut buffer)?;
        if n == 0 {
            break;
        }
        digest.update(&buffer[..n]);
    }
    let hash = digest.finish().as_ref().try_into()?;
    Ok(*DIGEST.get_or_init(|| hash))
}

fn executable_hash() -> Result<String> {
    use std::fmt::Write;
    let mut value = String::new();
    for byte in executable_digest()? {
        write!(value, "{byte:02x}")?;
    }
    Ok(value)
}

pub(super) fn configure(arguments: &mut Vec<String>) -> Result<Option<PathBuf>> {
    let start = Instant::now();
    let dir = std::env::var_os("THEIA_STARTUP_DIR");
    let pins = std::env::var_os("THEIA_STARTUP_PINS");
    if arguments.first().is_some_and(|s| s == "--prepare-startup") {
        if dir.is_some()
            || pins.is_some()
            || std::env::var_os("THEIA_FIELD_ROUTES_SHA256").is_some()
            || arguments.len() < 5
            || !arguments.iter().any(|a| a == "--account-login")
            || !arguments.iter().any(|a| a == "--population-config")
            || !arguments.iter().any(|a| a == "--authored-world")
            || arguments[2] != "127.0.0.1:0"
        {
            return Err("Preparation requires uncached offline account profile".into());
        }
        let out = PathBuf::from(&arguments[1]);
        std::fs::create_dir(&out)?;
        arguments.drain(..2);
        preparation::begin(&executable_hash()?, None)?;
        return Ok(Some(out));
    }
    match (dir, pins) {
        (None, None) => return Ok(None),
        (Some(dir), Some(pins)) => {
            let pins: BTreeMap<String, String> =
                serde_json::from_str(pins.to_str().ok_or("Bad startup pins")?)?;
            if pins.is_empty() || pins.len() > preparation::DOMAINS.len() {
                return Err("Missing or excessive startup pins".into());
            }
            let root = PathBuf::from(dir);
            let mut files = BTreeMap::new();
            for (name, pin) in pins {
                if !preparation::DOMAINS.contains(&name.as_str()) {
                    return Err("Unknown startup product".into());
                }
                let path = root.join(format!("{name}.json"));
                if !path.symlink_metadata()?.is_file() {
                    return Err("Startup product must be a regular file".into());
                }
                let mut bytes = Vec::new();
                File::open(path)?
                    .take(preparation::MAX_BYTES as u64 + 1)
                    .read_to_end(&mut bytes)?;
                if bytes.len() > preparation::MAX_BYTES {
                    return Err("Startup product too large".into());
                }
                files.insert(name, (pin, bytes));
            }
            preparation::begin(&executable_hash()?, Some(files))?;
        }
        _ => return Err("Startup directory and independent pins must be supplied together".into()),
    }
    println!("startup_verify_ms={}", start.elapsed().as_millis());
    Ok(None)
}

pub(super) fn finish(output: Option<PathBuf>) -> Result<bool> {
    let files = preparation::finish()?;
    let Some(out) = output else {
        return Ok(false);
    };
    let mut pins = BTreeMap::new();
    for (name, bytes) in files {
        super::field_routes::publish_named(&out, &format!("{name}.json"), &bytes)?;
        pins.insert(name, preparation::hash(&bytes));
    }
    println!("THEIA_STARTUP_PINS={}", serde_json::to_string(&pins)?);
    Ok(true)
}
