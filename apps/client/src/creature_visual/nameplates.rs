//! Project confirmed targets onto the existing HUD. Player selection takes
//! priority in crowds and hidden actors never reveal their location by a label.
use super::{Kind, Pending, scale};
use crate::{dialogue::names, targeting::TargetVisual};
use bevy::prelude::*;

#[derive(Component)]
struct Plate;
#[derive(Component)]
struct HealthBar;
#[derive(Component)]
struct Caption;

const WIDTH: f32 = 258.;
const HEIGHT: f32 = 31.;

pub(super) fn install(app: &mut App) {
    app.add_systems(Startup, setup).add_systems(
        PostUpdate,
        present
            .after(crate::camera::sync_camera_global)
            .after(names::LayoutReady)
            .after(avian3d::prelude::PhysicsSystems::StepSimulation)
            .before(bevy::ui::UiSystems::Layout),
    );
}

fn setup(mut commands: Commands) {
    for _ in 0..super::LIMIT {
        commands
            .spawn((
                Plate,
                Node {
                    position_type: PositionType::Absolute,
                    display: Display::None,
                    width: px(WIDTH),
                    height: px(HEIGHT),
                    align_items: AlignItems::Center,
                    justify_content: JustifyContent::End,
                    flex_direction: FlexDirection::Column,
                    row_gap: px(3),
                    ..default()
                },
                GlobalZIndex(1),
                Pickable::IGNORE,
            ))
            .with_children(|column| {
                column.spawn((
                    Caption,
                    Text::default(),
                    TextFont::from_font_size(16.).with_font_weight(bevy::text::FontWeight::BOLD),
                    TextLayout::no_wrap(),
                    TextColor(Color::WHITE),
                    TextShadow {
                        offset: Vec2::splat(1.6),
                        color: Color::BLACK,
                    },
                    Pickable::IGNORE,
                ));
                column
                    .spawn((
                        HealthBar,
                        Node {
                            width: px(108),
                            height: px(5),
                            border: UiRect::all(px(1)),
                            border_radius: BorderRadius::all(px(2)),
                            ..default()
                        },
                        BackgroundColor(Color::srgb(0.10, 0.04, 0.03)),
                        BorderColor::all(Color::BLACK),
                        Pickable::IGNORE,
                    ))
                    .with_child((
                        HealthBar,
                        Node {
                            height: percent(100),
                            width: percent(100),
                            ..default()
                        },
                        BackgroundColor(Color::WHITE),
                        Pickable::IGNORE,
                    ));
            });
    }
}

// Heights include the resting hover of airborne species. The owner transform
// already contains the body-centre offset and the interpolated movement.
fn height(kind: Kind) -> f32 {
    let Kind::Enemy { enemy, .. } = kind else {
        return match kind {
            Kind::Reindeer => 2.03,
            Kind::Deer => 2.13,
            Kind::Goat | Kind::Sheep => 0.84,
            Kind::Boar => 0.9,
            Kind::Squirrel => 0.22,
            Kind::Rabbit => 0.4,
            Kind::Hen => 0.5,
            Kind::Fox => 0.6,
            _ => 1.,
        };
    };
    let nominal = match enemy.species() {
        "goblin" => 1.30,
        "goblin_chief" => 1.71,
        "pirate" | "skeleton" => 1.78,
        "pirate_captain" => 1.98,
        "werewolf" => 2.40,
        "witch" => 1.96,
        "dark_elf" => 1.82,
        "giant" => 3.24,
        "troll" => 2.69,
        "demon" => 3.,
        "zombie" => 2.63,
        "golem" => 2.09,
        "treant" => 2.44,
        "spider" => 1.,
        "dragon" => 3.66,
        "cobra" => 1.51,
        "magma" => 1.19,
        "bat" => 1.36,
        "bee" => 1.94,
        _ => 2.,
    };
    nominal * scale(kind)
}

fn caption(pending: &Pending, kind: Kind) -> String {
    let rank = if kind.boss() { "BOSS  ·  " } else { "" };
    format!(
        "{rank}{}  ·  Lv {}",
        pending.name(kind),
        kind.authored_level().unwrap_or(1)
    )
}

fn color(kind: Kind) -> Color {
    if kind.boss() {
        Color::srgb(1., 0.76, 0.28)
    } else if kind.neutral() {
        Color::srgb(1., 0.88, 0.4)
    } else {
        Color::srgb(1., 0.49, 0.41)
    }
}

