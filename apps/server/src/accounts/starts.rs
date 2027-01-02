//! Creation-only positions for the reviewed Covenant export. A different
//! terrain keeps its authored spawn until its own starts have been qualified.
use theia_core::{
    appearance::Appearance,
    coordinates::GlobalPosition,
    quests::catalog::{Alliance, Homeland},
};
use theia_network::{
    procedural::{Patch, Source, owner},
    world::PAWN_Y,
};
const TERRAIN: [u8; 32] = [
    182, 48, 173, 11, 242, 163, 27, 37, 18, 23, 61, 174, 94, 182, 39, 135, 94, 172, 50, 247, 18,
    200, 153, 63, 238, 158, 67, 128, 185, 0, 103, 48,
];

#[derive(Clone, Copy)]
pub(crate) struct Starts {
    default: GlobalPosition,
    covenant: Option<[GlobalPosition; 4]>,
}
impl Starts {
    pub(crate) fn single(default: GlobalPosition) -> Self {
        Self {
            default,
            covenant: None,
        }
    }
    pub(crate) fn prepare(source: &Source, default: GlobalPosition) -> theia_network::Result<Self> {
        if !matches!(source, Source::Authored(_))
            || source
                .saved()
                .is_none_or(|store| store.identity() != TERRAIN)
        {
            return Ok(Self::single(default));
        }
        // tools/prepare_covenant_continent.py arrival_points, global X/Z metres.
        let landing = |x: f64, z: f64| -> theia_network::Result<GlobalPosition> {
            let point = GlobalPosition::new([x, 0., z]).ok_or("Invalid homeland")?;
            let patch = Patch::load(owner(point).ok_or("Outside homeland")?, source)?;
            let mut feet = patch
                .try_spawn(x, z)
                .ok_or("Unsupported Covenant arrival")?
                .metres();
            feet[1] += f64::from(PAWN_Y);
            GlobalPosition::new(feet).ok_or_else(|| "Invalid homeland height".into())
        };
        Ok(Self {
            default,
            covenant: Some([
                default,
                landing(6010., 6618.)?,
                landing(6068., 11422.)?,
                landing(5584., 2512.)?,
            ]),
        })
    }
    pub(super) fn position(self, appearance: Appearance) -> GlobalPosition {
        let Some(home) = Homeland::from_appearance(appearance) else {
            return self.default;
        };
        self.covenant
            .and_then(|points| {
                Homeland::COVENANT
                    .iter()
                    .position(|h| *h == home)
                    .map(|i| points[i])
            })
            .unwrap_or(self.default)
    }
    pub(super) fn unavailable(self, appearance: Appearance) -> bool {
        self.covenant.is_some()
            && Homeland::from_appearance(appearance)
                .is_some_and(|home| home.alliance() == Alliance::Dominion)
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    use theia_core::appearance::sidekick;
    fn look(race: usize) -> Appearance {
        Appearance::from_sidekick(
            sidekick::Look::new(race as u8, false, [0; sidekick::SLOTS.len()], []).unwrap(),
        )
    }
    #[test]
    fn racial_creation_and_dominion_entry_are_separate() {
        let points = std::array::from_fn(|i| GlobalPosition::new([i as f64, 1., 2.]).unwrap());
        let starts = Starts {
            default: points[0],
            covenant: Some(points),
        };
        for (i, p) in points.iter().enumerate() {
            assert_eq!(starts.position(look(i)), *p);
            assert!(!starts.unavailable(look(i)));
        }
        for i in 4..8 {
            assert!(starts.unavailable(look(i)));
            assert!(!Starts::single(points[0]).unavailable(look(i)));
        }
        assert_eq!(starts.position(Appearance::default()), points[0]);
    }
    #[test]
    #[ignore = "requires authorised Covenant R17 export"]
    fn real_arrivals() {
        let path = std::path::PathBuf::from(std::env::var_os("THEIA_TEST_R17_WORLD").unwrap());
        let store = theia_network::authored_world::Store::open(&path).unwrap();
        let feet = store.spawn(0).unwrap().metres();
        let source = Source::Authored(std::sync::Arc::new(store));
        let mut world = theia_network::simulation::World::with_terrain_source(
            [feet[0], feet[2]],
            1.,
            source.clone(),
        )
        .unwrap();
        let positions = Starts::prepare(&source, world.development_player_spawn(1).unwrap())
            .unwrap()
            .covenant
            .unwrap();
        let start = std::time::Instant::now();
        while !positions.iter().all(|p| world.terrain_prepared_for(*p)) {
            world.poll_terrain_keeping(&positions).unwrap();
            assert!(start.elapsed().as_secs() < 45);
            std::thread::sleep(std::time::Duration::from_millis(5));
        }
        for p in positions {
            world.validate_restored_player(p).unwrap();
            println!("arrival {:?}", p.metres());
        }
    }
}
