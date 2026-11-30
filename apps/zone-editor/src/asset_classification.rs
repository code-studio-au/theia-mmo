//! Common scenery categories used by the browser and command-line search.
use crate::scenery_library::Entry;

// More specific terms precede broader ones. Use object names and the model ID
// suffix for classification. A vendor or pack name is only a search term.
const RULES: &[(&str, &[&str])] = &[
    (
        "Boats",
        &[
            "boat",
            "barge",
            "canoe",
            "dinghy",
            "galleon",
            "raft",
            "rowboat",
            "sailboat",
            "ship",
            "shipwreck",
            "skiff",
        ],
    ),
    ("Backdrops", &["cloud", "skybox", "horizon"]),
    ("Bridges", &["bridge", "footbridge", "drawbridge"]),
    ("Fences", &["fence", "gate", "palisade"]),
    (
        "Water",
        &[
            "river plane",
            "water plane",
            "waterfall",
            "water fall",
            "water surface",
        ],
    ),
    (
        "Rock Formations",
        &[
            "cave",
            "caveentrance",
            "caveinterior",
            "cliff",
            "mountain",
            "rock arch",
            "rock wall",
        ],
    ),
    (
        "Ground Pieces",
        &[
            "crop rows",
            "dust pile",
            "dustpile",
            "grass edge",
            "grassedge",
            "ground mound",
            "ice",
            "river side",
            "riverside",
            "swamp growth",
        ],
    ),
    ("Walls", &["wall", "battlement"]),
    (
        "Containers",
        &["bag", "barrel", "basket", "chest", "crate", "sack"],
    ),
    (
        "Tents & Awnings",
        &["awning", "canvas cover", "canopy", "tent"],
    ),
    (
        "Buildings",
        &[
            "barn",
            "building",
            "cottage",
            "farmhouse",
            "granary",
            "house",
            "hut",
            "inn",
            "shed",
            "warehouse",
        ],
    ),
    ("Ruins", &["archway", "brick", "pillar", "ruin"]),
    ("Crops & Hay", &["cut wheat", "hay", "pumpkin", "wheat"]),
    ("Signs", &["sign", "signpost", "road sign", "roadsign"]),
    ("Wells", &["well"]),
    (
        "Wagons & Carts",
        &["cart", "carriage", "wagon", "wheelbarrow"],
    ),
    ("Furniture", &["bed", "bench", "chair", "stool", "table"]),
    (
        "Lights & Campfires",
        &["campfire", "camp fire", "lantern", "torch"],
    ),
    ("Graves & Remains", &["grave", "skeleton", "skull", "tomb"]),
    (
        "Tools & Machinery",
        &["anvil", "mill wheel", "millwheel", "tool"],
    ),
    ("Rocks", &["boulder", "pebble", "rock", "rubble"]),
    ("Mushrooms", &["fungus", "mushroom"]),
    (
        "Shrubs",
        &[
            "bush",
            "bushes",
            "flower bush",
            "flowerbush",
            "hedge",
            "palmbush",
            "shrub",
            "vine",
        ],
    ),
    (
        "Flowers",
        &[
            "flower",
            "flower patch",
            "flowerpatch",
            "purpleflower",
            "sunflower",
        ],
    ),
    ("Grasses & Reeds", &["grass", "reed", "rush"]),
    (
        "Plants",
        &["fern", "lilypad", "lillypad", "plant", "undergrowth"],
    ),
    (
        "Trees",
        &[
            "birch", "log", "oak", "palm", "pine", "root", "stump", "tree", "twig", "willow",
        ],
    ),
];

pub(super) fn normalise(text: &str) -> String {
    text.split(|c: char| !c.is_alphanumeric())
        .filter(|word| !word.is_empty())
        .map(str::to_lowercase)
        .collect::<Vec<_>>()
        .join(" ")
}

fn contains_term(words: &str, term: &str) -> bool {
    words.match_indices(term).any(|(start, _)| {
        let rest = &words[start + term.len()..];
        (start == 0 || words[..start].ends_with(' '))
            && (rest.is_empty() || rest.starts_with(' ') || rest == "s" || rest.starts_with("s "))
    })
}

pub(super) fn category(entry: &Entry) -> &'static str {
    if let Some(category) = entry
        .source
        .get("browse_category")
        .and_then(|value| value.as_str())
        && let Some((label, _)) = RULES.iter().find(|(label, _)| *label == category)
    {
        return label;
    }
    let name = normalise(&entry.name);
    let model = normalise(entry.id.rsplit('.').next().unwrap_or(&entry.id));
    let hint = normalise(&entry.category);
    // A standard category can serve as an explicit hint for a model with an
    // opaque source name. Broad legacy categories still get a specific match.
    RULES
        .iter()
        .find(|(_, terms)| {
            terms
                .iter()
                .any(|term| contains_term(&name, term) || contains_term(&model, term))
        })
        .or_else(|| RULES.iter().find(|(label, _)| normalise(label) == hint))
        .map_or("Other Props", |(label, _)| *label)
}

pub(super) struct SearchEntry {
    pub category: &'static str,
    text: String,
}

impl SearchEntry {
    pub fn new(entry: &Entry) -> Self {
        let category = category(entry);
        let source = entry
            .source
            .get("model")
            .or_else(|| entry.source.get("prefab"));
        let text = normalise(&format!(
            "{} {} {} {} {}",
            entry.name,
            entry.id,
            category,
            entry.category,
            source.and_then(|value| value.as_str()).unwrap_or_default()
        ));
        Self { category, text }
    }

    pub fn matches(&self, category: Option<&str>, query: &str) -> bool {
        category.is_none_or(|value| self.category == value)
            && query
                .split_whitespace()
                .all(|term| self.text.contains(term))
    }
}
