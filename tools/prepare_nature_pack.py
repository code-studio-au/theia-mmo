#!/usr/bin/env python3
"""Convert the selected POLYGON Nature FBXs into a local Bevy scenery library."""
import argparse
from collections import defaultdict
from functools import cache
import hashlib
import io
import json
import math
from pathlib import Path
import re
import shutil
import tempfile

import bpy
import bmesh
import numpy as np
from PIL import Image

from add_terrain_house import write_glb
from merge_static_glb import read
from stage_editor_scenery import collision_mesh
from static_geometry import accessor, hierarchy, transformed_bounds
from unity_materials import properties
from unity_package import extract_selected, inspect
from unity_scene import Sources, records
from verify_unity_foliage import normal_error


ROOT = 'Assets/Synty/PolygonNature/'
SELECTION = Path(__file__).resolve().parents[1] / 'content/scenery/nature.models.json'
SOURCE_TYPES = {'.fbx', '.prefab', '.mat', '.png', '.tga'}
BASE_TEXTURES = ('_Albedo_Map', '_Main_Texture', '_Texture_Map', '_BaseMap', '_MainTex')
COLLIDERS = {64, 65, 135, 136}
MAX_LIBRARY_BYTES = 256 * 1024 * 1024
FANTASY_TOWER_MODEL = 'Assets/Synty/PolygonFantasyKingdom/Models/SM_Bld_Preset_Tower_01_Optimized.fbx'
GENERIC_STANDARD_SHADER = '3b44a38ec6f81134ab0f820ac54d6a93'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def prefab_bindings(sources, models):
    choices = defaultdict(dict)
    for path in sorted(sources.manifest['selected']):
        if not path.endswith('.prefab') or '/FX/' in path:
            continue
        document = records(sources.checked(path))
        renderers = {record['fields']['m_GameObject']['fileID']: (key, record['fields'])
                     for key, record in document.items() if record['kind'] == 23}
        lod_zero = {ref['renderer']['fileID'] for record in document.values()
                    if record['kind'] == 205 and record['fields'].get('m_Enabled')
                    for lod in record['fields'].get('m_LODs', [])[:1]
                    for ref in lod.get('renderers', [])}
        collidable = any(record['kind'] in COLLIDERS and record['fields'].get('m_Enabled')
                         and not record['fields'].get('m_IsTrigger') for record in document.values())
        for record in document.values():
            fields = record['fields']
            if record['kind'] != 33 or 'm_Mesh' not in fields or 'm_GameObject' not in fields:
                continue
            model = sources.by_guid.get(fields['m_Mesh'].get('guid'))
            if model not in models:
                continue
            object_id = fields['m_GameObject']['fileID']
            renderer = renderers.get(object_id)
            if (not renderer or not renderer[1].get('m_Enabled')
                    or (lod_zero and renderer[0] not in lod_zero)):
                continue
            name = document[object_id]['fields']['m_Name']
            candidate = choices[model].setdefault(path, dict(slots={}, collidable=collidable))
            candidate['slots'][name] = [sources.by_guid[ref['guid']]
                                        for ref in renderer[1]['m_Materials']]

    bindings = {}
    for model in sorted(models):
        entries = choices[model]
        direct = [path for path in entries if Path(path).stem == Path(model).stem]
        candidates = direct or list(entries)
        if len(candidates) != 1:
            raise ValueError(f'Expected one default prefab for {model}: {candidates}')
        path, = candidates
        bindings[model] = dict(prefab=path, **entries[path])
    return bindings


