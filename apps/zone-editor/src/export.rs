//! Offline standard GLB + existing schema-4 world packages. No new runtime format.
use super::*;
use bevy::mesh::VertexAttributeValues;
use serde_json::{Value, json};
use std::{
    fs,
    path::Path,
    time::{SystemTime, UNIX_EPOCH},
};
use theia_network::{
    content::Manifest,
    terrain::{Terrain, sha256},
};
pub(super) const MAX_VISUAL_TRIANGLES: usize = 262_144;
const MAX_EXPORT_BYTES: usize = 64 * 1024 * 1024;
const CYLINDER_ERROR_METRES: f64 = 0.001;

/// Publish the zone's saved particle effects into a new copy of an existing
/// chunk world. Temporary source and overlay directories are owned here and
/// removed after success or failure; the zone and source chunks are untouched.
pub(super) fn publish_particles_to_chunks(
    zone: &Zone,
    chunks: &Path,
    output: &Path,
    replace: bool,
) -> Result<(), String> {
    publish_particles_to_chunks_in(
        zone,
        chunks,
        output,
        &bevy_sprinkles_editor::io::data_dir(),
        replace,
    )
}

fn publish_particles_to_chunks_in(
    zone: &Zone,
    chunks: &Path,
    output: &Path,
    library: &Path,
    replace: bool,
) -> Result<(), String> {
    if zone.particles.is_empty() && !replace {
        return Err("Add a particle placement before exporting".into());
    }
    if output.exists() {
        return Err("Export requires a new output directory".into());
    }
    let parent = output
        .parent()
        .filter(|p| !p.as_os_str().is_empty())
        .unwrap_or(Path::new("."));
    let parent = fs::canonicalize(parent).map_err(|e| e.to_string())?;
    let nonce = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map_err(|e| e.to_string())?
        .as_nanos();
    let root = parent.join(format!(
        ".theia-particle-export-{}-{nonce}",
        std::process::id()
    ));
    validate_chunk_export_paths(chunks, output, &root)?;
    fs::create_dir(&root).map_err(|e| e.to_string())?;
    let source = root.join("source");
    let overlays = root.join("overlays");
    let result = (|| {
        zone.validate()?;
        if zone.particles.is_empty() {
            theia_vfx::chunk_overlay::draft::empty(chunks, &overlays, zone.origin)?;
        } else {
            let (_, draft) = crate::particle_export::draft(zone, library)?;
            fs::create_dir(&source).map_err(|e| e.to_string())?;
            let effects = source.join("effects");
            let textures = source.join("textures");
            fs::create_dir(&effects).map_err(|e| e.to_string())?;
            fs::create_dir(&textures).map_err(|e| e.to_string())?;
            for (name, bytes) in draft.effects {
                fs::write(effects.join(name), bytes).map_err(|e| e.to_string())?;
            }
            for (name, bytes) in draft.textures {
                fs::write(textures.join(name), bytes).map_err(|e| e.to_string())?;
            }
            theia_vfx::chunk_overlay::draft::from_catalog(
                &draft.catalog,
                &effects,
                &textures,
                chunks,
                &overlays,
                zone.origin,
                None,
            )?;
        }
        if replace {
            theia_vfx::chunk_overlay::publish::replace_all(chunks, &overlays, output)
        } else {
            theia_vfx::chunk_overlay::publish::run(chunks, &overlays, output)
        }
    })();
    let _ = fs::remove_dir_all(&root);
    result
}

fn validate_chunk_export_paths(
    chunks: &Path,
    output: &Path,
    temporary: &Path,
) -> Result<(), String> {
    let chunks = fs::canonicalize(chunks).map_err(|e| e.to_string())?;
    let parent = output
        .parent()
        .filter(|p| !p.as_os_str().is_empty())
        .unwrap_or(Path::new("."));
    let parent = fs::canonicalize(parent).map_err(|e| e.to_string())?;
    if parent.starts_with(&chunks) || temporary.starts_with(&chunks) {
        return Err("Output must be outside the source chunk world".into());
    }
    Ok(())
}

