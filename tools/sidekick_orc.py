"""Orc silhouette and source parts for the Sidekick preview."""

import numpy as np

PRESET = 'THEIA/Orc'
BODY_SCALE = 1.09
# Metres in the source rig's rest space. Most of the added height is below
# the head, and the hands are carried outward with the arms.
HEIGHT = ((0., .12, .89, 1.37, 1.55, 2.05),
          tuple(y * BODY_SCALE for y in (0., .12, .936, 1.453, 1.628, 2.128)))
WIDTH = ((0., .20, .48, .72, 1.10),
         tuple(x * BODY_SCALE for x in (0., .232, .517, .757, 1.137)))
DEPTH = 1.10 * BODY_SCALE
LEG_SIDES = {'18': 'l', '19': 'r', '20': 'l', '21': 'r', '33': 'l', '34': 'r'}
HIP_ATTACHMENTS = {'26', '27', '28'}


def coordinates(vertices):
    coords = np.empty(len(vertices) * 3, dtype=np.float32)
    vertices.foreach_get('co', coords)
    return coords.reshape(-1, 3)


def write_coordinates(vertices, coords):
    vertices.foreach_set('co', coords.astype(np.float32).ravel())


def world_positions(mesh, key=None):
    keys = mesh.data.shape_keys
    if key is None:
        vertices = keys.reference_key.data if keys else mesh.data.vertices
    else:
        vertices = keys.key_blocks[key].data
    transform = np.array(mesh.matrix_world)
    return coordinates(vertices) @ transform[:3, :3].T + transform[:3, 3]


def add_position_morph(mesh, name, offset, neutral_weight=0.):
    if mesh.data.shape_keys is None:
        mesh.shape_key_add(name='Basis', from_mix=False)
    keys = mesh.data.shape_keys.key_blocks
    basis = mesh.data.shape_keys.reference_key.data
    transform = np.array(mesh.matrix_world)
    local = offset @ np.linalg.inv(transform[:3, :3]).T
    if neutral_weight:
        shift = local * neutral_weight
        write_coordinates(mesh.data.vertices, coordinates(mesh.data.vertices) - shift)
        for key in keys:
            write_coordinates(key.data, coordinates(key.data) - shift)
    base = coordinates(basis)
    morph = mesh.shape_key_add(name=name, from_mix=False)
    write_coordinates(morph.data, base + local)
    mesh.data.update()


def add_leg_muscle(rig, meshes):
    """Add matching thigh and calf volume to the legs and overlapping outfit pieces."""
    joints = {
        side: np.array([tuple(rig.matrix_world @ rig.data.bones[f'{bone}_{side}'].head_local)
                        for bone in ('foot', 'calf', 'thigh')])
        for side in ('l', 'r')
    }

    def radial_offset(points, side):
        ankle, knee, hip = joints[side]
        stations = [ankle[2], knee[2], hip[2]]
        elevation = points[:, 2]
        axis = np.column_stack([np.interp(elevation, stations, joints[side][:, i]) for i in (0, 1)])
        heights = [ankle[2], ankle[2] * .32 + knee[2] * .68, knee[2],
                   knee[2] * .46 + hip[2] * .54, hip[2]]
        volume = np.interp(elevation, heights, (0., .24, .11, .32, 0.), left=0., right=0.)
        return (points[:, :2] - axis) * volume[:, None]

    for slot, mesh in meshes:
        if slot not in LEG_SIDES and slot != '17' and slot not in HIP_ATTACHMENTS:
            continue
        points = world_positions(mesh)
        if slot == '17' or slot in HIP_ATTACHMENTS:
            left = np.clip(.5 + points[:, 0] / .20, 0., 1.)[:, None]
            offset = left * radial_offset(points, 'l') + (1. - left) * radial_offset(points, 'r')
            if slot in HIP_ATTACHMENTS:
                # Move rigid decorations with the outfit without stretching
                # geometry that extends far beyond the thigh surface.
                movement = offset.mean(axis=0)
                movement *= .035 / max(.035, np.linalg.norm(movement))
                offset[:] = movement
        else:
            offset = radial_offset(points, LEG_SIDES[slot])
        add_position_morph(mesh, 'orcLegMuscle', np.column_stack((offset, np.zeros(len(offset)))))


