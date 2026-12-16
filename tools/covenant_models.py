"""Stage Covenant models or write a source and placement inventory for an existing realm."""
import argparse
import csv
import io
import json
import shutil
import struct
from hashlib import sha256
from pathlib import Path

from PIL import Image

from covenant_landmarks import material_error
from covenant_library import LOCAL, ROOT, BUILD, read, read_glb, write

CONTENT = ROOT/'content/zones/covenant'
KEYS = read(CONTENT/'scenery.json')


def lookup():
    sources = read(LOCAL/'assets.json') | read(LOCAL/'extra.json') | read(LOCAL/'landmarks.json')
    for supplement in ('canopies.json', 'roadside.json'):
        if (LOCAL/supplement).is_file():
            sources.update(read(LOCAL/supplement))
    return sources


def inventory_report(realm):
    """Join source attribution to the frozen catalogue, including previously cached archives."""
    inventory = lookup()
    counts = read(realm/'survey.json')['counts']
    assets = {asset['id']: asset for asset in read(realm/'scenery/catalog.json')['assets']}
    with (LOCAL/'packages.csv').open(encoding='utf-8', newline='') as source:
        archives = {row['sha256']: row['package'] for row in csv.DictReader(source)}
    used = []
    for key, count in counts.items():
        item = inventory[key]
        entry = assets[item['id']]
        source = entry['source']
        if item['sha256'] != source['source_glb_sha256']:
            raise ValueError(f'Local source changed for {key}')
        digest = source['archive_sha256']
        pack = archives.get(digest, source.get('pack'))
        family = Path(pack).parent.name if pack else source['prefab'].split('/')[1]
        family = {'PolygonFarm': 'Farm Pack', 'PolygonFantasyKingdom': 'Fantasy Kingdom Pack'}.get(family, family)
        lo, hi = entry['bounds']
        used.append([entry['category'], entry['name'], key, count, family,
                     *(round(b - a, 3) for a, b in zip(lo, hi)), entry['triangles'],
                     source['prefab'], pack or '', digest, entry['id'], entry['file']])
    with (realm/'placements.csv').open('w', encoding='utf-8', newline='') as stream:
        table = csv.writer(stream)
        table.writerow(['category', 'name', 'alias', 'placed', 'pack', 'width_m', 'height_m',
                        'depth_m', 'triangles', 'prefab', 'archive', 'archive_sha256',
                        'scenery_id', 'catalogue_file'])
        table.writerows(sorted(used))


def bind(directory, payload, suffix):
    digest = sha256(payload).hexdigest()
    file = directory / (digest + suffix)
    if not file.exists():
        file.write_bytes(payload)
    return dict(file=file.name, sha256=digest, bytes=len(payload))


def texture(data, limit=1024):
    # The editor hash-deduplicates identical atlases. Derive a single in-game mip
    # per source. Preserve alpha for the source foliage, glass and thatch passes.
    key = sha256(data).hexdigest()
    path = LOCAL/f'mip-{limit}'/f'{key}.png'
    if not path.is_file():
        path.parent.mkdir(exist_ok=True)
        with Image.open(io.BytesIO(data)) as image:
            image.thumbnail((limit, limit), Image.Resampling.LANCZOS)
            image.save(path, format='PNG')
    return path.read_bytes()


def stage(key, item, directory):
    root = ROOT/item['root']
    file = root/item['file']
    if sha256(file.read_bytes()).hexdigest() != item['sha256']:
        raise ValueError(f'Source changed: {file}')
    doc, raw = read_glb(file)
    # This statue carries an unused lightmap UV set. Bevy accepts UV0 and UV1.
    if key == KEYS['king']:
        for part in doc['meshes'][0]['primitives']:
            part['attributes'].pop('TEXCOORD_2', None)
    images = {img['bufferView']:img for img in doc.get('images', [])}
    output = bytearray()
    limit = 1024 if key.startswith(('kingdom', 'village', 'enchanted')) else 512
    image_bytes = {}
    for index, view in enumerate(doc['bufferViews']):
        offset = view.get('byteOffset', 0)
        payload = raw[offset:offset+view['byteLength']]
        if index in images:
            payload = texture(payload,limit)
            images[index]['mimeType'] = 'image/png'
            image_bytes[sha256(payload).hexdigest()] = len(payload)
        view.update(byteOffset=len(output), byteLength=len(payload))
        output.extend(payload)
        output.extend(bytes(-len(output) % 4))
    doc['buffers'][0]['byteLength'] = len(output)
    if key in (KEYS['cobble'], KEYS['setts']):
        for mat in doc['materials']:
            mat['pbrMetallicRoughness']['baseColorFactor'] = [.53,.48,.39,1.]
    if key == 'nature.river-plane-01':
        doc['materials'][0]['pbrMetallicRoughness'].update(
            baseColorFactor=[0.065,0.32,0.41,0.83],roughnessFactor=0.36)
    # Also check stale cached conversions produced before shader recovery.
    for material in doc['materials']:
        if error := material_error(material):
            raise ValueError(f'{error} in {key}. Refresh covenant_landmarks.py first.')
    header = json.dumps(doc, separators=(',', ':'), allow_nan=False).encode()
    header += b' '*(-len(header)%4)
    glb = (struct.pack('<4sIII4s', b'glTF', 2, 28+len(header)+len(output), len(header), b'JSON')
           + header + struct.pack('<I4s',len(output),b'BIN\0') + output)
    entry = {k:v for k,v in item.items() if k != 'root'}
    entry['source'] = dict(item['source'], source_glb_sha256=item['sha256'], atlas_limit=limit)
    entry.update(bind(directory,glb,'.glb'))
    if key == 'kingdom.bridge-stone':
        path = item['collision']['file']
        shutil.copyfile(root/path, directory/path)
    else:
        # Fitted regional collision is authored per instance, independent of render triangles.
        entry['collision'] = {'kind':'decorative'}
    return entry, image_bytes


def library(directory, inventory, layer):
    directory.mkdir()
    shutil.copytree(BUILD/'covenant-fresh/civic-scenery/wildlife', directory/'wildlife')
    models = []
    total, shared = 0, {}
    for key in [*layer['assets'], 'kingdom.grass-tuft-02']:
        entry, textures = stage(key, inventory[key], directory)
        models.append(entry)
        total += entry['bytes'] - sum(textures.values())
        shared.update(textures)
    layer['assets'] = [inventory[k]['id'] for k in layer['assets']]
    if len(set(layer['assets'])) != len(layer['assets']):
        raise ValueError('Two models have the same content ID')
    data = json.dumps(layer,separators=(',',':'),allow_nan=False).encode()
    descriptor = bind(directory,data,'.layer.json')
    write(directory/'catalog.json', dict(schema=1,id='theia.scenery.covenant-roads',
                                        assets=models,regional_layer=descriptor))
    print('Staged', len(models), 'models,',len(shared),'atlases,',
          total,'bytes of geometry + JSON,',sum(shared.values()),'atlas bytes,',
          len(data),'bytes of regional dressing',flush=True)


if __name__ == '__main__':
    from tempfile import TemporaryDirectory
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, help='Write placements.csv for an existing realm')
    args = parser.parse_args()
    if args.report:
        inventory_report(args.report)
    else:
        with TemporaryDirectory(dir=LOCAL) as tmp:
            library(Path(tmp)/'catalog', lookup(), {'assets':list(KEYS.values())})
