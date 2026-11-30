#!/usr/bin/env python3
"""Index local Unity packages and convert requested static prefab variants."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import struct
import sys
import tempfile

from unity_package import extract_selected, inspect, members

PREFIX = 'THEIA_PACK '
INDEX_SCHEMA = 4
EXCLUDED = {'animation', 'animations', 'character', 'characters', 'collision',
            'colliders', 'decals', 'effects', 'fx', 'particles', 'rigs', 'vfx'}
TEXTURES = {'.png', '.tga', '.jpg', '.jpeg'}
DEPENDENCY_TYPES = TEXTURES | {'.mat', '.fbx', '.prefab'}
COLLIDER_TYPES = {61, 64, 65, 135, 136}
DEFAULT_MATERIAL = 'Unity/Default-Material'
DEFAULT_MATERIAL_REF = {'fileID': 10303, 'guid': '0000000000000000f000000000000000', 'type': 0}
MANOR_ROOT = 'Assets/Synty/PolygonMapsDarkFantasyManor/'
MANOR_COMPANIONS = ('POLYGON_Dark_Fantasy_Unity_', 'POLYGON_Horror_Mansion_Unity_')
DUNGEON_ROOT = 'Assets/Synty/PolygonDungeon/'
STATIC_REST_PREFABS = {
    'Assets/Synty/PolygonDungeonRealms/Prefabs/': ('SM_Bld_Camp_Tent_', 'SM_Prop_Camp_FlagLine_'),
    'Assets/Synty/PolygonFantasyKingdom/Prefabs/': (
        'SM_Prop_Bow_Rigged_', 'SM_Wep_Ballista_Mobile_Rigged_', 'SM_Wep_Ballista_Mounted_Rigged_',
    ),
}
MAP_REQUIREMENTS = {
    'POLYGON_Military_Warehouse_Map_Unity_': (
        ('POLYGON_Military_Unity_', 'POLYGON - Military Pack'),
    ),
    'POLYGON_Shopping_Plaza_Map_Unity_': (
        ('POLYGON_Shops_Unity_', 'POLYGON - Shops Pack'),
    ),
    'POLYGON_SciFi_Outpost_Map_Unity_': (
        ('POLYGON_SciFi_Worlds_Unity_', 'POLYGON - Sci-Fi Worlds'),
        ('POLYGON_NatureBiomes_SwampMarshland_Unity_', 'POLYGON - Swamp Marshland'),
    ),
}


def emit(**message):
    print(PREFIX + json.dumps(message, ensure_ascii=True), flush=True)


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=True) + '\n', encoding='utf-8')


def reuse_conversion(path):
    if not path.is_file():
        return False
    try:
        catalog = json.loads(path.read_text(encoding='utf-8'))
        asset, = catalog['assets']
        source = asset['source']
        if (asset['category'] != 'Backdrops' and (asset.get('collision') or {}).get('kind') == 'decorative'
                and source.get('profile') == 'synty-pack-static-pbr-v1'
                and any(kind in Path(source.get('model', '')).stem for kind in ('Cloud', 'Skybox'))):
            asset['category'] = 'Backdrops'
            with tempfile.TemporaryDirectory(dir=path.parent) as staged:
                pending = Path(staged) / path.name
                write_json(pending, catalog)
                pending.replace(path)
    except (OSError, AttributeError, KeyError, TypeError, ValueError):
        # Leave malformed records in place for the editor to report against this item.
        pass
    return True


def thumbnails(archive, target, items):
    wanted = {item['guid']: item for item in items}
    total = 0
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        staged = Path(temp) / 'thumbs'
        staged.mkdir()
        for stream, guid, kind, member in members(archive, include_previews=True):
            if kind != 'preview.png' or guid not in wanted or not 33 <= member.size <= 256 * 1024:
                continue
            total += member.size
            if total > 48 * 1024 * 1024:
                break
            data = stream.extractfile(member).read()
            if data[:16] != b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR':
                continue
            if not all(1 <= dimension <= 1024 for dimension in struct.unpack('>II', data[16:24])):
                continue
            (staged / f'{guid}.png').write_bytes(data)
            wanted.pop(guid)
        try:
            staged.rename(target)
        except OSError:
            if not target.is_dir():
                raise
    for item in items:
        item['thumbnail'] = (target / f'{item["guid"]}.png').is_file()


def prefab_cards(inventory):
    items, shared = [], []
    for name, binding in inventory.items():
        parts = Path(name).parts
        labels = [part.casefold() for part in parts]
        if not name.lower().endswith('.prefab') or 'prefabs' not in labels:
            continue
        categories = parts[labels.index('prefabs') + 1:-1]
        if any(part.casefold() in EXCLUDED for part in categories):
            continue
        stem = Path(name).stem
        if not stem.startswith('SM_') or stem.casefold().startswith(('sm_chr_', 'sm_character_')):
            continue
        title = stem.removeprefix('SM_').replace('_', ' ')
        title = re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', title)
        destination = shared if labels[:3] == ['assets', 'synty', 'polygongeneric'] else items
        destination.append(dict(guid=binding['guid'], path=name, name=title,
                                category=categories[0] if categories else 'Props'))
    return items, shared


def index_path(archive, cache):
    key = hashlib.sha256(str(archive).encode()).hexdigest()
    return cache / 'indices' / f'{key}.json'


def index(archive, cache):
    stat = archive.stat()
    signature = [stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns]
    path = index_path(archive, cache)
    if path.is_file():
        previous = json.loads(path.read_text(encoding='utf-8'))
        if previous.get('schema') == INDEX_SCHEMA and previous['signature'] == signature:
            return previous
    with archive.open('rb') as source:
        archive_hash = hashlib.file_digest(source, 'sha256').hexdigest()
    inventory = inspect(archive)
    themed, shared = prefab_cards(inventory)
    all_cards = themed + shared
    items = sorted(themed or shared, key=lambda item: (item['name'].casefold(), item['path']))
    thumbs = cache / 'thumbnails' / archive_hash
    thumbs.parent.mkdir(parents=True, exist_ok=True)
    if not thumbs.exists() and all_cards:
        thumbnails(archive, thumbs, all_cards)
    else:
        for item in all_cards:
            item['thumbnail'] = (thumbs / f'{item["guid"]}.png').is_file()
    stat = archive.stat()
    if signature != [stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns]:
        raise ValueError('Unity package changed during indexing')
    data = dict(schema=INDEX_SCHEMA, signature=signature, archive_hash=archive_hash, inventory=inventory, items=items)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        pending = Path(tmp) / 'index.json'
        write_json(pending, data)
        pending.replace(path)
    return data


def shared_index(root, cache):
    """Gather shared GUIDs from inspected packages and previously approved conversions."""
    items = {}
    for archive in sorted(root.rglob('*')):
        if archive.suffix.lower() != '.unitypackage' or not archive.is_file():
            continue
        path = index_path(archive.resolve(), cache)
        if not path.is_file():
            continue
        cached = json.loads(path.read_text(encoding='utf-8'))
        stat = archive.stat()
        if cached['signature'] != [stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns]:
            continue
        archive_hash = cached['archive_hash']
        _, shared = prefab_cards(cached['inventory'])
        for item in shared:
            items.setdefault(item['guid'], dict(item, archive_hash=archive_hash, archive=str(archive)))

    for record in (cache / 'approved').glob('*.json'):
        guid = record.stem
        if guid in items or not re.fullmatch('[0-9a-f]{32}', guid):
            continue
        try:
            archive_hash = json.loads(record.read_text(encoding='utf-8'))
            if not isinstance(archive_hash, str) or not re.fullmatch('[0-9a-f]{64}', archive_hash):
                continue
            manifest = cache / 'converted' / archive_hash / guid / 'catalog.json'
            asset, = json.loads(manifest.read_text(encoding='utf-8'))['assets']
            prefab = asset['source']['prefab']
            if prefab.casefold().startswith('assets/synty/polygongeneric/'):
                items[guid] = dict(guid=guid, name=asset['name'], path=prefab,
                                   category=asset['category'], archive_hash=archive_hash, archive=None)
        except (OSError, ValueError, KeyError, TypeError):
            # The editor independently reports unavailable or damaged approval records.
            continue

    for guid, item in items.items():
        item['thumbnail'] = (cache / 'thumbnails' / item['archive_hash'] / f'{guid}.png').is_file()
    return sorted(items.values(), key=lambda item: (item['name'].casefold(), item['path']))


def convert_shared(root, cache, ids):
    available = {item['guid']: item for item in shared_index(root, cache)}
    batches = defaultdict(list)
    if len(set(ids)) != len(ids) or any(guid not in available for guid in ids):
        raise ValueError('Shared items changed. Reopen Shared Items to refresh the list.')
    for guid in ids:
        item = available[guid]
        archive_hash = item['archive_hash']
        if reuse_conversion(cache / 'converted' / archive_hash / guid / 'catalog.json'):
            emit(guid=guid, archive_hash=archive_hash, cached=True)
        elif item['archive']:
            batches[(Path(item['archive']), archive_hash)].append(guid)
        else:
            emit(guid=guid, error='The source archive and cached conversion are unavailable')
    for (archive, archive_hash), selected in batches.items():
        indexed = index(archive, cache)
        if indexed['archive_hash'] != archive_hash:
            for guid in selected:
                emit(guid=guid, error='The source package was updated. Reopen Shared Items to reindex.')
            continue
        _, shared = prefab_cards(indexed['inventory'])
        convert(archive, cache, dict(indexed, items=shared), selected, str(archive.relative_to(root)))


def resolve(by_guid, reference, extensions, label):
    guid = reference.get('guid')
    try:
        name = by_guid[guid]
    except KeyError:
        name = None
    if name is None or Path(name).suffix.casefold() not in extensions:
        hint = getattr(by_guid, 'missing_requirement', '')
        raise ValueError(f'Unsupported or missing {label} dependency ({reference.get("guid", "no GUID")}){hint}')
    return name


def resolve_material(sources, reference):
    if reference == DEFAULT_MATERIAL_REF or reference == {'fileID': 0}:
        return DEFAULT_MATERIAL
    by_guid = sources.by_guid
    path = resolve(by_guid, reference, {'.fbx', '.mat'}, 'material')
    if Path(path).suffix.casefold() == '.mat':
        return path

    from unity_fbx_static import diffuse_texture_name

    archive, name = by_guid.origins[path]
    if reference.get('type') != 3 or not name.startswith(DUNGEON_ROOT + 'Models/'):
        raise ValueError('Unsupported FBX material reference')
    sources.extend((path,))
    # Dungeon's imported item materials still name the old default atlas.
    if diffuse_texture_name(sources.checked(path), reference['fileID']) != 'Dungeons_Texture_01.png':
        raise ValueError('Dungeon FBX material does not reference its default atlas')
    binding = by_guid.inventories[archive].get(DUNGEON_ROOT + 'Materials/PolygonDungeon_01.mat')
    if binding is None:
        raise ValueError('Dungeon default atlas material is missing from its archive')
    return by_guid[binding['guid']]


def without_instances(doc, instances):
    if not instances:
        return doc
    omitted = instances | {
        identifier for identifier, item in doc.items()
        if item['stripped'] and item['fields'].get('m_PrefabInstance', {}).get('fileID') in instances
    }
    omitted.update(
        identifier for identifier, item in doc.items()
        if item['kind'] in COLLIDER_TYPES and item['fields'].get('m_GameObject', {}).get('fileID') in omitted
    )
    result = {}
    for identifier, item in doc.items():
        if identifier in omitted:
            continue
        if item['kind'] == 4:
            fields = item['fields']
            item = dict(item, fields=dict(fields, m_Children=[
                child for child in fields.get('m_Children', []) if child['fileID'] not in omitted
            ]))
        result[identifier] = item
    return result


def without_particle_children(doc, by_guid):
    instances = set()
    for identifier, item in doc.items():
        if item['kind'] == 1001:
            source = by_guid.get(item['fields']['m_SourcePrefab']['guid'], '')
            if '/prefabs/fx/' in source.casefold() and Path(source).stem.casefold().startswith('fx_'):
                instances.add(identifier)
    return without_instances(doc, instances)


def nested_model_draws(sources, name, reference, modifications):
    from unity_fbx_static import require_identity_geometry
    from unity_model_ids import bound_candidates, identity
    from unity_prefabs import local_matrix

    sources.extend((name,))
    fbx = sources.checked(name)
    info = identity(fbx)
    roots = [key for key, path in info['model_paths'].items() if path == '//RootNode/root']
    if len(roots) != 1 or not info['meshes']:
        raise ValueError('Nested FBX needs one static model hierarchy')
    root, = roots
    require_identity_geometry(fbx, root, unit_node_scale=True)
    importer = sources.metadata(name)['ModelImporter']
    requested = {change['target']['fileID'] for change in modifications}
    candidates, _ = bound_candidates(info, importer, referenced=requested)
    all_candidates, _ = bound_candidates(info, importer)
    mesh_ids = {entry['model']: file_id for file_id, entry in all_candidates.items() if entry['kind'] == 'Mesh'}
    trs = {'m_LocalPosition': {}, 'm_LocalRotation': {}, 'm_LocalScale': dict(x=1, y=1, z=1)}
    materials = defaultdict(dict)
    for change in modifications:
        target = change['target']
        entry = candidates.get(target['fileID'])
        if target.get('guid') != reference['guid'] or not entry:
            raise ValueError('Nested FBX has an unbound override target')
        key = change['propertyPath']
        value, object_ref = change['value'], change['objectReference']
        field, _, axis = key.partition('.')
        slot = re.fullmatch(r'm_Materials\.Array\.data\[(\d+)\]', key)
        kind = entry['kind']
        if kind == 'Transform' and entry['model'] == root and field in trs and axis in (
                'xyzw' if field == 'm_LocalRotation' else 'xyz'):
            trs[field][axis] = float(value)
        elif kind == 'MeshRenderer' and slot:
            materials[entry['model']][int(slot[1])] = object_ref
        elif (kind == 'GameObject' and key in ('m_Name', 'm_Layer', 'm_StaticEditorFlags')) or (
                kind == 'Transform' and (key == 'm_RootOrder' or field == 'm_LocalEulerAnglesHint')):
            continue
        else:
            raise ValueError(f'Nested FBX override needs conversion support ({key})')
    if (set(trs['m_LocalPosition']) != set('xyz') or set(trs['m_LocalRotation']) != set('xyzw')
            or set(materials) != {mesh['model'] for mesh in info['meshes'].values()}
            or any(sorted(slots) != list(range(len(slots))) for slots in materials.values())):
        raise ValueError('Nested FBX needs explicit root pose and material slots')
    pose = local_matrix(trs)
    return [{'mesh': dict(reference, fileID=mesh_ids[model]), 'materials': [slots[i] for i in range(len(slots))],
             'matrix': pose, 'model_root': info['models'][root]['name']} for model, slots in materials.items()]


def static_draws(doc, sources, dependencies, ancestors, changes=(), guid=None, *, allow_skinned=False):
    from unity_prefabs import static_prefab
    from unity_scene import records, without_legacy_prefab_header

    instances = {identifier: record['fields'] for identifier, record in doc.items() if record['kind'] == 1001}
    if len(ancestors) > 32 or (not allow_skinned and any(record['kind'] == 137 for record in doc.values())):
        raise ValueError('Nested prefab exceeds static assembly profile')
    source = static_prefab(without_instances(doc, set(instances)), changes, guid, allow_skinned=allow_skinned)
    draws = source['draws']
    for fields in instances.values():
        reference = fields['m_SourcePrefab']
        name = resolve(sources.by_guid, reference, {'.prefab', '.fbx'}, 'nested static prefab')
        mod = fields['m_Modification']
        parent = mod['m_TransformParent']['fileID']
        collider_additions = all(
            doc.get(entry['addedObject']['fileID'], {}).get('kind') in COLLIDER_TYPES
            for entry in (mod.get('m_AddedComponents') or ())
        )
        if name in ancestors or parent not in source['matrices'] or any(
                value for key, value in mod.items()
                if key.startswith(('m_Removed', 'm_Added')) and key != 'm_AddedComponents') or not collider_additions:
            raise ValueError('Nested prefab changes the source hierarchy')
        if not source['active'][parent]:
            continue
        modifications = mod.get('m_Modifications', ())
        if Path(name).suffix.casefold() == '.fbx':
            child_draws = nested_model_draws(sources, name, reference, modifications)
        else:
            dependencies.add(name)
            sources.extend((name,))
            child = without_particle_children(without_legacy_prefab_header(records(sources.checked(name))), sources.by_guid)
            child_draws, _ = static_draws(child, sources, dependencies, (*ancestors, name),
                                          modifications, reference['guid'])
        for draw in child_draws:
            draws.append(dict(draw, matrix=(source['matrices'][parent] @ draw['matrix']).tolist()))
        if len(draws) > 16384:
            raise ValueError('Nested prefab exceeds static draw budget')
    return draws, bool(instances or source['excluded_lod_renderers'])


def bindings(name, sources):
    from unity_scene import records, without_legacy_prefab_header
    path = sources.checked(name)
    by_guid = sources.by_guid
    doc = without_particle_children(without_legacy_prefab_header(records(path)), by_guid)
    skins = [value['fields'] for value in doc.values() if value['kind'] == 137]
    static_rest_pose = (len(skins) == 1
                        and not any(value['kind'] in (1001, 198, 199) for value in doc.values())
                        and any(name.startswith(root) and path.stem.startswith(prefixes)
                                for root, prefixes in STATIC_REST_PREFABS.items()))
    ocean = path.stem.casefold().startswith('sm_env_ocean_plane_')
    if ((path.stem.startswith('SM_Wep_') or ocean) and len(skins) == 1
            and not any(value['kind'] in (23, 33, 1001, 198, 199) for value in doc.values())):
        skin, = skins
        if skin.get('m_Enabled') and doc[skin['m_GameObject']['fileID']]['fields'].get('m_IsActive'):
            model = resolve(by_guid, skin['m_Mesh'], {'.fbx'}, 'rest-pose model')
            slots = [resolve_material(sources, ref) for ref in skin['m_Materials']]
            return model, {'slots': {'': slots}, 'rest_pose': True, 'use_basis_shape': ocean}
    if not static_rest_pose and (skins or (
            any(value['kind'] in (95, 198, 199) for value in doc.values())
            and not any(value['kind'] == 23 for value in doc.values()))):
        raise ValueError('Animated, rigged or particle prefab')
    instances = [value['fields'] for value in doc.values() if value['kind'] == 1001]
    if instances and not any(value['kind'] == 4 and not value['stripped'] for value in doc.values()):
        if len(instances) != 1 or any(value['kind'] in (4, 23, 33) for value in doc.values()):
            raise ValueError('Prefab combines multiple objects or instances')
        fields, = instances
        model = resolve(by_guid, fields['m_SourcePrefab'], {'.fbx'}, 'model prefab')
        mod = fields['m_Modification']
        collider_additions = all(
            doc.get(entry['addedObject']['fileID'], {}).get('kind') in COLLIDER_TYPES
            for entry in (mod.get('m_AddedComponents') or ())
        )
        structural_changes = any(value for key, value in mod.items()
                                 if key.startswith(('m_Removed', 'm_Added')) and key != 'm_AddedComponents')
        # Collider-only overrides leave the FBX visual intact. Pack imports are decorative.
        if mod['m_TransformParent']['fileID'] or structural_changes or not collider_additions:
            raise ValueError('Prefab instance changes the model hierarchy')
        materials, sizes = defaultdict(dict), {}
        for change in mod['m_Modifications']:
            target, key = change['target']['fileID'], change['propertyPath']
            match = re.fullmatch(r'm_Materials\.Array\.data\[(\d+)\]', key)
            if match:
                materials[target][int(match[1])] = resolve_material(sources, change['objectReference'])
            elif key == 'm_Materials.Array.size':
                sizes[target] = int(change['value'])
            elif key.startswith(('m_LocalPosition.', 'm_LocalRotation.', 'm_LocalScale.')):
                expected = 1. if key.endswith('.w') or key.startswith('m_LocalScale.') else 0.
                if float(change['value']) != expected:
                    raise ValueError('Prefab instance overrides model position, rotation or scale')
            elif key == 'm_IsActive' and change['value'] == 1:
                continue
            elif key not in ('m_Name', 'm_RootOrder', 'm_Layer', 'm_StaticEditorFlags', 'm_TagString',
                              'm_CastShadows', 'm_ReceiveShadows', 'm_FadeMode', 'm_AnimateCrossFading') and not (
                    key.startswith('m_LocalEulerAnglesHint.')
                    or re.fullmatch(r'm_LODs\.Array\.data\[\d+\]\.(screenRelativeHeight|fadeTransitionWidth)', key)):
                raise ValueError(f'Prefab override needs conversion support ({key})')
        if not materials or any(sorted(slots) != list(range(len(slots))) for slots in materials.values()):
            raise ValueError('Model instance material slots must be complete')
        if any(size != len(materials.get(target, ())) for target, size in sizes.items()):
            raise ValueError('Prefab material array size needs complete explicit overrides')
        slots = {target: [paths[i] for i in range(len(paths))] for target, paths in materials.items()}
        return model, {'slots': slots, 'renderer_ids': True}

    import numpy as np
    dependencies = set()
    draws, needs_binding = static_draws(doc, sources, dependencies, (name,), allow_skinned=static_rest_pose)
    parts = {}
    for key, draw in enumerate(draws):
        mesh = draw['mesh']
        model = resolve(by_guid, mesh, {'.fbx'}, 'model')
        part = parts.setdefault(model, {'slots': {}, 'placements': {}})
        part['slots'][key] = [resolve_material(sources, ref) for ref in draw['materials']]
        part['placements'][key] = (mesh['fileID'], draw['matrix'], draw.get('model_root'))
    if not parts:
        raise ValueError('Prefab has no active static mesh')
    if (len(draws) == 1 and not needs_binding and sum(r['kind'] == 23 for r in doc.values()) == 1
            and np.array_equal(draws[0]['matrix'], np.eye(4))):
        model, = parts
        parts[model]['single_identity_draw'] = True
    return next(iter(parts)), {'parts': parts, 'dependencies': dependencies, 'rest_pose': static_rest_pose}


def binding_parts(model, binding):
    if 'parts' in binding:
        return binding['parts'].items()
    return ((model, binding),)


def extend_sources(archive, root, names, expected_hash, inventory):
    manifest_path = root / 'extraction.json'
    previous = json.loads(manifest_path.read_text(encoding='utf-8')) if manifest_path.is_file() else None
    names = sorted(set(names) - set(previous['selected'] if previous else ()))
    if not names:
        return
    with tempfile.TemporaryDirectory(dir=root.parent) as temp:
        stage = Path(temp) / 'payloads'
        report = extract_selected(archive, stage, names, include_meta=True,
                                  verified_index=(expected_hash, inventory))
        for name in names:
            destination = root / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            (stage / name).replace(destination)
            (stage / (name + '.meta')).replace(root / (name + '.meta'))
    if previous:
        for key in ('selected', 'metadata'):
            report[key].update(previous[key])
    write_json(manifest_path, report)


class DependencyPaths(dict):
    """Resolve visual dependencies by GUID, starting with the selected archive."""

    def __init__(self, archive, cache, indexed, pack):
        super().__init__()
        self.archive, self.cache = archive, cache
        self.origins = {}
        self.inventories = {}
        self.hashes = {archive: indexed['archive_hash']}
        self.add(archive, indexed['inventory'])
        relative = Path(pack).parts
        matched = relative and len(relative) < len(archive.parts) and archive.parts[-len(relative):] == relative
        self.root = archive.parents[len(relative) - 1] if matched else archive.parent.parent
        requirements = next((required for prefix, required in MAP_REQUIREMENTS.items()
                             if archive.name.startswith(prefix)), ())
        self.companions = tuple(prefix for prefix, _ in requirements)
        if any(path.startswith(MANOR_ROOT) for path in indexed['inventory']):
            self.companions += MANOR_COMPANIONS
        archives = self.local_archives()
        missing = [name for prefix, name in requirements if not any(path.name.startswith(prefix) for path in archives)]
        self.missing_requirement = f'. Missing required Unity package: {", ".join(missing)}' if missing else ''
        self.remaining = iter(archives)

    def local_archives(self):
        archives = {p.resolve() for p in self.root.rglob('*')
                    if p.suffix.casefold() == '.unitypackage' and p.is_file() and not p.is_symlink()}
        archives.discard(self.archive)
        return sorted(archives, key=lambda path: (
            not path.name.startswith(self.companions),
            not index_path(path, self.cache).is_file(),
            not path.name.upper().startswith('POLYGON_'),
            str(path).casefold(),
        ))

    def add(self, archive, inventory):
        self.inventories[archive] = inventory
        for name, entry in inventory.items():
            if archive != self.archive and Path(name).suffix.casefold() not in DEPENDENCY_TYPES:
                continue
            guid = entry['guid']
            if guid in self:
                continue
            source = name
            if source in self.origins:
                # Keep different GUIDs independently addressable even when Unity paths collide.
                source = f'{guid}/{name}'
            self[guid] = source
            self.origins[source] = (archive, name)

    def __missing__(self, guid):
        if not isinstance(guid, str) or not re.fullmatch('[0-9a-f]{32}', guid) or guid.startswith('0' * 16):
            raise KeyError(guid)
        for archive in self.remaining:
            try:
                path = index_path(archive, self.cache)
                cached = json.loads(path.read_text(encoding='utf-8')) if path.is_file() else {}
                stat = archive.stat()
                if cached.get('signature') == [stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns]:
                    inventory = cached['inventory']
                    self.hashes[archive] = cached['archive_hash']
                else:
                    inventory = inspect(archive)
            except (OSError, ValueError, KeyError):
                continue
            self.add(archive, inventory)
            if guid in self:
                return self[guid]
        raise KeyError(guid)

    def archive_hash(self, archive):
        if archive not in self.hashes:
            with archive.open('rb') as source:
                self.hashes[archive] = hashlib.file_digest(source, 'sha256').hexdigest()
        return self.hashes[archive]


class ConversionSources:
    """Extract only the selected assets from each source into separate roots."""

    def __init__(self, stage, paths):
        self.stage, self.by_guid = stage, paths
        self.manifest = {'archive_sha256': paths.archive_hash(paths.archive)}
        self.extracted = {}

    def extend(self, names):
        from unity_scene import Sources
        by_archive = defaultdict(set)
        for name in names:
            archive, unity_path = self.by_guid.origins[name]
            by_archive[archive].add(unity_path)
        for archive, paths in by_archive.items():
            digest = self.by_guid.archive_hash(archive)
            root = self.stage / digest
            extend_sources(archive, root, paths, digest, self.by_guid.inventories[archive])
            self.extracted[archive] = Sources(root)

    def checked(self, name):
        archive, unity_path = self.by_guid.origins[name]
        return self.extracted[archive].checked(unity_path)

    def metadata(self, name):
        archive, unity_path = self.by_guid.origins[name]
        return self.extracted[archive].metadata(unity_path)

    def provenance(self, names):
        records = []
        for name in sorted(set(names)):
            archive, unity_path = self.by_guid.origins[name]
            if archive != self.by_guid.archive:
                records.append(dict(path=unity_path, archive=archive.name,
                                    archive_sha256=self.by_guid.archive_hash(archive)))
        return records


def default_material_plan():
    return ({
        'name': 'Unity Default Material',
        'alphaMode': 'OPAQUE',
        'pbrMetallicRoughness': {
            'baseColorFactor': [1., 1., 1., 1.],
            'metallicFactor': 0.,
            'roughnessFactor': .5,
        },
    }, None)


def convert(archive, cache, indexed, ids, pack):
    from prepare_nature_pack import export_model, material_plan
    archive_hash = indexed['archive_hash']
    items = {item['guid']: item for item in indexed['items']}
    if len(set(ids)) != len(ids):
        raise ValueError('Duplicate static prefab selection')
    if any(guid not in items for guid in ids):
        raise ValueError('The pack contents have changed. Reopen the pack to refresh its asset list.')
    root = cache / 'converted' / archive_hash
    root.mkdir(parents=True, exist_ok=True)
    uncached = []
    for guid in ids:
        if reuse_conversion(root / guid / 'catalog.json'):
            emit(guid=guid, archive_hash=archive_hash, cached=True)
        else:
            uncached.append(items[guid])
    if not uncached:
        return
    paths = DependencyPaths(archive, cache, indexed, pack)
    for start in range(0, len(uncached), 24):
        requested = uncached[start:start + 24]
        with tempfile.TemporaryDirectory(prefix='.stage-', dir=root) as temp:
            stage = Path(temp)
            sources = ConversionSources(stage, paths)
            sources.extend(item['path'] for item in requested)
            models, plans, failures = {}, {}, {}
            for item in requested:
                try:
                    models[item['guid']] = bindings(item['path'], sources)
                except Exception as error:
                    failures[item['guid']] = str(error)
            materials = {name for model, binding in models.values()
                         for _, part in binding_parts(model, binding)
                         for names in part['slots'].values() for name in names}
            sources.extend(materials - {DEFAULT_MATERIAL})
            for material in materials:
                try:
                    plan = default_material_plan() if material == DEFAULT_MATERIAL else material_plan(sources, material)
                    if plan[1] and Path(plan[1]).suffix.casefold() not in TEXTURES:
                        raise ValueError(f'Unsupported base texture {plan[1]}')
                    plans[material] = plan
                except Exception as error:
                    plans[material] = error
            payloads = {plan[1] for plan in plans.values() if isinstance(plan, tuple) and plan[1]}
            payloads.update(path for model, binding in models.values() for path, _ in binding_parts(model, binding))
            sources.extend(payloads)
            for item in requested:
                guid = item['guid']
                try:
                    if guid in failures:
                        raise ValueError(failures[guid])
                    model, binding = models[guid]
                    used = set(binding.get('dependencies', ()))
                    for path, part in binding_parts(model, binding):
                        used.add(path)
                        for name in {name for names in part['slots'].values() for name in names}:
                            if isinstance(plans[name], Exception):
                                raise ValueError(f'{Path(name).name}: {plans[name]}')
                            used.add(name)
                            if plans[name][1]:
                                used.add(plans[name][1])
                    provenance = dict(pack=pack, prefab_guid=guid)
                    if dependencies := sources.provenance(used - {DEFAULT_MATERIAL}):
                        provenance['dependencies'] = dependencies
                    with tempfile.TemporaryDirectory(dir=stage) as folder:
                        scratch = Path(folder)
                        output = scratch / 'asset'
                        output.mkdir()
                        entry = export_model(sources, model, dict(binding, prefab=item['path'], collidable=False),
                                             output, scratch, plans,
                                             scenery=dict(id=f'synty.pack.{guid}', name=item['name'][:80],
                                                          category=item['category'][:32],
                                                          source=provenance))
                        write_json(output / 'catalog.json', dict(schema=1, id='theia.scenery.synty-pack', assets=[entry]))
                        try:
                            output.rename(root / guid)
                        except OSError:
                            if not (root / guid / 'catalog.json').is_file():
                                raise
                    emit(guid=guid, archive_hash=archive_hash, cached=False)
                except Exception as error:
                    emit(guid=guid, error=str(error))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('index', 'convert', 'shared-index', 'shared-convert'))
    parser.add_argument('archive', type=Path)
    parser.add_argument('cache', type=Path)
    args = parser.parse_args()
    archive = args.archive.resolve(strict=True)
    if args.command == 'shared-index':
        emit(items=shared_index(archive, args.cache))
        return
    if args.command == 'shared-convert':
        convert_shared(archive, args.cache, json.load(sys.stdin)['ids'])
        return
    indexed = index(archive, args.cache)
    if args.command == 'index':
        emit(archive_hash=indexed['archive_hash'], items=indexed['items'])
    else:
        request = json.load(sys.stdin)
        if request['archive_hash'] != indexed['archive_hash']:
            raise ValueError('The source package was updated. Reopen the pack to reindex.')
        convert(archive, args.cache, indexed, request['ids'], request['pack'])


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        emit(error=str(error))
        sys.exit(1)
