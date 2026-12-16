#!/usr/bin/env python3
"""Assemble the offline Sidekick races from owned Lab bundles."""
import argparse
import copy
from functools import cache
import hashlib
import json
from pathlib import Path
import shutil

import numpy as np

from convert_polygon_sidekick import Buffer, Geometry, dense_vec3, rig_template
from curate_sidekick_accessories import curate
from fit_polygon_headwear import DEMO, read, world
from prepare_sidekick_combat import GAME_LOCOMOTION, LOCOMOTION
from prepare_sidekick_lab import digest
from rebake_sidekick_dwarf_animations import hierarchy, write_glb
from sidekick_dwarf import DEPTH, WIDTH, height_profile, shape_positions
import sidekick_orc
import fit_sidekick_halfling_arms
from verify_sidekick_lab import accessor

FACE = set(range(1, 10)) | {35, 36, 37}
RACES = (
    ('human', 'Human', 'art', 'SIDEKICK_Fantasy_Knights/FantasyKnights_01', 1.74),
    ('elf', 'Elf', 'art', 'SIDEKICK_Elven_Warriors/ElvenWarriors_02', 1.74),
    ('dwarf', 'Dwarf', 'dwarf-review', None, 1.38),
    ('orc', 'Orc', 'orc-long-jaw-all-animations', None, 2.02),
    ('troll', 'Troll', 'art', 'SIDEKICK_Goblin_Fighters/GoblinFighter_03', 1.74),
    ('halfling', 'Halfling', 'dominion-halfling', None, 1.25),
)
FACTION_RACES = {
    'human': (('human', 'Human', 'covenant'),),
    'elf': (('aelari', 'Aelari', 'covenant'), ('vaelari', 'Vaelari', 'dominion')),
    'dwarf': (('dwarf', 'Dwarf', 'covenant'),),
    'orc': (('orc', 'Orc', 'dominion'),),
    'troll': (('korrath', 'Korrath', 'covenant'), ('vorrath', 'Vorrath', 'dominion')),
    'halfling': (('halfling', 'Halfling', 'dominion'),),
}
LOCAL_SPACE_HAIR = {
    'SK_ELVN_WARR_01_02HAIR_HU01',
    'SK_FANT_VILL_03_02HAIR_HU01',
    'SK_VIKG_WARR_03_02HAIR_HU01',
}
LOCAL_SPACE_HEADWEAR = {
    'SK_FANT_VILL_03_22AHED_HU01',
    'SK_VIKG_WARR_03_22AHED_HU01',
    'SK_VIKG_WARR_03_23AFAC_HU01',
    'SK_VIKG_WARR_09_22AHED_HU01',
}
LOCAL_SPACE_BACK = {'SK_SAMR_WARR_06_24ABAC_HU01'}
LOCAL_SPACE_FRONT_BELT = {'SK_VIKG_WARR_02_25AHPF_HU01'}
SHOULDER_DRIVERS = {
    29: ('l', 'SK_GOBL_BASE_01_11AUPL_GO01'),
    30: ('r', 'SK_GOBL_BASE_01_12AUPR_GO01'),
}


def allowed(race, part):
    ending = part['name'][-4:]
    if part['slot'] not in FACE or part['slot'] == 2:
        return ending in ('HU01', 'EV01', 'GO01')
    if race in ('orc', 'troll'):
        return ending == 'GO01'
    if race == 'elf':
        return ending in ('HU01', 'EV01')
    return ending == 'HU01'


def deformation(race):
    if race == 'orc':
        profile = (sidekick_orc.HEIGHT, sidekick_orc.WIDTH, sidekick_orc.DEPTH)
    else:
        profile = (height_profile(.134 if race == 'halfling' else 0.), WIDTH, DEPTH)

    def warp(points):
        x, y, z = points.T
        shaped = shape_positions(np.column_stack((x, -z, y)), *profile)
        return shaped[:, [0, 2, 1]] * [1., 1., -1.]
    return warp


def normals_after(warp, points, normals):
    # The fitted profiles scale each axis independently in model space.
    slope = (warp(points + .0001) - warp(points - .0001)) / .0002
    mapped = normals / slope
    return mapped / np.maximum(np.linalg.norm(mapped, axis=1, keepdims=True), 1e-9)