def material_plan(sources, path):
    fields, = [record['fields'] for record in records(sources.checked(path)).values()
               if record['kind'] == 21]
    saved = fields['m_SavedProperties']
    textures = properties(saved['m_TexEnvs'])
    colours = properties(saved['m_Colors'])
    floats = properties(saved['m_Floats'])
    render_type = (fields.get('stringTagMap') or {}).get('RenderType')
    texture = next((textures[name] for name in BASE_TEXTURES
                    if name in textures and textures[name]['m_Texture'].get('fileID')), None)
    base = colours.get('_BaseColor', colours.get('_Color', dict(r=1, g=1, b=1, a=1)))
    alpha_mode = {'Transparent': 'BLEND', 'TransparentCutout': 'MASK'}.get(render_type, 'OPAQUE')
    cutoff = floats.get('_Mask_Clip_Value', floats.get('_Cutoff', .5))
    if (alpha_mode == 'MASK' and fields['m_Shader'].get('guid') == GENERIC_STANDARD_SHADER
            and '_Alpha_Clip_Threshold' in floats):
        cutoff = floats['_Alpha_Clip_Threshold']
        if cutoff == 0:
            # The shader discards only below its threshold. A zero threshold
            # leaves the atlas solid even where the serialized tint alpha is zero.
            alpha_mode = 'OPAQUE'
            base = dict(base, a=1)
    if '/Water/' in path:
        base = dict(colours['_Water_Shallow_Color'], a=floats['_Water_Opacity'])
    result = {'name': fields['m_Name'], 'alphaMode': alpha_mode,
              'doubleSided': alpha_mode != 'OPAQUE' or floats.get('_Cull') == 0,
              'pbrMetallicRoughness': {'baseColorFactor': [base[k] for k in 'rgba'],
                                       'metallicFactor': 0., 'roughnessFactor': .8}}
    if alpha_mode == 'MASK':
        result['alphaCutoff'] = cutoff
    source_image = None
    if texture:
        if texture['m_Scale'] != dict(x=1, y=1) or texture['m_Offset'] != dict(x=0, y=0):
            result['colour_uv'] = {
                'scale': [texture['m_Scale'][axis] for axis in 'xy'],
                'offset': [texture['m_Offset'][axis] for axis in 'xy'],
            }
        source_image = sources.by_guid[texture['m_Texture']['guid']]
    return result, source_image


def geometry_reference(mesh):
    mesh.calc_loop_triangles()
    uv = mesh.uv_layers.active.data
    triangles = []
    for triangle in mesh.loop_triangles:
        corners = []
        for loop in triangle.loops:
            point = mesh.vertices[mesh.loops[loop].vertex_index].co
            normal = mesh.corner_normals[loop].vector.normalized()
            u, v = uv[loop].uv
            corners.append((point.x, point.z, -point.y, u, 1. - v, normal.x, normal.z, -normal.y))
        triangles.append(corners)
    return triangles


def remove_degenerate_faces(mesh):
    if all(polygon.area > 0 for polygon in mesh.polygons):
        return 0
    editable = bmesh.new()
    try:
        editable.from_mesh(mesh)
        invalid = [face for face in editable.faces if face.calc_area() == 0]
        bmesh.ops.delete(editable, geom=invalid, context='FACES_ONLY')
        editable.to_mesh(mesh)
        return len(invalid)
    finally:
        editable.free()


@cache
def texture_payload(source):
    with Image.open(source) as image:
        if image.format not in {'PNG', 'TGA', 'JPEG'} or max(image.size) > 8192:
            raise ValueError(f'Unsupported base texture: {source.name}')
        if image.format == 'PNG' and max(image.size) <= 4096:
            image.verify()
            return source.read_bytes()
        # Encode Unity textures as glTF PNGs and preserve transparency in the atlas.
        scaled = image.convert('RGBA')
        scaled.thumbnail((4096, 4096), Image.Resampling.LANCZOS)
        buffer = io.BytesIO()
        scaled.save(buffer, 'PNG')
        return buffer.getvalue()


def embed_materials(document, binary, bindings, sources, plans):
    data = bytearray(binary)
    images = {}
    colour_uv = {}
    for material in document['materials']:
        name = material['name']
        path, _ = bindings[name]
        if path not in plans:
            plans[path] = material_plan(sources, path)
        plan, source_image = plans[path]
        material.clear()
        material.update(plan, name=name)
        transform = material.pop('colour_uv', None)
        colour_uv[name] = {'colour_uv': transform}
        material['pbrMetallicRoughness'] = dict(plan['pbrMetallicRoughness'])
        if source_image is None:
            continue
        if source_image not in images:
            payload = texture_payload(sources.checked(source_image))
            view = len(document['bufferViews'])
            document['bufferViews'].append(dict(buffer=0, byteOffset=len(data), byteLength=len(payload)))
            data.extend(payload)
            data.extend(b'\0' * (-len(data) % 4))
            images[source_image] = len(document.setdefault('images', []))
            document['images'].append(dict(bufferView=view, mimeType='image/png', name=Path(source_image).stem))
            document.setdefault('textures', []).append(dict(source=images[source_image]))
        material['pbrMetallicRoughness']['baseColorTexture'] = dict(index=images[source_image])
    document['buffers'][0]['byteLength'] = len(data)
    if any(branch['colour_uv'] is not None for branch in colour_uv.values()):
        from foliage_colour_uv import apply
        for mesh in document['meshes']:
            for primitive in mesh['primitives']:
                material = document['materials'][primitive['material']]
                if colour_uv[material['name']]['colour_uv'] is not None:
                    # Standard pack materials use no source lightmap UV channel.
                    primitive['attributes'].pop('TEXCOORD_1', None)
        updated, data = apply(document, data, colour_uv)
        document.clear()
        document.update(updated)
    return bytes(data)


