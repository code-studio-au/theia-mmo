#!/usr/bin/env python3
"""Fit one owned POLYGON armoured torso to the stock Sidekick Knight's shared skin."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import struct

import numpy as np

from fit_polygon_headwear import DEMO, named, positions, primitive, read, world
from verify_sidekick_lab import accessor

SOURCE = 'Chr_Torso_Male_04'
TARGET = 'SK_FANT_KNGT_01_10TORS_HU01'
MOUNT = 'PolygonTorsoFit'
HIPS = 'SK_FANT_KNGT_03_17HIPS_HU01'
ATTACHMENTS = {
    'front': ('SK_FANT_KNGT_01_25AHPF_HU01', (0., 0., 1.)),
    'left': ('SK_FANT_KNGT_01_27AHPL_HU01', (1., 0., 0.)),
    'right': ('SK_FANT_KNGT_01_28AHPR_HU01', (-1., 0., 0.)),
    'back': ('SK_FANT_KNGT_09_24ABAC_HU01', (0., 0., -1.)),
    'left_shoulder': ('SK_FANT_KNGT_01_29ASHL_HU01', (.55, .835, 0.)),
    'right_shoulder': ('SK_FANT_KNGT_01_30ASHR_HU01', (-.55, .835, 0.)),
    'left_elbow': ('SK_FANT_KNGT_01_31AEBL_HU01', (0., 0., -1.)),
    'right_elbow': ('SK_FANT_KNGT_01_32AEBR_HU01', (0., 0., -1.)),
}
UPPER_ARMS = ('SK_FANT_KNGT_01_11AUPL_HU01', 'SK_FANT_KNGT_01_12AUPR_HU01')
FOREARMS = ('SK_FANT_KNGT_01_13ALWL_HU01', 'SK_FANT_KNGT_01_14ALWR_HU01')
HIP_MOUNTS = {'front': 'ahpf_dyn_01', 'left': 'ahpl_dyn_01', 'right': 'ahpr_dyn_01'}
SHOULDER_MOUNTS = {'left_shoulder': 'shoulderAttach_l', 'right_shoulder': 'shoulderAttach_r'}
ELBOW_MOUNTS = {'left_elbow': 'elbowAttach_l', 'right_elbow': 'elbowAttach_r'}
JOINTS = {
    'Hips': 'pelvis',
    'Spine_01': 'spine_01',
    'Spine_02': 'spine_02',
    'Spine_03': 'spine_03',
    'Clavicle_L': 'clavicle_l',
    'Clavicle_R': 'clavicle_r',
    'Shoulder_L': 'upperarm_l',
    'Shoulder_R': 'upperarm_r',
    'Neck': 'neck_01',
}

# Rest-height band containing the POLYGON hem and the stock Knight's hip line.
WAIST_FULL_Y = .97
WAIST_FADE_Y = 1.19


def surface_tree(surface, triangles):
    import bpy  # Registers mathutils when called through the Blender Python wheel.
    from mathutils.bvhtree import BVHTree

    return BVHTree.FromPolygons(surface.tolist(), triangles.tolist(), all_triangles=True)


def body_projection(positions, surface, triangles):
    """Map each garment vertex to a barycentric point on the Knight's chest."""
    from trimesh.triangles import points_to_barycentric

    tree = surface_tree(surface, triangles)
    hits = [tree.find_nearest(point) for point in positions]
    if any(hit[2] is None for hit in hits):
        raise ValueError('Could not project torso onto the Knight chest')
    recipients = triangles[[hit[2] for hit in hits]]
    closest = np.array([hit[0] for hit in hits])
    weights = points_to_barycentric(surface[recipients], closest)
    if not np.isfinite(weights).all() or np.max(np.abs(weights).sum(axis=1)) > 1.001:
        raise ValueError('Invalid torso projection weights')
    weights = np.clip(weights, 0., 1.)
    weights /= weights.sum(axis=1, keepdims=True)
    distance = np.linalg.norm(positions - closest, axis=1)
    if distance.max() > .15:
        raise ValueError('Torso differs too much from the Knight chest for shape transfer')
    return recipients, weights, distance


def surface_normals(positions, triangles, fallback):
    points = positions[triangles]
    face_normals = np.cross(points[:, 1] - points[:, 0], points[:, 2] - points[:, 0])
    directions = np.zeros_like(positions)
    np.add.at(directions, triangles.ravel(), np.repeat(face_normals, 3, axis=0))
    length = np.linalg.norm(directions, axis=1, keepdims=True)
    return np.divide(directions, length, out=fallback.copy(), where=length > 1e-12)