struct Glb {
    frame_limit: f32,
    bytes: Vec<u8>,
    views: Vec<Value>,
    accessors: Vec<Value>,
    meshes: Vec<Value>,
    nodes: Vec<Value>,
    triangles: usize,
}
impl Glb {
    fn new(frame_limit: f32) -> Self {
        Self {
            frame_limit,
            bytes: vec![],
            views: vec![],
            accessors: vec![],
            meshes: vec![],
            nodes: vec![],
            triangles: 0,
        }
    }
    fn view(&mut self, bytes: &[u8], target: u32) -> usize {
        let index = self.views.len();
        self.views.push(json!({"buffer":0,"byteOffset":self.bytes.len(),"byteLength":bytes.len(),"target":target}));
        self.bytes.extend(bytes);
        index
    }
    fn add(
        &mut self,
        name: &str,
        mesh: Mesh,
        transform: Transform,
        material: usize,
    ) -> Result<(), String> {
        let Some(VertexAttributeValues::Float32x3(points)) =
            mesh.attribute(Mesh::ATTRIBUTE_POSITION)
        else {
            return Err("Mesh missing positions".into());
        };
        let Some(VertexAttributeValues::Float32x3(normals)) =
            mesh.attribute(Mesh::ATTRIBUTE_NORMAL)
        else {
            return Err("Mesh missing normals".into());
        };
        let positions: Vec<_> = points
            .iter()
            .map(|p| transform.transform_point(Vec3::from_array(*p)).to_array())
            .collect();
        let normals: Vec<_> = normals
            .iter()
            .map(|n| {
                (transform.rotation * (Vec3::from_array(*n) / transform.scale))
                    .normalize()
                    .to_array()
            })
            .collect();
        let indices: Vec<u32> = mesh
            .indices()
            .ok_or("Mesh missing indices")?
            .iter()
            .map(|i| i as u32)
            .collect();
        self.triangles += indices.len() / 3;
        if self.triangles > MAX_VISUAL_TRIANGLES {
            return Err("Export visual triangle budget exceeded".into());
        }
        if positions
            .iter()
            .flatten()
            .any(|v| !v.is_finite() || v.abs() > self.frame_limit)
        {
            return Err("Export mesh outside local frame".into());
        }
        let minimum = std::array::from_fn::<_, 3, _>(|i| {
            positions.iter().map(|p| p[i]).fold(f32::INFINITY, f32::min)
        });
        let maximum = std::array::from_fn::<_, 3, _>(|i| {
            positions
                .iter()
                .map(|p| p[i])
                .fold(f32::NEG_INFINITY, f32::max)
        });
        let start = self.accessors.len();
        for (values, bounds) in [(&positions, Some((minimum, maximum))), (&normals, None)] {
            let bytes: Vec<u8> = values
                .iter()
                .flatten()
                .flat_map(|v| v.to_le_bytes())
                .collect();
            let view = self.view(&bytes, 34962);
            let mut accessor =
                json!({"bufferView":view,"componentType":5126,"count":values.len(),"type":"VEC3"});
            if let Some((minimum, maximum)) = bounds {
                accessor["min"] = json!(minimum);
                accessor["max"] = json!(maximum);
            }
            self.accessors.push(accessor);
        }
        let colour_accessor = if let Some(attribute) = mesh.attribute(Mesh::ATTRIBUTE_COLOR) {
            let VertexAttributeValues::Float32x4(colours) = attribute else {
                return Err("Export colour attribute needs float RGBA".into());
            };
            if colours.len() != positions.len()
                || colours
                    .iter()
                    .flatten()
                    .any(|v| !v.is_finite() || !(0. ..=1.).contains(v))
            {
                return Err("Invalid export vertex colours".into());
            }
            let bytes: Vec<u8> = colours
                .iter()
                .flatten()
                .flat_map(|v| v.to_le_bytes())
                .collect();
            let view = self.view(&bytes, 34962);
            let index = self.accessors.len();
            self.accessors.push(
                json!({"bufferView":view,"componentType":5126,"count":colours.len(),"type":"VEC4"}),
            );
            Some(index)
        } else {
            None
        };
        let index_accessor = self.accessors.len();
        let bytes: Vec<u8> = indices.iter().flat_map(|v| v.to_le_bytes()).collect();
        let view = self.view(&bytes, 34963);
        self.accessors.push(
            json!({"bufferView":view,"componentType":5125,"count":indices.len(),"type":"SCALAR"}),
        );
        let index = self.meshes.len();
        let mut attributes = json!({"POSITION":start,"NORMAL":start+1});
        if let Some(index) = colour_accessor {
            attributes["COLOR_0"] = json!(index);
        }
        self.meshes.push(json!({"name":name,"primitives":[{"attributes":attributes,"indices":index_accessor,"material":material}]}));
        self.nodes.push(json!({"name":name,"mesh":index}));
        Ok(())
    }
    fn finish(
        self,
        guide_kinds: [bool; 2],
        plants: bool,
        painted: bool,
    ) -> Result<Vec<u8>, String> {
        let material = |name: &str, color: [f32; 4]| json!({"name":name,"pbrMetallicRoughness":{"baseColorFactor":color,"metallicFactor":0,"roughnessFactor":0.5}});
        // Factors are linear, matching the standard Bevy srgb materials.
        let color = |r, g, b| Color::srgb(r, g, b).to_linear().to_f32_array();
        let mut materials = vec![
            material("Ground", color(0.18, 0.24, 0.20)),
            material("Greybox", color(0.52, 0.60, 0.66)),
        ];
        if guide_kinds[0] {
            materials.push(material("Road guide", color(0.48, 0.31, 0.15)));
        }
        if guide_kinds[1] {
            let mut rgba = color(0.04, 0.36, 0.75);
            rgba[3] = 0.8;
            let mut stream = material("Stream guide", rgba);
            stream["alphaMode"] = json!("BLEND");
            stream["extensions"] = json!({"KHR_materials_unlit":{}});
            materials.push(stream);
        }
        if plants {
            materials.push(material("Vegetation trunk", color(0.3, 0.16, 0.07)));
            materials.push(material("Vegetation leaves", color(0.16, 0.39, 0.13)));
        }
        if painted {
            materials.push(material("Painted terrain", [1.; 4]));
        }
        let mut document = json!({"asset":{"version":"2.0","generator":"Theia Bevy zone exporter"},
            "scene":0,"scenes":[{"nodes":(0..self.nodes.len()).collect::<Vec<_>>()}],"nodes":self.nodes,"meshes":self.meshes,
            "materials":materials,
            "buffers":[{"byteLength":self.bytes.len()}],"bufferViews":self.views,"accessors":self.accessors});
        if guide_kinds[1] {
            document["extensionsUsed"] = json!(["KHR_materials_unlit"]);
        }
        let mut document = serde_json::to_vec(&document).map_err(|e| e.to_string())?;
        while !document.len().is_multiple_of(4) {
            document.push(b' ');
        }
        let length = 12 + 8 + document.len() + 8 + self.bytes.len();
        if length > MAX_EXPORT_BYTES {
            return Err("Export GLB byte budget exceeded".into());
        }
        let mut glb = Vec::with_capacity(length);
        for value in [
            0x46546c67_u32,
            2,
            length as u32,
            document.len() as u32,
            0x4e4f534a,
        ] {
            glb.extend(value.to_le_bytes());
        }
        glb.extend(document);
        for value in [self.bytes.len() as u32, 0x004e4942] {
            glb.extend(value.to_le_bytes());
        }
        glb.extend(self.bytes);
        Ok(glb)
    }
}
/// Render vertices split UV/normal seams. Collision needs a closed indexed
/// surface; retain the first source point within 0.1 mm without averaging/moving.
fn weld(vertices: Vec<[f32; 3]>, indices: Vec<u32>) -> (Vec<[f32; 3]>, Vec<[u32; 3]>) {
    use std::collections::BTreeMap;
    let mut bins: BTreeMap<[i64; 3], Vec<u32>> = BTreeMap::new();
    let mut unique: Vec<[f32; 3]> = vec![];
    let mut remap = vec![];
    for point in vertices {
        let key = point.map(|v| (f64::from(v) / 0.0001).floor() as i64);
        let mut found = None;
        'search: for x in -1..=1 {
            for y in -1..=1 {
                for z in -1..=1 {
                    if let Some(candidates) = bins.get(&[key[0] + x, key[1] + y, key[2] + z]) {
                        for &index in candidates {
                            if Vec3::from_array(unique[index as usize])
                                .distance_squared(Vec3::from_array(point))
                                <= 0.0001_f32.powi(2)
                            {
                                found = Some(index);
                                break 'search;
                            }
                        }
                    }
                }
            }
        }
        let index = found.unwrap_or_else(|| {
            let index = unique.len() as u32;
            unique.push(point);
            bins.entry(key).or_default().push(index);
            index
        });
        remap.push(index);
    }
    let triangles = indices
        .as_chunks::<3>()
        .0
        .iter()
        .map(|triangle| triangle.map(|i| remap[i as usize]))
        .collect();
    (unique, triangles)
}
fn cylinder_segments(radius: f64) -> u32 {
    (std::f64::consts::PI / (1. - CYLINDER_ERROR_METRES / radius).clamp(-1., 1.).acos())
        .ceil()
        .max(32.) as u32
}
#[cfg(test)]
pub(super) fn geometry(
    zone: &Zone,
    gameplay_areas: bool,
) -> Result<(Vec<u8>, Value, Value), String> {
    geometry_with_ground(zone, gameplay_areas, None)
}
pub(super) fn geometry_with_ground(
    zone: &Zone,
    gameplay_areas: bool,
    imported_ground: Option<&theia_network::procedural::Geometry>,
) -> Result<(Vec<u8>, Value, Value), String> {
    zone.validate()?;
    if zone.imported_terrain.is_some() && imported_ground.is_none() {
        return Err("Imported-zone object edits can be saved; this legacy playtest/export path does not yet publish them. Use the full-zone terrain walkthrough for terrain testing.".into());
    }
    if !zone.spawn_groups.is_empty() {
        return Err("NPC spawn groups require the population export workflow".into());
    }
    if !zone.scenery.is_empty() {
        return Err("Scenery asset publication is not connected yet".into());
    }
    if !zone.quest_areas.is_empty() && !gameplay_areas {
        return Err("Quest area drafts require --gameplay-template for world export".into());
    }
    let guide_kinds = [
        zone.paths
            .iter()
            .any(|p| p.kind == theia_zone::paths::PathKind::Road),
        zone.paths
            .iter()
            .any(|p| p.kind == theia_zone::paths::PathKind::Stream),
    ];
    let painted = zone.terrain.as_ref().is_some_and(|p| !p.weights.is_empty());
    let paint_material =
        2 + guide_kinds.iter().filter(|v| **v).count() + if zone.plants.is_empty() { 0 } else { 2 };
    let mut glb = Glb::new(if zone.imported_terrain.is_some() {
        theia_core::coordinates::MAX_LOCAL_METRES as f32 - 1.
    } else {
        1023.
    });
    let mut bodies = vec![];
    let mut pool = vec![];
    for (i, (centre, size)) in terrain::ground_boxes(zone)
        .into_iter()
        .enumerate()
        .filter(|_| imported_ground.is_none())
    {
        glb.add(
            &format!("Ground {i}"),
            Mesh::from(Cuboid::new(size.x, size.y, size.z)),
            Transform::from_translation(centre),
            0,
        )?;
        bodies.push(json!({"kind":"box","center":centre.to_array(),"size":size.to_array(),"rotation":[0,0,0,1]}));
    }
    let mut triangles = imported_ground.map_or_else(Vec::new, |geometry| {
        geometry
            .triangles
            .iter()
            .map(|t| t.map(|i| geometry.positions[i as usize]))
            .collect()
    });
    if let Some(geometry) = terrain::geometry(zone) {
        for triangle in &geometry.triangles {
            triangles.push(triangle.map(|i| geometry.positions[i as usize]));
        }
        glb.add(
            "Height patch",
            terrain::surface_mesh(zone).expect("Terrain mesh"),
            Transform::default(),
            if painted { paint_material } else { 0 },
        )?;
    }
    let mut maximum_cylinder_error = 0_f64;
    for object in &zone.objects {
        let [x, y, z] = object.pose.size.map(|v| v as f32);
        let centre = zone.local(object.pose.position)?;
        let rotation = Quat::from_rotation_y(object.pose.yaw_degrees.to_radians() as f32);
        let transform =
            Transform::from_translation(Vec3::from_array(centre)).with_rotation(rotation);
        let mesh = match object.primitive {
            Primitive::Box => {
                bodies.push(json!({"kind":"box","center":centre,"size":[x,y,z],"rotation":rotation.to_array()}));
                Mesh::from(Cuboid::new(x, y, z))
            }
            Primitive::Sphere => {
                bodies.push(
                    json!({"kind":"capsule","center":centre,"radius":x/2.,"half_segment":[0,0,0]}),
                );
                Mesh::from(Sphere::new(x / 2.))
            }
            Primitive::Cylinder => {
                let segments = cylinder_segments(f64::from(x) / 2.);
                maximum_cylinder_error = maximum_cylinder_error.max(
                    f64::from(x) / 2. * (1. - (std::f64::consts::PI / f64::from(segments)).cos()),
                );
                let mesh = Cylinder::new(x / 2., y).mesh().resolution(segments).build();
                let Some(VertexAttributeValues::Float32x3(vertices)) =
                    mesh.attribute(Mesh::ATTRIBUTE_POSITION)
                else {
                    unreachable!()
                };
                let vertices: Vec<_> = vertices
                    .iter()
                    .map(|p| transform.transform_point(Vec3::from_array(*p)).to_array())
                    .collect();
                let indices: Vec<u32> = mesh.indices().unwrap().iter().map(|i| i as u32).collect();
                let (vertices, triangles) = weld(vertices, indices);
                let index = pool.len();
                pool.push(json!({"vertices":vertices,"indices":triangles}));
                bodies.push(json!({"kind":"mesh","mesh":index,"affine":[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1],"convex":true}));
                mesh
            }
        };
        glb.add(&object.name, mesh, transform, 1)?;
    }
    for path in zone
        .paths
        .iter()
        .filter(|p| p.kind != theia_zone::paths::PathKind::Patrol)
    {
        let material = if path.kind == theia_zone::paths::PathKind::Road {
            2
        } else {
            2 + usize::from(guide_kinds[0])
        };
        glb.add(
            &path.name,
            paths::ribbon(zone, path),
            Transform::default(),
            material,
        )?;
    }
    let plant_material = 2 + guide_kinds.iter().filter(|v| **v).count();
    for plant in &zone.plants {
        for (index, transform) in vegetation::parts(zone, plant) {
            glb.add(
                &plant.name,
                vegetation::mesh(index),
                transform,
                plant_material + index,
            )?;
        }
    }
    let visual_triangles = glb.triangles;
    let visual = glb.finish(guide_kinds, !zone.plants.is_empty(), painted)?;
    let profile = json!({"schema":4,"source_origin":[0,0,0],"bounds":[[-512,-512],[512,512]],"spawns":[zone.local(zone.spawn)?],
        "visual_sha256":sha256(&visual),"triangles":triangles,"static_shapes":{"meshes":pool,"objects":bodies}});
    let report = json!({"schema":1,"zone_name":zone.name,"authoring_origin":zone.origin,"visual_triangles":visual_triangles,"guide_paths":zone.paths.iter().filter(|p| p.kind != theia_zone::paths::PathKind::Patrol).count(),"authoring_markers":zone.markers.len(),"greybox_plants":zone.plants.len(),"painted_terrain":painted,"terrain_sample_metres":zone.terrain.as_ref().map(|p|p.sample_metres()),
        "maximum_cylinder_radial_error_metres":maximum_cylinder_error,"collision_weld_tolerance_metres":0.0001,"scope":"existing bounded GLB/schema-4 content; requires authority admission; default game world unchanged"});
    Ok((visual, profile, report))
}
pub(super) fn publish(
    zone: &Zone,
    path: &Path,
    content_id: &str,
    revision: u32,
) -> Result<Value, String> {
    publish_in(
        zone,
        path,
        content_id,
        revision,
        &bevy_sprinkles_editor::io::data_dir(),
    )
}
fn publish_in(
    zone: &Zone,
    path: &Path,
    content_id: &str,
    revision: u32,
    library: &Path,
) -> Result<Value, String> {
    publish_combined(zone, path, content_id, revision, library, None, None)
}