class Rig:
    def __init__(self, model):
        rig = Geometry(model)
        self.source = rig.doc
        self.binary = rig.data
        self.seed, self.joints, self.inverse = rig_template(rig)
        self.names = {self.seed['nodes'][node]['name']: i for i, node in enumerate(self.joints)}

    def idle(self, path):
        self.motion(path, {'Idle': 'Idle'})

    def motion(self, path, clips, weapon=None, additional=None):
        driver = Buffer(self.seed)
        doc = driver.doc
        ids = {n['name']: i for i, n in enumerate(doc['nodes'])}
        sources = [(self.source, self.binary, clips)]
        if additional is not None:
            sources.append(additional)

        @cache
        def transfer(source_id, index):
            source, binary, _ = sources[source_id]
            kind = source['accessors'][index]['type']
            return driver.array(accessor(source, binary, index), kind,
                                bounds=kind == 'SCALAR', target=None)

        animations = []
        for source_id, (source, _, names) in enumerate(sources):
            source_clips = {animation['name']: animation for animation in source['animations']}
            for name, source_name in names.items():
                if source_name not in source_clips:
                    raise ValueError(f'Missing Sidekick source clip {source_name} for {path}')
                clip = source_clips[source_name]
                samplers, channels = [], []
                for channel in clip['channels']:
                    joint = source['nodes'][channel['target']['node']]['name']
                    if joint not in ids or channel['target']['path'] == 'weights':
                        continue
                    sampler = copy.copy(clip['samplers'][channel['sampler']])
                    for key in ('input', 'output'):
                        sampler[key] = transfer(source_id, sampler[key])
                    channels.append(dict(sampler=len(samplers),
                                         target=dict(node=ids[joint], path=channel['target']['path'])))
                    samplers.append(sampler)
                animations.append(dict(name=name, samplers=samplers, channels=channels))
        doc['animations'] = animations
        if weapon is not None:
            self.mount_sword(driver, ids['prop_r'], *weapon)
        write_glb(path, doc, driver.bytes)

    def mount_sword(self, driver, socket, source, binary):
        _, node = next((i, node) for i, node in enumerate(source['nodes'])
                       if node['name'] == 'SidekickDemoSword')
        if 'skin' in node or node.get('children'):
            raise ValueError('Expected a rigid Sidekick sword')
        _, prop = next((i, bone) for i, bone in enumerate(source['nodes']) if bone['name'] == 'prop_r')
        if source['nodes'].index(node) not in prop.get('children', []):
            raise ValueError('Expected the Sidekick sword below prop_r')
        doc = driver.doc
        mesh = copy.deepcopy(source['meshes'][node['mesh']])
        for primitive in mesh['primitives']:
            for key, index in primitive['attributes'].items():
                primitive['attributes'][key] = driver.array(
                    accessor(source, binary, index), source['accessors'][index]['type'],
                    bounds=key == 'POSITION')
            primitive['indices'] = driver.array(accessor(source, binary, primitive['indices']),
                                                'SCALAR', '<u4', target=34963)
        for key in ('materials', 'textures', 'samplers'):
            if key in source:
                doc[key] = copy.deepcopy(source[key])
        for image in source.get('images', []):
            view = source['bufferViews'][image['bufferView']]
            start = view.get('byteOffset', 0)
            image_view = driver.view(binary[start:start + view['byteLength']])
            doc.setdefault('images', []).append(dict(image, bufferView=image_view))
        doc['meshes'] = [mesh]
        doc['nodes'][socket].setdefault('children', []).append(len(doc['nodes']))
        doc['nodes'].append(dict(node, mesh=0))

    def part(self, source, binary, node, path, warp=None):
        source_mesh = source['meshes'][node['mesh']]
        old_skin = source['skins'][node['skin']]
        parents = {child: i for i, n in enumerate(source['nodes']) for child in n.get('children', [])}
        remap = []
        for bone in old_skin['joints']:
            while source['nodes'][bone]['name'] not in self.names and bone in parents:
                bone = parents[bone]
            remap.append(self.names.get(source['nodes'][bone]['name'], self.names['root']))

        out = Buffer(self.seed)
        doc = out.doc
        doc['skins'] = [dict(joints=self.joints, inverseBindMatrices=out.array(
            self.inverse, 'MAT4', target=None))]
        doc['nodes'].append(dict(name=node['name'], mesh=0, skin=0))
        doc['scenes'][0]['nodes'].append(len(doc['nodes']) - 1)
        doc['materials'] = [dict(name='Sidekick palette', doubleSided=True)]
        fitted = copy.deepcopy(source_mesh)
        doc['meshes'] = [fitted]
        uv_sets = []
        vertices = []
        for old, new in zip(source_mesh['primitives'], fitted['primitives'], strict=True):
            attrs = old['attributes']
            pos = accessor(source, binary, attrs['POSITION']).astype(np.float64)
            norm = accessor(source, binary, attrs['NORMAL']).astype(np.float64)
            # A fitted prototype already uses its rig's model metres. The stock
            # modular catalogue likewise uses model-space vertices at bind.
            final = warp(pos) if warp else pos
            final_norm = normals_after(warp, pos, norm) if warp else norm
            uv = accessor(source, binary, attrs['TEXCOORD_0'])
            triangles = accessor(source, binary, old['indices'])
            uv_sets.append(np.vstack((uv, uv[triangles.reshape(-1, 3)].mean(axis=1))))
            vertices.append(final)
            new.update(attributes={
                'POSITION': out.array(final, 'VEC3', bounds=True),
                'NORMAL': out.array(final_norm, 'VEC3'),
                'TEXCOORD_0': out.array(uv, 'VEC2'),
                'JOINTS_0': out.array(np.asarray(remap)[accessor(source, binary, attrs['JOINTS_0'])],
                                      'VEC4', '<u2'),
                'WEIGHTS_0': out.array(accessor(source, binary, attrs['WEIGHTS_0']), 'VEC4'),
            }, indices=out.array(triangles, 'SCALAR', '<u4', target=34963), material=0)
            for before, after in zip(old.get('targets', []), new.get('targets', []), strict=True):
                delta = dense_vec3(source, binary, before['POSITION'])
                if warp:
                    delta = warp(pos + delta) - final
                after['POSITION'] = out.array(delta, 'VEC3', bounds=True)
                if 'NORMAL' in before:
                    change = dense_vec3(source, binary, before['NORMAL'])
                    if warp:
                        endpoint = pos + dense_vec3(source, binary, before['POSITION'])
                        change = normals_after(warp, endpoint, norm + change) - final_norm
                    after['NORMAL'] = out.array(change, 'VEC3')
            new['attributes'].pop('TANGENT', None)
        write_glb(path, doc, out.bytes)
        bounds = np.concatenate(vertices)
        return np.concatenate(uv_sets), [bounds.min(0).tolist(), bounds.max(0).tolist()]


