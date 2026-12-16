//! One face photograph of the admitted, rendered player on world entry.
//! Uses the actual visible meshes/materials, then retires its offscreen camera.
use bevy::{
    camera::{RenderTarget, ScalingMode, visibility::RenderLayers},
    prelude::*,
    render::view::screenshot::{Screenshot, ScreenshotCaptured},
};
use theia_core::{appearance::Appearance, identity::EntityKey};
const LAYER: usize = 21;

#[derive(Resource, Default)]
pub(crate) struct Portrait {
    pub(crate) image: Option<Handle<Image>>,
    actor: Option<EntityKey>,
    appearance: Option<Appearance>,
    pending: Option<Pending>,
    captures: u32,
    gpu_ready: bool,
}
struct Pending {
    camera: Entity,
    light: Entity,
    root: Entity,
    target: Handle<Image>,
    layers: Vec<(Entity, Option<RenderLayers>)>,
    centre: Vec3,
    eye_anchor: Option<(Entity, Vec3)>,
    frames: u32,
    requested: bool,
}
pub(crate) fn install(app: &mut App) {
    app.init_resource::<Portrait>().add_systems(Last, tick);
    app.sub_app_mut(bevy::render::RenderApp)
        .add_systems(bevy::render::ExtractSchedule, observe_gpu);
}
fn observe_gpu(
    mut main: ResMut<bevy::render::MainWorld>,
    images: Res<bevy::render::render_asset::RenderAssets<bevy::render::texture::GpuImage>>,
) {
    if let Some(mut portrait) = main.get_resource_mut::<Portrait>() {
        portrait.gpu_ready = portrait
            .image
            .as_ref()
            .is_some_and(|image| images.get(image.id()).is_some());
    }
}
pub(crate) fn entry_ready(world: &World) -> bool {
    if !crate::reference_scene::uses_modular(world) {
        return true;
    }
    world
        .get_resource::<Portrait>()
        .is_some_and(|p| p.image.is_some() && p.gpu_ready && p.pending.is_none())
}
fn retire(world: &mut World, pending: Pending) {
    let _ = world.despawn(pending.camera);
    let _ = world.despawn(pending.light);
    for (entity, layers) in pending.layers {
        if let Ok(mut entity) = world.get_entity_mut(entity) {
            if let Some(layers) = layers {
                entity.insert(layers);
            } else {
                entity.remove::<RenderLayers>();
            }
        }
    }
}
fn tick(world: &mut World) {
    let identity = world
        .get_resource::<crate::network::Network>()
        .filter(|n| n.connected())
        .and_then(|n| {
            crate::combat::ui::unit_frame::owner_identity(&n.state()).map(|a| (a.key, a.appearance))
        });
    world.resource_scope(|world, mut portrait: Mut<Portrait>| {
        let key = identity.map(|v| v.0);
        if portrait.actor != key {
            if let Some(pending) = portrait.pending.take() {
                retire(world, pending);
            }
            portrait.image = None;
            portrait.gpu_ready = false;
            portrait.actor = key;
            portrait.appearance = None;
        }
        let Some((key, appearance)) = identity else {
            return;
        };
        if portrait.image.is_some()
            || !world.contains_resource::<crate::reference_scene::Ready>()
            || !world
                .get_resource::<crate::loading::State>()
                .is_some_and(|s| s.phase != crate::loading::Phase::Failed)
        {
            return;
        }
        if portrait.pending.as_ref().is_some_and(|p| {
            world.get::<GlobalTransform>(p.root).is_none()
                || portrait.appearance != Some(appearance)
        }) {
            let pending = portrait.pending.take().unwrap();
            retire(world, pending);
        }
        if portrait.pending.is_none() {
            let root = world
                .query::<(Entity, &crate::reference_scene::Visual)>()
                .iter(world)
                .find(|(_, v)| {
                    v.kind == 0 && world.get::<crate::movement::LocalPawn>(v.owner).is_some()
                })
                .map(|(e, _)| e);
            let Some(root) = root else {
                return;
            };
            let (root, centre, extent, joint_name) = if let Some(look) = appearance.sidekick() {
                let Some(root) = crate::sidekick_avatar::visible_root(world, root) else {
                    return;
                };
                let race = &theia_core::appearance::sidekick::races()[look.race()];
                let cat = world.resource::<crate::sidekick_lab::model::Catalogue>();
                let Some(race) = cat.races.iter().find(|entry| entry.id == race.id) else {
                    return;
                };
                (root, Vec3::new(0., race.height - 0.12, 0.08), 0.40, "head")
            } else {
                if crate::modular_hero::applied(world, root) != Some(appearance) {
                    return;
                }
                let (centre, extent) = face_frame(appearance.values()[0]);
                (root, centre, extent, "Head")
            };
            let mut entries = vec![root];
            let mut layers = Vec::new();
            let mut i = 0;
            while i < entries.len() {
                let entity = entries[i];
                i += 1;
                if world.get::<Visibility>(entity) == Some(&Visibility::Hidden) {
                    continue;
                }
                if let Some(children) = world.get::<Children>(entity) {
                    entries.extend(children.iter());
                }
                if world.get::<Mesh3d>(entity).is_some() {
                    let original = world.get::<RenderLayers>(entity).cloned();
                    layers.push((entity, original.clone()));
                    world
                        .entity_mut(entity)
                        .insert(original.unwrap_or_default().with(LAYER));
                }
            }
            let eye_anchor = entries.iter().find_map(|entity| {
                let skin = world.get::<bevy::mesh::skinning::SkinnedMesh>(*entity)?;
                let (index, joint) = skin.joints.iter().enumerate().find(|(_, joint)| {
                    world
                        .get::<Name>(**joint)
                        .is_some_and(|name| name.as_str() == joint_name)
                })?;
                let bindposes = world
                    .get_resource::<Assets<bevy::mesh::skinning::SkinnedMeshInverseBindposes>>()?
                    .get(&skin.inverse_bindposes)?;
                Some((*joint, bindposes.get(index)?.transform_point3(centre)))
            });
            let target = world
                .resource_mut::<Assets<Image>>()
                .add(Image::new_target_texture(
                    256,
                    256,
                    bevy::render::render_resource::TextureFormat::Bgra8UnormSrgb,
                    None,
                ));
            let camera = world
                .spawn((
                    crate::frontend::PreviewCamera,
                    Camera3d::default(),
                    Camera {
                        order: -4,
                        clear_color: ClearColorConfig::Custom(Color::srgb(0.035, 0.045, 0.065)),
                        ..default()
                    },
                    RenderTarget::Image(target.clone().into()),
                    RenderLayers::layer(LAYER),
                    Projection::Orthographic(OrthographicProjection {
                        scaling_mode: ScalingMode::FixedVertical {
                            viewport_height: extent,
                        },
                        ..OrthographicProjection::default_3d()
                    }),
                    AmbientLight {
                        brightness: 220.,
                        ..default()
                    },
                    bevy::core_pipeline::tonemapping::Tonemapping::ReinhardLuminance,
                    Transform::default(),
                ))
                .id();
            let light = world
                .spawn((
                    RenderLayers::layer(LAYER),
                    DirectionalLight {
                        illuminance: 16000.,
                        shadow_maps_enabled: false,
                        ..default()
                    },
                    Transform::default(),
                ))
                .id();
            portrait.pending = Some(Pending {
                camera,
                light,
                root,
                target,
                layers,
                centre,
                eye_anchor,
                frames: 0,
                requested: false,
            });
            portrait.appearance = Some(appearance);
        }
        let pending = portrait.pending.as_mut().unwrap();
        let Some(root) = world.get::<GlobalTransform>(pending.root).copied() else {
            return;
        };
        let centre = pending
            .eye_anchor
            .and_then(|(joint, point)| {
                world
                    .get::<GlobalTransform>(joint)
                    .map(|t| t.transform_point(point))
            })
            .unwrap_or_else(|| root.transform_point(pending.centre));
        let position = centre + root.affine().transform_vector3(Vec3::new(0.1, 0.03, 3.));
        let camera_transform = Transform::from_translation(position).looking_at(centre, Vec3::Y);
        world
            .entity_mut(pending.camera)
            .insert((camera_transform, GlobalTransform::from(camera_transform)));
        let light_transform = Transform::from_translation(
            centre + root.affine().transform_vector3(Vec3::new(3., 4., 5.)),
        )
        .looking_at(centre, Vec3::Y);
        world
            .entity_mut(pending.light)
            .insert((light_transform, GlobalTransform::from(light_transform)));
        pending.frames = if world
            .resource::<crate::capture_ready::CaptureReady>()
            .ready()
        {
            pending.frames + 1
        } else {
            0
        };
        if pending.frames >= 8 && !pending.requested {
            pending.requested = true;
            let requested_camera = pending.camera;
            world
                .spawn(Screenshot::image(pending.target.clone()))
                .observe(
                    move |event: On<ScreenshotCaptured>,
                          mut portrait: ResMut<Portrait>,
                          mut images: ResMut<Assets<Image>>,
                          mut cameras: Query<&mut Camera>| {
                        if portrait.actor != Some(key)
                            || portrait
                                .pending
                                .as_ref()
                                .is_none_or(|p| p.camera != requested_camera)
                        {
                            return;
                        }
                        // Keep a CPU-backed immutable snapshot, independent of later motion and gear.
                        let mut snapshot = event.image.clone();
                        snapshot.asset_usage = bevy::asset::RenderAssetUsages::MAIN_WORLD
                            | bevy::asset::RenderAssetUsages::RENDER_WORLD;
                        portrait.image = Some(images.add(snapshot));
                        portrait.captures += 1;
                        if let Some(pending) = &portrait.pending
                            && let Ok(mut camera) = cameras.get_mut(pending.camera)
                        {
                            camera.is_active = false;
                        }
                        if let Some(folder) = std::env::var_os("THEIA_WORLD_INPUT_OS_QUALIFY") {
                            let path = std::path::PathBuf::from(folder).join("player-portrait.png");
                            if let Ok(image) = event.image.clone().try_into_dynamic() {
                                let _ = image.save(path);
                            }
                        }
                    },
                );
        }
    });
    // Retire after the asynchronous readback, preserving the snapshot handle for the HUD.
    let pending = {
        let mut p = world.resource_mut::<Portrait>();
        if p.image.is_some() {
            p.pending.take()
        } else {
            None
        }
    };
    if let Some(pending) = pending {
        retire(world, pending);
    }
}
fn face_frame(body: u8) -> (Vec3, f32) {
    // Eye-region vertices measured from the owned male/female base heads. Framing
    // never expands for hair, helmets or attachments: those are cropped by the target.
    (
        if body == 1 {
            Vec3::new(0., 1.6592, 0.1073)
        } else {
            Vec3::new(0., 1.6707, 0.1153)
        },
        0.40,
    )
}
pub(crate) fn evidence(world: &mut World) -> serde_json::Value {
    let Some(p) = world.get_resource::<Portrait>() else {
        return serde_json::Value::Null;
    };
    let image = p.image.clone();
    let mut evidence = serde_json::json!({"ready":p.image.is_some() && p.gpu_ready,"gpu_ready":p.gpu_ready,"face_extent":0.40,"captures":p.captures,"appearance":p.appearance,
        "camera_active":p.pending.as_ref().and_then(|p|world.get::<Camera>(p.camera)).is_some_and(|c|c.is_active),"camera_retained":p.pending.is_some(),"hud_uses_snapshot":false});
    let scale = world.resource::<UiScale>().0;
    if let Some((node, transform, picture, style)) = world
        .query_filtered::<(
            &ComputedNode,
            &bevy::ui::UiGlobalTransform,
            &ImageNode,
            &Node,
        ), With<crate::combat::ui::unit_frame::PlayerPortrait>>()
        .iter(world)
        .next()
    {
        let factor = crate::fantasy_ui::window_factor(node, scale);
        let centre = transform.affine().translation * factor;
        let size = node.size() * factor * transform.affine().matrix2.x_axis.length();
        evidence["hud_rect"] = serde_json::json!([
            centre.x - size.x / 2.,
            centre.y - size.y / 2.,
            size.x,
            size.y
        ]);
        evidence["hud_uses_snapshot"] = serde_json::json!(
            image.as_ref() == Some(&picture.image)
                && picture.rect.is_none()
                && style.display != Display::None
        );
    }
    evidence
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn portrait_has_a_fixed_close_eye_crop_for_both_bodies() {
        for body in [0, 1] {
            let (centre, extent) = face_frame(body);
            assert_eq!(extent, 0.4);
            assert!((1.65..1.68).contains(&centre.y));
            assert_eq!(centre.x, 0.);
            // Forehead adornments above 1.9m are outside this crop by design.
            assert!(centre.y + extent / 2. < 1.9);
        }
    }
}
