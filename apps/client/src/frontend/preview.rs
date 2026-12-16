//! Native front-end model uses the same catalogue parts and animation as gameplay.
use super::*;
use bevy::{
    asset::LoadState,
    camera::{RenderTarget, visibility::RenderLayers},
    world_serialization::WorldAssetRoot,
};
const LAYER: usize = 20;
use crate::sidekick_lab::model::Look;

struct SidekickPreview {
    root: Entity,
    look: Look,
    prior: Option<Entity>,
    ready: bool,
}
#[derive(Resource)]
pub(super) struct Preview {
    pub(super) camera: Entity,
    model: Option<Handle<Gltf>>,
    root: Option<Entity>,
    sidekick: Option<SidekickPreview>,
    graph: Option<(Handle<AnimationGraph>, AnimationNodeIndex)>,
    pub(super) ready: bool,
    pub(super) visible: bool,
    settled: u32,
    initialized: bool,
    appearance: Option<Appearance>,
    pub(super) error: Option<String>,
}
impl Preview {
    pub(super) fn sidekick_ready(&self, lab: Option<&crate::sidekick_lab::Lab>) -> bool {
        self.ready
            && lab.is_some_and(|lab| {
                self.sidekick
                    .as_ref()
                    .is_some_and(|view| view.ready && view.look == lab.look)
            })
    }

    fn request(&mut self, appearance: Appearance) {
        if self.appearance != Some(appearance) {
            self.appearance = Some(appearance);
            self.settled = 0;
            self.ready = false;
            self.error = None;
        }
    }
    fn hide(&mut self) {
        self.ready = false;
        self.visible = false;
        self.settled = 0;
    }
    pub(super) fn model_visible(&self, world: &World) -> bool {
        world
            .get::<Camera>(self.camera)
            .is_some_and(|camera| camera.is_active)
            && self
                .sidekick
                .as_ref()
                .and_then(|view| {
                    if view.ready {
                        Some(view.root)
                    } else {
                        view.prior
                    }
                })
                .or(self.root)
                .and_then(|root| world.get::<Visibility>(root))
                .is_some_and(|visibility| *visibility != Visibility::Hidden)
    }
    fn observe_ready(&mut self, model_ready: bool, pipelines_ready: bool) {
        self.settled = if model_ready && pipelines_ready {
            self.settled.saturating_add(1)
        } else {
            0
        };
        // Page/appearance transitions reset this latch. Global renderer work
        // must never blank a character that has already finished loading.
        self.ready |= self.settled >= 8;
        // Keep the previous complete appearance visible during the next load.
        // `ready` still gates Create/Enter for the newly requested appearance.
        self.visible |= self.ready;
    }
}
pub(super) fn setup(commands: &mut Commands, images: &mut Assets<Image>) -> Entity {
    let image = images.add(Image::new_target_texture(
        1,
        1,
        bevy::render::render_resource::TextureFormat::Bgra8UnormSrgb,
        None,
    ));
    let camera = commands
        .spawn((
            PreviewCamera,
            Camera3d::default(),
            Camera {
                order: -3,
                is_active: false,
                clear_color: ClearColorConfig::Custom(Color::NONE),
                ..default()
            },
            RenderTarget::Image(image.into()),
            RenderLayers::layer(LAYER),
            AmbientLight {
                brightness: 220.,
                ..default()
            },
            bevy::core_pipeline::tonemapping::Tonemapping::ReinhardLuminance,
            Transform::from_xyz(0., 1.2, 3.2).looking_at(Vec3::new(0., 0.95, 0.), Vec3::Y),
        ))
        .id();
    commands.spawn((
        RenderLayers::layer(LAYER),
        DirectionalLight {
            illuminance: 16000.,
            shadow_maps_enabled: false,
            ..default()
        },
        Transform::from_xyz(3., 4., 5.).looking_at(Vec3::Y, Vec3::Y),
    ));
    commands.insert_resource(Preview {
        camera,
        model: None,
        root: None,
        sidekick: None,
        graph: None,
        ready: false,
        visible: false,
        settled: 0,
        initialized: false,
        appearance: None,
        error: None,
    });
    camera
}
pub(super) fn tick(world: &mut World) {
    let menu = world.resource::<Menu>();
    let show = menu.preview_visible();
    let (appearance, yaw) = (menu.appearance, menu.yaw);
    let creating = menu.page == Page::Create;
    world.resource_scope(|world, mut preview: Mut<Preview>| {
        if world.get::<Camera>(preview.camera).unwrap().is_active != show {
            world.get_mut::<Camera>(preview.camera).unwrap().is_active = show;
        }
        if !show {
            preview.hide();
            if let Some(root) = preview.root {
                world.entity_mut(root).insert(Visibility::Hidden);
            }
            retire_sidekick(world, &mut preview);
            preview.appearance = None;
            return;
        }
        let mut camera =
            Transform::from_xyz(0., 1.2, 3.2).looking_at(Vec3::new(0., 0.95, 0.), Vec3::Y);
        let result = if creating || appearance.sidekick().is_some() {
            if let Some(root) = preview.root {
                world.entity_mut(root).insert(Visibility::Hidden);
            }
            sidekick_look(world, creating, appearance).and_then(|(look, appearance)| {
                let yaw = if creating {
                    let orbit = world.resource::<crate::sidekick_lab::Orbit>();
                    camera = Transform::from_translation(orbit.target + Vec3::Z * orbit.distance)
                        .looking_at(orbit.target, Vec3::Y);
                    orbit.yaw
                } else {
                    yaw
                };
                preview.request(appearance);
                if creating {
                    world.resource_mut::<Menu>().appearance = appearance;
                }
                prepare_sidekick(world, &mut preview, look, yaw)
            })
        } else {
            retire_sidekick(world, &mut preview);
            preview.request(appearance);
            prepare(world, &mut preview, appearance, yaw)
        };
        world
            .get_mut::<Transform>(preview.camera)
            .unwrap()
            .set_if_neq(camera);
        match result {
            Ok(ready) => {
                let pipelines_ready = world
                    .resource::<crate::capture_ready::CaptureReady>()
                    .ready();
                preview.observe_ready(ready, pipelines_ready);
            }
            Err(error) => {
                if preview.error.as_deref() != Some(&error) {
                    world.resource_mut::<Menu>().message = error.clone();
                    preview.error = Some(error);
                }
                preview.ready = false;
            }
        }
    });
}

