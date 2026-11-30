#!/usr/bin/env python3
"""Prepare owned Sidekick packages for the isolated Bevy example.

Run with build/blender-tools/bin/python. Licensed payloads and generated assets
belong in ignored build directories, never Git. Unity scripts are not executed.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import hashlib
import json
import multiprocessing
from pathlib import Path
import re
import sqlite3
import struct

from unity_package import extract_selected, inspect


def digest(path):
    result = hashlib.sha256()
    with Path(path).open('rb') as stream:
        while chunk := stream.read(4 * 1024 * 1024):
            result.update(chunk)
    return result.hexdigest()


def part_slot(name):
    match = re.fullmatch(r'SK_[A-Za-z0-9_]+_(\d{2})[A-Z]{4}_[A-Za-z0-9]+', name)
    if not match or not 1 <= int(match[1]) <= 38:
        raise ValueError(f'Unrecognised Sidekick part: {name}')
    return int(match[1])


def colour(value):
    if not isinstance(value, str) or not re.fullmatch(r'[0-9A-Fa-f]{6}', value):
        raise ValueError('Expected an RGB hex colour')
    return list(bytes.fromhex(value))


def body_weights(values):
    result = [float(values.get('BodyTypeValue', 50)),
              float(values.get('MuscleValue', 50)),
              float(values.get('BodySizeValue', 0))]
    if any(not -100 <= value <= 100 for value in result):
        raise ValueError('Sidekick body value outside source range')
    return [(result[0] + 100) / 200, (result[1] + 100) / 200, result[2] / 100]


def paint_palette(base, properties, colours):
    """Source UV cells are 2x2 pixels; Unity's pixel origin is bottom-left."""
    pixels = bytearray(base)
    if len(pixels) != 32 * 32 * 4:
        raise ValueError('Expected the source 32x32 RGBA palette')
    for prop in properties:
        rgb = colours.get(str(prop['id']))
        if rgb is None:
            continue
        if len(rgb) != 3 or any(type(v) is not int or not 0 <= v <= 255 for v in rgb):
            raise ValueError('Invalid palette channel')
        u, v = prop['u'], prop['v']
        if not 0 <= u < 16 or not 0 <= v < 16:
            raise ValueError('Palette cell outside source texture')
        for x in (u * 2, u * 2 + 1):
            for y in (v * 2, v * 2 + 1):
                index = ((31 - y) * 32 + x) * 4
                pixels[index:index + 4] = bytes([*rgb, 255])
    return bytes(pixels)


def source_files(package, cache):
    """Reuse only hash-checked complete extractions, in bounded batches."""
    archive_hash = digest(package)
    inventory = inspect(package)
    selected = [p for p in inventory if
                ('/Resources/Meshes/' in p and p.endswith('.fbx')) or
                p.endswith('.sk') or ('/Characters/' in p and p.endswith('ColorMap.png'))]
    root = cache / package.stem
    found = {}
    for report_path in root.rglob('extraction.json') if root.exists() else []:
        report = json.loads(report_path.read_text())
        if report['archive_sha256'] != archive_hash:
            raise ValueError(f'Source cache version differs: {package.name}')
        for path, entry in report['selected'].items():
            source = report_path.parent / path
            if digest(source) != entry['sha256']:
                raise ValueError(f'Source cache was modified: {source}')
            found[path] = (source, entry['sha256'])
    missing = [p for p in selected if p not in found]
    batches, size = [[]], 0
    for path in missing:
        if size + inventory[path]['bytes'] > 256 * 1024 * 1024:
            batches.append([])
            size = 0
        batches[-1].append(path)
        size += inventory[path]['bytes']
    for batch in batches:
        if not batch:
            continue
        i = 0
        while (root / f'extracted-{i}').exists():
            i += 1
        destination = root / f'extracted-{i}'
        report = extract_selected(package, destination, batch)
        for path, entry in report['selected'].items():
            found[path] = (destination / path, entry['sha256'])
    if not set(selected).issubset(found):
        raise ValueError('Incomplete source extraction')
    return archive_hash, {p: found[p] for p in selected}