def bind_consolidated_tower(placements, slots, info, metadata):
    # The legacy prefab still names two opaque parts. The updated FBX joins them
    # and retains the separate glazing mesh.
    target = Path(FANTASY_TOWER_MODEL).stem
    if set(info['meshes']) != {target, 'SM_Bld_Preset_Tower_01_Glass'}:
        return placements, {}
    old_names = {target + '_MeshPart0', target + '_MeshPart1'}
    legacy = metadata.get('fileIDToRecycleName', {})
    parts = [(legacy[placement[0]], key) for key, placement in placements.items()
             if legacy.get(placement[0]) in old_names]
    if len(parts) != 2 or {name for name, _ in parts} != old_names:
        return placements, {}
    first, second = (key for _, key in sorted(parts))
    if placements[first][1:] != placements[second][1:] or slots[first] != slots[second]:
        raise ValueError('Consolidated tower parts have differing transforms or materials')
    return ({key: pose for key, pose in placements.items() if key != second},
            {placements[first][0]: dict(info['meshes'][target], kind='Mesh')})


def model_bindings(sources, model, binding):
    placements = binding.get('placements')
    slots = binding['slots']
    if placements is None and not binding.get('renderer_ids'):
        return slots, None, set()

    from unity_model_ids import bound_candidates, identity
    fbx = sources.checked(model)
    metadata = sources.metadata(model)['ModelImporter']
    info = identity(fbx)
    if binding.get('single_identity_draw') and len(info['meshes']) == 1:
        return {'': next(iter(slots.values()))}, None, set()
    if placements is None and len(info['meshes']) == len(slots) == 1:
        return {'': next(iter(slots.values()))}, None, set()
    consolidated = {}
    if placements is not None and model == FANTASY_TOWER_MODEL:
        placements, consolidated = bind_consolidated_tower(placements, slots, info, metadata)
    referenced = set(slots) if placements is None else {file_id for file_id, _, _ in placements.values()}
    identities, _ = bound_candidates(info, metadata, referenced=referenced - consolidated.keys())
    identities = identities | consolidated
    if placements is None:
        excluded = set()
        for name in info['meshes']:
            lod = re.fullmatch(r'(.*LOD)[1-9][0-9]*', name)
            if lod and lod[1] + '0' in info['meshes']:
                excluded.add(name)
        mapped = {}
        unbound = []
        for file_id, paths in slots.items():
            target = identities.get(file_id)
            if not target or target['kind'] != 'MeshRenderer' or target['model'] is None:
                unbound.append(file_id)
                continue
            name = info['models'][target['model']]['name']
            if name in excluded:
                continue
            if name in mapped:
                raise ValueError(f'Duplicate FBX renderer name {name}')
            mapped[name] = paths
        if unbound and set(mapped) != set(info['meshes']) - excluded:
            raise ValueError(f'Unbound FBX renderer IDs {unbound}')
        return mapped, None, excluded

    from mathutils import Matrix
    from unity_fbx_static import require_identity_geometry
    from unity_geometry import converted_matrix
    settings = metadata['meshes']
    scale = settings.get('globalScale')
    legacy_scale = (metadata.get('serializedVersion') == 18
                    and settings.get('useFileScale') == 1 and scale == 100)
    if ((scale != 1 and not legacy_scale) or settings.get('useFileUnits') != 1
            or settings.get('bakeAxisConversion', 0) != 0):
        raise ValueError('Prefab transforms need qualified FBX units and axes')
    up = Matrix.Rotation(math.pi / 2., 4, 'X')
    down = up.inverted()
    draws = []
    checked = set()
    for key, (file_id, pose, model_root) in placements.items():
        target = identities.get(file_id)
        if not target or target['kind'] != 'Mesh':
            raise ValueError(f'Unbound FBX mesh ID {file_id}')
        target_name = info['models'][target['model']]['name']
        if target['model'] not in checked:
            require_identity_geometry(fbx, target['model'])
            checked.add(target['model'])
        world = up @ Matrix(converted_matrix(pose).tolist()) @ down @ Matrix.Scale(scale, 4)
        draws.append((target_name, slots[key], world, model_root))
    return None, draws, set()


