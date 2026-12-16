#!/usr/bin/env python3
"""Import Covenant landmarks and recover PBR materials from Unity shader graphs.

Run with build/blender-tools/bin/python after covenant_import.py. All derived
GLBs and the catalogue stay in the local build tree. Source files are immutable.
"""
from collections import defaultdict
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from browse_synty_packs import prefab_cards
from covenant_library import ROOT, DOWNLOADS, LOCAL, read, read_glb, write
from unity_materials import properties
from unity_package import extract_selected
from unity_scene import records

CACHE = LOCAL / 'landmark-imports'
PACKS = {
    'Knights': ('knights', '''Bld_Castle_Tower_03 Bld_Church_Tower_03 Bld_Castle_Roof_Spire_01
        Bld_Castle_Wall_Gate_01 Prop_Statue_01'''),
    'Viking Realm': ('saga', '''Bld_Arch_01 Veh_Wagon_01 Prop_Statue_02 Prop_Statue_03'''),
    'Pirates': ('isles', '''Bld_Cuba_Hall_Tower_01 Prop_Fountain_01 Env_Sunflower_01'''),
    'Samurai': ('lion', 'Prop_Statue_Lion_01'),
    'Tropical Jungle': ('jungle', 'Bld_Ruins_Archway_01 Env_Flowers_03 Env_Flowers_04'),
}
# The old static models use centimetres. The fountain in the same pack
# already has a scaled prefab transform, so leave it in metres.
CENTIMETRES = {'isles/SM_Bld_Cuba_Hall_Tower_01', 'isles/SM_Env_Sunflower_01',
               'lion/SM_Prop_Statue_Lion_01'}
MILL = 'meadow/SM_Bld_Windmill_01'
CART = 'kingdom/SM_Veh_Cart_03'
COACH = 'kingdom/SM_Veh_TraderWagon_01'
PIVOTS = {
    MILL, CART, COACH, 'saga/SM_Veh_Wagon_01', 'kingdom/SM_Prop_Well_01',
    'camp/SM_Bld_Mine_Wheel_01', 'elven/SM_Bld_Gazebo_02', 'enchanted/SM_Env_Tree_House_01',
}
BOARD = 'kingdom/SM_Prop_Quest_Board_01'
POSTERS = 'kingdom/SM_Prop_Quest_Board_01_Posters_01'
# These cliff meshes also occur in Stoneford and Valecrown. Their default
# glacier uses Unity refraction and an opaque white fallback. Use the exposed
# rock faces of two stone shaders from the same Alpine package throughout.
ALPINE_STONE = {
    'alpine/SM_Env_Rock_Cliff_03': 'MossRock_Triplanar',
    'alpine/SM_Env_Rock_Cliff_05': 'Grass_Rock_Tri_03',
}
RECOVER = (
    MILL, BOARD, CART, COACH, 'kingdom/SM_Prop_Well_01', 'camp/SM_Bld_Mine_Wheel_01', 'elven/SM_Bld_Gazebo_02',
    'meadow/SM_Env_CropField_Clump_01', 'fen/SM_Env_Reeds_01', 'fen/SM_Env_Reeds_02',
    'fen/SM_Env_Tree_Mangrove_01', 'fen/SM_Bld_Shack_Ruins_01',
    'elven/SM_Env_Bridge_Statue', 'enchanted/SM_Env_Tree_House_01',
    'alpine/SM_Env_Rock_Cliff_03', 'alpine/SM_Env_Rock_Cliff_05',
    'alpine/SM_Env_Rock_River_01', 'alpine/SM_Env_Rock_Pebbles_02',
    'enchanted/SM_Env_Dirt_Cliff_03', 'enchanted/SM_Env_Moss_Lumps_02',
    'enchanted/SM_Env_Mushroom_04', 'enchanted/SM_Env_Log_03',
    'elven/SM_Env_Rock_Cliff_02', 'elven/SM_Env_Rock_Cliff_04',
)