pub(super) fn publish_with_gameplay(
    zone: &Zone,
    path: &Path,
    content_id: &str,
    revision: u32,
    template: Option<&Path>,
) -> Result<Value, String> {
    publish_combined(
        zone,
        path,
        content_id,
        revision,
        &bevy_sprinkles_editor::io::data_dir(),
        template,
        None,
    )
}

pub(super) fn publish_with_assets(
    zone: &Zone,
    path: &Path,
    content_id: &str,
    revision: u32,
    template: Option<&Path>,
    scenery: &scenery_library::Library,
) -> Result<Value, String> {
    if zone.scenery.is_empty() {
        return publish_with_gameplay(zone, path, content_id, revision, template);
    }
    publish_combined(
        zone,
        path,
        content_id,
        revision,
        &bevy_sprinkles_editor::io::data_dir(),
        template,
        Some(scenery),
    )
}

fn publish_combined(
    zone: &Zone,
    path: &Path,
    content_id: &str,
    revision: u32,
    library: &Path,
    template: Option<&Path>,
    scenery: Option<&scenery_library::Library>,
) -> Result<Value, String> {
    if path.exists() {
        return Err("Export requires a new output directory".into());
    }
    zone.validate()?;
    let original_zone = zone;
    let imported = zone
        .imported_terrain
        .as_ref()
        .map(|_| crate::imported_export::Prepared::new(zone))
        .transpose()?;
    let zone = imported.as_ref().map_or(zone, |p| &p.zone);
    let ground = imported.as_ref().map(|p| &p.ground);
    let gameplay = template
        .map(|path| crate::gameplay_export::Draft::prepare(zone, path, content_id, revision))
        .transpose()?;
    let particle = if zone.particles.is_empty() {
        None
    } else {
        Some(crate::particle_export::draft(zone, library)?)
    };
    // Styled terrain uses painted roads. Keep guides in the saved draft and
    // gameplay preparation while omitting the flat greybox road ribbons.
    let styled_roads = original_zone
        .imported_terrain
        .as_ref()
        .is_some_and(|source| source.style.is_some())
        && zone
            .paths
            .iter()
            .any(|path| path.kind == theia_zone::paths::PathKind::Road);
    let visual_zone = if styled_roads {
        let mut draft = zone.clone();
        draft
            .paths
            .retain(|path| path.kind != theia_zone::paths::PathKind::Road);
        std::borrow::Cow::Owned(draft)
    } else {
        std::borrow::Cow::Borrowed(zone)
    };
    let (visual, mut profile, mut report) = if let Some(scenery) = scenery {
        scenery_export::geometry_with_ground(&visual_zone, gameplay.is_some(), scenery, ground)?
    } else {
        geometry_with_ground(&visual_zone, gameplay.is_some(), ground)?
    };
    if imported.as_ref().is_some_and(|p| p.regional) {
        profile["regional"] = json!(true);
        let limits = visual_zone.bounds();
        // Keep the previous regional envelope byte-identical when republishing
        // the seven-zone crop. Larger heightfields need the continental frame.
        let extent = if [0, 2]
            .into_iter()
            .any(|i| limits[1][i] - limits[0][i] > 8192.)
        {
            theia_core::coordinates::MAX_LOCAL_METRES - 2.
        } else {
            4094.
        };
        let bounds = [0, 1].map(|side| {
            [0, 2].map(|axis| {
                let value = limits[side][axis].clamp(1., theia_network::procedural::SIDE - 1.)
                    - visual_zone.origin[axis];
                value.clamp(-extent, extent)
            })
        });
        profile["bounds"] = json!(bounds);
    }
    let profile = serde_json::to_vec(&profile).map_err(|e| e.to_string())?;
    // Run the actual headless runtime decoder/spawn validator before writing.
    let terrain = Terrain::decode(&profile)
        .map_err(|e| e.to_string())?
        .into_world();
    if !terrain.has_spawns() {
        return Err("Export needs a valid capsule spawn".into());
    }
    let contact = gameplay.as_ref().and_then(|draft| draft.contact.clone());
    let contacts = gameplay
        .as_ref()
        .map_or_else(Vec::new, |draft| draft.contacts.clone());
    report["npc_contacts"] = serde_json::to_value(&contacts).map_err(|e| e.to_string())?;
    report["npc_contact"] = serde_json::to_value(&contact).map_err(|e| e.to_string())?;
    for contact in contact
        .iter()
        .chain(contacts.iter())
        .filter(|_| imported.is_none())
    {
        contact
            .validate(
                theia_core::coordinates::GlobalPosition::new(zone.origin)
                    .ok_or("Invalid contact origin")?,
                &terrain.physics,
            )
            .map_err(|e| e.to_string())?;
    }
    let mut manifest = json!({"schema":1,"content_id":content_id,"revision":revision,"collision_schema":4,
        "collision_bytes":profile.len(),"collision_sha256":sha256(&profile),"visual_bytes":visual.len(),"visual_sha256":sha256(&visual)});
    if let Some((summary, draft)) = &particle {
        manifest["schema"] = json!(4);
        manifest["particle_bytes"] = json!(draft.catalog.len());
        manifest["particle_sha256"] = json!(sha256(&draft.catalog));
        report["particles"] = json!({"placements": zone.particles.len(), "effects": draft.effects.len(),
            "texture_variants": draft.textures.len(), "source_textures": summary.textures,
            "particle_slots": summary.particle_slots, "vertices": summary.vertices,
            "client_playback": "bounded monolithic worlds; runtime playback qualified separately"});
    }
    let manifest = serde_json::to_vec_pretty(&manifest).map_err(|e| e.to_string())?;
    let checked = Manifest::decode(&manifest).map_err(|e| e.to_string())?;
    if let Some((_, draft)) = &particle {
        checked
            .verify_particle_catalog(&draft.catalog)
            .map_err(|e| e.to_string())?;
    }
    report["identity"] = json!(checked.identity());
    report["content_id"] = json!(content_id);
    report["revision"] = json!(revision);
    let parent = path
        .parent()
        .filter(|p| !p.as_os_str().is_empty())
        .unwrap_or(Path::new("."));
    fs::create_dir_all(parent).map_err(|e| e.to_string())?;
    let nonce = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map_err(|e| e.to_string())?
        .as_nanos();
    let stage = parent.join(format!(".zone-export-{}-{nonce}", std::process::id()));
    fs::create_dir(&stage).map_err(|e| e.to_string())?;
    let mut destination_created = false;
    let result: Result<(), String> = (|| {
        if let Some(gameplay) = &gameplay {
            let checked = gameplay.write(&stage.join("gameplay"))?;
            report["gameplay"] = serde_json::to_value(checked).map_err(|e| e.to_string())?;
            report["quest_areas"] = json!(zone.quest_areas.len());
        }
        if let Some((_, draft)) = &particle {
            let root = stage.join("particles");
            let effects = root.join("effects");
            let textures = root.join("textures");
            fs::create_dir_all(&effects).map_err(|e| e.to_string())?;
            fs::create_dir_all(&textures).map_err(|e| e.to_string())?;
            for (name, bytes) in &draft.effects {
                fs::write(effects.join(name), bytes).map_err(|e| e.to_string())?;
            }
            for (name, bytes) in &draft.textures {
                fs::write(textures.join(name), bytes).map_err(|e| e.to_string())?;
            }
            fs::write(root.join("catalog.json"), &draft.catalog).map_err(|e| e.to_string())?;
            let catalog = checked
                .verify_particle_catalog(&draft.catalog)
                .map_err(|e| e.to_string())?;
            catalog.read_effects(&effects).map_err(|e| e.to_string())?;
            catalog
                .read_textures(&textures)
                .map_err(|e| e.to_string())?;
        }
        fs::write(stage.join("terrain.glb"), visual).map_err(|e| e.to_string())?;
        fs::write(stage.join("terrain.json"), profile).map_err(|e| e.to_string())?;
        fs::write(stage.join("world.manifest.json"), manifest).map_err(|e| e.to_string())?;
        original_zone.save(&stage.join("authoring.zone.json"))?;
        if let Some(imported) = &imported {
            imported.write(&stage)?;
            if let Some(source) = &original_zone.imported_terrain {
                let model = scenery
                    .and_then(|library| {
                        library.assets.get(theia_zone::terrain_surface::GRASS_ASSET)
                    })
                    .map(scenery_library::Asset::data)
                    .transpose()?;
                theia_zone::terrain_surface::bake(
                    source,
                    &stage.join("heightfield"),
                    model.as_deref(),
                )?;
            }
        }
        let anchor = theia_network::authored_world::Anchor {
            schema: if imported.is_some() {
                4
            } else if !contacts.is_empty() {
                3
            } else if contact.is_some() {
                2
            } else {
                1
            },
            origin: zone.origin,
            world_identity: checked.identity(),
            contact: contact.clone(),
            contacts: contacts.clone(),
            imported: imported.as_ref().map(|p| p.binding()),
        };
        let formatted = serde_json::to_vec_pretty(&anchor).map_err(|e| e.to_string())?;
        let anchor_bytes = if formatted.len() > theia_network::authored_world::MAX_ANCHOR_BYTES {
            serde_json::to_vec(&anchor).map_err(|e| e.to_string())?
        } else {
            formatted
        };
        fs::write(
            stage.join(theia_network::authored_world::ANCHOR_FILE),
            anchor_bytes,
        )
        .map_err(|e| e.to_string())?;
        if imported.is_some() {
            theia_network::authored_world::Store::open(&stage).map_err(|e| e.to_string())?;
            report["imported_ground"] = json!({"full_streamed_terrain":true,"terrain_unchanged":true,"ground_snapshot_visual":false});
            if let Some(style) = original_zone
                .imported_terrain
                .as_ref()
                .and_then(|t| t.style)
            {
                report["terrain_style"] = json!(style);
            }
        }
        report["patrol_route_requests"] = crate::patrol_export::write(zone, &stage)?;
        fs::write(
            stage.join("export.json"),
            serde_json::to_vec_pretty(&report).unwrap(),
        )
        .map_err(|e| e.to_string())?;
        let loaded = Terrain::load(&stage.join("terrain.json")).map_err(|e| e.to_string())?;
        if particle.is_some() {
            // Particle catalog/visual binding was checked above. The legacy
            // terrain verifier still refuses packages with dependencies.
            terrain
                .verify_visual(&stage.join("terrain.glb"))
                .map_err(|e| e.to_string())?;
        } else {
            loaded
                .verify_visual(&stage.join("terrain.glb"))
                .map_err(|e| e.to_string())?;
        }
        // Atomic directory reservation refuses a racing/existing destination.
        // Move verified artifacts first and publish the required manifest last.
        fs::create_dir(path).map_err(|e| e.to_string())?;
        destination_created = true;
        if imported.is_some() {
            fs::rename(stage.join("heightfield"), path.join("heightfield"))
                .map_err(|e| e.to_string())?;
        }
        if gameplay.is_some() {
            fs::rename(stage.join("gameplay"), path.join("gameplay")).map_err(|e| e.to_string())?;
        }
        if stage.join("navigation-requests").exists() {
            fs::rename(
                stage.join("navigation-requests"),
                path.join("navigation-requests"),
            )
            .map_err(|e| e.to_string())?;
        }
        if particle.is_some() {
            fs::rename(stage.join("particles"), path.join("particles"))
                .map_err(|e| e.to_string())?;
        }
        for name in [
            "terrain.glb",
            "terrain.json",
            "authoring.zone.json",
            theia_network::authored_world::ANCHOR_FILE,
            "export.json",
            "world.manifest.json",
        ] {
            fs::rename(stage.join(name), path.join(name)).map_err(|e| e.to_string())?;
        }
        let _ = fs::remove_dir(&stage);
        Ok(())
    })();
    if result.is_err() {
        let _ = fs::remove_dir_all(&stage);
        if destination_created {
            let _ = fs::remove_dir_all(path);
        }
    }
    result?;
    Ok(report)
}

