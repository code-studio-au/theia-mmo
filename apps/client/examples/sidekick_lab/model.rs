use bevy::prelude::Resource;
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;

#[derive(Deserialize, Resource)]
pub struct Catalogue {
    pub schema: u32,
    pub fingerprint: String,
    pub packs: Vec<Pack>,
    pub parts: BTreeMap<String, Part>,
    pub presets: Vec<Preset>,
    pub slots: BTreeMap<u8, String>,
    pub properties: Vec<Property>,
    pub base_palette: Vec<u8>,
}
#[derive(Deserialize)]
pub struct Pack {
    pub name: String,
    pub presets: Vec<String>,
}
#[derive(Deserialize)]
pub struct Part {
    pub name: String,
    pub slot: u8,
    pub glb: String,
    pub packs: Vec<usize>,
    pub colour_ids: Vec<u32>,
}
#[derive(Deserialize)]
pub struct Preset {
    pub id: String,
    pub name: String,
    pub pack: usize,
    pub species: String,
    pub parts: BTreeMap<u8, String>,
    pub colours: BTreeMap<u32, [u8; 3]>,
    pub body: [f32; 3],
}
#[derive(Deserialize)]
pub struct Property {
    pub id: u32,
    pub name: String,
    pub u: usize,
    pub v: usize,
}
#[derive(Clone, Debug, Deserialize, Serialize, PartialEq)]
#[serde(deny_unknown_fields)]
pub struct Look {
    pub schema: u32,
    pub catalogue: String,
    pub preset: String,
    pub parts: BTreeMap<u8, String>,
    pub colours: BTreeMap<u32, [u8; 3]>,
    pub body: [f32; 3],
    pub face: [f32; 3],
}
impl Catalogue {
    pub fn default_preset(&self, pack: usize) -> usize {
        self.presets
            .iter()
            .enumerate()
            .filter(|(_, p)| p.pack == pack)
            .min_by_key(|(_, p)| (p.name.contains("Species_"), &p.name))
            .map(|(i, _)| i)
            .expect("Pack must contain a usable preset")
    }

    pub fn look(&self, preset: usize) -> Look {
        let p = &self.presets[preset];
        Look {
            schema: 1,
            catalogue: self.fingerprint.clone(),
            preset: p.id.clone(),
            parts: p.parts.clone(),
            colours: p.colours.clone(),
            body: p.body,
            face: [0.; 3],
        }
    }
    pub fn validate(&self, look: &Look) -> Result<(), String> {
        if self.schema != 1 || look.schema != 1 || look.catalogue != self.fingerprint {
            return Err("This look belongs to a different catalogue version".into());
        }
        if !self.presets.iter().any(|p| p.id == look.preset) {
            return Err("Unknown source preset".into());
        }
        if look.parts.is_empty() {
            return Err("Choose at least one part".into());
        }
        for (slot, id) in &look.parts {
            if !self.parts.get(id).is_some_and(|p| p.slot == *slot) {
                return Err(format!("Unknown or mismatched part in slot {slot}"));
            }
        }
        if look
            .colours
            .keys()
            .any(|id| !self.properties.iter().any(|p| p.id == *id))
        {
            return Err("Unknown colour property".into());
        }
        if look
            .body
            .iter()
            .chain(look.face.iter())
            .any(|n| !n.is_finite())
            || !(0.0..=1.0).contains(&look.body[0])
            || !(0.0..=1.0).contains(&look.body[1])
            || !(-1.0..=1.0).contains(&look.body[2])
            || look.face.iter().any(|v| !(0.0..=1.0).contains(v))
        {
            return Err("Morph weights are outside their supported ranges".into());
        }
        Ok(())
    }
    pub fn palette(&self, look: &Look) -> Vec<u8> {
        let mut pixels = self.base_palette.clone();
        for p in &self.properties {
            if let Some(rgb) = look.colours.get(&p.id) {
                for y in p.v * 2..p.v * 2 + 2 {
                    for x in p.u * 2..p.u * 2 + 2 {
                        let i = ((31 - y) * 32 + x) * 4;
                        pixels[i..i + 4].copy_from_slice(&[rgb[0], rgb[1], rgb[2], 255]);
                    }
                }
            }
        }
        pixels
    }
    pub fn colour(&self, look: &Look, property: usize) -> [u8; 3] {
        let p = &self.properties[property];
        look.colours.get(&p.id).copied().unwrap_or_else(|| {
            let i = ((31 - p.v * 2) * 32 + p.u * 2) * 4;
            self.base_palette[i..i + 3].try_into().unwrap()
        })
    }
}

pub fn morph_weight(name: &str, look: &Look) -> f32 {
    let name = name.rsplit('.').next().unwrap_or(name);
    match name {
        "masculineFeminine" => look.body[0],
        "defaultBuff" => look.body[1],
        "defaultSkinny" => (-look.body[2]).max(0.),
        "defaultHeavy" => look.body[2].max(0.),
        "smileLeft" | "smileRight" => look.face[0],
        "eyeBlinkUpperLeft" | "eyeBlinkUpperRight" | "eyeBlinkLowerLeft" | "eyeBlinkLowerRight" => {
            look.face[1]
        }
        "jawOpen" => look.face[2],
        _ => 0.,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn fixture() -> Catalogue {
        serde_json::from_value(serde_json::json!({
            "schema":1,"fingerprint":"owned-version","packs":[],"slots":{"1":"Head"},
            "parts":{"head":{"name":"Head","slot":1,"glb":"parts/head.glb","packs":[],"colour_ids":[1]}},
            "presets":[{"id":"starter","name":"Starter","pack":0,"species":"Human","parts":{"1":"head"},"colours":{"1":[12,34,56]},"body":[0,0,0]}],
            "properties":[{"id":1,"name":"Skin","u":0,"v":0}],"base_palette":vec![0u8;4096]
        })).unwrap()
    }
    #[test]
    fn rejects_foreign_versions_mismatched_slots_and_nonfinite_weights() {
        let cat = fixture();
        let original = cat.look(0);
        assert!(cat.validate(&original).is_ok());
        let mut look = original.clone();
        look.catalogue = "other".into();
        assert!(cat.validate(&look).is_err());
        look = original.clone();
        look.parts.insert(2, "head".into());
        assert!(cat.validate(&look).is_err());
        look = original;
        look.body[0] = f32::NAN;
        assert!(cat.validate(&look).is_err());
    }
    #[test]
    fn palette_uses_source_bottom_left_cells_without_bleeding() {
        let cat = fixture();
        let palette = cat.palette(&cat.look(0));
        for y in [30, 31] {
            for x in [0, 1] {
                assert_eq!(
                    &palette[(y * 32 + x) * 4..(y * 32 + x) * 4 + 4],
                    &[12, 34, 56, 255]
                );
            }
        }
        assert_eq!(palette.iter().filter(|v| **v != 0).count(), 16);
        assert_eq!(&palette[..4], &[0, 0, 0, 0]);
    }
    #[test]
    fn signed_size_drives_exclusive_shapes_and_saved_look_roundtrips() {
        let cat = fixture();
        let mut look = cat.look(0);
        look.body = [0.25, 0.75, -0.6];
        look.face = [1., 0.5, 0.2];
        assert_eq!(morph_weight("body.defaultSkinny", &look), 0.6);
        assert_eq!(morph_weight("defaultHeavy", &look), 0.);
        assert_eq!(morph_weight("head.smileRight", &look), 1.);
        assert_eq!(
            look,
            serde_json::from_slice::<Look>(&serde_json::to_vec(&look).unwrap()).unwrap()
        );
    }
}