def add_elbow_muscle(rig, meshes, neutral_weight, full_weight):
    from fit_polygon_torso import fit_elbow_shapes

    by_slot = dict(meshes)
    for side, upper, lower, guard_slot in (('l', '11', '13', '31'), ('r', '12', '14', '32')):
        surface, triangles = [], []
        shape_names = ('defaultBuff', 'defaultHeavy', 'defaultSkinny', 'masculineFeminine')
        deltas = {shape: [] for shape in shape_names}
        start = 0
        for slot in (upper, lower):
            driver = by_slot[slot]
            rest = world_positions(driver)
            for shape in shape_names:
                deltas[shape].append(world_positions(driver, shape) - rest)
            driver.data.calc_loop_triangles()
            triangles.extend(tuple(index + start for index in tri.vertices) for tri in driver.data.loop_triangles)
            surface.append(rest + neutral_weight * deltas['defaultBuff'][-1])
            start += len(rest)
        guard = by_slot[guard_slot]
        points = world_positions(guard)
        mount = np.array(tuple(rig.matrix_world @ rig.data.bones[f'elbowAttach_{side}'].head_local))
        key = 'orcElbowMuscle'
        keys = guard.data.shape_keys
        drivers = {shape: np.concatenate(parts) for shape, parts in deltas.items()
                   if shape == 'defaultBuff' or not keys or shape not in keys.key_blocks}
        fit = fit_elbow_shapes(points, mount, np.concatenate(surface), np.asarray(triangles), drivers)
        for shape, (delta, _) in fit.items():
            if shape == 'defaultBuff':
                add_position_morph(guard, key, delta, neutral_weight)
            else:
                add_position_morph(guard, shape, delta)

        shoulder, elbow, wrist = [np.array(tuple(rig.matrix_world @ rig.data.bones[f'{bone}_{side}'].head_local))
                                   for bone in ('upperarm', 'lowerarm', 'hand')]
        axis = wrist - shoulder
        axis /= np.linalg.norm(axis)
        for slot in (upper, lower, guard_slot):
            mesh = by_slot[slot]
            rest = world_positions(mesh)
            shape = key if slot == guard_slot else 'defaultBuff'
            full = rest + full_weight * (world_positions(mesh, shape) - rest)
            vectors = full - elbow
            along = vectors @ axis
            radial = vectors - along[:, None] * axis
            falloff = np.clip((.17 - np.abs(along)) / .12, 0., 1.)
            falloff = falloff * falloff * (3. - 2. * falloff)
            radius = np.linalg.norm(radial, axis=1)
            gain = np.minimum(.40, .045 / np.maximum(radius, 1e-6))
            add_position_morph(mesh, 'orcElbowVolume', radial * (gain * falloff)[:, None])


def add_wrist_fit(rig, meshes, full_weight):
    by_slot = dict(meshes)

    def wrist_profile(mesh, wrist, axis):
        rest = world_positions(mesh, mesh.data.shape_keys.reference_key.name)
        full = rest + full_weight * (world_positions(mesh, 'defaultBuff') - rest)
        direction = full - wrist
        along = direction @ axis
        radial = direction - along[:, None] * axis
        at_cuff = (along >= -.025) & (along <= .028)
        if not np.any(at_cuff):
            raise ValueError(f'No wrist contact vertices in {mesh.name}')
        radius = np.quantile(np.linalg.norm(radial[at_cuff], axis=1), .75)
        return along, radial, radius

    def weight(along, extent):
        t = np.clip(1. - np.abs(along) / extent, 0., 1.)
        return t * t * (3. - 2. * t)

    for side, arm_slot, hand_slot in (('l', '13', '15'), ('r', '14', '16')):
        arm, hand = by_slot[arm_slot], by_slot[hand_slot]
        elbow, wrist = [np.array(tuple(rig.matrix_world @ rig.data.bones[f'{bone}_{side}'].head_local))
                        for bone in ('lowerarm', 'hand')]
        axis = wrist - elbow
        axis /= np.linalg.norm(axis)
        arm_along, arm_radial, arm_radius = wrist_profile(arm, wrist, axis)
        hand_along, hand_radial, hand_radius = wrist_profile(hand, wrist, axis)
        cuff_radius = float(np.clip(hand_radius + .007, arm_radius * .82, arm_radius * .90))
        arm_gain = (cuff_radius / arm_radius - 1.) * weight(arm_along, .12)
        hand_gain = ((cuff_radius - .007) / hand_radius - 1.) * weight(hand_along, .065)
        hand_overlap = .012 * weight(hand_along, .05)
        add_position_morph(arm, 'orcWristFit', arm_radial * arm_gain[:, None])
        add_position_morph(hand, 'orcWristFit',
                           hand_radial * hand_gain[:, None] - hand_overlap[:, None] * axis)


