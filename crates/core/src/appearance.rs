//! Versioned, bounded cosmetic catalogue. Mesh names are trusted content, never client paths.
use serde::{Deserialize, Serialize};
use std::sync::OnceLock;

pub mod sidekick;

pub const FIELD_COUNT: usize = 29;
pub const DYE_COUNT: usize = 7;
pub const BYTE_COUNT: usize = FIELD_COUNT + DYE_COUNT * 4;
pub type Dyes = [Option<[u8; 3]>; DYE_COUNT];
pub const DYE_LABELS: [&str; DYE_COUNT] = [
    "Cloth",
    "Cloth trim",
    "Leather",
    "Leather trim",
    "Metal",
    "Metal trim",
    "Dark metal",
];
/// Representative source colours for starting the picker; None preserves the exact texture.
pub const DYE_DEFAULTS: [[u8; 3]; DYE_COUNT] = [
    [73, 102, 126],
    [209, 164, 76],
    [72, 53, 42],
    [95, 84, 71],
    [139, 144, 149],
    [88, 96, 101],
    [45, 50, 55],
];
pub const CHOICE_COUNTS: [u8; FIELD_COUNT] = [
    2, 36, 39, 19, 12, 4, 2, 11, 30, 30, 22, 22, 20, 20, 19, 19, 21, 21, 29, 14, 4, 16, 22, 22, 7,
    7, 13, 12, 12,
];
pub const LABELS: [&str; FIELD_COUNT] = [
    "Body",
    "Face / enclosed head",
    "Hair style",
    "Facial hair",
    "Skin tone",
    "Hair colour",
    "Starter outfit",
    "Eyebrows",
    "Torso",
    "Hips",
    "Left upper arm",
    "Right upper arm",
    "Left forearm",
    "Right forearm",
    "Left hand",
    "Right hand",
    "Left leg",
    "Right leg",
    "Head covering",
    "Helmet attachment",
    "Ears",
    "Back attachment",
    "Left shoulder",
    "Right shoulder",
    "Left elbow",
    "Right elbow",
    "Hip attachment",
    "Left knee",
    "Right knee",
];
const LEGACY_COUNTS: [u8; 7] = [2, 4, 5, 4, 4, 4, 2];