def orc_shoulder_shapes(path, side):
    """Fit local shape changes near the mount using the Orc's bare upper arm."""
    doc, binary = read(path)
    mesh, = doc['meshes']
    primitive, = mesh['primitives']
    mount = next(i for i, node in enumerate(doc['nodes']) if node['name'] == f'shoulderAttach_{side}')
    anchor = world(doc, mount)[:3, 3]
    offset = accessor(doc, binary, primitive['attributes']['POSITION']) - anchor
    _, indices = np.unique(offset.round(5), axis=0, return_index=True)
    offset = offset[indices]
    weight = np.exp(-.5 * ((offset / [.09, .12, .09]) ** 2).sum(axis=1))
    design = np.column_stack((np.ones(len(offset)), offset))
    # Favour mount travel over stretch so rigid trim and ornaments keep their shape.
    regularization = np.diag([0., .24, .24, .24])
    system = np.vstack((design * weight[:, None], regularization))
    shapes = {}
    for name, target in zip(mesh['extras']['targetNames'], primitive['targets'], strict=True):
        delta = dense_vec3(doc, binary, target['POSITION'])[indices]
        fit = np.linalg.lstsq(system, np.vstack((delta * weight[:, None], np.zeros((4, 3)))),
                              rcond=None)[0]
        shapes[name] = fit[0], fit[1:]
    return anchor, shapes


def fit_viking_sleeve(output, source, destination, skin_column):
    """Keep the Viking arm's skin triangles when the Elven shoulder is equipped."""
    doc, binary = read(output / source)
    out = Buffer(doc)
    out.bytes.extend(binary)
    primitive, = out.doc['meshes'][0]['primitives']
    uv = accessor(doc, binary, primitive['attributes']['TEXCOORD_0'])
    cells = (uv * 16).astype(int)
    skin = (cells == [skin_column, 0]).all(axis=1)
    triangles = accessor(doc, binary, primitive['indices']).reshape(-1, 3)
    sleeve = triangles[skin[triangles].all(axis=1)]
    if not 0 < len(sleeve) < len(triangles):
        raise ValueError(f'Missing sleeve or integrated shoulder armour in {source}')
    primitive['indices'] = out.array(sleeve.ravel(), 'SCALAR', '<u4', target=34963)
    pending = (output / destination).with_suffix('.pending')
    write_glb(pending, out.doc, out.bytes)
    pending.replace(output / destination)