def glb_document(path):
    data = path.read_bytes()
    if data[:4] != b'glTF' or struct.unpack_from('<I', data, 8)[0] != len(data):
        raise ValueError('Invalid GLB container')
    length, kind = struct.unpack_from('<II', data, 12)
    if kind != 0x4E4F534A:
        raise ValueError('Missing GLB JSON')
    return json.loads(data[20:20 + length])


def convert_part(job):
    import bpy
    source, output, revision = Path(job['source']), Path(job['output']), job['revision']
    report_path = output.with_suffix('.report.json')
    if output.exists() and report_path.exists():
        report = json.loads(report_path.read_text())
        if report['revision'] == revision and report['source_sha256'] == job['sha256'] and digest(output) == report['glb_sha256']:
            return report
    if digest(source) != job['sha256']:
        raise ValueError('FBX changed before conversion')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(source), use_anim=False,
                             automatic_bone_orientation=False, use_custom_props=False)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    rigs = [o for o in bpy.data.objects if o.type == 'ARMATURE']
    if not meshes or len(rigs) != 1:
        raise ValueError(f'Expected one skinned rig: {source.name}')
    rig = rigs[0]
    material = bpy.data.materials.new('SidekickPalette')
    material.diffuse_color = (1, 1, 1, 1)
    material.use_nodes = True
    shader = next(n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    shader.inputs['Roughness'].default_value = .75
    influence_max, discarded_max, affected = 0, 0., 0
    points, uv_cells, shape_names = [], set(), set()
    for mesh in meshes:
        mesh.data.materials.clear()
        mesh.data.materials.append(material)
        if not mesh.data.uv_layers:
            raise ValueError(f'Missing source palette UVs: {source.name}')
        for uv in mesh.data.uv_layers[0].data:
            uv_cells.add((min(15, max(0, int(uv.uv.x * 16))),
                          min(15, max(0, int(uv.uv.y * 16)))))
        for vertex in mesh.data.vertices:
            weights = sorted([g.weight for g in vertex.groups if g.weight > 1e-8], reverse=True)
            if not weights or any(mesh.vertex_groups[g.group].name not in rig.data.bones
                                  for g in vertex.groups if g.weight > 1e-8):
                raise ValueError(f'Invalid skin binding: {source.name}')
            influence_max = max(influence_max, len(weights))
            dropped = sum(weights[4:]) / sum(weights)
            discarded_max = max(discarded_max, dropped)
            affected += dropped > 1e-6
            world = mesh.matrix_world @ vertex.co
            points.append((world.x, world.z, -world.y))
        if mesh.data.shape_keys:
            names = [key.name for key in mesh.data.shape_keys.key_blocks][1:]
            if len(names) > 256:
                raise ValueError('Source morph count exceeds Bevy limit')
            shape_names.update(names)
            for key in mesh.data.shape_keys.key_blocks:
                key.value = 0
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(output), export_format='GLB',
        export_animations=False, export_skins=True, export_yup=True,
        export_cameras=False, export_lights=False, export_morph=True,
        export_vertex_color='NONE', export_all_vertex_colors=False, export_influence_nb=4)
    doc = glb_document(output)
    exported_names = {n for m in doc['meshes'] for n in m.get('extras', {}).get('targetNames', [])}
    if exported_names != shape_names or not doc.get('skins'):
        raise ValueError('Export lost skin or morph names')
    for mesh in doc['meshes']:
        for primitive in mesh['primitives']:
            if not {'POSITION', 'NORMAL', 'TEXCOORD_0', 'JOINTS_0', 'WEIGHTS_0'}.issubset(primitive['attributes']):
                raise ValueError('Export lost required vertex data')
    report = dict(id=job['id'], revision=revision, source_sha256=job['sha256'],
        glb_sha256=digest(output), vertices=sum(len(m.data.vertices) for m in meshes),
        joints=len(rig.data.bones), morphs=sorted(shape_names),
        bounds=[[min(p[i] for p in points) for i in range(3)],
                [max(p[i] for p in points) for i in range(3)]],
        uv_cells=sorted(uv_cells), source_max_influences=influence_max,
        top_four_max_discarded_weight=discarded_max, reduced_vertices=affected,
        blender=bpy.app.version_string)
    report_path.write_text(json.dumps(report, indent=2) + '\n')
    return report