def fit_elbow_join(rig, meshes):
    """Carry the sleeve ends inside the forearm cuff and across the hinge."""
    by_slot = dict(meshes)
    for side, upper in (('l', '11'), ('r', '12')):
        arm = by_slot[upper]
        shoulder, elbow, wrist = [
            np.array(tuple(rig.matrix_world @ rig.data.bones[f'{bone}_{side}'].head_local))
            for bone in ('upperarm', 'lowerarm', 'hand')
        ]
        axis = wrist - shoulder
        axis /= np.linalg.norm(axis)
        basis = arm.data.shape_keys.reference_key
        rest = world_positions(arm, basis.name)
        along = (rest - elbow) @ axis
        # Keep the inside of the cuff covered while the two arm bones bend.
        rim = along >= along.max() - .025
        extension = max(0., .022 - float(along[rim].min()))
        fade = np.clip((along - along.max() + .085) / .060, 0., 1.)
        fade = fade * fade * (3. - 2. * fade)
        transform = np.array(arm.matrix_world)
        inverse = np.linalg.inv(transform[:3, :3])
        for key in arm.data.shape_keys.key_blocks:
            relative = world_positions(arm, key.name) - elbow
            radial = relative - (relative @ axis)[:, None] * axis
            offset = fade[:, None] * (axis * extension - radial * .16)
            write_coordinates(key.data, coordinates(key.data) + offset @ inverse.T)
        write_coordinates(arm.data.vertices, coordinates(basis.data))

        forearm = arm.vertex_groups[f'lowerarm_{side}']
        for vertex in arm.data.vertices:
            amount = .55 * fade[vertex.index]
            if amount <= 0.:
                continue
            weights = {g.group: g.weight * (1. - amount) for g in vertex.groups}
            weights[forearm.index] = weights.get(forearm.index, 0.) + amount
            for group, weight in weights.items():
                arm.vertex_groups[group].add([vertex.index], weight, 'REPLACE')
        arm.data.update()


def source_preset(catalogue):
    presets = {preset['id']: preset for preset in catalogue['presets']}
    outfit = presets['SIDEKICK_Fantasy_Knights/FantasyKnights_03']
    face = presets['SIDEKICK_Goblin_Fighters/GoblinSpecies_01']['parts']
    by_name = {part['name']: key for key, part in catalogue['parts'].items()}
    parts = {slot: key for slot, key in outfit['parts'].items()
             if 10 <= int(slot) <= 34 and slot not in ('22', '23', '24')}
    parts.update({slot: face[slot] for slot in ('1', '3', '4', '5', '6', '35', '37')})
    for slot, part in (('2', '07_02HAIR'), ('7', '07_07EARL'),
                       ('8', '07_08EARR'), ('36', '08_36TETH')):
        parts[slot] = by_name[f'SK_GOBL_BASE_{part}_GO01']
    colours = dict(outfit['colours'])
    skin = [88, 116, 69]
    colours.update({'1': [88, 116, 69], '2': [75, 99, 57], '3': [63, 85, 49],
                    '16': [229, 216, 175], '17': [203, 190, 147],
                    '32': [30, 25, 24], '33': [43, 35, 31]})
    details = {'Nose': skin}
    for side in ('Left', 'Right'):
        details.update({f'Ear {side}': skin, f'Eyelids {side}': [61, 78, 48],
                        f'Fingernails {side}': [57, 62, 39],
                        f'Eye Outer {side}': [170, 150, 92],
                        f'Eye Edge {side}': [91, 71, 30],
                        f'Eye Inner {side}': [31, 24, 17]})
    colours.update({str(p['id']): details[p['name']] for p in catalogue['properties'] if p['name'] in details})
    return dict(outfit, name='Orc Prototype', species='Orc', parts=parts, colours=colours,
                body=[0., .5, 0.], muscle_midpoint=.8, muscle_maximum=1.6)
