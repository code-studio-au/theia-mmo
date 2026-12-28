use std::{f32::consts::FRAC_PI_4, sync::Arc};

use super::{CorePointSampleDistance, Island, IslandId, NavigationData};
use crate::{NavigationMesh, Transform, ValidNavigationMesh, Vec3, XYZ};

fn square() -> Arc<ValidNavigationMesh<XYZ>> {
  Arc::new(
    NavigationMesh {
      vertices: vec![Vec3::ZERO, Vec3::X, Vec3::new(1.0, 1.0, 0.0), Vec3::Y],
      polygons: vec![vec![0, 1, 2, 3]],
      polygon_type_indices: vec![0],
      height_mesh: None,
    }
    .validate()
    .unwrap(),
  )
}

fn distance(horizontal: f32, above: f32, below: f32) -> CorePointSampleDistance {
  CorePointSampleDistance {
    horizontal_distance: horizontal,
    distance_above: above,
    distance_below: below,
    vertical_preference_ratio: 1.0,
  }
}

fn check(
  nav: &NavigationData<XYZ>,
  point: Vec3,
  range: &CorePointSampleDistance,
) -> Option<IslandId> {
  let expected = nav.sample_islands(point, range, nav.islands.keys());
  let actual = nav.sample_point(point, range);
  assert_eq!(actual, expected, "sample at {point:?}");
  actual.map(|(_, node)| node.island_id)
}

#[test]
fn index_prunes_tiles_and_matches_full_scan_at_seams() {
  let mut nav = NavigationData::<XYZ>::new();
  let mesh = square();
  // Insert in reverse spatial order so a tree-order tie would be visible.
  for x in (-32..32).rev() {
    nav.add_island(Island::new(
      Transform { translation: Vec3::X * x as f32, rotation: 0.0 },
      mesh.clone(),
    ));
  }
  nav.update(1e-5, 1e-5);
  let index = nav.island_index.as_ref().unwrap();
  let range = distance(0.125, 0.25, 0.5);
  let seam = Vec3::new(0.0, 0.5, 0.0);
  assert_eq!(index.candidates(seam, &range).len(), 2);
  assert_eq!(index.candidates(seam + Vec3::X * 0.5, &range).len(), 1);
  for x in -32..=32 {
    for dx in [-0.125, -0.00001, 0.0, 0.00001, 0.125] {
      for z in [-0.26, -0.25, 0.0, 0.5, 0.51] {
        check(&nav, Vec3::new(x as f32 + dx, 0.5, z), &range);
      }
    }
  }
}

#[test]
fn overlapping_surfaces_follow_dense_order_after_edits() {
  let mut nav = NavigationData::<XYZ>::new();
  let mesh = square();
  let point = Vec3::new(0.5, 0.5, 0.0);
  let range = distance(0.05, 1.0, 1.0);
  let far = Transform { translation: Vec3::X * 10.0, rotation: 0.0 };
  let removed = nav.add_island(Island::new(far.clone(), mesh.clone()));
  let lower = nav.add_island(Island::new(
    Transform { translation: -Vec3::Z, rotation: 0.0 },
    mesh.clone(),
  ));
  let upper = nav.add_island(Island::new(
    Transform { translation: Vec3::Z, rotation: 0.0 },
    mesh.clone(),
  ));
  assert_eq!(check(&nav, point, &range), Some(lower));
  nav.update(1e-5, 1e-5);
  assert_eq!(check(&nav, point, &range), Some(lower));
  nav.remove_island(removed);
  assert_eq!(check(&nav, point, &range), Some(upper));
  nav.update(1e-5, 1e-5);
  assert_eq!(check(&nav, point, &range), Some(upper));
  nav.get_island_mut(upper).unwrap().set_transform(far);
  assert_eq!(check(&nav, point, &range), Some(lower));
  nav.update(1e-5, 1e-5);
  assert_eq!(check(&nav, point, &range), Some(lower));
  assert_eq!(check(&nav, point + Vec3::X * 10.0, &range), Some(upper));
  nav.remove_island(upper);
  nav.remove_island(lower);
  nav.update(1e-5, 1e-5);
  assert!(nav.island_index.is_none());
  assert_eq!(check(&nav, point, &range), None);
  let replacement = nav.add_island(Island::new(Transform::default(), mesh));
  nav.update(1e-5, 1e-5);
  assert_eq!(check(&nav, point, &range), Some(replacement));
}

#[test]
fn rotated_tiles_with_large_offsets_and_replaced_meshes() {
  let mut nav = NavigationData::<XYZ>::new();
  let transform = Transform {
    translation: Vec3::new(-8192.0, 4096.0, 7.0),
    rotation: FRAC_PI_4,
  };
  let id = nav.add_island(Island::new(transform.clone(), square()));
  nav.update(1e-5, 1e-5);
  for x in -2..=10 {
    for y in -2..=10 {
      let point = transform.apply(Vec3::new(x as f32, y as f32, 0.0) / 8.0);
      check(&nav, point, &distance(0.0, 0.001, 0.001));
      check(&nav, point, &distance(0.125, 0.0, 0.01));
    }
  }
  let empty = NavigationMesh {
    vertices: vec![],
    polygons: vec![],
    polygon_type_indices: vec![],
    height_mesh: None,
  };
  let empty = Arc::new(empty.validate().unwrap());
  nav.get_island_mut(id).unwrap().set_nav_mesh(empty);
  nav.update(1e-5, 1e-5);
  assert!(nav.island_index.is_none());
  nav.get_island_mut(id).unwrap().set_nav_mesh(square());
  nav.update(1e-5, 1e-5);
  assert!(nav.island_index.is_some());
  let center = transform.apply(Vec3::new(0.5, 0.5, 0.0));
  assert_eq!(check(&nav, center, &distance(0.1, 0.1, 0.1)), Some(id));
}
