#!/usr/bin/env python3
"""Restore five Nature Biomes canopies with standard glTF bark and foliage passes."""
from collections import defaultdict
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from covenant_landmarks import add_image, checked_source, material_error, shader_inputs
from covenant_library import LOCAL, ROOT, read, read_glb, write
from covenant_models import stage

CACHE = LOCAL / 'canopies'
# Expected bark, leaf and separate twig triangles in these particular prefabs.
TREES = {
    'alpine/SM_Env_Pine_01': (2127, 790),
    'alpine/SM_Env_Pine_02': (3638, 1318),
    'enchanted/SM_Env_Tree_Small_01': (536, 2288),
    'enchanted/SM_Env_Tree_Medium_01': (3002, 4316),
    'meadow/SM_Env_Tree_Birch_03': (663, 1800, 482),
}


def split(triangles, uv):
    """These five mixed materials have a clear gap between bark UVs and full cards."""
    span = np.ptp(uv[triangles], axis=1).max(axis=1)
    bark, leaves = span <= .2, span >= .5
    if not bark.any() or not leaves.any() or not (bark | leaves).all():
        raise ValueError('Unrecognised bark and leaf UV ranges')
    return triangles[bark], triangles[leaves]


def append(doc, data, values, semantic):
    """Store a tightly packed attribute or index stream for one draw."""
    index = semantic == 'indices'
    colour = semantic == 'COLOR_0'
    record = dict(bufferView=len(doc['bufferViews']), count=len(values),
                  componentType=5123 if index else 5121 if colour else 5126,
                  type='SCALAR' if index else f'VEC{values.shape[1]}')
    if semantic == 'POSITION':
        record.update(min=values.min(axis=0).tolist(), max=values.max(axis=0).tolist())
    if colour:
        record['normalized'] = True
    doc['accessors'].append(record)
    doc['bufferViews'].append(dict(buffer=0, byteOffset=len(data), byteLength=values.nbytes,
                                   target=34963 if index else 34962))
    data.extend(values.tobytes())
    data.extend(bytes(-len(data) % 4))
    return len(doc['accessors']) - 1


def pigment(colours, name):
    return [colours[name][c] for c in 'rgb']


def birch(points, colours):
    """Interpolate the source birch's three flat leaf colours over the crown."""
    low, middle, top = (pigment(colours, k) for k in (
        '_Leaf_Noise_Large_Color', '_Leaf_Base_Color', '_Leaf_Noise_Color'))
    x, y, z = points.T
    u = (y - y.min()) / np.ptp(y) + .18 * np.sin(3*x + 2*z)
    rgba = np.full((len(y), 4), 255, np.uint8)
    for i, ramp in enumerate(zip(low, middle, top)):
        rgba[:, i] = np.rint(np.interp(u, (0, .65, 1), ramp) * 255)
    return rgba


def surface(doc, data, used, folder, name, settings, attrs, faces, leaves):
    slots, floats, colours = settings
    part = 'Leaf' if leaves else 'Trunk'
    flat = leaves and floats['_Leaf_Flat_Color'] == 1
    colour = [1., 1., 1.] if flat else pigment(colours, f'_{part}_Base_Color')
    mat = dict(name=name + '-' + part, alphaMode='MASK' if leaves else 'OPAQUE', doubleSided=True,
               pbrMetallicRoughness=dict(baseColorFactor=colour + [1.], metallicFactor=0., roughnessFactor=.86))
    if leaves:
        mat['alphaCutoff'] = floats['_Alpha_Clip_Threshold']
    add_image(doc, data, mat, folder / slots[f'_{part}_Texture'], used, mask_only=flat)

    # Split the vertex streams too. This avoids duplicating the entire original
    # mesh in each Bevy primitive, and drops the unused lightmap UV channel.
    selected, indices = np.unique(faces.ravel(), return_inverse=True)
    if len(selected) > 65535:
        raise ValueError(f'Index overflow in {name}')
    rows = {k: attrs[k][selected] for k in ('POSITION', 'NORMAL', 'TEXCOORD_0')}
    rows['TEXCOORD_0'] *= [colours[f'_{part}_Tiling'][c] for c in 'rg']
    if flat:
        rows['COLOR_0'] = birch(rows['POSITION'], colours)
    primitive = dict(attributes={k: append(doc, data, v, k) for k, v in rows.items()},
                     indices=append(doc, data, indices.astype('<u2'), 'indices'), material=len(doc['materials']))
    doc['materials'].append(mat)
    doc['meshes'][0]['primitives'].append(primitive)