def repair_orc_shoulders(output):
    path = output / 'catalogue.json'
    catalogue = json.loads(path.read_text())
    orc = next((r for r in catalogue['races'] if r['id'] == 'orc'), None)
    if orc is None:
        return 0
    pack = next(p['pack'] for p in catalogue['presets'] if p['id'] == orc['preset'])
    parts = {key: p for key, p in catalogue['parts'].items() if pack in p['packs']}
    by_name = {part['name']: key for key, part in parts.items()}
    shapes = {slot: orc_shoulder_shapes(output / parts[by_name[name]]['glb'], side)
              for slot, (side, name) in SHOULDER_DRIVERS.items()}
    repaired = 0
    for part in parts.values():
        if part['slot'] not in shapes:
            continue
        source = Path(part['glb'])
        doc, binary = read(output / source)
        mesh, = doc['meshes']
        names = mesh.get('extras', {}).get('targetNames', [])
        anchor, arm_shapes = shapes[part['slot']]
        missing = {name: shape for name, shape in arm_shapes.items() if name not in names}
        if not missing:
            continue
        out = Buffer(doc)
        out.bytes.extend(binary)
        fitted = out.doc['meshes'][0]
        fitted.setdefault('extras', {})['targetNames'] = [*names, *missing]
        fitted['weights'] = [*mesh.get('weights', [0.] * len(names)), *([0.] * len(missing))]
        # A long decoration moves with the mount, with less stretch along its length.
        extent = max(np.linalg.norm(accessor(doc, binary, p['attributes']['POSITION']) - anchor,
                                    axis=1).max() for p in fitted['primitives'])
        stretch = .22 / max(.22, extent)
        for primitive in fitted['primitives']:
            attrs = primitive['attributes']
            pos = accessor(doc, binary, attrs['POSITION'])
            norm = accessor(doc, binary, attrs['NORMAL'])
            for shift, gradient in missing.values():
                gradient = gradient * stretch
                delta = shift + (pos - anchor) @ gradient
                posed_norm = norm @ np.linalg.inv(np.eye(3) + gradient).T
                posed_norm /= np.maximum(np.linalg.norm(posed_norm, axis=1, keepdims=True), 1e-9)
                primitive.setdefault('targets', []).append({
                    'POSITION': out.array(delta, 'VEC3', bounds=True),
                    'NORMAL': out.array(posed_norm - norm, 'VEC3'),
                })
        relative = source.with_suffix('.shoulder-fit.glb')
        pending = (output / relative).with_suffix('.pending')
        write_glb(pending, out.doc, out.bytes)
        pending.replace(output / relative)
        part.update(glb=relative.as_posix(), glb_sha256=digest(output / relative))
        repaired += 1

    for upper, shoulder, skin_column in (('11AUPL', '29ASHL', 1), ('12AUPR', '30ASHR', 2)):
        arm = parts.get(by_name.get(f'SK_VIKG_WARR_03_{upper}_HU01'))
        companion = by_name.get(f'SK_ELVN_WARR_03_{shoulder}_HU01')
        if arm is None or companion is None:
            continue
        variants = arm.setdefault('mesh_with_part', {})
        source = Path(arm['glb'])
        relative = source.with_suffix('.sleeve.glb')
        if variants.get(companion) == relative.as_posix() and (output / relative).is_file():
            continue
        fit_viking_sleeve(output, source, relative, skin_column)
        variants[companion] = relative.as_posix()
        repaired += 1

    if repaired:
        # Meshes retain the same part IDs, so existing saved looks can use them.
        pending = path.with_suffix('.pending')
        pending.write_text(json.dumps(catalogue, indent=2) + '\n')
        pending.replace(path)
    return repaired


def uv_colours(uv, properties):
    cells = np.clip((uv * 16).astype(int), 0, 15)
    used = {(u, 15 - v) for u, v in cells.tolist()}
    return [p['id'] for p in properties if not p.get('polygon') and (p['u'], p['v']) in used]


def link(path, source):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.symlink_to(source.resolve())


def part_in_model_space(source, binary, index):
    transform = world(source, index)
    axes = transform[:3, :3]
    scale = np.linalg.norm(axes, axis=0)
    rotation = axes / scale
    out = Buffer(source)
    out.bytes.extend(binary)
    mesh = out.doc['meshes'][source['nodes'][index]['mesh']]
    points = []
    for primitive in mesh['primitives']:
        attrs = primitive['attributes']
        position = accessor(source, binary, attrs['POSITION']) @ axes.T + transform[:3, 3]
        points.append(position)
        attrs['POSITION'] = out.array(position, 'VEC3', bounds=True)
        attrs['NORMAL'] = out.array(accessor(source, binary, attrs['NORMAL']) @ rotation.T, 'VEC3')
        attrs.pop('TANGENT', None)
        for target in primitive.get('targets', []):
            for attr, mapping in (('POSITION', axes), ('NORMAL', rotation)):
                if attr in target:
                    delta = dense_vec3(source, binary, target[attr]) @ mapping.T
                    target[attr] = out.array(delta, 'VEC3', bounds=attr == 'POSITION')
    points = np.concatenate(points)
    return out, [points.min(axis=0).tolist(), points.max(axis=0).tolist()]


