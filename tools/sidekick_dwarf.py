"""Fixed dwarf proportions for the Sidekick human preview rig and its meshes."""

import numpy as np


# Sidekick source coordinates in Blender world space (metres, Z up).
# Keep the hands and feet close to their source size while shortening the limbs.
WIDTH = ((0., .20, .48, .72, 1.10), (0., .25, .49, .68, 1.06))
HEIGHT = ((0., .12, .44, .89, 1.37, 1.56, 1.95),
          (0., .11, .31, .62, 1.02, 1.19, 1.60))
DEPTH = 1.15


def height_profile(cut_metres):
    source, target = np.asarray(HEIGHT)
    # Shorten the legs and torso while retaining the boot and head proportions.
    above_boot = np.clip((source - .12) / (1.56 - .12), 0., 1.)
    shortened = target - above_boot * cut_metres
    if not np.isfinite(cut_metres) or cut_metres < 0 or (np.diff(shortened) <= 0).any():
        raise ValueError('Dwarf height cut must retain positive segment lengths')
    return source, shortened


def remap_axis(values, knots):
    source, target = np.asarray(knots)
    segment = np.clip(np.searchsorted(source, values, side='right') - 1, 0, len(source) - 2)
    slope = np.diff(target)[segment] / np.diff(source)[segment]
    return target[segment] + (values - source[segment]) * slope


def shape_positions(points, height=HEIGHT, width=WIDTH, depth=DEPTH):
    points = np.asarray(points)
    return np.column_stack((
        np.copysign(remap_axis(abs(points[:, 0]), width), points[:, 0]),
        depth * points[:, 1],
        remap_axis(points[:, 2], height),
    ))


def reshape(bpy, rig, meshes, height=HEIGHT, width=WIDTH, depth=DEPTH):
    """Warp every rest mesh and its shape keys in the same space as the rig."""
    from mathutils import Vector

    def points(collection, world, inverse):
        coords = np.empty(len(collection) * 3, dtype=np.float32)
        collection.foreach_get('co', coords)
        xyz = coords.reshape(-1, 3)
        global_coords = xyz @ world[:3, :3].T + world[:3, 3]
        shaped = shape_positions(global_coords, height, width, depth)
        result = shaped @ inverse[:3, :3].T + inverse[:3, 3]
        collection.foreach_set('co', result.astype(np.float32).ravel())

    for mesh in meshes:
        world = np.array(mesh.matrix_world)
        inverse = np.linalg.inv(world)
        if mesh.data.shape_keys:
            for key in mesh.data.shape_keys.key_blocks:
                points(key.data, world, inverse)
        points(mesh.data.vertices, world, inverse)
        mesh.data.update()

    original = {bone.name: bone.matrix_local.copy() for bone in rig.data.bones}
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    world = rig.matrix_world.copy()
    inverse = world.inverted()
    # Translate both ends, maintaining the authored bone axes. Placement comes
    # from the original bind matrices, independent of edit-mode evaluation order.
    for bone in rig.data.edit_bones:
        bone.use_connect = False
    for bone in rig.data.edit_bones:
        source = original[bone.name]
        if bone.name in ('prop_l', 'prop_r'):
            hand = original[bone.parent.name].translation
            position = inverse @ Vector(shape_positions([world @ hand], height, width, depth)[0])
            position += source.translation - hand
        else:
            position = inverse @ Vector(shape_positions([world @ source.translation], height, width, depth)[0])
        bone.translate(position - bone.head)
    bpy.ops.object.mode_set(mode='OBJECT')
    return original


def retarget_translation(target, parent, source_parent, original, desired_parent):
    """Carry the changed bind offset along the posed parent without scaling a grip."""
    old_offset = original[target.name].translation - original[parent.name].translation
    new_offset = target.matrix_local.translation - parent.matrix_local.translation
    correction = original[parent.name].to_3x3().inverted() @ (new_offset - old_offset)
    return (desired_parent.translation - source_parent.translation
            + desired_parent.to_3x3() @ correction)


def ground_feet(rig, authored, desired, pelvis_joints, height=HEIGHT):
    """Match the authored foot height at the new scale, including airborne frames."""
    from mathutils import Vector

    feet = ('foot_l', 'foot_r', 'ball_l', 'ball_r')
    world = rig.matrix_world
    source_height = min((world @ authored[name].translation).z for name in feet)
    target_height = min((world @ desired[name].translation).z for name in feet)
    correction = remap_axis(source_height, height) - target_height
    offset = world.to_3x3().inverted() @ Vector((0., 0., correction))
    for name in pelvis_joints:
        desired[name].translation += offset