type BarPart = (With<HealthBar>, Without<Plate>);
#[allow(clippy::too_many_arguments)]
fn present(
    network: Res<crate::network::Network>,
    pending: Res<Pending>,
    ui_scale: Res<bevy::ui::UiScale>,
    cameras: Query<(&Camera, &GlobalTransform), crate::frontend::WorldCamera>,
    actors: Query<(&TargetVisual, &Transform, &Visibility)>,
    names: Option<Res<names::Layout>>,
    spatial: avian3d::prelude::SpatialQuery,
    children: Query<&Children>,
    mut plates: Query<(&Children, &mut Node), With<Plate>>,
    mut labels: Query<(&mut Text, &mut TextColor), With<Caption>>,
    mut bars: Query<(&mut Node, &mut BackgroundColor), BarPart>,
) {
    let state = network.state();
    let mut anchors = Vec::new();
    let mut viewport = Vec2::ZERO;
    if network.connected()
        && state.error.is_none()
        && let Some(view) = &state.targeting
        && let Ok((camera, transform)) = cameras.single()
        && let Some(size) = camera.logical_viewport_size()
    {
        viewport = size / ui_scale.0;
        for (actor, pose, visibility) in &actors {
            let kind = actor.kind;
            let selected = view.selected == Some(actor.key.entity);
            let labelled =
                kind.enemy_group().is_some() || (selected && kind.wildlife_id().is_some());
            if !labelled
                || *visibility == Visibility::Hidden
                || !view.targets.iter().any(|target| target.key == actor.key)
            {
                continue;
            }
            let distance = transform.translation().distance_squared(pose.translation);
            let range: f32 = if selected || kind.boss() { 56. } else { 30. };
            if distance > range.powi(2) {
                continue;
            }
            let point =
                pose.translation + Vec3::Y * (height(kind) - theia_network::world::PAWN_Y + 0.24);
            let Some(screen) = camera
                .world_to_viewport(transform, point)
                .ok()
                .and_then(|p| crate::fantasy_ui::projected_ui_point(p, ui_scale.0))
            else {
                continue;
            };
            if !Rect::from_corners(Vec2::ZERO, viewport).contains(screen)
                || crate::quest_marker::occluded(&spatial, transform.translation(), point)
            {
                continue;
            }
            let health = state
                .combat
                .as_ref()
                .and_then(|combat| {
                    combat
                        .targets
                        .iter()
                        .find(|hp| hp.entity == actor.key.entity)
                })
                .map(|hp| hp.current as f32 / hp.maximum.max(1) as f32);
            anchors.push((
                !selected,
                !kind.boss(),
                distance,
                actor.key.entity,
                kind,
                screen,
                health,
            ));
        }
    }
    anchors.sort_by(|a, b| {
        (a.0, a.1)
            .cmp(&(b.0, b.1))
            .then_with(|| a.2.total_cmp(&b.2))
            .then(a.3.cmp(&b.3))
    });
    let mut occupied: Vec<_> = names
        .iter()
        .flat_map(|layout| layout.0.iter().map(|(_, r)| *r))
        .collect();
    let mut visible = anchors
        .into_iter()
        .filter_map(|(_, _, _, _, kind, point, hp)| {
            let text = caption(&pending, kind);
            let half = ((text.chars().count() as f32 * 4.6) + 5.).clamp(58., WIDTH * 0.5);
            let ideal = Rect::from_corners(point - Vec2::new(half, HEIGHT), point + Vec2::X * half);
            let rect = names::clear_rect(ideal, viewport, |r| {
                (r.center().x - point.x).abs() > 65.
                    || occupied.iter().any(|other| !other.intersect(r).is_empty())
            })?;
            occupied.push(rect);
            Some((text, kind, hp, rect))
        });
    for (parts, mut node) in &mut plates {
        let Some((text, kind, hp, rect)) = visible.next() else {
            if node.display != Display::None {
                node.display = Display::None;
            }
            continue;
        };
        node.display = Display::Flex;
        node.left = px(rect.center().x - WIDTH * 0.5);
        node.top = px(rect.min.y);
        let tint = color(kind);
        if let Ok((mut caption, mut ink)) = labels.get_mut(parts[0]) {
            if caption.0 != text {
                caption.0 = text;
            }
            ink.set_if_neq(TextColor(tint));
        }
        if let Ok((mut track, _)) = bars.get_mut(parts[1]) {
            track.display = if hp.is_some() {
                Display::Flex
            } else {
                Display::None
            };
        }
        if let Some(hp) = hp
            && let Ok(track) = children.get(parts[1])
            && let Ok((mut bar, mut fill)) = bars.get_mut(track[0])
        {
            bar.width = percent(hp.clamp(0., 1.) * 100.);
            fill.set_if_neq(BackgroundColor(tint));
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use theia_network::targeting::Enemy;
    #[test]
    fn rank_changes_the_label_and_scale_without_lifting_the_feet() {
        let rank = |id| Kind::Enemy {
            enemy: Enemy::from_model(id).unwrap(),
            group: 1,
            neutral: false,
        };
        let ordinary = rank("theia.foe.dragon.12");
        let boss = rank("theia.foe.dragon.20.boss");
        let mut pending = Pending::default();
        pending.names.insert(boss, "Black Cloud".into());
        assert_eq!(caption(&pending, ordinary), "Dragon  ·  Lv 12");
        assert_eq!(caption(&pending, boss), "BOSS  ·  Black Cloud  ·  Lv 20");
        assert!(height(boss) > height(ordinary));
        assert_eq!(
            super::super::pose(ordinary).translation,
            super::super::pose(boss).translation
        );
    }
}
