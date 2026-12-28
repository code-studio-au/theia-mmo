//! Immutable bounded editor worlds for the existing prediction/terrain-patch path.
//! This adapter preserves authored f64 world origins; it never resamples collision.
use crate::{
    Result, content,
    physics::StaticScene,
    procedural,
    terrain::{Terrain, sha256},
};
use avian3d::prelude::SimpleCollider;
use bevy::prelude::{Quat, Vec3};
use serde::{Deserialize, Serialize};
use std::{path::Path, sync::Arc};
use theia_core::coordinates::{ChunkId, GlobalPosition, LocalFrame};

pub const ANCHOR_FILE: &str = "authored.world.json";
/// Compact appearance settings and positions for up to 640 contacts. A
/// Sidekick look carries 27 part choices and 67 packed palette bytes.
/// Schemas 1 and 2 retain their separate 4 KiB limit.
pub const MAX_ANCHOR_BYTES: usize = 384 * 1024;
/// Static world geometry, shared biome atlases and the regional instance
/// table. Both the editor's final GLB assembly and the authority use this cap.
pub const MAX_AUTHORED_GLB_BYTES: usize = 176 * 1024 * 1024;
#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Anchor {
    pub schema: u32,
    pub origin: [f64; 3],
    pub world_identity: [u8; 32],
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub contact: Option<Contact>,
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub contacts: Vec<Contact>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub imported: Option<ImportedGround>,
}
/// A contained immutable heightfield paired with a bounded authored village.
#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct ImportedGround {
    pub directory: String,
    pub identity: [u8; 32],
}
/// An explicit noncombat dialogue contact with checked global feet.
#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Contact {
    pub npc: String,
    pub feet: [f64; 3],
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub settings: Option<theia_core::npc::Settings>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub yaw_degrees: Option<f64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub escort_destination: Option<u64>,
}
impl Contact {
    fn validate_metadata(&self) -> Result<GlobalPosition> {
        if theia_core::content::ContentId::new(&self.npc).is_none() {
            return Err("Authored contact needs a valid NPC catalog ID".into());
        }
        let assist = self.settings.and_then(|s| s.assist);
        if assist.is_some_and(|a| !a.valid())
            || assist.is_some() != self.escort_destination.is_some()
            || self.escort_destination == Some(0)
            || self
                .yaw_degrees
                .is_some_and(|yaw| !yaw.is_finite() || yaw.abs() > 360000.)
        {
            return Err("Invalid authored NPC assistance or yaw".into());
        }
        let position = GlobalPosition::new(self.feet).ok_or("Invalid authored contact feet")?;
        if procedural::owner(position).is_none() {
            return Err("Authored contact leaves the supported world".into());
        }
        Ok(position)
    }
    pub fn validate(&self, origin: GlobalPosition, terrain: &StaticScene) -> Result<()> {
        let position = self.validate_metadata()?;
        let local = LocalFrame::new(origin)
            .to_local(position)
            .ok_or("Contact outside local frame")?;
        crate::kinematic::spawn(terrain, local)
            .map_err(|_| "Authored contact has no safe support")?;
        Ok(())
    }
}
pub struct Store {
    terrain: Terrain,
    imported: Option<Arc<crate::saved_terrain::Store>>,
    origin: GlobalPosition,
    identity: [u8; 32],
    visual: Arc<Vec<u8>>,
    contact: Option<Contact>,
    contacts: Vec<Contact>,
    particles: Option<(crate::particle_content::Catalog, std::path::PathBuf)>,
}
fn path(root: &Path, name: &str) -> Result<std::path::PathBuf> {
    let file = root.join(name).canonicalize()?;
    if !file.starts_with(root) {
        return Err("Authored world file escapes package".into());
    }
    Ok(file)
}
impl Store {
    pub fn open(root: &Path) -> Result<Self> {
        Self::load(root, crate::saved_terrain::Store::open)
    }

    pub fn open_client(root: &Path) -> Result<Self> {
        Self::load(root, crate::saved_terrain::Store::open_client)
    }