def convert(packs=PACKS):
    available = {Path(p['package']).parent.name: p for p in read(LOCAL / 'packages.json')}
    selected = {}
    for folder, (slug, names) in packs.items():
        pack = available[folder + ' Pack']
        digest = pack['sha256']
        inventory = read(LOCAL / 'packages' / f'{digest}.json')
        cards = {Path(c['path']).stem: c['guid'] for c in prefab_cards(inventory)[0]}
        wanted = ['SM_' + name for name in names.split()]
        if missing := set(wanted) - cards.keys():
            raise ValueError(f'{folder} has no supported static prefab for {sorted(missing)}')
        directory = CACHE / 'converted' / digest
        requested = [cards[n] for n in wanted if not (directory / cards[n] / 'catalog.json').is_file()]
        if requested:
            run([ROOT / 'build/blender-tools/bin/python', ROOT / 'tools/browse_synty_packs.py',
                 'convert', DOWNLOADS / pack['package'], CACHE], check=True, text=True,
                input=json.dumps(dict(archive_hash=digest, pack=pack['package'], ids=requested)))
        for name in wanted:
            path = directory / cards[name] / 'catalog.json'
            if not path.is_file():
                raise ValueError(f'Failed converting {folder}/{name} ({cards[name]}), see THEIA_PACK log')
            item, = read(path)['assets']
            if item['source']['archive_sha256'] != digest or item['source']['prefab_guid'] != cards[name]:
                raise ValueError(f'Wrong cached source for {folder}/{name}')
            selected[slug + '/' + name] = dict(item, root=str(path.parent.relative_to(ROOT)))
    return selected


def shader_inputs(pack, digest, names, directory, geometry):
    """Read exactly the source colour textures referenced by the selected material slots."""
    index = read(LOCAL / 'packages' / f'{digest}.json')
    archive = DOWNLOADS / pack
    extract_selected(archive, directory / 'materials', sorted(names | geometry), verified_index=(digest, index))
    paths = {entry['guid']: name for name, entry in index.items()}
    settings, textures = {}, set()
    for name in sorted(names):
        fields, = [r['fields'] for r in records(directory / 'materials' / name).values() if r['kind'] == 21]
        saved = fields['m_SavedProperties']
        floats = properties(saved['m_Floats'])
        bindings = {}
        for slot, item in properties(saved['m_TexEnvs']).items():
            if slot not in ('_Base_Texture', '_Trunk_Texture', '_Leaf_Texture', '_Triplanar_Texture_Side'):
                continue
            if guid := item['m_Texture'].get('guid'):
                if item['m_Scale'] != dict(x=1, y=1) or item['m_Offset'] != dict(x=0, y=0):
                    raise ValueError(f'Unsupported texture transform in {name}/{slot}')
                bindings[slot] = paths[guid]
                textures.add(paths[guid])
        settings[Path(name).stem] = bindings, floats, properties(saved['m_Colors'])
    if textures:
        extract_selected(archive, directory / 'textures', sorted(textures), verified_index=(digest, index))
    return settings


def add_image(document, binary, material, path, cache, *, mask_only=False):
    from prepare_nature_pack import texture_payload

    if path not in cache:
        data = texture_payload(path)
        if mask_only:
            # Flat colour foliage uses only this texture's coverage channel.
            with Image.open(BytesIO(data)) as mask:
                white = Image.new('RGBA', mask.size, 'white')
                white.putalpha(mask.getchannel('A'))
                output = BytesIO()
                white.save(output, 'PNG')
                data = output.getvalue()
        images = document.setdefault('images', [])
        textures = document.setdefault('textures', [])
        views = document['bufferViews']
        cache[path] = len(textures)
        textures.append(dict(source=len(images)))
        images.append(dict(bufferView=len(views), mimeType='image/png', name=path.stem))
        views.append(dict(buffer=0, byteOffset=len(binary), byteLength=len(data)))
        binary.extend(data)
        binary.extend(bytes(-len(binary) % 4))
    material['pbrMetallicRoughness']['baseColorTexture'] = dict(index=cache[path])