def prepare(key, item, settings, folder):
    from add_terrain_house import write_glb
    from static_geometry import accessor

    source, raw = checked_source(key, item)
    if len(source['meshes']) != 1 or len(source['nodes']) != 1 or set(source['nodes'][0]) != {'name', 'mesh'}:
        raise ValueError(f'Unfamiliar static tree hierarchy for {key}')
    doc = dict(source, accessors=[], bufferViews=[], materials=[], meshes=[dict(primitives=[])])
    used, data = {}, bytearray()
    for primitive in source['meshes'][0]['primitives']:
        name = source['materials'][primitive['material']]['name'].rsplit('-', 1)[0]
        slots, _, _ = settings[name]
        attrs = {k: accessor(source, raw, v) for k, v in primitive['attributes'].items()}
        faces = accessor(source, raw, primitive['indices']).reshape(-1, 3)
        if slots['_Trunk_Texture'] != slots['_Leaf_Texture']:
            bark, faces = split(faces, attrs['TEXCOORD_0'])
            surface(doc, data, used, folder, name, settings[name], attrs, bark, False)
        surface(doc, data, used, folder, name, settings[name], attrs, faces, True)
    doc['buffers'] = [dict(byteLength=len(data))]
    target = CACHE / 'prepared'
    target.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=target) as temp:
        file = Path(temp) / 'tree.glb'
        write_glb(doc, data, file)
        digest = sha256(file.read_bytes()).hexdigest()
        provenance = dict(item['source'], before_canopy_repair_sha256=item['sha256'],
                          restored_textures=sorted(str(p.relative_to(folder)) for p in used))
        prepared = dict(item, root=str(target.relative_to(ROOT)), bytes=file.stat().st_size,
                        sha256=digest, file=digest + '.glb', source=provenance)
        file.replace(target / prepared['file'])
    return prepared


def mask_coverage(im, cutoff):
    if 'A' not in im.getbands() or cutoff != .25:
        raise ValueError('Expected a foliage texture with a 0.25 cutout')
    fraction = float((np.asarray(im.getchannel('A')) >= cutoff * 255).mean())
    if not .03 <= fraction <= .95:
        raise ValueError('Broken foliage mask')
    return round(fraction, 4)


def verify(key, item, directory):
    """Read the actual in-game mip and material for every draw through the staging path."""
    from static_geometry import accessor

    entry, textures = stage(key, item, directory)
    doc, data = read_glb(directory / entry['file'])
    counts, coverage, positions = [], {}, []
    for i, primitive in enumerate(doc['meshes'][0]['primitives']):
        mat = doc['materials'][primitive['material']]
        if material_error(mat) or mat['alphaMode'] != ('MASK' if i else 'OPAQUE') or not mat['doubleSided']:
            raise ValueError(f'Unexpected tree material in {key}')
        texture = mat['pbrMetallicRoughness']['baseColorTexture']['index']
        image = doc['images'][doc['textures'][texture]['source']]
        view = doc['bufferViews'][image['bufferView']]
        start = view['byteOffset']
        with Image.open(BytesIO(data[start:start + view['byteLength']])) as im:
            im.load()
            if i:
                coverage[image['name']] = mask_coverage(im, mat['alphaCutoff'])
        indices = accessor(doc, data, primitive['indices']).reshape(-1, 3)
        vertices = accessor(doc, data, primitive['attributes']['POSITION'])
        positions.append(vertices[indices.ravel()])
        counts.append(len(indices))
    points = np.concatenate(positions)
    if tuple(counts) != TREES[key] or sum(counts) != item['triangles'] or not np.allclose(
            [points.min(axis=0), points.max(axis=0)], item['bounds']):
        raise ValueError(f'Changed canopy geometry for {key}')
    print(key, counts, coverage, flush=True)
    return entry['bytes'] - sum(textures.values()), textures


def main():
    assets = read(LOCAL / 'assets.json')
    groups = defaultdict(list)
    for key in TREES:
        source = assets[key]['source']
        groups[source['pack'], source['archive_sha256']].append(key)
    CACHE.mkdir(exist_ok=True)
    result, images, geometry = {}, {}, 0
    for (pack, digest), keys in groups.items():
        with TemporaryDirectory(dir=CACHE) as temp:
            folder = Path(temp)
            materials = {name for key in keys for name in assets[key]['source']['materials']}
            settings = shader_inputs(pack, digest, materials, folder, set())
            for key in keys:
                try:
                    result[key] = prepare(key, assets[key], settings, folder / 'textures')
                    size, textures = verify(key, result[key], folder)
                except (KeyError, ValueError, OSError) as error:
                    raise ValueError(f'Cannot prepare {key}: {error}') from error
                geometry += size
                images.update(textures)
    print(f'{geometry:,} geometry and JSON bytes, {sum(images.values()):,} distinct texture bytes')
    write(LOCAL / 'canopies.json', result)


if __name__ == '__main__':
    main()