#[derive(Deserialize)]
pub struct Field {
    pub key: String,
    pub label: String,
    pub category: String,
    pub parts: [Vec<Option<String>>; 2],
    pub zero_label: String,
}
#[derive(Deserialize)]
struct Catalogue {
    fields: Vec<Field>,
    skin_colours: Vec<[u8; 3]>,
}
fn catalogue_data() -> &'static Catalogue {
    static CATALOGUE: OnceLock<Catalogue> = OnceLock::new();
    CATALOGUE.get_or_init(|| {
        serde_json::from_str(include_str!(
            "../../../content/characters/modular-catalogue.json"
        ))
        .expect("Embedded character catalogue")
    })
}
pub fn catalogue() -> &'static [Field] {
    &catalogue_data().fields
}
pub fn skin_colours() -> &'static [[u8; 3]] {
    &catalogue_data().skin_colours
}
pub fn choice_count(body: u8, field: usize) -> u8 {
    catalogue()
        .get(field)
        .and_then(|f| f.parts.get(usize::from(body)))
        .map_or(0, |p| p.len() as u8)
}
pub fn option_label(body: u8, field: usize, value: u8) -> String {
    if field == 0 {
        return ["Male", "Female"]
            .get(usize::from(value))
            .unwrap_or(&"Unknown")
            .to_string();
    }
    if field == 1 {
        return if value < 23 {
            format!("Face {}", value + 1)
        } else {
            format!("Enclosed {}", value - 22)
        };
    }
    if field == 4 {
        return format!("Skin tone {}", value + 1);
    }
    if field == 5 {
        return ["Brown", "Black", "Blond", "Auburn"]
            .get(usize::from(value))
            .unwrap_or(&"Unavailable")
            .to_string();
    }
    if field == 6 {
        return format!("Outfit {}", value + 1);
    }
    let Some(f) = catalogue().get(field) else {
        return String::new();
    };
    if value == 0 {
        return f.zero_label.clone();
    }
    if field == 18 {
        return match value {
            1..=11 => format!("Hat {value}"),
            12..=15 => format!("Face cover {}", value - 11),
            _ => format!("Hood {}", value - 15),
        };
    }
    if (8..18).contains(&field) {
        return format!("Style {:02}", value - 1);
    }
    if value >= choice_count(body, field) {
        return "Unavailable".into();
    }
    format!("Style {value}")
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, Serialize, Deserialize)]
#[serde(try_from = "Raw", into = "Raw")]
pub struct Appearance([u8; FIELD_COUNT], Dyes, Option<sidekick::Look>);
impl Default for Appearance {
    fn default() -> Self {
        let mut values = [0; FIELD_COUNT];
        values[2] = 1;
        values[7] = 1;
        Self(values, [None; DYE_COUNT], None)
    }
}
#[derive(Serialize, Deserialize)]
#[serde(untagged)]
enum Raw {
    Polygon(PolygonForm),
    Sidekick(sidekick::Form),
}
#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct PolygonForm {
    schema: u8,
    body: u8,
    face: u8,
    hair: u8,
    facial_hair: u8,
    skin: u8,
    hair_colour: u8,
    outfit: u8,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    parts: Option<[u8; FIELD_COUNT - 7]>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    dyes: Option<Dyes>,
}
impl TryFrom<Raw> for Appearance {
    type Error = &'static str;
    fn try_from(v: Raw) -> Result<Self, Self::Error> {
        let v = match v {
            Raw::Polygon(form) => form,
            Raw::Sidekick(form) => return Ok(Self::from_sidekick(form.try_into()?)),
        };
        let old = [
            v.body,
            v.face,
            v.hair,
            v.facial_hair,
            v.skin,
            v.hair_colour,
            v.outfit,
        ];
        match (v.schema, v.parts, v.dyes) {
            (1, None, None) if old.into_iter().zip(LEGACY_COUNTS).all(|(v, n)| v < n) => {
                Self::new(old)
            }
            (2, Some(parts), None) | (3, Some(parts), Some(_)) => {
                let mut values = [0; FIELD_COUNT];
                values[..7].copy_from_slice(&old);
                values[7..].copy_from_slice(&parts);
                Ok(Self(
                    Self::new(values)?.0,
                    v.dyes.unwrap_or([None; DYE_COUNT]),
                    None,
                ))
            }
            _ => Err("Unsupported appearance version or catalogue"),
        }
    }
}
impl From<Appearance> for Raw {
    fn from(v: Appearance) -> Self {
        if let Some(look) = v.sidekick() {
            return Self::Sidekick(look.into());
        }
        let [body, face, hair, facial_hair, skin, hair_colour, outfit, ..] = v.0;
        Self::Polygon(PolygonForm {
            schema: 3,
            body,
            face,
            hair,
            facial_hair,
            skin,
            hair_colour,
            outfit,
            parts: Some(v.0[7..].try_into().unwrap()),
            dyes: Some(v.1),
        })
    }
}
impl Appearance {
    pub fn from_sidekick(look: sidekick::Look) -> Self {
        Self(Self::default().0, [None; DYE_COUNT], Some(look))
    }

    pub fn sidekick(self) -> Option<sidekick::Look> {
        self.2
    }