def split_leaves(doc, binary, primitive):
    """Separate leaf cards and bark in the shared mangrove and willow shader.

    Cards span at least 37% of their own texture. Bark triangles stay within
    six percent of the main colour atlas. Keep the original vertex attributes
    and partition their index buffer into two disjoint glTF accessors.
    """
    from static_geometry import accessor

    idx = primitive['indices']
    indices = accessor(doc, binary, idx).reshape(-1, 3)
    uv = accessor(doc, binary, primitive['attributes']['TEXCOORD_0'])
    span = np.ptp(uv[indices], axis=1).max(axis=1)
    leaves = span >= 0.35
    if leaves.all() or not leaves.any() or span[~leaves].max() > 0.06:
        raise ValueError('Unfamiliar leaf and bark UVs, check the source model')
    indices[:] = np.concatenate((indices[~leaves], indices[leaves]))
    bark = doc['accessors'][idx]
    leaf = bark.copy()
    bark['count'] = int((~leaves).sum() * 3)
    leaf['count'] -= bark['count']
    leaf['byteOffset'] = leaf.get('byteOffset', 0) + bark['count'] * indices.itemsize
    parts = doc['meshes'][0]['primitives']
    parts.append(dict(primitive, attributes=primitive['attributes'].copy(),
                      indices=len(doc['accessors']), material=len(doc['materials'])))
    doc['accessors'].append(leaf)
    material = deepcopy(doc['materials'][primitive['material']])
    material['name'] += '-leaves'
    doc['materials'].append(material)
    return material


def tint_canopy(doc, binary, material, colours):
    """Bake the Enchanted Willow's two-tone leaves into standard vertex colours."""
    from static_geometry import accessor

    cards = doc['meshes'][0]['primitives'][-1]
    attrs = cards['attributes']
    points = accessor(doc, binary, attrs['POSITION'])
    indices = accessor(doc, binary, cards['indices'])
    y = points[:, 1]
    bottom, top = y[indices].min(), y[indices].max()
    low, high = (np.array([colours[key][c] for c in 'rgb'])
                 for key in ('_Emissive_2_Color', '_Emissive_Color'))
    # Vary the transition within the crown, keeping the dangling sprays blue.
    u = (y - bottom) / (top - bottom)
    t = np.clip((u + 0.10*np.sin(points[:, 0]*2 + points[:, 2]) - 0.19)*1.45, 0., 1.)
    pigment = low + (high - low) * t[:, None]
    rgba = np.full((len(y), 4), 255, np.uint8)
    rgba[:, :3] = np.rint(pigment*255).astype(np.uint8)
    attrs['COLOR_0'] = len(doc['accessors'])
    doc['accessors'].append(dict(bufferView=len(doc['bufferViews']), componentType=5121,
                                 count=len(y), type='VEC4', normalized=True))
    doc['bufferViews'].append(dict(buffer=0, byteOffset=len(binary), byteLength=rgba.nbytes, target=34962))
    material['emissiveFactor'] = ((low + high)*0.065).tolist()
    del y, indices, points
    binary.extend(rgba.tobytes())


def project_stone(doc, binary, primitive, tiling):
    """Bake dominant-axis UVs using the source material's rock texture and tiling."""
    from static_geometry import accessor

    attrs = primitive['attributes']
    points = accessor(doc, binary, attrs['POSITION'])
    axis = np.abs(accessor(doc, binary, attrs['NORMAL'])).argmax(axis=1)
    uv = accessor(doc, binary, attrs['TEXCOORD_0'])
    uv[:, 0] = np.where(axis == 0, points[:, 2], points[:, 0]) * tiling
    uv[:, 1] = -np.where(axis == 1, points[:, 2], points[:, 1]) * tiling


