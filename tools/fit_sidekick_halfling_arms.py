#!/usr/bin/env python3
"""Fit the Halfling's arms, hips and legs on its prepared Sidekick rig."""

import argparse
from collections import defaultdict
from pathlib import Path

import numpy as np

from convert_polygon_sidekick import Buffer, dense_vec3
from fit_polygon_headwear import read, world
from rebake_sidekick_dwarf_animations import write_glb
from verify_sidekick_lab import accessor

UPPER_BODY = {10, 11, 12, 13, 14, 15, 16, 29, 30, 31, 32}
LOWER_BODY = {10, 17, 18, 19, 20, 21, 33, 34}
HIP_MOUNTS = {25: 'hipAttachFront', 26: 'hipAttachBack', 27: 'hipAttach_l', 28: 'hipAttach_r'}
# Metres in the fitted Halfling glTF bind pose. The offset stays constant
# beyond the wrist, so hands and weapon grips retain their size.
WIDTH_STATIONS = (0., .15, .243, .488, .660, .680)
INWARD = (0., 0., .041, .049, .083, .083)
IDLE_ARM_ANGLE = np.deg2rad(3.5)
ARM_VOLUME = .34
SKINNY_ARM_VOLUME = .65


def warp(points):
    result = points.copy()
    x, y, _ = points.T
    fade = np.clip((y - .68) / .12, 0., 1.)
    fade = fade * fade * (3. - 2. * fade)
    result[:, 0] -= np.sign(x) * np.interp(abs(x), WIDTH_STATIONS, INWARD) * fade
    return result


def smoothstep(amount):
    amount = np.clip(amount, 0., 1.)
    return amount * amount * (3. - 2. * amount)


def fit_arm_volume(points, fitted, arm, gain):
    # The bind arms run along X. Grow their cross-sections in Y/Z, with
    # matching changes on the sleeve, forearm and elbow attachment meshes.
    shoulder, elbow, wrist = arm[:, 0]
    x = np.abs(points[:, 0])
    width = gain * smoothstep((x - shoulder - .018) / .090)
    width *= 1. - .72 * smoothstep((x - wrist + .105) / .10)
    width *= 1. - smoothstep((x - wrist + .037) / .037)
    # Keep some bend clearance without pinching the upper-arm and forearm join.
    width *= 1. - .10 * (1. - smoothstep(abs(x - elbow) / .080))
    centre = np.column_stack([np.interp(x, arm[:, 0], arm[:, axis]) for axis in (1, 2)])
    fitted[:, 1:] += width[:, None] * (points[:, 1:] - centre)
    return fitted


def underarm_fill(points, arm):
    # In the bind pose, the underside faces the torso when the arm lowers.
    # Start just beyond the torso seam and fade out before the elbow.
    along = np.abs(points[:, 0])
    distance = along - arm[0, 0]
    shoulder = smoothstep((distance - .006) / .038)
    shoulder *= 1. - smoothstep((distance - .10) / .09)
    height = np.interp(along, arm[:, 0], arm[:, 1])
    depth = np.interp(along, arm[:, 0], arm[:, 2])
    inside = smoothstep((height - points[:, 1] - .012) / .026)
    sleeve = 1. - smoothstep((abs(points[:, 2] - depth) - .075) / .055)
    return .026 * shoulder * inside * sleeve


def fit_lower_body(points, leg, pelvis_z):
    x, y, z = points.T
    hip = smoothstep((y - .38) / .13) * (1. - smoothstep((y - .56) / .15))
    limb = .14 * smoothstep((y - .085) / .09) * (1. - hip)
    limb *= 1. - smoothstep((y - .47) / .11)
    side = np.clip(x / .075, -1., 1.)
    centre_x = side * np.interp(y, leg[:, 1], leg[:, 0])
    centre_z = np.interp(y, leg[:, 1], leg[:, 2])
    return np.column_stack((x - .10 * hip * x - limb * (x - centre_x),
                            y,
                            z - .08 * hip * (z - pelvis_z) - limb * (z - centre_z)))


def normals_after(deform, points, normals):
    epsilon = 1e-5
    axes = np.eye(3) * epsilon
    derivatives = np.stack([(deform(points + step) - deform(points - step)) / (2. * epsilon)
                            for step in axes], axis=1)
    mapped = np.linalg.solve(derivatives, normals[..., None])[..., 0]
    return mapped / np.maximum(np.linalg.norm(mapped, axis=1, keepdims=True), 1e-9)


def tuck_idle_arm(values, parent_transform, angle):
    # Rotate around the model's front axis, expressed in the clavicle frame.
    axis = np.linalg.solve(parent_transform[:3, :3], [0., 0., 1.])
    axis /= np.linalg.norm(axis)
    offset = axis * np.sin(angle * .5)
    cosine = np.cos(angle * .5)
    xyz, w = values[:, :3], values[:, 3]
    return np.column_stack((cosine * xyz + w[:, None] * offset + np.cross(offset, xyz),
                            cosine * w - xyz @ offset))


