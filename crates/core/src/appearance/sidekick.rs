//! Stable player wardrobe indices. Keep V1 rows in place when adding a catalogue.
use serde::{Deserialize, Serialize};
use std::{collections::BTreeMap, sync::OnceLock};

pub const MARKER: u8 = 255;
pub const SLOTS: [u8; 27] = [
    2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 29, 30, 31, 32, 33, 34,
    35,
];
const COLOUR_BYTES: usize = 67;
pub const BYTE_COUNT: usize = 3 + SLOTS.len() + COLOUR_BYTES;

#[derive(Deserialize)]
struct Catalogue {
    races: Vec<Race>,
    palette: Vec<u32>,
    parts: Vec<BTreeMap<u8, Vec<String>>>,
}
#[derive(Deserialize)]
pub struct Race {
    pub id: String,
    pub preset: String,
    parts: usize,
}

fn catalogue() -> &'static Catalogue {
    static CATALOGUE: OnceLock<Catalogue> = OnceLock::new();
    CATALOGUE.get_or_init(|| {
        serde_json::from_str(include_str!("sidekick-v1.json")).expect("Sidekick V1 catalogue")
    })
}

pub fn races() -> &'static [Race] {
    &catalogue().races
}

pub fn palette() -> &'static [u32] {
    &catalogue().palette
}

pub fn parts(race: usize, slot: u8) -> &'static [String] {
    races()
        .get(race)
        .and_then(|race| catalogue().parts[race.parts].get(&slot))
        .map_or(&[], Vec::as_slice)
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Look {
    race: u8,
    female: bool,
    parts: [u8; SLOTS.len()],
    colours: [u8; COLOUR_BYTES],
}

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Form {
    schema: u8,
    race: u8,
    female: bool,
    parts: [u8; SLOTS.len()],
    colours: Vec<u8>,
}

impl TryFrom<Form> for Look {
    type Error = &'static str;

    fn try_from(form: Form) -> Result<Self, Self::Error> {
        if form.schema != 4 {
            return Err("Unsupported Sidekick appearance version");
        }
        let look = Self {
            race: form.race,
            female: form.female,
            parts: form.parts,
            colours: form
                .colours
                .try_into()
                .map_err(|_| "Invalid Sidekick palette size")?,
        };
        look.validate()?;
        Ok(look)
    }
}

impl From<Look> for Form {
    fn from(look: Look) -> Self {
        Self {
            schema: 4,
            race: look.race,
            female: look.female,
            parts: look.parts,
            colours: look.colours.to_vec(),
        }
    }
}

impl Look {
    pub fn new(
        race: u8,
        female: bool,
        choices: [u8; SLOTS.len()],
        swatches: impl IntoIterator<Item = (u32, u8)>,
    ) -> Result<Self, &'static str> {
        let mut look = Self {
            race,
            female,
            parts: choices,
            colours: [0; COLOUR_BYTES],
        };
        for (property, choice) in swatches {
            let index = palette()
                .binary_search(&property)
                .map_err(|_| "Unknown Sidekick colour")?;
            if choice >= 8 || look.colour_code(index) != 0 {
                return Err("Invalid Sidekick swatch");
            }
            look.colours[index / 2] |= (choice + 1) << (4 * (index % 2));
        }
        look.validate()?;
        Ok(look)
    }

    pub fn race(self) -> usize {
        usize::from(self.race)
    }

    pub fn female(self) -> bool {
        self.female
    }

    pub fn part_choices(self) -> [u8; SLOTS.len()] {
        self.parts
    }

    pub fn swatches(self) -> impl Iterator<Item = (u32, u8)> {
        palette()
            .iter()
            .copied()
            .enumerate()
            .filter_map(move |(index, property)| {
                self.colour_code(index)
                    .checked_sub(1)
                    .map(|choice| (property, choice))
            })
    }

    fn colour_code(self, index: usize) -> u8 {
        (self.colours[index / 2] >> (4 * (index % 2))) & 15
    }

    fn validate(self) -> Result<(), &'static str> {
        if self.race() >= races().len()
            || SLOTS
                .into_iter()
                .zip(self.parts)
                .any(|(slot, choice)| usize::from(choice) > parts(self.race(), slot).len())
            || (0..COLOUR_BYTES * 2)
                .any(|index| self.colour_code(index) > if index < palette().len() { 8 } else { 0 })
        {
            return Err("Sidekick appearance option is outside the supported catalogue");
        }
        Ok(())
    }

    pub(super) fn to_bytes(self) -> [u8; BYTE_COUNT] {
        let mut bytes = [0; BYTE_COUNT];
        bytes[..3].copy_from_slice(&[MARKER, self.race, u8::from(self.female)]);
        bytes[3..3 + SLOTS.len()].copy_from_slice(&self.parts);
        bytes[3 + SLOTS.len()..].copy_from_slice(&self.colours);
        bytes
    }

    pub(super) fn from_bytes(bytes: &[u8]) -> Result<Self, &'static str> {
        if bytes.len() != BYTE_COUNT || bytes[0] != MARKER || bytes[2] > 1 {
            return Err("Invalid Sidekick appearance encoding");
        }
        let look = Self {
            race: bytes[1],
            female: bytes[2] == 1,
            parts: bytes[3..3 + SLOTS.len()].try_into().unwrap(),
            colours: bytes[3 + SLOTS.len()..].try_into().unwrap(),
        };
        look.validate()?;
        Ok(look)
    }
}
