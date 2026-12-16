"""CPU checks for the Covenant creature GLBs and portraits. No Blender process needed."""
from hashlib import sha256
from io import BytesIO
import struct

import numpy as np
from PIL import Image

from covenant_foes import CREATURES, FAUNA, NAMES, OUT, PEOPLE, WILDLIFE
from covenant_library import read as metadata, write
from verify_synty_character import accessor, deformed, read, skin, tracks, world


def envelope(path, names):
    """Match the bounded reader in apps/common/creature_asset.rs before skin checks."""
    if not path.is_file() or path.suffix != '.glb' or path.stat().st_size > 8 * 1024 * 1024:
        raise ValueError(f'Missing or oversized creature GLB {path}')
    with path.open('rb') as stream:
        header = stream.read(20)
    if len(header) != 20:
        raise ValueError('Truncated creature header')
    length, = struct.unpack_from('<I', header, 12)
    if length > 2 * 1024 * 1024 or length % 4:
        raise ValueError('Invalid creature GLB JSON envelope')
    doc, binary = read(path)
    if (doc['asset']['version'] != '2.0' or doc['scene'] != 0 or not binary or len(binary) % 4
            or any(len(doc[key]) != 1 for key in ('scenes', 'meshes', 'materials', 'skins', 'buffers', 'images'))
            or 'uri' in doc['buffers'][0] or 'uri' in doc['images'][0]
            or not 0 <= len(binary) - doc['buffers'][0]['byteLength'] <= 3
            or sorted(a['name'] for a in doc['animations']) != sorted(names)):
        raise ValueError('Expected one self-contained skin, palette and complete clip set')
    return doc, binary


def validate(path, names):
    doc, binary = envelope(path, names)
    (primitive,) = doc['meshes'][0]['primitives']
    (material,) = doc['materials']
    if (primitive['material'] != 0 or material['pbrMetallicRoughness']['baseColorTexture']['index'] != 0
            or doc['textures'][0]['source'] != 0 or len(doc['scenes'][0]['nodes']) != 1):
        raise ValueError('Detached skin, palette or animation root')
    view = doc['bufferViews'][doc['images'][0]['bufferView']]
    start = view['byteOffset']
    with Image.open(BytesIO(binary[start:start+view['byteLength']])) as image:
        if image.format != 'PNG' or max(image.size) > 1024 or image.convert('RGB').getcolors(1):
            raise ValueError('Missing or invalid colour palette')
    count = len(doc['skins'][0]['joints'])
    data = skin(doc, binary, count)
    points, joints, weights, inverse = data
    normals = accessor(doc, binary, primitive['attributes']['NORMAL'])
    uvs = accessor(doc, binary, primitive['attributes']['TEXCOORD_0'])
    faces = accessor(doc, binary, primitive['indices'])
    if (not 1 <= count <= 128 or len(uvs) != len(points) or len(normals) != len(points)
            or faces.max() >= len(points) or len(faces) % 3 or joints.shape != weights.shape
            or not np.allclose(np.linalg.norm(normals, axis=1), 1., atol=.001)):
        raise ValueError('Invalid skinned geometry')
    rest = world(doc)
    if not np.allclose(np.array([rest[i] for i in doc['skins'][0]['joints']]) @ inverse, np.eye(4), atol=.0002):
        raise ValueError('Bind pose does not invert the skeleton')
    report = {}
    for clip in doc['animations']:
        name = clip['name']
        curves = tracks(doc, binary, clip)
        duration = max(float(t[-1]) for _, _, t, _, _ in curves)
        if not 0. < duration <= 6.:
            raise ValueError(f'{name}: invalid duration')
        for _, prop, times, values, _ in curves:
            if (len(times) != len(values) or times[0] != 0. or np.any(np.diff(times) <= 0.)
                    or not np.isfinite(values).all() or not np.isfinite(times).all()
                    or prop == 'rotation' and not np.allclose(np.linalg.norm(values, axis=1), 1., atol=.00001)):
                raise ValueError(f'{name}: invalid {prop} samples')
        samples = np.array([deformed(doc, data, world(doc, curves, duration * s))
                            for s in (0., .22, .5, .78, 1.)])
        motion = float(np.linalg.norm(samples - samples[0], axis=2).max())
        seam = float(np.linalg.norm(samples[-1] - samples[0], axis=1).max())
        if not np.isfinite(samples).all() or motion < .0001 or np.max(np.abs(samples)) > 16.:
            raise ValueError(f'{name}: missing or unbounded visible movement')
        if name in NAMES[:3] and seam > .025:
            raise ValueError(f'{name}: locomotion does not close ({seam:.4f} m)')
        if name == 'Idle':
            low, high = samples[0].min(0), samples[0].max(0)
            if path.stem not in ('bat', 'bee', 'magma') and abs(low[1]) > .055:
                raise ValueError(f'{path.stem} has no ground contact')
        report[name] = dict(seconds=duration, channels=len(curves), movement_metres=motion,
                            loop_seam_metres=seam if name in NAMES[:3] else None)
    return dict(min=low.tolist(), max=high.tolist(), clips=report, triangles=len(faces)//3,
                bytes=path.stat().st_size, joints=count, sha256=sha256(path.read_bytes()).hexdigest())


def verify_all():
    summary = {}
    for folder, roster, names in ((OUT, [*PEOPLE, *CREATURES], NAMES), (FAUNA, WILDLIFE, NAMES[:3])):
        results = {}
        for species in roster:
            try:
                result = validate(folder / f'{species}.glb', names)
                expected = metadata(folder / f'{species}.json')
                if any(result[key] != expected[key] for key in ('bytes', 'sha256', 'joints', 'triangles')):
                    raise ValueError('Model differs from its conversion report')
                portrait = folder / f'{species}.png'
                with Image.open(portrait) as image:
                    if image.size != (192, 192) or image.mode != 'RGBA' or image.format != 'PNG':
                        raise ValueError('Invalid portrait format')
                    y, x = np.mgrid[-96:96, -96:96]
                    visible = np.asarray(image)[np.hypot(x, y) < 82]
                    if visible[:, 3].min() != 255 or np.ptp(visible[:, :3]) < 64:
                        raise ValueError('Empty or transparent portrait interior')
                result['portrait_sha256'] = sha256(portrait.read_bytes()).hexdigest()
                results[species] = result
            except (OSError, ValueError, KeyError, AssertionError) as exc:
                raise ValueError(f'Invalid {species} asset in {folder}: {exc}') from exc
        write(folder / 'verification.json', results)
        summary.update(results)
    clips = sum(len(r['clips']) for r in summary.values())
    print(f"Verified {len(summary)} rigs, {clips} animated clips and {len(summary)} portraits. "
          f"Total GLB size {sum(r['bytes'] for r in summary.values()):,} bytes.")
    return summary


if __name__ == '__main__':
    verify_all()