def smooth_skin_seams(parts):
    """Share normals where matching native body modules meet."""
    groups = defaultdict(list)
    meshes = []
    for slot, path in parts:
        doc, binary = read(path)
        out = Buffer(doc)
        out.bytes.extend(binary)
        mesh, = out.doc['meshes']
        primitive, = mesh['primitives']
        attrs = primitive['attributes']
        points = accessor(doc, binary, attrs['POSITION'])
        normals = accessor(doc, binary, attrs['NORMAL']).copy()
        targets = dict(zip(mesh.get('extras', {}).get('targetNames', []),
                           primitive.get('targets', []), strict=True))
        poses = {name: normals + dense_vec3(doc, binary, target['NORMAL'])
                 for name, target in targets.items() if 'NORMAL' in target}
        index = len(meshes)
        meshes.append((slot, path, out, primitive, normals, targets, poses))
        for vertex, point in enumerate(points):
            groups[tuple(np.rint(point * 1e5).astype(int))].append((index, vertex))

    changed = set()
    for group in groups.values():
        if len({meshes[index][0] for index, _ in group}) < 2:
            continue
        base = np.array([meshes[index][4][vertex] for index, vertex in group])
        average = base.mean(axis=0)
        length = np.linalg.norm(average)
        if length < 1e-6:
            continue
        average /= length
        names = {name for index, _ in group for name in meshes[index][6]}
        for name in names:
            posed = np.array([meshes[index][6].get(name, meshes[index][4])[vertex]
                              for index, vertex in group]).mean(axis=0)
            length = np.linalg.norm(posed)
            if length < 1e-6:
                continue
            posed /= length
            for index, vertex in group:
                if name in meshes[index][6]:
                    meshes[index][6][name][vertex] = posed
        for index, vertex in group:
            meshes[index][4][vertex] = average
            changed.add(index)

    for index in changed:
        _, path, out, primitive, normals, targets, poses = meshes[index]
        primitive['attributes']['NORMAL'] = out.array(normals, 'VEC3')
        for name, posed in poses.items():
            targets[name]['NORMAL'] = out.array(posed - normals, 'VEC3')
        pending = path.with_suffix('.pending')
        write_glb(pending, out.doc, out.bytes)
        pending.replace(path)