def import_model_draws(sources, model, binding):
    bound_slots, placements, excluded = model_bindings(sources, model, binding)
    previous = set(bpy.context.scene.objects)
    bpy.ops.import_scene.fbx(filepath=str(sources.checked(model)), use_anim=False, use_custom_props=False,
                             bake_space_transform=placements is not None)
    imported = [obj for obj in bpy.context.scene.objects if obj not in previous]
    meshes = {obj.name: obj for obj in imported if obj.type == 'MESH'}
    if placements is None:
        draws = []
        for name, obj in meshes.items():
            if name in excluded:
                continue
            paths = bound_slots.get(name)
            if paths is None and len(meshes) == len(bound_slots) == 1:
                paths, = bound_slots.values()
            draws.append((obj, paths, obj.matrix_world.copy(), model))
        return draws
    by_name = {obj.name: obj for obj in imported}
    for obj in imported:
        obj.name = 'Unity source object'
    draws = []
    for name, paths, world, model_root in placements:
        if name not in meshes:
            raise ValueError(f'Imported mesh name does not match Unity references: {name}')
        if model_root is not None:
            if model_root not in by_name:
                raise ValueError(f'Imported root does not match Unity references: {model_root}')
            world = world @ by_name[model_root].matrix_world.inverted() @ meshes[name].matrix_world
        obj = meshes[name].copy()
        obj.data = meshes[name].data.copy()
        bpy.context.collection.objects.link(obj)
        draws.append((obj, paths, world, model))
    return draws


def read_geometry_triangles(document, binary):
    triangles = []
    for primitive in document['meshes'][0]['primitives']:
        attributes = primitive['attributes']
        indices = accessor(document, binary, primitive['indices']).ravel().reshape(-1, 3)
        points = accessor(document, binary, attributes['POSITION'])[indices]
        uv = accessor(document, binary, attributes['TEXCOORD_0'])[indices]
        normals = accessor(document, binary, attributes['NORMAL'])[indices]
        triangles.extend(np.concatenate([points, uv, normals], axis=2))
    return triangles


def corner_geometry(mesh, name, reference):
    """Preserve source corners when the standard exporter changes their normals."""
    groups = defaultdict(list)
    repaired = removed = 0
    expected = []
    for triangle, packet in zip(mesh.loop_triangles, reference, strict=True):
        corners = np.array(packet, dtype=np.float32)
        points = corners[:, :3].astype(float)
        cross = np.cross(points[1] - points[0], points[2] - points[0])
        area = np.linalg.norm(cross)
        if area == 0:
            removed += 1
            continue
        bad_normals = ~np.isfinite(corners[:, 5:]).all(axis=1) | (np.linalg.norm(corners[:, 5:], axis=1) < 1e-8)
        corners[bad_normals, 5:] = cross / area
        repaired += int(bad_normals.sum())
        if not np.isfinite(corners).all():
            raise ValueError('Invalid static mesh corner')
        groups[triangle.material_index].append(corners)
        expected.append(corners)
    if not expected:
        raise ValueError('No valid static mesh triangles')

    document = dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=[0])],
                    nodes=[dict(name=name, mesh=0)], meshes=[dict(name=name, primitives=[])],
                    buffers=[], bufferViews=[], accessors=[], materials=[])
    binary = bytearray()

    def append(values, component_type, kind, target, bounds=False):
        view = len(document['bufferViews'])
        document['bufferViews'].append(dict(buffer=0, byteOffset=len(binary),
                                            byteLength=values.nbytes, target=target))
        binary.extend(values.tobytes())
        index = len(document['accessors'])
        entry = dict(bufferView=view, componentType=component_type, count=len(values), type=kind)
        if bounds:
            entry.update(min=values.min(axis=0).tolist(), max=values.max(axis=0).tolist())
        document['accessors'].append(entry)
        return index

    for slot, packets in sorted(groups.items()):
        corners = np.asarray(packets, dtype='<f4').reshape(-1, 8)
        material = len(document['materials'])
        document['materials'].append(dict(name=mesh.materials[slot].name))
        attributes = dict(
            POSITION=append(corners[:, :3], 5126, 'VEC3', 34962, bounds=True),
            TEXCOORD_0=append(corners[:, 3:5], 5126, 'VEC2', 34962),
            NORMAL=append(corners[:, 5:], 5126, 'VEC3', 34962),
        )
        indices = append(np.arange(len(corners), dtype='<u4'), 5125, 'SCALAR', 34963)
        document['meshes'][0]['primitives'].append(dict(attributes=attributes, indices=indices,
                                                        material=material, mode=4))
    document['buffers'].append(dict(byteLength=len(binary)))
    normal_difference = normal_error(expected, read_geometry_triangles(document, binary))
    return document, binary, normal_difference, len(expected), repaired, removed