#[cfg(test)]
mod tests {
    use super::*;

    use std::{
        path::PathBuf,
        sync::atomic::{AtomicU64, Ordering},
        time::Duration,
    };
    use theia_network::{client::State, renet_runtime as runtime, simulation::World, wire::Intent};
    use tokio::sync::watch;
    #[test]
    fn expanded_valley_export_retains_surface_across_the_full_512_metre_patch() {
        let folder = Folder::new();
        let mut editor = theia_zone::Editor::new(Zone {
            origin: [8192., 0., 8192.],
            spawn: [8192., 0.1, 8192.],
            ..default()
        })
        .unwrap();
        editor
            .execute(theia_zone::Command::Apply {
                expected_revision: 0,
                edits: vec![theia_zone::Edit::CreateStarterValley],
            })
            .unwrap();
        let zone = editor.zone();
        let path = folder.0.join("valley");
        publish(zone, &path, "theia.test.valley", 1).unwrap();
        let loaded = Terrain::load(&path.join("terrain.json")).unwrap();
        let patch = zone.terrain.as_ref().unwrap();
        for z in (-256..256).step_by(8) {
            for x in (-256..256).step_by(8) {
                let p = [x as f32 + 1.25, z as f32 + 2.5];
                let source = patch
                    .height(8192. + f64::from(p[0]), 8192. + f64::from(p[1]))
                    .unwrap()
                    .unwrap();
                assert!(
                    (loaded.height(p).unwrap() - source).abs() < 0.0001,
                    "surface changed at {p:?}"
                );
            }
        }
        let store = theia_network::authored_world::Store::open(&path).unwrap();
        assert_eq!(store.origin().metres(), zone.origin);
        assert_eq!(
            fs::read(path.join("authoring.zone.json")).unwrap(),
            serde_json::to_vec_pretty(zone).unwrap()
        );
    }
    #[test]
    fn scenery_export_shares_visuals_retains_document_and_refuses_unresolved_assets() {
        let folder = Folder::new();
        let path = folder.0.join("published");
        let mut source = Glb::new(1023.);
        source
            .add(
                "Cube",
                Mesh::from(Cuboid::new(1., 1., 1.)),
                Transform::default(),
                1,
            )
            .unwrap();
        let bytes = source.finish([false; 2], false, false).unwrap();
        let hash: String = sha256(&bytes).iter().map(|b| format!("{b:02x}")).collect();
        let id = "theia.test.scenery.cube";
        let entry = scenery_library::Entry {
            id: id.into(),
            name: "Cube".into(),
            category: "Tests".into(),
            file: format!("{hash}.glb"),
            bytes: bytes.len(),
            sha256: hash,
            bounds: [[-0.5; 3], [0.5; 3]],
            triangles: 12,
            source: json!({}),
            collision: Some(scenery_collision::Binding::Decorative),
        };
        let mut library = scenery_library::Library::default();
        library.assets.insert(
            id.into(),
            scenery_library::Asset {
                entry,
                payload: scenery_library::Payload::Snapshot(std::sync::Arc::new(bytes)),
                collision: None,
            },
        );
        let mut zone = Zone {
            schema: 10,
            origin: [8000., 0., 8000.],
            spawn: [8000., 0.1, 8000.],
            ..default()
        };
        zone.scenery = (1..=2)
            .map(|i| theia_zone::scenery::SceneryPlacement {
                id: i,
                name: format!("Cube {i}"),
                asset: id.into(),
                position: [8000. + i as f64 * 4., 0.5, 8000.],
                yaw_degrees: 30.,
                scale: 1.,
            })
            .collect();
        let error = publish_with_assets(
            &zone,
            &path,
            "theia.test.scenery",
            1,
            None,
            &scenery_library::Library::default(),
        )
        .unwrap_err();
        assert!(error.contains("Missing scenery asset"));
        assert!(!path.exists());
        let report =
            publish_with_assets(&zone, &path, "theia.test.scenery", 1, None, &library).unwrap();
        assert_eq!(report["scenery"]["unique_visuals"], 1);
        assert_eq!(report["scenery"]["decorative_instances"], 2);
        assert_eq!(report["scenery"]["solid_instances"], 0);
        assert_eq!(Zone::load(&path.join("authoring.zone.json")).unwrap(), zone);
        let output = fs::read(path.join("terrain.glb")).unwrap();
        let admitted = theia_network::authored_world::Store::open(&path).unwrap();
        assert_eq!(admitted.origin().metres(), zone.origin);
        assert_eq!(admitted.visual().as_slice(), output.as_slice());
        let document = scenery_glb::Glb::read(&output).unwrap().document;
        assert_eq!(document["nodes"].as_array().unwrap().len(), 3);
        assert_eq!(document["meshes"].as_array().unwrap().len(), 2);
        assert_eq!(document["nodes"][1]["mesh"], document["nodes"][2]["mesh"]);
        let before = fs::read(path.join("world.manifest.json")).unwrap();
        assert!(
            publish_with_assets(&zone, &path, "theia.test.scenery", 2, None, &library).is_err()
        );
        assert_eq!(before, fs::read(path.join("world.manifest.json")).unwrap());
    }
    static NEXT: AtomicU64 = AtomicU64::new(0);
    struct Folder(PathBuf);
    impl Folder {
        fn new() -> Self {
            let p = std::env::temp_dir().join(format!(
                "theia-zone-export-{}-{}",
                std::process::id(),
                NEXT.fetch_add(1, Ordering::Relaxed)
            ));
            fs::create_dir(&p).unwrap();
            Self(p)
        }
    }
    impl Drop for Folder {
        fn drop(&mut self) {
            let _ = fs::remove_dir_all(&self.0);
        }
    }
    fn fixture() -> Zone {
        let mut editor = Editor::new(Zone::default()).unwrap();
        for line in include_str!("../../../content/zones/greybox.commands.jsonl").lines() {
            editor.execute(serde_json::from_str(line).unwrap()).unwrap();
        }
        editor.zone().clone()
    }
    #[test]
    fn particle_chunk_export_refuses_empty_and_nested_output_without_touching_source() {
        let folder = Folder::new();
        let chunks = folder.0.join("chunks");
        fs::create_dir(&chunks).unwrap();
        let mut zone = fixture();
        assert!(
            publish_particles_to_chunks_in(
                &zone,
                &chunks,
                &folder.0.join("output"),
                &folder.0,
                false
            )
            .is_err()
        );
        zone.particles
            .push(theia_zone::particles::ParticlePlacement {
                id: 10000,
                name: "Fire".into(),
                effect: "vfx.fire".into(),
                position: zone.spawn,
                yaw_degrees: 0.,
                scale: 1.,
            });
        assert!(
            publish_particles_to_chunks_in(
                &zone,
                &chunks,
                &chunks.join("nested"),
                &folder.0,
                false
            )
            .is_err()
        );
        assert_eq!(fs::read_dir(&chunks).unwrap().count(), 0);
    }
    #[test]
    fn particle_export_publishes_manifest_bound_files_and_rejects_missing_effects() {
        let folder = Folder::new();
        let mut zone = fixture();
        zone.origin = [8192., 0., 8192.];
        for axis in [0, 2] {
            zone.spawn[axis] += 8192.;
            for object in &mut zone.objects {
                object.pose.position[axis] += 8192.;
            }
        }
        zone.schema = 8;
        zone.particles
            .push(theia_zone::particles::ParticlePlacement {
                id: 10000,
                name: "Fire".into(),
                effect: "vfx.fire".into(),
                position: zone.spawn,
                yaw_degrees: 0.,
                scale: 1.,
            });
        let library = folder.0.join("library-root");
        fs::create_dir_all(library.join("library")).unwrap();
        let path = folder.0.join("world-with-particles");
        assert!(publish_in(&zone, &path, "theia.test.particles", 1, &library).is_err());
        assert!(!path.exists());
        let png = include_bytes!("../../../crates/network/tests/fixtures/shared-image.png");
        let source = library.join("source.png");
        fs::write(&source, png).unwrap();
        let mut asset = bevy_sprinkles::asset::versions::migrate(include_bytes!(
            "../../../third_party/sprinkles/crates/bevy_sprinkles/tests/fixtures/valid_particle_system.ron"
        )).unwrap().asset;
        let bevy_sprinkles::asset::DrawPassMaterial::Standard(material) =
            &mut asset.emitters[0].draw_pass.material
        else {
            unreachable!()
        };
        let texture = bevy_sprinkles::TextureRef::Local(source.to_str().unwrap().into());
        material.base_color_texture = Some(texture.clone());
        material.normal_map_texture = Some(texture);
        fs::write(
            library.join("library/vfx.fire.ron"),
            ron::to_string(&asset).unwrap(),
        )
        .unwrap();
        let report = publish_in(&zone, &path, "theia.test.particles", 1, &library).unwrap();
        assert_eq!(report["particles"]["placements"], 1);
        let manifest = Manifest::load_optional(&path.join("world.manifest.json"))
            .unwrap()
            .unwrap();
        let bytes = fs::read(path.join("particles/catalog.json")).unwrap();
        let catalog = manifest.verify_particle_catalog(&bytes).unwrap();
        manifest
            .verify_visual_for_particle_catalog(&path.join("terrain.glb"), &bytes)
            .unwrap();
        assert!(
            manifest
                .verify_visual_for_particle_catalog(&path.join("terrain.glb"), b"wrong")
                .is_err()
        );
        assert_eq!(catalog.placements().len(), 1);
        assert_eq!(catalog.effects().len(), 1);
        assert_eq!(catalog.textures().len(), 2);
        let store = theia_network::authored_world::Store::open(&path).unwrap();
        assert_eq!(store.particles().unwrap().0.placements().len(), 1);
        fs::write(&source, b"changed source").unwrap();
        catalog
            .read_effects(&path.join("particles/effects"))
            .unwrap();
        catalog
            .read_textures(&path.join("particles/textures"))
            .unwrap();
        assert!(
            Terrain::load(&path.join("terrain.json"))
                .unwrap()
                .verify_visual(&path.join("terrain.glb"))
                .is_err(),
            "legacy visual verification must fail closed for particle packages"
        );
        fs::write(
            path.join("particles/effects/effect-vfx.fire.ron"),
            b"changed",
        )
        .unwrap();
        assert!(
            catalog
                .read_effects(&path.join("particles/effects"))
                .is_err()
        );
        assert!(theia_network::authored_world::Store::open(&path).is_err());
    }