def repair_local_space_parts(lab, output, names, suffix):
    path = output / 'catalogue.json'
    catalogue = json.loads(path.read_text())
    stock = lab / 'art'
    profiles = {race: lab / folder for race, _, folder, _, _ in RACES}
    source_parts = json.loads((stock / 'catalogue.json').read_text())['parts']

    @cache
    def fitted_rig(race):
        return Rig(profiles[race] / DEMO), deformation(race)

    @cache
    def corrected_source(part_id):
        source, binary = read(stock / source_parts[part_id]['glb'])
        index, = (i for i, node in enumerate(source['nodes']) if 'mesh' in node)
        return index, *part_in_model_space(source, binary, index)

    for key, part in catalogue['parts'].items():
        if part['name'] not in names:
            continue
        race, part_id = key.split('/')
        index, mesh, bounds = corrected_source(part_id)
        directory = Path('stock') if profiles[race] == stock else Path('races') / race / 'parts'
        relative = directory / f'{part_id}-{suffix}.glb'
        target = output / relative
        pending = target.with_suffix('.pending')
        fit_halfling = race == 'halfling' and part['glb'].endswith('.proportion-fit.glb')
        if profiles[race] == stock:
            write_glb(pending, mesh.doc, mesh.bytes)
        else:
            rig, warp = fitted_rig(race)
            _, bounds = rig.part(mesh.doc, mesh.bytes, mesh.doc['nodes'][index], pending, warp)
        pending.replace(target)
        if fit_halfling:
            fitted = relative.with_suffix('.proportion-fit.glb')
            pending = (output / fitted).with_suffix('.pending')
            fitted_bounds = fit_sidekick_halfling_arms.fit(target, pending, part['slot'])
            pending.replace(output / fitted)
            relative, target = fitted, output / fitted
            bounds = fitted_bounds or bounds
        part.update(glb=relative.as_posix(), bounds=bounds, glb_sha256=digest(target))

    # Keep saved looks keyed to the same catalogue and part IDs.
    pending = path.with_suffix('.pending')
    pending.write_text(json.dumps(catalogue, indent=2) + '\n')
    pending.replace(path)


def helmet_without_axe(source, destination):
    doc, binary = read(source)
    out = Buffer(doc)
    out.bytes.extend(binary)
    mesh, = out.doc['meshes']
    primitive, = mesh['primitives']
    attrs = primitive['attributes']
    positions = accessor(doc, binary, attrs['POSITION'])
    triangles = accessor(doc, binary, primitive['indices']).reshape(-1, 3)
    # Exported UV and normal seams duplicate vertices. Weld by position when
    # finding the two disconnected pieces, keeping the original seams in the GLB.
    points, welded = np.unique(positions.round(5), axis=0, return_inverse=True)
    adjacency = [set() for _ in points]
    for a, b, c in welded[triangles]:
        adjacency[a].update((b, c))
        adjacency[b].update((a, c))
        adjacency[c].update((a, b))
    components = np.full(len(points), -1)
    count = 0
    for start in range(len(points)):
        if components[start] != -1:
            continue
        pending = [start]
        components[start] = count
        while pending:
            for neighbour in adjacency[pending.pop()]:
                if components[neighbour] == -1:
                    components[neighbour] = count
                    pending.append(neighbour)
        count += 1
    if count != 2:
        raise ValueError(f'Expected separate helmet and axe in {source}')
    # The helmet extends lower than the axe in the authored bind pose.
    helmet = components[np.argmin(points[:, 1])]
    kept = triangles[components[welded[triangles[:, 0]]] == helmet]
    vertices, remapped = np.unique(kept, return_inverse=True)
    primitive['indices'] = out.array(remapped.ravel(), 'SCALAR', '<u4', target=34963)
    for name, index in attrs.items():
        values = accessor(doc, binary, index)[vertices]
        dtype = '<u2' if name == 'JOINTS_0' else '<f4'
        attrs[name] = out.array(values, doc['accessors'][index]['type'], dtype,
                                bounds=name == 'POSITION')
    for morph in primitive.get('targets', []):
        for name, index in morph.items():
            morph[name] = out.array(dense_vec3(doc, binary, index)[vertices], 'VEC3')
    write_glb(destination, out.doc, out.bytes)
    kept_positions = positions[vertices]
    return [kept_positions.min(axis=0).tolist(), kept_positions.max(axis=0).tolist()]


def add_axe_free_headwear(output):
    path = output / 'catalogue.json'
    catalogue = json.loads(path.read_text())

    @cache
    def fit(relative):
        variant = relative.with_name(f'{relative.stem}-no-axe.glb')
        destination = output / variant
        pending = destination.with_suffix('.pending')
        bounds = helmet_without_axe(output / relative, pending)
        pending.replace(destination)
        return dict(glb=variant.as_posix(), bounds=bounds, glb_sha256=digest(destination))

    for id, part in list(catalogue['parts'].items()):
        if part['name'] == 'SK_GOBL_FIGT_05_22AHED_GO01':
            catalogue['parts'][f'{id}-no-axe'] = {
                **part,
                **fit(Path(part['glb'])),
                'name': 'Troll Fighter 05 (no axe)',
            }
    pending = path.with_suffix('.pending')
    pending.write_text(json.dumps(catalogue, indent=2) + '\n')
    pending.replace(path)


