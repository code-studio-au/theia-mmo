//! Export additional scenery copies using only models already placed in a
//! regional terrain draft. Positions are local to the checked draft origin.
use crate::{Zone, scenery_library, scenery_scene};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{
    collections::{BTreeMap, BTreeSet},
    path::Path,
};
use theia_zone::scenery::SceneryPlacement;

const MAX_INSTANCES: usize = 375_000;
const MAX_OBJECTS: usize = 4096;
const MAX_LIGHTS: usize = 128;
const MAX_BYTES: usize = 32 * 1024 * 1024;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Binding {
    file: String,
    bytes: usize,
    sha256: String,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Layer {
    schema: u32,
    origin: [f64; 3],
    terrain_identity: [u8; 32],
    assets: Vec<String>,
    // Asset slot, local metres (x, y, z), yaw in degrees, uniform scale.
    instances: Vec<(usize, f64, f64, f64, f64, f64)>,
    objects: Vec<Body>,
    // Compact terrain collision, local x, base y, z, radius and height.
    #[serde(default)]
    trunks: Vec<[f64; 5]>,
    // Warm point lights, local x, y, z, lumens and range in metres.
    #[serde(default)]
    lights: Vec<[f64; 5]>,
}

// The layer can add only fitted primitives, never its own mesh pool or
// heightfield. Terrain::decode checks the final schema-4 shapes together.
#[derive(Deserialize, Serialize)]
#[serde(tag = "kind", rename_all = "snake_case", deny_unknown_fields)]
enum Body {
    Box {
        center: [f32; 3],
        size: [f32; 3],
        rotation: [f32; 4],
        #[serde(skip_serializing_if = "Option::is_none")]
        queries: Option<u32>,
    },
    Capsule {
        center: [f32; 3],
        radius: f32,
        half_segment: [f32; 3],
        #[serde(skip_serializing_if = "Option::is_none")]
        queries: Option<u32>,
    },
}

impl Binding {
    pub fn load(self, root: &Path, existing_bytes: usize) -> Result<Layer, String> {
        if !(1..=MAX_BYTES).contains(&self.bytes)
            || existing_bytes > scenery_library::MAX_LIBRARY_BYTES - self.bytes
            || self.sha256.len() != 64
            || !self.sha256.bytes().all(|b| b.is_ascii_hexdigit())
            || self.file != format!("{}.layer.json", self.sha256)
        {
            return Err("Invalid regional layer binding or byte budget".into());
        }
        let path = root
            .join(&self.file)
            .canonicalize()
            .map_err(|e| e.to_string())?;
        if !path.starts_with(root) {
            return Err("Regional layer escapes scenery library".into());
        }
        let raw = scenery_library::bounded(&path, self.bytes)?;
        let hash: String = theia_network::terrain::sha256(&raw)
            .iter()
            .map(|b| format!("{b:02x}"))
            .collect();
        if raw.len() != self.bytes || hash != self.sha256 {
            return Err("Regional layer bytes do not match catalog".into());
        }
        let layer: Layer = serde_json::from_slice(&raw).map_err(|e| e.to_string())?;
        if layer.schema != 1
            || !(1..=scenery_library::MAX_CATALOG_ASSETS).contains(&layer.assets.len())
            || layer.assets.iter().collect::<BTreeSet<_>>().len() != layer.assets.len()
            || !(1..=MAX_INSTANCES).contains(&layer.instances.len())
            || layer.trunks.len() > MAX_INSTANCES
            || layer.lights.len() > MAX_LIGHTS
            || layer.objects.len() > MAX_OBJECTS
        {
            return Err("Invalid regional layer schema, assets or counts".into());
        }
        Ok(layer)
    }
}

impl Layer {
    pub(super) fn matches(&self, zone: &Zone) -> bool {
        zone.origin == self.origin
            && zone.imported_terrain.as_ref().map(|source| source.identity)
                == Some(self.terrain_identity)
    }

    /// Export and the read-only viewport share bounds, transforms and asset resolution.
    pub(super) fn visit(
        &self,
        zone: &Zone,
        prototypes: &BTreeMap<&str, (usize, &scenery_library::Entry)>,
        mut visit: impl FnMut(usize, &scenery_library::Entry, bevy::prelude::Transform, [f64; 5]),
    ) -> Result<(), String> {
        let mut slots = self
            .assets
            .iter()
            .map(|id| {
                let &(index, entry) = prototypes
                    .get(id.as_str())
                    .ok_or_else(|| format!("Regional asset has no placed model: {id}"))?;
                Ok((
                    index,
                    entry,
                    SceneryPlacement {
                        id: 1,
                        name: entry.name.clone(),
                        asset: id.clone(),
                        position: [0.; 3],
                        yaw_degrees: 0.,
                        scale: 1.,
                    },
                ))
            })
            .collect::<Result<Vec<_>, String>>()?;
        for &(slot, x, y, z, yaw, scale) in &self.instances {
            let (index, entry, placement) = slots
                .get_mut(slot)
                .ok_or_else(|| format!("Unbound regional scenery slot {slot}"))?;
            placement.position = zone.global([x as f32, y as f32, z as f32])?;
            placement.yaw_degrees = yaw;
            placement.scale = scale;
            placement.validate(zone)?;
            let transform = scenery_scene::transform(zone, placement, entry).map_err(|reason| {
                format!("Regional scenery {} at [{x}, {y}, {z}]: {reason}", entry.id)
            })?;
            visit(*index, entry, transform, [x, y, z, yaw, scale]);
        }
        Ok(())
    }

    pub fn append(
        &self,
        zone: &Zone,
        prototypes: &BTreeMap<&str, (usize, &scenery_library::Entry)>,
        document: &mut Value,
        profile: &mut Value,
    ) -> Result<Value, String> {
        // Prepared::new retains the imported terrain only for regional exports.
        if !self.matches(zone) {
            return Err(
                "Regional scenery requires its original terrain identity and origin".into(),
            );
        }
        let objects = profile["static_shapes"]["objects"]
            .as_array_mut()
            .ok_or("Missing static bodies")?;
        if objects.len() + self.objects.len() > MAX_OBJECTS {
            return Err("Regional scenery exceeds combined static body budget".into());
        }
        for body in &self.objects {
            let (Body::Box { center, .. } | Body::Capsule { center, .. }) = body;
            zone.check_position(zone.global(*center)?, 0.)?;
        }
        let [min, max] = zone.local_bounds();
        for &[x, y, z, radius, height] in &self.trunks {
            if !(0.05..=4.).contains(&radius)
                || !(0.1..=96.).contains(&height)
                || !(min[0] as f64 + radius..=max[0] as f64 - radius).contains(&x)
                || !(min[2] as f64 + radius..=max[2] as f64 - radius).contains(&z)
                || !(-4095.0..=4095.0 - height).contains(&y)
            {
                return Err("Invalid regional trunk dimensions or position".into());
            }
        }
        if self.lights.len() > MAX_LIGHTS {
            return Err("Too many regional lights".into());
        }
        for &[x, y, z, power, range] in &self.lights {
            if !(1.0..=500_000.).contains(&power) || !(0.5..=32.).contains(&range) {
                return Err("Invalid regional light output or range".into());
            }
            zone.check_position(zone.global([x as f32, y as f32, z as f32])?, 0.)?;
        }
        let mut instances = Vec::with_capacity(self.instances.len());
        let mut triangles = 0_u64;
        self.visit(
            zone,
            prototypes,
            |index, entry, _, [x, y, z, yaw, scale]| {
                triangles += entry.triangles as u64;
                instances.push(json!([index, x, y, z, yaw, scale]));
            },
        )?;
        // Exported water follows the sculpted channel. Use a lit surface so the bridge
        // and bank cast shadows across it, leaving the editor's blue guide unchanged.
        if let Some(stream) = document["materials"]
            .as_array_mut()
            .and_then(|materials| materials.iter_mut().find(|m| m["name"] == "Stream guide"))
        {
            stream["name"] = json!("Channel water");
            stream["pbrMetallicRoughness"]["baseColorFactor"] = json!([0.035, 0.26, 0.32, 0.84]);
            stream["pbrMetallicRoughness"]["roughnessFactor"] = json!(0.32);
            if let Some(extensions) = stream.get_mut("extensions").and_then(Value::as_object_mut) {
                extensions.remove("KHR_materials_unlit");
            }
        }
        document["extras"]["theia_dressing"] = json!({
            "schema": 1, "daylight": true,
        });
        document["extras"]["theia_dressing"]["instances"] = Value::Array(instances);
        if !self.lights.is_empty() {
            document["extras"]["theia_dressing"]["lights"] = json!(self.lights);
        }
        objects.extend(self.objects.iter().map(|body| json!(body)));
        if !self.trunks.is_empty() {
            profile["trunks"] = json!(self.trunks);
        }
        Ok(json!({
            "placements": self.instances.len(), "visual_triangles": triangles,
            "static_bodies": self.objects.len(), "prototypes": self.assets.len(),
            "trunks": self.trunks.len(), "lights": self.lights.len()
        }))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn layer() -> Value {
        json!({
            "schema": 1, "origin": [256, 0, 256], "terrain_identity": vec![5_u8; 32],
            "assets": ["test.willow"], "instances": [[0, 120, 17, -3, 88, 1.25]],
            "objects": [
                {"kind":"capsule", "center":[120,19,-3], "radius":0.3, "half_segment":[0,2,0]},
                {"kind":"box", "center":[10,5,0], "size":[4,10,6], "rotation":[0,0,0,1], "queries":1}
            ]
        })
    }

    fn zone() -> Zone {
        Zone {
            schema: 20,
            origin: [256., 0., 256.],
            imported_terrain: Some(serde_json::from_value(json!({
                "package":"ground", "identity":vec![5_u8; 32], "bounds":[[0,0],[512,512]], "cells":64
            })).unwrap()),
            ..Zone::default()
        }
    }

    fn append(layer: Value, zone: &Zone, existing: usize) -> Result<(Value, Value, Value), String> {
        let entry: scenery_library::Entry = serde_json::from_value(json!({
            "id":"test.willow","name":"Willow","file":"unused","bytes":1,"sha256":"",
            "bounds":[[-2,0,-2],[2,8,2]],"category":"Trees","triangles":266,"source":{}
        }))
        .unwrap();
        let models = BTreeMap::from([("test.willow", (11, &entry))]);
        let mut document = json!({});
        let mut profile = json!({"static_shapes":{"objects":vec![json!({});existing]}});
        let layer: Layer = serde_json::from_value(layer).map_err(|e| e.to_string())?;
        let report = layer.append(zone, &models, &mut document, &mut profile)?;
        Ok((document, profile, report))
    }

    #[test]
    fn export_resolves_placements_to_shared_mesh_and_preserves_collision_and_origin() {
        let (document, profile, report) = append(layer(), &zone(), 1).unwrap();
        assert_eq!(
            document["extras"]["theia_dressing"],
            json!({"schema":1,"daylight":true,"instances":[[11,120.,17.,-3.,88.,1.25]]})
        );
        let bodies = profile["static_shapes"]["objects"].as_array().unwrap();
        assert_eq!(bodies.len(), 3);
        assert_eq!(bodies[1]["kind"], "capsule");
        assert_eq!(bodies[1]["center"], json!([120., 19., -3.]));
        assert_eq!(bodies[2]["queries"], 1);
        assert!(profile.get("trunks").is_none());
        assert_eq!(report["visual_triangles"], 266);
    }

    #[test]
    fn lights_are_bounded_visual_extras_and_do_not_affect_collision() {
        let mut data = layer();
        let lamp = [10., 11., -3., 36_000., 6.];
        data["lights"] = json!([lamp]);
        let (document, profile, report) = append(data.clone(), &zone(), 0).unwrap();
        assert_eq!(
            document["extras"]["theia_dressing"]["lights"],
            data["lights"]
        );
        assert_eq!(report["lights"], 1);
        assert_eq!(profile, append(layer(), &zone(), 0).unwrap().1);
        for (index, value) in [(0, -390.), (3, 0.), (4, 33.)] {
            let mut bad = data.clone();
            bad["lights"][0][index] = json!(value);
            assert!(append(bad, &zone(), 0).is_err());
        }
        data["lights"] = json!(vec![lamp; MAX_LIGHTS + 1]);
        assert!(append(data, &zone(), 0).is_err());
    }

    #[test]
    fn exports_compact_trunks_separately_and_checks_their_full_extents() {
        let mut data = layer();
        data["trunks"] = json!([[120., 16.5, -3., 0.45, 6.]]);
        let (_, profile, report) = append(data.clone(), &zone(), MAX_OBJECTS - 2).unwrap();
        assert_eq!(report["trunks"], 1);
        assert_eq!(profile["trunks"], data["trunks"]);
        for (field, invalid) in [(0, 256.), (1, 4093.), (2, -256.), (3, 4.1), (4, -1.)] {
            let mut bad = data.clone();
            bad["trunks"][0][field] = json!(invalid);
            assert!(append(bad, &zone(), 0).is_err());
        }
    }

    #[test]
    fn rejects_other_maps_unresolved_or_outlying_models_and_excess_bodies() {
        assert!(append(layer(), &Zone::default(), 0).is_err());
        let mut wrong_origin = zone();
        wrong_origin.origin[0] += 128.;
        assert!(append(layer(), &wrong_origin, 0).is_err());
        assert!(append(layer(), &zone(), MAX_OBJECTS - 1).is_err());
        for i in 0..7 {
            let mut invalid = layer();
            match i {
                0 => invalid["terrain_identity"][0] = json!(3),
                1 => invalid["assets"][0] = json!("test.unknown"),
                2 => invalid["instances"][0][0] = json!(1),
                3 => invalid["instances"][0][1] = json!(255),
                4 => invalid["instances"][0][5] = json!(0),
                5 => invalid["objects"][0]["center"][0] = json!(-450),
                _ => invalid["objects"][0]["kind"] = json!("mesh"),
            }
            assert!(append(invalid, &zone(), 0).is_err());
        }
    }

    #[test]
    fn verifies_regional_payload_bytes_and_binding_path_before_decoding() {
        let root = std::env::temp_dir().join(format!("theia-regional-{}", uuid::Uuid::new_v4()));
        std::fs::create_dir(&root).unwrap();
        let data = serde_json::to_vec(&layer()).unwrap();
        let digest: String = theia_network::terrain::sha256(&data)
            .iter()
            .map(|b| format!("{b:02x}"))
            .collect();
        let binding = || Binding {
            file: format!("{digest}.layer.json"),
            sha256: digest.clone(),
            bytes: data.len(),
        };
        let path = root.join(binding().file);
        std::fs::write(&path, &data).unwrap();
        let canonical = root.canonicalize().unwrap();
        assert!(binding().load(&canonical, 0).is_ok());
        assert!(
            binding()
                .load(&canonical, scenery_library::MAX_LIBRARY_BYTES)
                .is_err()
        );
        let mut escape = binding();
        escape.file = format!("../{}", escape.file);
        assert!(escape.load(&canonical, 0).is_err());
        std::fs::write(&path, vec![b' '; data.len()]).unwrap();
        assert!(binding().load(&canonical, 0).is_err());
        std::fs::remove_dir_all(root).unwrap();
    }
}