    #[test]
    fn exported_primitives_use_existing_admission_and_preserve_source_and_identity() {
        let folder = Folder::new();
        let path = folder.0.join("world");
        let zone = fixture();
        let report = publish(&zone, &path, "theia.test.authored-zone", 1).unwrap();
        assert!(
            report["maximum_cylinder_radial_error_metres"]
                .as_f64()
                .unwrap()
                <= 0.001
        );
        assert_eq!(Zone::load(&path.join("authoring.zone.json")).unwrap(), zone);
        let loaded = Terrain::load(&path.join("terrain.json")).unwrap();
        loaded.verify_visual(&path.join("terrain.glb")).unwrap();
        assert!(loaded.has_spawns());
        // Exact sphere encoded as zero-length capsule, plus bounded cylinder hull.
        assert!(
            !loaded
                .physics
                .line_clear(Vec3::new(-4., 0.75, 1.), Vec3::new(-4., 0.75, -6.))
        );
        assert!(
            !loaded
                .physics
                .line_clear(Vec3::new(4., 1., 1.), Vec3::new(4., 1., -6.))
        );
        assert!(loaded.physics.ground([0., 0.], 8.).unwrap().0 > 0.29);
        let old = fs::read(path.join("terrain.json")).unwrap();
        assert!(publish(&zone, &path, "theia.test.authored-zone", 2).is_err());
        assert_eq!(fs::read(path.join("terrain.json")).unwrap(), old);
        // Headless runtime still loads the admitted world without GLB I/O.
        fs::remove_file(path.join("terrain.glb")).unwrap();
        assert_eq!(
            Terrain::load(&path.join("terrain.json")).unwrap().identity,
            loaded.identity
        );
    }
    #[test]
    fn cylinder_collision_copy_is_closed_and_export_is_deterministic() {
        let folder = Folder::new();
        let zone = fixture();
        let (_, profile, _) = geometry(&zone, false).unwrap();
        for mesh in profile["static_shapes"]["meshes"].as_array().unwrap() {
            let vertices = mesh["vertices"].as_array().unwrap();
            let mut edges = std::collections::BTreeMap::new();
            let mut used = std::collections::BTreeSet::new();
            let faces = mesh["indices"].as_array().unwrap();
            for face in faces {
                let ids: Vec<_> = face
                    .as_array()
                    .unwrap()
                    .iter()
                    .map(|i| i.as_u64().unwrap())
                    .collect();
                for i in 0..3 {
                    let mut edge = [ids[i], ids[(i + 1) % 3]];
                    edge.sort();
                    *edges.entry(edge).or_insert(0) += 1;
                    used.insert(ids[i]);
                }
            }
            assert_eq!(used.len(), vertices.len());
            assert!(edges.values().all(|&count| count == 2));
            assert_eq!(vertices.len() + faces.len(), edges.len() + 2);
        }
        let first = folder.0.join("first");
        let second = folder.0.join("second");
        let a = publish(&zone, &first, "theia.test.deterministic-zone", 1).unwrap();
        let b = publish(&zone, &second, "theia.test.deterministic-zone", 1).unwrap();
        assert_eq!(a, b);
        for name in ["terrain.glb", "terrain.json", "world.manifest.json"] {
            assert_eq!(
                fs::read(first.join(name)).unwrap(),
                fs::read(second.join(name)).unwrap()
            );
        }
    }
    #[test]
    fn invalid_spawn_metadata_and_large_visual_budget_refuse_before_publication() {
        let folder = Folder::new();
        let path = folder.0.join("world");
        let mut zone = fixture();
        zone.spawn = [0., 0.1, -6.];
        assert!(publish(&zone, &path, "theia.test.authored-zone", 1).is_err());
        assert!(!path.exists());
        zone = fixture();
        assert!(publish(&zone, &path, "INVALID", 0).is_err());
        assert!(!path.exists());
        let sphere = zone
            .objects
            .iter()
            .find(|o| o.primitive == Primitive::Sphere)
            .unwrap()
            .clone();
        zone.objects = (1..=1024)
            .map(|id| Object {
                id,
                ..sphere.clone()
            })
            .collect();
        assert!(
            publish(&zone, &path, "theia.test.authored-zone", 1)
                .unwrap_err()
                .contains("triangle budget")
        );
        assert!(!path.exists());
    }
    #[test]
    fn far_authoring_centimetres_and_depressed_terrain_survive_local_export() {
        let folder = Folder::new();
        for (index, sign) in [-1., 1.].into_iter().enumerate() {
            let origin = [sign * 128_000_000., 0., -sign * 128_000_000.];
            let chunk = theia_core::coordinates::GlobalPosition::new(origin)
                .unwrap()
                .chunk(128)
                .unwrap();
            let mut patch = theia_zone::terrain::HeightPatch::flat([chunk.x, chunk.z]);
            patch.heights[16 * 33 + 16] = -2.;
            let zone = Zone {
                schema: 2,
                origin,
                spawn: [origin[0] + 4., 0.1, origin[2] + 4.],
                terrain: Some(patch),
                objects: vec![Object {
                    id: 1,
                    name: "Far block".into(),
                    primitive: Primitive::Box,
                    pose: Pose {
                        position: [origin[0] + 0.01, 0.5, origin[2] - 2.],
                        size: [1.; 3],
                        yaw_degrees: 0.,
                    },
                }],
                ..Zone::default()
            };
            let path = folder.0.join(format!("world-{index}"));
            publish(&zone, &path, "theia.test.far-zone", 1).unwrap();
            let loaded = Terrain::load(&path.join("terrain.json")).unwrap();
            assert!((loaded.physics.ground([64., 64.], 4.).unwrap().0 + 2.).abs() < 0.0001);
            assert!(loaded.physics.ground([0.01, -2.], 4.).unwrap().0 > 0.99);
            let source = Zone::load(&path.join("authoring.zone.json")).unwrap();
            assert_eq!(source, zone);
            let profile: Value =
                serde_json::from_slice(&fs::read(path.join("terrain.json")).unwrap()).unwrap();
            let centre = profile["static_shapes"]["objects"]
                .as_array()
                .unwrap()
                .last()
                .unwrap()["center"][0]
                .as_f64()
                .unwrap();
            assert!((centre - 0.01).abs() < 0.000001);
        }
    }
    #[test]
    fn fine_terrain_exports_all_samples_and_passes_existing_runtime_admission() {
        let mut zone = fixture();
        zone.schema = 2;
        zone.terrain = Some(theia_zone::terrain::HeightPatch::flat([0, 0]));
        let mut editor = Editor::new(zone).unwrap();
        editor
            .execute(Command::Apply {
                expected_revision: 0,
                edits: vec![
                    Edit::ResampleTerrain {
                        resolution: theia_zone::terrain::Resolution::TwoMetres,
                    },
                    Edit::PaintTerrain {
                        paint: theia_zone::painting::Paint {
                            centre: [64., 64.],
                            radius_metres: 16.,
                            surface: theia_zone::painting::Surface::Dirt,
                            blend: 1.,
                        },
                    },
                ],
            })
            .unwrap();
        let (_, profile, report) = geometry(editor.zone(), false).unwrap();
        assert_eq!(profile["triangles"].as_array().unwrap().len(), 8192);
        assert_eq!(report["terrain_sample_metres"], 2.);
        let folder = Folder::new();
        let destination = folder.0.join("fine");
        publish(editor.zone(), &destination, "theia.test.fine", 1).unwrap();
        assert_eq!(
            Zone::load(&destination.join("authoring.zone.json")).unwrap(),
            *editor.zone()
        );
        let terrain = Terrain::load(&destination.join("terrain.json")).unwrap();
        terrain
            .verify_visual(&destination.join("terrain.glb"))
            .unwrap();
        assert!(terrain.physics.ground([64., 64.], 10.).unwrap().0.abs() < 0.0001);
    }
    #[test]
    fn painted_terrain_exports_linear_vertex_colours_and_preserves_collision() {
        let mut zone = fixture();
        zone.schema = 2;
        zone.terrain = Some(theia_zone::terrain::HeightPatch::flat([0, 0]));
        let (base, profile, _) = geometry(&zone, false).unwrap();
        let mut editor = Editor::new(zone).unwrap();
        editor
            .execute(Command::Apply {
                expected_revision: 0,
                edits: vec![Edit::PaintTerrain {
                    paint: theia_zone::painting::Paint {
                        centre: [64., 64.],
                        radius_metres: 16.,
                        surface: theia_zone::painting::Surface::Dirt,
                        blend: 1.,
                    },
                }],
            })
            .unwrap();
        let (visual, after, report) = geometry(editor.zone(), false).unwrap();
        assert_ne!(visual, base);
        assert_eq!(profile["triangles"], after["triangles"]);
        assert_eq!(profile["static_shapes"], after["static_shapes"]);
        assert_eq!(report["painted_terrain"], true);
        let mesh = terrain::surface_mesh(editor.zone()).unwrap();
        let VertexAttributeValues::Float32x4(colours) =
            mesh.attribute(Mesh::ATTRIBUTE_COLOR).unwrap()
        else {
            panic!("Expected RGBA")
        };
        let expected = Color::srgb(0.38, 0.24, 0.11).to_linear().to_f32_array();
        assert_eq!(colours[16 * 33 + 16], expected);
        let json_size = u32::from_le_bytes(visual[12..16].try_into().unwrap()) as usize;
        let document: Value = serde_json::from_slice(&visual[20..20 + json_size]).unwrap();
        let primitive = document["meshes"]
            .as_array()
            .unwrap()
            .iter()
            .find(|m| m["name"] == "Height patch")
            .unwrap()["primitives"][0]
            .clone();
        let accessor =
            &document["accessors"][primitive["attributes"]["COLOR_0"].as_u64().unwrap() as usize];
        assert_eq!(accessor["count"], 1089);
        assert_eq!(accessor["type"], "VEC4");
        assert_eq!(
            document["materials"][primitive["material"].as_u64().unwrap() as usize]["pbrMetallicRoughness"]
                ["baseColorFactor"],
            json!([1., 1., 1., 1.])
        );
        let folder = Folder::new();
        let destination = folder.0.join("paint");
        publish(editor.zone(), &destination, "theia.test.paint", 1).unwrap();
        assert_eq!(
            Zone::load(&destination.join("authoring.zone.json")).unwrap(),
            *editor.zone()
        );
        Terrain::load(&destination.join("terrain.json"))
            .unwrap()
            .verify_visual(&destination.join("terrain.glb"))
            .unwrap();
    }
    #[test]
    fn greybox_vegetation_exports_standard_visuals_and_unchanged_collision() {
        let mut zone = fixture();
        let (before, profile, report) = geometry(&zone, false).unwrap();
        zone.schema = 5;
        zone.plants = vec![
            theia_zone::vegetation::Plant {
                id: 100,
                name: "Tree".into(),
                kind: theia_zone::vegetation::PlantKind::Tree,
                position: [-4., 0., 6.],
                yaw_degrees: 45.,
                scale: 1.,
            },
            theia_zone::vegetation::Plant {
                id: 101,
                name: "Shrub".into(),
                kind: theia_zone::vegetation::PlantKind::Shrub,
                position: [4., 0., 6.],
                yaw_degrees: 15.,
                scale: 1.5,
            },
        ];
        let (after, after_profile, after_report) = geometry(&zone, false).unwrap();
        assert_ne!(before, after);
        assert_eq!(profile["static_shapes"], after_profile["static_shapes"]);
        assert_eq!(profile["triangles"], after_profile["triangles"]);
        assert_eq!(after_report["greybox_plants"], 2);
        assert!(
            after_report["visual_triangles"].as_u64().unwrap()
                > report["visual_triangles"].as_u64().unwrap()
        );
        let folder = Folder::new();
        let destination = folder.0.join("plants");
        publish(&zone, &destination, "theia.test.plants", 1).unwrap();
        assert_eq!(
            Zone::load(&destination.join("authoring.zone.json")).unwrap(),
            zone
        );
        Terrain::load(&destination.join("terrain.json"))
            .unwrap()
            .verify_visual(&destination.join("terrain.glb"))
            .unwrap();
        // An ellipsoid's outward normal is its implicit-surface gradient.
        // Inspect emitted GLB data rather than reusing the transform expression.
        let mut glb = Glb::new(1023.);
        glb.add(
            "Ellipsoid",
            vegetation::mesh(1),
            Transform::from_scale(Vec3::new(2., 1., 3.)),
            0,
        )
        .unwrap();
        let read = |view: usize| -> Vec<Vec3> {
            let start = glb.views[view]["byteOffset"].as_u64().unwrap() as usize;
            let length = glb.views[view]["byteLength"].as_u64().unwrap() as usize;
            glb.bytes[start..start + length]
                .as_chunks::<12>()
                .0
                .iter()
                .map(|v| {
                    Vec3::new(
                        f32::from_le_bytes(v[0..4].try_into().unwrap()),
                        f32::from_le_bytes(v[4..8].try_into().unwrap()),
                        f32::from_le_bytes(v[8..12].try_into().unwrap()),
                    )
                })
                .collect()
        };
        for (position, normal) in read(0).iter().zip(read(1)) {
            let gradient = Vec3::new(position.x / 4., position.y, position.z / 9.).normalize();
            assert!(normal.dot(gradient) > 0.99999);
        }
    }
    #[test]
    fn markers_preserve_authoring_metadata_without_publishing_gameplay_or_geometry() {
        let mut zone = fixture();
        let (visual, profile, _) = geometry(&zone, false).unwrap();
        zone.schema = 4;
        zone.markers = vec![theia_zone::markers::Marker {
            id: 500,
            name: "Guide".into(),
            kind: theia_zone::markers::MarkerKind::Npc,
            position: [0., 0., 3.],
            yaw_degrees: 45.,
            radius_metres: 1.,
            definition: Some("human.guide".into()),
            npc: None,
        }];
        let (after, after_profile, report) = geometry(&zone, false).unwrap();
        assert_eq!(after, visual);
        assert_eq!(after_profile, profile);
        assert_eq!(report["authoring_markers"], 1);
        let folder = Folder::new();
        let destination = folder.0.join("markers");
        publish(&zone, &destination, "theia.test.markers", 1).unwrap();
        assert_eq!(
            Zone::load(&destination.join("authoring.zone.json")).unwrap(),
            zone
        );
    }
    #[test]
    fn patrol_requests_publish_exact_points_without_changing_world_visuals_or_collision() {
        use theia_zone::paths::{GuidePath, PathKind};
        let mut zone = fixture();
        let (visual, profile, _) = geometry(&zone, false).unwrap();
        zone.schema = 13;
        let points = vec![
            [-3., 0.03, 4.],
            [3., 0.03, 4.],
            [3., 0.03, 8.],
            [-3., 0.03, 4.],
        ];
        zone.paths.push(GuidePath {
            id: 100,
            name: "Grove circuit".into(),
            kind: PathKind::Patrol,
            width_metres: 0.7,
            points: points.clone(),
        });
        let (after, after_profile, report) = geometry(&zone, false).unwrap();
        assert_eq!(visual, after);
        assert_eq!(profile, after_profile);
        assert_eq!(report["guide_paths"], 0);
        let folder = Folder::new();
        let output = folder.0.join("patrol");
        let report = publish(&zone, &output, "theia.test.patrol-requests", 1).unwrap();
        let request = &report["patrol_route_requests"][0];
        assert_eq!(request["navigation_baked"], false);
        let route: theia_network::navigation::Route = serde_json::from_slice(
            &fs::read(output.join(request["file"].as_str().unwrap())).unwrap(),
        )
        .unwrap();
        assert_eq!(route.id, "theia.zone.patrol.100");
        assert_eq!(route.points, points);
        assert_eq!(
            Zone::load(&output.join("authoring.zone.json")).unwrap(),
            zone
        );
        assert!(!output.join("navigation.manifest.json").exists());
    }
    #[test]
    fn guide_ribbons_export_visually_and_never_enter_authoritative_collision() {
        use theia_core::time::TickRate;
        use theia_network::kinematic::{self, Motion};
        use theia_zone::paths::{GuidePath, PathKind};
        let mut zone = fixture();
        let (_, base_profile, base_report) = geometry(&zone, false).unwrap();
        zone.schema = 3;
        zone.paths = vec![
            GuidePath {
                id: 100,
                name: "Road guide".into(),
                kind: PathKind::Road,
                width_metres: 2.,
                points: vec![[-3., 1., 4.], [3., 1., 4.]],
            },
            GuidePath {
                id: 101,
                name: "Stream guide".into(),
                kind: PathKind::Stream,
                width_metres: 2.,
                points: vec![[-3., 1., 2.], [3., 1., 2.]],
            },
        ];
        let (_, profile, report) = geometry(&zone, false).unwrap();
        assert_eq!(report["guide_paths"], 2);
        assert_eq!(
            report["visual_triangles"].as_u64().unwrap(),
            base_report["visual_triangles"].as_u64().unwrap() + 4
        );
        assert_eq!(profile["static_shapes"], base_profile["static_shapes"]);
        assert_eq!(profile["triangles"], base_profile["triangles"]);
        let before = Terrain::decode(&serde_json::to_vec(&base_profile).unwrap()).unwrap();
        let after = Terrain::decode(&serde_json::to_vec(&profile).unwrap()).unwrap();
        assert_eq!(
            before.physics.colliders.len(),
            after.physics.colliders.len()
        );
        assert_ne!(before.identity, after.identity);
        let mut a = before.spawn(0).unwrap();
        let mut b = after.spawn(0).unwrap();
        let mut ma = Motion::default();
        let mut mb = Motion::default();
        for _ in 0..45 {
            let intent = Intent {
                axes: [0, -1000],
                ..default()
            };
            a = kinematic::advance(&before.physics, &mut ma, a, intent, TickRate::Hz30).unwrap();
            b = kinematic::advance(&after.physics, &mut mb, b, intent, TickRate::Hz30).unwrap();
        }
        assert_eq!(a, b);
        assert!(a.metres()[2] < 1.);
        let folder = Folder::new();
        let path = folder.0.join("guides");
        publish(&zone, &path, "theia.test.guides", 1).unwrap();
        assert_eq!(Zone::load(&path.join("authoring.zone.json")).unwrap(), zone);
    }
    async fn until(
        state: &mut watch::Receiver<State>,
        predicate: impl Fn(&State) -> bool,
    ) -> State {
        tokio::time::timeout(Duration::from_secs(6), async {
            loop {
                let current = state.borrow().clone();
                if predicate(&current) {
                    return current;
                }
                state.changed().await.unwrap();
            }
        })
        .await
        .unwrap()
    }
    #[tokio::test]
    async fn exported_zone_admits_two_encrypted_clients_blocks_wall_and_rejects_old_revision() {
        let folder = Folder::new();
        let zone = fixture();
        let old_path = folder.0.join("old");
        publish(&zone, &old_path, "theia.test.net-zone", 1).unwrap();
        let old = Terrain::load(&old_path.join("terrain.json"))
            .unwrap()
            .identity;
        let path = folder.0.join("current");
        publish(&zone, &path, "theia.test.net-zone", 2).unwrap();
        let terrain = Terrain::load(&path.join("terrain.json")).unwrap();
        let expected = terrain.identity;
        fs::remove_file(path.join("terrain.glb")).unwrap();
        let socket = std::net::UdpSocket::bind("127.0.0.1:0").unwrap();
        let address = socket.local_addr().unwrap();
        let tickets = folder.0.join("tickets");
        let transport = runtime::issue_local(socket, &tickets).unwrap();
        let (server_stop, shutdown) = watch::channel(false);
        let server = tokio::spawn(runtime::run_server(
            transport,
            shutdown,
            World::with_terrain(terrain),
        ));
        let mut peers = vec![];
        for index in 1..=2 {
            let bytes = fs::read(tickets.join(format!("client-{index}.token"))).unwrap();
            let (input, intents) = watch::channel(Intent::default());
            let (tx, states) = watch::channel(State::default());
            let (stop, shutdown) = watch::channel(false);
            let worker = tokio::spawn(async move {
                runtime::run_client(address, &bytes, intents, tx, shutdown, expected).await
            });
            peers.push((input, states, stop, worker));
        }
        let state = until(&mut peers[0].1, |s| {
            s.snapshot.as_ref().is_some_and(|s| s.players.len() == 2)
        })
        .await;
        let first = state.id.unwrap();
        let second = until(&mut peers[1].1, |s| {
            s.snapshot.as_ref().is_some_and(|s| s.players.len() == 2)
        })
        .await
        .id
        .unwrap();
        assert_ne!(first, second);
        peers[0].0.send_replace(Intent {
            axes: [0, -1000],
            ..default()
        });
        let walked = until(&mut peers[0].1, |s| {
            s.local_view()
                .ok()
                .and_then(|s| s.snapshot)
                .is_some_and(|s| s.players.iter().any(|p| p.id == first && p.xz[1] < -5.))
        })
        .await;
        peers[0].0.send_replace(Intent::default());
        let own = walked
            .local_view()
            .unwrap()
            .snapshot
            .unwrap()
            .players
            .into_iter()
            .find(|p| p.id == first)
            .unwrap();
        assert!(own.xz[1] > -5.3);
        until(&mut peers[1].1, |s| {
            s.local_view()
                .ok()
                .and_then(|s| s.snapshot)
                .is_some_and(|s| s.players.iter().any(|p| p.id == first && p.xz[1] < -5.))
        })
        .await;
        let (_input, input) = watch::channel(Intent::default());
        let (tx, _state) = watch::channel(State::default());
        let (_stop, shutdown) = watch::channel(false);
        let stale = fs::read(tickets.join("client-3.token")).unwrap();
        let error = tokio::time::timeout(
            Duration::from_secs(6),
            runtime::run_client(address, &stale, input, tx, shutdown, old),
        )
        .await
        .unwrap()
        .unwrap_err();
        assert!(error.to_string().contains("world mismatch"));
        for (_, _, stop, worker) in peers {
            stop.send_replace(true);
            worker.await.unwrap().unwrap();
        }
        server_stop.send_replace(true);
        server.await.unwrap().unwrap();
    }
    #[test]
    fn combined_gameplay_export_retains_source_and_exact_other_roles_and_rejects_missing_links() {
        use theia_network::gameplay_bundle;
        let root = Folder::new();
        let template = Path::new(env!("CARGO_MANIFEST_DIR"))
            .join("../../content/development-gameplay-classic-quest-areas.json");
        let original = gameplay_bundle::snapshot(&template).unwrap();
        let mut zone: Zone = serde_json::from_slice(include_bytes!(
            "../../../content/zones/quest-areas.zone.json"
        ))
        .unwrap();
        zone.quest_areas[0].min[0] += 0.125;
        let output = root.0.join("world");
        let report =
            publish_with_gameplay(&zone, &output, "theia.starter.export", 3, Some(&template))
                .unwrap();
        assert_eq!(report["quest_areas"], 1);
        let published =
            gameplay_bundle::snapshot(&output.join("gameplay/gameplay.manifest.json")).unwrap();
        assert_eq!(published.report().id, "theia.starter.export");
        assert_eq!(published.report().revision, 3);
        for record in &original.report().profiles {
            if record.kind != "quest_areas" {
                assert_eq!(
                    original.profile(&record.kind),
                    published.profile(&record.kind)
                );
            }
        }
        let areas = theia_core::quests::areas::Catalog::from_json(
            published.profile("quest_areas").unwrap(),
        )
        .unwrap();
        assert_eq!(
            areas.areas().next().unwrap().min().metres(),
            zone.quest_areas[0].min
        );
        assert_eq!(
            Zone::load(&output.join("authoring.zone.json")).unwrap(),
            zone
        );
        Terrain::load(&output.join("terrain.json"))
            .unwrap()
            .verify_visual(&output.join("terrain.glb"))
            .unwrap();
        assert_eq!(
            original.report(),
            &gameplay_bundle::validate(&template).unwrap()
        );
        assert!(
            publish_with_gameplay(&zone, &output, "theia.starter.export", 3, Some(&template))
                .is_err()
        );
        assert_eq!(
            published.report(),
            &gameplay_bundle::validate(&output.join("gameplay/gameplay.manifest.json")).unwrap()
        );
        zone.quest_areas[0].definition = "theia.area.wrong".into();
        assert!(
            publish_with_gameplay(
                &zone,
                &root.0.join("invalid"),
                "theia.starter.export",
                3,
                Some(&template)
            )
            .is_err()
        );
        assert!(!root.0.join("invalid").exists());
        // Shared world validation can reject a draft after staging starts.
        zone.origin = [0.; 3];
        zone.spawn = [0., 0.1, 0.];
        zone.quest_areas[0].definition = "theia.dev.area.western-overlook".into();
        zone.quest_areas[0].min = [-32., -4., -32.];
        zone.quest_areas[0].max = [-8., 4., -8.];
        let error = publish_with_gameplay(
            &zone,
            &root.0.join("outside"),
            "theia.starter.export",
            3,
            Some(&template),
        )
        .unwrap_err();
        assert!(error.contains("continental bounds"));
        assert!(!root.0.join("outside").exists());
        assert_eq!(fs::read_dir(&root.0).unwrap().count(), 1);
    }