def fit_viking_back(output):
    path = output / 'catalogue.json'
    catalogue = json.loads(path.read_text())

    @cache
    def fit(relative, scale):
        source, binary = read(output / relative)
        out = Buffer(source)
        out.bytes.extend(binary)
        mesh, = out.doc['meshes']
        positions = [accessor(source, binary, p['attributes']['POSITION'])
                     for p in mesh['primitives']]
        points = np.concatenate(positions)
        # Scale around the upper part of the back-facing mount.
        mount = np.array([0., np.quantile(points[:, 1], .8), points[:, 2].max()])
        fitted_points = []
        for primitive, position in zip(mesh['primitives'], positions, strict=True):
            fitted = mount + (position - mount) * scale + [0., .015, .018]
            fitted_points.append(fitted)
            primitive['attributes']['POSITION'] = out.array(fitted, 'VEC3', bounds=True)
            for morph in primitive.get('targets', []):
                if 'POSITION' in morph:
                    delta = dense_vec3(source, binary, morph['POSITION']) * scale
                    morph['POSITION'] = out.array(delta, 'VEC3')
        variant = relative.with_name(f'{relative.stem}-back-fit.glb')
        destination = output / variant
        pending = destination.with_suffix('.pending')
        write_glb(pending, out.doc, out.bytes)
        pending.replace(destination)
        fitted_points = np.concatenate(fitted_points)
        return dict(glb=variant.as_posix(), glb_sha256=digest(destination),
                    bounds=[fitted_points.min(axis=0).tolist(), fitted_points.max(axis=0).tolist()])

    for key, part in catalogue['parts'].items():
        if part['name'] == 'SK_VIKG_WARR_09_24ABAC_HU01' and not part['glb'].endswith('-back-fit.glb'):
            race = key.split('/')[0]
            scale = {'dwarf': .92, 'halfling': .84}.get(race, 1.)
            part.update(fit(Path(part['glb']), scale))
    pending = path.with_suffix('.pending')
    pending.write_text(json.dumps(catalogue, indent=2) + '\n')
    pending.replace(path)


def restore_polygon_capes(source, output):
    original = json.loads((source / 'catalogue.json').read_text())
    path = output / 'catalogue.json'
    catalogue = json.loads(path.read_text())
    preset_packs = {preset['id']: preset['pack'] for preset in catalogue['presets']}
    restored = {}
    for race, *_ in RACES:
        preset = f'THEIA/Customiser/{race}'
        if preset not in preset_packs:
            continue
        for index in range(3, 16):
            number = f'{index:02d}'
            id = f'POLYGON/{race}/Chr_BackAttachment_{number}'
            part = original['parts'][id]
            if part['slot'] != 24 or part['name'] != f'Cape {number}':
                raise ValueError(f'Expected the fitted back attachment for {id}')
            asset = source / part['glb']
            if digest(asset) != part['glb_sha256']:
                raise ValueError(f'Unexpected asset contents for {id}')
            relative = Path('races') / race / 'capes' / f'cape-{number}.glb'
            destination = output / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            pending = destination.with_suffix('.pending')
            if race == 'halfling':
                fit_sidekick_halfling_arms.fit(asset, pending, part['slot'])
            else:
                shutil.copyfile(asset, pending)
            pending.replace(destination)
            restored[id] = dict(part, glb=relative.as_posix(), packs=[preset_packs[preset]],
                                glb_sha256=digest(destination))

    if restored:
        for filename in ('polygon-palette.rgba', 'polygon-palette.mask'):
            pending = (output / filename).with_suffix('.pending')
            shutil.copyfile(source / filename, pending)
            pending.replace(output / filename)
        catalogue['polygon_palette'] = original['polygon_palette']
        known = {p['id'] for p in catalogue['properties']}
        catalogue['properties'].extend(p for p in original['properties']
                                       if 'polygon' in p and p['id'] not in known)
        catalogue['parts'].update(restored)
        catalogue['retired_accessories'] = [
            id for id in catalogue['retired_accessories'] if id not in restored
        ]
        pending = path.with_suffix('.pending')
        pending.write_text(json.dumps(catalogue, indent=2) + '\n')
        pending.replace(path)


def add_faction_races(output):
    path = output / 'catalogue.json'
    catalogue = json.loads(path.read_text())
    presets = {preset['id']: preset for preset in catalogue['presets']}
    races = []
    for source in catalogue['races']:
        preset = presets[source['preset']]
        preset['body'][0] = float(preset['body'][0] >= 0.5)
        pack = catalogue['packs'][preset['pack']]
        for index, (race_id, name, faction) in enumerate(FACTION_RACES[source['id']]):
            # The first branch keeps the previous preset ID for existing saves.
            if index == 0:
                preset.update(name=name, species=name)
                pack['name'] = name
                preset_id = preset['id']
            else:
                preset_id = f'THEIA/Customiser/{race_id}'
                catalogue['presets'].append(dict(preset, id=preset_id, name=name, species=name))
                pack['presets'].append(preset_id)
            races.append(dict(source, id=race_id, name=name, faction=faction, preset=preset_id))
    order = ('human', 'dwarf', 'aelari', 'korrath', 'orc', 'halfling', 'vaelari', 'vorrath')
    catalogue['races'] = sorted(races, key=lambda race: order.index(race['id']))
    pending = path.with_suffix('.pending')
    pending.write_text(json.dumps(catalogue, indent=2) + '\n')
    pending.replace(path)