def restore(doc, binary, settings, directory):
    used = {}
    for primitive in list(doc['meshes'][0]['primitives']):
        material = doc['materials'][primitive['material']]
        name = material['name'].rsplit('-', 1)[0]
        if material.get('alphaMode') == 'BLEND':
            continue  # Tinted glass and water do not require colour maps.
        slots, floats, colours = settings[name]
        pbr = material['pbrMetallicRoughness']
        if 'baseColorTexture' in pbr:
            # The two ruin shaders have zero clip threshold and tint alpha.
            # A generic 0.5 cutoff would remove every surface.
            if material.get('alphaMode') == 'MASK' and floats.get('_Alpha_Clip_Threshold') == 0:
                material.update(alphaMode='OPAQUE')
                material.pop('alphaCutoff', None)
                pbr['baseColorFactor'][3] = 1
            continue
        if '_Triplanar_Texture_Side' in slots:
            project_stone(doc, binary, primitive, floats['_Tiling'])
            image = slots['_Triplanar_Texture_Side']
        elif '_Base_Texture' in slots:
            image = slots['_Base_Texture']
        elif '_Trunk_Texture' in slots:
            image = slots['_Trunk_Texture']
            leaf = slots['_Leaf_Texture']
            if image != leaf:
                cards = split_leaves(doc, binary, primitive)
                cards.update(alphaMode='MASK', alphaCutoff=floats['_Alpha_Clip_Threshold'], doubleSided=True)
                flat = floats.get('_Leaf_Flat_Color') == 1
                if flat:
                    tint_canopy(doc, binary, cards, colours)
                add_image(doc, binary, cards, directory / leaf, used, mask_only=flat)
            elif leaf.lower().endswith('.tga'):
                material.update(alphaMode='MASK', alphaCutoff=floats['_Alpha_Clip_Threshold'], doubleSided=True)
        else:
            raise ValueError(f'No colour texture for {name}')
        add_image(doc, binary, material, directory / image, used)
    return sorted(str(path.relative_to(directory)) for path in used)


def bounds(doc, binary):
    from static_geometry import accessor

    positions = {p['attributes']['POSITION'] for p in doc['meshes'][0]['primitives']}
    clouds = []
    for n in positions:
        xyz = accessor(doc, binary, n)
        clouds.append(xyz)
        doc['accessors'][n].update(min=xyz.min(axis=0).tolist(), max=xyz.max(axis=0).tolist())
    points = np.concatenate(clouds)
    return [points.min(axis=0).tolist(), points.max(axis=0).tolist()]


def recover_pivots(doc, binary, directory, source):
    """Use the source FBX rest positions of the assembled mill and vehicles.

    Their unanimated FBX child meshes already include the offset to each
    wheel, window and blade. The generic importer has applied the Unity
    child offsets a second time. Verify this correspondence per vertex
    before replacing the positions, keeping normals, UVs and indices.
    """
    import bpy
    from mathutils.kdtree import KDTree
    from static_geometry import accessor

    tree = records(directory / source['prefab'])
    offsets = {}
    for part in tree.values():
        if part['kind'] != 4:
            continue
        f = part['fields']
        name = tree[f['m_GameObject']['fileID']]['fields']['m_Name']
        if f['m_LocalScale'] != dict(x=1, y=1, z=1) or f['m_LocalRotation'] != dict(x=0, y=0, z=0, w=1):
            raise ValueError(f'Unsupported child transform for {name}')
        x, y, z = (f['m_LocalPosition'][axis] for axis in 'xyz')
        offsets[name] = np.array([-x, y, z])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(directory / source['model']), use_anim=False, use_custom_props=False)
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH']
    index = KDTree(sum(len(obj.data.vertices) for obj in meshes))
    points = []
    for obj in meshes:
        for vertex in obj.data.vertices:
            x, y, z = obj.matrix_world @ vertex.co
            point = np.array([x, z, -y])
            index.insert(point + offsets[obj.name], len(points))
            points.append(point)
    index.balance()
    error = 0.
    for n in {p['attributes']['POSITION'] for p in doc['meshes'][0]['primitives']}:
        for position in accessor(doc, binary, n):
            _, i, distance = index.find(position)
            if distance > 0.0001:
                raise ValueError(f'Unmatched vertex {position}, recheck Unity pivot corrections')
            position[:] = points[i]
            error = max(error, distance)
    source['fbx_rest_position_error'] = error