def fit(source, destination, mesh_slot=None):
    doc, binary = read(source)
    if any(doc.get('extras', {}).get(key) for key in ('halflingArmFit', 'halflingProportions')):
        raise ValueError(f'Halfling proportions were already fitted in {source}')
    out = Buffer(doc)
    out.bytes.extend(binary)
    nodes = doc['nodes']
    parents = {child: i for i, node in enumerate(nodes) for child in node.get('children', [])}
    names = {node['name']: i for i, node in enumerate(nodes)}
    joint_shifts = {}
    arm = np.array([world(doc, names[name])[:3, 3] for name in ('upperarm_l', 'lowerarm_l', 'hand_l')])
    leg = np.array([world(doc, names[name])[:3, 3] for name in ('foot_l', 'calf_l', 'thigh_l')])
    pelvis_z = world(doc, names['pelvis'])[2, 3]
    hip_shifts = {}

    def descendant(index, rigid_shift=None):
        rest = world(doc, index)[:3, 3]
        if nodes[index]['name'] in ('hand_l', 'hand_r'):
            rigid_shift = warp(rest[None, :])[0] - rest
        joint_shifts[index] = warp(rest[None, :])[0] - rest if rigid_shift is None else rigid_shift
        for child in nodes[index].get('children', []):
            if 'mesh' not in nodes[child]:
                descendant(child, rigid_shift)

    for side in ('l', 'r'):
        descendant(names[f'clavicle_{side}'])
    for slot, mount in HIP_MOUNTS.items():
        index = names[mount]
        rest = world(doc, index)[:3, 3]
        hip_shifts[slot] = fit_lower_body(rest[None, :], leg, pelvis_z)[0] - rest
        descendant(index, hip_shifts[slot])

    corrections = {}
    for index, shift in joint_shifts.items():
        parent = parents[index]
        offset = shift - joint_shifts.get(parent, np.zeros(3))
        if np.linalg.norm(offset) < 1e-8:
            continue
        correction = np.linalg.solve(world(doc, parent)[:3, :3], offset)
        node = out.doc['nodes'][index]
        node['translation'] = (np.asarray(node.get('translation', [0., 0., 0.])) + correction).tolist()
        corrections[index] = correction

    for old, new in zip(doc.get('skins', []), out.doc.get('skins', []), strict=True):
        previous = accessor(doc, binary, old['inverseBindMatrices']).copy()
        root_joint = old['joints'][0]
        bind = world(doc, root_joint) @ previous[0].reshape(4, 4, order='F')
        if not np.allclose(bind, np.eye(4), atol=1e-5):
            raise ValueError('Expected model-space skin vertices')
        for i, node in enumerate(old['joints']):
            if node in joint_shifts:
                inverse = previous[i].reshape(4, 4, order='F')
                previous[i] = np.linalg.solve(world(out.doc, node), world(doc, node) @ inverse).ravel(order='F')
        new['inverseBindMatrices'] = out.array(previous, 'MAT4', target=None)

    for animation in out.doc.get('animations', []):
        idle_arms = {names['upperarm_l']: -IDLE_ARM_ANGLE,
                     names['upperarm_r']: IDLE_ARM_ANGLE} if animation['name'] == 'Idle' else {}
        for channel in animation['channels']:
            target = channel['target']
            node = target['node']
            translate = target['path'] == 'translation' and node in corrections
            tuck = target['path'] == 'rotation' and node in idle_arms
            if not (translate or tuck):
                continue
            sampler = animation['samplers'][channel['sampler']]
            values = accessor(doc, binary, sampler['output']).copy()
            if tuck:
                values = tuck_idle_arm(values, world(doc, parents[node]), idle_arms[node])
                kind = 'VEC4'
            else:
                samples = values[1::3] if sampler.get('interpolation') == 'CUBICSPLINE' else values
                samples += corrections[node]
                kind = 'VEC3'
            channel['sampler'] = len(animation['samplers'])
            animation['samplers'].append(dict(sampler, output=out.array(values, kind, target=None)))

    bounds = []
    for i, node in enumerate(nodes):
        if 'skin' not in node or 'mesh' not in node:
            continue
        slot = mesh_slot
        if slot is None:
            slot = int(node['name'].split('_')[-2][:2])
        if slot not in UPPER_BODY | LOWER_BODY | HIP_MOUNTS.keys():
            continue

        def deform(points, arm_gain=ARM_VOLUME):
            if slot in hip_shifts:
                return points + hip_shifts[slot]
            if slot in UPPER_BODY:
                fitted = warp(points)
                if slot != 10:
                    fitted = fit_arm_volume(points, fitted, arm, arm_gain)
                points = fitted
            if slot in LOWER_BODY:
                points = fit_lower_body(points, leg, pelvis_z)
            return points

        mesh = out.doc['meshes'][node['mesh']]
        add_skinny_volume = slot in UPPER_BODY and slot != 10
        target_names = mesh.get('extras', {}).get('targetNames', [])
        if add_skinny_volume:
            skinny_index = next((i for i, name in enumerate(target_names)
                                 if name.rsplit('.', 1)[-1] == 'defaultSkinny'), None)
            mesh.setdefault('extras', {})['targetNames'] = [*target_names, 'halflingSkinnyArmVolume']
            mesh['weights'] = [*mesh.get('weights', [0.] * len(target_names)), 0.]

        def fuller_arms(points):
            # Bound the movement of decorations that extend far from the arm.
            base = deform(points)
            extra = deform(points, arm_gain=SKINNY_ARM_VOLUME) - base
            if slot in (11, 12):
                extra[:, 1] -= underarm_fill(points, arm)
            fraction = .06 / np.maximum(.06, np.linalg.norm(extra, axis=1))
            return base + fraction[:, None] * extra

        for primitive in mesh['primitives']:
            attrs = primitive['attributes']
            points = accessor(doc, binary, attrs['POSITION']).astype(np.float64)
            normals = accessor(doc, binary, attrs['NORMAL']).astype(np.float64)
            fitted = deform(points)
            fitted_normals = normals_after(deform, points, normals)
            attrs.update(POSITION=out.array(fitted, 'VEC3', bounds=True),
                         NORMAL=out.array(fitted_normals, 'VEC3'))
            attrs.pop('TANGENT', None)
            bounds.append(fitted)
            targets = primitive.get('targets', [])
            if add_skinny_volume:
                skinny = targets[skinny_index] if skinny_index is not None else {}
                slim_points = points + dense_vec3(doc, binary, skinny['POSITION']) if 'POSITION' in skinny else points
                slim_normals = normals + dense_vec3(doc, binary, skinny['NORMAL']) if 'NORMAL' in skinny else normals
            for target in targets:
                endpoint = points + dense_vec3(doc, binary, target['POSITION'])
                target['POSITION'] = out.array(deform(endpoint) - fitted, 'VEC3', bounds=True)
                if 'NORMAL' in target:
                    norm = normals + dense_vec3(doc, binary, target['NORMAL'])
                    target['NORMAL'] = out.array(normals_after(deform, endpoint, norm) - fitted_normals, 'VEC3')
            if add_skinny_volume:
                delta = fuller_arms(slim_points) - deform(slim_points)
                shading = normals_after(fuller_arms, slim_points, slim_normals)
                shading -= normals_after(deform, slim_points, slim_normals)
                primitive.setdefault('targets', []).append({
                    'POSITION': out.array(delta, 'VEC3', bounds=True),
                    'NORMAL': out.array(shading, 'VEC3'),
                })

    out.doc.setdefault('extras', {})['halflingProportions'] = 1
    write_glb(destination, out.doc, out.bytes)
    if bounds:
        points = np.concatenate(bounds)
        return [points.min(0).tolist(), points.max(0).tolist()]
    return None


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    fit(args.source, args.destination)
