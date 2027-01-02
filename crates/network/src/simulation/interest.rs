//! Borrowed once per fixed step. Never used for hit tests or simulation.
use super::*;
const CELL: f64 = crate::wire::packed::EXIT as f64 + 1.;
fn cell(p: GlobalPosition) -> [i64; 2] {
    let [x, _, z] = p.metres();
    [(x / CELL).floor() as i64, (z / CELL).floor() as i64]
}
pub(crate) struct Interest<'a> {
    world: &'a World,
    cells: BTreeMap<[i64; 2], Vec<&'a Actor>>,
    incoming: BTreeMap<u64, Vec<u64>>,
}
impl World {
    pub(crate) fn interest(&self) -> Interest<'_> {
        let mut grid = Interest {
            world: self,
            cells: BTreeMap::new(),
            incoming: BTreeMap::new(),
        };
        for a in self.players.values() {
            grid.cells.entry(cell(a.position)).or_default().push(a);
            if let Some(key) = a.selected_target {
                grid.incoming
                    .entry(key.entity.value())
                    .or_default()
                    .push(a.id.value());
            }
        }
        grid
    }
}
impl Interest<'_> {
    pub(crate) fn incoming(&self, id: u64) -> &[u64] {
        self.incoming.get(&id).map_or(&[], Vec::as_slice)
    }
    pub(crate) fn view(&self, id: u64) -> Snapshot {
        let Some(owner) = self.world.players.get(&id) else {
            return self.world.snapshot_for(id);
        };
        let [x, z] = cell(owner.position);
        let mut actors = Vec::new();
        for dx in -1..=1 {
            for dz in -1..=1 {
                if let Some(v) = self.cells.get(&[x + dx, z + dz]) {
                    actors.extend_from_slice(v);
                }
            }
        }
        // Preserve selected players and actors targeting this observer within
        // the authoritative relevance envelope, even across cell boundaries.
        for key in self
            .incoming(id)
            .iter()
            .copied()
            .chain(self.world.replication_target(id))
        {
            if let Some(a) = self.world.players.get(&key) {
                actors.push(a);
            }
        }
        actors.sort_unstable_by_key(|a| a.id.value());
        actors.dedup_by_key(|a| a.id.value());
        self.world.snapshot_from(id, actors.into_iter())
    }
}

#[test]
fn cell_edges_and_incoming_players() {
    let mut w = World::default();
    let ids = [-0.1, 0.1, -760., 800., 2500.].map(|x| {
        let id = w.join().unwrap();
        w.players.get_mut(&id).unwrap().position = GlobalPosition::new([x, 0., 0.]).unwrap();
        id
    });
    let owner = w.entity_key(ids[0]).unwrap();
    let target = w.entity_key(ids[2]).unwrap();
    w.players.get_mut(&ids[0]).unwrap().selected_target = Some(target);
    w.players.get_mut(&ids[3]).unwrap().selected_target = Some(owner);
    let grid = w.interest();
    assert_eq!(grid.incoming(ids[0]), &ids[3..4]);
    let view = grid.view(ids[0]);
    assert_eq!(
        view.players.iter().map(|p| p.id).collect::<Vec<_>>(),
        ids[..4]
    );
}