fn sidekick_look(
    world: &World,
    creating: bool,
    appearance: Appearance,
) -> Result<(Look, Appearance), String> {
    use crate::sidekick_lab::{Lab, model::Catalogue};
    let cat = world
        .get_resource::<Catalogue>()
        .ok_or("Sidekick player assets are unavailable.")?;
    if creating {
        let look = world.resource::<Lab>().look.clone();
        let appearance = crate::sidekick_customiser::encode(cat, &look)?;
        Ok((look, appearance))
    } else {
        let look = crate::sidekick_customiser::decode(cat, appearance.sidekick().unwrap())?;
        Ok((look, appearance))
    }
}

fn retire_sidekick(world: &mut World, preview: &mut Preview) {
    if let Some(view) = preview.sidekick.take() {
        world.despawn(view.root);
        if let Some(prior) = view.prior {
            world.despawn(prior);
        }
    }
}

fn prepare_sidekick(
    world: &mut World,
    preview: &mut Preview,
    look: Look,
    yaw: f32,
) -> Result<bool, String> {
    use crate::sidekick_avatar as avatar;
    let transform = Transform::from_rotation(Quat::from_rotation_y(yaw));
    if preview
        .sidekick
        .as_ref()
        .is_none_or(|view| view.look.preset != look.preset || view.look.parts != look.parts)
    {
        let root = avatar::spawn(world, &look, transform, Some(LAYER))?;
        let prior = preview.sidekick.take().and_then(|view| {
            if view.ready {
                Some(view.root)
            } else {
                world.despawn(view.root);
                view.prior
            }
        });
        preview.sidekick = Some(SidekickPreview {
            root,
            look: look.clone(),
            prior,
            ready: false,
        });
    }
    let view = preview.sidekick.as_mut().unwrap();
    for entity in [Some(view.root), view.prior].into_iter().flatten() {
        world
            .get_mut::<Transform>(entity)
            .unwrap()
            .set_if_neq(transform);
    }
    if avatar::poll(world, view.root, &look, avatar::Motion::default())? {
        if view.look != look {
            avatar::appearance(world, view.root, &look);
        }
        if !view.ready {
            world.entity_mut(view.root).insert(Visibility::Inherited);
            if let Some(prior) = view.prior.take() {
                world.despawn(prior);
            }
            view.ready = true;
        }
        view.look = look;
    }
    Ok(view.ready)
}

