//! Optional, operator-pinned field homes and patrols for development host starts.
//! Neither map metadata nor a client can opt the authority into this path.
use std::{
    fs::{File, OpenOptions},
    io::{BufRead, BufReader, Write},
    path::Path,
    sync::Arc,
};
use theia_network::{
    Result, authored_world, procedural, simulation::population::configuration::Loaded, terrain,
};

const PIN: &str = "THEIA_FIELD_ROUTES_SHA256";
const FILE: &str = "field-routes.bin";

fn executable_digest() -> Result<[u8; 32]> {
    let mut file = BufReader::new(File::open(std::env::current_exe()?)?);
    let mut digest = ring::digest::Context::new(&ring::digest::SHA256);
    loop {
        let bytes = file.fill_buf()?;
        if bytes.is_empty() {
            return Ok(digest.finish().as_ref().try_into()?);
        }
        digest.update(bytes);
        let count = bytes.len();
        file.consume(count);
    }
}

pub(super) fn prepare(package: &Path) -> Result<()> {
    let store = authored_world::Store::open(&package.join("world"))?;
    let source = procedural::Source::Authored(Arc::new(store));
    // The offline command always computes and validates every excursion.
    let loaded = Loaded::open(&package.join("population.json"), &source)?;
    let bytes = loaded.release_field_cache_bytes(executable_digest()?)?;
    let mut file = OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(package.join(FILE))?;
    file.write_all(&bytes)?;
    file.sync_all()?;
    let digest = terrain::sha256(&bytes);
    let hex = digest.map(|byte| format!("{byte:02x}")).concat();
    println!("verified_field_homes={}", loaded.field_routes().len());
    println!("{PIN}={hex}");
    Ok(())
}

fn parse_pin(value: &str) -> Result<[u8; 32]> {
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
    let Some(pin) = std::env::var_os(PIN) else {
        return Loaded::open(path, source);
    };
    let expected = parse_pin(pin.to_str().ok_or("Invalid field route pin encoding")?)?;
    let loaded = Loaded::open_with_release_field_cache(
        path,
        source,
        &path.with_file_name(FILE),
        expected,
        executable_digest()?,
    )?;
    println!("verified_field_homes={}", loaded.field_routes().len());
    Ok(loaded)
}

#[cfg(test)]
mod tests {
    use super::*;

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
        let bytes = checked.release_field_cache_bytes(build)?;
        let cache = std::env::temp_dir().join(format!("theia-patrols-{}.bin", std::process::id()));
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
        let mismatched = load([8; 32]);
        std::fs::remove_file(cache)?;
        assert!(mismatched.is_err());
        let loaded = result?;
        assert!(!loaded.field_routes().is_empty());
        assert_eq!(loaded.count(), checked.count());
        assert_eq!(loaded.field_routes(), checked.field_routes());
        assert_eq!(
            loaded.profile_identity(base),
            checked.profile_identity(base)
        );
        let client = Presentation::open(&path, &source)?;
        assert_eq!(loaded.profile_identity(base), client.identity());
        assert!(loaded.field_cache_bytes().is_err());
        assert!(loaded.release_field_cache_bytes(build).is_err());
        Ok(())
    }
}
