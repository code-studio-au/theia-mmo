use bevy::prelude::Resource;
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};

pub const HAIR_SLOT: u8 = 2;
pub(crate) const HEAD_SLOT: u8 = 1;
const LEFT_BROW_SLOT: u8 = 3;
const RIGHT_BROW_SLOT: u8 = 4;
pub(crate) const LEFT_EAR_SLOT: u8 = 7;
pub(crate) const RIGHT_EAR_SLOT: u8 = 8;
pub(crate) const HEAD_ATTACHMENT_SLOT: u8 = 22;
const BACK_ATTACHMENT_SLOT: u8 = 24;

#[derive(Deserialize, Resource)]
pub struct Catalogue {
    pub schema: u32,
    pub fingerprint: String,
    pub previous_fingerprint: Option<String>,
    #[serde(default)]
    pub sidekick_only: bool,
    #[serde(default)]
    pub retired_accessories: BTreeSet<String>,
    pub combat_preset: Option<String>,
    pub editor_preset: Option<String>,
    pub packs: Vec<Pack>,
    pub parts: BTreeMap<String, Part>,
    pub presets: Vec<Preset>,
    pub slots: BTreeMap<u8, String>,
    pub properties: Vec<Property>,
    pub base_palette: Vec<u8>,
    pub polygon_palette: Option<PolygonPaletteSize>,
    #[serde(default)]
    pub races: Vec<Race>,
}
#[derive(Deserialize)]
pub struct Race {
    pub id: String,
    pub name: String,
    pub preset: String,
    pub idle: String,
    pub height: f32,
    pub faction: Faction,
}
#[derive(Clone, Copy, Debug, Deserialize, Eq, Ord, PartialEq, PartialOrd)]
#[serde(rename_all = "lowercase")]
pub enum Faction {
    Covenant,
    Dominion,
}

impl Faction {
    pub const ALL: [Self; 2] = [Self::Covenant, Self::Dominion];