def smoothstep(value):
    t = np.clip(value, 0., 1.)
    return t * t * (3. - 2. * t)


def belt_samples(vertices):
    x, y, z = vertices.T
    front = (np.abs(x) < .07) & (z > .08) & (y >= .905) & (y <= .94)
    flank = (np.abs(x) > .135) & (z > .025) & (y >= .94) & (y <= .97)
    if min(front.sum(), flank.sum()) < 5:
        raise ValueError('Missing front and flank belt geometry')
    return front, flank


def belt_drop(vertices, delta):
    front, flank = belt_samples(vertices)
    return float(np.median(delta[flank, 1]) - np.median(delta[front, 1]))


def fit_heavy_waist(rest, delta, pants_belt_drop):
    """Taper the Heavy hem and match the pants' added drop at the front belt."""
    waist = 1. - smoothstep((rest[:, 1] - WAIST_FULL_Y) / (WAIST_FADE_Y - WAIST_FULL_Y))
    fitted = delta.copy()
    fitted[:, [0, 2]] *= 1. - .24 * waist[:, None]
    front = smoothstep((rest[:, 2] - .015) / .10)
    fitted[:, 1] += .028 * waist * front
    old_drop = belt_drop(rest, fitted)
    front_center = front * waist * (1. - smoothstep((np.abs(rest[:, 0]) - .07) / .09))
    front_samples, _ = belt_samples(rest)
    # Match the centre of the belt while retaining the side height and radial taper.
    # The front window falls off into both quarter panels and fades up into the chest.
    strength = np.median(front_center[front_samples])
    if strength < .5:
        raise ValueError('Missing front hem influence at the belt samples')
    correction = (pants_belt_drop - old_drop) / strength
    if not np.isfinite(correction) or abs(correction) > .045:
        raise ValueError('Unexpected difference between the torso and pants belt pitch')
    fitted[:, 1] -= correction * front_center
    if abs(belt_drop(rest, fitted) - pants_belt_drop) > .001:
        raise ValueError('Fitted torso does not match the pants belt drop')
    return fitted, old_drop


def fit_heavy_pants(rest, delta):
    """Taper the pants toward the torso hem without taking width out of the thighs."""
    heavy = rest + delta
    upper = smoothstep((heavy[:, 1] - .70) / .18)
    fitted = delta.copy()
    fitted[:, 0] -= .11 * upper * heavy[:, 0]
    depth = np.where(heavy[:, 2] >= 0., .16, .06)
    fitted[:, 2] -= depth * upper * heavy[:, 2]
    return fitted


def tuck_hip_panels(rest, delta, *, pants=False, skinny=False):
    """Keep garment edges under the side plates at the two size extremes."""
    x, y, z = (rest + delta).T
    if skinny:
        side = smoothstep((np.abs(x) - .085) / .065)
        depth = 1. - smoothstep((np.abs(z + .02) - .115) / .045)
        height = (smoothstep((y - .81) / .09) if pants else
                  smoothstep((y - .865) / .055) * (1. - smoothstep((y - .995) / .06)))
        amount = .010 if pants else .012
    else:
        side = smoothstep((np.abs(x) - .18) / .075)
        depth = 1. - smoothstep((np.abs(z - .025) - .105) / .065)
        height = (smoothstep((y - .805) / .07) if pants else
                  smoothstep((y - .80) / .055) * (1. - smoothstep((y - .99) / .085)))
        amount = .008 if pants else .012
    tuck = amount * side * depth * height
    fitted = delta.copy()
    fitted[:, 0] -= np.sign(x) * tuck
    return fitted, float(tuck.max())


def exterior_depth(tree, vertices, direction):
    """Find the outside face of the body along each attachment's clearance axis."""
    hits = [tree.ray_cast(point + .75 * direction, -direction, 1.5)[0] for point in vertices]
    return np.array([np.dot(hit, direction) if hit is not None else np.nan for hit in hits])