def build(lab, output, selected=(), previous_catalogue=None, cape_source=None):
    stock = lab / 'art'
    base = json.loads((stock / 'catalogue.json').read_text())
    output.mkdir(parents=True, exist_ok=False)
    catalogue = {**base, 'packs': [], 'parts': {}, 'presets': [], 'races': [],
                 'sidekick_only': True}
    sources = {}
    for race, label, directory, preset_id, height in RACES:
        if selected and race not in selected:
            continue
        root = lab / directory
        model = root / DEMO
        rig = Rig(model)
        sources[race] = digest(model)
        original = json.loads((root / 'catalogue.json').read_text())
        preset_id = preset_id or original.get('combat_preset') or 'SIDEKICK_Fantasy_Knights/FantasyKnights_01'
        preset = copy.deepcopy(next(p for p in original['presets'] if p['id'] == preset_id))
        if race == 'human':
            hair = next(p for p in base['presets']
                        if p['id'] == 'SIDEKICK_Starter/HumanSpecies_02')
            preset['parts']['2'] = hair['parts']['2']
        profile = root != stock
        warp = deformation(race) if profile else None
        folder = output / 'races' / race
        folder.mkdir(parents=True)
        rig.idle(folder / 'idle.glb')
        pack = len(catalogue['packs'])
        mapped_stock = {}
        pinned = {base['parts'][part]['name']:part for part in preset['parts'].values()}
        exact = {node['name']:node for node in rig.source['nodes'] if 'mesh' in node}
        assets = folder / 'parts'
        if profile:
            assets.mkdir()
        for part_id, part in base['parts'].items():
            if part_id not in preset['parts'].values() and not allowed(race, part):
                continue
            path = stock / part['glb']
            adapted = dict(part, packs=[pack])
            if profile:
                fitted = assets / f'{part_id}.glb'
                if part['name'] in pinned and part['name'] in exact:
                    uv, bounds = rig.part(rig.source, rig.binary, exact[part['name']], fitted)
                else:
                    doc, data = read(path)
                    node, = (n for n in doc['nodes'] if 'mesh' in n)
                    uv, bounds = rig.part(doc, data, node, fitted, warp)
                adapted.update(glb=fitted.relative_to(output).as_posix(), bounds=bounds,
                               glb_sha256=digest(fitted))
            else:
                doc, data = read(path)
                uv = np.vstack([accessor(doc, data, primitive['attributes']['TEXCOORD_0'])
                                for mesh in doc['meshes'] for primitive in mesh['primitives']])
                adapted['glb'] = f'stock/{Path(part["glb"]).name}'
                if not (output / adapted['glb']).is_symlink():
                    link(output / adapted['glb'], path)
            adapted['colour_ids'] = uv_colours(uv, catalogue['properties'])
            key = f'{race}/{part_id}'
            mapped_stock[part_id] = key
            catalogue['parts'][key] = adapted

        equipped = {s:mapped_stock[p] for s,p in preset['parts'].items()}
        if race in ('human', 'elf', 'troll'):
            equipped.pop('22', None)
            equipped.pop('23', None)
        preset.update(id=f'THEIA/Customiser/{race}', name=label, species=label,
                      parts=equipped, pack=pack)
        catalogue['presets'].append(preset)
        catalogue['packs'].append(dict(name=label, presets=[preset['id']]))
        catalogue['races'].append(dict(id=race, name=label, preset=preset['id'],
                                       idle=f'races/{race}/idle.glb', height=height))
        print(f'{label}: {sum(p["packs"] == [pack] for p in catalogue["parts"].values())} parts',
              flush=True)

    catalogue.update(editor_preset=catalogue['presets'][0]['id'], combat_preset=None)
    identity = json.dumps({'sources': sources, 'catalogue': catalogue}, sort_keys=True).encode()
    catalogue['fingerprint'] = hashlib.sha256(identity).hexdigest()
    (output / 'catalogue.json').write_text(json.dumps(catalogue, indent=2) + '\n')
    curate(output, stock)
    repair_local_space_parts(lab, output, LOCAL_SPACE_HAIR, 'hair-fit')
    repair_local_space_parts(lab, output, LOCAL_SPACE_HEADWEAR, 'headwear-fit')
    repair_local_space_parts(lab, output, LOCAL_SPACE_BACK, 'back-fit')
    repair_local_space_parts(lab, output, LOCAL_SPACE_FRONT_BELT, 'front-belt-fit')
    add_faction_races(output)
    repair_orc_shoulders(output)
    repair_halfling_proportions(output)
    add_axe_free_headwear(output)
    fit_viking_back(output)
    if cape_source is not None:
        restore_polygon_capes(cape_source, output)
    if previous_catalogue is not None:
        path = output / 'catalogue.json'
        catalogue = json.loads(path.read_text())
        previous = json.loads(previous_catalogue.read_text())
        catalogue['previous_fingerprint'] = previous['fingerprint']
        path.write_text(json.dumps(catalogue, indent=2) + '\n')


