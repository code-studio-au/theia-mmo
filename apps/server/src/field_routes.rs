//! Optional, operator-pinned field homes and patrols for development host starts.
//! Neither map metadata nor a client can opt the authority into this path.
use std::{
    fs::{self, OpenOptions},
    io::Write,
    path::Path,
    sync::Arc,
    time::Instant,
};
use theia_network::{
    Result, authored_world, procedural, simulation::population::configuration::Loaded, terrain,
};

const PIN: &str = "THEIA_FIELD_ROUTES_SHA256";
const FILE: &str = "field-routes.bin";

pub(super) fn prepare(package: &Path, legacy: bool) -> Result<()> {
    let started = Instant::now();
    if package.join(FILE).try_exists()? {
        return Err("Field cache already exists; use a new release staging directory".into());
    }
    let store = authored_world::Store::open(&package.join("world"))?;
    let source = procedural::Source::Authored(Arc::new(store));
    // The offline command always computes and validates every excursion.
    let loaded = Loaded::open(&package.join("population.json"), &source)?;
    let bytes = if legacy {
        loaded.field_cache_bytes()?
    } else {
        loaded.release_field_cache_bytes(super::startup::executable_digest()?)?
    };
    publish(package, &bytes)?;
    let digest = terrain::sha256(&bytes);
    let hex = digest.map(|byte| format!("{byte:02x}")).concat();
    println!("verified_field_homes={}", loaded.field_routes().len());
    println!("{PIN}={hex}");
    println!(
        "field_cache_prepared elapsed_ms={} bytes={}",
        started.elapsed().as_millis(),
        bytes.len()
    );
    Ok(())
}

// Publish only a complete, durable immutable file. A hard link in the same
// directory makes it visible atomically without replacing another deployment's
// artifact. Unsupported filesystems fail rather than exposing partial bytes.
fn publish(package: &Path, bytes: &[u8]) -> Result<()> {
    publish_named(package, FILE, bytes)
}

pub(super) fn publish_named(package: &Path, name: &str, bytes: &[u8]) -> Result<()> {
    let nonce = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)?
        .as_nanos();
    let temporary = package.join(format!(".{name}.{}.{nonce}.tmp", std::process::id()));
    let mut file = OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(&temporary)?;
    let result = (|| -> Result<()> {
        file.write_all(bytes)?;
        file.sync_all()?;
        drop(file);
        fs::hard_link(&temporary, package.join(name))?;
        Ok(())
    })();
    let cleanup = fs::remove_file(&temporary);
    result?;
    cleanup?;
    #[cfg(unix)]
    fs::File::open(package)?.sync_all()?;
    Ok(())
}

pub(super) fn parse_pin(value: &str) -> Result<[u8; 32]> {
    if value.len() != 64 || !value.bytes().all(|b| b.is_ascii_hexdigit()) {
        return Err("Invalid THEIA_FIELD_ROUTES_SHA256 release pin".into());
    }
    let mut hash = [0; 32];
    for (i, byte) in hash.iter_mut().enumerate() {
        *byte = u8::from_str_radix(&value[2 * i..2 * i + 2], 16)?;
    }
    Ok(hash)
}

pub(super) fn load(path: &Path, source: &procedural::Source) -> Result<Loaded> {
    let started = Instant::now();
    let loaded = if let Some(pin) = std::env::var_os(PIN) {
        let expected = parse_pin(pin.to_str().ok_or("Invalid field route pin encoding")?)?;
        Loaded::open_with_release_field_cache(
            path,
            source,
            &path.with_file_name(FILE),
            expected,
            super::startup::executable_digest()?,
        )?
    } else {
        Loaded::open(path, source)?
    };
    let elapsed = started.elapsed().as_millis();
    println!("verified_field_homes={}", loaded.field_routes().len());
    println!(
        "population_prepared cache={} elapsed_ms={elapsed} actors={}",
        loaded.field_cache_format(),
        loaded.count()
    );
    Ok(loaded)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn cache_publish_is_complete_and_never_overwrites() -> Result<()> {
        let directory = std::env::temp_dir().join(format!(
            "theia-preparation-{}-{}",
            std::process::id(),
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)?
                .as_nanos()
        ));
        fs::create_dir(&directory)?;
        let result = (|| -> Result<()> {
            publish(&directory, b"first complete artifact")?;
            assert!(publish(&directory, b"replacement").is_err());
            assert_eq!(fs::read(directory.join(FILE))?, b"first complete artifact");
            assert_eq!(fs::read_dir(&directory)?.count(), 1);
            Ok(())
        })();
        fs::remove_dir_all(directory)?;
        result
    }

    #[test]
    fn release_pin_requires_exactly_one_digest() {
        let hash = "aB".repeat(32);
        assert_eq!(parse_pin(&hash).unwrap(), [0xab; 32]);
        for invalid in [
            "",
            &hash[1..],
            &format!("{hash} "),
            &"xx".repeat(32),
            &"ø".repeat(32),
        ] {
            assert!(parse_pin(invalid).is_err());
        }
    }

    #[test]
    #[ignore = "requires THEIA_COVENANT_PACKAGE with individual patrols and presentation proof"]
    fn prepared_patrols_match_the_full_authority_and_client() -> Result<()> {
        use theia_network::{simulation::population::configuration::Presentation, targeting};
        let root = std::env::var_os("THEIA_COVENANT_PACKAGE").ok_or("Missing package")?;
        let root = Path::new(&root);
        let path = root.join("population.json");
        let store = authored_world::Store::open(&root.join("world"))?;
        let source = procedural::Source::Authored(Arc::new(store));
        let base = targeting::profile_identity(source.identity());
        let checked = Loaded::open(&path, &source)?;
        let build = [7; 32];
        let client = Presentation::open(&path, &source)?;
        assert_eq!(checked.profile_identity(base), client.identity());
        let legacy = checked.field_cache_bytes()?;
        let release = checked.release_field_cache_bytes(build)?;
        assert_eq!(
            release.len() - legacy.len(),
            36 + 24 * checked.field_routes().len()
        );
        for (format, bytes) in [("v2", legacy), ("v3", release)] {
            let cache = std::env::temp_dir()
                .join(format!("theia-patrols-{}-{format}.bin", std::process::id()));
            OpenOptions::new()
                .write(true)
                .create_new(true)
                .open(&cache)?
                .write_all(&bytes)?;
            let load = |build| {
                Loaded::open_with_release_field_cache(
                    &path,
                    &source,
                    &cache,
                    terrain::sha256(&bytes),
                    build,
                )
            };
            let result = load(build);
            if format == "v3" {
                assert!(load([8; 32]).is_err());
            }
            std::fs::remove_file(cache)?;
            let loaded = result?;
            assert_eq!(loaded.field_cache_format(), format);
            assert!(!loaded.field_routes().is_empty());
            assert_eq!(loaded.count(), checked.count());
            assert_eq!(loaded.field_routes(), checked.field_routes());
            assert_eq!(loaded.input_digest(), checked.input_digest());
            assert_eq!(loaded.profile_identity(base), client.identity());
            assert!(loaded.field_cache_bytes().is_err());
            assert!(loaded.release_field_cache_bytes(build).is_err());
        }
        Ok(())
    }
}