def follow_body(vertices, direction, original, morphed, label):
    baseline = exterior_depth(original, vertices, direction)
    changes = exterior_depth(morphed, vertices, direction) - baseline
    valid = np.isfinite(changes)
    if valid.sum() < 8:
        raise ValueError('Insufficient contact samples for the Knight attachment')
    rotation = np.eye(3)
    rotated = vertices
    if label == 'back':
        # This back piece is a shield. Fit its tilt to local expansion over
        # height while keeping the whole shield rigid at each shape endpoint.
        heights = np.linspace(vertices[:, 1].min(), vertices[:, 1].max(), 6)
        samples = []
        depths = []
        for height in heights:
            band = valid & (np.abs(vertices[:, 1] - height) <= .12)
            if band.sum() >= 8:
                samples.append(height)
                depths.append(np.quantile(changes[band], .95))
        if len(samples) < 2:
            raise ValueError('Insufficient back clearance bands')
        slope = np.polyfit(samples, depths, 1)[0]
        angle = np.clip(-np.arctan(slope), -.26, .26)
        sine, cosine = np.sin(angle), np.cos(angle)
        rotation = np.array([[1., 0., 0.], [0., cosine, -sine], [0., sine, cosine]])
        center = vertices.mean(0)
        rotated = (vertices - center) @ rotation.T + center
    # Translate each piece as a unit. Ignore isolated edge hits when sizing clearance.
    updated_depth = exterior_depth(morphed, rotated, direction)
    residual = updated_depth - baseline - (rotated - vertices) @ direction
    usable = valid & np.isfinite(residual)
    if usable.sum() < 8:
        raise ValueError('Insufficient clearance samples after attachment rotation')
    fit_samples = usable
    percentile = .95
    if label.endswith('_shoulder'):
        # Guide the guard by its seating area. Decorative tips and steep sleeve
        # edges should not lift the whole guard away from the shoulder.
        neutral_clearance = vertices @ direction - baseline
        fit_samples = usable & (neutral_clearance >= -.04) & (neutral_clearance <= .035)
        percentile = .90
    if fit_samples.sum() < 8:
        raise ValueError('Insufficient attachment seating samples')
    distance = np.quantile(residual[fit_samples], percentile)
    delta = rotated - vertices + distance * direction
    motion = delta @ direction
    if not np.isfinite(motion).all() or np.abs(motion).max() > .22:
        raise ValueError('Unbounded Knight attachment motion')
    return delta, rotation, {
        'contact_vertices': int(usable.sum()),
        'fit_vertices': int(fit_samples.sum()),
        'outward_travel_metres': [float(motion.min()), float(motion.max())],
        'below_neutral_clearance_before': int((changes[usable] > .005).sum()),
        'below_neutral_clearance_after': int(((residual - distance)[usable] > .005).sum()),
    }


def follow_mesh_mount(vertices, mount, donor_vertices, donor_triangles, shape_deltas):
    """Move a rigid attachment with its authored mount's nearest point on the garment."""
    indices, weights, gap = body_projection(mount[None, :], donor_vertices, donor_triangles)
    if gap[0] > .055:
        raise ValueError('Attachment mount is too far from its garment surface')
    point = weights[0] @ donor_vertices[indices[0]]
    result = {}
    for shape, deformation in shape_deltas.items():
        travel = weights[0] @ deformation[indices[0]]
        result[shape] = (np.broadcast_to(travel, vertices.shape), {
            'neutral_mount_gap_metres': float(gap[0]),
            'neutral_projected_mount_metres': point.tolist(),
            'mount_translation_metres': travel.tolist(),
        })
    return result


def shoulder_mount_evidence(vertices, delta, travel, direction, neutral, body):
    """Measure how closely the guard still sits around its mount."""
    rest_depth = exterior_depth(neutral, vertices, direction)
    rest_clearance = vertices @ direction - rest_depth
    seating = np.isfinite(rest_clearance) & (rest_clearance >= -.04) & (rest_clearance <= .035)
    samples = vertices[seating]
    if len(samples) < 8:
        raise ValueError('Missing shoulder mount contact samples')
    posed = samples + delta[seating]
    clearance = posed @ direction - exterior_depth(body, posed, direction)
    drift = clearance - rest_clearance[seating]
    valid = np.isfinite(drift)
    if valid.sum() < len(samples) * .8:
        raise ValueError('Insufficient fitted shoulder contact samples')
    return {
        'mount_translation_metres': travel.tolist(),
        'contact_vertices': int(valid.sum()),
        'median_neutral_clearance_change_metres': float(np.median(drift[valid])),
    }