def prepare_player_motion(lab, output):
    """Use native Sidekick base locomotion on the same proportions as the wardrobe."""
    catalogue = json.loads((output / 'catalogue.json').read_text())
    folders = {Path(race['idle']).parent for race in catalogue['races']}
    movement = {name: clip for name, clip in GAME_LOCOMOTION.items() if name not in LOCOMOTION}
    stock_motion = None
    for folder in sorted(folders):
        race = folder.name
        source = {
            'dwarf': 'dwarf-all-animations',
            'orc': 'orc-long-jaw-all-animations',
            'halfling': 'dominion-halfling-all-animations',
        }.get(race, 'art')
        rig = Rig(lab / source / DEMO)
        clips = {name: name for name in ('Idle', 'Walk', 'Run', 'Ready',
                                         'Combo A', 'Combo B', 'Combo C', 'Recover')}
        additional = None
        if source == 'art':
            if stock_motion is None:
                stock_motion = read(lab / 'game-player' / 'character.glb')
            additional = (*stock_motion, {name: name for name in movement})
        else:
            clips.update(movement)
        weapon = (rig.source, rig.binary)
        if race == 'halfling':
            weapon = read(lab / 'dominion-halfling-arm-fit' / DEMO)
        names = {clip['name'] for clip in rig.source['animations']}
        death = next((name for name in ('Death', 'A_MOD_BL_Death_Head_F_Masc') if name in names), None)
        if death:
            clips['Death'] = death
        destination = output / folder / 'player-motion.glb'
        pending = destination.with_suffix('.pending.glb')
        if race == 'halfling':
            temporary = destination.with_suffix('.unfitted.glb')
            try:
                rig.motion(temporary, clips, weapon, additional)
                fit_sidekick_halfling_arms.fit(temporary, pending)
            finally:
                temporary.unlink(missing_ok=True)
        else:
            rig.motion(pending, clips, weapon, additional)
        pending.replace(destination)


def repair_halfling_proportions(output):
    path = output / 'catalogue.json'
    catalogue = json.loads(path.read_text())
    halfling = next((race for race in catalogue['races'] if race['id'] == 'halfling'), None)
    if halfling is None or halfling['idle'].endswith('.proportion-fit.glb'):
        return
    pack = next(p['pack'] for p in catalogue['presets'] if p['id'] == halfling['preset'])
    idle = Path(halfling['idle'])
    fitted_idle = idle.with_suffix('.proportion-fit.glb')
    fit_sidekick_halfling_arms.fit(output / idle, output / fitted_idle)
    halfling['idle'] = fitted_idle.as_posix()
    skin_parts = {}
    for part in catalogue['parts'].values():
        if pack not in part['packs']:
            continue
        source = Path(part['glb'])
        relative = source.with_suffix('.proportion-fit.glb')
        bounds = fit_sidekick_halfling_arms.fit(output / source, output / relative, part['slot'])
        part.update(glb=relative.as_posix(), glb_sha256=digest(output / relative))
        if bounds:
            part['bounds'] = bounds
        if part['slot'] in range(10, 17) and part['name'].startswith(
                ('SK_HUMN_BASE_01_', 'SK_ELVN_BASE_01_', 'SK_GOBL_BASE_01_')):
            skin_parts.setdefault(part['name'][3:7], []).append(part)
    for family in skin_parts.values():
        fit_sidekick_halfling_arms.smooth_skin_seams(
            [(part['slot'], output / part['glb']) for part in family])
        for part in family:
            part['glb_sha256'] = digest(output / part['glb'])
    pending = path.with_suffix('.pending')
    pending.write_text(json.dumps(catalogue, indent=2) + '\n')
    pending.replace(path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lab', type=Path, default=Path('build/sidekick-lab'))
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--race', action='append', choices=[r[0] for r in RACES])
    parser.add_argument('--player-motion-only', action='store_true',
                        help='Prepare the game animation drivers in an existing wardrobe')
    parser.add_argument('--previous-catalogue', type=Path, help='Catalogue used by existing saved looks')
    parser.add_argument('--cape-source', type=Path,
                        help='Prepared catalogue containing the approved POLYGON capes')
    args = parser.parse_args()
    approved = Path('build/sidekick-customiser/approved-capes')
    cape_source = args.cape_source or (approved if approved.is_dir() else None)
    if not args.player_motion_only:
        build(args.lab, args.output, args.race, args.previous_catalogue, cape_source)
    prepare_player_motion(args.lab, args.output)