    fn load(root: &Path, ground: fn(&Path) -> Result<crate::saved_terrain::Store>) -> Result<Self> {
        let root = root.canonicalize()?;
        let bytes = content::read_bounded(&path(&root, ANCHOR_FILE)?, MAX_ANCHOR_BYTES as u64)?;
        let anchor: Anchor = serde_json::from_slice(&bytes)?;
        let origin = GlobalPosition::new(anchor.origin).ok_or("Invalid authored origin")?;
        let valid_contacts = match anchor.schema {
            1 => anchor.contact.is_none() && anchor.contacts.is_empty(),
            2 => anchor.contact.is_some() && anchor.contacts.is_empty(),
            3 => {
                anchor.contact.is_none()
                    && (1..=theia_core::dialogue::catalog::MAX_CONTACTS)
                        .contains(&anchor.contacts.len())
            }
            4 => {
                (anchor.contact.is_none()
                    && anchor.contacts.len() <= theia_core::dialogue::catalog::MAX_CONTACTS)
                    || (anchor.contact.is_some() && anchor.contacts.is_empty())
            }
            _ => false,
        };
        if !valid_contacts
            || ((anchor.schema == 4) != anchor.imported.is_some())
            || anchor.origin[1] != 0.
            || (anchor.schema < 3 && bytes.len() > 4096)
        {
            return Err("Invalid authored anchor schema/contact collection or origin Y".into());
        }
        let mut ids = std::collections::BTreeSet::new();
        for contact in &anchor.contacts {
            if !ids.insert(&contact.npc) {
                return Err("Duplicate authored NPC contact".into());
            }
        }
        let terrain = Terrain::load(&path(&root, "terrain.json")?)?;
        let package = terrain
            .package
            .as_ref()
            .ok_or("Authored prediction requires a versioned world package")?;
        if package.identity() != anchor.world_identity
            || package.requires_material_profiles()
            || !package.shared_images().is_empty()
        {
            return Err("Authored anchor mismatch or unsupported presentation dependencies".into());
        }
        if !terrain.has_spawns() {
            return Err("Authored world requires an explicit safe player spawn".into());
        }
        let bounds = terrain.bounds();
        for (i, (&min, &max)) in bounds[0].iter().zip(&bounds[1]).enumerate() {
            let origin = anchor.origin[i * 2];
            if origin + f64::from(min) < 1. || origin + f64::from(max) > procedural::SIDE - 1. {
                return Err(
                    "Authored bounds leave the existing continental prediction domain".into(),
                );
            }
        }
        let visual =
            content::read_bounded(&path(&root, "terrain.glb")?, MAX_AUTHORED_GLB_BYTES as u64)?;
        if sha256(&visual) != terrain.visual_sha256 {
            return Err("Authored visual changed after collision admission".into());
        }
        let particles = if package.has_particle_catalog() {
            let bytes = content::read_bounded(
                &path(&root, "particles/catalog.json")?,
                crate::particle_content::MAX_CATALOG_BYTES,
            )?;
            let catalog = package.verify_particle_catalog(&bytes)?;
            package.verify_visual_for_particle_catalog(&path(&root, "terrain.glb")?, &bytes)?;
            // Validate exact dependency bytes at startup, without renderer or simulation I/O.
            catalog.read_effects(&path(&root, "particles/effects")?)?;
            catalog.read_textures(&path(&root, "particles/textures")?)?;
            Some((catalog, root.join("particles")))
        } else {
            None
        };
        let mut identity_bytes = b"theia-authored-predicted-world-v1\0".to_vec();
        identity_bytes.extend(&bytes);
        identity_bytes.extend(package.identity());
        let imported = anchor
            .imported
            .as_ref()
            .map(|binding| -> Result<_> {
                if binding.directory.is_empty()
                    || binding.directory.len() > 256
                    || !Path::new(&binding.directory)
                        .components()
                        .all(|p| matches!(p, std::path::Component::Normal(_)))
                {
                    return Err("Imported ground requires a contained relative directory".into());
                }
                let store = ground(&path(&root, &binding.directory)?)?;
                if store.identity() != binding.identity {
                    return Err("Imported ground identity mismatch".into());
                }
                Ok(Arc::new(store))
            })
            .transpose()?;
        if terrain.regional && imported.is_none() {
            return Err("Regional static content requires imported ground".into());
        }
        let terrain = if imported.is_some() {
            terrain
        } else {
            terrain.into_world()
        };
        for contact in anchor.contact.iter().chain(&anchor.contacts) {
            if imported.is_some() {
                contact.validate_metadata()?;
            } else {
                contact.validate(origin, &terrain.physics)?;
            }
        }
        let result = Self {
            terrain,
            imported,
            origin,
            identity: sha256(&identity_bytes),
            visual: Arc::new(visual),
            contact: anchor.contact,
            contacts: anchor.contacts,
            particles,
        };
        if result.imported.is_some() {
            // Check real combined support, never trust the admission snapshot
            // alone and never perform these loads in the fixed simulation step.
            // Residents often share a street. Build its collision patch once,
            // validate every footprint, then release it before the next chunk.
            let key = ("contact-demand-1", result.identity());
            let checks = theia_core::preparation::cached("travel", key, || {
                let mut groups = std::collections::BTreeMap::<_, Vec<_>>::new();
                for feet in result
                    .contact
                    .iter()
                    .chain(result.contacts.iter())
                    .map(|c| c.feet)
                    .chain(std::iter::once(
                        result.spawn(0).ok_or("Missing imported spawn")?.metres(),
                    ))
                {
                    let p = GlobalPosition::new(feet).ok_or("Invalid imported feet")?;
                    let id = procedural::owner(p).ok_or("Imported feet outside domain")?;
                    groups.entry([id.x, id.z]).or_default().push(feet);
                }
                Result::Ok(groups.into_iter().collect::<Vec<_>>())
            })?;
            let count = result.contacts.len() + usize::from(result.contact.is_some()) + 1;
            if checks.iter().map(|(_, v)| v.len()).sum::<usize>() != count {
                return Err("Bad contact support count".into());
            }
            for ([x, z], positions) in checks {
                let patch = result.patch(ChunkId { x, z })?;
                for feet in positions {
                    let position = GlobalPosition::new(feet).ok_or("Bad contact support")?;
                    patch
                        .try_spawn_near(position)
                        .ok_or("Imported feet have no combined terrain/object support")?;
                }
            }
        }
        Ok(result)
    }
    pub fn imported(&self) -> Option<&Arc<crate::saved_terrain::Store>> {
        self.imported.as_ref()
    }
    pub fn identity(&self) -> [u8; 32] {
        self.identity
    }
    pub fn origin(&self) -> GlobalPosition {
        self.origin
    }
    pub fn particles(&self) -> Option<(&crate::particle_content::Catalog, &Path)> {
        self.particles
            .as_ref()
            .map(|(catalog, root)| (catalog, root.as_path()))
    }
    pub fn contacts(&self) -> impl Iterator<Item = &Contact> {
        self.contact.iter().chain(&self.contacts)
    }
    pub fn contact_placement(
        &self,
        profile: &crate::dialogue::Profile,
    ) -> Result<crate::dialogue::Placement> {
        if profile.catalog().is_some() {
            return Err("Collection profile requires collection placements".into());
        }
        let contact = self
            .contact
            .as_ref()
            .ok_or("Authored world has no bound NPC contact")?;
        if profile.profile().npc().as_str() != contact.npc {
            return Err("Dialogue catalog does not match the authored NPC contact".into());
        }
        Ok(crate::dialogue::Placement::Feet(
            GlobalPosition::new(contact.feet).ok_or("Invalid authored contact")?,
        ))
    }
    /// Resolve a complete schema-3 placement/catalogue pair before admission.
    /// No missing or extra contact is silently replaced by the nearest marker.
    pub fn contact_placements(
        &self,
        catalog: &theia_core::dialogue::catalog::Catalog,
    ) -> Result<Vec<(theia_core::content::ContentId, crate::dialogue::Placement)>> {
        if self.contacts.is_empty() || self.contacts.len() != catalog.contacts().count() {
            return Err("Authored contact collection differs from dialogue catalogue".into());
        }
        let mut placements = Vec::with_capacity(self.contacts.len());
        for contact in &self.contacts {
            let npc = theia_core::content::ContentId::new(&contact.npc)
                .ok_or("Invalid authored contact ID")?;
            if catalog.contact(&npc).is_none() {
                return Err("Authored contact has no dialogue definition".into());
            }
            placements.push((
                npc,
                crate::dialogue::Placement::Feet(
                    GlobalPosition::new(contact.feet).ok_or("Invalid authored contact feet")?,
                ),
            ));
        }
        placements.sort_by(|a, b| a.0.cmp(&b.0));
        Ok(placements)
    }
    /// Hash-bound capsule feet, including the authored vertical support layer.
    /// Multiple players may share an authored spawn; actors never block actors.
    pub fn spawn(&self, slot: usize) -> Option<GlobalPosition> {
        LocalFrame::new(self.origin).to_global(self.terrain.spawn(slot)?)
    }
    pub fn visual(&self) -> Arc<Vec<u8>> {
        self.visual.clone()
    }
    pub fn map_contains(&self, position: GlobalPosition) -> bool {
        let [x, _, z] = position.metres();
        let origin = self.origin.metres();
        let bounds = self.terrain.bounds();
        [x - origin[0], z - origin[2]]
            .into_iter()
            .enumerate()
            .all(|(i, p)| p >= f64::from(bounds[0][i]) && p <= f64::from(bounds[1][i]))
    }
    /// Read-only topographic presentation sample from already admitted ground.
    /// This is the highest ground surface, not actor support/navigation or a
    /// terrain request. Global Y is irrelevant to the map's downward projection.
    pub fn map_height(&self, position: GlobalPosition) -> Option<f32> {
        if !self.map_contains(position) {
            return None;
        }
        let [x, _, z] = position.metres();
        let local = LocalFrame::new(self.origin)
            .to_local(GlobalPosition::new([x, 0., z])?)?
            .metres();
        self.terrain.height([local[0], local[2]])
    }
    /// Test in global f64 before converting a distant settlement to a local
    /// collision/render frame. Imported terrain can extend beyond that frame.
    pub fn objects_intersect_patch(&self, owner: ChunkId) -> bool {
        let Some(patch_origin) = owner.origin(128) else {
            return false;
        };
        let patch_origin = patch_origin.metres();
        let origin = self.origin.metres();
        let bounds = self.terrain.bounds();
        (0..2).all(|i| {
            origin[i * 2] + f64::from(bounds[1][i]) >= patch_origin[i * 2] - 128.
                && origin[i * 2] + f64::from(bounds[0][i]) <= patch_origin[i * 2] + 256.
        })
    }
    pub fn patch(&self, owner: ChunkId) -> Result<procedural::Patch> {
        self.patch_shared(owner, None)
    }
    pub(crate) fn patch_shared(
        &self,
        owner: ChunkId,
        cache: Option<&procedural::TileCache>,
    ) -> Result<procedural::Patch> {
        if let Some(imported) = &self.imported {
            let source = procedural::Source::Saved(imported.clone());
            let mut patch = procedural::Patch::load_shared(owner, &source, cache)?;
            if !self.objects_intersect_patch(owner) {
                return Ok(patch);
            }
            let offset = patch
                .frame
                .to_local(self.origin)
                .ok_or("Village outside patch frame")?
                .metres();
            let bounds = self.terrain.bounds();
            if (0..2).all(|i| {
                offset[i * 2] + bounds[1][i] >= -128. && offset[i * 2] + bounds[0][i] <= 256.
            }) {
                let mut colliders = patch.scene.colliders.clone();
                let objects = self.terrain.object_colliders();
                let offset = Vec3::from_array(offset);
                let key = ("static-objects-1", self.identity, owner.x, owner.z);
                let indices = theia_core::preparation::cached("collision", key, || {
                    let mut indices = Vec::new();
                    for (i, object) in objects.iter().enumerate() {
                        let centre = object.center + offset;
                        let bounds = object.shape.aabb(centre, Quat::IDENTITY, 0.);
                        if bounds.max.x >= -128.
                            && bounds.min.x <= 256.
                            && bounds.max.z >= -128.
                            && bounds.min.z <= 256.
                        {
                            indices.push(i);
                        }
                    }
                    Result::Ok(indices)
                })?;
                if indices.len() > objects.len() || indices.windows(2).any(|w| w[0] >= w[1]) {
                    return Err("Invalid collision broad-phase order".into());
                }
                for i in indices {
                    let mut collider = objects.get(i).ok_or("Invalid collider index")?.clone();
                    collider.center += offset;
                    colliders.push(collider);
                }
                self.terrain.trunks.append(offset, &mut colliders);
                if colliders.len() > patch.scene.colliders.len() {
                    patch.scene = StaticScene::new(colliders);
                }
            }
            return Ok(patch);
        }
        if !procedural::contains(owner) {
            return Err("Authored patch leaves supported domain".into());
        }
        let frame = LocalFrame::new(owner.origin(128).ok_or("Invalid patch origin")?);
        let offset = frame
            .to_local(self.origin)
            .ok_or("Authored world outside bounded patch frame")?
            .metres();
        let bounds = self.terrain.bounds();
        // Only owners intersecting the authored package or one neighbouring
        // preparation tile may hold a copy; never populate the continent with it.
        for i in 0..2 {
            if f64::from(offset[i * 2] + bounds[1][i]) < -128.
                || f64::from(offset[i * 2] + bounds[0][i]) > 256.
            {
                return Err("Requested patch is outside authored world".into());
            }
        }
        let mut colliders = self.terrain.physics.colliders.clone();
        for collider in &mut colliders {
            collider.center += bevy::prelude::Vec3::from_array(offset);
        }
        Ok(procedural::Patch {
            owner,
            frame,
            scene: StaticScene::new(colliders),
            ids: procedural::neighbours(owner, procedural::PATCH_RADIUS),
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;
    use std::sync::atomic::{AtomicU64, Ordering};
    static NEXT_FOLDER: AtomicU64 = AtomicU64::new(0);
    struct Folder(std::path::PathBuf);
    impl Drop for Folder {
        fn drop(&mut self) {
            let _ = std::fs::remove_dir_all(&self.0);
        }
    }
    fn fixture() -> (Folder, Anchor) {
        spawn_fixture([8000., 0., 8000.], false, false)
    }
    fn spawn_fixture(origin: [f64; 3], roof: bool, empty: bool) -> (Folder, Anchor) {
        let root = std::env::temp_dir().join(format!(
            "theia-authored-{}-{}-{}",
            std::process::id(),
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap()
                .as_nanos(),
            NEXT_FOLDER.fetch_add(1, Ordering::Relaxed)
        ));
        std::fs::create_dir(&root).unwrap();
        let visual = b"Synthetic visual snapshot; no rendered acceptance";
        let mut objects =
            vec![json!({"kind":"box","center":[4,1,0],"size":[1,2,4],"rotation":[0,0,0,1]})];
        let mut spawns = vec![[0., 0.1, 0.]];
        if roof {
            objects
                .push(json!({"kind":"box","center":[0,4,0],"size":[12,1,12],"rotation":[0,0,0,1]}));
            spawns.push([0., 4.6, 0.]);
        }
        if empty {
            spawns.clear();
        }
        let profile=serde_json::to_vec(&json!({"schema":4,"source_origin":[0,0,0],"bounds":[[-32,-32],[32,32]],"spawns":spawns,"visual_sha256":sha256(visual),"triangles":[[[-32,0,-32],[32,0,32],[32,0,-32]],[[-32,0,-32],[-32,0,32],[32,0,32]]],"static_shapes":{"meshes":[],"objects":objects}})).unwrap();
        let manifest=serde_json::to_vec(&json!({"schema":1,"content_id":"theia.test.authored","revision":1,"collision_schema":4,"collision_bytes":profile.len(),"collision_sha256":sha256(&profile),"visual_bytes":visual.len(),"visual_sha256":sha256(visual)})).unwrap();
        let identity = content::Manifest::decode(&manifest).unwrap().identity();
        let anchor = Anchor {
            schema: 1,
            origin,
            world_identity: identity,
            contact: None,
            contacts: vec![],
            imported: None,
        };
        for (name, bytes) in [
            ("terrain.json", profile),
            ("terrain.glb", visual.to_vec()),
            (content::MANIFEST_FILE, manifest),
            (ANCHOR_FILE, serde_json::to_vec(&anchor).unwrap()),
        ] {
            std::fs::write(root.join(name), bytes).unwrap();
        }
        (Folder(root), anchor)
    }
    fn imported_fixture() -> (Folder, Anchor) {
        let (folder, mut anchor) = spawn_fixture([8192., 0., 8192.], true, false);
        let root = folder.0.join("heightfield");
        std::fs::create_dir(&root).unwrap();
        let mut hashes = vec![];
        for z in 63_i64..67 {
            for x in 63_i64..103 {
                let mut data = b"THTILE01".to_vec();
                data.extend(x.to_le_bytes());
                data.extend(z.to_le_bytes());
                data.resize(24 + 65 * 65 * 4, 0);
                std::fs::write(root.join(format!("tile_{x}_{z}.height")), &data).unwrap();
                hashes.push(sha256(&data));
            }
        }
        let manifest = serde_json::to_vec(&json!({"schema":2,"content_id":"theia.test.village-ground","revision":1,
            "chunk_metres":128,"chunks_xz":[40,4],"chunk_origin":[63,63],"samples_per_axis":65,"tiles":hashes})).unwrap();
        std::fs::write(root.join("terrain.manifest.json"), &manifest).unwrap();
        let saved = crate::saved_terrain::Store::open(&root).unwrap();
        anchor.schema = 4;
        anchor.imported = Some(ImportedGround {
            directory: "heightfield".into(),
            identity: saved.identity(),
        });
        (folder, anchor)
    }
    #[test]
    fn client_lods_share_verified_reads_and_retry_failed_tiles() -> Result<()> {
        let (folder, _) = imported_fixture();
        let root = folder.0.join("heightfield");
        let id = ChunkId { x: 64, z: 64 };
        let path = root.join("tile_64_64.height");
        let original = std::fs::read(&path)?;
        let client = crate::saved_terrain::Store::open_client(&root)?;
        let cold = crate::saved_terrain::Store::open(&root)?;
        std::thread::scope(|scope| {
            for cells in [8, 32, 64, 32] {
                let (client, cold) = (&client, &cold);
                scope.spawn(move || {
                    assert_eq!(
                        client.geometry(id, cells).unwrap().positions,
                        cold.geometry(id, cells).unwrap().positions
                    );
                });
            }
        });
        assert_eq!(client.stats().tile_reads, 1);
        assert_eq!(cold.stats().tile_reads, 4);
        let reopened = crate::saved_terrain::Store::open_client(&root)?;
        std::fs::write(&path, [0; 24])?;
        assert!(reopened.geometry(id, 32).is_err());
        std::fs::write(&path, original)?;
        assert!(reopened.geometry(id, 32).is_ok());
        assert_eq!(reopened.stats().tile_reads, 2);
        Ok(())
    }

    #[test]
    fn regional_trunks_are_digest_bound_and_only_block_nearby_imported_patches() {
        let (folder, mut anchor) = imported_fixture();
        let root = &folder.0;
        let read = |path| -> serde_json::Value {
            serde_json::from_slice(&std::fs::read(root.join(path)).unwrap()).unwrap()
        };
        let mut profile = read("terrain.json");
        let mut manifest = read(content::MANIFEST_FILE);
        profile["regional"] = json!(true);
        profile["bounds"] = json!([[-32, -32], [2560, 200]]);
        profile["trunks"] = json!([[1280, -1, 24, 0.4, 6], [1281, -1, 25, 0.2, 4]]);
        let collision = serde_json::to_vec(&profile).unwrap();
        std::fs::write(root.join("terrain.json"), &collision).unwrap();
        manifest["collision_sha256"] = json!(sha256(&collision));
        manifest["collision_bytes"] = json!(collision.len());
        let manifest = serde_json::to_vec(&manifest).unwrap();
        std::fs::write(root.join(content::MANIFEST_FILE), &manifest).unwrap();
        anchor.world_identity = content::Manifest::decode(&manifest).unwrap().identity();
        std::fs::write(root.join(ANCHOR_FILE), serde_json::to_vec(&anchor).unwrap()).unwrap();
        let store = Store::open(root).unwrap();
        let spawn = store.patch(ChunkId { x: 64, z: 64 }).unwrap();
        assert_eq!(spawn.scene.colliders.len(), spawn.ids.len() + 2);
        for x in [73, 74] {
            let patch = store.patch(ChunkId { x, z: 64 }).unwrap();
            assert_eq!(patch.scene.colliders.len(), patch.ids.len() + 1);
            let point = |z| GlobalPosition::new([9472., 0.05, 8192. + z]).unwrap();
            assert!(patch.try_spawn_near(point(24.)).is_none());
            assert!(patch.try_spawn_near(point(28.)).is_some());
        }
        profile["trunks"][0][3] = json!(0.8);
        std::fs::write(
            root.join("terrain.json"),
            serde_json::to_vec(&profile).unwrap(),
        )
        .unwrap();
        assert!(Store::open(root).is_err());
    }
    #[test]
    fn imported_village_uses_one_streamed_ground_and_retains_objects_across_tiles() {
        let (folder, mut anchor) = imported_fixture();
        let root = folder.0.join("heightfield");
        let saved = crate::saved_terrain::Store::open(&root).unwrap();
        let publish = |a: &Anchor| {
            std::fs::write(folder.0.join(ANCHOR_FILE), serde_json::to_vec(a).unwrap()).unwrap()
        };
        publish(&anchor);
        let store = Arc::new(Store::open(&folder.0).unwrap());
        let source = procedural::Source::Authored(store.clone());
        assert_eq!(source.cells(), 64);
        assert!(!source.contains(ChunkId { x: 62, z: 64 }));
        assert!(!source.valid_spawn_xz([8064., 8192.]));
        assert_eq!(
            source
                .geometry(ChunkId { x: 64, z: 64 }, 64)
                .unwrap()
                .positions
                .len(),
            65 * 65
        );
        let patch = store.patch(ChunkId { x: 64, z: 64 }).unwrap();
        assert_eq!(patch.ids.len(), 9);
        // Nine exact heightfields and two authored objects: neither duplicate
        // legacy ground nor the old 64m world's boundary walls are inserted.
        assert_eq!(patch.scene.colliders.len(), 11);
        assert!((patch.scene.ground([0., 0.], 10.).unwrap().0 - 4.5).abs() < 0.001);
        assert!(patch.scene.ground([40., 40.], 10.).unwrap().0.abs() < 0.001);
        let outer = store.patch(ChunkId { x: 66, z: 64 }).unwrap();
        assert_eq!(outer.scene.colliders.len(), outer.ids.len());
        assert!(outer.scene.ground([20., 20.], 10.).unwrap().0.abs() < 0.001);
        assert!(store.patch(ChunkId { x: 103, z: 64 }).is_err());
        let distant = ChunkId { x: 100, z: 64 };
        assert!(!store.objects_intersect_patch(distant));
        let patch = store.patch(distant).unwrap();
        assert_eq!(patch.scene.colliders.len(), patch.ids.len());
        let identity = store.identity();
        anchor.imported.as_mut().unwrap().identity[0] ^= 1;
        publish(&anchor);
        assert!(Store::open(&folder.0).is_err());
        anchor.imported.as_mut().unwrap().identity = saved.identity();
        anchor.imported.as_mut().unwrap().directory = "../heightfield".into();
        publish(&anchor);
        assert!(Store::open(&folder.0).is_err());
        anchor.imported.as_mut().unwrap().directory = "heightfield".into();
        anchor.schema = 3;
        publish(&anchor);
        assert!(Store::open(&folder.0).is_err());
        anchor.schema = 4;
        publish(&anchor);
        assert_eq!(Store::open(&folder.0).unwrap().identity(), identity);
        let tile = root.join("tile_66_64.height");
        let mut bytes = std::fs::read(&tile).unwrap();
        bytes[24] ^= 1;
        std::fs::write(tile, bytes).unwrap();
        assert!(
            Store::open(&folder.0)
                .unwrap()
                .patch(ChunkId { x: 66, z: 64 })
                .is_err()
        );
    }
    #[test]
    fn map_samples_use_checked_global_origin_and_do_not_extend_the_world() {
        let (folder, _) = spawn_fixture([8192., 0., 8064.], true, false);
        let store = Store::open(&folder.0).unwrap();
        let identity = store.identity();
        let spawn = store.spawn(0).unwrap();
        // A topographic map shows the upper roof even when an actor stands
        // below it. Requested Y must not select a different support layer or
        // change the immutable world's identity.
        for y in [0., 4.6, -100.] {
            assert_eq!(
                store.map_height(GlobalPosition::new([8192., y, 8064.]).unwrap()),
                Some(4.5)
            );
        }
        assert_eq!(
            store.map_height(GlobalPosition::new([8200., 0., 8064.]).unwrap()),
            Some(0.)
        );
        for xz in [
            [8159.9, 8064.],
            [8224.1, 8064.],
            [8192., 8031.9],
            [8192., 8096.1],
            [0., 0.],
        ] {
            assert_eq!(
                store.map_height(GlobalPosition::new([xz[0], 0., xz[1]]).unwrap()),
                None
            );
        }
        assert_eq!(store.identity(), identity);
        assert_eq!(store.spawn(0).unwrap(), spawn);
    }
    #[test]
    fn regional_contact_anchor_supports_sidekick_residents_within_both_budgets() {
        use theia_core::appearance::{Appearance, sidekick};
        let (folder, mut anchor) = fixture();
        anchor.schema = 3;
        let settings = theia_core::npc::Settings {
            appearance: Some(Appearance::from_sidekick(
                sidekick::Look::new(1, true, [0; sidekick::SLOTS.len()], [(1, 4), (3, 7)]).unwrap(),
            )),
            stature: Some(theia_core::npc::Stature::Dwarven),
            assist: None,
        };
        anchor.contacts = (0..theia_core::dialogue::catalog::MAX_CONTACTS)
            .map(|i| Contact {
                npc: format!("theia.covenant.road-resident-{i}"),
                feet: [7982. + (i % 18) as f64, 0.03, 7982. + (i / 18) as f64],
                settings: Some(settings),
                yaw_degrees: Some(242.38),
                escort_destination: None,
            })
            .collect();
        let file = folder.0.join(ANCHOR_FILE);
        let mut bytes = serde_json::to_vec(&anchor).unwrap();
        std::fs::write(&file, &bytes).unwrap();
        let loaded = Store::open(&folder.0).unwrap();
        assert_eq!(
            serde_json::to_vec(&loaded.contacts).unwrap(),
            serde_json::to_vec(&anchor.contacts).unwrap()
        );
        bytes.resize(MAX_ANCHOR_BYTES + 1, b' ');
        std::fs::write(&file, bytes).unwrap();
        assert!(Store::open(&folder.0).is_err());
        let mut extra = anchor.contacts[0].clone();
        extra.npc = "theia.covenant.extra".into();
        anchor.contacts.push(extra);
        std::fs::write(file, serde_json::to_vec(&anchor).unwrap()).unwrap();
        assert!(Store::open(&folder.0).is_err());
    }
    #[test]
    fn contact_collection_requires_bijection_and_supported_distinct_versioned_placements() {
        let (folder, mut anchor) = spawn_fixture([8192., 0., 8192.], true, false);
        let profile = crate::dialogue::Profile::from_catalog_json(include_bytes!(
            "../../../content/quests/development-valley-contacts.json"
        ))
        .unwrap();
        anchor.schema = 3;
        anchor.contacts = profile
            .contacts()
            .enumerate()
            .map(|(i, p)| Contact {
                npc: p.npc().as_str().into(),
                feet: [8192. + i as f64, 0.03, 8192.],
                settings: None,
                yaw_degrees: None,
                escort_destination: None,
            })
            .collect();
        let publish = |a: &Anchor| {
            std::fs::write(folder.0.join(ANCHOR_FILE), serde_json::to_vec(a).unwrap()).unwrap()
        };
        publish(&anchor);
        let store = Store::open(&folder.0).unwrap();
        let identity = store.identity();
        assert_eq!(
            store
                .contact_placements(profile.catalog().unwrap())
                .unwrap()
                .len(),
            2
        );
        assert!(store.contact_placement(&profile).is_err());
        anchor.contacts[1].feet[0] += 1.;
        publish(&anchor);
        assert_ne!(Store::open(&folder.0).unwrap().identity(), identity);
        let saved = anchor.contacts.clone();
        anchor.contacts[1].npc = anchor.contacts[0].npc.clone();
        publish(&anchor);
        assert!(Store::open(&folder.0).is_err());
        anchor.contacts = saved.clone();
        anchor.contacts.pop();
        publish(&anchor);
        assert!(
            Store::open(&folder.0)
                .unwrap()
                .contact_placements(profile.catalog().unwrap())
                .is_err()
        );
        anchor.contacts = saved.clone();
        anchor.contacts[1].npc = "unknown.contact".into();
        publish(&anchor);
        assert!(
            Store::open(&folder.0)
                .unwrap()
                .contact_placements(profile.catalog().unwrap())
                .is_err()
        );
        anchor.contacts = saved.clone();
        anchor.contacts[1].feet[1] = 100.;
        publish(&anchor);
        assert!(Store::open(&folder.0).is_err());
        anchor.contacts = saved;
        anchor.schema = 2;
        publish(&anchor);
        assert!(Store::open(&folder.0).is_err());
    }
    #[test]
    fn contact_metadata_is_versioned_supported_profile_checked_and_identity_bound() {
        let (folder, mut anchor) = spawn_fixture([8192., 0., 8192.], true, false);
        let legacy = Store::open(&folder.0).unwrap().identity();
        let mut oversized = serde_json::to_vec(&anchor).unwrap();
        oversized.resize(4097, b' ');
        std::fs::write(folder.0.join(ANCHOR_FILE), oversized).unwrap();
        assert!(
            Store::open(&folder.0).is_err(),
            "Legacy anchor budget stays 4 KiB"
        );
        std::fs::write(
            folder.0.join(ANCHOR_FILE),
            serde_json::to_vec(&anchor).unwrap(),
        )
        .unwrap();
        let profile = crate::dialogue::Profile::from_json(include_bytes!(concat!(
            env!("CARGO_MANIFEST_DIR"),
            "/../../content/gameplay/development-dialogue.json"
        )))
        .unwrap();
        anchor.schema = 2;
        anchor.contact = Some(Contact {
            npc: profile.profile().npc().as_str().into(),
            feet: [8192., 0.03, 8192.],
            settings: None,
            yaw_degrees: None,
            escort_destination: None,
        });
        let publish = |anchor: &Anchor| {
            std::fs::write(
                folder.0.join(ANCHOR_FILE),
                serde_json::to_vec(anchor).unwrap(),
            )
            .unwrap()
        };
        publish(&anchor);
        let floor = Arc::new(Store::open(&folder.0).unwrap());
        assert_ne!(legacy, floor.identity());
        let source = procedural::Source::Authored(floor.clone());
        let placement = crate::dialogue::Placement::resolve("authored", &source, &profile).unwrap();
        assert_eq!(placement.focus().unwrap().metres(), [8192., 0.03, 8192.]);
        assert!(
            crate::dialogue::Placement::resolve(
                "authored",
                &procedural::Source::Procedural,
                &profile
            )
            .is_err()
        );
        anchor.contact.as_mut().unwrap().feet[1] = 4.53;
        publish(&anchor);
        assert_ne!(floor.identity(), Store::open(&folder.0).unwrap().identity());
        anchor.contact.as_mut().unwrap().npc = "theia.other.contact".into();
        publish(&anchor);
        assert!(
            Store::open(&folder.0)
                .unwrap()
                .contact_placement(&profile)
                .is_err()
        );
        for y in [4., 100.] {
            anchor.contact.as_mut().unwrap().feet[1] = y;
            publish(&anchor);
            assert!(Store::open(&folder.0).is_err());
        }
        anchor.contact.as_mut().unwrap().feet[1] = 0.03;
        anchor.schema = 1;
        publish(&anchor);
        assert!(Store::open(&folder.0).is_err());
        anchor.schema = 2;
        anchor.contact = None;
        publish(&anchor);
        assert!(Store::open(&folder.0).is_err());
    }
    #[test]
    fn explicit_guide_height_selects_its_floor_and_rejects_unsupported_positions_atomically() {
        use crate::dialogue::{Placement, Profile};
        let (folder, _) = spawn_fixture([8192., 0., 8192.], true, false);
        let store = Arc::new(Store::open(&folder.0).unwrap());
        let profile = Arc::new(
            Profile::from_json(include_bytes!(concat!(
                env!("CARGO_MANIFEST_DIR"),
                "/../../content/gameplay/development-dialogue.json"
            )))
            .unwrap(),
        );
        let mut identities = Vec::new();
        for height in [0.1, 4.6] {
            let mut world = crate::simulation::World::with_terrain_source(
                [8192.; 2],
                1.,
                procedural::Source::Authored(store.clone()),
            )
            .unwrap();
            world.enable_prediction().unwrap();
            let base = world.identity();
            for position in [[8192., 20., 8192.], [8192., 4., 8192.], [0.; 3]] {
                assert!(
                    world
                        .spawn_placed_guide(
                            profile.clone(),
                            Placement::Feet(GlobalPosition::new(position).unwrap())
                        )
                        .is_err()
                );
                assert!(world.dialogue_profile().is_none());
                assert_eq!(world.identity(), base);
            }
            let placement = Placement::Feet(GlobalPosition::new([8192., height, 8192.]).unwrap());
            let focus = placement.focus().unwrap();
            let count = world
                .procedural()
                .unwrap()
                .patch(focus)
                .unwrap()
                .scene
                .colliders
                .len();
            let guide = world
                .spawn_placed_guide(profile.clone(), placement)
                .unwrap();
            let expected = if height < 1. { 0. } else { 4.5 } + f64::from(crate::world::PAWN_Y);
            assert!((guide.position.metres()[1] - expected).abs() < 0.01);
            world.enable_classic().unwrap();
            assert_eq!(
                world.identity(),
                crate::classic::profile_identity(placement.identity(base, profile.hash()))
            );
            identities.push(world.identity());
            assert_eq!(
                world
                    .procedural()
                    .unwrap()
                    .patch(focus)
                    .unwrap()
                    .scene
                    .colliders
                    .len(),
                count
            );
            let body = |slot| {
                let mut p = store.spawn(slot).unwrap().metres();
                p[1] += f64::from(crate::world::PAWN_Y);
                GlobalPosition::new(p).unwrap()
            };
            let ground = world.join_restored(body(0)).unwrap();
            let rooftop = world.join_restored(body(1)).unwrap();
            assert_eq!(world.nearby_guide(ground).is_some(), height < 1.);
            assert_eq!(world.nearby_guide(rooftop).is_some(), height > 1.);
            assert!(
                world
                    .spawn_placed_guide(profile.clone(), placement)
                    .is_err()
            );
        }
        assert_ne!(identities[0], identities[1]);
    }
    #[test]
    fn test_players_bind_checked_xyz_to_client_ids_and_refuse_stale_or_unsafe_plans() {
        use crate::renet_runtime::test_players::{MAX_BYTES, Plan};
        let (folder, _) = spawn_fixture([8192., 0., 8192.], true, false);
        let store = Arc::new(Store::open(&folder.0).unwrap());
        let mut world = crate::simulation::World::with_terrain_source(
            [8192.; 2],
            1.,
            procedural::Source::Authored(store.clone()),
        )
        .unwrap();
        let document = json!({"schema":1,"world_identity":store.identity(),"players":[
            {"client_id":2,"feet":[8192.,4.6,8192.]},
            {"client_id":1,"feet":[8190.,0.1,8192.]}
        ]});
        let bytes = serde_json::to_vec(&document).unwrap();
        assert!(Plan::from_json(&bytes, &world).is_err());
        world.enable_prediction().unwrap();
        world.enable_classic().unwrap();
        let original_identity = world.identity();
        for client_id in [0, 5, u64::MAX] {
            let mut invalid = document.clone();
            // Every syntactic invalidity is refused before there can be admission.
            invalid["players"][0]["client_id"] = json!(client_id);
            assert!(Plan::from_json(&serde_json::to_vec(&invalid).unwrap(), &world).is_err());
        }
        for (field, value) in [
            ("schema", json!(2)),
            ("world_identity", json!(vec![0; 32])),
            ("players", json!([])),
            ("unknown", json!(true)),
        ] {
            let mut invalid = document.clone();
            invalid[field] = value;
            assert!(Plan::from_json(&serde_json::to_vec(&invalid).unwrap(), &world).is_err());
        }
        let mut duplicate = document.clone();
        duplicate["players"][0]["client_id"] = json!(1);
        assert!(Plan::from_json(&serde_json::to_vec(&duplicate).unwrap(), &world).is_err());
        assert!(Plan::from_json(&vec![b' '; MAX_BYTES + 1], &world).is_err());
        let mut four = document.clone();
        for client_id in [3, 4] {
            four["players"].as_array_mut().unwrap().push(json!({
                "client_id": client_id, "feet": [8190., 0.1, 8192.]
            }));
        }
        let plan = Plan::from_json(&serde_json::to_vec(&four).unwrap(), &world).unwrap();
        assert_eq!(plan.positions().len(), 4);
        assert!(plan.prepare(&world).is_ok());
        four["players"].as_array_mut().unwrap().push(json!({
            "client_id": 5, "feet": [8190., 0.1, 8192.]
        }));
        assert!(Plan::from_json(&serde_json::to_vec(&four).unwrap(), &world).is_err());
        for feet in [
            [8192., 100., 8192.],
            [8192., 4., 8192.],
            [8196., 0.1, 8192.],
        ] {
            let mut invalid = document.clone();
            invalid["players"][0]["feet"] = json!(feet);
            let plan = Plan::from_json(&serde_json::to_vec(&invalid).unwrap(), &world).unwrap();
            assert!(plan.prepare(&world).is_err());
            assert!(!world.has_players());
            assert_eq!(world.identity(), original_identity);
        }
        let plan = Plan::from_json(&bytes, &world).unwrap();
        let positions = plan.positions();
        assert_eq!(positions[0].metres()[0], 8190.);
        assert_eq!(positions[1].metres()[0], 8192.);
        assert!((positions[1].metres()[1] - positions[0].metres()[1] - 4.5).abs() < 0.0001);
        plan.prepare(&world).unwrap();
        // Reverse arrival and an unrelated target do not define the client's spawn.
        world.spawn_development_target([8188., 8192.]).unwrap();
        for position in positions.into_iter().rev() {
            let actor = world.join_restored(position).unwrap();
            assert_eq!(world.global_position(actor), Some(position));
        }
        assert!(
            Plan::from_json(&bytes, &world)
                .unwrap()
                .prepare(&world)
                .is_err()
        );
    }

    #[test]
    fn authored_developer_reset_uses_the_saved_floor_and_clears_falling() {
        use crate::{
            commands::Command,
            prediction_wire::Commands,
            simulation::World,
            wire::{ChunkReady, Intent, VERSION},
        };
        let (folder, _) = spawn_fixture([8192., 0., 8192.], true, false);
        let source = procedural::Source::Authored(Arc::new(Store::open(&folder.0).unwrap()));
        let mut world = World::with_terrain_source([8192., 8192.], 1., source).unwrap();
        world.enable_prediction().unwrap();
        world.enable_classic().unwrap();
        let spawn = world.development_player_spawn(1).unwrap();
        let mut checkpoint = world.development_player_spawn(2).unwrap().metres();
        checkpoint[1] += 1.;
        let checkpoint = GlobalPosition::new(checkpoint).unwrap();
        let mut ordinary = World::with_terrain_source(
            [8192., 8192.],
            1.,
            world.procedural().unwrap().source.clone(),
        )
        .unwrap();
        ordinary.enable_prediction().unwrap();
        ordinary.enable_classic().unwrap();
        ordinary.join_restored(checkpoint).unwrap();
        assert!(!ordinary.reset_development_position());

        world.enable_development_speed().unwrap();
        assert!(world.set_development_speed(4));
        let id = world.join_restored(checkpoint).unwrap();
        let epoch = world.epoch();
        let ready = ChunkReady {
            version: VERSION,
            epoch,
            sequence: 1,
            chunks: world
                .procedural()
                .unwrap()
                .patch(spawn)
                .unwrap()
                .ids
                .iter()
                .map(|c| [c.x, c.z])
                .collect(),
        };
        assert!(world.client_ready(id, &ready));
        world.step();
        let before = world.correction(id).unwrap().state;
        assert!(before.pose.motion.vertical_speed < 0.);
        let input = |stream_epoch| Commands {
            epoch,
            stream_epoch,
            ready_sequence: 1,
            commands: vec![Command {
                tick: before.input.tick + 1,
                sequence: 1,
                intent: Intent {
                    axes: [0, -1000],
                    facing: before.pose.facing,
                    ..Intent::default()
                },
            }],
        };
        assert_eq!(world.command(id, &input(before.input.stream_epoch)), 1);
        assert!(world.reset_development_position());
        let reset = world.correction(id).unwrap();
        assert_eq!(reset.speed, 4);
        assert_eq!(reset.state.pose.motion.vertical_speed, 0.);
        assert_eq!(
            reset.state.input.stream_epoch,
            before.input.stream_epoch + 1
        );
        assert_eq!(world.global_position(id), Some(spawn));
        assert_eq!(world.command(id, &input(before.input.stream_epoch)), 0);
        assert_eq!(world.command(id, &input(reset.state.input.stream_epoch)), 1);
        world.poll_terrain();
        world.step();
        // The client will not resend an unchanged chunk set after a short reset.
        let end = world.global_position(id).unwrap().metres();
        assert!((end[2] - spawn.metres()[2]).abs() > 0.05);
        assert!((end[1] - spawn.metres()[1]).abs() < 0.05);
        assert_eq!(world.movement_recoveries(), 0);
        world.join().unwrap();
        assert!(!world.reset_development_position());
    }
    #[test]
    fn authored_spawn_keeps_ground_and_roof_layers_for_all_player_slots() {
        let (folder, _) = spawn_fixture([8192., 0., 8192.], true, false);
        let store = Arc::new(Store::open(&folder.0).unwrap());
        let ground = store.spawn(0).unwrap();
        let roof = store.spawn(1).unwrap();
        assert!(ground.metres()[1] < 0.02);
        assert!((roof.metres()[1] - 4.5).abs() < 0.02);
        let source = procedural::Source::Authored(store);
        assert!(
            crate::simulation::World::with_terrain_source([8000., 8000.], 1., source.clone())
                .is_err()
        );
        let mut world =
            crate::simulation::World::with_terrain_source([8192., 8192.], 1., source).unwrap();
        world.enable_prediction().unwrap();
        world.enable_classic().unwrap();
        for slot in 1..=4 {
            let expected = if slot % 2 == 1 { ground } else { roof };
            let development = world.development_player_spawn(slot).unwrap();
            let id = world.join().unwrap();
            let actual = world.global_position(id).unwrap();
            assert_eq!(actual, development);
            let mut feet = actual.metres();
            feet[1] -= f64::from(crate::world::PAWN_Y);
            assert_eq!([feet[0], feet[2]], [8192., 8192.]);
            assert!((feet[1] - expected.metres()[1]).abs() < 0.001);
            world.validate_restored_player(actual).unwrap();
        }
        let mut restored = ground.metres();
        restored[1] += f64::from(crate::world::PAWN_Y);
        let restored = GlobalPosition::new(restored).unwrap();
        let id = world.join_restored(restored).unwrap();
        assert_eq!(world.global_position(id), Some(restored));
    }
    #[test]
    fn authored_world_without_explicit_spawn_refuses() {
        let (folder, _) = spawn_fixture([8192., 0., 8192.], false, true);
        assert!(
            Store::open(&folder.0)
                .err()
                .unwrap()
                .to_string()
                .contains("explicit safe player spawn")
        );
    }
    #[test]
    fn authored_world_preserves_frame_collision_and_can_prepare_classic_guide() {
        let (folder, _) = fixture();
        let store = Arc::new(Store::open(&folder.0).unwrap());
        let mut heights = Vec::new();
        for owner in [ChunkId { x: 62, z: 62 }, ChunkId { x: 63, z: 62 }] {
            let patch = store.patch(owner).unwrap();
            let position = patch.try_spawn(8000., 8000.).unwrap();
            heights.push(position.metres()[1]);
            let a = patch
                .frame
                .to_local(GlobalPosition::new([8000., 1., 8000.]).unwrap())
                .unwrap();
            let b = patch
                .frame
                .to_local(GlobalPosition::new([8008., 1., 8000.]).unwrap())
                .unwrap();
            assert!(!patch.scene.line_clear(a.metres().into(), b.metres().into()));
        }
        assert!((heights[0] - heights[1]).abs() < 0.0001);
        assert!(store.patch(ChunkId { x: 1, z: 1 }).is_err());
        let mut world = crate::simulation::World::with_terrain_source(
            [8000., 8000.],
            1.,
            procedural::Source::Authored(store),
        )
        .unwrap();
        world.enable_prediction().unwrap();
        world.enable_classic().unwrap();
        let before = world
            .procedural()
            .unwrap()
            .patches
            .values()
            .next()
            .unwrap()
            .scene
            .colliders
            .len();
        let profile = Arc::new(
            crate::dialogue::Profile::from_json(include_bytes!(concat!(
                env!("CARGO_MANIFEST_DIR"),
                "/../../content/gameplay/development-dialogue.json"
            )))
            .unwrap(),
        );
        let guide = world
            .spawn_development_guide(profile, [8008., 8000.])
            .unwrap();
        assert_eq!(guide.position.metres()[0], 8008.);
        assert_eq!(
            world
                .procedural()
                .unwrap()
                .patches
                .values()
                .next()
                .unwrap()
                .scene
                .colliders
                .len(),
            before
        );
        assert!(world.prediction_enabled() && world.classic_enabled());
    }
    #[test]
    fn authored_world_binds_origin_content_and_immutable_visual_bytes() {
        let (folder, mut anchor) = fixture();
        let store = Store::open(&folder.0).unwrap();
        let visual = store.visual();
        anchor.origin[0] += 128.;
        std::fs::write(
            folder.0.join(ANCHOR_FILE),
            serde_json::to_vec(&anchor).unwrap(),
        )
        .unwrap();
        assert_ne!(store.identity(), Store::open(&folder.0).unwrap().identity());
        anchor.world_identity[0] ^= 1;
        std::fs::write(
            folder.0.join(ANCHOR_FILE),
            serde_json::to_vec(&anchor).unwrap(),
        )
        .unwrap();
        assert!(Store::open(&folder.0).is_err());
        anchor.world_identity[0] ^= 1;
        anchor.origin = [0.; 3];
        std::fs::write(
            folder.0.join(ANCHOR_FILE),
            serde_json::to_vec(&anchor).unwrap(),
        )
        .unwrap();
        assert!(Store::open(&folder.0).is_err());
        anchor.origin = [8000., 0., 8000.];
        std::fs::write(
            folder.0.join(ANCHOR_FILE),
            serde_json::to_vec(&anchor).unwrap(),
        )
        .unwrap();
        std::fs::write(folder.0.join("terrain.glb"), b"changed").unwrap();
        assert!(Store::open(&folder.0).is_err());
        assert_eq!(
            visual.as_slice(),
            b"Synthetic visual snapshot; no rendered acceptance"
        );
    }
}