def prepare(args):
    import yaml
    from PIL import Image
    root, output = args.packages.resolve(strict=True), args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    cache = (args.source_cache or output / 'source').resolve()
    tool = root / 'Creator Tools/Sidekicks.unitypackage'
    database_package = root / 'Creator Tools/SidekicksDatabase.unitypackage'
    support = output / 'support'
    for package, suffix, directory in [(tool, '/T_ColorMap.png', 'palette'),
                                       (database_package, '/Side_Kick_Data.db', 'database')]:
        inventory = inspect(package)
        path = next(p for p in inventory if p.endswith(suffix))
        if not (support / directory).exists():
            extract_selected(package, support / directory, [path])
    palette_path = next((support / 'palette').rglob('T_ColorMap.png'))
    database = next((support / 'database').rglob('*.db'))
    connection = sqlite3.connect(f'file:{database}?mode=ro', uri=True)
    connection.row_factory = sqlite3.Row
    properties = [dict(r) for r in connection.execute('SELECT id,color_group,name,u,v FROM sk_color_property ORDER BY id')]
    species = {str(r['id']): r['name'] for r in connection.execute('SELECT id,name FROM sk_species')}
    connection.close()
    with Image.open(palette_path) as image:
        if image.size != (32, 32):
            raise ValueError('Unsupported palette dimensions')
        base_palette = list(image.convert('RGBA').tobytes())
    packages = sorted(root.rglob('SIDEKICK_*.unitypackage'),
                      key=lambda p: ('Starter' not in p.name, p.name))
    if not packages:
        raise ValueError('No owned Sidekick packages found')
    packs, parts, presets, unresolved, jobs, slots = [], {}, [], [], {}, {}
    local_names, global_names, raw_presets = [], {}, []
    for index, package in enumerate(packages):
        archive_hash, files = source_files(package, cache)
        packs.append(dict(id=package.stem.split('_Unity')[0], name=package.parent.name.removesuffix(' Pack'),
                          archive_sha256=archive_hash, package=str(package), presets=[]))
        local_names.append({})
        for path, (source, source_hash) in files.items():
            if path.endswith('.fbx'):
                name = source.stem
                slot = part_slot(name)
                part_id = source_hash[:24]
                if part_id in parts and parts[part_id]['source_sha256'] != source_hash:
                    raise ValueError('Part ID collision')
                part = parts.setdefault(part_id, dict(id=part_id, name=name, slot=slot,
                    glb=f'parts/{part_id}.glb', packs=[], source_sha256=source_hash))
                part['packs'].append(index)
                if name in local_names[-1] and local_names[-1][name] != part_id:
                    raise ValueError('Ambiguous source part name')
                local_names[-1][name] = part_id
                global_names.setdefault(name, part_id)
                jobs.setdefault(part_id, dict(id=part_id, source=str(source), sha256=source_hash,
                    output=str(output / part['glb']), revision=digest(__file__)))
            elif path.endswith('.sk'):
                # YAML's implicit numeric types corrupt digit-only hex colours
                # (including leading zeroes). Parse scalars verbatim instead.
                raw_presets.append((index, source, source_hash,
                                    yaml.load(source.read_text(), Loader=yaml.BaseLoader)))
        print(f'Indexed {packs[-1]["name"]}: {len(local_names[-1])} source parts', flush=True)
    for pack_index, source, source_hash, data in raw_presets:
        selection, missing = {}, []
        for part in data.get('Parts', []):
            name = part.get('Name')
            if not name:
                continue
            slot = part_slot(name)
            slots[slot] = part['PartType']
            resolved = local_names[pack_index].get(name, global_names.get(name))
            if resolved is None:
                missing.append(name)
            else:
                selection[str(slot)] = resolved
        preset_id = f'{packs[pack_index]["id"]}/{source.stem}'
        if missing:
            unresolved.append(dict(preset=preset_id, missing_parts=missing))
            continue
        colours = {str(r['ColorProperty']): colour(r['MainColor']) for r in data.get('ColorRows', [])}
        paint_palette(base_palette, properties, colours)
        preset = dict(id=preset_id, name=data.get('Name', source.stem), pack=pack_index,
                      species=species[str(data['Species'])], parts=selection, colours=colours,
                      body=body_weights(data.get('BlendShapes', {})), source_sha256=source_hash)
        presets.append(preset)
        packs[pack_index]['presets'].append(preset_id)
    if any(not p['presets'] for p in packs):
        raise ValueError('A pack has no resolvable presets')
    (output / 'conversion-jobs.json').write_text(json.dumps(list(jobs.values()), indent=2) + '\n')
    reports, failures = {}, []
    context = multiprocessing.get_context('spawn')
    with ProcessPoolExecutor(max_workers=args.workers, mp_context=context) as pool:
        futures = {pool.submit(convert_part, job): job for job in jobs.values()}
        for i, future in enumerate(as_completed(futures), 1):
            job = futures[future]
            try:
                reports[job['id']] = future.result()
            except Exception as error:
                failures.append(dict(part=job['id'], source=job['source'], error=str(error)))
            if i % 100 == 0 or i == len(jobs):
                print(f'Converted {len(reports)}/{len(jobs)} unique parts; {len(failures)} failures', flush=True)
    (output / 'conversion-failures.json').write_text(json.dumps(failures, indent=2) + '\n')
    if failures:
        raise ValueError(f'{len(failures)} conversions failed; see conversion-failures.json')
    for part_id, part in parts.items():
        report = reports[part_id]
        part['bounds'] = report['bounds']
        part['morphs'] = report['morphs']
        part['colour_ids'] = [p['id'] for p in properties if [p['u'], p['v']] in report['uv_cells']]
        part['glb_sha256'] = report['glb_sha256']
    fingerprint = hashlib.sha256(json.dumps({
        'packages': [p['archive_sha256'] for p in packs], 'database': digest(database),
        'converter': digest(__file__)}, sort_keys=True).encode()).hexdigest()
    catalogue = dict(schema=1, fingerprint=fingerprint, packs=packs, parts=parts, presets=presets,
        slots={str(k): v for k, v in sorted(slots.items())}, properties=properties,
        base_palette=base_palette, unresolved_presets=unresolved)
    (output / 'catalogue.json').write_text(json.dumps(catalogue, indent=2) + '\n')
    summary = dict(packs=len(packs), parts=len(parts), presets=len(presets),
        species=sorted({p['species'] for p in presets}), unresolved_presets=unresolved,
        morph_targets=max(len(r['morphs']) for r in reports.values()),
        source_max_influences=max(r['source_max_influences'] for r in reports.values()),
        max_discarded_weight=max(r['top_four_max_discarded_weight'] for r in reports.values()),
        reduced_vertices=sum(r['reduced_vertices'] for r in reports.values()), fingerprint=fingerprint,
        scope='Neutral bind-pose import and morph/colour editing; four-weight standard Bevy skinning. No animation retargeting or Unity shader parity claim.')
    (output / 'conversion-report.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--packages', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--source-cache', type=Path)
    parser.add_argument('--workers', type=int, default=4, choices=range(1, 9))
    prepare(parser.parse_args())