    /// Seven-byte callers retain the legacy starter look; part choices are exactly FIELD_COUNT; dyes have their own bounded bytes.
    pub fn new<const N: usize>(values: [u8; N]) -> Result<Self, &'static str> {
        if N != 7 && N != FIELD_COUNT {
            return Err("Invalid appearance length");
        }
        let mut all = Self::default().0;
        all[..N].copy_from_slice(&values);
        if all
            .iter()
            .enumerate()
            .any(|(i, &v)| v >= choice_count(all[0], i))
        {
            return Err("Appearance option is outside the supported catalogue");
        }
        Ok(Self(all, [None; DYE_COUNT], None))
    }
    pub fn values(self) -> [u8; FIELD_COUNT] {
        self.0
    }
    pub fn dyes(self) -> Dyes {
        self.1
    }
    pub fn with_dye(mut self, channel: usize, colour: Option<[u8; 3]>) -> Self {
        if self.sidekick().is_none()
            && let Some(slot) = self.1.get_mut(channel)
        {
            *slot = colour;
        }
        self
    }
    /// Canonical bounded database/wire representation. Disabled dyes have zero RGB bytes.
    pub fn to_bytes(self) -> Vec<u8> {
        if let Some(look) = self.sidekick() {
            return look.to_bytes().to_vec();
        }
        let mut bytes = [0; BYTE_COUNT];
        bytes[..FIELD_COUNT].copy_from_slice(&self.0);
        for (chunk, colour) in bytes[FIELD_COUNT..]
            .as_chunks_mut::<4>()
            .0
            .iter_mut()
            .zip(self.1)
        {
            if let Some(colour) = colour {
                chunk[0] = 1;
                chunk[1..].copy_from_slice(&colour);
            }
        }
        bytes.to_vec()
    }
    pub fn from_bytes(bytes: impl AsRef<[u8]>) -> Result<Self, &'static str> {
        let bytes = bytes.as_ref();
        if bytes.first() == Some(&sidekick::MARKER) {
            return Ok(Self::from_sidekick(sidekick::Look::from_bytes(bytes)?));
        }
        if bytes.len() != BYTE_COUNT {
            return Err("Invalid appearance length");
        }
        let mut value = Self::new::<FIELD_COUNT>(bytes[..FIELD_COUNT].try_into().unwrap())?;
        for (slot, chunk) in value
            .1
            .iter_mut()
            .zip(bytes[FIELD_COUNT..].as_chunks::<4>().0.iter())
        {
            *slot = match chunk {
                [0, 0, 0, 0] => None,
                [1, r, g, b] => Some([*r, *g, *b]),
                _ => return Err("Invalid dye encoding"),
            };
        }
        Ok(value)
    }
    pub fn select(self, field: usize, value: u8) -> Self {
        if self.sidekick().is_some()
            || value >= choice_count(if field == 0 { value } else { self.0[0] }, field)
        {
            return self;
        }
        let mut values = self.0;
        values[field] = value;
        if field == 0 {
            for (i, slot) in values.iter_mut().enumerate().skip(1) {
                if *slot >= choice_count(value, i) {
                    *slot = 0;
                }
            }
        }
        // An outfit is a convenience for the ten clothing slots. Subsequent slots can override it.
        if field == 6 {
            values[8..18].fill(0);
        }
        Self::new(values)
            .map(|v| Self(v.0, self.1, self.2))
            .unwrap_or(self)
    }
    pub fn cycle(self, field: usize, forward: bool) -> Self {
        let count = choice_count(self.0[0], field);
        if count == 0 {
            return self;
        }
        self.select(
            field,
            (self.0[field] + if forward { 1 } else { count - 1 }) % count,
        )
    }
    pub fn palette(self) -> String {
        format!("palette-{}-{}.png", self.0[4], self.0[5])
    }
    /// Saved choices survive coverings; only their effective presentation is suppressed.
    pub fn concealed(self, field: usize) -> bool {
        (self.0[1] >= 23 && matches!(field, 2 | 3 | 7 | 18 | 20))
            || (field == 2 && self.0[18] != 0 && !(12..=15).contains(&self.0[18]))
            || (field == 3 && (12..=15).contains(&self.0[18]))
    }
    pub fn parts(self) -> Vec<String> {
        let body = usize::from(self.0[0]);
        let gender = ["Male", "Female"][body];
        let mut result = Vec::new();
        for (i, field) in catalogue().iter().enumerate() {
            if self.concealed(i) {
                continue;
            }
            if (8..18).contains(&i) && self.0[i] == 0 {
                let part = [
                    "Torso",
                    "Hips",
                    "ArmUpperLeft",
                    "ArmUpperRight",
                    "ArmLowerLeft",
                    "ArmLowerRight",
                    "HandLeft",
                    "HandRight",
                    "LegLeft",
                    "LegRight",
                ][i - 8];
                result.push(format!(
                    "Chr_{part}_{gender}_{:02}",
                    [1, 3][usize::from(self.0[6])]
                ));
            } else if let Some(name) = &field.parts[body][usize::from(self.0[i])] {
                result.push(name.clone());
            }
        }
        result
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn sidekick_appearance_has_canonical_json_and_binary_roundtrips() {
        let look =
            sidekick::Look::new(5, true, [0; sidekick::SLOTS.len()], [(1, 4), (3, 7)]).unwrap();
        let appearance = Appearance::from_sidekick(look);
        let json = serde_json::to_value(appearance).unwrap();
        assert_eq!(json["schema"], 4);
        assert_eq!(
            serde_json::from_value::<Appearance>(json.clone()).unwrap(),
            appearance
        );
        assert_eq!(
            Appearance::from_bytes(appearance.to_bytes()).unwrap(),
            appearance
        );
        for (field, value) in [
            ("race", serde_json::json!(8)),
            ("colours", serde_json::json!([16])),
        ] {
            let mut invalid = json.clone();
            invalid[field] = value;
            assert!(serde_json::from_value::<Appearance>(invalid).is_err());
        }
        let mut bytes = appearance.to_bytes();
        *bytes.last_mut().unwrap() |= 0x10;
        assert!(Appearance::from_bytes(bytes).is_err());
    }

    #[test]
    fn dyes_roundtrip_preserve_choices_and_require_canonical_encoding() {
        let a = Appearance::default()
            .with_dye(0, Some([0, 255, 73]))
            .with_dye(6, Some([255, 0, 255]));
        assert_eq!(Appearance::from_bytes(a.to_bytes()), Ok(a));
        assert_eq!(
            serde_json::from_str::<Appearance>(&serde_json::to_string(&a).unwrap()).unwrap(),
            a
        );
        assert_eq!(a.select(0, 1).select(6, 1).dyes(), a.dyes());
        assert_eq!(a.with_dye(0, None).dyes()[0], None);
        for channel in 0..DYE_COUNT {
            for invalid in [[2, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]] {
                let mut bytes = a.to_bytes();
                bytes[FIELD_COUNT + channel * 4..FIELD_COUNT + channel * 4 + 4]
                    .copy_from_slice(&invalid);
                assert!(Appearance::from_bytes(bytes).is_err());
            }
        }
        let mut v2 = serde_json::to_value(Appearance::default()).unwrap();
        v2["schema"] = 2.into();
        v2.as_object_mut().unwrap().remove("dyes");
        assert_eq!(
            serde_json::from_value::<Appearance>(v2.clone()).unwrap(),
            Appearance::default()
        );
        v2["schema"] = 3.into();
        assert!(serde_json::from_value::<Appearance>(v2).is_err());
        let mut bad = serde_json::to_value(a).unwrap();
        bad["dyes"][0][0] = 256.into();
        assert!(serde_json::from_value::<Appearance>(bad).is_err());
    }
    #[test]
    fn every_source_mesh_is_reachable_and_all_choices_roundtrip() {
        let mut meshes = std::collections::BTreeSet::new();
        assert_eq!(catalogue().len(), FIELD_COUNT);
        for body in 0..2 {
            for (field, &maximum) in CHOICE_COUNTS.iter().enumerate() {
                assert!(choice_count(body, field) <= maximum);
                assert_eq!(catalogue()[field].label, LABELS[field]);
                for value in 0..choice_count(body, field) {
                    let a = Appearance::default().select(0, body).select(field, value);
                    let json = serde_json::to_value(a).unwrap();
                    assert_eq!(serde_json::from_value::<Appearance>(json).unwrap(), a);
                    assert_eq!(Appearance::new(a.values()), Ok(a));
                    meshes.extend(a.parts());
                }
                let mut bad = Appearance::default().select(0, body).values();
                bad[field] = maximum;
                assert!(Appearance::new(bad).is_err());
            }
        }
        assert_eq!(meshes.len(), 720);
    }
    #[test]
    fn legacy_looks_upgrade_without_changing_parts_and_reject_bad_versions() {
        let json = serde_json::json!({"schema":1,"body":0,"face":2,"hair":4,"facial_hair":3,"skin":2,"hair_colour":1,"outfit":1});
        let a: Appearance = serde_json::from_value(json.clone()).unwrap();
        assert_eq!(a.parts().len(), 14);
        assert!(a.parts().contains(&"Chr_Torso_Male_03".into()));
        assert!(a.parts().contains(&"Chr_Eyebrow_Male_01".into()));
        for (key, value) in [("schema", 2), ("hair", 38), ("body", 2)] {
            let mut bad = json.clone();
            bad[key] = value.into();
            assert!(serde_json::from_value::<Appearance>(bad).is_err());
        }
        let mut bad = json;
        bad["mesh"] = "../bad.glb".into();
        assert!(serde_json::from_value::<Appearance>(bad).is_err());
    }
    #[test]
    fn coverings_preserve_choices_and_body_changes_clear_only_unsupported_parts() {
        let a = Appearance::default()
            .select(2, 38)
            .select(3, 18)
            .select(7, 10);
        let covered = a.select(18, 12);
        assert!(
            !covered
                .parts()
                .iter()
                .any(|p| p.starts_with("Chr_FacialHair"))
        );
        assert_eq!(covered.select(18, 0), a);
        assert!(a.select(18, 16).concealed(2));
        assert!(a.select(1, 35).concealed(7));
        let female = a.select(0, 1);
        assert_eq!(female.values()[3], 0);
        assert_eq!(female.values()[7], 0);
        assert_eq!(female.values()[2], 38);
        assert_eq!(female.select(3, 1), female);
    }
    #[test]
    fn hats_and_hoods_hide_all_hair_and_face_only_coverings_keep_it() {
        for body in 0..=1 {
            for hair in [0, 1, 38] {
                let original = Appearance::default().select(0, body).select(2, hair);
                for cover in 1..choice_count(body, 18) {
                    let covered = original.select(18, cover);
                    let face_only = (12..=15).contains(&cover);
                    let parts = covered.parts();
                    assert!(parts.iter().any(|p| p.starts_with("Chr_HeadCoverings_")));
                    assert_eq!(
                        parts.iter().any(|p| p.starts_with("Chr_Hair_")),
                        face_only && hair != 0
                    );
                    assert_eq!(covered.values()[2], hair);
                    assert_eq!(covered.select(18, 0).parts(), original.parts());
                }
            }
        }
    }
}