def fit_heavy_shoulder_rim(vertices, mount, travel, arm, triangles, arm_delta):
    """Blend the sleeve rim while keeping the guard seated at the torso mount."""
    indices, weights, _ = body_projection(vertices, arm, triangles)
    arm_travel = np.einsum('nk,nki->ni', weights, arm_delta[indices])
    x, y, z = vertices.T
    outer = smoothstep((np.abs(x) - abs(mount[0]) - .025) / .085)
    rim = outer * (1. - smoothstep((y - 1.46) / .08))
    radial = np.column_stack((np.zeros(len(vertices)), y - 1.37, z - mount[2]))
    length = np.linalg.norm(radial, axis=1, keepdims=True)
    radial = np.divide(radial, length, out=np.zeros_like(radial), where=length > 1e-12)
    return travel + rim[:, None] * (arm_travel - travel + .012 * radial)


def shoulder_edge_clearance(vertices, mount, front, rear):
    """Open the front and rear flanges without moving the mount or crown."""
    x, y, z = vertices.T
    forward = smoothstep((z - mount[2] - .018) / .065)
    backward = smoothstep((mount[2] - .012 - z) / .060)
    flange = smoothstep((np.abs(x) - .14) / .045) * (1. - smoothstep((y - 1.52) / .055))
    delta = np.zeros_like(vertices)
    delta[:, 2] = flange * (front * forward - rear * backward)
    return delta


def fit_elbow_shapes(vertices, mount, arm, triangles, shape_deltas):
    """Follow the sleeve around the hinge and leave room behind the growing arm."""
    indices, weights, _ = body_projection(np.vstack((mount, vertices)), arm, triangles)
    rim = smoothstep((np.linalg.norm(vertices - mount, axis=1) - .015) / .045)
    result = {}
    for shape, driver in shape_deltas.items():
        projected = np.einsum('nk,nki->ni', weights, driver[indices])
        travel = projected[0]
        delta = travel + rim[:, None] * (projected[1:] - travel)
        if shape in ('defaultBuff', 'defaultHeavy'):
            delta[:, 2] -= .006 * (.35 + .65 * rim)
        result[shape] = delta, {
            'sleeve_mount_translation_metres': travel.tolist(),
            'maximum_guard_displacement_metres': float(np.linalg.norm(delta, axis=1).max()),
        }
    return result