def posted_board(doc, binary, posters):
    """Attach the Kingdom notice sheets on both faces, sharing the wood atlas."""
    from static_geometry import accessor

    insert, raw = checked_source(POSTERS, posters)
    base, = doc['meshes'][0]['primitives']
    sheet, = insert['meshes'][0]['primitives']

    def atlas(model, data):
        image, = model['images']
        view = model['bufferViews'][image['bufferView']]
        start = view['byteOffset']
        return data[start:start+view['byteLength']]

    if atlas(doc, binary) != atlas(insert, raw) or doc['materials'] != insert['materials']:
        raise ValueError('Notice sheets need the matching Kingdom board material')
    # Both source meshes use one tightly packed position, normal and UV set.
    arrays = {}
    count = doc['accessors'][base['attributes']['POSITION']]['count']
    added = insert['accessors'][sheet['attributes']['POSITION']]['count']
    for field in ('POSITION', 'NORMAL', 'TEXCOORD_0', 'indices'):
        i, j = (p[field] if field == 'indices' else p['attributes'][field] for p in (base, sheet))
        original, front = accessor(doc, binary, i), accessor(insert, raw, j)
        rear = front.copy()
        if field in ('POSITION', 'NORMAL'):
            rear[:, (0, 2)] *= -1
        elif field == 'indices':
            if count + added*2 > np.iinfo(original.dtype).max:
                raise ValueError('Quest board exceeds its source index width')
            front, rear = front + count, rear + count + added
        full = np.concatenate((original, front, rear)).astype(original.dtype)
        block = doc['accessors'][i]
        if block.get('byteOffset', 0) or 'byteStride' in doc['bufferViews'][block['bufferView']]:
            raise ValueError('Expected tightly packed board mesh')
        block['count'] = len(full)
        arrays[block['bufferView']] = full.tobytes()
    data = bytearray()
    for i, view in enumerate(doc['bufferViews']):
        start = view.get('byteOffset', 0)
        payload = arrays.get(i, binary[start:start+view['byteLength']])
        view.update(byteOffset=len(data), byteLength=len(payload))
        data.extend(payload)
        data.extend(bytes(-len(data) % 4))
    return data


def checked_source(key, item):
    source = ROOT / item['root'] / item['file']
    if sha256(source.read_bytes()).hexdigest() != item['sha256']:
        raise ValueError(f'Changed GLB for {key} at {source}')
    return read_glb(source)


def material_error(mat):
    pbr = mat['pbrMetallicRoughness']
    alpha = pbr.get('baseColorFactor', [1, 1, 1, 1])[3]
    mode = mat.get('alphaMode', 'OPAQUE')
    if mode == 'MASK' and alpha < mat.get('alphaCutoff', 0.5):
        return 'Masked-out material'
    if mode == 'BLEND' and alpha <= 0:
        return 'Invisible blended material'
    # Only genuinely translucent surfaces such as tinted glass and water
    # may omit the atlas. Some Unity effects export as BLEND at full alpha.
    if 'baseColorTexture' not in pbr and (mode != 'BLEND' or alpha >= 1):
        return 'Untextured surface'
    return None


def source_materials(key, source):
    if key not in ALPINE_STONE:
        return source['materials']
    original, = source['materials']
    if Path(original).stem != 'Triplanar_Glacier_01':
        raise ValueError(f'Unexpected Alpine material for {key}')
    return [str(Path(original).with_name(ALPINE_STONE[key] + '.mat'))]


def validate_rig(key, triangles):
    """Reject disconnected moving parts separated from their base by empty air."""
    if not len(triangles) or not np.isfinite(triangles).all():
        raise ValueError(f'Invalid rig geometry for {key}')
    for axis, coordinates in zip('XYZ', triangles.transpose(2, 0, 1)):
        low, high = coordinates.min(axis=1), coordinates.max(axis=1)
        order = np.argsort(low)
        gaps = low[order][1:] - np.maximum.accumulate(high[order])[:-1]
        if gaps.size and gaps.max() > 0.18:
            raise ValueError(f'Disconnected {key} part on {axis}, gap {gaps.max():.3f} m')