    #[test]
    fn gameplay_patrol_binding_changes_only_route_and_refuses_ambiguous_assignments() {
        use theia_network::gameplay_bundle;
        use theia_zone::paths::{GuidePath, PathKind};
        let root = Folder::new();
        let template = Path::new(env!("CARGO_MANIFEST_DIR"))
            .join("../../content/development-gameplay-classic-quest-areas.json");
        let original = gameplay_bundle::snapshot(&template).unwrap();
        let mut zone: Zone = serde_json::from_slice(include_bytes!(
            "../../../content/zones/quest-areas.zone.json"
        ))
        .unwrap();
        zone.schema = 13;
        zone.paths.push(GuidePath {
            id: 2000,
            name: "Western patrol".into(),
            kind: PathKind::Patrol,
            width_metres: 0.7,
            points: vec![[8008., 0.03, 8000.], [8016., 0.03, 8000.]],
        });
        let output = root.0.join("world");
        let report = publish_with_gameplay(
            &zone,
            &output,
            "theia.test.patrol-binding",
            1,
            Some(&template),
        )
        .unwrap();
        let published =
            gameplay_bundle::snapshot(&output.join("gameplay/gameplay.manifest.json")).unwrap();
        let mut expected: Value =
            serde_json::from_slice(original.profile("creature").unwrap()).unwrap();
        expected["route"] = json!("theia.zone.patrol.2000");
        let actual: Value = serde_json::from_slice(published.profile("creature").unwrap()).unwrap();
        assert_eq!(actual, expected);
        assert_eq!(report["patrol_route_requests"][0]["id"], actual["route"]);
        for role in &original.report().profiles {
            if role.kind != "creature" && role.kind != "quest_areas" {
                assert_eq!(original.profile(&role.kind), published.profile(&role.kind));
            }
        }
        assert_eq!(
            original.report(),
            &gameplay_bundle::validate(&template).unwrap()
        );
        let mut second = zone.paths[0].clone();
        second.id = 2001;
        zone.paths.push(second);
        let refused = root.0.join("ambiguous");
        assert!(
            publish_with_gameplay(
                &zone,
                &refused,
                "theia.test.patrol-binding",
                1,
                Some(&template)
            )
            .unwrap_err()
            .contains("one authored creature patrol")
        );
        assert!(!refused.exists());
    }