def fit(polygon, knight_assets, output):
    knight = knight_assets / DEMO
    src, source_bytes = read(polygon)
    doc, original = read(knight)
    _, source = named(src, SOURCE)
    _, target = named(doc, TARGET)
    mesh = primitive(src, source)
    attrs = mesh['attributes']
    source_skin = src['skins'][source['skin']]
    target_skin = doc['skins'][target['skin']]
    old_joints = accessor(src, source_bytes, attrs['JOINTS_0'])
    weights = accessor(src, source_bytes, attrs['WEIGHTS_0'])
    if mesh.get('targets') or 'JOINTS_1' in attrs or not np.allclose(weights.sum(1), 1.):
        raise ValueError('Expected a normalized four-weight POLYGON torso without morph targets')
    mapped = np.zeros(old_joints.shape, dtype='<u2')
    used = {}
    for index in np.unique(old_joints[weights > 0]):
        joint_name = src['nodes'][source_skin['joints'][index]]['name']
        target_name = JOINTS[joint_name]
        mapped[old_joints == index] = target_skin['joints'].index(named(doc, target_name)[0])
        used[joint_name] = target_name

    def joint(doc, name):
        return world(doc, named(doc, name)[0])[:3, 3]

    source_hip, target_hip = joint(src, 'Hips'), joint(doc, 'pelvis')
    scale_x = joint(doc, 'upperarm_l')[0] / joint(src, 'Shoulder_L')[0]
    scale_y = ((joint(doc, 'neck_01')[1] - target_hip[1])
               / (joint(src, 'Neck')[1] - source_hip[1]))
    scale = np.array([scale_x, scale_y, 1.04])
    offset = target_hip - source_hip * scale
    # The shoulder socket is almost unchanged in depth while the pelvis shifts back.
    # Average the three measurements to keep the sleeve and waist offsets bounded.
    offset[2] = np.mean([
        joint(doc, dst)[2] - scale[2] * joint(src, name)[2]
        for name, dst in [('Hips', 'pelvis'), ('Neck', 'neck_01'), ('Shoulder_L', 'upperarm_l')]
    ])

    rest = positions(src, source_bytes, SOURCE)
    raw_positions = accessor(src, source_bytes, attrs['POSITION'])
    if np.max(np.abs(rest - raw_positions)) > 0.0001:
        raise ValueError('POLYGON torso is not in its exported bind pose')
    fitted = rest * scale + offset
    normals = accessor(src, source_bytes, attrs['NORMAL']).astype(float) / scale
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    triangles = accessor(src, source_bytes, mesh['indices']).reshape(-1, 3)
    knight_primitive = primitive(doc, target)
    knight_triangles = accessor(doc, original, knight_primitive['indices']).reshape(-1, 3)
    knight_surface = positions(doc, original, TARGET)
    if np.max(np.abs(knight_surface - accessor(
            doc, original, knight_primitive['attributes']['POSITION']))) > .0001:
        raise ValueError('Expected Knight chest morph deltas in model-space bind coordinates')
    donors, factors, distances = body_projection(fitted, knight_surface, knight_triangles)
    geometric_normals = surface_normals(fitted, triangles, normals)
    binary = bytearray(original)

    def add(key, value):
        values = doc.setdefault(key, [])
        index = len(values)
        values.append(value)
        return index

    def view(data, template):
        index = add('bufferViews', dict(template, byteOffset=len(binary), byteLength=len(data)))
        binary.extend(data)
        binary.extend(b'\0' * (-len(binary) % 4))
        return index

    def copy_view(index):
        template = src['bufferViews'][index]
        start = template.get('byteOffset', 0)
        return view(source_bytes[start:start + template['byteLength']], template)

    def original_accessor(index):
        template = src['accessors'][index]
        return add('accessors', dict(template, bufferView=copy_view(template['bufferView'])))

    def attribute(values, component, kind, bounds=False):
        item = dict(bufferView=view(values.tobytes(), {'buffer': 0, 'target': 34962}),
                    componentType=component, count=len(values), type=kind)
        if bounds:
            item.update(min=values.min(0).tolist(), max=values.max(0).tolist())
        return add('accessors', item)

    material = copy.deepcopy(src['materials'][mesh['material']])
    base = material['pbrMetallicRoughness']['baseColorTexture']
    texture = src['textures'][base['index']]
    image = src['images'][texture['source']]
    image_index = add('images', dict(image, bufferView=copy_view(image['bufferView'])))
    sampler = add('samplers', src['samplers'][texture['sampler']])
    base['index'] = add('textures', dict(texture, source=image_index, sampler=sampler))

    mesh_index = target['mesh']
    if sum(node.get('mesh') == mesh_index for node in doc['nodes']) != 1:
        raise ValueError('Expected a mesh unique to the Knight torso node')
    old_mesh = doc['meshes'][mesh_index]
    target_names = old_mesh['extras']['targetNames']
    if set(target_names) != {'defaultBuff', 'masculineFeminine', 'defaultHeavy', 'defaultSkinny'}:
        raise ValueError('Unsupported Knight torso shape controls')
    _, hips = named(doc, HIPS)
    hip_primitive = primitive(doc, hips)
    hip_names = doc['meshes'][hips['mesh']]['extras']['targetNames']
    hip_vertices = positions(doc, original, HIPS)
    hip_faces = accessor(doc, original, hip_primitive['indices']).reshape(-1, 3)
    hip_deltas = {name: accessor(doc, original, hip_primitive['targets'][hip_names.index(name)]['POSITION'])
                  for name in target_names}
    pants_belt_drop = belt_drop(hip_vertices, hip_deltas['defaultHeavy'])
    morph_targets = []
    morph_report = {}
    torso_deltas = {}
    waist_report = {}
    for name, morph in zip(target_names, knight_primitive['targets'], strict=True):
        driver = accessor(doc, original, morph['POSITION'])
        delta = np.einsum('nk,nki->ni', factors, driver[donors])
        if name == 'defaultHeavy':
            inherited = delta
            delta, old_drop = fit_heavy_waist(fitted, inherited, pants_belt_drop)
            delta, side_tuck = tuck_hip_panels(fitted, delta)
            hem = fitted[:, 1] <= WAIST_FULL_Y
            waist_report = {
                'full_correction_below_metres': WAIST_FULL_Y,
                'correction_ends_at_metres': WAIST_FADE_Y,
                'hem_full_width_metres': {
                    'original': float(np.ptp((fitted + inherited)[hem, 0])),
                    'fitted': float(np.ptp((fitted + delta)[hem, 0])),
                },
                'max_front_lift_metres': float((delta[:, 1] - inherited[:, 1]).max()),
                'maximum_side_panel_tuck_metres': side_tuck,
                'added_front_drop_relative_to_flank_metres': {
                    'pants': pants_belt_drop, 'previous_torso': old_drop,
                    'fitted_torso': belt_drop(fitted, delta),
                },
            }
            chest = fitted[:, 1] >= WAIST_FADE_Y
            if not np.array_equal(delta[chest], inherited[chest]):
                raise ValueError('Heavy waist fit changed the chest or shoulders')
        elif name == 'defaultSkinny':
            delta, skinny_torso_tuck = tuck_hip_panels(fitted, delta, skinny=True)
        torso_deltas[name] = delta
        deformed = surface_normals(fitted + delta, triangles, normals)
        morphed_normals = normals + deformed - geometric_normals
        length = np.linalg.norm(morphed_normals, axis=1, keepdims=True)
        morphed_normals = np.divide(morphed_normals, length, out=normals.copy(), where=length > 1e-12)
        morph_targets.append({
            'POSITION': attribute(delta.astype('<f4'), 5126, 'VEC3', bounds=True),
            'NORMAL': attribute((morphed_normals - normals).astype('<f4'), 5126, 'VEC3'),
        })
        morph_report[name] = float(np.linalg.norm(delta, axis=1).max())
    target['name'] = MOUNT
    target.pop('weights', None)
    doc['meshes'][mesh_index] = {
        'name': MOUNT, 'extras': {'targetNames': target_names}, 'weights': old_mesh['weights'],
        'primitives': [{
        'attributes': {
            'POSITION': attribute(fitted.astype('<f4'), 5126, 'VEC3', bounds=True),
            'NORMAL': attribute(normals.astype('<f4'), 5126, 'VEC3'),
            'TEXCOORD_0': original_accessor(attrs['TEXCOORD_0']),
            'JOINTS_0': attribute(mapped, 5123, 'VEC4'),
            'WEIGHTS_0': original_accessor(attrs['WEIGHTS_0']),
        },
        'indices': original_accessor(mesh['indices']),
        'material': add('materials', material),
        'targets': morph_targets,
    }]}

    original_hip_heavy = hip_vertices + hip_deltas['defaultHeavy']
    # Keep the belt mounts on the established waist fit. The final tuck is
    # clearance beneath the hardware and must not move that hardware inward.
    hip_mount_deltas = {**hip_deltas, 'defaultHeavy': fit_heavy_pants(hip_vertices, hip_deltas['defaultHeavy'])}
    authored_normal = accessor(doc, original, hip_primitive['attributes']['NORMAL']).astype(float)
    for shape in ('defaultHeavy', 'defaultSkinny'):
        skinny = shape == 'defaultSkinny'
        original_shape = hip_vertices + hip_deltas[shape]
        hip_delta, pants_tuck = tuck_hip_panels(hip_vertices, hip_mount_deltas[shape],
                                               pants=True, skinny=skinny)
        hip_deltas[shape] = hip_delta
        hip_morph = hip_primitive['targets'][hip_names.index(shape)]
        normal = authored_normal + accessor(doc, original, hip_morph['NORMAL'])
        normal += (surface_normals(hip_vertices + hip_delta, hip_faces, authored_normal)
                   - surface_normals(original_shape, hip_faces, authored_normal))
        length = np.linalg.norm(normal, axis=1, keepdims=True)
        normal = np.divide(normal, length, out=authored_normal.copy(), where=length > 1e-12)
        hip_morph['POSITION'] = attribute(hip_delta.astype('<f4'), 5126, 'VEC3', bounds=True)
        hip_morph['NORMAL'] = attribute((normal - authored_normal).astype('<f4'), 5126, 'VEC3')
        if skinny:
            skinny_pants_tuck = pants_tuck
        else:
            waist_report['maximum_pants_panel_tuck_metres'] = pants_tuck
    fitted_hip_heavy = hip_vertices + hip_deltas['defaultHeavy']
    waist_band = original_hip_heavy[:, 1] >= .88
    waist_report['pants_upper_width_metres'] = {
        'original': float(np.ptp(original_hip_heavy[waist_band, 0])),
        'fitted': float(np.ptp(fitted_hip_heavy[waist_band, 0])),
    }

    def driver_part(part):
        _, node = named(doc, part)
        p = primitive(doc, node)
        names = doc['meshes'][node['mesh']]['extras']['targetNames']
        return (positions(doc, original, part),
                accessor(doc, original, p['indices']).reshape(-1, 3).astype(int),
                {name: (hip_deltas[name] if part == HIPS else
                        accessor(doc, original, p['targets'][names.index(name)]['POSITION']))
                 for name in target_names})

    def driver_surfaces(parts):
        meshes = [fitted]
        faces = [triangles]
        deltas = {name: [delta] for name, delta in torso_deltas.items()}
        size = len(fitted)
        for part in parts:
            vertices, indices, motion = driver_part(part)
            meshes.append(vertices)
            faces.append(indices + size)
            size += len(vertices)
            for name in deltas:
                deltas[name].append(motion[name])
        mesh_vertices, mesh_faces = np.vstack(meshes), np.vstack(faces)
        return (surface_tree(mesh_vertices, mesh_faces),
                {name: surface_tree(mesh_vertices + np.vstack(delta), mesh_faces)
                 for name, delta in deltas.items()})

    waist_surfaces = driver_surfaces((HIPS,))
    shoulder_surfaces = driver_surfaces(UPPER_ARMS)
    attachment_report = {}
    for label, (name, axis) in ATTACHMENTS.items():
        _, node = named(doc, name)
        piece = doc['meshes'][node['mesh']]
        p = primitive(doc, node)
        if p.get('targets') or sum(n.get('mesh') == node['mesh'] for n in doc['nodes']) != 1:
            raise ValueError(f'Expected one stock attachment mesh without morphs: {name}')
        vertices = positions(doc, original, name)
        if np.max(np.abs(vertices - accessor(doc, original, p['attributes']['POSITION']))) > .0001:
            raise ValueError(f'Expected model-space attachment: {name}')
        back = label == 'back'
        shoulder = label in SHOULDER_MOUNTS
        elbow = label in ELBOW_MOUNTS
        if back:
            base_normals = accessor(doc, original, p['attributes']['NORMAL']).astype(float)
        if shoulder or elbow:
            guard_faces = accessor(doc, original, p['indices']).reshape(-1, 3)
            base_normals = accessor(doc, original, p['attributes']['NORMAL']).astype(float)
            guard_normals = surface_normals(vertices, guard_faces, base_normals)
            side = int(label.startswith('right'))
            arm_vertices, arm_faces, arm_motion = driver_part(UPPER_ARMS[side])
        baseline_body, shape_bodies = shoulder_surfaces if label.endswith('_shoulder') else waist_surfaces
        direction = np.array(axis) / np.linalg.norm(axis)
        mount_shapes = None
        if label in HIP_MOUNTS:
            # The front plate hangs below the chest's belt, while both side
            # plates sit on the top of the pants. Keep their authored mount gaps.
            donor = (fitted, triangles, torso_deltas) if label == 'front' else (hip_vertices, hip_faces, hip_mount_deltas)
            mount_shapes = follow_mesh_mount(vertices, joint(doc, HIP_MOUNTS[label]), *donor)
        elif shoulder:
            mount = joint(doc, SHOULDER_MOUNTS[label])
            mount_shapes = follow_mesh_mount(vertices, mount, fitted, triangles, torso_deltas)
        elif elbow:
            mount = joint(doc, ELBOW_MOUNTS[label])
            forearm_vertices, forearm_faces, forearm_motion = driver_part(FOREARMS[side])
            mount_shapes = fit_elbow_shapes(
                vertices, mount, np.vstack((arm_vertices, forearm_vertices)),
                np.vstack((arm_faces, forearm_faces + len(arm_vertices))),
                {name: np.vstack((arm_motion[name], forearm_motion[name])) for name in target_names},
            )
        p['targets'] = []
        piece['extras'] = {**piece.get('extras', {}), 'targetNames': target_names}
        piece['weights'] = [0.] * len(target_names)
        attachment_report[label] = {}
        shoulder_deltas = {}
        for shape in target_names:
            shoulder_heavy = shoulder and shape == 'defaultHeavy'
            if shoulder and shape in ('defaultBuff', 'defaultHeavy'):
                travel = np.array(mount_shapes[shape][1]['mount_translation_metres'])
                delta = np.broadcast_to(travel, vertices.shape)
                if shoulder_heavy:
                    delta = fit_heavy_shoulder_rim(vertices, mount, travel, arm_vertices,
                                                   arm_faces, arm_motion['defaultHeavy'])
                    delta += shoulder_edge_clearance(vertices, mount, .018, .014)
                evidence = shoulder_mount_evidence(vertices, delta, travel, direction,
                                                   baseline_body, shape_bodies[shape])
                if shoulder_heavy:
                    evidence['maximum_rim_deformation_metres'] = float(
                        np.linalg.norm(delta - travel, axis=1).max())
            elif label in HIP_MOUNTS or elbow:
                delta, evidence = mount_shapes[shape]
            else:
                delta, rotation, evidence = follow_body(vertices, direction, baseline_body,
                                                        shape_bodies[shape], label)
            morph = {'POSITION': attribute(delta.astype('<f4'), 5126, 'VEC3', bounds=True)}
            if back:
                normal = base_normals @ rotation.T
                morph['NORMAL'] = attribute((normal - base_normals).astype('<f4'), 5126, 'VEC3')
            if shoulder_heavy or elbow:
                normal = (base_normals + surface_normals(vertices + delta, guard_faces, base_normals)
                          - guard_normals)
                length = np.linalg.norm(normal, axis=1, keepdims=True)
                normal = np.divide(normal, length, out=base_normals.copy(), where=length > 1e-12)
                morph['NORMAL'] = attribute((normal - base_normals).astype('<f4'), 5126, 'VEC3')
            if shoulder and shape in ('defaultBuff', 'defaultHeavy'):
                shoulder_deltas[shape] = delta
            p['targets'].append(morph)
            attachment_report[label][shape] = evidence
        if shoulder:
            # This targets the extra overlap when both sliders are active.
            # The Lab weights it by Muscle × positive Heavy.
            combo = 'heavyMuscleShoulder'
            extra = shoulder_edge_clearance(vertices, mount, .008, .014)
            combined = vertices + shoulder_deltas['defaultBuff'] + shoulder_deltas['defaultHeavy']
            normal_delta = (surface_normals(combined + extra, guard_faces, base_normals)
                            - surface_normals(combined, guard_faces, base_normals))
            p['targets'].append({
                'POSITION': attribute(extra.astype('<f4'), 5126, 'VEC3', bounds=True),
                'NORMAL': attribute(normal_delta.astype('<f4'), 5126, 'VEC3'),
            })
            piece['extras']['targetNames'] = [*target_names, combo]
            piece['weights'].append(0.)
            attachment_report[label][combo] = {
                'max_forward_clearance_metres': float(extra[:, 2].max()),
                'max_rear_clearance_metres': float(-extra[:, 2].min()),
            }
    doc['buffers'][0]['byteLength'] = len(binary)
    output.mkdir(parents=True, exist_ok=False)
    for name in ('catalogue.json', 'parts', 'support'):
        path = knight_assets / name
        (output / name).symlink_to(path.resolve(), target_is_directory=path.is_dir())
    result = output / DEMO
    encoded = json.dumps(doc, separators=(',', ':'), allow_nan=False).encode()
    encoded += b' ' * (-len(encoded) % 4)
    with result.open('xb') as stream:
        stream.write(struct.pack('<4sIII4s', b'glTF', 2, 28 + len(encoded) + len(binary),
                                 len(encoded), b'JSON'))
        stream.write(encoded)
        stream.write(struct.pack('<I4s', len(binary), b'BIN\0'))
        stream.write(binary)

    emitted, data = read(result)
    baseline, _ = read(knight)
    if emitted['animations'] != baseline['animations'] or emitted['skins'] != baseline['skins']:
        raise ValueError('Knight animations or skin changed')
    if not data.startswith(original):
        raise ValueError('Original Knight binary payload changed')
    bind_error = float(np.linalg.norm(positions(emitted, data, MOUNT) - fitted, axis=1).max())
    if bind_error > 0.001:
        raise ValueError(f'Fitted torso does not match the Knight bind pose: {bind_error:.6f} m')
    report = {
        'source': SOURCE, 'replaces': TARGET, 'vertices': len(fitted), 'joint_map': used,
        'scale_xyz': scale.tolist(), 'offset_metres': offset.tolist(),
        'maximum_bind_error_metres': bind_error, 'preserved_animations': len(emitted['animations']),
        'nearest_chest_projection_metres': {'median': float(np.median(distances)),
                                             'maximum': float(distances.max())},
        'maximum_morph_delta_metres': morph_report,
        'heavy_waist_fit': waist_report,
        'skinny_waist_fit': {'maximum_side_panel_tuck_metres': skinny_torso_tuck,
                            'maximum_pants_panel_tuck_metres': skinny_pants_tuck},
        'attachment_clearance': attachment_report,
        'sha256': {key: hashlib.sha256(path.read_bytes()).hexdigest()
                   for key, path in [('polygon', polygon), ('knight', knight), ('output', result)]},
    }
    (output / 'torso-fit.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--polygon', type=Path, required=True)
    parser.add_argument('--knight-assets', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    fit(args.polygon, args.knight_assets, args.output)