def fbx_material_plan(material):
    if material is None:
        raise ValueError('An unbound FBX material slot has no source surface')
    shaders = [node for node in material.node_tree.nodes if node.type == 'BSDF_PRINCIPLED'] if material.use_nodes else []
    if len(shaders) == 1:
        shader, = shaders
        base = list(shader.inputs['Base Color'].default_value)
        roughness = float(shader.inputs['Roughness'].default_value)
    else:
        base = list(material.diffuse_color)
        roughness = float(material.roughness)
    if not all(math.isfinite(value) and 0 <= value <= 1 for value in [*base, roughness]):
        raise ValueError('Unbound FBX slot surface is outside the PBR range')
    return ({
        'name': material.name,
        'alphaMode': 'BLEND' if base[3] < 1. else 'OPAQUE',
        'pbrMetallicRoughness': {'baseColorFactor': base, 'metallicFactor': 0., 'roughnessFactor': roughness},
    }, None)


def export_model(sources, model, binding, output, scratch, plans, *, scenery=None):
    parts = binding.get('parts', {model: binding})
    name = Path(binding['prefab'] if len(parts) > 1 else model).stem
    bpy.ops.wm.read_factory_settings(use_empty=True)
    draws = [draw for path, part in parts.items() for draw in import_model_draws(sources, path, part)]
    if not draws:
        raise ValueError('Model has no meshes')
    bpy.ops.object.select_all(action='DESELECT')
    slots = {}
    replacements = {}
    layered = {}
    source_material_fallbacks = []
    for obj, paths, world, model_path in draws:
        if binding.get('rest_pose') and all(modifier.type == 'ARMATURE' for modifier in obj.modifiers):
            for modifier in list(obj.modifiers):
                obj.modifiers.remove(modifier)
        if binding.get('use_basis_shape') and obj.data.shape_keys:
            basis = obj.data.shape_keys.reference_key
            for vertex, point in zip(obj.data.vertices, basis.data, strict=True):
                vertex.co = point.co
            obj.shape_key_clear()
        if obj.modifiers or obj.data.shape_keys or (obj.find_armature() and not binding.get('rest_pose')):
            raise ValueError('Expected a static rest mesh')
        if paths and len(set(paths)) == 1 and len(paths) < len(obj.data.materials):
            paths = paths[:1] * len(obj.data.materials)
        if (paths and len(paths) < len(obj.data.materials)
                and all(polygon.material_index < len(paths) for polygon in obj.data.polygons)):
            while len(obj.data.materials) > len(paths):
                obj.data.materials.pop(index=len(obj.data.materials) - 1)
        if scenery is not None and paths and len(paths) < len(obj.data.materials):
            # Unity can leave trailing FBX submeshes without prefab material overrides.
            paths = list(paths)
            for slot in range(len(paths), len(obj.data.materials)):
                material = obj.data.materials[slot]
                plan = f'FBX/{model_path}/{obj.name}/{slot}'
                plans[plan] = fbx_material_plan(material)
                paths.append(plan)
                source_material_fallbacks.append({'object': obj.name, 'slot': slot,
                                                  'material': material.name})
        material_count = len(obj.data.materials)
        if not paths or not material_count or len(paths) < material_count or (scenery is None and len(paths) != material_count):
            raise ValueError(f'FBX and prefab material slots differ: {obj.name}; '
                             f'FBX {[m.name if m else None for m in obj.data.materials]}; Unity {paths}')
        for index, path in enumerate(paths[:material_count]):
            source_slot = obj.data.materials[index]
            trunk = bool(source_slot and source_slot.name.casefold() == 'trunk')
            extras = []
            if index == material_count - 1:
                # Unity draws extra MeshRenderer materials over the final submesh.
                for extra in paths[material_count:]:
                    if plans[extra][0]['alphaMode'] == 'OPAQUE':
                        # The last opaque pass covers every earlier pass on this submesh.
                        path = extra
                        extras.clear()
                        continue
                    previous = extras[-1] if extras else path
                    if extra != previous or plans[extra][0]['alphaMode'] == 'BLEND':
                        extras.append(extra)
            key = path, trunk, tuple(extras)
            if key not in replacements:
                label = f'{Path(path).stem}-{len(slots)}'
                slots[label] = (path, trunk)
                if extras:
                    layered[label] = extras
                replacements[key] = bpy.data.materials.new(label)
            obj.data.materials[index] = replacements[key]
        obj.parent = None
        obj.matrix_world = world
        obj.select_set(True)
    bpy.context.view_layer.objects.active = draws[0][0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(draws) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = name
    degenerate_faces = remove_degenerate_faces(obj.data)
    expected = geometry_reference(obj.data)
    geometry = scratch / 'geometry.glb'
    bpy.ops.export_scene.gltf(filepath=str(geometry), export_format='GLB', use_selection=True,
                              export_animations=False, export_skins=False, export_lights=False,
                              export_cameras=False, export_vertex_color='NONE')
    document, binary = read(geometry)
    _, transforms = hierarchy(document)
    if len(document['nodes']) != 1 or len(document['meshes']) != 1 or not np.array_equal(transforms[0], np.eye(4)):
        raise ValueError('Expected one baked identity mesh node')
    actual = read_geometry_triangles(document, binary)
    triangles = len(actual)
    repaired = removed = 0
    try:
        normal_difference = normal_error(expected, actual)
    except ValueError:
        if scenery is None:
            raise
        document, binary, normal_difference, triangles, repaired, removed = corner_geometry(obj.data, name, expected)
    primitives = document['meshes'][0]['primitives']
    added_passes = 0
    for primitive in list(primitives):
        label = document['materials'][primitive['material']]['name']
        for path in layered.get(label, ()):
            name_for_pass = f'{Path(path).stem}-layer-{len(slots)}'
            slots[name_for_pass] = (path, False)
            index = len(document['materials'])
            document['materials'].append(dict(name=name_for_pass))
            primitives.append(dict(primitive, attributes=dict(primitive['attributes']), material=index))
            triangles += document['accessors'][primitive['indices']]['count'] // 3
            added_passes += 1
    bounds = transformed_bounds(document, binary, 0, np.eye(4))
    category = Path(binding['prefab']).parent.name
    folded_name = name.casefold()
    if any(part in folded_name for part in ('skybox', 'skydome', 'cloud', 'background')):
        category = 'Backdrops'
    elif any(part in folded_name for part in ('river_plane', 'env_lake', 'ocean_plane')):
        category = 'Water'
    elif folded_name.startswith('sm_env_bridge_'):
        category = 'Bridges'
    bound = 2048 if scenery or category in ('Backdrops', 'Water', 'Bridges') else 128
    if not np.isfinite(bounds).all() or np.abs(bounds).max() > bound or not 1 <= triangles <= 65536:
        raise ValueError(f'Model exceeds scenery bounds or triangles: {bounds.tolist()}')
    binary = embed_materials(document, binary, slots, sources, plans)
    finished = scratch / 'finished.glb'
    write_glb(document, binary, finished)
    payload = finished.read_bytes()
    sha = digest(payload)
    (output / f'{sha}.glb').write_bytes(payload)
    entry = dict(id='synty.nature.' + name.removeprefix('SM_').lower().replace('_', '-'),
                 name=re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', name.removeprefix('SM_').replace('_', ' ')),
                 category=category, file=f'{sha}.glb', bytes=len(payload), sha256=sha,
                 bounds=bounds.tolist(), triangles=triangles,
                 source=dict(model=model, prefab=binding['prefab'], archive_sha256=sources.manifest['archive_sha256'],
                             materials=sorted({path for path, _ in slots.values()}),
                             profile='nature-static-pbr-v1', normal_error=normal_difference,
                             degenerate_faces_removed=degenerate_faces),
                 collision=dict(kind='decorative'))
    if scenery:
        entry.update(id=scenery['id'], name=scenery['name'],
                     category=category if category in ('Backdrops', 'Water', 'Bridges') else scenery['category'])
        entry['source'].update(scenery['source'], profile='synty-pack-static-pbr-v1')
    if len(parts) > 1:
        entry['source']['models'] = sorted(parts)
    if repaired or removed:
        entry['source'].update(repaired_corner_normals=repaired, degenerate_triangles_removed=removed)
    if binding.get('rest_pose'):
        entry['source']['rest_pose'] = True
    if source_material_fallbacks:
        entry['source']['fbx_surface_fallbacks'] = source_material_fallbacks
    if added_passes:
        entry['source']['layered_material_passes'] = added_passes
    if binding['collidable'] and (scenery or category in ('Props', 'Rocks', 'Terrain', 'Trees')):
        primitives = document['meshes'][0]['primitives']
        if category == 'Trees':
            primitives = [p for p in primitives if slots[document['materials'][p['material']]['name']][1]]
        if primitives:
            shapes = dict(meshes=[dict(primitives=primitives)], materials=document['materials'],
                          bufferViews=document['bufferViews'], accessors=document['accessors'])
            mesh = collision_mesh(shapes, binary)
            mesh_sha = digest(mesh)
            mesh_name = f'{mesh_sha}.collision.json'
            (output / mesh_name).write_bytes(mesh)
            entry['collision'] = dict(kind='triangle_mesh', file=mesh_name, bytes=len(mesh), sha256=mesh_sha)
    return entry


def include_base(output, asset_entries, base):
    root = base.resolve().parent
    catalog = json.loads(base.read_text())
    for entry in catalog['assets']:
        existing = asset_entries.get(entry['id'])
        if existing:
            if existing['sha256'] != entry['sha256'] or existing['collision'] != entry['collision']:
                raise ValueError(f'Conflicting base scenery ID: {entry["id"]}')
            continue
        for payload in (entry, entry['collision']):
            if 'file' not in payload:
                continue
            path = (root / payload['file']).resolve(strict=True)
            if path.parent != root:
                raise ValueError('Base library payload escapes its root')
            data = path.read_bytes()
            if len(data) != payload['bytes'] or digest(data) != payload['sha256']:
                raise ValueError(f'Base library payload differs: {path}')
            (output / payload['file']).write_bytes(data)
        asset_entries[entry['id']] = entry
    wildlife = root / 'wildlife'
    if wildlife.is_dir():
        shutil.copytree(wildlife, output / 'wildlife', dirs_exist_ok=True)


def prepare(archive, output, bases, work):
    models = set(json.loads(SELECTION.read_text()))
    inventory = inspect(archive)
    selected = sorted(name for name in inventory if name.startswith(ROOT) and Path(name).suffix in SOURCE_TYPES)
    if not models.issubset(selected) or len(models) != 202:
        raise ValueError('Expected the complete 202-model Nature selection')
    extract_selected(archive, work / 'source', selected, include_meta=True)
    sources = Sources(work / 'source')
    bindings = prefab_bindings(sources, models)
    assets, plans = {}, {}
    staged = work / 'library'
    staged.mkdir()
    for base in bases:
        include_base(staged, assets, base)
    for index, model in enumerate(sorted(models), 1):
        try:
            with tempfile.TemporaryDirectory(dir=work) as folder:
                entry = export_model(sources, model, bindings[model], staged, Path(folder), plans)
        except Exception as error:
            raise ValueError(f'Could not convert {model}: {error}') from error
        if entry['id'] in assets:
            raise ValueError(f'Duplicate scenery ID {entry["id"]}')
        assets[entry['id']] = entry
        print(f'{index}/{len(models)} {entry["id"]} {entry["triangles"]} triangles', flush=True)
    total = sum(entry['bytes'] + entry['collision'].get('bytes', 0) for entry in assets.values())
    if len(assets) > 512 or total > MAX_LIBRARY_BYTES:
        raise ValueError(f'Nature library exceeds editor budget: {len(assets)} assets, {total} bytes')
    (staged / 'catalog.json').write_text(json.dumps(dict(schema=1, id='theia.scenery.nature',
                                                       assets=list(assets.values())), indent=2) + '\n')
    staged.rename(output)
    print(json.dumps(dict(converted=len(models), assets=len(assets), bytes=total, catalog=str(output / 'catalog.json'))))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--base', type=Path, action='append', default=[],
                        help='Optional existing local catalogues in preferred order')
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        parser.error('Choose a new output directory')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.nature-import-', dir=output.parent) as folder:
        prepare(args.archive, output, args.base, Path(folder))