    #[test]
    fn contact_catalogue_export_requires_complete_unique_supported_markers() {
        let root = Folder::new();
        let template = Path::new(env!("CARGO_MANIFEST_DIR"))
            .join("../../content/development-gameplay-valley-contacts.json");
        let mut zone: Zone = serde_json::from_slice(include_bytes!(
            "../../../content/zones/quest-areas.zone.json"
        ))
        .unwrap();
        for (index, npc) in ["theia.dev.guide", "theia.dev.steward"]
            .into_iter()
            .enumerate()
        {
            zone.markers.push(theia_zone::markers::Marker {
                id: index as u64 + 2,
                name: npc.into(),
                kind: theia_zone::markers::MarkerKind::Npc,
                position: [8002. + index as f64 * 2., 0.03, 8000.],
                yaw_degrees: 0.,
                radius_metres: 1.,
                definition: Some(npc.into()),
                npc: None,
            });
        }
        let output = root.0.join("contacts");
        let report =
            publish_with_gameplay(&zone, &output, "theia.test.contacts", 1, Some(&template))
                .unwrap();
        assert!(report["npc_contact"].is_null());
        assert_eq!(report["npc_contacts"].as_array().unwrap().len(), 2);
        let store =
            std::sync::Arc::new(theia_network::authored_world::Store::open(&output).unwrap());
        let bundle = theia_network::gameplay_bundle::snapshot(
            &output.join("gameplay/gameplay.manifest.json"),
        )
        .unwrap();
        let profile =
            theia_network::dialogue::Profile::from_content(bundle.profile("dialogue").unwrap())
                .unwrap();
        let placements = profile
            .placements(
                "authored",
                &theia_network::procedural::Source::Authored(store),
            )
            .unwrap();
        assert_eq!(placements.len(), 2);
        assert_eq!(
            Zone::load(&output.join("authoring.zone.json")).unwrap(),
            zone
        );
        for mode in 0..4 {
            let mut invalid = zone.clone();
            match mode {
                0 => {
                    invalid.markers.pop();
                }
                1 => {
                    invalid.markers[1].definition = invalid.markers[0].definition.clone();
                }
                2 => {
                    invalid.markers[1].definition = Some("unknown.contact".into());
                }
                _ => invalid.markers[1].position[1] = 100.,
            }
            let output = root.0.join(format!("bad-contacts-{mode}"));
            assert!(
                publish_with_gameplay(&invalid, &output, "theia.test.contacts", 1, Some(&template))
                    .is_err()
            );
            assert!(!output.exists());
        }
    }
    #[test]
    fn bound_npc_exports_verified_position_and_profile_and_refuses_unusable_bindings() {
        use theia_network::{
            authored_world::Store,
            dialogue::{Placement, Profile},
            procedural::Source,
        };
        let root = Folder::new();
        let template = Path::new(env!("CARGO_MANIFEST_DIR"))
            .join("../../content/development-gameplay-classic-quest-areas.json");
        let mut zone: Zone = serde_json::from_slice(include_bytes!(
            "../../../content/zones/quest-areas.zone.json"
        ))
        .unwrap();
        zone.markers.push(theia_zone::markers::Marker {
            id: 2,
            name: "Village guide".into(),
            kind: theia_zone::markers::MarkerKind::Npc,
            position: [8002., 0.03, 8000.],
            yaw_degrees: 0.,
            radius_metres: 1.,
            definition: Some("theia.dev.guide".into()),
            npc: None,
        });
        let before = zone.clone();
        let output = root.0.join("bound");
        let report =
            publish_with_gameplay(&zone, &output, "theia.test.npc", 1, Some(&template)).unwrap();
        assert_eq!(report["npc_contact"]["feet"], json!([8002., 0.03, 8000.]));
        let store = std::sync::Arc::new(Store::open(&output).unwrap());
        let bundle = theia_network::gameplay_bundle::snapshot(
            &output.join("gameplay/gameplay.manifest.json"),
        )
        .unwrap();
        let profile = Profile::from_json(bundle.profile("dialogue").unwrap()).unwrap();
        let placement = Placement::resolve("authored", &Source::Authored(store), &profile).unwrap();
        assert_eq!(
            placement.focus().unwrap().metres(),
            zone.markers[0].position
        );
        assert_eq!(
            Zone::load(&output.join("authoring.zone.json")).unwrap(),
            before
        );
        assert_eq!(zone, before);
        for (index, mut candidate) in [zone.clone(), zone.clone(), zone.clone(), zone.clone()]
            .into_iter()
            .enumerate()
        {
            match index {
                0 => candidate.markers[0].definition = Some("theia.unknown.contact".into()),
                1 => candidate.markers[0].position[1] = 100.,
                // The enclosing runtime wall must be checked before publication.
                2 => candidate.markers[0].position[0] = zone.origin[0] + 511.9,
                _ => {
                    let mut second = candidate.markers[0].clone();
                    second.id = 3;
                    candidate.markers.push(second);
                }
            }
            let destination = root.0.join(format!("refused-{index}"));
            assert!(
                publish_with_gameplay(
                    &candidate,
                    &destination,
                    "theia.test.npc",
                    1,
                    Some(&template)
                )
                .is_err()
            );
            assert!(!destination.exists());
        }
        assert_eq!(fs::read_dir(&root.0).unwrap().count(), 1);
    }
    #[test]
    fn population_drafts_refuse_export_until_runtime_binding_exists() {
        let mut zone = Zone {
            schema: 14,
            ..Zone::default()
        };
        zone.spawn_groups
            .push(theia_zone::spawn_groups::SpawnGroup {
                id: 50,
                name: "Wolves".into(),
                enabled: true,
                creature: "theia.dev.training-creature".into(),
                model: None,
                volume: theia_core::spawn_volume::PolygonVolume::new(
                    vec![[0., 0.], [8., 0.], [0., 8.]],
                    -2.,
                    8.,
                )
                .unwrap(),
                target_alive: 3,
                respawn_seconds: 30,
                rank: theia_zone::spawn_groups::Rank::Standard,
                roam_radius_metres: 0.,
                patrol_path: None,
                seed: 42,
            });
        zone.validate().unwrap();
        for gameplay in [false, true] {
            assert!(
                geometry(&zone, gameplay)
                    .unwrap_err()
                    .contains("population export")
            );
        }
    }
    #[test]
    fn gameplay_area_drafts_cannot_be_silently_omitted_from_world_export() {
        let mut zone = Zone {
            schema: 9,
            ..Zone::default()
        };
        zone.quest_areas.push(theia_zone::quest_areas::QuestArea {
            id: 50,
            definition: "theia.area.starter".into(),
            name: "Starter area".into(),
            min: [0., 0., 0.],
            max: [8., 8., 8.],
            map_objectives: vec![],
        });
        assert!(
            geometry(&zone, false)
                .unwrap_err()
                .contains("--gameplay-template")
        );
    }
}