    pub fn label(self) -> &'static str {
        match self {
            Self::Covenant => "Covenant",
            Self::Dominion => "Dominion",
        }
    }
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
    pub covers_slots: Option<Vec<u8>>,
    #[serde(default)]
    pub mesh_with_part: BTreeMap<String, String>,
    #[serde(default)]
    pub hidden_in_wardrobe: bool,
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
    pub muscle_midpoint: Option<f32>,
    pub muscle_maximum: Option<f32>,
}
#[derive(Deserialize)]
pub struct Property {
    pub id: u32,
    pub name: String,
    pub u: usize,
    pub v: usize,
    pub polygon: Option<PolygonColour>,
}
#[derive(Deserialize)]
pub struct PolygonPaletteSize {
    pub width: u32,
    pub height: u32,
}
#[derive(Deserialize)]
pub struct PolygonColour {
    pub channel: usize,
    pub default: [u8; 3],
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
impl Look {
    pub fn uses_polygon_parts(&self) -> bool {
        self.parts.values().any(|id| id.starts_with("POLYGON/"))
    }
}

impl Catalogue {
    pub fn part_mesh<'a>(&'a self, look: &Look, id: &str) -> &'a str {
        let part = &self.parts[id];
        for (companion, mesh) in &part.mesh_with_part {
            if let Some(selected) = self.parts.get(companion)
                && look.parts.get(&selected.slot) == Some(companion)
                && self.slot_is_visible(look, selected.slot)
            {
                return mesh;
            }
        }
        &part.glb
    }

    pub fn editor_preset_index(&self) -> usize {
        self.editor_preset
            .as_ref()
            .and_then(|id| self.presets.iter().position(|preset| &preset.id == id))
            .unwrap_or_else(|| self.default_preset(0))
    }

    pub fn combat_preset_index(&self) -> Option<usize> {
        let id = self
            .combat_preset
            .as_deref()
            .unwrap_or(super::combat::PRESET);
        self.presets.iter().position(|preset| preset.id == id)
    }

    pub fn hair_is_covered(&self, look: &Look) -> bool {
        if self.has_explicit_cover(look, HAIR_SLOT) {
            return true;
        }
        let (Some(hair), Some(attachment)) = (
            look.parts.get(&HAIR_SLOT),
            look.parts.get(&HEAD_ATTACHMENT_SLOT),
        ) else {
            return false;
        };
        if self
            .parts
            .get(attachment)
            .is_some_and(|part| part.covers_slots.is_some())
        {
            return false;
        }
        // Head attachments include open accessories. Keep source-authored pairs
        // and require a fit check before displaying hair in other combinations.
        !self.presets.iter().any(|preset| {
            preset.parts.get(&HAIR_SLOT) == Some(hair)
                && preset.parts.get(&HEAD_ATTACHMENT_SLOT) == Some(attachment)
        })
    }

    fn has_explicit_cover(&self, look: &Look, slot: u8) -> bool {
        look.parts
            .iter()
            .filter(|(selected_slot, _)| **selected_slot != slot)
            .filter_map(|(_, id)| self.parts.get(id)?.covers_slots.as_ref())
            .any(|covered| covered.contains(&slot))
    }

    pub fn slot_is_visible(&self, look: &Look, slot: u8) -> bool {
        if slot == HAIR_SLOT {
            !self.hair_is_covered(look)
        } else {
            !self.has_explicit_cover(look, slot)
        }
    }

    pub fn default_preset(&self, pack: usize) -> usize {
        if let Some(index) = self.presets.iter().position(|preset| {
            preset.pack == pack && self.editor_preset.as_ref() == Some(&preset.id)
        }) {
            return index;
        }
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
    pub fn migrate(&self, look: &mut Look) -> Result<(), String> {
        if look.catalogue == self.fingerprint
            || self.previous_fingerprint.as_deref() == Some(look.catalogue.as_str())
        {
            let imported = |id: &str| {
                self.sidekick_only
                    && id.starts_with("POLYGON/")
                    && !self.parts.get(id).is_some_and(|part| {
                        self.polygon_palette.is_some()
                            && part.slot == BACK_ATTACHMENT_SLOT
                            && part.name.starts_with("Cape ")
                    })
            };
            let replaced_body_slots: Vec<_> = look
                .parts
                .iter()
                .filter_map(|(&slot, id)| (matches!(slot, 10..=21) && imported(id)).then_some(slot))
                .collect();
            let retired = |slot| {
                look.parts
                    .get(&slot)
                    .is_some_and(|id| imported(id) || self.retired_accessories.contains(id))
            };
            // Imported brow and ear meshes occupied the left slot and displayed both sides.
            let replace_brows = retired(LEFT_BROW_SLOT);
            let replace_ears = retired(LEFT_EAR_SLOT);
            let restore = [
                (HEAD_SLOT, retired(HEAD_SLOT)),
                (LEFT_BROW_SLOT, replace_brows),
                (RIGHT_BROW_SLOT, replace_brows || retired(RIGHT_BROW_SLOT)),
                (LEFT_EAR_SLOT, replace_ears),
                (RIGHT_EAR_SLOT, replace_ears || retired(RIGHT_EAR_SLOT)),
            ];
            look.parts
                .retain(|_, id| !imported(id) && !self.retired_accessories.contains(id));
            if self.sidekick_only && !look.uses_polygon_parts() {
                look.colours.retain(|id, _| !matches!(id, 1001..=1009));
            }
            if let Some(preset) = self.presets.iter().find(|preset| preset.id == look.preset) {
                for slot in restore
                    .into_iter()
                    .filter_map(|(slot, replace)| replace.then_some(slot))
                    .chain(replaced_body_slots)
                {
                    if let Some(default) = preset.parts.get(&slot) {
                        look.parts.entry(slot).or_insert_with(|| default.clone());
                    }
                }
            }
            look.catalogue.clone_from(&self.fingerprint);
        }
        self.validate(look)
    }

    pub fn validate(&self, look: &Look) -> Result<(), String> {
        if self.schema != 1 || look.schema != 1 || look.catalogue != self.fingerprint {
            return Err("This look belongs to a different catalogue version".into());
        }
        let preset = self
            .presets
            .iter()
            .find(|p| p.id == look.preset)
            .ok_or("Unknown source preset")?;
        if preset
            .muscle_midpoint
            .is_some_and(|value| !(0. ..=1.).contains(&value))
        {
            return Err("Muscle midpoint is outside its supported range".into());
        }
        if preset.muscle_maximum.is_some_and(|maximum| {
            !maximum.is_finite() || maximum < preset.muscle_midpoint.unwrap_or(0.5)
        }) {
            return Err("Muscle maximum must be finite and at least the midpoint".into());
        }
        if look.parts.is_empty() {
            return Err("Choose at least one part".into());
        }
        for (slot, id) in &look.parts {
            if !self.parts.get(id).is_some_and(|p| {
                p.slot == *slot && (self.races.is_empty() || p.packs.contains(&preset.pack))
            }) {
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
            if p.polygon.is_none()
                && let Some(rgb) = look.colours.get(&p.id)
            {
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

    pub fn muscle_weight(&self, look: &Look) -> f32 {
        let slider = look.body[1];
        let Some(preset) = self.presets.iter().find(|preset| preset.id == look.preset) else {
            return slider;
        };
        let midpoint = preset.muscle_midpoint.unwrap_or(0.5);
        let maximum = preset.muscle_maximum.unwrap_or(1.);
        if slider <= 0.5 {
            slider * 2. * midpoint
        } else {
            midpoint + (slider - 0.5) * 2. * (maximum - midpoint)
        }
    }
    pub fn colour(&self, look: &Look, property: usize) -> [u8; 3] {
        let p = &self.properties[property];
        look.colours.get(&p.id).copied().unwrap_or_else(|| {
            if let Some(polygon) = &p.polygon {
                return polygon.default;
            }
            let i = ((31 - p.v * 2) * 32 + p.u * 2) * 4;
            self.base_palette[i..i + 3].try_into().unwrap()
        })
    }

    pub fn polygon_colours(&self, look: &Look) -> [Option<[u8; 3]>; 12] {
        let mut colours = [None; 12];
        for p in &self.properties {
            if let Some(polygon) = &p.polygon {
                colours[polygon.channel] = look.colours.get(&p.id).copied();
            }
        }
        colours[10] = colours[9].map(|rgb| rgb.map(|c| ((u16::from(c) * 9 + 5) / 10) as u8));
        colours[11] = colours[9].map(|rgb| rgb.map(|c| ((u16::from(c) * 8 + 5) / 10) as u8));
        colours
    }
}

pub fn morph_weight(name: &str, look: &Look, muscle: f32) -> f32 {
    let name = name.rsplit('.').next().unwrap_or(name);
    match name {
        "masculineFeminine" => look.body[0],
        "defaultBuff" | "orcElbowMuscle" => muscle,
        "orcLegMuscle" | "orcElbowVolume" | "orcWristFit" => ((look.body[1] - 0.5) * 2.).max(0.),
        "halflingSkinnyArmVolume" => (-look.body[2]).max(0.) * (1. - look.body[1]),
        "defaultSkinny" => (-look.body[2]).max(0.),
        "defaultHeavy" => look.body[2].max(0.),
        "heavyMuscleShoulder" => muscle * look.body[2].max(0.),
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
    fn animated_preview_uses_the_catalogue_preset_when_present() {
        let mut cat = fixture();
        assert_eq!(cat.combat_preset_index(), None);
        cat.combat_preset = Some("starter".into());
        assert_eq!(cat.combat_preset_index(), Some(0));
        cat.combat_preset = None;
        cat.presets[0].id = super::super::combat::PRESET.into();
        assert_eq!(cat.combat_preset_index(), Some(0));
    }
    #[test]
    fn upper_arm_uses_its_fitted_mesh_only_for_the_visible_shoulder() {
        let mut cat = fixture();
        for (id, value) in [
            (
                "arm",
                serde_json::json!({"name":"Upper arm","slot":11,"glb":"arm.glb",
                    "packs":[],"colour_ids":[],"mesh_with_part":{"shoulder":"sleeve.glb"}}),
            ),
            (
                "shoulder",
                serde_json::json!({"name":"Shoulder","slot":29,"glb":"shoulder.glb",
                    "packs":[],"colour_ids":[]}),
            ),
        ] {
            cat.parts
                .insert(id.into(), serde_json::from_value(value).unwrap());
        }
        let mut look = cat.look(0);
        look.parts.insert(11, "arm".into());
        assert_eq!(cat.part_mesh(&look, "arm"), "arm.glb");
        look.parts.insert(29, "shoulder".into());
        assert_eq!(cat.part_mesh(&look, "arm"), "sleeve.glb");
        cat.parts.get_mut("head").unwrap().covers_slots = Some(vec![29]);
        assert_eq!(cat.part_mesh(&look, "arm"), "arm.glb");
        look.parts.remove(&29);
        assert_eq!(cat.part_mesh(&look, "arm"), "arm.glb");
    }
    #[test]
    fn previous_catalogue_load_removes_only_retired_accessories() {
        let mut cat = fixture();
        let mut look = cat.look(0);
        look.parts.insert(24, "retired".into());
        cat.retired_accessories.insert("retired".into());
        cat.previous_fingerprint = Some(cat.fingerprint.clone());
        cat.fingerprint = "curated".into();
        cat.migrate(&mut look).unwrap();
        assert_eq!(look, cat.look(0));

        look.parts.insert(24, "retired".into());
        cat.migrate(&mut look).unwrap();
        assert_eq!(look, cat.look(0));

        look.catalogue = "unrelated".into();
        assert!(cat.migrate(&mut look).is_err());
    }
    #[test]
    fn sidekick_only_looks_restore_body_parts_and_drop_imported_accessories_and_dyes() {
        let mut cat = fixture();
        cat.sidekick_only = true;
        cat.parts.insert(
            "torso".into(),
            serde_json::from_value(serde_json::json!({
                "name":"Torso","slot":10,"glb":"torso.glb","packs":[],"colour_ids":[1]
            }))
            .unwrap(),
        );
        cat.presets[0].parts.insert(10, "torso".into());
        let mut look = cat.look(0);
        cat.previous_fingerprint = Some(cat.fingerprint.clone());
        cat.fingerprint = "sidekick-only".into();
        look.parts.insert(10, "POLYGON/human/torso".into());
        look.parts.insert(24, "POLYGON/human/cape".into());
        look.colours.insert(1009, [1, 2, 3]);
        look.body[1] = 0.6;
        cat.migrate(&mut look).unwrap();
        assert_eq!(look.parts, cat.presets[0].parts);
        assert_eq!(look.colours, cat.presets[0].colours);
        assert_eq!(look.body[1], 0.6);
        assert_eq!(look.catalogue, cat.fingerprint);
    }
    #[test]
    fn retired_head_uses_the_source_presets_default_head() {
        let mut cat = fixture();
        let mut look = cat.look(0);
        let retired = "POLYGON/human/Chr_Head_Female_00".to_owned();
        cat.retired_accessories.insert(retired.clone());
        look.parts.insert(HEAD_SLOT, retired);
        look.body[1] = 0.5;
        cat.migrate(&mut look).unwrap();
        assert_eq!(look.parts, cat.presets[0].parts);
        assert_eq!(look.body[1], 0.5);
    }
    #[test]
    fn retired_paired_features_restore_missing_native_parts() {
        for (left_slot, right_slot) in [
            (LEFT_BROW_SLOT, RIGHT_BROW_SLOT),
            (LEFT_EAR_SLOT, RIGHT_EAR_SLOT),
        ] {
            let mut cat = fixture();
            for (slot, id) in [
                (left_slot, "left"),
                (right_slot, "right"),
                (right_slot, "custom"),
            ] {
                cat.parts.insert(
                    id.into(),
                    Part {
                        name: id.into(),
                        slot,
                        glb: format!("parts/{id}.glb"),
                        packs: vec![0],
                        colour_ids: vec![],
                        covers_slots: None,
                        mesh_with_part: BTreeMap::new(),
                        hidden_in_wardrobe: false,
                    },
                );
            }
            cat.presets[0].parts.insert(left_slot, "left".into());
            cat.presets[0].parts.insert(right_slot, "right".into());
            cat.retired_accessories.insert("combined".into());
            for (right, expected) in [(None, "right"), (Some("custom"), "custom")] {
                let mut look = cat.look(0);
                look.parts.insert(left_slot, "combined".into());
                look.parts.remove(&right_slot);
                if let Some(right) = right {
                    look.parts.insert(right_slot, right.into());
                }
                cat.migrate(&mut look).unwrap();
                assert_eq!(look.parts[&left_slot], "left");
                assert_eq!(look.parts[&right_slot], expected);
            }
        }
    }
    #[test]
    fn race_wardrobe_rejects_a_compatible_slot_from_another_race() {
        let mut cat = fixture();
        cat.races.push(Race {
            id: "human".into(),
            name: "Human".into(),
            preset: "starter".into(),
            idle: "human/idle.glb".into(),
            height: 1.74,
            faction: Faction::Covenant,
        });
        cat.parts.get_mut("head").unwrap().packs = vec![1];
        let look = cat.look(0);
        assert!(cat.validate(&look).is_err());
        cat.parts.get_mut("head").unwrap().packs = vec![0];
        assert!(cat.validate(&look).is_ok());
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
    fn polygon_skin_dye_updates_three_shades_without_touching_the_sidekick_palette() {
        let mut cat = fixture();
        cat.properties.push(Property {
            id: 1009,
            name: "POLYGON skin".into(),
            u: 0,
            v: 0,
            polygon: Some(PolygonColour {
                channel: 9,
                default: [255, 204, 174],
            }),
        });
        let mut look = cat.look(0);
        let native = cat.palette(&look);
        assert_eq!(cat.colour(&look, 1), [255, 204, 174]);
        look.colours.insert(1009, [101, 102, 103]);
        assert_eq!(
            cat.polygon_colours(&look)[9..],
            [
                Some([101, 102, 103]),
                Some([91, 92, 93]),
                Some([81, 82, 82]),
            ]
        );
        assert_eq!(cat.palette(&look), native);
    }
    #[test]
    fn unverified_hair_is_covered_without_changing_the_saved_choice() {
        let mut cat = fixture();
        cat.presets[0].parts.insert(HAIR_SLOT, "short".into());
        cat.presets[0]
            .parts
            .insert(HEAD_ATTACHMENT_SLOT, "cap".into());
        let mut look = cat.look(0);
        assert!(!cat.hair_is_covered(&look));
        look.parts.insert(HAIR_SLOT, "long".into());
        assert!(cat.hair_is_covered(&look));
        assert_eq!(look.parts[&HAIR_SLOT], "long");
        look.parts.remove(&HEAD_ATTACHMENT_SLOT);
        assert!(!cat.hair_is_covered(&look));
        assert_eq!(look.parts[&HAIR_SLOT], "long");
    }
    #[test]
    fn converted_parts_cover_only_their_declared_slots() {
        let mut cat = fixture();
        let head = cat.parts.get_mut("head").unwrap();
        head.covers_slots = Some(vec![5, 6]);
        let mut look = cat.look(0);
        look.parts.insert(2, "hair".into());
        look.parts.insert(5, "eye".into());
        assert!(!cat.slot_is_visible(&look, 5));
        assert!(cat.slot_is_visible(&look, 2));
        assert_eq!(look.parts[&5], "eye");
        look.parts.remove(&1);
        assert!(cat.slot_is_visible(&look, 5));
    }
    #[test]
    fn signed_size_drives_exclusive_shapes_and_saved_look_roundtrips() {
        let cat = fixture();
        let mut look = cat.look(0);
        look.body = [0.25, 0.75, -0.6];
        look.face = [1., 0.5, 0.2];
        let muscle = cat.muscle_weight(&look);
        assert_eq!(morph_weight("body.defaultSkinny", &look, muscle), 0.6);
        assert_eq!(morph_weight("defaultHeavy", &look, muscle), 0.);
        assert_eq!(morph_weight("heavyMuscleShoulder", &look, muscle), 0.);
        look.body[2] = 0.5;
        assert_eq!(morph_weight("heavyMuscleShoulder", &look, muscle), 0.375);
        assert_eq!(morph_weight("head.smileRight", &look, muscle), 1.);
        assert_eq!(
            look,
            serde_json::from_slice::<Look>(&serde_json::to_vec(&look).unwrap()).unwrap()
        );
    }

    #[test]
    fn muscle_midpoint_preserves_endpoints_and_signed_size() {
        let mut cat = fixture();
        cat.presets[0].muscle_midpoint = Some(0.8);
        let mut look = cat.look(0);
        for (slider, expected) in [(0., 0.), (0.25, 0.4), (0.5, 0.8), (0.75, 0.9), (1., 1.)] {
            look.body[1] = slider;
            let muscle = cat.muscle_weight(&look);
            assert!((morph_weight("defaultBuff", &look, muscle) - expected).abs() < 1e-6);
            assert_eq!(morph_weight("defaultSkinny", &look, muscle), 0.);
            assert_eq!(morph_weight("defaultHeavy", &look, muscle), 0.);
        }
        look.body[2] = -1.;
        assert_eq!(morph_weight("defaultSkinny", &look, 1.), 1.);
        look.body[2] = 1.;
        assert_eq!(morph_weight("defaultHeavy", &look, 1.), 1.);

        cat.presets[0].muscle_maximum = Some(1.6);
        for (slider, expected) in [(0.4, 0.64), (0.5, 0.8), (0.6, 0.96), (0.75, 1.2), (1., 1.6)] {
            look.body[1] = slider;
            let muscle = cat.muscle_weight(&look);
            assert!((morph_weight("defaultBuff", &look, muscle) - expected).abs() < 1e-6);
        }
        assert!(cat.validate(&look).is_ok());
        cat.presets[0].muscle_maximum = Some(0.7);
        assert!(cat.validate(&look).is_err());
    }

    #[test]
    fn orc_leg_muscle_engages_above_the_default() {
        let mut look = fixture().look(0);
        for (slider, expected) in [(0., 0.), (0.5, 0.), (0.75, 0.5), (1., 1.)] {
            look.body[1] = slider;
            assert_eq!(morph_weight("orcLegMuscle", &look, slider), expected);
            assert_eq!(morph_weight("orcElbowVolume", &look, slider), expected);
            assert_eq!(morph_weight("orcWristFit", &look, slider), expected);
        }
    }

    #[test]
    fn halfling_arm_volume_fades_away_from_skinny_without_muscle() {
        let mut look = fixture().look(0);
        for (muscle, size, expected) in [
            (0., -1., 1.),
            (0.5, -1., 0.5),
            (0., -0.5, 0.5),
            (1., -1., 0.),
            (0., 0., 0.),
            (0., 1., 0.),
        ] {
            look.body = [0., muscle, size];
            assert_eq!(
                morph_weight("halflingSkinnyArmVolume", &look, muscle),
                expected
            );
        }
    }
}