def stage(key, item, directory, settings, library, *, centimetres=False):
    from add_terrain_house import write_glb
    from static_geometry import accessor

    doc, raw = checked_source(key, item)
    binary = bytearray(raw)
    centimetres = centimetres or key in CENTIMETRES
    if centimetres:
        if item['bounds'][1][1] >= 0.2:
            raise ValueError(f'Check centimetre scale for {key}')
        for n in {p['attributes']['POSITION'] for p in doc['meshes'][0]['primitives']}:
            accessor(doc, binary, n)[:] *= 100
        item['source']['authoring_scale'] = 100
    if key in PIVOTS:
        recover_pivots(doc, binary, directory / 'materials', item['source'])
    if key == BOARD:
        posters = library[POSTERS]
        binary = posted_board(doc, binary, posters)
        item['triangles'] += 2*posters['triangles']
        item['source']['poster_insert_sha256'] = posters['sha256']
    if centimetres or key in PIVOTS or key == BOARD:
        item['bounds'] = bounds(doc, binary)
    if key in ALPINE_STONE:
        material, = doc['materials']
        replacement, = source_materials(key, item['source'])
        item['source']['stone_material'] = replacement
        material.update(name=ALPINE_STONE[key] + '-0', alphaMode='OPAQUE')
    if settings:
        item['source']['restored_textures'] = restore(doc, binary, settings, directory / 'textures')
    for mat in doc['materials']:
        if error := material_error(mat):
            raise ValueError(f'{error} in {key}: {mat["name"]}')
    triangles = []
    for part in doc['meshes'][0]['primitives']:
        if not 0 <= part.get('material', -1) < len(doc['materials']):
            raise ValueError(f'Missing material on {key}')
        indices = accessor(doc, binary, part['indices']).reshape(-1, 3)
        vertices = accessor(doc, binary, part['attributes']['POSITION'])
        triangles.append(vertices[indices])
    if sum(len(part) for part in triangles) != item['triangles']:
        raise ValueError(f'Triangle count mismatch for {key}')
    if key in PIVOTS or '/SM_Veh_' in key or 'Windmill' in key:
        validate_rig(key, np.concatenate(triangles))
    doc['buffers'][0]['byteLength'] = len(binary)
    if settings or centimetres or key == BOARD:
        target = CACHE / 'prepared'
        target.mkdir(exist_ok=True)
        with TemporaryDirectory(dir=target) as temp:
            file = Path(temp) / 'model.glb'
            write_glb(doc, binary, file)
            digest = sha256(file.read_bytes()).hexdigest()
            item['source']['before_landmark_repair_sha256'] = item['sha256']
            item.update(root=str(target.relative_to(ROOT)), bytes=file.stat().st_size,
                        sha256=digest, file=digest + '.glb')
            file.replace(target / item['file'])
    embedded = sum(doc['bufferViews'][img['bufferView']]['byteLength'] for img in doc.get('images', []))
    dims = ' × '.join(f'{b-a:.2f}' for a, b in zip(*item['bounds']))
    print(key, dims, 'm', item['triangles'], 'triangles', item['bytes'] - embedded, 'geometry + JSON bytes')
    return item['bytes'] - embedded


def main():
    models = convert()
    library = read(LOCAL / 'assets.json') | read(LOCAL / 'extra.json')
    for key in RECOVER:
        if key not in library:
            raise ValueError(f'Missing {key}. Refresh covenant_library.py and covenant_import.py first.')
        models[key] = library[key]
    groups = defaultdict(list)
    for key, item in models.items():
        source = item['source']
        doc, _ = checked_source(key, item)
        special = key in PIVOTS or key in ALPINE_STONE or any(material_error(mat) for mat in doc['materials'])
        groups[(source['pack'], source['archive_sha256']) if special else None].append(key)
    total = 0
    for pack, keys in groups.items():
        with TemporaryDirectory(dir=CACHE) as temp:
            directory = Path(temp)
            names = {mat for key in keys for mat in source_materials(key, models[key]['source'])}
            geometry = {models[key]['source'][field] for key in keys if key in PIVOTS
                        for field in ('model', 'prefab')}
            settings = shader_inputs(*pack, names, directory, geometry) if pack else {}
            for key in keys:
                try:
                    total += stage(key, models[key], directory, settings, library)
                except (KeyError, OSError, ValueError) as exc:
                    raise ValueError(f'Cannot prepare {key} from {models[key]["root"]}: {exc}') from exc
    print(len(models), 'landmarks and repairs,', total, 'geometry + JSON bytes')
    write(LOCAL / 'landmarks.json', models)


if __name__ == '__main__':
    main()