fn prepare(
    world: &mut World,
    preview: &mut Preview,
    appearance: Appearance,
    yaw: f32,
) -> Result<bool, String> {
    if preview.root.is_none() {
        let server = world.resource::<AssetServer>();
        let model = preview
            .model
            .get_or_insert_with(|| server.load("players://character-variants.glb"));
        if matches!(server.load_state(model.id()), LoadState::Failed(_)) {
            return Err("Character preview failed to load".into());
        }
        if !server.is_loaded_with_dependencies(model.id()) {
            return Ok(false);
        }
        let gltf = world
            .resource::<Assets<Gltf>>()
            .get(model)
            .ok_or("Missing hero model")?;
        let scene = gltf
            .default_scene
            .clone()
            .ok_or("Hero has no default scene")?;
        let idle = gltf
            .named_animations
            .get("Idle")
            .ok_or("Hero has no idle animation")?
            .clone();
        let (graph, node) = AnimationGraph::from_clip(idle);
        preview.graph = Some((
            world.resource_mut::<Assets<AnimationGraph>>().add(graph),
            node,
        ));
        preview.root = Some(
            world
                .spawn((
                    WorldAssetRoot(scene),
                    Transform::default(),
                    Visibility::Hidden,
                    RenderLayers::layer(LAYER),
                ))
                .id(),
        );
    }
    let root = preview.root.unwrap();
    if !preview.initialized {
        let mut entities = vec![root];
        let mut index = 0;
        while index < entities.len() {
            if let Some(children) = world.get::<Children>(entities[index]) {
                entities.extend(children.iter());
            }
            index += 1;
        }
        let (graph, node) = preview.graph.as_ref().unwrap();
        for entity in entities {
            world
                .entity_mut(entity)
                .insert((RenderLayers::layer(LAYER), Pickable::IGNORE));
            if world.get::<AnimationPlayer>(entity).is_some()
                && world.get::<AnimationGraphHandle>(entity).is_none()
            {
                world
                    .get_mut::<AnimationPlayer>(entity)
                    .unwrap()
                    .start(*node)
                    .repeat();
                world
                    .entity_mut(entity)
                    .insert(AnimationGraphHandle(graph.clone()));
            }
        }
    }
    let ready = crate::modular_hero::apply(world, root, appearance, "players")?;
    preview.initialized |= ready;
    let rotation = Quat::from_rotation_y(yaw);
    if world
        .get::<Transform>(root)
        .is_none_or(|t| t.rotation != rotation)
    {
        world
            .entity_mut(root)
            .insert(Transform::from_rotation(rotation));
    }
    let visibility = if ready || preview.visible {
        Visibility::Inherited
    } else {
        Visibility::Hidden
    };
    if world.get::<Visibility>(root) != Some(&visibility) {
        world.entity_mut(root).insert(visibility);
    }
    Ok(ready)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn ready_model_stays_visible_during_shader_work_and_cosmetic_loading() {
        let mut preview = Preview {
            camera: Entity::PLACEHOLDER,
            model: None,
            root: None,
            sidekick: None,
            graph: None,
            ready: false,
            visible: false,
            settled: 0,
            initialized: false,
            appearance: None,
            error: None,
        };
        for _ in 0..7 {
            preview.observe_ready(true, true);
            assert!(!preview.ready);
        }
        preview.observe_ready(true, true);
        assert!(preview.ready);
        for _ in 0..20 {
            preview.observe_ready(true, false);
            assert!(preview.ready);
        }
        let next = Appearance::default().cycle(4, true);
        preview.request(next);
        assert!(!preview.ready);
        assert!(preview.visible);
        for _ in 0..20 {
            preview.observe_ready(false, true);
            assert!(!preview.ready);
            assert!(preview.visible);
        }
        for _ in 0..7 {
            preview.observe_ready(true, true);
            assert!(!preview.ready);
            assert!(preview.visible);
        }
        preview.observe_ready(true, true);
        assert!(preview.ready);
        preview.request(next); // Repeated selection must not restart the wait.
        assert!(preview.ready);
        preview.hide();
        assert!(!preview.ready);
        assert!(!preview.visible);
        preview.observe_ready(false, true);
        assert!(!preview.ready);
        assert!(!preview.visible);
    }
}
