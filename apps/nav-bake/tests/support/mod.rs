use theia_network::authored_world::Store;

/// The continental import translates the old crop by whole 2 m samples.
pub fn offset(world: &Store) -> [f64; 2] {
    match world.origin().metres() {
        [8000., 0., 8000.] => [4442., 4886.],
        [3648., 0., 4096.] => [0., 0.],
        origin => panic!("Unrecognised Covenant authoring frame {origin:?}"),
    }
}
